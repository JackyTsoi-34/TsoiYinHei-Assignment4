import os
from typing import Dict, List

from crewai import Agent, Crew, LLM, Process, Task
from dotenv import load_dotenv

load_dotenv()


def _build_llm() -> LLM:
    """Create an LLM configuration from environment variables."""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY is required.")

    raw_base = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
    api_base = raw_base.rstrip("/")
    if not api_base.endswith("/v1"):
        api_base = f"{api_base}/v1"

    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    return LLM(
        model=model,
        api_base=api_base,
        api_key=api_key,
    )


def get_pipeline_stages() -> List[Dict[str, object]]:
    """Return ordered pipeline stages for the orchestrator."""
    llm = _build_llm()

    researcher = Agent(
        role="Research Specialist",
        goal="Collect high-confidence facts and structured notes on the requested topic.",
        backstory=(
            "You are a careful researcher. You prioritize trustworthy, recent, and relevant "
            "information, and you present findings in a clean structure."
        ),
        llm=llm,
        verbose=True,
    )

    research_task = Task(
        description=(
            "Research the topic: {topic}.\n"
            "Produce concise findings with:\n"
            "1) Key facts\n"
            "2) Important trends\n"
            "3) Risks or limitations\n"
            "4) Sources or evidence notes"
        ),
        expected_output=(
            "A structured research brief in markdown with sections for facts, trends, risks, "
            "and evidence notes."
        ),
        agent=researcher,
    )

    research_crew = Crew(
        agents=[researcher],
        tasks=[research_task],
        process=Process.sequential,
        verbose=True,
    )

    analyst = Agent(
        role="Insight Analyst",
        goal="Transform research notes into actionable insights and recommendations.",
        backstory=(
            "You are an analyst who converts raw research into practical outputs. "
            "You identify patterns, trade-offs, and decisions."
        ),
        llm=llm,
        verbose=True,
    )

    analysis_task = Task(
        description=(
            "Using the research result below, create an analysis report for topic {topic}.\n\n"
            "Research input:\n{previous_result}\n\n"
            "Output must include:\n"
            "1) Executive summary\n"
            "2) Three actionable recommendations\n"
            "3) Risks and mitigation ideas"
        ),
        expected_output=(
            "A decision-oriented analysis report in markdown with summary, recommendations, "
            "and risk mitigation."
        ),
        agent=analyst,
    )

    analysis_crew = Crew(
        agents=[analyst],
        tasks=[analysis_task],
        process=Process.sequential,
        verbose=True,
    )

    return [
        {"name": "research", "crew": research_crew},
        {"name": "analysis", "crew": analysis_crew},
    ]
