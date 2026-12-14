
import json
from datetime import datetime, timezone
from typing import Any

from app.schemas.market_brief import MarketBrief


def build_report_data(
    request: Any,
    analysis: dict,
    brief: MarketBrief,
    execution: dict,
) -> dict:
    """Build one consistent, machine-readable report."""

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "request": request.model_dump(mode="json"),
        "market_metrics": analysis,
        "market_brief": brief.model_dump(mode="json"),
        "execution": execution,
    }


def render_json_report(report_data: dict) -> str:
    """Serialize the complete report as readable JSON."""
    return json.dumps(
        report_data,
        indent=2,
        ensure_ascii=False,
        default=str,
    )


def _format_number(value: Any) -> str:
    if value is None:
        return "Not available"

    try:
        return f"{float(value):,.2f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(value)


def _safe_cell(value: Any) -> str:
    """Prevent values from breaking Markdown table formatting."""
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def render_markdown_report(report_data: dict) -> str:
    """Render the report as a human-readable Markdown brief."""

    request = report_data["request"]
    analysis = report_data["market_metrics"]
    brief = report_data["market_brief"]
    execution = report_data["execution"]

    lines = [
        "# Talent Market Scout — Market Brief",
        "",
        f"**Role:** {request.get('role', 'Not specified')}",
        f"**Location:** {request.get('location', 'Not specified')}",
        f"**Generated:** {report_data.get('generated_at', 'Not available')}",
        "",
        "## Executive Summary",
        "",
        brief.get("summary", "No summary available."),
        "",
        "## Hiring Outlook",
        "",
        f"**{brief.get('hiring_outlook', 'Not classified')}**",
        "",
        brief.get("hiring_outlook_reason", "No explanation available."),
        "",
        "## Market Snapshot",
        "",
        f"- Unique postings analysed: **{analysis.get('total_postings', 0)}**",
        f"- Employers identified: **{analysis.get('employer_count', 0)}**",
        f"- Salary disclosure rate: **{analysis.get('salary', {}).get('disclosure_rate_percent', 0)}%**",
        "",
        "## Key Insights",
        "",
    ]

    insights = brief.get("insights", [])

    if insights:
        for index, insight in enumerate(insights, start=1):
            lines.extend([
                f"### {index}. {_safe_cell(insight.get('finding', 'Insight'))}",
                "",
                f"- Confidence: **{insight.get('confidence', 'Not specified')}**",
                f"- Supporting postings: **{insight.get('postings_count', 0)}**",
                f"- Evidence: {insight.get('evidence', 'Not provided')}",
                "",
            ])
    else:
        lines.extend(["No insights were generated.", ""])

    lines.extend([
        "## Top Employers",
        "",
        "| Employer | Posting count |",
        "|---|---:|",
    ])

    employers = analysis.get("top_employers", [])

    if employers:
        for employer in employers:
            lines.append(
                f"| {_safe_cell(employer.get('company', 'Unknown'))} "
                f"| {employer.get('posting_count', 0)} |"
            )
    else:
        lines.append("| No employer data available | 0 |")

    lines.extend([
        "",
        "## Most Requested Skills",
        "",
        "| Skill | Postings mentioning skill |",
        "|---|---:|",
    ])

    skills = analysis.get("skills", [])

    if skills:
        for skill in skills:
            lines.append(
                f"| {_safe_cell(skill.get('skill', 'Unknown'))} "
                f"| {skill.get('posting_count', 0)} |"
            )
    else:
        lines.append("| No skills identified | 0 |")

    recency = analysis.get("recency", {})

    lines.extend([
        "",
        "## Posting Recency",
        "",
        f"- Posted in the last 7 days: **{recency.get('last_7_days', 0)}**",
        f"- Posted 8–30 days ago: **{recency.get('last_30_days', 0)}**",
        f"- Older than 30 days: **{recency.get('older_than_30_days', 0)}**",
        f"- Posting date unavailable: **{recency.get('unknown_date', 0)}**",
        "",
        "## Compensation Analysis",
        "",
        f"- Postings with a disclosed salary: **{analysis.get('salary', {}).get('disclosed_postings', 0)}**",
        f"- Salary disclosure rate: **{analysis.get('salary', {}).get('disclosure_rate_percent', 0)}%**",
        "",
    ])

    salary_groups = analysis.get("salary", {}).get(
        "comparable_salary_groups", {}
    )

    if salary_groups:
        lines.extend([
            "| Currency / period | Sample size | Median | 25th percentile | 75th percentile |",
            "|---|---:|---:|---:|---:|",
        ])

        for group, values in salary_groups.items():
            lines.append(
                f"| {_safe_cell(group)} "
                f"| {values.get('sample_size', 0)} "
                f"| {_format_number(values.get('median'))} "
                f"| {_format_number(values.get('p25'))} "
                f"| {_format_number(values.get('p75'))} |"
            )
    else:
        lines.append(
            "No comparable salary group had sufficient normalized "
            "salary information for percentile calculations."
        )

    lines.extend([
        "",
        analysis.get("salary", {}).get("salary_limitation", ""),
        "",
        "## Recommendations",
        "",
        f"- Suggested title: **{brief.get('recommendations', {}).get('suggested_title', 'Not specified')}**",
        f"- Salary band: **{brief.get('recommendations', {}).get('salary_band') or 'Not available from comparable data'}**",
        f"- Currency: **{brief.get('recommendations', {}).get('currency', 'Not specified')}**",
        f"- Pay period: **{brief.get('recommendations', {}).get('pay_period') or 'Not available'}**",
        f"- Top skills: {', '.join(brief.get('recommendations', {}).get('top_skills', [])) or 'Not available'}",
        "",
        "## Run Notes",
        "",
        f"- Search attempts: **{execution.get('search_attempts', 0)}**",
        f"- API tool calls: **{execution.get('total_api_calls', 0)}**",
        f"- Postings analysed: **{execution.get('postings_analysed', 0)}**",
        "",
        "### Clarification Questions",
        "",
    ])

    questions = brief.get("run_notes", {}).get("questions_asked", [])

    if questions:
        lines.extend(f"- {question}" for question in questions)
    else:
        lines.append("- No clarification questions were required.")

    lines.extend(["", "### Answers Given", ""])

    answers = brief.get("run_notes", {}).get("answers_given", {})

    if answers:
        lines.extend(
            f"- **{_safe_cell(question)}:** {_safe_cell(answer)}"
            for question, answer in answers.items()
        )
    else:
        lines.append("- No clarification answers recorded.")

    lines.extend(["", "### Assumptions", ""])

    assumptions = brief.get("run_notes", {}).get("assumptions", [])

    if assumptions:
        lines.extend(f"- {assumption}" for assumption in assumptions)
    else:
        lines.append("- No additional assumptions recorded.")

    lines.extend(["", "### Search Queries", ""])

    queries = execution.get("search_queries", [])

    if queries:
        lines.extend(f"- `{query}`" for query in queries)
    else:
        lines.append("- No search queries recorded.")

    lines.extend(["", "### Search Errors", ""])

    errors = execution.get("search_errors", [])

    if errors:
        lines.extend(f"- {error}" for error in errors)
    else:
        lines.append("- No search errors recorded.")

    lines.extend([
        "",
        "---",
        "",
        "*This brief reflects the job postings retrieved for this run. "
        "Posting volume is not a direct measure of total market demand, "
        "and salary statistics depend on the availability and quality "
        "of disclosed compensation data.*",
        "",
    ])

    return "\n".join(lines)
