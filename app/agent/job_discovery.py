
import json
import logging
from typing import Any

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.agent.llm import get_llm
from app.tools.jobs_api import JOB_TOOLS

logger = logging.getLogger(__name__)

MAX_TOOL_CALLS_PER_ATTEMPT = 3
MAX_MODEL_ROUNDS = 3


def _is_authentication_error(error: Exception) -> bool:
    message = str(error).lower()

    return any(
        phrase in message
        for phrase in (
            "authentication failed",
            "invalid api key",
            "unauthorized",
            "api key not valid",
            "permission denied",
        )
    )


def _compact_tool_result(result: Any) -> str:
    if isinstance(result, list):
        return json.dumps(
            {
                "total_jobs_returned": len(result),
                "jobs_preview": result[:5],
            },
            default=str,
        )

    if isinstance(result, dict):
        jobs = result.get("jobs")

        if isinstance(jobs, list):
            return json.dumps(
                {
                    "total_jobs_returned": len(jobs),
                    "jobs_preview": jobs[:5],
                },
                default=str,
            )

    return json.dumps(result, default=str)


def discover_jobs_with_llm(
    search_titles: list[str],
    location: str,
    date_range_days: int = 30,
    target_postings: int = 50,
    seniority: str | None = None,
    work_mode: str = "any",
) -> dict:

    llm = get_llm().bind_tools(JOB_TOOLS)

    messages = [
        SystemMessage(
            content=(
                "You are a job discovery assistant. "
                "Use the available search_jobs tool to retrieve real job postings. "
                "Never invent job postings or search results. "
                "Use only the supplied job title variations and location. "
                "Consider seniority and work mode when choosing search keywords. "
                "For example, include relevant terms such as entry-level, "
                "junior, remote, or hybrid when appropriate. "
                "The search API does not guarantee structured seniority "
                "or work-mode filtering, so do not claim these are verified filters. "
                "Use different supplied title variations when useful. "
                "Respect the requested posting target. "
                "Each tool call must use the supplied location and date range. "
                f"Make no more than {MAX_TOOL_CALLS_PER_ATTEMPT} tool calls. "
                "Do not fabricate results."
            )
        ),
        HumanMessage(
            content=(
                f"Job title variations: {search_titles}\n"
                f"Location: {location}\n"
                f"Seniority: {seniority or 'Not specified'}\n"
                f"Work mode: {work_mode}\n"
                f"Requested posting target: {target_postings}\n"
                f"Posted within the last {date_range_days} days.\n\n"
                "Search for relevant job postings using the available tool."
            )
        ),
    ]

    all_postings = []
    executed_queries = []
    errors = []
    api_calls = 0

    for _ in range(MAX_MODEL_ROUNDS):

        response = llm.invoke(messages)
        messages.append(response)

        tool_calls = getattr(response, "tool_calls", [])

        if not tool_calls:
            break

        for tool_call in tool_calls:

            if api_calls >= MAX_TOOL_CALLS_PER_ATTEMPT:
                messages.append(
                    ToolMessage(
                        content="Maximum tool calls reached for this search attempt.",
                        tool_call_id=tool_call["id"],
                    )
                )
                continue

            tool_name = tool_call.get("name")
            args = tool_call.get("args", {})

            selected_tool = next(
                (
                    tool
                    for tool in JOB_TOOLS
                    if tool.name == tool_name
                ),
                None,
            )

            if selected_tool is None:
                messages.append(
                    ToolMessage(
                        content=f"Unknown tool: {tool_name}",
                        tool_call_id=tool_call["id"],
                    )
                )
                continue

            query = args.get("query", "")

            if query:
                executed_queries.append(query)

            api_calls += 1

            try:
                result = selected_tool.invoke(args)

                if isinstance(result, list):
                    all_postings.extend(result)

                elif isinstance(result, dict):
                    jobs = result.get("jobs", [])

                    if isinstance(jobs, list):
                        all_postings.extend(jobs)

                compact_result = _compact_tool_result(result)

                messages.append(
                    ToolMessage(
                        content=compact_result,
                        tool_call_id=tool_call["id"],
                    )
                )

            except Exception as exc:
                logger.exception("Job search tool execution failed.")

                if _is_authentication_error(exc):
                    raise RuntimeError(
                        "Adzuna authentication failed. "
                        "Check your API credentials."
                    ) from exc

                errors.append(str(exc))

                messages.append(
                    ToolMessage(
                        content=f"Job search failed: {str(exc)}",
                        tool_call_id=tool_call["id"],
                    )
                )

    return {
        "postings": all_postings,
        "queries": executed_queries,
        "api_calls": api_calls,
        "errors": errors,
    }
