import os

import dotenv

dotenv.load_dotenv()
from openai import OpenAI
import asyncio
import streamlit as st
from agents import (
    Runner,
    SQLiteSession,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)
from models import UserAccountContext
from my_agents.triage_agent import triage_agent

# 로컬: .env / 배포: Streamlit secrets.toml
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        pass
if not api_key:
    raise ValueError("OPENAI_API_KEY를 .env 또는 .streamlit/secrets.toml에 설정해주세요.")
os.environ["OPENAI_API_KEY"] = api_key
client = OpenAI(api_key=api_key)

# 한국투자증권 API (선택) - PBR/PER 조회 시 사용
for key in ("KIS_APP_KEY", "KIS_APP_SECRET", "KIS_USE_DEMO"):
    if not os.getenv(key):
        try:
            val = st.secrets.get(key)
            if val is not None:
                os.environ[key] = str(val)
        except Exception:
            pass

user_account_ctx = UserAccountContext(
    customer_id=1,
    name="human",
    tier="basic",
)


if "session" not in st.session_state:
    st.session_state["session"] = SQLiteSession(
        "chat-history",
        "stock-edu-memory.db",
    )
session = st.session_state["session"]

if "agent" not in st.session_state:
    st.session_state["agent"] = triage_agent


WELCOME_MESSAGE = """
안녕하세요! 👋 **주식 교육 앱**에 오신 걸 환영해요.
아래 예시 질문 버튼을 누르거나, 입력창에 궁금한 걸 적어보세요!
"""

# 채팅입력창 위 예시 질문 버튼
QUICK_QUESTIONS = [
    ("📚 PER이 뭐야?", "PER이 뭐야?"),
    ("📚 배당 알려줘", "배당 알려줘"),
    ("📝 퀴즈 내줘", "퀴즈 내줘"),
    ("❓ 삼성전자 PBR", "삼성전자 PBR 계산해줘"),
    ("❓ PER과 PBR 차이", "PER과 PBR 차이가 뭐야?"),
    ("📅 오늘 뭐 배울까?", "오늘 뭐 배울까?"),
    ("📊 최근 1주 인기주", "최근 1주 인기주 알려줘"),
]


async def paint_history():
    messages = await session.get_items()
    if not messages:
        with st.chat_message("ai"):
            st.markdown(WELCOME_MESSAGE)
        return
    for message in messages:
        if "role" in message:
            with st.chat_message(message["role"]):
                if message["role"] == "user":
                    st.write(message["content"])
                else:
                    if message["type"] == "message":
                        st.write(message["content"][0]["text"].replace("$", "\$"))


async def run_agent(message):

    with st.chat_message("ai"):
        text_placeholder = st.empty()
        response = ""

        st.session_state["text_placeholder"] = text_placeholder

        try:

            stream = Runner.run_streamed(
                st.session_state["agent"],
                message,
                session=session,
                context=user_account_ctx,
            )

            async for event in stream.stream_events():
                if event.type == "raw_response_event":

                    if event.data.type == "response.output_text.delta":
                        response += event.data.delta
                        text_placeholder.write(response.replace("$", "\$"))

                elif event.type == "agent_updated_stream_event":

                    if st.session_state["agent"].name != event.new_agent.name:
                        
                        st.write(f"🤖 {st.session_state['agent'].name} → {event.new_agent.name}로 연결됨")

                        st.session_state["agent"] = event.new_agent

                        text_placeholder = st.empty()

                        st.session_state["text_placeholder"] = text_placeholder
                        response = ""

        except InputGuardrailTripwireTriggered:
            st.write("주식·투자 학습 관련해서만 도와드릴 수 있어요.")
        except OutputGuardrailTripwireTriggered:
            st.write("죄송해요, 적절한 응답을 찾지 못했어요. 다시 시도해주세요.")


asyncio.run(paint_history())

if "pending_message" in st.session_state:
    message = st.session_state.pop("pending_message")
    with st.chat_message("human"):
        st.write(message)
    asyncio.run(run_agent(message))

# 입력란 (human 메시지·응답 아래, 항상 맨 아래에 표시)
message = None
with st.expander("💡 예시 질문", expanded=False):
    cols = st.columns(2)
    for i, (label, q) in enumerate(QUICK_QUESTIONS):
        if cols[i % 2].button(label, key=f"quick_q_{i}"):
            message = q
            break

chat_msg = st.chat_input("주식 개념·퀴즈·질문·오늘의 학습 추천")
if message is None:
    message = chat_msg

if message:
    st.session_state["pending_message"] = message
    st.rerun()
    with st.chat_message("human"):
        st.write(message)
    asyncio.run(run_agent(message))


with st.sidebar:
    reset = st.button("Reset memory")
    if reset:
        asyncio.run(session.clear_session())
    st.write(asyncio.run(session.get_items()))