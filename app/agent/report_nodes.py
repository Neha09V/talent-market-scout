
from typing import Any
import logging

from app.agent.state import TalentScoutState
from app.services.report_generator import (
    build_report_data,
    render_json_report,
    render_markdown_report,
)

logger = logging.getLogger(__name__)


def generate_reports(state: TalentScoutState) -> dict[str, Any]:
    """Generate JSON and Markdown outputs from the completed analysis."""

    request = state.get("request")
    analysis = state.get("market_analysis")
    brief = state.get("market_brief")

    if not request or not analysis or not brief:
        message = (
            "Report generation skipped: request, market analysis, "
            "or market brief is missing."
        )
        logger.error(message)

        return {
            "errors": state.get("errors", []) + [message]
        }

    execution = {
        "search_attempts": state.get("search_attempts", 0),
        "total_api_calls": state.get("total_api_calls", 0),
        "search_queries": state.get("search_queries", []),
        "search_errors": state.get("search_errors", []),
        "postings_analysed": len(state.get("postings", [])),
        "has_enough_postings": state.get("has_enough_postings", False),
        "general_errors": state.get("errors", []),
    }

    try:
        report_data = build_report_data(
            request=request,
            analysis=analysis,
            brief=brief,
            execution=execution,
        )

        report_json = render_json_report(report_data)
        report_markdown = render_markdown_report(report_data)

        return {
            "report_data": report_data,
            "report_json": report_json,
            "report_markdown": report_markdown,
        }

    except Exception as exc:
        logger.exception("Report generation failed")

        return {
            "errors": state.get("errors", [])
            + [f"Report generation error: {str(exc)}"]
        }
