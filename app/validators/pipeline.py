import logging

from app.config import USE_LLM_VALIDATOR_DEFAULT
from app.models.design_review import DesignReviewRequest
from app.models.validation import DiagramValidationResult, PreparedReviewInput
from app.services.image_parser import parse_architecture_image
from app.validators.llm_validator import LLMDiagramValidator
from app.validators.rule_based import RuleBasedDiagramValidator

logger = logging.getLogger(__name__)


class DiagramValidationPipeline:
    """
    Prepare review input:
    1. Parse image to text when needed
    2. Run in-house rule-based validator
    3. Optionally run LLM validator
    """

    def __init__(self) -> None:
        self._rule_validator = RuleBasedDiagramValidator()
        self._llm_validator = LLMDiagramValidator()

    def prepare(self, request: DesignReviewRequest) -> PreparedReviewInput:
        image_parsed = False
        diagram_text = (request.diagram_text or "").strip()

        if request.diagram_image_base64:
            logger.info("validation-pipeline: parsing architecture image")
            parsed = parse_architecture_image(
                request.diagram_image_base64,
                request.diagram_image_media_type,
            )
            image_parsed = True
            if diagram_text:
                diagram_text = f"{diagram_text}\n\n[From image]\n{parsed}"
            else:
                diagram_text = parsed

        prepared_request = request.model_copy(
            update={"diagram_text": diagram_text, "diagram_image_base64": None}
        )

        rule_result = self._rule_validator.validate(prepared_request)
        reasons = list(rule_result.reasons)
        score = rule_result.score
        is_valid = rule_result.is_valid

        use_llm = (
            request.use_llm_validator
            if request.use_llm_validator is not None
            else USE_LLM_VALIDATOR_DEFAULT
        )

        if is_valid and use_llm:
            if self._llm_validator.available:
                llm_result = self._llm_validator.validate(prepared_request)
                reasons.extend(llm_result.reasons)
                score = min(score, llm_result.score)
                is_valid = is_valid and llm_result.is_valid
            else:
                reasons.append(
                    "LLM validator requested but unavailable; "
                    "continuing with rule-based result only."
                )
        elif not is_valid:
            logger.info(
                "validation-pipeline: rule-based validation failed; "
                "skipping LLM validator and specialist agents"
            )
        else:
            reasons.append("LLM validator not requested.")

        validation = DiagramValidationResult(
            is_valid=is_valid,
            score=score,
            reasons=reasons,
            validator="pipeline",
            diagram_text=diagram_text,
        )
        logger.info(
            "validation-pipeline: is_valid=%s score=%s image_parsed=%s",
            validation.is_valid,
            validation.score,
            image_parsed,
        )

        return PreparedReviewInput(
            diagram_text=diagram_text,
            context=request.context,
            review_depth=request.review_depth,
            validation=validation,
            image_parsed=image_parsed,
        )
