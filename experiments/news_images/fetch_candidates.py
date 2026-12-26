"""뉴스 글 그림 후보 받기 — 사용자 검수용으로 맥 폴더에 정리.

    python experiments/news_images/fetch_candidates.py                 # 전부
    python experiments/news_images/fetch_candidates.py --only topics   # 주제 그림만
    python experiments/news_images/fetch_candidates.py --only companies --limit 20
    python experiments/news_images/fetch_candidates.py --find-only      # 회사 건물 후보 목록만(받지 않음), Ctrl+C 로 언제 끊어도 다음에 이어서
    python experiments/news_images/fetch_candidates.py --find-only --count 100   # 이번에 100종목만 하고 멈춤

출처 = 위키미디어 공용(Wikimedia Commons)만. 공용은 자유 이용 그림만 받는 곳이고, 그중에서도
상업 이용이 되는 이용 조건(퍼블릭 도메인 · CC0 · CC BY · CC BY-SA)만 받는다. 나무위키는 비영리 조건이라 쓰지 않는다.
회사 = 위키데이터에서 상장 거래소 + 종목 코드로 찾음(이름으로 찾지 않아 다른 회사가 섞이지 않음): 대표 사진(P18) · 본사 건물(P159)의 사진 · 로고(P154),\n그다음 회사 · 본사 건물의 공용 분류, 없으면 공용 검색.
주제 = 아래 TOPICS 의 영어 검색어로 공용 검색, 주제마다 후보 몇 장.

결과: ~/Desktop/Newfact-그림-검수/ 폴더별 그림 + 출처.csv(저작자 · 이용 조건 · 원본 주소) + 검수표.html(한 화면에 다 보기).
사용자가 쓰지 않을 그림을 지우면, 나중에 올리는 스크립트가 남은 그림만 출처.csv 와 맞춰 올린다.
AI 호출 0 · 블로그 · gh-pages 쓰기 0. 위키미디어 조회만(한 번 실행, 정기 실행 아님).
"""

import argparse
import csv
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.expanduser("~/Desktop/Newfact-그림-검수")
UA = "NewfactImageReview/0.1 (one-off license-checked image candidates)"
API = "https://commons.wikimedia.org/w/api.php"
WIDTH = 1280
OK_LICENSE = re.compile(r"^(cc0|public domain|pd\b|pd-|cc by(-sa)? [0-9.]+|cc by(-sa)?$|kogl type 1|attribution)", re.I)

# 주제 그림 — 폴더 → 주제 → 영어 검색어들 (공용은 영어 설명이 대부분)
TOPICS = {
    "3_업종": {
        "반도체": ["semiconductor wafer", "semiconductor fab cleanroom", "semiconductor factory Korea", "integrated circuit chip closeup", "silicon wafer cleanroom worker"],
        "메모리 · 반도체 장비": ["DRAM memory chip", "lithography machine ASML", "semiconductor equipment cleanroom", "memory module RAM", "semiconductor wafer close up", "cleanroom workers bunny suits", "chip die macro", "wafer processing equipment"],
        "AI · 데이터센터": ["data center server racks", "GPU accelerator board"],
        "2차전지": ["lithium-ion battery cells", "battery factory", "electric vehicle battery pack", "battery cell production line", "lithium ion battery cells close up", "battery pack assembly line", "EV battery module", "cylindrical battery cells"],
        "자동차": ["car factory assembly line", "Hyundai car factory", "Hyundai Motor Ulsan plant", "car carrier export cars port"],
        "조선": ["shipyard Ulsan", "shipbuilding dock ship", "crude oil tanker VLCC", "LNG carrier ship", "shipyard Geoje", "ship launching ceremony", "tanker ship at sea"],
        "해운 · 컨테이너": ["container ship at sea", "container terminal port Busan", "cargo ship port", "container terminal gantry cranes", "bulk carrier ship", "car carrier ship", "Port of Busan containers", "freight shipping export"],
        "항공": ["Korean Air airplane", "commercial airliner takeoff", "Incheon airport airplane", "airliner cabin passengers"],
        "방산": ["K9 Thunder howitzer", "K2 Black Panther tank", "fighter jet KF-21", "K9 howitzer exercise", "missile launcher defense exhibition"],
        "원자력 · 전력": ["nuclear power plant Korea", "power transmission lines transformer substation", "nuclear power plant cooling tower", "power plant chimney"],
        "전력기기 · 변압기": ["power transformer substation", "high voltage transformer", "electrical substation", "high voltage power lines"],
        "정유 · 석유화학": ["oil refinery night", "petrochemical plant Ulsan", "oil refinery", "petrochemical complex", "oil storage tanks"],
        "철강": ["steel mill blast furnace", "POSCO Pohang steelworks", "blast furnace", "molten steel pouring", "steelworks", "hot rolled steel coils", "Hyundai Steel Dangjin", "Gwangyang steelworks", "steel plant converter", "steel coils warehouse", "steel pipes stacked", "rebar steel bars", "steel beams", "steel plates factory", "rolling mill", "molten iron furnace", "steelworker molten metal", "ladle molten steel", "steel mill sparks", "steel cutting sparks", "plasma cutting steel plate", "oxy fuel cutting steel", "foundry molten metal pouring", "electric arc furnace", "continuous casting steel slab"],
        "화학 · 소재": ["chemical plant", "chemical industry complex", "chemical factory pipes", "Yeosu industrial complex"],
        "제약 · 바이오": ["pharmaceutical laboratory", "biotechnology lab pipette", "vaccine vials", "pharmaceutical factory production", "laboratory scientist microscope", "pills tablets medicine"],
        "의료기기 · 병원": ["hospital operating room", "medical device MRI scanner", "hospital corridor", "CT scanner hospital", "surgical robot", "hospital building Seoul", "ultrasound medical device"],
        "은행": ["bank branch Seoul", "bank building Wall Street", "bank teller counter", "ATM machines bank", "bank headquarters Seoul", "Korean won banknotes"],
        "증권 · 투자": ["stock trading screen", "Yeouido financial district", "Korea Exchange", "stock exchange trading floor", "stock market display board", "stock ticker", "trading room monitors", "stock market chart", "trader hands keyboard monitors", "stock trading desk monitors", "investor looking at tablet chart", "financial analyst desk screens"],
        "보험": ["insurance company headquarters building", "insurance office building Seoul", "office workers financial district"],
        "건설 · 부동산": ["construction site cranes Seoul", "apartment complex Seoul", "apartment construction Korea", "tower crane construction site", "high-rise apartments Seoul", "Seoul skyline apartments"],
        "유통 · 대형마트": ["supermarket aisle", "hypermarket store interior Korea", "shopping mall interior", "department store Seoul", "supermarket shelves", "shopping cart supermarket", "Homeplus", "Homeplus store Korea", "E-mart store", "Emart Seoul", "Lotte Mart", "Korean supermarket aisle", "대형마트", "홈플러스", "이마트", "롯데마트", "Korean hypermarket", "Seoul supermarket shoppers"],
        "온라인 쇼핑 · 배송": ["parcel delivery truck", "logistics warehouse conveyor", "delivery boxes"],
        "통신": ["cell tower 5G antenna", "telecommunication tower", "mobile phone network antenna", "fiber optic cable"],
        "인터넷 · 소프트웨어": ["software developer code screen", "Naver Green Factory", "programmers working office laptops", "Kakao headquarters Pangyo", "Pangyo Techno Valley", "startup office open space", "software engineers office", "computer programming screen code", "server room data", "laptop coding developer", "developer desk two monitors code", "coding at night laptop", "software team whiteboard meeting", "app developer smartphone screen", "programmer hands keyboard", "tech startup office Seoul", "UX designer wireframe screen", "hackathon developers laptops"],
        "게임 · 엔터테인먼트": ["video game convention G-Star", "K-pop concert stage", "G-Star BEXCO Busan", "Gamescom visitors hall", "esports tournament arena", "Tokyo Game Show booth", "gaming PC esports players", "concert crowd stage lights", "G-Star 2024", "G-Star 2025", "지스타", "PC bang Seoul", "PC방", "LCK arena Seoul", "LoL Park Seoul", "esports Korea", "Korean gamers PC cafe", "game booth visitors Busan", "gamer hands game controller", "esports players headsets", "video game controller close up", "PC gaming setup RGB"],
        "화장품": ["cosmetics store Myeongdong", "cosmetic products", "cosmetics shop Seoul", "skincare products"],
        "식품 · 음료": ["food factory production line", "ramen noodles Korea", "food processing factory", "beverage bottling line", "convenience store Korea"],
        "로봇 · 기계": ["industrial robot arm", "excavator construction machinery", "factory automation robots", "industrial machinery factory", "CNC machine tool", "construction excavator"],
        "우주 · 항공 산업": ["Nuri rocket launch", "satellite in orbit", "rocket launch", "aircraft engine factory", "airplane assembly line"],
        "유틸리티 · 가스": ["LNG carrier ship", "natural gas pipeline", "gas pipeline", "water treatment plant", "LNG terminal tanks"],
        "담배 · 주류": ["cigarette factory", "brewery tanks", "beer brewery", "whisky distillery barrels", "soju bottles", "cigarettes pack"],
        "호텔 · 여행 · 카지노": ["casino interior", "cruise ship", "Incheon airport terminal", "hotel lobby", "resort pool", "travelers airport departures"],
    },
    "4_정부-기관": {
        "백악관": ["White House north facade"],
        "미국 의회": ["United States Capitol"],
        "미국 재무부": ["Treasury Building Washington"],
        "미국 연준": ["Marriner S. Eccles Federal Reserve Board Building"],
        "미국 상무부 · 무역": ["Herbert C. Hoover Building Commerce"],
        "미국 증권거래위원회": ["SEC headquarters Washington"],
        "미국 대법원": ["Supreme Court of the United States building"],
        "펜타곤": ["The Pentagon aerial"],
        "한국 대통령실": ["Yongsan presidential office", "Cheong Wa Dae"],
        "한국 국회": ["National Assembly Proceeding Hall Seoul"],
        "정부세종청사": ["Government Complex Sejong"],
        "정부서울청사": ["Government Complex Seoul"],
        "한국은행": ["Bank of Korea headquarters", "Bank of Korea", "Bank of Korea Money Museum", "Bank of Korea building Seoul", "한국은행", "한국은행 본관", "한국은행 화폐박물관", "Former Bank of Chosen", "Bank of Korea Namdaemun-ro", "Bank of Korea monetary policy board"],
        "금융위 · 금감원": ["Financial Supervisory Service Korea building"],
        "공정거래위원회": ["Fair Trade Commission Korea"],
        "유럽중앙은행": ["European Central Bank Frankfurt"],
        "일본은행": ["Bank of Japan head office"],
        "중국 정부": ["Great Hall of the People Beijing", "Zhongnanhai"],
    },
    "5_인물": {
        "트럼프": ["Donald Trump official portrait 2025"],
        "베센트": ["Scott Bessent official portrait"],
        "파월": ["Jerome Powell official portrait"],
        "연준 의장 후보 해싯": ["Kevin Hassett"],
        "워시": ["Kevin Warsh"],
        "러트닉": ["Howard Lutnick official portrait"],
        "그리어 무역대표": ["Jamieson Greer"],
        "밴스": ["JD Vance official portrait"],
        "이재명": ["Lee Jae-myung 2025"],
        "이창용": ["Rhee Chang-yong", "Rhee Chang-yong Bank of Korea governor", "Chang Yong Rhee IMF"],
        "시진핑": ["Xi Jinping 2023"],
        "푸틴": ["Vladimir Putin 2023"],
        "젤렌스키": ["Volodymyr Zelensky official portrait"],
        "김정은": ["Kim Jong Un 2019"],
        "이시바 · 일본 총리": ["Sanae Takaichi"],
        "네타냐후": ["Benjamin Netanyahu 2023"],
        "젠슨 황": ["Jensen Huang", "Jensen Huang keynote", "Jensen Huang Computex", "Jensen Huang GTC", "Jensen Huang NVIDIA CEO", "黃仁勳"],
        "일론 머스크": ["Elon Musk 2023"],
        "샘 올트먼": ["Sam Altman"],
        "팀 쿡": ["Tim Cook"],
        "사티아 나델라": ["Satya Nadella"],
        "저커버그": ["Mark Zuckerberg 2019"],
        "리사 수": ["Lisa Su AMD"],
        "워런 버핏": ["Warren Buffett"],
        "이재용": ["Lee Jae-yong Samsung"],
        "최태원": ["Chey Tae-won"],
        "정의선": ["Chung Eui-sun"],
        "구광모": ["Koo Kwang-mo"],
        "캐시 우드": ["Cathie Wood"],
        "마이클 버리": ["Michael Burry", "Michael Burry investor", "Scion Asset Management"],
        "짐 크레이머": ["Jim Cramer"],
    },
    "6_전쟁-국제": {
        "중동 · 이란": ["Strait of Hormuz satellite", "Tehran skyline"],
        "이스라엘 · 가자": ["Gaza Strip", "Israel Defense Forces"],
        "우크라이나 전쟁": ["War in Ukraine destroyed building", "Kyiv Independence Square"],
        "북한": ["Panmunjom Joint Security Area", "Pyongyang skyline", "North Korean missile parade"],
        "대만 해협": ["Taipei 101 skyline", "Taiwan Strait"],
        "미중 관계": ["China United States flags"],
        "유가 · 유조선": ["oil tanker at sea", "oil pumpjack"],
        "제재 · 수출 통제": ["cargo containers customs inspection"],
        "자연재해": ["earthquake damage building", "typhoon satellite image"],
        "감염병": ["coronavirus electron microscope", "face masks crowd"],
        "G7 · 정상회의": ["G7 summit leaders", "APEC summit Gyeongju"],
        "OPEC": ["OPEC headquarters Vienna"],
    },
    "7_시장-지수": {
        "뉴욕증권거래소": ["New York Stock Exchange facade", "NYSE trading floor", "Wall Street flags", "Fearless Girl statue", "Lower Manhattan skyline", "Federal Hall Wall Street", "Manhattan financial district street", "Brooklyn Bridge Manhattan skyline"],
        "나스닥": ["Nasdaq MarketSite Times Square", "Times Square night", "Silicon Valley", "Apple Park", "Googleplex"],
        "월가": ["Wall Street sign", "Charging Bull", "Wall Street street sign", "Broad Street New York", "Trinity Church Wall Street"],
        "한국거래소 · 코스피": ["Korea Exchange Yeouido", "Korea Exchange building Busan", "Korea Exchange", "KRX Korea Exchange Seoul", "Busan International Financial Center", "Yeouido IFC Seoul", "Yeouido night skyline", "Han River Yeouido", "63 Building Seoul", "Busan International Finance Center", "Seoul skyline sunset", "Yeouido Park", "Yeouido skyline Han River", "Seoul financial district skyline", "Yeouido buildings", "Seoul skyline night", "한국거래소", "한국거래소 서울사옥", "한국거래소 부산 본사", "Korea Exchange headquarters", "부산국제금융센터", "KOSPI", "Seoul stock exchange building", "Korea Stock Exchange"],
        "여의도": ["Yeouido skyline", "Yeouido IFC", "Yeouido financial district", "Yeouido Hangang Park", "여의도 증권가", "Yeouido securities street", "Yeouido office towers", "Yeouido Parc1", "Yeouido FKI tower", "Yeouido night towers"],
        "도쿄 증시": ["Tokyo Stock Exchange Arrowhead"],
        "상하이 · 홍콩 증시": ["Hong Kong Exchanges building", "Shanghai Lujiazui skyline"],
        "주가 전광판": ["stock ticker board", "stock market chart screen", "Times Square screens night", "trader monitors", "LED ticker display", "stock app smartphone", "financial district night lights", "stock exchange board Tokyo", "digital numbers display", "stock market graph screen", "candlestick chart monitor", "stock prices red green display", "trading screen numbers", "financial chart laptop", "stock quotes board", "stock market display board", "electronic stock board street", "Shanghai stock exchange screen", "Hong Kong stock ticker", "Seoul stock board", "stock index electronic board", "stock prices LED wall", "investors watching stock board", "ticker tape LED building", "brokerage screen wall"],
    },
    "8_사건-분류": {
        "금리 · 연준": ["Federal Reserve Eccles building", "FOMC meeting"],
        "물가": ["supermarket price tags", "grocery shopping cart", "supermarket aisle shoppers", "traditional market Seoul vegetables", "Gwangjang Market", "fruit vegetable market stall prices", "grocery basket vegetables", "traditional market produce Korea", "vegetable market stall", "shopping cart groceries"],
        "경기 · 고용": ["job fair crowd", "shopping street crowd Seoul", "Seoul subway commuters", "factory workers shift", "office workers lunch Seoul", "help wanted sign", "job interview", "job fair hall crowd", "career fair booths", "job fair visitors", "hiring event line"],
        "관세 · 무역": ["container port cranes", "cargo ship containers", "customs inspection port", "container trucks terminal", "cargo plane loading", "forklift export goods", "Busan port night"],
        "환율": ["United States dollar banknotes", "South Korean won banknotes", "currency exchange board", "currency exchange office sign", "money exchange booth airport", "foreign currency banknotes colorful", "currency exchange booth", "foreign exchange rate board", "airport currency exchange", "euro banknotes", "Japanese yen", "coins pile", "passport banknotes travel", "banknotes various currencies", "Korean won banknotes", "dollar bills close up", "foreign coins pile", "won dollar banknotes"],
        "유가 · 원자재": ["gold bars", "copper cathodes", "crude oil barrels", "oil refinery", "oil pumpjack field", "gold bullion", "copper mine open pit", "iron ore stockpile"],
        "AI 투자": ["AI data center", "Nvidia GPU", "server room blue light", "fiber optic light", "circuit board macro", "humanoid robot exhibition", "robot hand", "data center cooling towers", "tech conference keynote stage", "silicon wafer reflection", "supercomputer"],
        "실적 발표": ["glass office tower facade", "corporate headquarters building", "office skyscraper looking up", "business district towers", "modern office building exterior", "glass skyscraper reflection", "office towers night lights", "corporate tower lobby", "headquarters building entrance", "high-rise office windows", "financial district skyline", "boardroom table city view"],
        "기업 사건 · 인수합병": ["handshake business deal", "corporate headquarters lobby", "boardroom meeting table", "contract signing ceremony", "glass office tower reflection", "shareholders meeting hall", "businessman briefcase crosswalk", "skyscrapers looking up", "corporate lobby", "chess pieces board game", "business people walking city", "business handshake", "corporate headquarters tower", "glass skyscraper facade", "signing documents pen", "business district skyline"],
        "규제 · 소송": ["courtroom", "judge gavel", "scales of justice statue", "Lady Justice", "courthouse columns", "law books library", "parliamentary hearing room", "official stamp documents", "Supreme Court of Korea building"],
        "재정 · 정치 · 선거": ["ballot box election", "United States Capitol dome", "parliament chamber empty seats", "National Assembly plenary hall", "budget documents stack", "voting booth"],
        "금융 · 신용 · 은행": ["bank vault", "bank run queue", "credit cards", "bank sign night", "ATM machine", "piggy bank coins", "Korean bank branch", "bank branch interior", "counting banknotes", "bank building facade", "credit card payment terminal", "bank queue customers", "bank teller counter", "bank branch interior", "bank lobby customers", "bank building facade", "bank counter service", "banknotes counting machine"],
        "암호화폐": ["Bitcoin coin", "cryptocurrency mining rig"],
        "부동산 · 주택": ["Seoul apartments Gangnam", "housing construction suburb", "real estate agency Seoul", "apartment balconies Korea", "house keys", "Seoul apartment complex aerial", "new town apartments"],
        "파업 · 노동": ["labor union strike rally", "workers strike picket line", "union protest workers", "general strike rally", "노동조합 집회", "민주노총 집회", "factory workers protest", "strike banner workers", "idle assembly line stopped", "workers marching crowd", "empty factory floor", "protest crowd street"],
        "임시 휴업 · 폐점": ["closed store shutter", "store closing sign", "closed shop sign door", "empty shopping mall", "shuttered storefronts", "store closing sale", "vacant retail store", "closed restaurant sign", "closed metal shutter shop", "empty mall corridor", "dark store interior", "empty shopping arcade"],
        "반도체 수출": ["semiconductor export container"],
    },
}

# 11-29 빈도 먼저 받기(사용자: 기사로 자주 나오는 분류부터, 폴더 하나 = 분류 하나) — 한국 기사용 · 공통(사람 · 글자 없는 사물) 위주.
# 실측 = 2곳 이상 보도 사건 1,744건의 사진 칸 빈도(기획 자료-사진-이어가기 4절). `--batch 1129` 로만 돈다.
BATCH_1129 = {
    "8_사건-분류": {
        "고용": ["Korea job fair", "Seoul job fair", "취업박람회", "일자리 박람회", "employment center Korea", "job application form resume", "Seoul office workers crosswalk"],
        "환율": ["Korean won banknotes", "50000 won note", "South Korean won coins", "Myeongdong currency exchange", "환전소", "won and dollar banknotes", "currency exchange Seoul"],
        "실적": ["financial statements calculator", "annual report documents desk", "financial spreadsheet printout", "business chart paper pen", "accounting ledger calculator"],
        "암호화폐": ["bitcoin coins", "cryptocurrency coins pile", "bitcoin ATM", "ethereum coin", "cryptocurrency trading smartphone"],
        "석유": ["oil refinery Ulsan", "Ulsan petrochemical complex", "oil storage tanks", "crude oil tanker", "oil pump jack", "gas station Korea", "주유소"],
        "물가": ["traditional market Korea", "Seoul market vegetables", "전통시장", "재래시장", "Namdaemun market", "Mangwon market", "Korean supermarket produce"],
        "소송": ["Supreme Court of Korea", "대법원 대한민국", "Seoul Central District Court", "서울중앙지방법원", "Constitutional Court of Korea", "헌법재판소", "court gavel closeup"],
        "AI 투자": ["GPU server rack", "AI accelerator chip", "data center interior aisle", "HBM memory chip", "server room cables", "semiconductor chip closeup"],
        "무역": ["Busan port container terminal", "Incheon port containers", "부산항", "container terminal aerial", "export containers stacked", "container ship Korea"],
        "인수합병": ["contract signing pen", "signing documents closeup", "signing ceremony agreement", "business contract papers", "fountain pen signature document"],
        "보험": ["insurance policy documents", "insurance building Seoul", "Yeouido office buildings", "63 Building Yeouido", "insurance contract signing"],
        "바이오": ["biotechnology laboratory", "bioreactor", "cell culture laboratory", "pipette laboratory closeup", "Songdo bio cluster", "laboratory test tubes"],
    },
    "7_시장-지수": {
        "한국거래소 · 코스피": ["Korea Exchange Yeouido", "한국거래소", "KRX building", "Korea Exchange Busan", "Yeouido securities street", "여의도 증권가"],
    },
    "4_정부-기관": {
        "정부서울청사": ["Government Complex Seoul", "정부서울청사", "Financial Services Commission Korea", "금융위원회", "Financial Supervisory Service Korea", "금융감독원"],
        "한국 국회": ["National Assembly Proceeding Hall Korea", "국회의사당", "National Assembly Korea dome", "국회 본회의장"],
    },
}

# 11-29 밤 사용자 기준으로 다시: 무역 = 컨테이너 있는 항구 · 인수합병 = 양복 악수 · 기업 빌딩 · 실적 = 가까이서 본 기업 빌딩 · 환율 = 돈다발
BATCH_1129B = {
    "8_사건-분류": {
        "무역": ["Busan port container terminal cranes", "부산항 컨테이너 터미널", "Busan New Port containers", "Incheon port container terminal", "container terminal stacked containers cranes", "container port gantry cranes"],
        "인수합병": ["business handshake suits", "businessmen shaking hands", "handshake business suit closeup", "business people handshake office", "corporate handshake"],
        "기업 건물": ["office building glass facade closeup", "corporate headquarters building entrance", "modern office building facade", "Seoul office building facade", "Gangnam office tower", "office tower facade looking up"],
        "환율": ["stack of banknotes", "money bundles cash", "Korean won banknotes bundle", "5만원권", "돈다발", "US dollar banknote stacks", "cash bundles counting", "pile of banknotes"],
    },
    "4_정부-기관": {
        "정부서울청사": ["Government Complex-Seoul building", "Government Complex Seoul exterior", "정부서울청사 본관", "Gwanghwamun Government Complex"],
        "정부세종청사": ["Government Complex Sejong", "정부세종청사", "Sejong government complex aerial"],
    },
}


try:
    import certifi
    import ssl
    CTX = ssl.create_default_context(cafile=certifi.where())   # 맥 파이썬은 기본 인증서가 없다
except ImportError:
    CTX = None


def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=60, context=CTX).read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(60 * (i + 1) if "429" in str(e) else 3 * (i + 1))   # 429 = 위키미디어 속도 제한 → 1분 · 2분 … 쉬고 다시


def api(**params):
    params.update(format="json", formatversion=2)
    return json.loads(get(API + "?" + urllib.parse.urlencode(params)))


def safe(s):
    return re.sub(r'[\\/:*?"<>|\s]+', "_", s).strip("_")[:60]


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", html.unescape(s or "")).strip()


def file_infos(titles):
    """파일 제목 → 이미지 정보(크기 · 썸네일 주소 · 저작자 · 이용 조건). 50개씩."""
    out = {}
    for i in range(0, len(titles), 50):
        r = api(action="query", titles="|".join(titles[i:i + 50]), prop="imageinfo",
                iiprop="url|size|mime|extmetadata", iiurlwidth=WIDTH)
        for p in r["query"].get("pages", []):
            if "imageinfo" in p:
                out[p["title"]] = p["imageinfo"][0]
        time.sleep(0.3)
    return out


def license_of(ii):
    m = ii.get("extmetadata", {})
    lic = strip_tags(m.get("LicenseShortName", {}).get("value", ""))
    return lic, strip_tags(m.get("Artist", {}).get("value", ""))[:120], strip_tags(m.get("Restrictions", {}).get("value", ""))


ROWS = []


FIND = False   # --find-only: 그림을 받지 않고 후보 줄만 ROWS 에 쌓는다
PROG = os.path.join(OUT, "건물-후보", "진행.json")   # --find-only 진행 기록: 종목마다 끝나면 바로 적는다 → 언제 끊어도 다음에 이어서


def load_prog():
    if os.path.exists(PROG):
        return json.load(open(PROG, encoding="utf-8"))
    return {"stocks": {}}   # "KR:005930" → {"rows": 후보 줄, "fail": 검색 혼잡으로 못 함, "tries": 시도 횟수}


def save_prog(prog):
    os.makedirs(os.path.dirname(PROG), exist_ok=True)
    tmp = PROG + ".tmp"
    json.dump(prog, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, PROG)   # 쓰는 도중 끊겨도 기록이 깨지지 않게


def save(ii, title, rel, note=""):
    lic, artist, restr = license_of(ii)
    if not OK_LICENSE.search(lic):
        return False
    url = ii.get("thumburl") or ii["url"]
    if FIND:
        ROWS.append({"file": rel, "title": title, "license": lic, "artist": artist, "restrictions": restr, "thumb": url,
                     "source": ii.get("descriptionurl", ""), "width": ii.get("width"), "height": ii.get("height"), "note": note})
        return True
    ext = ".png" if ii.get("mime") in ("image/svg+xml", "image/png") else ".jpg"
    rel = rel + ext
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        try:
            data = get(url)
        except Exception as e:
            print(f"    건너뜀 {title}: {e}", flush=True)
            return False
        d = os.path.dirname(path)
        if any(os.path.getsize(os.path.join(d, f)) == len(data) and open(os.path.join(d, f), "rb").read() == data
               for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))):
            return False   # 같은 폴더에 같은 그림이 이미 있음(다시 돌릴 때)
        with open(path, "wb") as f:
            f.write(data)
        time.sleep(1.5)   # 그림 받기는 천천히 (11-25 0.2초 간격에 429)
    ROWS.append({"file": rel, "title": title, "license": lic, "artist": artist, "restrictions": restr,
                 "source": ii.get("descriptionurl", ""), "width": ii.get("width"), "height": ii.get("height"), "note": note})
    return True


# ---------- 회사 ----------
SPARQL = """
SELECT ?item ?ticker ?img ?logo ?cat ?hqimg ?hqcat ?ko ?en WHERE {
  VALUES ?ticker { %s }
  ?item p:P414 ?st . ?st pq:P249 ?ticker .
  OPTIONAL { ?item wdt:P18 ?img }
  OPTIONAL { ?item wdt:P154 ?logo }
  OPTIONAL { ?item wdt:P373 ?cat }
  OPTIONAL { ?item wdt:P159 ?hq . FILTER NOT EXISTS { ?hq wdt:P1082 [] } ?hq wdt:P18 ?hqimg }
  OPTIONAL { ?item wdt:P159 ?hq2 . FILTER NOT EXISTS { ?hq2 wdt:P1082 [] } ?hq2 wdt:P373 ?hqcat }
  OPTIONAL { ?item rdfs:label ?ko FILTER(lang(?ko)="ko") }
  OPTIONAL { ?item rdfs:label ?en FILTER(lang(?en)="en") }
}"""


def wikidata(tickers):
    rows = []
    for i in range(0, len(tickers), 200):
        vals = " ".join('"%s"' % t for t in tickers[i:i + 200])
        q = urllib.parse.urlencode({"query": SPARQL % vals, "format": "json"})
        rows += json.loads(get("https://query.wikidata.org/sparql?" + q))["results"]["bindings"]
        time.sleep(1)
    return rows


def norm(s):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"(?i)\b(inc|corp|corporation|co|ltd|company|holdings?|group|plc|the)\b", "", s.lower()))


BUILD = re.compile(r"(?i)headquarter|\bhq\b|building|tower|campus|office|plant|factory|\bfab\b|r&d|research|본사|사옥|공장|빌딩|타워|캠퍼스|연구소")
NOT_BUILD = re.compile(r"(?i)store|shop|mall|outlet|showroom|booth|exhibition|expo|logo|\.svg|매장|전시")   # 매장 · 전시장 · 로고는 건물 사진이 아님(12-22 사용자 `건물 위주, 제품 · 로고 제외`)


def is_building(title, hq=False, key=""):
    """--find-only 후보 = 건물 사진만. 제목에 건물 낱말, 또는 본사 건물 분류의 그림 중 회사 이름이 든 것. 매장 · 로고 · 제품은 뺀다."""
    if NOT_BUILD.search(title):
        return False
    return bool(BUILD.search(title) or (hq and key and key in norm(title)))


def cat_files(cat, sub=True):
    """공용 분류 하나의 그림 전부(이어 받기) + 이름에 건물 낱말이 든 하위 분류 한 단계."""
    pages, cont = [], {}
    while True:
        r = api(action="query", generator="categorymembers", gcmtitle="Category:" + cat, gcmtype="file|subcat", gcmlimit=500,
                prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=WIDTH, **cont)
        pages += r.get("query", {}).get("pages", [])
        time.sleep(1)
        if "continue" not in r:
            break
        cont = r["continue"]   # gcmcontinue · iicontinue 를 그대로 넘긴다(imageinfo 가 나뉘어 올 때도)
    merged = {}
    for p in pages:   # 이어 받기로 같은 쪽이 imageinfo 없이 · 있이 두 번 올 수 있다
        merged.setdefault(p["title"], {}).update({k: v for k, v in p.items() if v})
    pages = list(merged.values())
    files = [p for p in pages if p.get("ns") == 6]
    for p in pages:
        if sub and p.get("ns") == 14 and BUILD.search(p["title"]):
            files += cat_files(p["title"].split(":", 1)[1], sub=False)
    return files


SEARCH_FAIL = set()   # 공용 검색이 혼잡해 못 찾은 종목 — --find-only 목록에 따로 적는다


def companies(limit=None, prog=None):
    u = json.load(open(os.path.join(BASE, "ref", "universe_all.json"), encoding="utf-8"))
    want = [("KR", x["code"], x["name"]) for x in u["kr"]] + [("US", x["sym"].replace("-", "."), x["name"]) for x in u["us"]]
    if prog is not None:   # --find-only: 아직 안 한 종목 먼저(명단 차례), 그다음 검색 혼잡으로 못 한 종목(덜 시도한 것부터)
        st = prog["stocks"]
        want = ([w for w in want if f"{w[0]}:{w[1]}" not in st]
                + sorted((w for w in want if st.get(f"{w[0]}:{w[1]}", {}).get("fail")), key=lambda w: st[f"{w[0]}:{w[1]}"]["tries"]))
    if limit:
        want = want[:limit]
    if not want:
        return {}
    rows = wikidata([t for _, t, _ in want])
    by = {}
    for r in rows:
        by.setdefault(r["ticker"]["value"], []).append(r)
    qr = json.load(open(os.path.join(BASE, "ref", "quick_ref.json"), encoding="utf-8"))
    KO = {k.split(".")[0]: v.get("ko") for k, v in qr["kr"].items()}
    KO.update({k.replace("-", "."): v.get("ko") for k, v in qr.get("us", {}).items() if isinstance(v, dict) and v.get("ko")})
    found = {}
    for mk, t, name in want:
        cands = by.get(t, [])
        if mk == "US":   # 미국 티커는 다른 나라 거래소의 같은 글자와 겹칠 수 있다 → 이름이 맞는 항목만
            cands = [c for c in cands if norm(c.get("en", {}).get("value", "")) and
                     (norm(c["en"]["value"]) in norm(name) or norm(name) in norm(c["en"]["value"]))]
        else:            # 한국은 그룹 항목(삼성 · LG)보다 이름이 맞는 회사 항목
            cands.sort(key=lambda c: -(norm(c.get("en", {}).get("value", "")) in norm(name) and len(norm(c.get("en", {}).get("value", "")))) or 0)
        if cands:
            found[(mk, t, name)] = cands
    titles = set()
    for cs in found.values():
        for c in cs:
            for k in ("img", "logo", "hqimg"):
                if k in c:
                    titles.add("File:" + urllib.parse.unquote(c[k]["value"].rsplit("/", 1)[1]))
    infos = file_infos(sorted(titles))
    stat = {"명단": len(want), "위키데이터 찾음": len(found), "사진": 0, "로고": 0}
    for (mk, t, name), cs in found.items():
        ko = KO.get(t) or next((c["ko"]["value"] for c in cs if "ko" in c), "") or name
        label = f"{t}_{safe(ko)}"
        done = {"img": set(), "logo": set()}
        for c in cs:
            # 회사 대표 사진(P18) · 본사 건물(P159, 도시 같은 인구 있는 곳 제외)의 대표 사진 · 로고(P154)
            for k, slot, folder, note in (("img", "img", "1_기업-사진", name), ("hqimg", "img", "1_기업-사진", f"{name} · 본사 건물"),
                                          ("logo", "logo", "2_기업-로고", name)):
                if k in c:
                    title = "File:" + urllib.parse.unquote(c[k]["value"].rsplit("/", 1)[1])
                    if title in done[slot] or title not in infos:
                        continue
                    n = len(done[slot]) + 1
                    if save(infos[title], title, f"{folder}/{mk}/{label}" + (f"_{n}" if n > 1 else ""), note=note):
                        done[slot].add(title)
        stat["사진"] += bool(done["img"])
        stat["로고"] += bool(done["logo"])
        print(f"  {mk} {t} {ko}: 사진 {len(done['img'])} · 로고 {len(done['logo'])}", flush=True)
    # 사진이 3장 안 되는 회사 → 회사 · 본사 건물의 공용 분류, 없으면 공용 검색(영어 이름, 한국은 한글 이름도).
    # 받기는 회사마다 3장까지, --find-only 는 건물 사진 후보(is_building)를 모두 적는다.
    stat["사진(분류 · 검색 보강)"] = 0
    have = {}
    for r in ROWS:
        if r["file"].startswith("1_기업-사진/"):
            k = r["file"].split("/")[2].split("_")[0]
            have[k] = have.get(k, set()) | {r["title"]}
    def record(mk, t):   # --find-only: 이 종목 끝 → 후보 줄 · 혼잡 여부를 바로 기록
        k = f"{mk}:{t}"
        old = prog["stocks"].get(k, {})
        prog["stocks"][k] = {"rows": [r for r in ROWS if r["file"].startswith(f"1_기업-사진/{mk}/{t}_")
                                      and (r["note"].endswith("본사 건물") and not NOT_BUILD.search(r["title"]) or is_building(r["title"]))],   # 대표 사진(P18)도 건물일 때만 — 제품 · 로고 사진이 많다
                             "fail": (mk, t) in SEARCH_FAIL, "tries": old.get("tries", 0) + 1}
        save_prog(prog)
        n = sum(1 for v in prog["stocks"].values() if not v["fail"])
        print(f"  [{n}/{len(names_all)}] {mk} {t}" + (" — 검색 혼잡, 다음에 다시" if (mk, t) in SEARCH_FAIL else ""), flush=True)

    names_all = u["kr"] + u["us"]
    for mk, t, name in want:
        if len(have.get(t, ())) >= 3 and not FIND:
            continue
        SEARCH_FAIL.discard((mk, t))
        cs = found.get((mk, t, name), [])
        en = next((c["en"]["value"] for c in cs if "en" in c), "") or re.sub(r"(?i),?\s*(co\.?,?\s*ltd\.?|inc\.?|corp\.?|corporation)$", "", name)
        ko = KO.get(t) or next((c["ko"]["value"] for c in cs if "ko" in c), "") or name
        key = norm(en)[:6]
        if len(key) < 3:
            if FIND:
                record(mk, t)
            continue
        cats = {c[k]["value"] for c in cs for k in ("cat", "hqcat") if k in c}
        hqcats = {c["hqcat"]["value"] for c in cs if "hqcat" in c}
        files = []
        for cat in sorted(cats):
            files += [dict(p, _hq=cat in hqcats) for p in cat_files(cat)]
        queries = [] if files else [f"{en} headquarters filetype:bitmap"] + ([f'"{ko}" filetype:bitmap'] if mk == "KR" and ko else [])
        for q in queries:
            for wait in (30, 0):   # 공용 검색 혼잡(cirrussearch-too-busy) → 30초 쉬고 한 번 더, 그래도 막히면 SEARCH_FAIL
                r = api(action="query", generator="search", gsrnamespace=6, gsrlimit=20, gsrsearch=q,
                        prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=WIDTH)
                time.sleep(2)
                if "error" not in r or not wait:
                    break
                time.sleep(wait)
            if "error" in r:
                SEARCH_FAIL.add((mk, t))
                print(f"    검색 못 함 {t} {q}: {r['error'].get('code')}", flush=True)
            files += [p for p in r.get("query", {}).get("pages", []) if key in norm(p["title"]) or (ko and ko in p["title"])]
        files.sort(key=lambda p: (not p.get("_hq"), not BUILD.search(p["title"]), p.get("index", 0)))
        got, seen = 0, set(have.get(t, ()))
        for p in files:
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or p["title"] in seen or (ii.get("width") or 0) < 900 or ii["width"] < ii.get("height", 0) * 0.9 \
                    or re.search(r"(?i)logo|\.svg", p["title"]):
                continue
            if FIND and not is_building(p["title"], p.get("_hq"), key):
                continue
            if not FIND and not (p.get("_hq") or BUILD.search(p["title"]) or key in norm(p["title"])):
                continue
            seen.add(p["title"])
            src = "본사 건물 분류" if p.get("_hq") else "공용 분류/검색"
            if save(ii, p["title"], f"1_기업-사진/{mk}/{t}_{safe(ko)}_후보{got + 1}", note=f"{name} · {src}"):
                got += 1
            if got >= 3 and not FIND:
                break
        stat["사진(분류 · 검색 보강)"] += bool(got)
        if got:
            print(f"  {mk} {t} {ko}: 분류 · 검색 사진 {got}", flush=True)
        if FIND:
            record(mk, t)
    return stat


# ---------- 주제 ----------
def last_num(folder, topic, pat):
    """이미 쓴 가장 큰 번호 — 검수 폴더 · 완료 · 사용안함까지 본다(빈 주제를 다시 받을 때 옛 파일 이름과 겹치지 않게, 11-27)."""
    nums = []
    for base in (OUT, os.path.join(OUT, "완료"), os.path.join(OUT, "사용안함")):
        d = os.path.join(base, folder, safe(topic))
        nums += [int(m.group(1)) for f in (os.listdir(d) if os.path.isdir(d) else []) for m in [re.search(pat, f)] if m]
    return max(nums, default=0)


def topics(per_query=4, only=None):
    stat = {}
    have = set()
    if os.path.exists(os.path.join(OUT, "출처.csv")):
        have = {r["title"] for r in csv.DictReader(open(os.path.join(OUT, "출처.csv"), encoding="utf-8-sig"))}
    for folder, items in TOPICS.items():
        for topic, queries in items.items():
            if only and topic not in only:
                continue
            d = os.path.join(OUT, folder, safe(topic))
            n = last_num(folder, topic, r"_(\d+)\.")   # 다시 돌릴 때 번호를 이어 붙인다(이미 받은 파일 · 사용자가 지운 번호를 덮지 않게)
            seen = set(have)
            for q in queries:
                r = api(action="query", generator="search", gsrnamespace=6, gsrlimit=15,
                        gsrsearch=f"{q} filetype:bitmap", prop="imageinfo",
                        iiprop="url|size|mime|extmetadata", iiurlwidth=WIDTH)
                pages = sorted(r.get("query", {}).get("pages", []), key=lambda p: p.get("index", 99))
                got = 0
                for p in pages:
                    ii = (p.get("imageinfo") or [None])[0]
                    if not ii or p["title"] in seen or (ii.get("width") or 0) < 900 or ii.get("width", 0) < ii.get("height", 0) * 0.9 and folder != "5_인물":
                        continue
                    seen.add(p["title"])
                    if save(ii, p["title"], f"{folder}/{safe(topic)}/{safe(topic)}_{n + 1:02d}", note=q):
                        n += 1
                        got += 1
                    if got >= per_query:
                        break
                time.sleep(0.5)
            stat[f"{folder}/{topic}"] = n
            print(f"  {folder}/{topic}: {n}장", flush=True)
    return stat


# ---------- Openverse(플리커 CC 사진) ----------
OV_LIC = {"by": "CC BY", "by-sa": "CC BY-SA", "cc0": "CC0", "pdm": "Public domain"}   # ND(고침 금지) · NC(비영리)는 받지 않는다


def openverse(per_topic=4, only=None):
    """주제 그림만(회사 사진은 공용 · 위키데이터가 정확). 파일 이름 = 주제_flickrNN — 출처가 이름에 보이게."""
    stat = {}
    have = set()   # 이미 받은(뺀 것 포함) 원본 주소 — 다시 받지 않는다
    if os.path.exists(os.path.join(OUT, "출처.csv")):
        have = {r["source"] for r in csv.DictReader(open(os.path.join(OUT, "출처.csv"), encoding="utf-8-sig"))}
    for folder, items in TOPICS.items():
        for topic, queries in items.items():
            if only and topic not in only:
                continue
            d = os.path.join(OUT, folder, safe(topic))
            n = last_num(folder, topic, r"_flickr(\d+)\.")
            got = 0
            for q in queries:
                url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(
                    {"q": q, "source": "flickr", "license_type": "commercial", "page_size": 20,
                     "mature": "false"})
                try:
                    res = json.loads(get(url)).get("results", [])
                except Exception as e:
                    print(f"    Openverse 실패 {q}: {e}", flush=True)
                    res = []
                k = 0
                for r in res:
                    lic = OV_LIC.get(r.get("license"))
                    if r.get("foreign_landing_url") in have:
                        continue
                    if not lic or (r.get("width") or 0) < 1000 or (folder != "5_인물" and (r.get("width") or 0) < (r.get("height") or 0) * 0.9):
                        continue
                    lic_s = lic + (" " + r["license_version"] if r.get("license_version") and lic.startswith("CC BY") else "")
                    ii = {"thumburl": r["url"], "mime": "image/jpeg", "descriptionurl": r.get("foreign_landing_url", ""),
                          "width": r.get("width"), "height": r.get("height"),
                          "extmetadata": {"LicenseShortName": {"value": lic_s}, "Artist": {"value": r.get("creator") or ""}}}
                    if save(ii, "flickr: " + (r.get("title") or ""), f"{folder}/{safe(topic)}/{safe(topic)}_flickr{n + 1:02d}", note=f"Openverse · {q}"):
                        n += 1
                        got += 1
                        k += 1
                    if k >= 2 or got >= per_topic:
                        break
                time.sleep(3)   # 열쇠 없는 사용은 분당 요청이 적다
                if got >= per_topic:
                    break
            stat[f"{folder}/{topic}"] = got
            print(f"  [플리커] {folder}/{topic}: {got}장", flush=True)
    return stat


def rebuild_topics():
    """출처.csv 에 줄이 없는 주제 그림(위키미디어 쪽)의 출처를 되살린다 — 같은 검색을 다시 해 그림 내용이 똑같은 파일에만 붙인다.
    받기가 중간에 강제로 멈추면 출처.csv 를 못 써서 생긴다(11-25). 새 파일은 만들지 않는다."""
    have = set()
    if os.path.exists(os.path.join(OUT, "출처.csv")):
        have = {r["file"] for r in csv.DictReader(open(os.path.join(OUT, "출처.csv"), encoding="utf-8-sig"))}
    fixed = 0
    for folder, items in TOPICS.items():
        for topic, queries in items.items():
            d = os.path.join(OUT, folder, safe(topic))
            if not os.path.isdir(d):
                continue
            miss = {f: open(os.path.join(d, f), "rb").read() for f in os.listdir(d)
                    if "flickr" not in f and f"{folder}/{safe(topic)}/{f}" not in have and not f.startswith(".")}
            if not miss:
                continue
            for q in queries:
                if not miss:
                    break
                r = api(action="query", generator="search", gsrnamespace=6, gsrlimit=15, gsrsearch=f"{q} filetype:bitmap",
                        prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=WIDTH)
                for p in r.get("query", {}).get("pages", []):
                    ii = (p.get("imageinfo") or [None])[0]
                    if not ii or not miss or not OK_LICENSE.search(license_of(ii)[0]):
                        continue
                    try:
                        data = get(ii.get("thumburl") or ii["url"])
                    except Exception:
                        continue
                    time.sleep(1.5)
                    for f, b in list(miss.items()):
                        if b == data:
                            lic, artist, restr = license_of(ii)
                            ROWS.append({"file": f"{folder}/{safe(topic)}/{f}", "title": p["title"], "license": lic, "artist": artist,
                                         "restrictions": restr, "source": ii.get("descriptionurl", ""), "width": ii.get("width"),
                                         "height": ii.get("height"), "note": q})
                            del miss[f]
                            fixed += 1
                time.sleep(0.5)
            print(f"  [출처 복구] {folder}/{topic}: 남은 {len(miss)} " + " ".join(miss), flush=True)
    return {"출처 되살림": fixed}


def write_sheet():
    rows_path = os.path.join(OUT, "출처.csv")
    old = []
    if os.path.exists(rows_path):
        old = list(csv.DictReader(open(rows_path, encoding="utf-8-sig")))
    allrows = {r["file"]: r for r in old}
    for r in ROWS:
        allrows[r["file"]] = r
    keys = ["file", "title", "license", "artist", "restrictions", "source", "width", "height", "note"]
    with open(rows_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for k in sorted(allrows):
            w.writerow({x: allrows[k].get(x, "") for x in keys})
    groups = {}
    for k in sorted(allrows):
        groups.setdefault(os.path.dirname(k), []).append(allrows[k])
    parts = ["<!doctype html><meta charset=utf-8><title>Newfact 그림 검수</title><style>"
             "body{font-family:-apple-system,sans-serif;margin:16px;background:#fafafa}h2{margin:28px 0 8px;font-size:17px}"
             ".g{display:flex;flex-wrap:wrap;gap:10px}.c{width:260px;background:#fff;border:1px solid #ddd;border-radius:8px;overflow:hidden;font-size:12px}"
             ".c img{width:260px;height:170px;object-fit:cover;display:block;background:#eee}.c.logo img{object-fit:contain}.c div{padding:6px 8px;color:#555;word-break:break-all}"
             ".c b{color:#111}.r{color:#b45309}</style><h1>Newfact 그림 검수</h1>"
             "<p>쓰지 않을 그림은 폴더에서 파일을 지우면 됩니다. 출처 · 이용 조건은 <code>출처.csv</code>. 지운 파일은 여기서 깨져 보입니다.</p>"]
    for g, rs in groups.items():
        parts.append(f"<h2>{html.escape(g)} ({len(rs)})</h2><div class=g>")
        for r in rs:
            cls = "c logo" if "로고" in g else "c"
            parts.append(f"<div class='{cls}'><a href='{html.escape(r['source'])}' target=_blank><img loading=lazy src='{html.escape(r['file'])}'></a>"
                         f"<div><b>{html.escape(os.path.basename(r['file']))}</b><br>{html.escape(r['license'])} · {html.escape(r['artist'][:60])}"
                         + (f"<br><span class=r>제한: {html.escape(r['restrictions'][:80])}</span>" if r.get("restrictions") else "") + "</div></div>")
        parts.append("</div>")
    open(os.path.join(OUT, "검수표.html"), "w", encoding="utf-8").write("".join(parts))


OUT_LIST = os.path.join(OUT, "건물-후보", "제외.json")   # 후보에서 뺀 사진: {"종목|원본 주소": {why, title}} — 진행.json 의 후보 줄은 지우지 않는다


SEEN_LIST = os.path.join(OUT, "건물-후보", "본것.json")   # 사용자가 보고 남긴 사진(제외 목록과 같은 열쇠) — 후보 화면에서 다시 묻지 않고 접어 둔다


OK_LIST = os.path.join(OUT, "건물-후보", "빌딩확인.json")   # 눈 확인에서 빌딩이 분명한 미국 사진(같은 열쇠) — 사용자에게 묻지 않고 접어 둔다(펼쳐서 뺄 수 있음)


def load_ok():
    return set(json.load(open(OK_LIST, encoding="utf-8"))["ok"]) if os.path.exists(OK_LIST) else set()


def load_seen():
    return set(json.load(open(SEEN_LIST, encoding="utf-8"))["seen"]) if os.path.exists(SEEN_LIST) else set()


def row_key(r):
    """후보 줄 → (시장, 종목)."""
    return r["file"].split("/")[1], r["file"].split("/")[2].split("_")[0]


def out_key(r):
    """제외 목록 열쇠 = 종목 + 원본 주소(같은 사진이 두 종목 후보에 있으면 따로 뺀다)."""
    return ":".join(row_key(r)) + "|" + r["source"]


def load_out():
    return json.load(open(OUT_LIST, encoding="utf-8"))["out"] if os.path.exists(OUT_LIST) else {}


def save_out(out):
    tmp = OUT_LIST + ".tmp"
    json.dump({"out": out}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT_LIST)


def drop_picks(path):
    """--drop: 후보 화면에서 내려받은 건물-제외.json 을 제외.json 에 `사용자 제외` 로, `여기까지 봤음` 으로 남긴 사진(seen)을 본것.json 에 더한다. 후보에 없는 줄은 세어 알린다."""
    prog = load_prog()
    have = {out_key(r) for v in prog["stocks"].values() for r in v["rows"]}
    out, add, miss = load_out(), 0, 0
    got = json.load(open(path, encoding="utf-8"))
    for x in got["picks"]:
        k = x["k"] + "|" + x["source"]
        if k not in have:
            miss += 1
        elif k not in out:
            out[k] = {"why": "사용자 제외", "title": x["title"]}
            add += 1
    save_out(out)
    seen = load_seen() | {k for k in got.get("seen", []) if k in have and k not in out}
    tmp = SEEN_LIST + ".tmp"
    json.dump({"seen": sorted(seen)}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SEEN_LIST)
    print(f"보고 남긴 사진 합계 {len(seen)}", flush=True)
    print(f"사용자 제외 {add}장 더함 · 후보에 없는 줄 {miss} · 제외 합계 {len(out)}", flush=True)
    write_find_list(prog)


def title_stem(t):
    """제목에서 번호 · 괄호 번호 · 확장자를 뗀 줄기 — 같은 줄기 = 한 자리에서 이어 찍은 연속 사진."""
    t = re.sub(r"\.[A-Za-z]{3,4}$", "", t[5:])
    t = re.sub(r"\([^)]*\d[^)]*\)", "", t)
    return re.sub(r"[\W_]+", " ", re.sub(r"\d+", "", t)).strip().lower()


def small_thumb(r, fetch=True):
    """중복 비교용 작은 그림(가로 330) — 건물-후보/작은그림/ 에 한 번만 받아 둔다(끊어도 이어서). 못 받으면(fetch=False 면 안 받아 둔 것도) None."""
    path = os.path.join(OUT, "건물-후보", "작은그림", hashlib.sha1(r["source"].encode()).hexdigest()[:16] + ".jpg")
    if not os.path.exists(path):
        if not fetch:
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            data = get(re.sub(r"/\d+px-", "/330px-", r["thumb"]), tries=3)
        except Exception as e:
            print(f"    작은 그림 못 받음 {r['title'][:50]}: {e}", flush=True)
            return None
        with open(path, "wb") as f:
            f.write(data)
        time.sleep(1.5)
    return path


def dhash(path):
    """가로로 이웃한 밝기 차이 64비트 — 같은 사진의 크기 · 압축만 다른 판은 거의 같은 값."""
    from PIL import Image
    px = list(Image.open(path).convert("L").resize((9, 8)).getdata())
    return sum(1 << (y * 8 + x) for y in range(8) for x in range(8) if px[y * 9 + x] > px[y * 9 + x + 1])


def find_dupes(bits=4, fetch=True):
    """--dupes: 같은 종목 후보 안에서 ① 제목 줄기가 같은 연속 사진 ② 같은 사진(작은 그림 dhash 차이 bits 이하)을 묶어,
    이미 올린 사진 → 큰 사진 하나만 남기고 제외.json 에 `연속 사진` · `중복` 으로 적는다. fetch=False(--series) = 작은 그림을 새로 받지 않는다."""
    prog = load_prog()
    pi = json.load(open(os.path.join(BASE, "news_images", "photo_index.json"), encoding="utf-8"))
    used = {x.get("title") for x in pi.get("photos", [])}
    out, add, n = load_out(), 0, 0
    total = sum(len(v["rows"]) for v in prog["stocks"].values())
    try:
        for k, v in prog["stocks"].items():
            first = {}   # ① 제목 줄기 → 남길 사진
            for r in sorted(v["rows"], key=lambda r: (r["title"] not in used, -(r["width"] or 0) * (r["height"] or 0))):
                same = first.setdefault(title_stem(r["title"]), r)
                if same is not r and out_key(r) not in out and r["title"] not in used:
                    out[out_key(r)] = {"why": "연속 사진 — 남긴 것: " + same["title"], "title": r["title"]}
                    add += 1
            hs = []
            for r in v["rows"]:
                n += 1
                if out_key(r) in out:
                    continue
                p = small_thumb(r, fetch)
                if p:
                    try:
                        hs.append((dhash(p), r))
                    except Exception as e:
                        print(f"    그림 못 읽음 {r['title'][:50]}: {e}", flush=True)
            if n % 100 < len(v["rows"]):
                print(f"  [{n}/{total}] 작은 그림 비교", flush=True)
            hs.sort(key=lambda x: (x[1]["title"] not in used, -(x[1]["width"] or 0) * (x[1]["height"] or 0)))   # 남길 것 먼저
            keep = []
            for h, r in hs:
                same = next((kr for kh, kr in keep if bin(h ^ kh).count("1") <= bits), None)
                if same is None:
                    keep.append((h, r))
                elif out_key(r) not in out and r["title"] not in used:
                    out[out_key(r)] = {"why": "중복 — 남긴 것: " + same["title"], "title": r["title"]}
                    add += 1
                    print(f"  중복 {k} {r['title'][:60]}  =  {same['title'][:60]}", flush=True)
    except KeyboardInterrupt:
        print("\n중간에 멈춤 — 받은 작은 그림은 남아 있어 다시 돌리면 이어서 합니다.", flush=True)
    finally:
        save_out(out)
        print(f"연속 사진 · 중복 {add}장 더함 · 제외 합계 {len(out)}", flush=True)
        write_find_list(prog)


def write_find_list(prog):
    """--find-only 결과 = 건물-후보/회사-건물-후보.csv · .html(지금까지 기록한 종목 전부). 사이트에 이미 올린 사진(photo_index.json)은 `이미 씀`."""
    ROWS[:] = [r for v in prog["stocks"].values() for r in v["rows"]]
    fail_set = {tuple(k.split(":", 1)) for k, v in prog["stocks"].items() if v["fail"]}
    tried = {tuple(k.split(":", 1)) for k in prog["stocks"]}
    d = os.path.join(OUT, "건물-후보")
    os.makedirs(d, exist_ok=True)
    pi = json.load(open(os.path.join(BASE, "news_images", "photo_index.json"), encoding="utf-8"))
    used = {x.get("title") for x in pi.get("photos", [])}
    u = json.load(open(os.path.join(BASE, "ref", "universe_all.json"), encoding="utf-8"))
    qr = json.load(open(os.path.join(BASE, "ref", "quick_ref.json"), encoding="utf-8"))
    names = {("KR", x["code"]): (qr["kr"].get(x["sym"], {}).get("ko") or x["name"]) for x in u["kr"]}
    names.update({("US", x["sym"].replace("-", ".")): x["name"] for x in u["us"]})
    out, seen, ok = load_out(), load_seen(), load_ok()
    n_dup = sum(1 for v in out.values() if v["why"] != "사용자 제외")   # 연속 사진 · 중복 · 제목 대조(회사와 안 맞음) · 눈 확인(흑백 · 야간 · 그림 · 풍경 · 거리 · 빌딩 아님)
    by, cut = {}, {}   # by = 화면에 보이는 후보, cut = 뺀 후보(csv 에만 out 칸으로 남김)
    for r in ROWS:
        if r["file"].startswith("1_기업-사진/"):
            mk, t = row_key(r)
            r["used"] = "이미 씀" if r["title"] in used else ""
            r["out"] = out.get(out_key(r), {}).get("why", "")
            (cut if r["out"] else by).setdefault((mk, t), []).append(r)
    keys = ["market", "sym", "name", "used", "out", "title", "license", "artist", "restrictions", "source", "width", "height", "note"]
    with open(os.path.join(d, "회사-건물-후보.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for (mk, t), rs in list(by.items()) + list(cut.items()):
            for r in rs:
                w.writerow(dict({k: r.get(k, "") for k in keys}, market=mk, sym=t, name=names.get((mk, t), "")))
    new = {k: [r for r in rs if not r["used"]] for k, rs in by.items()}
    ask = {k: [r for r in rs if out_key(r) not in seen | ok] for k, rs in new.items()}   # 아직 사용자가 안 본 후보
    n_new = sum(1 for v in new.values() if v)
    none = [k for k in names if not new.get(k) and k in tried and k not in fail_set]
    fail = [k for k in names if k in fail_set]
    todo = [k for k in names if k not in tried]
    n_done = len(tried) - len(fail_set)
    parts = ["<!doctype html><meta charset=utf-8><title>회사 건물 사진 후보</title><style>"
             "body{font-family:sans-serif;margin:16px;background:#fafafa}h2{margin:24px 0 6px;font-size:16px}"
             ".g{display:flex;flex-wrap:wrap;gap:10px}.c{width:240px;background:#fff;border:1px solid #ddd;border-radius:8px;overflow:hidden;font-size:12px}"
             ".c img{width:240px;height:160px;object-fit:cover;display:block;background:#eee}.c div{padding:6px 8px;color:#555;word-break:break-all}"
             ".u{opacity:.45}.r{color:#b45309}details{margin-top:8px}summary{cursor:pointer;color:#2563eb}"
             ".c img{cursor:pointer}.u img{cursor:default}.c.on{border:4px solid #dc2626;margin:-3px}.c.on img{opacity:.3}.c.on b:before{content:'✕ 제외 · ';color:#dc2626}"
             "body{padding-bottom:72px}#bar{position:fixed;left:0;right:0;bottom:0;background:#111;color:#fff;padding:12px 16px;display:flex;gap:16px;align-items:center;font-size:15px}"
             "#bar button{font-size:15px;padding:8px 16px;border-radius:8px;border:0;background:#dc2626;color:#fff;cursor:pointer}#bar label{cursor:pointer}body.only .c:not(.on){display:none}h2 button{font-size:13px;margin-left:8px;padding:4px 10px;cursor:pointer}.done .g{display:none}.done h2{color:#999}</style>"
             f"<h1>회사 건물 사진 후보 — {len(names)}종목 중 {n_done}종목 끝</h1>"
             f"<p>새 후보가 있는 종목 {n_new} · 새 후보 없음 {len(none)} · 검색 혼잡으로 다시 찾을 종목 {len(fail)} · 아직 안 찾은 종목 {len(todo)}. 흐린 카드 = 사이트에 이미 올린 사진. "
             "그림은 위키미디어 공용에서 바로 보여 주며 받지 않았습니다. 사진을 누르면 제외(빨간 테두리) · 다시 누르면 풂. `원본 보기` = 원본 · 이용 조건 페이지. "
             "종목 옆 `여기까지 봤음` 을 누르면 그 종목까지 접히고, 다음에 열면 그다음 종목부터 이어집니다. "
             f"누른 것은 바로 이 브라우저에 남고, 맨 아래 검은 줄의 `지금까지 한 것 저장` 을 누르면 건물-제외.json 으로 내려받습니다. 이미 뺀 사진 {len(out)}장(연속 사진 · 중복 · 회사와 안 맞음 · 흑백 · 야간 · 그림 · 풍경 · 거리 · 빌딩 아님 {n_dup} · 사용자 제외 {len(out) - n_dup})은 종목 줄에 보이지 않고, 사용자 제외가 아닌 것은 맨 아래 접기에 있습니다.</p>"]

    def card(r):
        mk, t = row_key(r)
        return (f"<div class='c{' u' if r['used'] else ''}' data-k='{mk}:{html.escape(t)}' data-t='{html.escape(r['title'], quote=True)}' data-s='{html.escape(r['source'], quote=True)}'>"
                f"<img loading=lazy src='{html.escape(r['thumb'])}'><div><b>{html.escape(r['title'][5:70])}</b><br>"
                f"<a href='{html.escape(r['source'])}' target=_blank>원본 보기</a><br>"
                f"{html.escape(r['license'])} · {html.escape(r['artist'][:50])} · {r['width']}×{r['height']}<br>{html.escape(r['note'].split(' · ', 1)[-1])}"
                + (f"<br><span class=r>제한: {html.escape(r['restrictions'][:80])}</span>" if r.get("restrictions") else "") + "</div></div>")

    for mk in ("KR", "US"):
        ks = [k for k in names if k[0] == mk and ask.get(k)]
        parts.append(f"<h1>{'한국' if mk == 'KR' else '미국'} — 볼 종목 {len(ks)}</h1>")
        for k in ks:
            parts.append(f"<section><h2>{html.escape(names[k])} <small>{k[1]} · 볼 사진 {len(ask[k])}</small><button>여기까지 봤음</button></h2><div class=g>"
                         + "".join(card(r) for r in ask[k] + [r for r in by[k] if r["used"]]) + "</div></section>")
    kept = [(k, r) for k, rs in new.items() for r in rs if out_key(r) in seen]
    sure = [(k, r) for k, rs in new.items() for r in rs if out_key(r) in ok - seen]
    parts.append(f"<h1>빌딩이 분명해 남긴 미국 사진 — {len(sure)}장</h1><details><summary>펼쳐 보기(안 보셔도 됩니다 · 뺄 사진이 있으면 누르면 됩니다)</summary><div class=g>"
                 + "".join(card(dict(r, note=names.get(k, ""))) for k, r in sure) + "</div></details>")
    parts.append(f"<h1>이미 보고 남긴 사진 — {len(kept)}장</h1><details><summary>펼쳐 보기</summary><div class=g>"
                 + "".join(card(dict(r, used="봄", note=names.get(k, ""))) for k, r in kept) + "</div></details>")
    auto = [(k, r) for k, rs in cut.items() for r in rs if r["out"] != "사용자 제외"]
    parts.append(f"<h1>내가 뺀 사진(연속 사진 · 중복 · 회사와 안 맞음 · 흑백 · 야간 · 그림 · 풍경 · 거리 · 빌딩 아님) — {len(auto)}장</h1><details><summary>펼쳐 보기(눌러도 제외 표시는 안 됩니다 — 살릴 사진은 말로)</summary><div class=g>"
                 + "".join(card(dict(r, used="뺌", note=names.get(k, "") + " · " + r["out"])) for k, r in auto) + "</div></details>")
    parts.append(f"<h1>검색 혼잡으로 다시 찾을 종목 — {len(fail)}종목</h1><p>아직 안 찾은 종목을 다 한 뒤에 다시 찾습니다. 찾은 후보는 위에 함께 보입니다.<br>"
                 + " · ".join(html.escape(f"{names[k]}({k[1]})") for k in fail) + "</p>")
    parts.append(f"<h1>새 후보 없음 — {len(none)}종목</h1><p>" + " · ".join(html.escape(f"{names[k]}({k[1]})") for k in none) + "</p>")
    # 누른 제외(building-drop) · 본 사진(building-seen)은 바로 브라우저(localStorage)에 남김 · 저장 = 건물-제외.json({picks, seen}) → --drop 으로 적용
    parts.append("<div id=bar><span id=cnt></span><button id=save>지금까지 한 것 저장</button><label><input type=checkbox id=only> 제외한 것만 보기</label></div>" + """<script>
function load(k){try{return JSON.parse(localStorage.getItem(k)||'{}')}catch(e){return {}}}
var P=load('building-drop'),S=load('building-seen'),secs=[].slice.call(document.querySelectorAll('section'));
Object.keys(P).forEach(function(s){var p=P[s],k=p.k+'|'+p.source;if(s!==k){delete P[s];P[k]=p}});
function key(c){return c.dataset.k+'|'+c.dataset.s}
function cards(e){return [].slice.call(e.querySelectorAll('.c:not(.u)'))}
function keep(){try{localStorage.setItem('building-drop',JSON.stringify(P));localStorage.setItem('building-seen',JSON.stringify(S))}catch(e){}}
function show(){var n=0,left=0,d=0;cards(document).forEach(function(c){var on=!!P[key(c)];c.classList.toggle('on',on);if(on)n++});secs.forEach(function(x){var done=true;cards(x).forEach(function(c){if(!S[key(c)])done=false});
x.classList.toggle('done',done);x.querySelector('button').textContent=done?'다시 보기':'여기까지 봤음';if(done)d++;else left+=cards(x).length});
document.getElementById('cnt').textContent='제외한 사진 '+n+'장 · 본 종목 '+d+' / '+secs.length+' · 남은 사진 '+left+'장'}
document.addEventListener('click',function(e){
if(e.target.matches('h2 button')){var x=e.target.closest('section'),i=secs.indexOf(x);
if(x.classList.contains('done'))cards(x).forEach(function(c){delete S[key(c)]});
else secs.slice(0,i+1).forEach(function(y){cards(y).forEach(function(c){S[key(c)]=1})});
keep();show();x.scrollIntoView();return}
var c=e.target.closest('.c');if(!c||e.target.tagName!='IMG'||c.classList.contains('u'))return;var k=key(c);
if(P[k])delete P[k];else P[k]={k:c.dataset.k,title:c.dataset.t,source:c.dataset.s};keep();show()});
document.getElementById('only').onchange=function(){document.body.classList.toggle('only',this.checked)};
document.getElementById('save').onclick=function(){var a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([JSON.stringify({picks:Object.values(P),seen:Object.keys(S)},null,1)],{type:'application/json'}));a.download='건물-제외.json';a.click()};
show();var f=secs.find(function(x){return !x.classList.contains('done')});if(f&&f!==secs[0])f.scrollIntoView()</script>""")
    open(os.path.join(d, "회사-건물-후보.html"), "w", encoding="utf-8").write("".join(parts))
    print(f"후보 목록: {d} — {len(names)}종목 중 {n_done} 끝 · 새 후보 있는 종목 {n_new} · 검색 혼잡 {len(fail)} · 남음 {len(todo)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["companies", "topics", "openverse", "rebuild"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--topics", help="쉼표로 주제 이름 — 그 주제만 다시 받아 후보를 더한다")
    ap.add_argument("--per", type=int, default=4, help="플리커 주제마다 최대 장수")
    ap.add_argument("--batch", choices=["1129", "1129b"], help="정해 둔 받기 묶음(공용 + 플리커)만")
    ap.add_argument("--find-only", action="store_true", help="회사 건물 사진 후보를 받지 않고 목록만(건물-후보/), 진행.json 에 기록하며 이어서")
    ap.add_argument("--count", type=int, default=0, help="--find-only 이번에 찾을 종목 수(기본 0 = 남은 것 전부, 끊고 싶을 때 Ctrl+C)")
    ap.add_argument("--dupes", action="store_true", help="회사 건물 후보에서 같은 종목 안 같은 사진을 찾아 제외.json 에 적고 후보 화면을 다시 만든다")
    ap.add_argument("--series", action="store_true", help="--dupes 와 같되 작은 그림을 새로 받지 않는다(제목 줄기 같은 연속 사진 + 받아 둔 작은 그림만)")
    ap.add_argument("--drop", help="후보 화면에서 내려받은 건물-제외.json 경로 — 제외.json 에 더하고 후보 화면을 다시 만든다")
    a = ap.parse_args()
    if a.dupes or a.series:
        return find_dupes(fetch=a.dupes)
    if a.drop:
        return drop_picks(a.drop)
    if a.find_only:
        global FIND
        FIND = True
        prog = load_prog()
        try:
            companies(a.count or None, prog)
        except KeyboardInterrupt:
            print("\n중간에 멈춤 — 끝난 종목까지 기록했습니다. 다시 돌리면 이어서 찾습니다.", flush=True)
        finally:
            write_find_list(prog)
        return
    os.makedirs(OUT, exist_ok=True)
    stats = {}
    try:
        if a.batch:
            global TOPICS
            TOPICS = BATCH_1129B if a.batch == "1129b" else BATCH_1129
            stats["주제"] = topics(per_query=3)
            stats["플리커"] = openverse(per_topic=a.per)
            return
        if a.only in (None, "topics"):
            stats["주제"] = topics(only=set(a.topics.split(",")) if a.topics else None)
        if a.only == "rebuild":
            stats["복구"] = rebuild_topics()
        if a.only == "openverse":
            stats["플리커"] = openverse(per_topic=a.per, only=set(a.topics.split(",")) if a.topics else None)
        if a.only in (None, "companies"):
            stats["회사"] = companies(a.limit)
    finally:
        write_sheet()
        json.dump(stats, open(os.path.join(OUT, "요약.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(stats.get("회사", {}), ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
