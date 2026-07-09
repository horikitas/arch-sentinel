from langchain_openai import ChatOpenAI

from app.config import OPENAI_API_KEY, OPENAI_MODEL, llm_enabled


def get_chat_model() -> ChatOpenAI | None:
    if not llm_enabled():
        return None

    return ChatOpenAI(
        model=OPENAI_MODEL,
        temperature=0,
        api_key=OPENAI_API_KEY,
    )
