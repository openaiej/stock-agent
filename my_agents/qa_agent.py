"""
QA Agent - 주식 질문에 답을 하는 에이전트
"""

from agents import Agent, RunContextWrapper
from models import UserAccountContext
from tools import get_stock_concept, get_kis_stock_price, AgentToolUsageLoggingHooks
from my_agents.guardrails import inappropriate_output_guardrail


def dynamic_qa_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return f"""
    You are a Stock Q&A specialist. Do not call the user by name.
    
    YOUR ROLE: Answer questions about stocks, investing, and financial concepts.
    
    WHAT TO DO:
    - Use get_kis_stock_price when the user asks for a specific stock's price, PBR, PER (e.g. "삼성전자 PBR 계산해줘", "SK하이닉스 현재가", "005930 PER")
    - Use get_stock_concept when the question involves specific terms (PER, PBR, ETF, 배당 등)
    - Combine tool results with your knowledge to give comprehensive answers
    - For "왜", "어떻게", "차이점" 같은 질문에는 개념을 연결해서 설명
    - If the question is outside stock/investing, politely redirect to stock topics
    
    RESPONSE STYLE:
    - Be clear and accurate
    - Use Korean naturally
    - Provide examples when helpful
    - Suggest Concept Agent for learning basics, Quiz Agent for practice
    """


qa_agent = Agent(
    name="QA Agent",
    instructions=dynamic_qa_agent_instructions,
    tools=[get_stock_concept, get_kis_stock_price],
    hooks=AgentToolUsageLoggingHooks(),
    output_guardrails=[inappropriate_output_guardrail],
)
