
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


def validate_llm_config() -> None:
    """Validate required Gemini configuration before starting the agent."""
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    model = os.getenv("GOOGLE_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is missing. Add your Gemini API key to .env."
        )

    if not model:
        raise ValueError("GOOGLE_MODEL is missing from .env.")


def get_llm() -> ChatGoogleGenerativeAI:
    """Create the configured Gemini chat model."""
    validate_llm_config()

    return ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_MODEL", "gemini-3.5-flash-lite").strip(),
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        max_retries=1,
    )
