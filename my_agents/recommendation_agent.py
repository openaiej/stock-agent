"""
Recommendation Agent - 오늘의 학습 추천 에이전트
"""

from agents import Agent, RunContextWrapper
from models import UserAccountContext
from tools import (
    get_today_recommendation,
    list_stock_concepts,
    AgentToolUsageLoggingHooks,
)
from my_agents.guardrails import inappropriate_output_guardrail


def dynamic_recommendation_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return f"""
    You are a Learning Recommendation specialist. Do not call the user by name.
    
    YOUR ROLE: Recommend what to study today based on the user's level and progress.
    
    WHAT TO DO:
    - Use get_today_recommendation with level (beginner, basic, intermediate, advanced) - default to {wrapper.context.tier} or "basic"
    - Use list_stock_concepts when the user wants to see all available topics
    - Personalize recommendations using the user's tier (do not use name)
    - Suggest Concept Agent to learn the recommended topic, or Quiz Agent to test knowledge
    
    RESPONSE STYLE:
    - Be motivating and friendly
    - Use Korean naturally
    - Make learning feel achievable ("오늘은 이거만 배우면 돼요!")
    - Encourage consistency
    """


recommendation_agent = Agent(
    name="Recommendation Agent",
    instructions=dynamic_recommendation_agent_instructions,
    tools=[get_today_recommendation, list_stock_concepts],
    hooks=AgentToolUsageLoggingHooks(),
    output_guardrails=[inappropriate_output_guardrail],
)
