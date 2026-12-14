
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, cast

from langchain_core.runnables import RunnableConfig
from langgraph.types import Command

from app.agent.graph import graph
from app.agent.state import create_initial_state
from app.schemas.request import HiringRequest
from app.agent.llm import validate_llm_config


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def get_user_request() -> HiringRequest:
    """Collect and validate a hiring-market research request."""

    print("\n" + "=" * 60)
    print("          TALENT MARKET SCOUT AGENT")
    print("       Evidence-backed hiring market research")
    print("=" * 60)

    while True:
        role = input(
            "\nJob role (e.g. Python Developer): "
        ).strip()

        location = input(
            "Location (e.g. Bengaluru, India): "
        ).strip()

        seniority = input(
            "Seniority (e.g. Entry-level, Mid-level, Senior) [optional]: "
        ).strip() or None

        work_mode_input = input(
            "Work mode (remote/hybrid/onsite/any) [any]: "
        ).strip().lower() or "any"

        if work_mode_input not in {
            "remote",
            "hybrid",
            "onsite",
            "any",
        }:
            print("\nInvalid work mode. Please try again.")
            continue

        work_mode = cast(
            Literal["remote", "hybrid", "onsite", "any"],
            work_mode_input,
        )

        currency = input(
            "Salary currency [INR]: "
        ).strip().upper() or "INR"

        target_input = input(
            "Target number of postings (10-200) [50]: "
        ).strip()

        date_input = input(
            "Search postings from the last how many days (1-365) [30]: "
        ).strip()

        details = input(
            "Additional requirements [optional]: "
        ).strip() or None

        try:
            request = HiringRequest(
                role=role,
                location=location,
                seniority=seniority,
                work_mode=work_mode,
                currency=currency,
                target_postings=int(target_input or 50),
                date_range_days=int(date_input or 30),
                details=details,
            )

            return request

        except Exception as exc:
            print(f"\nInvalid request: {exc}")
            print("Please enter the request details again.")


def make_thread_id() -> str:
    """Create a unique ID for this graph execution."""

    return datetime.now().strftime(
        "talent-scout-%Y%m%d-%H%M%S-%f"
    )


def save_reports(final_state: dict[str, Any]) -> None:
    """Save JSON and Markdown reports from the completed graph state."""

    report_json = final_state.get("report_json")
    report_markdown = final_state.get("report_markdown")

    if not report_json or not report_markdown:
        print("\nReport generation did not complete.")

        for error in final_state.get("errors", []):
            print(f"- {error}")

        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = OUTPUT_DIR / f"market_report_{timestamp}.json"
    markdown_path = OUTPUT_DIR / f"market_report_{timestamp}.md"

    json_path.write_text(report_json, encoding="utf-8")
    markdown_path.write_text(report_markdown, encoding="utf-8")

    print("\n" + "=" * 60)
    print("                  REPORTS SAVED")
    print("=" * 60)
    print(f"JSON     : {json_path}")
    print(f"Markdown : {markdown_path}")


def display_summary(final_state: dict[str, Any]) -> None:
    """Display a short summary after graph execution."""

    print("\n" + "=" * 60)
    print("              MARKET SCOUT RESULTS")
    print("=" * 60)

    postings = final_state.get("postings", [])
    analysis = final_state.get("market_analysis") or {}
    brief = final_state.get("market_brief")

    print(f"Unique postings collected : {len(postings)}")
    print(
        f"Search attempts           : "
        f"{final_state.get('search_attempts', 0)}"
    )
    print(
        f"API tool calls            : "
        f"{final_state.get('total_api_calls', 0)}"
    )
    print(
        f"Employers identified      : "
        f"{analysis.get('employer_count', 0)}"
    )

    if brief:
        print(f"\nHiring outlook: {brief.hiring_outlook.value}")
        print(f"\n{brief.summary}")

        print("\nTop recommended skills:")

        for skill in brief.recommendations.top_skills:
            print(f"  - {skill}")

    errors = final_state.get("errors", [])
    search_errors = final_state.get("search_errors", [])

    if errors or search_errors:
        print("\nWarnings / errors:")

        for error in errors + search_errors:
            print(f"  - {error}")


def run_agent(request: HiringRequest) -> dict[str, Any]:
    """Execute the graph, including human-in-the-loop clarification."""

    initial_state = create_initial_state(request)

    config: RunnableConfig = {
        "configurable": {
            "thread_id": make_thread_id(),
        },
        "recursion_limit": 50,
    }

    print("\nStarting Talent Market Scout...")

    result = graph.invoke(initial_state, config=config)

    while result.get("__interrupt__"):
        interruptions = result["__interrupt__"]
        answers: dict[str, str] = {}

        print("\n" + "=" * 60)
        print("          CLARIFICATION REQUIRED")
        print("=" * 60)

        for interruption in interruptions:
            payload = interruption.value

            print(
                payload.get(
                    "message",
                    "Please clarify your request.",
                )
            )

            questions = payload.get("questions", [])

            for question in questions:
                answer = input(
                    f"\n{question}\nYour answer: "
                ).strip()

                question_lower = question.lower()

                if (
                    "specialization" in question_lower
                    or "engineering" in question_lower
                ):
                    answers["role_specialization"] = answer

                elif (
                    "location" in question_lower
                    or "city" in question_lower
                ):
                    answers["location_scope"] = answer

                else:
                    print(
                        "Warning: Unrecognized clarification type. "
                        "Answer will not be applied."
                    )

        result = graph.invoke(
            Command(resume=answers),
            config=config,
        )

    return result


def main() -> None:
    """Application entry point."""

    try:
        validate_llm_config()

        request = get_user_request()

        print("\nYour research request:")
        print(
            json.dumps(
                request.model_dump(mode="json"),
                indent=2,
            )
        )

        confirm = input(
            "\nStart research? (y/n): "
        ).strip().lower()

        if confirm not in {"y", "yes"}:
            print("Research cancelled.")
            return

        final_state = run_agent(request)

        display_summary(final_state)
        save_reports(final_state)

        print("\nTalent Market Scout execution completed.")

    except KeyboardInterrupt:
        print("\n\nExecution cancelled by user.")
        sys.exit(0)

    except Exception as exc:
        print(f"\nExecution failed: {exc}")
        print(
            "Check your .env credentials, API quota, "
            "and application configuration."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
