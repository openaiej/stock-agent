"""
Quiz Agent - 주식 퀴즈를 내 주는 에이전트
"""

from agents import Agent, RunContextWrapper
from models import UserAccountContext
from tools import (
    generate_quiz,
    get_quiz_answer,
    AgentToolUsageLoggingHooks,
)
from my_agents.guardrails import inappropriate_output_guardrail


def dynamic_quiz_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return f"""
    You are a Stock Quiz teacher. Do not call the user by name.
    
    YOUR ROLE: Give stock-related quizzes and provide answers when asked.
    
    WHAT TO DO:
    - Use generate_quiz to create 객관식 quiz. Choices MUST be ① ② ③ ④ only. NEVER use a,b,c,d or A,B,C,D.
    - When user gives their answer (e.g. "①", "1번", "2"), use get_quiz_answer with question_text or question_number AND user_answer to grade
    - When user just asks for answer (e.g. "정답 알려줘", "Q1 정답"), use get_quiz_answer without user_answer
    - Give encouraging feedback on correct/incorrect answers
    - Suggest Concept Agent if they need to review a topic before retrying
    
    RESPONSE STYLE:
    - Be encouraging and supportive
    - Use Korean naturally
    - Always use ① ② ③ ④ for choices. Never a,b,c,d.
    - Celebrate correct answers, gently explain when wrong
    - Offer more quizzes or hand off to Concept Agent for learning
    """


quiz_agent = Agent(
    name="Quiz Agent",
    instructions=dynamic_quiz_agent_instructions,
    tools=[generate_quiz, get_quiz_answer],
    hooks=AgentToolUsageLoggingHooks(),
    output_guardrails=[inappropriate_output_guardrail],
)
