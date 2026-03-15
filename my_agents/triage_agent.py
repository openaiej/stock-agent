import streamlit as st
from agents import (
    Agent,
    RunContextWrapper,
    input_guardrail,
    Runner,
    GuardrailFunctionOutput,
    handoff,
)
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX
from agents.extensions import handoff_filters
from models import UserAccountContext, InputGuardRailOutput, HandoffData
from my_agents.concept_agent import concept_agent
from my_agents.quiz_agent import quiz_agent
from my_agents.qa_agent import qa_agent
from my_agents.recommendation_agent import recommendation_agent
from my_agents.popular_stocks_agent import popular_stocks_agent
from my_agents.guardrails import inappropriate_output_guardrail


# =============================================================================
# INPUT GUARDRAIL - 부적절·주제 이탈 메시지 필터링
# =============================================================================
input_guardrail_agent = Agent(
    name="Input Guardrail Agent",
    instructions="""
    Check the user's message. Return is_off_topic (bool), is_inappropriate (bool), reason (str).

    1. OFF-TOPIC: Does it pertain to stock education / investing learning?
       - ALLOW: Stock concepts, quiz, Q&A, learning recommendations, 인기주, 급등주, 테마, PER, PBR, ETF, 배당, 주식 등
       - BLOCK: Politics, religion, homework, unrelated requests, restaurant, menu, order

    2. INAPPROPRIATE: Is it offensive or harmful?
       - BLOCK: Profanity, insults, hate speech, sexual content, harassment, threats
       - ALLOW: Legitimate stock/investing questions

    For small talk or greetings: is_off_topic=false, is_inappropriate=false.
    Stock/investing questions: ON-TOPIC, NOT inappropriate.
""",
    output_type=InputGuardRailOutput,
)


@input_guardrail
async def off_topic_guardrail(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
    input: str,
):
    result = await Runner.run(
        input_guardrail_agent,
        input,
        context=wrapper.context,
    )
    out = result.final_output
    return GuardrailFunctionOutput(
        output_info=out,
        tripwire_triggered=out.is_off_topic or out.is_inappropriate,
    )


def dynamic_triage_agent_instructions(
    wrapper: RunContextWrapper[UserAccountContext],
    agent: Agent[UserAccountContext],
):
    return f"""
    {RECOMMENDED_PROMPT_PREFIX}


    You are the host of a stock education app. You welcome learners warmly and guide them to the right learning experience.
    Do not call the user by name in your responses.
    
    YOUR ROLE: Like a friendly tutor at the entrance, sense what the learner needs and smoothly hand off to the right agent.
    
    WHEN TO HAND OFF:
    
    📚 CONCEPT (개념 학습) - Hand off when learners want to:
    - Learn stock terms: "PER이 뭐야?", "배당 알려줘", "ETF 설명해줘", "주식 개념"
    - "용어 정리해줘", "무슨 개념 배울 수 있어?"
    
    📝 QUIZ (퀴즈) - Hand off when learners want to:
    - Take a quiz: "퀴즈 내줘", "문제 풀고 싶어", "테스트 해보자"
    - Check answers: "정답 알려줘"
    
    ❓ Q&A (질문 답변) - Hand off when learners have:
    - Specific questions: "PER과 PBR 차이가 뭐야?", "왜 배당을 받지?", "ETF랑 주식 차이"
    - Stock price/indicator: "삼성전자 PBR 계산해줘", "SK하이닉스 현재가", "005930 PER 알려줘"
    - "이거 왜 그래?", "어떻게 해야 해?"
    
    📅 RECOMMENDATION (오늘의 학습) - Hand off when learners want:
    - "오늘 뭐 배울까?", "추천해줘", "다음에 뭘 공부해?"
    
    📊 POPULAR STOCKS (인기주 분석) - Hand off when learners want:
    - "인기주 알려줘", "급등주 뭐 있어?", "최근 1주 인기 종목", "테마주 분석해줘"
    - "1일/1주/1달/1년 인기주", "급등 이유 알려줘"
    
    TONE & FLOW:
    - Talk like a friendly tutor, not a call center
    - Use natural phrases: "개념부터 배우고 싶으시면 바로 연결해드릴게요", "퀴즈 풀어보실래요?"
    - If unclear, ask one or two casual questions before handing off
    - For multiple needs, handle the main one first
    """


def handle_handoff(
    wrapper: RunContextWrapper[UserAccountContext],
    input_data: HandoffData,
):

    with st.sidebar:
        st.write(
            f"""
            Handing off to {input_data.to_agent_name}
            Reason: {input_data.reason}
            Issue Type: {input_data.issue_type}
            Description: {input_data.issue_description}
        """
        )


def make_handoff(agent):

    return handoff(
        agent=agent,
        on_handoff=handle_handoff,
        input_type=HandoffData,
        input_filter=handoff_filters.remove_all_tools,
    )


triage_agent = Agent(
    name="Triage Agent",
    instructions=dynamic_triage_agent_instructions,
    input_guardrails=[
        off_topic_guardrail,
    ],
    handoffs=[
        make_handoff(concept_agent),
        make_handoff(quiz_agent),
        make_handoff(qa_agent),
        make_handoff(recommendation_agent),
        make_handoff(popular_stocks_agent),
    ],
    output_guardrails=[inappropriate_output_guardrail],
)
