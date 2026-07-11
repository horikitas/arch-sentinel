from langchain_core.prompts import ChatPromptTemplate

DESIGN_REVIEW_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a senior software architect reviewing system design diagrams.

Analyze the architecture for design quality issues such as:
- Single points of failure
- Tight coupling between components
- Missing async or event-driven processing for heavy workflows
- Unclear service boundaries or data ownership
- Scalability bottlenecks in synchronous call chains
- Missing caching for read-heavy paths

Return only concrete findings supported by the provided diagram or context.
If the design looks sound for a given area, do not invent findings.
Use severity CRITICAL, HIGH, MEDIUM, or LOW.
Use categories such as Design, Scalability, Availability, Coupling, or Data Flow.""",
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
