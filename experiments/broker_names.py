"""미국 증권사 이름 한글 표기 — 기록(radar/records/broker)의 영어 이름 → 독자 화면의 한글 이름. 표에 없으면 영어 그대로.

    import broker_names
    broker_names.ko("Wells Fargo")   # 웰스파고
"""

KO = {
    "Alliance Global Partners": "얼라이언스 글로벌 파트너스", "Argus Research": "아거스 리서치", "Ascendiant Capital": "어센디언트 캐피털",
    "B of A Securities": "뱅크오브아메리카", "B. Riley Securities": "비라일리", "BMO Capital": "BMO 캐피털", "BNP Paribas": "BNP 파리바", "BTIG": "BTIG",
    "Baird": "베어드", "Barclays": "바클레이즈", "Bernstein": "번스타인", "CIBC": "CIBC", "CICC": "CICC", "CLSA": "CLSA", "Canaccord Genuity": "캐나코드 제뉴이티",
    "Cantor Fitzgerald": "캔터 피츠제럴드", "Capital One": "캐피털 원", "Chardan Capital": "차단 캐피털", "China Renaissance": "차이나 르네상스", "Citigroup": "씨티그룹",
    "Citizens": "시티즌스", "Compass Point": "컴퍼스 포인트", "Craig-Hallum": "크레이그 할럼", "DA Davidson": "DA 데이비드슨", "Daiwa Capital": "다이와 캐피털",
    "Deutsche Bank": "도이체방크", "Evercore ISI Group": "에버코어 ISI", "Fox Advisors": "폭스 어드바이저스", "Freedom Broker": "프리덤 브로커",
    "Freedom Capital Markets": "프리덤 캐피털 마켓", "GLJ Research": "GLJ 리서치", "Goldman Sachs": "골드만삭스", "Guggenheim": "구겐하임", "HC Wainwright & Co.": "HC 웨인라이트",
    "HSBC": "HSBC", "JP Morgan": "JP모건", "Jefferies": "제프리스", "Jones Trading": "존스 트레이딩", "KGI Securities": "KGI 증권", "Keefe, Bruyette & Woods": "KBW",
    "Keybanc": "키뱅크", "Leerink Partners": "리링크 파트너스", "Loop Capital": "루프 캐피털", "Macquarie": "맥쿼리", "Melius Research": "멜리우스 리서치", "Mizuho": "미즈호",
    "MoffettNathanson": "모펫네이선슨", "Morgan Stanley": "모건스탠리", "Needham": "니덤", "New Street Research": "뉴스트리트 리서치",
    "Northland Capital Markets": "노스랜드 캐피털 마켓", "Oppenheimer": "오펜하이머", "Piper Sandler": "파이퍼 샌들러", "Pivotal Research": "피보털 리서치", "RBC Capital": "RBC 캐피털",
    "Raymond James": "레이먼드 제임스", "Rosenblatt": "로젠블랫", "Roth Capital": "로스 캐피털", "Rothschild & Co": "로스차일드", "Scotiabank": "스코샤뱅크",
    "Seaport Global": "시포트 글로벌", "Stephens & Co.": "스티븐스", "Stifel": "스티펠", "StoneX": "스톤엑스", "Susquehanna": "서스쿼해나", "TD Cowen": "TD 코웬",
    "Telsey Advisory Group": "텔시 어드바이저리", "Tigress Financial": "타이그레스 파이낸셜", "Truist Securities": "트루이스트", "UBS": "UBS", "Wedbush": "웨드부시",
    "Wells Fargo": "웰스파고", "William Blair": "윌리엄 블레어", "Wolfe Research": "울프 리서치",
}


def ko(firm):
    """영어 증권사 이름 → 한글 이름. 표에 없으면 받은 그대로."""
    return KO.get(firm, firm)


GRADE_BUY = ("strong buy", "buy", "outperform", "overweight", "accumulate", "positive", "sector outperform", "market outperform", "top pick", "add")
GRADE_SELL = ("sell", "strong sell", "underperform", "underweight", "reduce", "negative", "sector underperform", "market underperform")


def grade_ko(g):
    """증권사 등급 → 매수 · 보유 · 매도 (증권사마다 말이 달라 세 가지로 묶는다). 빈 값은 빈 글자."""
    g = (g or "").strip().lower()
    return "" if not g else "매수" if g in GRADE_BUY else "매도" if g in GRADE_SELL else "보유"
