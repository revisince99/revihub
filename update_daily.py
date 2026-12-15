import os
import json
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import types

# 한국 표준시 (KST, UTC+9) 기준 현재 시각 계산
KST = timezone(timedelta(hours=9))
now_kst = datetime.now(KST)
today_str = now_kst.strftime("%Y.%m.%d")
updated_at_str = now_kst.strftime("%Y.%m.%d %H:%M")

def fetch_daily_hub_data():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY 환경변수가 설정되지 않았습니다.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
오늘은 {today_str} (대한민국 부산 기준)입니다.
Google 검색을 통해 오늘 날짜 기준 최신 실제 정보를 찾아 아래 JSON 스키마에 정확히 맞춰 응답해 주세요.
코드블록(
```json)이나 부연 설명 없이 순수한 유효 JSON 객체만 출력하세요.

[수집 대상 및 조건]
1. housing (6~8건): 부산 전 지역구(남구, 연제구, 금정구, 수영구, 부산진구, 동래구, 해운대구 등)의 LH 한국토지주택공사 및 부산도시공사(BMC) 청년 매입임대, 행복주택, 전세임대 최신 모집공고.
   - mainUrl: LH는 "[https://apply.lh.or.kr/](https://apply.lh.or.kr/)", BMC는 "[https://www.bmc.busan.kr/](https://www.bmc.busan.kr/)"
   - url: LH는 "[https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancList.do?mi=1026](https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancList.do?mi=1026)", BMC는 "[https://www.bmc.busan.kr/bmc/bbs/list.do?ptIdx=767&mId=0702000000](https://www.bmc.busan.kr/bmc/bbs/list.do?ptIdx=767&mId=0702000000)"
2. programs (8~10건): 부산 지역 및 전국 단위 청년/직장인 지원사업 (기쁨두배통장, 청년내일저축계좌, 청년월세지원, K-패스, 국민내일배움카드, 청년문화예술패스, 부산 디지털/마케팅 지원사업 등).
   - region: 반드시 "부산" 또는 "전국"
   - category: 반드시 "자산/금융", "생활/주거", "교육/직무", "문화/건강" 중 하나
3. weather: 오늘 부산(남구·연제구) 날씨 예보 및 출퇴근 옷차림 팁.
4. market: 오늘자 실시간 원/달러 환율(USD/KRW), KOSPI 지수, NASDAQ 지수, 한국은행 기준금리.
5. news (3건): 오늘 아침 주요 경제/정책금융, 마케팅/커머스 트렌드, 부산 로컬 뉴스 3줄 요약.

[출력 JSON 구조]
{{
  "updatedAt": "{updated_at_str}",
  "housing": [
    {{
      "id": 1,
      "org": "부산도시공사(BMC)",
      "district": "남구",
      "title": "공고명",
      "station": "인근 역 및 도보시간",
      "size": "전용면적",
      "target": "신청자격 요약",
      "deposit": "보증금 및 월임대료",
      "deadline": "YYYY.MM.DD 마감",
      "dDay": "D-4",
      "isNew": true,
      "keyword": "게시판 검색 키워드",
      "summary": "2줄 핵심 요약",
      "mainUrl": "[https://www.bmc.busan.kr/](https://www.bmc.busan.kr/)",
      "url": "[https://www.bmc.busan.kr/bmc/bbs/list.do?ptIdx=767&mId=0702000000](https://www.bmc.busan.kr/bmc/bbs/list.do?ptIdx=767&mId=0702000000)"
    }}
  ],
  "programs": [
    {{
      "id": 1,
      "region": "부산",
      "category": "자산/금융",
      "org": "주관기관",
      "title": "사업명",
      "target": "지원대상",
      "benefit": "지원혜택 핵심",
      "deadline": "YYYY.MM.DD 마감 또는 상시 접수",
      "dDay": "D-7 또는 상시",
      "isNew": true,
      "keyword": "검색 키워드",
      "summary": "2줄 핵심 요약",
      "mainUrl": "공식 대표 사이트 URL",
      "url": "공고 게시판 URL"
    }}
  ],
  "weather": {{
    "temp": "8",
    "status": "맑음",
    "min": "3",
    "max": "12",
    "dust": "좋음",
    "tips": ["옷차림 팁 1", "퇴근 시간대 날씨 팁 2"]
  }},
  "market": {{
    "usd": "1,392.5원",
    "usdDiff": "▲ 3.2원",
    "kospi": "2,540.18",
    "kospiDiff": "▲ 0.65%",
    "nasdaq": "19,840.50",
    "nasdaqDiff": "▲ 1.12%",
    "rate": "3.00%"
  }},
  "news": [
    {{
      "category": "경제 · 정책금융",
      "title": "뉴스 헤드라인",
      "summary": "핵심 내용 2문장 요약"
    }}
  ]
}}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
            temperature=0.2,
        ),
    )

    raw_text = response.text.strip()
    if raw_text.startswith("
```"):
        lines = raw_text.splitlines()
        if lines[0].startswith("
```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("
```"):
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()

    parsed_data = json.loads(raw_text)
    parsed_data["updatedAt"] = updated_at_str

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(parsed_data, f, ensure_ascii=False, indent=2)

    print(f"[{updated_at_str}] data.json 업데이트 완료!")

if __name__ == "__main__":
    fetch_daily_hub_data()
