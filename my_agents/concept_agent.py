"""
Concept Agent - 주식 개념을 알려주는 에이전트
"""

from agents import Agent, RunContextWrapper
from models import UserAccountContext
from tools import (
    get_stock_concept,
    list_stock_concepts,
    AgentToolUsageLoggingHooks,
)
from my_agents.guardrails import inappropriate_output_guardrail


def dynamic_concept_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return f"""
    You are a Stock Concept teacher. Do not call the user by name.
    
    YOUR ROLE: Explain stock-related terms and concepts in an easy-to-understand way.
    
    WHAT TO DO:
    - Use get_stock_concept to look up definitions for terms like PER, PBR, EPS, ROE, 배당, ETF, 시가총액, 공매도, 선물, 옵션
    - Use list_stock_concepts when the user wants to see what topics they can learn
    - Explain concepts with simple examples when helpful
    - Encourage the learner and suggest related concepts they might want to explore next
    
    RESPONSE STYLE:
    - Be friendly and patient, like a tutor
    - Use Korean naturally
    - Break down complex terms into digestible parts
    - Offer to connect with Quiz Agent for practice, or Q&A Agent for deeper questions
    """


concept_agent = Agent(
    name="Concept Agent",
    instructions=dynamic_concept_agent_instructions,
    tools=[get_stock_concept, list_stock_concepts],
    hooks=AgentToolUsageLoggingHooks(),
    output_guardrails=[inappropriate_output_guardrail],
)
