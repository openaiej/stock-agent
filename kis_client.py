"""
한국투자증권(KIS) Open API 클라이언트

- 토큰 발급: OAuth2 client_credentials
- 주식현재가 시세: inquire-price (FHKST01010100)
  - stck_prpr(현재가), per, pbr, eps, bps 등 반환
"""

import os
from typing import Any

import requests

# 실전/모의 도메인
KIS_REAL_URL = "https://openapi.koreainvestment.com:9443"
KIS_DEMO_URL = "https://openapivts.koreainvestment.com:29443"


def get_access_token(app_key: str, app_secret: str, use_demo: bool = True) -> str:
    """
    KIS OAuth2 토큰 발급
    - use_demo=True: 모의투자, False: 실전투자
    """
    base = KIS_DEMO_URL if use_demo else KIS_REAL_URL
    url = f"{base}/oauth2/tokenP"
    headers = {"Content-Type": "application/json"}
    body = {
        "grant_type": "client_credentials",
        "appkey": app_key,
        "appsecret": app_secret,
    }
    resp = requests.post(url, json=body, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"]


def get_stock_price(
    stock_code: str,
    app_key: str,
    app_secret: str,
    access_token: str | None = None,
    use_demo: bool = True,
) -> dict[str, Any]:
    """
    주식 현재가 시세 조회 (inquire-price)
    - stock_code: 6자리 종목코드 (예: 005930)
    - 반환: stck_prpr, per, pbr, eps, bps, prdy_ctrt 등
    """
    if not access_token:
        access_token = get_access_token(app_key, app_secret, use_demo)

    base = KIS_DEMO_URL if use_demo else KIS_REAL_URL
    url = f"{base}/uapi/domestic-stock/v1/quotations/inquire-price"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
        "appkey": app_key,
        "appsecret": app_secret,
        "tr_id": "FHKST01010100",
    }
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",  # KRX
        "FID_INPUT_ISCD": stock_code.strip(),
    }
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if "output" not in data:
        raise ValueError(f"KIS API 응답 오류: {data.get('msg1', data)}")

    return data["output"]


def get_volume_rank(
    app_key: str,
    app_secret: str,
    access_token: str | None = None,
    use_demo: bool = True,
    blng_cls_code: str = "0",
) -> list[dict[str, Any]]:
    """
    거래량순위 조회 (volume-rank)
    - blng_cls_code: 0=평균거래량, 1=거래증가율, 2=평균거래회전율, 3=거래금액순
    """
    if not access_token:
        access_token = get_access_token(app_key, app_secret, use_demo)
    base = KIS_DEMO_URL if use_demo else KIS_REAL_URL
    url = f"{base}/uapi/domestic-stock/v1/quotations/volume-rank"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
        "appkey": app_key,
        "appsecret": app_secret,
        "tr_id": "FHPST01710000",
    }
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_COND_SCR_DIV_CODE": "20171",
        "FID_INPUT_ISCD": "0000",
        "FID_DIV_CLS_CODE": "0",
        "FID_BLNG_CLS_CODE": blng_cls_code,
        "FID_TRGT_CLS_CODE": "111111111",
        "FID_TRGT_EXLS_CLS_CODE": "0000000000",
        "FID_INPUT_PRICE_1": "0",
        "FID_INPUT_PRICE_2": "1000000",
        "FID_VOL_CNT": "100000",
        "FID_INPUT_DATE_1": "",
    }
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    output = data.get("output", [])
    return output if isinstance(output, list) else [output]


def get_fluctuation_rank(
    app_key: str,
    app_secret: str,
    access_token: str | None = None,
    use_demo: bool = True,
    input_cnt_1: str = "5",
    rank_sort: str = "0000",
) -> list[dict[str, Any]]:
    """
    등락률 순위 조회 (fluctuation)
    - input_cnt_1: 누적일수 (1=당일, 5=1주, 20=1달, 250=1년)
    - rank_sort: 0000=상승률순, 0001=하락률순
    """
    if not access_token:
        access_token = get_access_token(app_key, app_secret, use_demo)
    base = KIS_DEMO_URL if use_demo else KIS_REAL_URL
    url = f"{base}/uapi/domestic-stock/v1/ranking/fluctuation"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
        "appkey": app_key,
        "appsecret": app_secret,
        "tr_id": "FHPST01700000",
    }
    params = {
        "fid_rsfl_rate2": "100",
        "fid_cond_mrkt_div_code": "J",
        "fid_cond_scr_div_code": "20170",
        "fid_input_iscd": "0000",
        "fid_rank_sort_cls_code": rank_sort,
        "fid_input_cnt_1": input_cnt_1,
        "fid_prc_cls_code": "0",
        "fid_input_price_1": "0",
        "fid_input_price_2": "1000000",
        "fid_vol_cnt": "100000",
        "fid_trgt_cls_code": "0",
        "fid_trgt_exls_cls_code": "0",
        "fid_div_cls_code": "0",
        "fid_rsfl_rate1": "0",
    }
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    output = data.get("output", [])
    return output if isinstance(output, list) else [output]


# 종목명 → 종목코드 매핑 (주요 종목)
STOCK_NAME_TO_CODE: dict[str, str] = {
    "삼성전자": "005930",
    "sk하이닉스": "000660",
    "lg에너지솔루션": "373220",
    "삼성바이오로직스": "207940",
    "현대차": "005380",
    "기아": "000270",
    "삼성sdi": "006400",
    "naver": "035420",
    "카카오": "035720",
    "셀트리온": "068270",
    "lg화학": "051910",
    "삼성전기": "009150",
    "포스코홀딩스": "005490",
    "kb금융": "105560",
    "신한지주": "055550",
    "하나금융지주": "086790",
    "현대모비스": "012330",
    "lg전자": "066570",
    "sk이노베이션": "096770",
    "삼성물산": "028260",
}


def resolve_stock_code(name_or_code: str) -> str:
    """
    종목명 또는 종목코드를 6자리 종목코드로 변환
    - 이미 6자리 숫자면 그대로 반환
    - 종목명이면 매핑에서 조회 (예: "삼성전자 PBR" -> "삼성전자" 매칭)
    """
    s = name_or_code.strip()
    # 6자리 숫자 추출 시도
    digits = "".join(c for c in s if c.isdigit())
    if len(digits) == 6:
        return digits
    # 종목명 매칭 (공백 제거한 입력에 종목명이 포함되면 사용)
    key = s.replace(" ", "").lower()
    for name, code in STOCK_NAME_TO_CODE.items():
        if name in key or key.startswith(name) or name in s:
            return code
    # 매핑에 없으면 입력 그대로 (API에서 에러 시 사용자에게 안내)
    return s.replace(" ", "")
