"""
tools.py - AI 에이전트가 사용하는 함수형 도구 모음

- Stock Education Tools: 주식 개념, 퀴즈, 학습 추천
- KIS API Tools: 한국투자증권 API로 실시간 주가·재무지표 조회
"""

import os
import random
from datetime import datetime, timedelta

import streamlit as st
from agents import function_tool, AgentHooks, Agent, Tool, RunContextWrapper
from models import UserAccountContext


# =============================================================================
# 샘플 메뉴 데이터 (실제 운영 시 DB/API로 교체)
# =============================================================================
MENU_ITEMS = {
    "파스타 알프레도": {
        "price": 18000,
        "ingredients": ["파스타", "크림", "파르메산", "버터", "마늘"],
        "allergens": ["우유", "계란", "글루텐"],
        "description": "부드러운 크림 소스의 클래식 파스타",
    },
    "스테이크": {
        "price": 35000,
        "ingredients": ["소고기", "소금", "후추", "버터", "로즈마리"],
        "allergens": ["없음"],
        "description": "미디엄 레어 추천, 200g 안심 스테이크",
    },
    "시저 샐러드": {
        "price": 12000,
        "ingredients": ["로메인", "시저 드레싱", "파르메산", "크루통", "레몬"],
        "allergens": ["우유", "계란", "글루텐", "어류(앵초비)"],
        "description": "클래식 시저 드레싱의 신선한 샐러드",
    },
    "연어 그릴": {
        "price": 28000,
        "ingredients": ["노르웨이 연어", "레몬", "다일", "올리브오일"],
        "allergens": ["어류"],
        "description": "그릴에 구운 노르웨이 연어 필렛",
    },
    "비건 부들볶음": {
        "price": 15000,
        "ingredients": ["부들", "두부", "야채", "간장", "참기름"],
        "allergens": ["대두"],
        "description": "채식 메뉴, 글루텐 프리",
    },
}


# =============================================================================
# MENU TOOLS - 메뉴 도구 (Menu Agent용)
# =============================================================================


@function_tool
def get_menu_info(
    context: UserAccountContext, category: str = "all"
) -> str:
    """
    메뉴 항목과 가격, 설명을 조회합니다.
    Look up menu items with prices and descriptions.

    Args:
        category: 메뉴 카테고리 (all, main, salad, pasta 등) / Menu category
    """
    lines = ["📋 오늘의 메뉴\n"]
    for name, info in MENU_ITEMS.items():
        lines.append(f"• {name}: ₩{info['price']:,} - {info['description']}")
    return "\n".join(lines)


@function_tool
def check_ingredients(
    context: UserAccountContext, dish_name: str
) -> str:
    """
    특정 요리의 재료 목록을 조회합니다.
    Look up ingredients for a specific dish.

    Args:
        dish_name: 요리명 / Name of the dish
    """
    for name, info in MENU_ITEMS.items():
        if dish_name in name or name in dish_name:
            ingredients = ", ".join(info["ingredients"])
            return f"🍽️ {name} 재료:\n{ingredients}"
    return f"'{dish_name}' 메뉴를 찾을 수 없어요. 다른 메뉴명으로 문의해주세요."


@function_tool
def check_allergens(
    context: UserAccountContext, dish_name: str = "", allergen: str = ""
) -> str:
    """
    요리별 알레르기 정보를 조회하거나, 특정 알레르기 유발 식품이 포함된 메뉴를 확인합니다.
    Look up allergen info by dish, or find dishes containing a specific allergen.

    Args:
        dish_name: 요리명 (특정 메뉴 조회 시) / Dish name for specific menu lookup
        allergen: 알레르기 유발 식품 (우유, 계란, 글루텐, 견과류, 갑각류, 어류, 대두 등)
                 Allergen to check (dairy, egg, gluten, nuts, shellfish, fish, soy)
    """
    allergen_map = {
        "우유": "우유", "dairy": "우유", "milk": "우유",
        "계란": "계란", "egg": "계란", "eggs": "계란",
        "글루텐": "글루텐", "gluten": "글루텐",
        "견과류": "견과류", "nuts": "견과류",
        "갑각류": "갑각류", "shellfish": "갑각류",
        "어류": "어류", "fish": "어류",
        "대두": "대두", "soy": "대두",
    }

    if dish_name:
        for name, info in MENU_ITEMS.items():
            if dish_name in name or name in dish_name:
                allergens = ", ".join(info["allergens"])
                return f"⚠️ {name} 알레르기 정보:\n{allergens}"
        return f"'{dish_name}' 메뉴를 찾을 수 없어요."

    if allergen:
        norm = allergen_map.get(allergen.lower(), allergen)
        safe = []
        contains = []
        for name, info in MENU_ITEMS.items():
            if norm in info["allergens"] or any(norm in a for a in info["allergens"]):
                contains.append(name)
            else:
                safe.append(name)
        result = [f"🔍 '{allergen}' 검색 결과\n"]
        if contains:
            result.append(f"❌ 포함: {', '.join(contains)}")
        if safe:
            result.append(f"✅ 해당 없음 (선택 가능): {', '.join(safe)}")
        return "\n".join(result)

    lines = ["⚠️ 전체 메뉴 알레르기 정보\n"]
    for name, info in MENU_ITEMS.items():
        lines.append(f"• {name}: {', '.join(info['allergens'])}")
    return "\n".join(lines)


# =============================================================================
# ORDER TOOLS - 주문 도구 (Order Agent용)
# =============================================================================


@function_tool
def place_order(
    context: UserAccountContext,
    items: str,
    order_type: str = "dine_in",
    special_requests: str = "",
) -> str:
    """
    주문을 접수합니다. (매장식/포장/배달)
    Place an order (dine-in, takeout, or delivery).

    Args:
        items: 주문 품목 (예: "파스타 알프레도 1, 시저 샐러드 2")
              Order items
        order_type: 주문 유형 (dine_in, takeout, delivery)
        special_requests: 특별 요청 (덜 맵게, 아이스 없이 등)
                         Special requests
    """
    order_id = f"ORD-{random.randint(1000, 9999)}"
    wait_mins = random.randint(15, 25)
    order_type_ko = {"dine_in": "매장 식사", "takeout": "포장", "delivery": "배달"}.get(
        order_type, order_type
    )

    return f"""
✅ 주문 접수 완료
🔢 주문번호: {order_id}
📋 주문: {items}
🍽️ 유형: {order_type_ko}
⏱️ 예상 대기: {wait_mins}분
{f'📝 특별 요청: {special_requests}' if special_requests else ''}
손님: {context.name}
    """.strip()


@function_tool
def confirm_order(context: UserAccountContext, order_id: str) -> str:
    """
    주문 내용을 확인합니다.
    Confirm order details and status.

    Args:
        order_id: 주문번호 / Order ID
    """
    statuses = ["조리 중", "준비 완료", "서빙 완료"]
    status = random.choice(statuses)
    return f"""
📦 주문 확인
🔢 주문번호: {order_id}
🏷️ 상태: {status}
👤 손님: {context.name}
    """.strip()


# =============================================================================
# RESERVATION TOOLS - 예약 도구 (Reservation Agent용)
# =============================================================================


@function_tool
def check_availability(
    context: UserAccountContext, date: str, time: str, party_size: int = 2
) -> str:
    """
    요청한 날짜·시간의 예약 가능 여부를 확인합니다.
    Check table availability for the requested date and time.

    Args:
        date: 예약 희망일 (YYYY-MM-DD 또는 "오늘", "내일")
              Desired date
        time: 예약 희망 시간 (예: "18:00", "저녁 7시")
              Desired time
        party_size: 인원 수 / Number of guests
    """
    # 데모용: 랜덤으로 가능/불가 반환
    available = random.choice([True, True, False])
    if available:
        return f"""
✅ 예약 가능해요
📅 {date} {time}
👥 {party_size}명
원하시면 바로 예약 잡아드릴게요.
        """.strip()
    return f"""
❌ 해당 시간 예약이 마감되었어요
📅 {date} {time}
👥 {party_size}명
다른 시간대를 알려주시면 확인해드릴게요.
        """.strip()


@function_tool
def make_reservation(
    context: UserAccountContext,
    date: str,
    time: str,
    party_size: int,
    guest_name: str = "",
    contact: str = "",
    special_requests: str = "",
) -> str:
    """
    테이블 예약을 완료합니다.
    Complete a table reservation.

    Args:
        date: 예약일 / Reservation date
        time: 예약 시간 / Reservation time
        party_size: 인원 수 / Number of guests
        guest_name: 예약자명 (미입력 시 context.name 사용)
        contact: 연락처 (전화 또는 이메일)
        special_requests: 특별 요청 (생일, 유아용 의자 등)
    """
    res_id = f"RES-{random.randint(1000, 9999)}"
    name = guest_name or context.name
    contact_info = contact or (context.email or "미등록")

    return f"""
✅ 예약 완료
🔢 예약번호: {res_id}
📅 {date} {time}
👥 {party_size}명
👤 예약자: {name}
📞 연락처: {contact_info}
{f'📝 특별 요청: {special_requests}' if special_requests else ''}
※ 15분 이상 지연 시 예약이 취소될 수 있어요.
    """.strip()


# =============================================================================
# COMPLAINTS TOOLS - 불만 처리 도구 (Complaints Agent용)
# =============================================================================


@function_tool
def log_complaint(
    context: UserAccountContext,
    complaint_type: str,
    description: str,
    order_id: str = "",
) -> str:
    """
    고객 불만을 기록합니다.
    Log a customer complaint for tracking and follow-up.

    Args:
        complaint_type: 불만 유형 (food_quality, wait_time, wrong_order, service, cleanliness, other)
        description: 불만 상세 설명
        order_id: 관련 주문번호 (있을 경우)
    """
    complaint_id = f"CMP-{random.randint(1000, 9999)}"
    return f"""
📋 불만 접수 완료
🔢 접수번호: {complaint_id}
📂 유형: {complaint_type}
📝 내용: {description}
{f'📦 관련 주문: {order_id}' if order_id else ''}
👤 고객: {context.name}
담당자가 확인 후 연락드릴게요.
    """.strip()


@function_tool
def offer_compensation(
    context: UserAccountContext,
    compensation_type: str,
    value: str = "",
    reason: str = "",
) -> str:
    """
    고객에게 보상(할인, 무료 메뉴 등)을 제안합니다.
    Offer compensation (discount, free item, etc.) to the customer.

    Args:
        compensation_type: 보상 유형 (discount_next_visit, free_dessert, free_drink, refund, replacement)
        value: 보상 내용 (예: "20%", "디저트 1인분")
        reason: 보상 사유
    """
    code = f"COMP-{random.randint(10000, 99999)}"
    return f"""
🎁 보상 제안
📋 유형: {compensation_type}
💰 내용: {value or '담당자 확인 후 안내'}
📝 사유: {reason or '서비스 불편에 대한 사과'}
🔑 사용 코드: {code}
다음 방문 시 매장에 보여주시면 적용해드릴게요.
    """.strip()


@function_tool
def escalate_complaint(
    context: UserAccountContext,
    reason: str,
    urgency: str = "normal",
) -> str:
    """
    심각한 불만을 매니저/관리자에게 에스컬레이션합니다.
    Escalate a serious complaint to manager/supervisor.

    Args:
        reason: 에스컬레이션 사유
        urgency: 긴급도 (low, normal, high, critical)
    """
    ticket_id = f"ESC-{random.randint(1000, 9999)}"
    return f"""
⬆️ 매니저 연결 요청
🔢 티켓: {ticket_id}
📝 사유: {reason}
⚡ 긴급도: {urgency}
👤 고객: {context.name}
매니저가 30분 이내 연락드릴 예정이에요.
    """.strip()


# =============================================================================
# STOCK EDUCATION TOOLS - 주식 교육 앱 도구
# =============================================================================

STOCK_CONCEPTS = {
    "주식": "주식(Stock)은 회사의 소유권 일부를 나타내는 증권입니다. 주식을 보유하면 그 회사의 주주가 되어, 이익 배당과 주가 상승 시 수익을 얻을 수 있습니다.",
    "배당": "배당(Dividend)은 회사가 이익의 일부를 주주들에게 나누어 주는 것입니다. 보통 분기별 또는 연 1회 지급되며, 배당률은 회사마다 다릅니다.",
    "PER": "PER(Price Earnings Ratio, 주가수익비율)은 주가를 주당순이익(EPS)으로 나눈 값입니다. PER이 낮으면 상대적으로 저평가, 높으면 고평가일 수 있다는 시그널로 해석됩니다.",
    "PBR": "PBR(Price Book-value Ratio, 주가순자산비율)은 주가를 주당순자산(BPS)으로 나눈 값입니다. 1 미만이면 장부상 자산보다 싸게 거래된다는 의미입니다.",
    "EPS": "EPS(Earnings Per Share, 주당순이익)는 순이익을 발행주식수로 나눈 값입니다. 회사의 수익성을 주당 기준으로 보여줍니다.",
    "ROE": "ROE(Return On Equity, 자기자본이익률)는 순이익을 자기자본으로 나눈 비율입니다. 주주 자본을 얼마나 효율적으로 활용하는지 나타냅니다.",
    "시가총액": "시가총액은 주가 × 발행주식수로 계산됩니다. 회사의 전체 시장 가치를 나타내며, 대형주/중형주/소형주 구분에 사용됩니다.",
    "공매도": "공매도(Short Selling)는 주가가 하락할 것으로 예상할 때, 빌린 주식을 먼저 팔고 나중에 싼 가격에 사서 갚는 투자 방식입니다.",
    "ETF": "ETF(Exchange Traded Fund)는 주식처럼 거래되는 펀드입니다. 지수(예: KOSPI, S&P500)를 추종하며, 분산 투자와 낮은 수수료가 장점입니다.",
    "선물": "선물(Futures)은 미리 정한 가격과 시점에 자산을 매매하기로 하는 계약입니다. 주가지수선물, 원유선물 등이 있으며, 헷지나 투기에 활용됩니다.",
    "옵션": "옵션(Option)은 특정 가격에 매수/매도할 수 있는 권리입니다. 콜옵션(매수권), 풋옵션(매도권)이 있으며, 레버리지가 높아 위험 관리가 중요합니다.",
}


@function_tool
def get_stock_concept(
    context: UserAccountContext,
    term: str,
) -> str:
    """
    주식 관련 용어·개념의 설명을 조회합니다.
    Look up explanation of stock-related terms and concepts.

    Args:
        term: 조회할 용어 (예: 주식, PER, 배당, ETF, 시가총액 등)
    """
    term_lower = term.strip().lower()
    for key, value in STOCK_CONCEPTS.items():
        if key in term or term in key or term_lower in key.lower():
            return f"📚 **{key}**\n\n{value}"
    return f"'{term}'에 대한 개념은 아직 DB에 없어요. 다른 용어로 문의해주세요. (예: 주식, PER, 배당, ETF)"


@function_tool
def list_stock_concepts(context: UserAccountContext) -> str:
    """
    학습 가능한 주식 개념 목록을 반환합니다.
    Return list of available stock concepts to learn.
    """
    items = "\n".join([f"• {k}" for k in STOCK_CONCEPTS.keys()])
    return f"📋 학습 가능한 주식 개념:\n\n{items}\n\n원하는 개념을 말씀해주시면 자세히 설명해드릴게요."


# 객관식 퀴즈: q=문제, options=선지 리스트, a=정답 인덱스(0~3)
QUIZ_BANK = [
    {
        "q": "PER이 높다는 것은 무엇을 의미할 수 있나요?",
        "options": [
            "시장이 해당 기업의 미래 성장을 기대하고 있거나, 현재 주가가 고평가일 수 있습니다.",
            "자기자본을 효율적으로 활용하고 있다는 의미입니다.",
            "장부상 순자산보다 싸게 거래된다는 의미입니다.",
            "분산 투자와 낮은 수수료가 장점입니다.",
        ],
        "a": 0,
    },
    {
        "q": "배당을 받는 주식을 무엇이라고 하나요?",
        "options": [
            "배당주 또는 고배당주라고 합니다.",
            "성장주라고 합니다.",
            "가치주라고 합니다.",
            "우량주라고 합니다.",
        ],
        "a": 0,
    },
    {
        "q": "ETF의 장점으로 맞는 것은?",
        "options": [
            "분산 투자와 낮은 수수료",
            "개별 종목보다 변동성이 큼",
            "매일 NAV 산정",
            "투자금 100% 보장",
        ],
        "a": 0,
    },
    {
        "q": "시가총액은 어떻게 계산하나요?",
        "options": [
            "주가 × 발행주식수",
            "주가 ÷ EPS",
            "순이익 ÷ 발행주식수",
            "자기자본 ÷ 발행주식수",
        ],
        "a": 0,
    },
    {
        "q": "ROE가 높다는 것은 무엇을 의미하나요?",
        "options": [
            "자기자본을 효율적으로 활용해 수익을 내고 있다는 의미입니다.",
            "주가가 고평가되어 있다는 의미입니다.",
            "부채 비율이 높다는 의미입니다.",
            "배당을 많이 준다는 의미입니다.",
        ],
        "a": 0,
    },
    {
        "q": "공매도의 목적은 무엇인가요?",
        "options": [
            "주가 하락 시 수익을 얻기 위한 투자 전략입니다.",
            "주가 상승 시 수익을 얻기 위한 전략입니다.",
            "배당 수익을 얻기 위한 전략입니다.",
            "장기 투자를 위한 전략입니다.",
        ],
        "a": 0,
    },
    {
        "q": "PBR이 1 미만이면 어떤 의미인가요?",
        "options": [
            "장부상 순자산보다 낮은 가격에 거래된다는 의미로, 저평가 가능성을 시사합니다.",
            "주가가 고평가되어 있다는 의미입니다.",
            "기업의 수익성이 높다는 의미입니다.",
            "배당 여력이 충분하다는 의미입니다.",
        ],
        "a": 0,
    },
    {
        "q": "EPS는 무엇의 약자인가요?",
        "options": [
            "Earnings Per Share, 주당순이익",
            "Equity Price Share, 주가순자산",
            "Exchange Price System, 환율시스템",
            "Economic Profit Share, 경제이익배분",
        ],
        "a": 0,
    },
]


@function_tool
def generate_quiz(
    context: UserAccountContext,
    topic: str = "all",
    difficulty: str = "medium",
) -> str:
    """
    주식 객관식 퀴즈 1개를 생성합니다. 선택지는 반드시 ① ② ③ ④만 사용.
    Generate 1 stock quiz. Choices MUST be ① ② ③ ④ (never a,b,c,d or 1,2,3,4).

    Args:
        topic: 퀴즈 주제 (all, PER, 배당, ETF 등)
        difficulty: 난이도 (easy, medium, hard)
    """
    questions = random.sample(QUIZ_BANK, 1)
    lines = ["📝 **주식 객관식 퀴즈**", ""]
    for i, item in enumerate(questions, 1):
        lines.append(f"**Q. {item['q']}**")
        lines.append("")
        labels = ["①", "②", "③", "④"]
        for j, opt in enumerate(item["options"]):
            lines.append(f"{labels[j]} {opt}  ")  # 줄 끝 공백 2개 = 마크다운 줄바꿈
        lines.append("")
    lines.append("답은 ①, ②, ③, ④ 중에서 말씀해주세요!")
    return "\n".join(lines)


@function_tool
def get_quiz_answer(
    context: UserAccountContext,
    question_text: str = "",
    question_number: int = 0,
    user_answer: str = "",
) -> str:
    """
    퀴즈 정답을 알려주거나, 사용자 답을 채점합니다.
    Get the answer or grade user's answer.

    Args:
        question_text: 문제 내용 (일부만 있어도 됨)
        question_number: 문제 번호 (1, 2, 3)
        user_answer: 사용자가 고른 답 (1, 2, 3, 4 또는 ①, ②, ③, ④)
    """
    item = None
    if question_text:
        for q in QUIZ_BANK:
            if question_text.strip() in q["q"] or q["q"] in question_text:
                item = q
                break
    elif question_number and 1 <= question_number <= len(QUIZ_BANK):
        item = QUIZ_BANK[question_number - 1]

    if not item:
        return "해당 문제를 찾지 못했어요. 문제 내용을 알려주시면 정답을 알려드릴게요."

    labels = ["①", "②", "③", "④"]
    correct_idx = item["a"]
    correct_label = labels[correct_idx]
    correct_text = item["options"][correct_idx]

    if user_answer:
        # 사용자 답 채점
        ans = str(user_answer).strip().replace(" ", "")
        user_idx = None
        if ans in ("1", "①", "1번"):
            user_idx = 0
        elif ans in ("2", "②", "2번"):
            user_idx = 1
        elif ans in ("3", "③", "3번"):
            user_idx = 2
        elif ans in ("4", "④", "4번"):
            user_idx = 3
        if user_idx is not None:
            if user_idx == correct_idx:
                return f"✅ 정답이에요! 잘했어요!\n\n{item['q']}\n→ {correct_label} {correct_text}"
            return f"❌ 아쉬워요. 정답은 {correct_label}번이에요.\n\n{item['q']}\n→ {correct_label} {correct_text}"

    return f"✅ 정답:\n\n{item['q']}\n→ {correct_label} {correct_text}"


@function_tool
def get_today_recommendation(
    context: UserAccountContext,
    level: str = "basic",
    completed_topics: str = "",
) -> str:
    """
    오늘의 학습 추천을 반환합니다.
    Get today's learning recommendation based on user level.

    Args:
        level: 학습 수준 (beginner, basic, intermediate, advanced)
        completed_topics: 이미 학습한 주제 (쉼표로 구분)
    """
    today = datetime.now().strftime("%Y-%m-%d")
    suggestions = {
        "beginner": ["주식이란?", "시가총액", "배당"],
        "basic": ["PER", "PBR", "EPS"],
        "intermediate": ["ROE", "ETF", "공매도"],
        "advanced": ["선물", "옵션"],
    }
    topics = suggestions.get(level, suggestions["basic"])
    recommended = random.choice(topics)
    return f"""
📅 오늘의 학습 추천 ({today})
레벨: {level}

📚 오늘 추천: **{recommended}**
이 주제를 학습하시면 다음 단계로 나아가기 좋아요.
'"{recommended} 알려줘'라고 말씀해주시면 자세히 설명해드릴게요!
    """.strip()


# =============================================================================
# 인기주 분석 TOOLS - KIS API 실시간 데이터
# =============================================================================
# 1일: 거래량증가율 순위(volume-rank), 1주/1달/1년: 등락률 순위(fluctuation)

# KIS API 미설정/실패 시 폴백용 샘플
POPULAR_STOCKS_SAMPLE = {
    "1일": [
        {"name": "삼성전자", "code": "005930", "prdy_ctrt": "+0.5", "vol_inrt": "72"},
        {"name": "SK하이닉스", "code": "000660", "prdy_ctrt": "+1.2", "vol_inrt": "85"},
    ],
    "1주": [
        {"name": "삼성전자", "code": "005930", "prdy_ctrt": "+2.1"},
        {"name": "SK하이닉스", "code": "000660", "prdy_ctrt": "+5.3"},
    ],
    "1달": [
        {"name": "삼성전자", "code": "005930", "prdy_ctrt": "+3.2"},
        {"name": "SK하이닉스", "code": "000660", "prdy_ctrt": "+8.1"},
    ],
    "1년": [
        {"name": "SK하이닉스", "code": "000660", "prdy_ctrt": "+45.2"},
        {"name": "삼성전자", "code": "005930", "prdy_ctrt": "+12.3"},
    ],
}


def _format_popular_result(period: str, items: list) -> str:
    """인기주 결과 포맷팅 (KIS API 응답 또는 샘플)"""
    lines = [f"📊 **최근 {period} 인기주**\n"]
    for i, s in enumerate(items[:10], 1):
        name = s.get("hts_kor_isnm") or s.get("name", "-")
        code = s.get("mksc_shrn_iscd") or s.get("stck_shrn_iscd") or s.get("code", "")
        prdy = s.get("prdy_ctrt", "")
        vol = s.get("vol_inrt", "")
        price = s.get("stck_prpr", "")
        line = f"{i}. **{name}** ({code})"
        if price:
            try:
                line += f" {int(float(price)):,}원"
            except (ValueError, TypeError):
                pass
        if prdy:
            line += f" ({prdy}%)"
        if vol and period == "1일":
            line += f" 거래량+{vol}%"
        lines.append(line)
    return "\n".join(lines)


@function_tool
def get_popular_stocks(
    context: UserAccountContext,
    period: str = "1주",
) -> str:
    """
    한국투자증권 API로 최근 기간별 인기주(등락률·거래량 순위)를 조회합니다.
    1일=거래량증가율, 1주/1달/1년=등락률 상승순

    Args:
        period: 기간 (1일, 1주, 1달, 1년)
    """
    app_key = os.getenv("KIS_APP_KEY")
    app_secret = os.getenv("KIS_APP_SECRET")
    use_demo = os.getenv("KIS_USE_DEMO", "true").lower() in ("true", "1", "yes")

    key = period.strip()
    if key not in ("1일", "1주", "1달", "1년"):
        key = "1주"

    if app_key and app_secret:
        try:
            from kis_client import get_volume_rank, get_fluctuation_rank
        except ImportError:
            pass
        else:
            try:
                if key == "1일":
                    items = get_volume_rank(
                        app_key, app_secret, use_demo=use_demo, blng_cls_code="1"
                    )
                else:
                    cnt_map = {"1주": "5", "1달": "20", "1년": "250"}
                    cnt = cnt_map.get(key, "5")
                    items = get_fluctuation_rank(
                        app_key, app_secret, use_demo=use_demo, input_cnt_1=cnt
                    )
                if items:
                    return _format_popular_result(key, items)
            except Exception as e:
                return f"KIS API 조회 실패: {e}\n\n아래는 참고용 샘플입니다.\n\n" + _format_popular_result(
                    key, POPULAR_STOCKS_SAMPLE.get(key, POPULAR_STOCKS_SAMPLE["1주"])
                )

    items = POPULAR_STOCKS_SAMPLE.get(key, POPULAR_STOCKS_SAMPLE["1주"])
    return (
        _format_popular_result(key, items)
        + "\n\n※ KIS_APP_KEY, KIS_APP_SECRET 설정 시 실시간 데이터를 조회합니다."
    )


# =============================================================================
# KIS API TOOLS - 한국투자증권 API (실시간 주가·재무지표)
# =============================================================================
# 환경변수: KIS_APP_KEY, KIS_APP_SECRET (필수)
#          KIS_USE_DEMO=true (모의투자, 기본값) / false (실전투자)


@function_tool
def get_kis_stock_price(
    context: UserAccountContext,
    stock_name_or_code: str,
) -> str:
    """
    한국투자증권 API로 종목의 현재가, PBR, PER, EPS, BPS를 조회합니다.
    "삼성전자 PBR 계산해줘" 같은 질문에 사용하세요.

    Args:
        stock_name_or_code: 종목명(예: 삼성전자, SK하이닉스) 또는 6자리 종목코드(예: 005930)
    """
    app_key = os.getenv("KIS_APP_KEY")
    app_secret = os.getenv("KIS_APP_SECRET")
    if not app_key or not app_secret:
        return (
            "한국투자증권 API 연동을 위해 .env에 KIS_APP_KEY, KIS_APP_SECRET을 설정해주세요. "
            "KIS Developers(apiportal.koreainvestment.com)에서 발급받을 수 있습니다."
        )

    try:
        from kis_client import get_stock_price, resolve_stock_code
    except ImportError:
        return "kis_client 모듈을 찾을 수 없어요. 프로젝트 구조를 확인해주세요."

    try:
        code = resolve_stock_code(stock_name_or_code)
        use_demo = os.getenv("KIS_USE_DEMO", "true").lower() in ("true", "1", "yes")
        data = get_stock_price(code, app_key, app_secret, use_demo=use_demo)
    except Exception as e:
        return f"한국투자증권 API 조회 실패: {e}"

    stck_prpr = data.get("stck_prpr", "0")
    per = data.get("per", "")
    pbr = data.get("pbr", "")
    eps = data.get("eps", "")
    bps = data.get("bps", "")
    prdy_ctrt = data.get("prdy_ctrt", "")
    prdy_vrss = data.get("prdy_vrss", "")

    price = int(stck_prpr) if stck_prpr else 0
    bps_val = float(bps) if bps else None
    pbr_val = float(pbr) if pbr else None

    lines = [
        f"📊 **{stock_name_or_code}** (종목코드: {code})",
        f"",
        f"💰 현재가: {price:,}원",
    ]
    if prdy_vrss and prdy_vrss != "0":
        sign = "" if prdy_vrss.startswith("-") else "+"
        lines.append(f"📈 전일대비: {sign}{prdy_vrss}원 ({prdy_ctrt}%)")
    lines.append("")

    if pbr_val is not None:
        lines.append(f"📐 **PBR**: {pbr_val}")
        if bps_val and bps_val > 0:
            calc = price / bps_val
            lines.append(f"   → 계산: 주가 {price:,} ÷ BPS {bps_val:,.0f} = {calc:.2f}")
        lines.append("")
    if per:
        lines.append(f"📐 **PER**: {per}")
    if eps:
        lines.append(f"📐 **EPS**: {eps}원")
    if bps:
        lines.append(f"📐 **BPS**: {bps}원")

    return "\n".join(lines)


# =============================================================================
# AgentToolUsageLoggingHooks - 에이전트 도구 사용 로깅 훅
# =============================================================================
class AgentToolUsageLoggingHooks(AgentHooks):
    """에이전트 도구 사용·handoff 시 Streamlit 사이드바에 로그를 출력하는 훅"""

    async def on_tool_start(
        self,
        context: RunContextWrapper[UserAccountContext],
        agent: Agent[UserAccountContext],
        tool: Tool,
    ):
        with st.sidebar:
            st.write(f"🔧 **{agent.name}** starting tool: `{tool.name}`")

    async def on_tool_end(
        self,
        context: RunContextWrapper[UserAccountContext],
        agent: Agent[UserAccountContext],
        tool: Tool,
        result: str,
    ):
        with st.sidebar:
            st.write(f"🔧 **{agent.name}** used tool: `{tool.name}`")
            st.code(result)

    async def on_handoff(
        self,
        context: RunContextWrapper[UserAccountContext],
        agent: Agent[UserAccountContext],
        source: Agent[UserAccountContext],
    ):
        with st.sidebar:
            st.write(f"🔄 Handoff: **{source.name}** → **{agent.name}**")

    async def on_start(
        self,
        context: RunContextWrapper[UserAccountContext],
        agent: Agent[UserAccountContext],
    ):
        with st.sidebar:
            st.write(f"🚀 **{agent.name}** activated")

    async def on_end(
        self,
        context: RunContextWrapper[UserAccountContext],
        agent: Agent[UserAccountContext],
        output,
    ):
        with st.sidebar:
            st.write(f"🏁 **{agent.name}** completed")
