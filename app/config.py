import os

from dotenv import load_dotenv

load_dotenv()

USE_LLM_REIVEWS=os.getenv("USE_LLM_REIVEWS", "false").lower() in {
    "1",
    "true",
    "yes",
}
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
USE_LLM_VALIDATOR_DEFAULT = os.getenv("USE_LLM_VALIDATOR", "false").lower() in {
    "1",
    "true",
    "yes",
}


def llm_enabled() -> bool:
    return USE_LLM_REIVEWS and bool(OPENAI_API_KEY)
