import logging

from langchain_core.runnables import Runnable

from app.models.design_review import DesignReviewRequest
from app.models.validation import DiagramValidationLLMOutput, DiagramValidationResult
from app.prompts.diagram_validation import DIAGRAM_VALIDATION_PROMPT
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


class LLMDiagramValidator:
    """Optional LLM check that the input is a high-level architecture diagram."""

    def __init__(self) -> None:
        self._chain = self._build_chain()

    def _build_chain(self) -> Runnable | None:
        chat_model = get_chat_model()
        if chat_model is None:
            return None
        structured = chat_model.with_structured_output(DiagramValidationLLMOutput)
        return DIAGRAM_VALIDATION_PROMPT | structured

    @property
    def available(self) -> bool:
        return self._chain is not None

    def validate(self, request: DesignReviewRequest) -> DiagramValidationResult:
        if self._chain is None:
            logger.info("llm-validator: unavailable, skipping")
            return DiagramValidationResult(
                is_valid=True,
                score=100,
                reasons=["LLM validator skipped (no API key)."],
                validator="llm",
                diagram_text=request.diagram_text,
            )

        logger.info("llm-validator: calling LLM")
        result: DiagramValidationLLMOutput = self._chain.invoke(
            {
                "diagram_text": request.diagram_text or "",
                "context": request.context or "No additional context provided.",
            }
        )
        validation = DiagramValidationResult(
            is_valid=result.is_valid,
            score=result.score,
            reasons=result.reasons or [result.summary],
            validator="llm",
            diagram_text=request.diagram_text,
        )
        logger.info(
            "llm-validator: is_valid=%s score=%s",
            validation.is_valid,
            validation.score,
        )
        return validation
