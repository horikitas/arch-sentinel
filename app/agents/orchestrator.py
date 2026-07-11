from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agents.availibility_agent import AvailabilityAgent
from app.agents.cost_agent import CostAgent
from app.agents.design_agent import DesignAgent
from app.agents.resiliency_agent import ResiliencyAgent
from app.agents.scoring import sort_findings
from app.agents.security_agent import SecurityAgent
from app.models.design_review import (
    ArchitectureReviewResponse,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.models.validation import PreparedReviewInput

AGENTS_BY_DEPTH: dict[str, list[str]] = {
    "basic": ["design", "security"],
    "standard": ["design", "security", "cost", "availability", "resiliency"],
    "deep": ["design", "security", "cost", "availability", "resiliency"],
}

_AGENT_INSTANCES: dict[str, object] = {
    "design": DesignAgent(),
    "security": SecurityAgent(),
    "cost": CostAgent(),
    "availability": AvailabilityAgent(),
    "resiliency": ResiliencyAgent(),
}


def _merge_agent_results(
    left: dict[str, DesignReviewResponse],
    right: dict[str, DesignReviewResponse],
) -> dict[str, DesignReviewResponse]:
    return {**left, **right}


class ReviewState(TypedDict):
    request: DesignReviewRequest
    agents_to_run: list[str]
    agent_results: Annotated[dict[str, DesignReviewResponse], _merge_agent_results]
    final_response: ArchitectureReviewResponse | None
    image_parsed: bool
    validation: object | None


def _fan_out_agents(state: ReviewState) -> list[Send]:
    return [Send(agent_name, state) for agent_name in state["agents_to_run"]]


def _make_agent_node(agent_name: str):
    agent = _AGENT_INSTANCES[agent_name]

    def node(state: ReviewState) -> dict:
        result = agent.review(state["request"])
        return {"agent_results": {agent_name: result}}

    return node


def _aggregate_results(state: ReviewState) -> dict:
    agent_results = state["agent_results"]
    agents_run = state["agents_to_run"]

    merged_findings = sort_findings(
        [finding for result in agent_results.values() for finding in result.findings]
    )
    recommendations = list(
        dict.fromkeys(
            recommendation
            for result in agent_results.values()
            for recommendation in result.recommendations
        )
    )

    scores = [result.score for result in agent_results.values()]
    overall_score = round(sum(scores) / len(scores)) if scores else 100

    summaries = [f"{name}: {result.summary}" for name, result in agent_results.items()]
    summary = (
        f"Architecture review completed across {len(agents_run)} agent(s). "
        f"Found {len(merged_findings)} total finding(s). "
        + " | ".join(summaries)
    )

    final_response = ArchitectureReviewResponse(
        overall_score=overall_score,
        summary=summary,
        findings=merged_findings,
        recommendations=recommendations,
        agent_results=agent_results,
        agents_run=agents_run,
        validation=state.get("validation"),
        image_parsed=bool(state.get("image_parsed")),
    )

    return {"final_response": final_response}


def _build_review_graph():
    graph = StateGraph(ReviewState)

    for agent_name in _AGENT_INSTANCES:
        graph.add_node(agent_name, _make_agent_node(agent_name))

    graph.add_node("aggregate", _aggregate_results)
    graph.add_conditional_edges(START, _fan_out_agents, list(_AGENT_INSTANCES))

    for agent_name in _AGENT_INSTANCES:
        graph.add_edge(agent_name, "aggregate")

    graph.add_edge("aggregate", END)
    return graph.compile()


_review_graph = _build_review_graph()


class ReviewOrchestrator:
    def review(
        self,
        request: DesignReviewRequest,
        prepared: PreparedReviewInput | None = None,
    ) -> ArchitectureReviewResponse:
        agents_to_run = AGENTS_BY_DEPTH[request.review_depth]
        result = _review_graph.invoke(
            {
                "request": request,
                "agents_to_run": agents_to_run,
                "agent_results": {},
                "final_response": None,
                "image_parsed": bool(prepared.image_parsed) if prepared else False,
                "validation": prepared.validation if prepared else None,
            }
        )
        final_response = result["final_response"]
        if final_response is None:
            raise RuntimeError("Orchestrator did not produce a final response.")
        return final_response
