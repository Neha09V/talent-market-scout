
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import median
from typing import Any


# Canonical skill names and common variants.
SKILL_PATTERNS = {
    "Python": [r"\bpython\b"],
    "Java": [r"\bjava\b"],
    "JavaScript": [r"\bjavascript\b", r"\bjs\b"],
    "TypeScript": [r"\btypescript\b"],
    "C++": [r"\bc\+\+\b"],
    "C#": [r"\bc#\b", r"\bc-sharp\b"],
    "SQL": [r"\bsql\b"],
    "React": [r"\breact(?:\.js)?\b"],
    "Angular": [r"\bangular\b"],
    "Vue.js": [r"\bvue(?:\.js)?\b"],
    "Node.js": [r"\bnode(?:\.js)?\b"],
    "Express.js": [r"\bexpress(?:\.js)?\b"],
    "Next.js": [r"\bnext(?:\.js)?\b"],
    "Django": [r"\bdjango\b"],
    "Flask": [r"\bflask\b"],
    "FastAPI": [r"\bfastapi\b"],
    "Spring Boot": [r"\bspring boot\b"],
    ".NET": [r"\.net\b"],
    "HTML": [r"\bhtml5?\b"],
    "CSS": [r"\bcss3?\b"],
    "REST APIs": [r"\brest(?:ful)?\s+apis?\b", r"\brestful\b"],
    "GraphQL": [r"\bgraphql\b"],
    "MongoDB": [r"\bmongodb\b"],
    "PostgreSQL": [r"\bpostgres(?:ql)?\b"],
    "MySQL": [r"\bmysql\b"],
    "Redis": [r"\bredis\b"],
    "AWS": [r"\baws\b", r"\bamazon web services\b"],
    "Azure": [r"\bazure\b"],
    "Google Cloud": [r"\bgoogle cloud\b", r"\bgcp\b"],
    "Docker": [r"\bdocker\b"],
    "Kubernetes": [r"\bkubernetes\b", r"\bk8s\b"],
    "Jenkins": [r"\bjenkins\b"],
    "Git": [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b"],
    "Linux": [r"\blinux\b"],
    "Machine Learning": [r"\bmachine learning\b", r"\bml\b"],
    "Deep Learning": [r"\bdeep learning\b"],
    "Natural Language Processing": [r"\bnatural language processing\b", r"\bnlp\b"],
    "Generative AI": [r"\bgenerative ai\b", r"\bgenai\b"],
    "LLMs": [r"\blarge language models?\b", r"\bllms?\b"],
    "LangChain": [r"\blangchain\b"],
    "Data Analysis": [r"\bdata analysis\b", r"\banalytical skills\b"],
    "Power BI": [r"\bpower bi\b"],
    "Tableau": [r"\btableau\b"],
    "Excel": [r"\bexcel\b", r"\bms excel\b"],
    "Pandas": [r"\bpandas\b"],
    "NumPy": [r"\bnumpy\b"],
    "TensorFlow": [r"\btensorflow\b"],
    "PyTorch": [r"\bpytorch\b"],
    "Selenium": [r"\bselenium\b"],
    "Cypress": [r"\bcypress\b"],
    "Jest": [r"\bjest\b"],
    "Agile": [r"\bagile\b", r"\bscrum\b"],
    "Communication": [r"\bcommunication skills\b"],
    "Problem Solving": [r"\bproblem[- ]solving\b"],
}


def _parse_date(value: Any) -> datetime | None:
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _percentile(values: list[float], percentile: float) -> float | None:
    """Calculate a linearly interpolated percentile."""
    if not values:
        return None

    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower

    return round(
        ordered[lower] + (ordered[upper] - ordered[lower]) * fraction,
        2,
    )


def _extract_skills(posting: dict) -> set[str]:
    text = " ".join([
        str(posting.get("title") or ""),
        str(posting.get("description") or ""),
    ]).lower()

    found = set()

    for canonical_name, patterns in SKILL_PATTERNS.items():
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns):
            found.add(canonical_name)

    return found


def _salary_value(value: Any) -> float | None:
    try:
        number = float(value)
        if number > 0:
            return number
    except (TypeError, ValueError):
        pass

    return None


def _analyse_salary(postings: list[dict]) -> dict:
    disclosed = 0
    groups = defaultdict(list)

    for posting in postings:
        minimum = _salary_value(posting.get("salary_min"))
        maximum = _salary_value(posting.get("salary_max"))

        if minimum is not None or maximum is not None:
            disclosed += 1

        currency = posting.get("salary_currency")
        period = posting.get("salary_period", "unknown")

        # Do not mix currencies or salary periods.
        # Use midpoint only when both ends of the range are valid.
        if (
            minimum is not None
            and maximum is not None
            and maximum >= minimum
            and currency
            and period in {"annual", "monthly", "hourly"}
        ):
            key = f"{str(currency).upper()}_{period}"
            groups[key].append((minimum + maximum) / 2)

    salary_groups = {}

    for key, values in groups.items():
        salary_groups[key] = {
            "sample_size": len(values),
            "median": round(median(values), 2),
            "p25": _percentile(values, 0.25),
            "p75": _percentile(values, 0.75),
        }

    total = len(postings)

    return {
        "disclosed_postings": disclosed,
        "disclosure_rate_percent": (
            round(disclosed / total * 100, 2) if total else 0
        ),
        "comparable_salary_groups": salary_groups,
        "comparable_salary_postings": sum(
            len(values) for values in groups.values()
        ),
        "salary_limitation": (
            "Salary statistics include only postings with valid minimum "
            "and maximum values, a known currency, and a known pay period. "
            "Other disclosed salaries are excluded from median calculations."
        ),
    }


def analyse_market(postings: list[dict]) -> dict:
    """Calculate evidence-based market metrics from all collected postings."""

    total = len(postings)
    now = datetime.now(timezone.utc)

    employer_counts = Counter()
    skill_counts = Counter()

    recency = {
        "last_7_days": 0,
        "last_30_days": 0,
        "older_than_30_days": 0,
        "unknown_date": 0,
    }

    # Process in batches to keep memory and processing predictable.
    for start in range(0, total, 200):
        batch = postings[start:start + 200]

        for posting in batch:
            company = str(posting.get("company") or "").strip()
            if company:
                employer_counts[company] += 1

            # A skill is counted at most once for each posting.
            skill_counts.update(_extract_skills(posting))

            posted_date = _parse_date(posting.get("posted_at"))

            if posted_date is None:
                recency["unknown_date"] += 1
            else:
                age_days = max(0, (now - posted_date).total_seconds() / 86400)

                if age_days <= 7:
                    recency["last_7_days"] += 1
                elif age_days <= 30:
                    recency["last_30_days"] += 1
                else:
                    recency["older_than_30_days"] += 1

    salary = _analyse_salary(postings)

    return {
        "total_postings": total,
        "employer_count": len(employer_counts),
        "top_employers": [
            {"company": name, "posting_count": count}
            for name, count in employer_counts.most_common(10)
        ],
        "skills": [
            {"skill": name, "posting_count": count}
            for name, count in skill_counts.most_common(20)
        ],
        "recency": recency,
        "salary": salary,
        "analysis_method": (
            "Deterministic aggregation over collected unique postings. "
            "Skill counts represent postings mentioning each skill, "
            "not the number of mentions."
        ),
    }
