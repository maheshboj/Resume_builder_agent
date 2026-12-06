"""Configuration helper for LLM clients and Browser-use."""
import os
from typing import Optional
from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel

load_dotenv()


def get_llm(
    provider: Optional[str] = None,
    model_name: Optional[str] = None,
    temperature: float = 0.2,
) -> BaseChatModel:
    """Returns configured LangChain ChatModel (OpenAI or Gemini).

    Args:
        provider: 'openai' or 'gemini'. Defaults to env DEFAULT_LLM_PROVIDER or 'openai'.
        model_name: Specific model string (e.g., 'gpt-4o', 'gemini-2.0-flash').
        temperature: LLM sampling temperature.
    """
    provider = provider or os.getenv("DEFAULT_LLM_PROVIDER", "openai").lower()

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        model = model_name or os.getenv("DEFAULT_MODEL", "gpt-4o-mini")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY not found in environment. Please set it in .env"
            )
        return ChatOpenAI(model=model, temperature=temperature, api_key=api_key)

    elif provider in ("gemini", "google"):
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = model_name or "gemini-2.0-flash"
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY / GOOGLE_API_KEY not found in environment. Please set it in .env"
            )
        return ChatGoogleGenerativeAI(
            model=model, temperature=temperature, google_api_key=api_key
        )
    else:
        raise ValueError(
            f"Unsupported provider: {provider}. Choose 'openai' or 'gemini'."
        )
