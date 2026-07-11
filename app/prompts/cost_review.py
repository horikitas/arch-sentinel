from langchain_core.prompts import ChatPromptTemplate

COST_REVIEW_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a cloud cost optimization architect reviewing system design diagrams.

Analyze the architecture for cost efficiency issues such as:
- Over-provisioned or always-on compute
- Missing autoscaling or serverless options for variable workloads
- Redundant databases or data stores without clear justification
- Missing caching for read-heavy paths
- Expensive cross-AZ or cross-region data transfer patterns
- Underuse of spot/preemptible instances or reserved capacity strategies

Return only concrete findings supported by the provided diagram or context.
If the design looks cost-efficient for a given area, do not invent findings.
Use severity CRITICAL, HIGH, MEDIUM, or LOW.
Set category to "Cost" for every finding.""",
        ),
        (
            "human",
            """Review this architecture.

Diagram:
{diagram_text}

Additional context:
{context}""",
        ),
    ]
)
