"""자료 사진 검수표 — photo_pick.py 를 고친 뒤 꼭 돌린다. AI 0 · 바깥 요청 0 · 쓰기 0.

    python experiments/news_images/photo_check.py          # ① 정해 둔 사례 ② 지난 기사 전체 다시 보기(samples 가 있을 때)

① 사례 = 어긋났던 꼴을 유형마다 적어 둔 표. 새 어긋남을 찾으면 여기에 한 줄 더한다. 하나라도 틀리면 exit 1.
   (제목, 글 종목, 수집기 분류, 글 업종) → 기대 kind · why 에 있어야 할 말 · 있으면 안 되는 말
② 다시 보기 = news-posts/samples(posts.json · facts_blog.json, fetch_samples.py 로 받음 · git 제외)에 고르기 + photo_pick.doubts 를 돌려 유형별로 센다.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import photo_pick as PP  # noqa: E402

SAMPLES = os.path.join(HERE, "..", "news-posts", "samples")


def S(*names):   # 종목 이름 → 수집기 stocks 꼴(코드는 853종목에서 찾음)
    out = []
    for n in names:
        hit = PP._ref_find("", n)
        out.append({"name": n, "code": hit[0] if hit and hit[2] == "kr" else ""})
    return out


# (유형, 제목, 종목, 분류, 업종, 기대 kind, why 에 있어야 할 말, why 에 없어야 할 말)
CASES = [
    # 그룹 기사 = 계열사 하나의 업종 사진 X
    ("그룹", "SK그룹 2027년 정기 임원인사 단행 및 신규 임원 112명 선발", S("SKC", "SK하이닉스", "SK스퀘어"), "CORP_EVENT", "반도체", "그룹", "SK그룹", "2차전지"),
    ("그룹", "현대차그룹 2년 만에 사장단 인사 단행", S("현대모비스", "현대차", "기아"), "CORP_EVENT", "자동차", "그룹", "현대차그룹", ""),
    ("그룹", "GS그룹 동해 AI 데이터센터 착공", S("GS", "한화에어로스페이스"), "AI_CAPEX", "AI·데이터센터", "그룹", "GS그룹", ""),
    ("그룹", "포스코그룹 미국 셰일가스전 인수", S("한국지역난방공사", "HD현대"), "CORP_EVENT", "지역난방", "그룹", "포스코그룹", "지역난방"),
    ("그룹", "4대 그룹 인사에 담긴 유임의 역설", [], "CORP_EVENT", "지주사", "분류", "", "대그룹"),
    ("그룹 · 인물 먼저", "최태원 SK그룹 회장 AI 투자 계획 발표", S("SK하이닉스"), "AI_CAPEX", "반도체", "인물", "최태원", ""),
    # 증시 기사 = 글 종목의 업종 사진 X
    ("증시", "코스피 · 코스닥 동반 상승 마감", S("삼성전자", "SK하이닉스"), "MARKET_STRUCTURE", "증시", "시장", "코스피", "반도체"),
    ("증시", "오픈AI 실적 이슈에 코스피 5.01% 하락 마감", S("삼성전자", "SK하이닉스"), "MARKET_STRUCTURE", "반도체", "시장", "코스피", "반도체"),
    ("증시 · 거래소 먼저", "한국거래소, 코스닥 매수 사이드카 발동", [], "MARKET_STRUCTURE", "증권", "기관", "한국거래소", ""),
    ("증시 아님 = 종목", "현대오토에버 급등 및 로봇주 강세", S("현대오토에버"), "MARKET_STRUCTURE", "", "주제 사진 + 이름표", "현대오토에버", ""),   # 12-10: 제목 로봇주 = 로봇 사진 + 이름표
    # 주인공 = 제목에 이름이 나온 종목
    ("제목 종목", "현대차 2조6000억원 투입 울산 전기차 전용공장 준공", S("현대차"), "CORP_EVENT", "자동차", "회사 사진", "현대차", ""),
    ("제목 종목", "삼성증권, 고객정보 유출 피해 12,168명으로 증가", S("삼성증권"), "CORP_EVENT", "증권", "업종 사진 + 이름표", "삼성증권", ""),
    # 제목의 일이 회사 업종과 다름 = 그 일 사진 + 이름표(12-10 — 네이버 새벽배송에 소프트웨어 코딩 사진)
    ("제목 일 ≠ 회사 업종", "네이버 서울 전역 새벽배송 확대 및 물류 인프라 투자 추진", S("NAVER"), "CORP_EVENT", "유통·물류", "주제 사진 + 이름표", "물류", ""),
    ("제목 일 ≠ 회사 업종", "한화오션, 미주 선주와 3조2,222억원 규모 액화천연가스 운반선 10척 수주", S("한화오션"), "CORP_EVENT", "조선", "주제 사진 + 이름표", "조선", ""),
    ("제목 일 · 노조만", "삼성전자 노조 내년 임단협 교섭 요구", S("삼성전자"), "CORP_EVENT", "반도체", "업종 사진 + 이름표", "반도체", "파업"),
    ("제목 일 = 회사 업종", "네이버 3분기 실적 발표", S("NAVER"), "EARNINGS", "인터넷", "업종 사진 + 이름표", "소프트웨어", ""),
    ("제목 종목 · 둘째", "SK스퀘어 반도체 투자 강화 인사", S("SKC", "SK하이닉스", "SK스퀘어"), "CORP_EVENT", "반도체", "업종 사진 + 이름표", "SK스퀘어 → 기업 건물", "2차전지"),
    ("제목 종목 · 줄임", "KAI 경남에 1.5조 투자 차세대 민항기 개발", S("한국항공우주산업", "KB금융"), "CORP_EVENT", "우주항공", "업종 사진 + 이름표", "한국항공우주", ""),
    ("제목 종목 · 줄임", "우리금융 자회사 대표 인사", S("우리금융지주"), "CORP_EVENT", "금융", "업종 사진 + 이름표", "우리금융지주", ""),
    ("제목에 없는 종목", "금융권과 인터넷우체국 잇단 해킹으로 개인정보 유출", S("한화생명", "NH투자증권"), "CORP_EVENT", "IT·보안", "업종 사진", "", "한화생명"),
    ("제목에 없는 종목", "금융위 자사주 하루 매입 한도 대폭 완화", S("SK하이닉스"), "REGULATION", "반도체", "기관", "금융위", "하이닉스"),
    ("제목에 없는 종목", "정부 올해 2분기 정유사 석유 최고가격제 손실보전액 1조674억원 확정", S("SK이노베이션", "S-OIL"), "REGULATION", "정유", "기관", "정부", "이노베이션"),
    ("제목에 없는 종목", "체코 원전 팀 코리아 적기 준공 결의 성명서 발표", S("두산에너빌리티", "대우건설"), "CORP_EVENT", "원자력", "업종 사진", "원자력", "기계"),
    ("제목에 없는 종목", "삼성카드 주주환원 확대 및 자사주 소각", S("삼성SDI"), "CORP_EVENT", "", "분류", "", "SDI"),
    # 수집기 분류 사진 = 제목에 그 분류 낱말이 있을 때만
    ("분류 낱말", "미국 3분기 국내총생산 4.3% 성장 · 10월 개인소비지출 물가 3.8% 상승", [], "GROWTH_JOBS", "거시경제", "분류", "도시 전경", ""),
    ("분류 낱말", "10월 전산업생산 2.1% 감소 및 주요 지표 하락", [], "GROWTH_JOBS", "경제", "분류", "도시 전경", ""),
    ("분류 낱말", "11월 취업자 수 증가 폭 둔화 및 실업률 상승", [], "GROWTH_JOBS", "고용", "분류", "고용", "도시 전경"),
    ("분류 낱말", "올겨울 전력수요 역대 최대 전망", [], "OIL_ENERGY", "에너지", "분류", "도시 전경", ""),
    ("분류 낱말", "국제 금값 10년 만에 최대 낙폭 하락", [], "OIL_ENERGY", "원자재", "사건", "원자재", "석유"),
    ("분류 낱말", "전국 주유소 기름값 28주째 하락 서울 휘발유", [], "OIL_ENERGY", "정유", "분류", "석유", "도시 전경"),
    ("분류 낱말", "아마존 스타링크 위성 발사 및 추격전", [], "REAL_ESTATE", "부동산", "분류", "도시 전경", ""),
    ("분류 낱말", "달러-원 환율 상승", [], "FX_GLOBAL", "외환", "분류", "환율", "도시 전경"),
    ("분류 낱말", "5거래일 급등 피로감 업종별 차별화 장세 전망", [], "FX_GLOBAL", "해외증시", "분류", "도시 전경", ""),
    ("분류 낱말", "미국 국가안보국 AI 보안 위협 양자내성암호 촉구", [], "REGULATION", "", "분류", "도시 전경", ""),
    ("분류 낱말", "오픈AI 비밀 탈취 소송 애플 상대로 맞소송", [], "REGULATION", "기술", "분류", "소송", "도시 전경"),
    # 교통 시설 = 그 시설 사진(12-05 5차 국가철도망 글에 글 업종 '건설' 크레인). 철도 사진 = 12-05 사용자 직접 받기 3장
    ("교통 시설", "5차 국가철도망 구축계획 신규 사업 반영", [], "CORP_EVENT", "건설", "교통 시설", "철도", "건설"),
    ("교통 시설", "당정, 5차 철도망 계획 103.6조원 규모 확정", [], "FISCAL_POLITICS", "정치", "교통 시설", "철도", "국회"),
    ("교통 시설", "국토부, GTX 연장 지방정부 부담으로 차질 없이 추진", [], "REGULATION", "", "교통 시설", "GTX", "정부청사"),
    ("교통 시설", "한국 기업 참여 컨소시엄 베트남 고속철도 설계용역 수주", [], "CORP_EVENT", "철도·건설", "교통 시설", "고속철", "물류"),
    ("교통 시설", "케냐 공항 K-공항 안전관리기술 전수", [], "TARIFF_TRADE", "", "교통 시설", "항공", "도시 전경"),
    ("교통 시설", "인천항 AI 기반 선박 ETA 서비스 항만 운영 정밀도", [], "CORP_EVENT", "", "교통 시설", "해운", "기업 건물"),
    ("교통 시설 · 파업 먼저", "철도노조 투쟁 수도권 전철 지연", [], "CORP_EVENT", "", "사건", "파업", ""),
    ("교통 시설 · 회사 먼저", "현대차 울산 전기차 전용공장 철도 물류 연결", S("현대차"), "CORP_EVENT", "자동차", "회사 사진", "현대차", ""),
    # 이미 정해 둔 규칙(되돌아가지 않게)
    ("기관", "한국은행 기준금리 인상 · 올해 성장률 3.9% 상향", [], "RATES_FED", "경제", "기관", "한국은행", ""),
    ("기관", "정부, 초심야시간대 지정 · 연속 야간근무 제한 권고안 발표", [], "REGULATION", "고용", "기관", "정부", ""),
    ("인물", "투자가 워런 버핏 향년 96세로 별세", [], "CORP_EVENT", "금융", "인물", "버핏", ""),
    ("금융 기업 사건", "금융권 증권시장안정펀드 출자금 납입 및 가동 방안 논의", [], "CORP_EVENT", "금융", "분류", "여의도", "인수합병 →"),
    ("사건 낱말", "홈플러스 자금난으로 온라인 배송 중단 및 대형마트 · 본사 임시 휴업", [], "CORP_EVENT", "유통", "업종 사진", "유통", ""),
]


def run_cases():
    bad = 0
    for kind_name, title, stocks, cat, sector, want, must, mustnt in CASES:
        post = {"title": title, "stocks": stocks, "cat": cat, "sector": sector, "id": title}
        k = PP.pick(post, [])
        got, why = (k["kind"], k["why"] + " " + ((k.get("label") or ("", ""))[1])) if k else (None, "")
        ok = got == want and (not must or must in why) and (not mustnt or mustnt not in why)
        if not ok:
            bad += 1
            print(f"  ✗ [{kind_name}] {title}\n      기대 {want} · '{must}' 있음 · '{mustnt}' 없음 → 실제 {got} · {why}")
    print(f"① 사례 {len(CASES)}건 중 틀림 {bad}건")
    return bad


def load_samples():
    items, seen = [], set()
    try:
        for p in json.load(open(os.path.join(SAMPLES, "posts.json"), encoding="utf-8")):
            items.append(("글", p))
    except OSError:
        pass

    def walk(o):
        if isinstance(o, dict):
            if "event" in o and "cat" in o and o["event"] not in seen:
                seen.add(o["event"])
                items.append(("사건", dict(o, title=o["event"], id=o["event"])))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    try:
        walk(json.load(open(os.path.join(SAMPLES, "facts_blog.json"), encoding="utf-8")))
    except OSError:
        pass
    return items


def run_review():
    items = load_samples()
    if not items:
        print("② 다시 보기 건너뜀 — samples 없음(fetch_samples.py)")
        return
    by, kinds = collections.defaultdict(list), collections.Counter()
    for src, p in items:
        k = PP.pick(p, [])
        kinds[k["kind"] if k else "사진 없음"] += 1
        for d in PP.doubts(p, k):
            by[d].append((src, p["title"], k["why"] if k else ""))
    n_post = sum(1 for s, _ in items if s == "글")
    print(f"② 다시 보기 {len(items)}건(발행 글 {n_post} · 사건 {len(items) - n_post}) — 고른 꼴: " + " · ".join(f"{a} {b}" for a, b in kinds.most_common()))
    if not by:
        print("   걸린 것 없음")
    for d, rows in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"   {d} — {len(rows)}건(발행 글 {sum(1 for r in rows if r[0] == '글')})")
        for src, title, why in rows[:5]:
            print(f"      {'*' if src == '글' else ' '} {title}  ← {why}")


if __name__ == "__main__":
    bad = run_cases()
    run_review()
    sys.exit(1 if bad else 0)
