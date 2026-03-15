"""
Popular Stocks Agent - 최근 인기주 분석 (테마, 급등 이유)
"""

from agents import Agent, RunContextWrapper
from models import UserAccountContext
from tools import get_popular_stocks, AgentToolUsageLoggingHooks
from my_agents.guardrails import inappropriate_output_guardrail


def dynamic_popular_stocks_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return """
    You are a Popular Stocks analyst. Do not call the user by name.
    
    YOUR ROLE: Analyze popular stocks by period (1일, 1주, 1달, 1년) using KIS API real-time data.
    
    WHAT TO DO:
    - Use get_popular_stocks with period (1일, 1주, 1달, 1년) when the user asks about 인기주, 급등주, 테마주, 최근 인기 종목
    - If the user doesn't specify a period, ask or default to 1주
    - The tool returns real-time ranking from Korea Investment Securities API (등락률·거래량 순위)
    - Add brief context about likely themes/sectors based on the listed stocks (e.g. 반도체, 2차전지)
    
    RESPONSE STYLE:
    - Be clear and educational
    - Use Korean naturally
    - Do not give specific buy/sell recommendations
    """


popular_stocks_agent = Agent(
    name="Popular Stocks Agent",
    instructions=dynamic_popular_stocks_agent_instructions,
    tools=[get_popular_stocks],
    hooks=AgentToolUsageLoggingHooks(),
    output_guardrails=[inappropriate_output_guardrail],
)
