"""그림 자산 대장 — 모든 화면의 캐릭터 그림 · 스티커 · 소품 아이콘 · 선 아이콘 · 배너를 한 표로 모은다.

    python experiments/asset_catalog.py            # 목업(찾아보기 화면) + 비공개 문서 저장소의 표(doc/운영/그림-자산-대장.md)
    python experiments/asset_catalog.py --no-md    # 목업만

- 왜: 그림이 여덟 군데(강좌 · 댓글 · 차트 읽기 · 전장 · 소개 · 전망 등급 · 시황 배너 · 코드 안 선 아이콘)에 흩어져 있어
  새 글을 쓸 때 이미 있는 그림을 못 찾고 새로 만들었다. 새 글 · 새 화면은 이 표에서 먼저 찾아 다시 쓴다.
- 표는 폴더를 훑어 만든다 — 그림을 더하면 이 스크립트를 다시 돌리면 된다. 뜻(한글)은 아래 KO 에 한 줄 더한다(없으면 `뜻 없음` 으로 보임).
- 새 묶음(폴더)을 만들면 GROUPS 에 한 줄. 발행 주소가 필요하면 img_store.py SOURCES 에도 한 줄.
- 목업 = experiments/asset-catalog/output/mock_asset_catalog.html (작은 그림을 파일 안에 넣어 혼자 열림). AI 0.
- 화면 = 큰 탭(아이콘 → 캐릭터 → 프로필 → 배경 그림 → 로고) + 작은 탭(아이콘 = 꼴별, 캐릭터 = 누구별, 배경 그림 = 쓰는 곳별). 탭 = TABS · 묶음 → 탭 = place() (12-05 사용자).
- 목업 서버가 목록을 열 때 `--if-stale` 로 부른다 — 아래 WATCH 폴더의 그림이 목업보다 새로우면 다시 만든다(새 그림을 등록하면 목록이 저절로 갱신).
    python experiments/asset_catalog.py --if-stale --no-md
"""
import base64
import glob
import html
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]   # render_course 가 첫 인자를 초안 폴더로 읽지 않게
sys.path.insert(0, os.path.join(HERE, "future-diary"))
from column_icons import by_name as _ci_names
CI_NAMES = _ci_names()
OUT = os.path.join(HERE, "asset-catalog", "output", "mock_asset_catalog.html")
WATCH = [   # 그림이 들어오는 폴더 · 파일 — 새 그림 폴더를 rows() 에 더하면 여기에도 한 줄
    "course/chars", "course/icons", "course/banner", "chart-talk/chars", "chart-talk/chars/unused", "war-map/cells", "war-map/cells/src", "war-map/cells/bases.json",
    "site-pages/output/about", "comments/output/avatars", "comments/output/stickers", "comments/output/share", "my-forecast/output/grade", "market-commentary/static/mood",
    "market-commentary/static/default", "../pwa", "design_kit.py", "../alphaflow-home.html", "design-samples/build_samples.py", "asset_catalog.py",
]


def newest():
    t = 0
    for w in WATCH:
        p = os.path.join(HERE, w)
        if os.path.exists(p):
            t = max(t, os.path.getmtime(p))   # 폴더 = 파일을 더하거나 빼면 바뀐다
            if os.path.isdir(p):
                t = max([t] + [os.path.getmtime(os.path.join(p, f)) for f in os.listdir(p)])
    return t


if "--if-stale" in ARGS and os.path.exists(OUT) and os.path.getmtime(OUT) >= newest():
    sys.exit(0)   # 목업이 그림보다 새로움 — 다시 만들 것 없음
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "course"))
import design_kit as dk  # noqa: E402
import render_course as RC  # noqa: E402
from PIL import Image  # noqa: E402

MD = os.path.normpath(os.path.join(HERE, "..", "..", "alphascope-docs", "doc", "운영", "그림-자산-대장.md"))
IMG = "https://img.newfact.app/"
WHO = {"up": "상승이", "down": "하락이", "mid": "분석이", "pair": "함께", "duo": "함께"}

# 뜻(한글) — 파일 이름 열쇠 → 무엇을 하는 그림인지. 찾기 말로 쓴다(감정 · 행동 · 소품).
KO = {
    "persona_char-04": "해운대파도 — 새벽 바다에서 보드 위에 서서 두 팔을 벌리고 파도를 타는 장면",
    "persona_char-06": "마라탕수혈 — 벚꽃 날리는 언덕 계단에서 뒤돌아보며 웃는 장면(등에 우쿨렐레 가방)",
    "persona_char-11": "편지쓰는하사 — 해 질 녘 산골 언덕에 앉아 편지를 쥐고 먼 산을 바라보는 장면",
    "persona_char-17": "밤배달라이더 — 비 그친 밤 오토바이에 기대 도시 불빛을 바라보며 웃는 장면",
    "persona_char-26": "도서관4층 — 도서관 창가에서 날아든 은행잎에 손을 뻗는 가을 장면",
    "persona_char-27": "낮잠시간 — 아이들이 잠든 교실에서 손가락을 입에 대고 웃는 장면(무릎에 뜨개질)",
    "persona_char-29": "삼대오백 — 저녁 헬스장에서 아령을 거치대에 정리하며 미소 짓는 장면(목에 흰 수건)",
    "persona_char-02": "암벽타는집사 — 실내 암벽장에서 오르기 전 벽을 올려다보는 옆모습",
    "persona_char-09": "나이트근무끝 — 아침 꽃 시장에서 노란 프리지어를 안고 눈 감고 웃는 장면",
    "persona_char-10": "송도아빠 — 현관에 앉아 아들의 노란 자전거를 살피는 장면",
    "persona_char-16": "새벽코딩 — 눈 내리는 새벽 발코니에서 하늘을 보며 웃는 장면(목에 헤드폰)",
    "persona_char-21": "동탄영업맨 — 초저녁 차 창틀에 팔을 걸치고 먼 거리를 보며 미소 짓는 옆모습",
    "persona_char-28": "픽셀한칸 — 전시장 흰 벽에 기대앉아 스케치북에 그림을 그리는 장면(옆에 필름 카메라)",
    "persona_char-05": "애월헌책방 — 비 오는 날 헌책방 책장에 기대서서 책을 읽는 장면",
    "persona_char-12": "일요일수영 — 빈 실내 수영장 가장자리에 앉아 발을 담근 장면",
    "persona_char-14": "보리차한잔 — 부엌 창가에서 보리차 컵을 들고 창밖을 보는 장면",
    "persona_char-20": "일정표장인 — 유리창이 이어진 회사 복도를 걸어가는 장면",
    "persona_char-03": "창원낚시꾼 — 새벽 방파제 의자에 앉아 바다를 보며 옅게 웃는 옆모습(등불 · 낚싯대)",
    "persona_char-22": "부천분식집 — 비 오는 저녁 불 켜진 가게 문 앞에서 반갑게 웃는 장면(빨간 앞치마)",
    "persona_char-24": "가위손원장 — 미용실 거울에 비친 앞모습, 빈 의자에 두 손을 얹고 미소 짓는 장면",
    "persona_char-30": "새벽회의 — 해 뜨기 전 높은 층 창가에서 팔짱을 끼고 도시를 보는 옆모습",
    "persona_char-08": "연필깎는쌤 — 도형을 그린 칠판 앞에서 분필을 들고 학생 쪽을 보며 미소 짓는 장면",
    "persona_char-01": "둘레길가계부 — 배낭끈을 잡고 소나무 둘레길을 걸어오는 장면",
    "persona_char-13": "새벽수산시장 — 전구 켜진 새벽 시장 통로를 웃으며 걸어오는 장면(흰 상자)",
    "persona_char-18": "청송사과밭 — 과수원에서 가지에 달린 사과를 받쳐 보며 웃는 장면(꽃무늬 모자)",
    "persona_char-23": "붓글씨아저씨 — 방에서 붓으로 가로획을 긋는 장면",
    "persona_char-25": "텃밭상추 — 방의 커튼을 양쪽으로 열며 돌아보고 미소 짓는 장면",
    "persona_char-07": "새벽택시 — 새벽 거리에서 흰 천으로 자기 택시를 닦으며 미소 짓는 장면",
    "c_up_weigh": "상승이 — 양손의 상자를 견주다 무거운 쪽을 내려다봄", "c_up_water": "상승이 — 쪼그려 앉아 화분의 새싹에 물을 줌", "c_up_run": "상승이 — 옆으로 신나게 달려감",
    "c_up_calendar": "상승이 — 탁상 달력의 종이를 넘김", "c_up_lookup": "상승이 — 두 손을 허리에 얹고 위를 올려다봄",
    "c_down_stop": "하락이 — 몸을 틀고 손을 내밀어 막음", "c_down_shield": "하락이 — 둥근 방패를 들고 곁눈질", "c_down_wait": "하락이 — 턱을 괴고 앉아 모래시계를 봄",
    "c_down_chest": "하락이 — 작은 나무 상자를 토닥이며 눈 감고 흐뭇해함(오른쪽 눈 선은 받은 뒤 뒤집어 고침)", "c_down_arms": "하락이 — 팔짱을 끼고 옆을 봄",
    "c_mid_note": "분석이 — 앉아서 무릎 위 공책에 적음", "c_mid_puzzle": "분석이 — 퍼즐 조각을 들어 올려다봄", "c_mid_blocks": "분석이 — 쪼그려 앉아 블록 탑 높이를 맞춤",
    "c_mid_book": "분석이 — 엎드려 책을 읽음", "c_mid_flags": "분석이 — 빨간 깃발을 번쩍 들고 올려다봄",
    "method_list": "시장의 투자법들 목록 — 나무 선반 두 단에 양팔 저울 · 귤색 연 · 돛단배 · 유리병 셋 · 나무 상자 · 새싹 화분(사람 없음)",
    "method_char-11": "우량주 장기 투자 — 바람에 휜 어린나무 셋 옆에 그대로 선 크고 오래된 느티나무와 빈 나무 의자(사람 없음)",
    "method_char-13": "마법공식 — 파란 나무문에 나란히 달린 놋쇠 자물쇠 둘, 열쇠가 하나씩 꽂혀 있고 오른쪽 문틈으로 빛(사람 없음)",
    "method_char-04": "수익성 투자 — 기름이 같은 유리 등잔 둘, 오른쪽만 크고 환한 불꽃(사람 없음)",
    "method_char-18": "재무 건전성 점수 투자 — 가을 계곡의 나란한 나무 다리 둘, 왼쪽은 발판이 군데군데 빠지고 오른쪽은 모두 있음(사람 없음)",
    "method_char-27": "성장주 투자 — 햇빛을 받은 작은 죽순 하나와 뒤의 높은 대나무(사람 없음)",
    "method_char-22": "배당주 투자 — 한옥 처마 끝에서 한 방울씩 떨어진 빗물이 옹기 항아리에 고임(사람 없음)",
    "method_char-02": "상대 모멘텀 투자 — 구름 띠 위로 앞서 오른 열기구 둘과 구름 아래의 열기구 셋(사람 없음)",
    "method_char-03": "실적 발표 후 추세 투자 — 해 질 무렵 호수에 멀리 번져 가는 둥근 물결(사람 없음)",
    "method_char-19": "합리적 가격의 성장주 투자 — 모래 마당에서 화려한 붉은 장난감 자동차보다 앞서 달리는 수수한 나무 자동차(사람 없음)",
    "method_char-26": "이동평균 교차 매매 — 눈밭에서 좁은 자국이 넓은 자국을 가로질러 위로 올라감(사람 없음)",
    "method_char-09": "자사주 매입 투자 — 빨랫줄에 널린 크기가 같은 조각 이불 둘, 오른쪽은 조각이 여섯 장뿐이고 큼(사람 없음)",
    "method_char-08": "추세 추종 투자 — 바람을 가득 받아 나아가는 흰 돛단배와 뒤쪽의 작은 포구(사람 없음)",
    "method_char-12": "이익 전망 상향 투자 — 오른쪽으로 갈수록 고개를 드는 해바라기 다섯 송이(사람 없음)",
    "method_char-17": "배당 성장 투자 — 바닷가 모래 위의 앵무조개 단면, 칸이 바깥으로 갈수록 커짐(사람 없음)",
    "method_char-16": "능력 범위 투자 — 안개 낀 언덕의 둥근 돌담 안에 나무 다섯 그루와 꽃밭(사람 없음)",
    "method_char-24": "52주 신고가 투자 — 구름 위로 솟은 뾰족한 봉우리 바로 아래 눈 턱에 놓인 노란 텐트(사람 없음)",
    "method_char-06": "캔슬림 — 일곱 색 음판이 모두 갖춰진 나무 실로폰과 채 둘(사람 없음)",
    "method_char-28": "추세 점검표 투자 — 다섯 칸에 유리구슬이 모두 찬 나무 상자와 두 칸이 빈 뒤쪽 상자(사람 없음)",
    "method_char-07": "업종 순환 투자 — 세 밭 가운데 분홍 꽃이 핀 밭 앞으로 옮겨 온 노란 벌통(사람 없음)",
    "method_char-05": "역발상 투자 — 접힌 파라솔 넷 사이에 하나만 펼친 귤색 파라솔과 빈 의자(사람 없음)",
    "method_char-15": "자산 배분 — 큰 화분 나무와 가위로 다듬은 작은 화분 나무(사람 없음)",
    "method_char-30": "지수 투자 — 크고 작은 꽃을 모두 담은 등나무 바구니와 빈 양동이 셋(사람 없음)",
    "method_char-31": "주간 반전 투자 — 눈 무게에 휜 어린 소나무 둘 사이에서 눈을 털고 다시 일어선 한 그루(사람 없음)",
    "method_char-10": "핵심 위성 전략 — 큰 종이등 하나와 양옆의 작은 종이등 여섯(사람 없음)",
    "method_char-01": "정액 분할 매수 — 개울에 같은 크기 · 같은 간격으로 놓인 징검돌 여섯(사람 없음)",
    "method_char-20": "가치 분할 매수 — 유리병 넷, 모래가 점점 높아지고 귤색 층의 두께는 저마다 다름(사람 없음)",
    "method_char-14": "저변동성 투자 — 바람에 날리는 얇은 천 넷 사이에 가만히 드리운 노란 담요(사람 없음)",
    "method_char-21": "변동성 조절 투자 — 바람 부는 풀밭에서 귤색 천을 절반만 펼친 그늘막(사람 없음)",
    "method_char-23": "반반 전략 — 집 바깥벽의 청록색 두 짝 덧창, 왼쪽은 열려 흰 커튼이 바람에 흔들리고 오른쪽은 닫힘(사람 없음)",
    "method_char-29": "듀얼 모멘텀 — 언덕 울타리에 매인 연 둘, 높이 뜬 귤색 연에 햇빛 · 낮은 연보라색 연 · 뚜껑 열린 빈 나무 상자(사람 없음)",
    "method_char-25": "가치 투자 — 놋쇠 양팔 저울에서 작고 낡은 나무 상자가 큰 선물 상자보다 무겁게 내려간 정물(사람 없음)",
    "persona_char-15": "춘천수채화 — 창가 책상에서 손 편지를 쓰다 창밖을 보며 웃는 장면(창밖에서 들여다보는 구도)",
    "persona_char-19": "페달밟는고2 — 자전거로 바닷가에 도착해 한 팔을 번쩍 든 장면(부드러운 동화 삽화풍 · 인물 디자인 기준 그림)",
    # 모의투자 아이콘
    "mi_money": "띠 두른 돈뭉치(노랑 지폐 · 초록 띠)", "mi_money_used": "띠 두른 돈뭉치 — 회색(쓴 장)",
    # 강좌 캐릭터 컷
    "up_buy": "매수 · 신나서 삼", "up_surprised": "놀람", "up_sweat": "식은땀", "up_cry": "울상", "up_rush": "다급 · 허둥지둥", "up_regret": "후회",
    "up_wait": "기다림", "up_wonder": "갸웃 · 의아", "up_relief": "홀가분 · 안도", "down_grumpy": "못마땅", "down_happy": "밝게 웃음", "down_sulky": "시무룩",
    "down_calm": "담담", "down_coin": "동전 던지기", "down_calendar": "눈 가리고 달력 찍기", "mid_think": "고민 · 생각", "mid_explain": "설명",
    "mid_cards": "카드 섞기", "mid_caution": "주의 · 경고", "mid_magnifier": "돋보기 · 살펴봄", "mid_ruler": "줄자 · 재기(가로 컷)", "mid_scale": "저울 · 견주기(가로 컷)",
    "pair_box": "둘이 같은 상자(가로 컷)",
    # 댓글 스티커
    "down_airport": "공항 · 여행 떠남", "down_bye": "손수건 흔들며 작별", "down_extinguish": "불 끄기 · 진화", "down_float": "둥둥 뜸 · 가벼움", "down_frown": "찌푸림 · 언짢음",
    "down_hammock": "해먹 휴식 · 먹구름 무시", "down_nap": "이불 속 낮잠", "down_noear": "귀 막기 · 안 들어", "down_piggy": "저금통 · 모으기", "down_shrug": "으쓱 · 모르겠음",
    "down_spa": "온천 휴식", "down_thumb": "엄지 척 · 윙크",
    "mid_balance": "저울 위 균형(오름 · 내림 사이)", "mid_chalk": "칠판에 쓰기 · 정리", "mid_clap": "박수", "mid_eat": "햄버거 먹기", "mid_egg": "알에서 나옴 · 처음",
    "mid_gavel": "판사봉 · 판정", "mid_hourglass": "모래시계 · 기다림", "mid_map": "지도 보기 · 길 찾기", "mid_measure": "줄자로 불 재기 · 과열 재기", "mid_music": "음악 듣기 · 여유",
    "mid_peace": "싸움 말리기(빨강 · 파랑 사이)", "mid_photo": "사진 찍기 · 기록", "mid_proof": "돋보기로 증거 확인", "mid_question": "물음표 가득 · 궁금", "mid_sleep": "잠",
    "mid_stretch": "스트레칭", "mid_thanks": "꾸벅 감사", "mid_travel": "여행 · 휴가", "mid_whistle": "심판 호루라기 · 옐로카드", "mid_workout": "운동 · 아령",
    "pair_cheer": "둘이 응원", "pair_game": "둘이 게임", "pair_gym": "둘이 운동", "pair_play": "둘이 공놀이", "pair_race": "달리기 시합 · 경쟁", "pair_study": "둘이 공부",
    "pair_trip": "둘이 여행", "pair_wonder": "둘이 갸웃",
    "up_book": "차트 책 읽기 · 공부", "up_box": "상자에 숨기", "up_cheer": "환호 · 꽃가루", "up_chicken": "치킨 먹으며 울기", "up_coffee": "커피 한 잔", "up_flat": "납작 엎드림 · 녹초",
    "up_flip": "밥상 뒤엎기 · 분노", "up_flowers": "꽃다발 축하", "up_laptop": "노트북으로 차트 보기", "up_news": "신문 읽기", "up_night": "밤샘 · 이불 속 폰", "up_panic": "머리 쥐고 당황",
    "up_ponder": "턱 괴고 고민", "up_pray": "기도 · 제발", "up_recheck": "다시 확인(노트북)", "up_search": "돋보기로 찾기", "up_tablet": "태블릿 보기", "up_throw": "폰 창밖으로 던지기",
    "up_treadmill": "러닝머신 · 제자리 달리기", "up_walk": "가방 메고 걷기",
    # 차트 읽기
    "up_hello": "인사(시작)", "up_mid": "설명 중", "down_hello": "인사(시작)", "down_mid": "설명 중", "mid_hello": "인사(시작)", "mid_mid": "설명 중", "mid_bye": "끝인사", "up_bye": "끝인사",
    "down_bye_umbrella": "우산 든 끝인사(안 씀)", "mid_mid_scale": "저울 설명(안 씀)", "mid_mid_seesaw": "시소 설명(안 씀)", "up_hello_telescope": "망원경 인사(안 씀)", "up_hello_window": "창가 인사(안 씀)",
    # 소품 아이콘
    "bulb": "전구 · 알아둘 것", "calendars": "달력 두 장 · 날짜 · 기간", "chart": "막대 그래프 · 결과", "check": "체크 · 확인", "hook": "낚싯바늘 · 물림", "hourglass": "모래시계 · 기다림",
    "magnifier": "돋보기 · 정리 · 무엇을 보나", "map": "지도 · 길잡이", "memo": "메모 · 적기", "question": "물음표 말풍선 · 왜", "ruler": "자 · 재 봤습니다", "scale": "저울 · 견주기", "theater": "무대 · 이런 장면", "p_target": "과녁에 꽂힌 화살(새 꼴)", "p_money": "띠 두른 지폐 묶음 · 금화", "p_gamepad": "게임 패드", "p_flag": "체크무늬 출발 깃발", "p_telescope": "세 발 받침 망원경", "p_compass": "나침반", "p_mirror": "주황 테 돋보기", "p_magnifier": "보라 테 돋보기", "p_clipboard": "클립보드 성적표(막대 · 꺾은선)", "p_report": "꺾은선 문서", "p_stethoscope": "청진기 · 막대 그래프", "p_compare": "견주는 막대 둘",
    # 소개 페이지
    "about_daily": "우체통 앞 상승이(낮) · 날마다 소식", "about_daily_night": "우체통 앞 상승이(밤)", "about_hero": "분석이 · 상승이 차트 탁자", "about_hero_v2": "셋이 나무 아래 탁자",
    "about_pick": "종이 더미 앞 상승이 · 고르기", "about_record": "서가 앞 하락이 · 상승이 · 기록", "about_rule": "해바라기 키 재기 · 규칙", "about_wait": "노을 길 상승이 · 하락이 · 기다림",
    "ic_compare": "견주기(막대와 점선)", "ic_data": "자료(원통)", "ic_fact": "사실(도장)", "ic_forecast": "전망(망원경)", "ic_issue": "이슈(확성기)", "ic_news": "뉴스(신문)",
    "ic_people": "인물 발언(말풍선)", "ic_record": "기록(책 더미)", "ic_report": "리포트(차트 문서)", "ic_rule": "규칙(계산기)", "ic_shield": "원칙(방패)", "ic_sprout": "앞으로(새싹)",
    "ic_stock": "종목(막대)", "ic_story": "글(연필)", "ic_study": "공부(학사모)", "ic_tools": "만드는 법(톱니)", "say_down": "모래시계 든 하락이(강조 줄)", "say_up": "돋보기 든 상승이(강조 줄)",
    # 전망 등급
    "g1": "1단계 구겨진 원고", "g2": "2단계 첫 책", "g3": "3단계 돋보기 캠코더", "g4": "4단계 잠수 헬멧", "g5": "5단계 박수", "g6": "6단계 극장 간판", "g7": "7단계 서치라이트", "g8": "8단계 거장",
    # 배너
    "home_banner": "홈 주식 공부 배너", "top_banner": "글 위 주식 공부 띠 배너", "study_head": "강좌 목록 머리 그림", "share_study": "강좌 공유 썸네일(1200×600)", "share_investors": "Newfact 가상 투자자 공유 썸네일 — 장면 그림 여섯 장 묶음(1200×600)", "share_methods": "시장의 투자법들 공유 썸네일 — 목록 맨 위 그림(1200×600)",
    "market-up": "시황 분위기 — 오름", "market-flat": "시황 분위기 — 보합", "market-down": "시황 분위기 — 내림",
    "strong_up": "시황 기본 배너 — 크게 오름", "up": "시황 기본 배너 — 오름", "flat": "시황 기본 배너 — 보합", "down": "시황 기본 배너 — 내림", "plunge": "시황 기본 배너 — 급락",
    "logo": "Newfact 로고 표시(SVG)", "logo_newfact": "Newfact 공식 로고(표시 + 글자, SVG 원본)", "share_logo": "공유 썸네일(로고 + Newfact, 1200×600)", "icon-192": "앱 아이콘 192", "icon-512": "앱 아이콘 512", "apple-touch-icon": "애플 홈 화면 아이콘", "favicon-48": "파비콘",
}
COLUMN = {   # 칼럼 홈 카드 컷 — 이름 → (누구, 뜻)
    "santa": ("상승이", "산타 · 선물 자루(산타 랠리)"), "selfdrive": ("상승이", "자율주행 자동차 · 운전대에서 손 뗌"), "glasses": ("상승이", "똑똑한 안경 · 떠 있는 화면"),
    "robot": ("상승이", "사람 모양 로봇과 하이파이브"), "bio": ("상승이", "실험 가운 · 주사기 · 플라스크(새 약)"), "quantum": ("상승이", "양자 컴퓨터 · 금 간 자물쇠"),
    "newyear": ("상승이", "수정 구슬 · 고깔 모자(새해 전망)"), "santa_no": ("하락이", "빈 자루 산타(산타가 오지 않음)"), "santa_hat": ("상승이", "산타 모자만 · 손 들어 인사(칼럼 결론 말풍선)"), "tariff": ("하락이", "세관원 · 차단봉 · 컨테이너(관세)"),
    "agent": ("하락이", "의자에서 쉼 · 비서 로봇이 대신 일함"), "peace_oil": ("하락이", "올리브 가지 · 기름 드럼통 · 비둘기(종전 · 유가)"),
    "peace_wheat": ("하락이", "밀 이삭 · 벗은 철모에 해바라기(종전 · 곡물)"), "congress": ("하락이", "의사당 · 의사봉 · 투표함(의회)"),
    "quantum_no": ("하락이", "빛 꺼진 양자 컴퓨터 · 멀쩡한 자물쇠 · 으쓱(칼럼 2편 결론)"), "quantum_coin": ("하락이", "비트코인 동전을 얼굴 옆에 듦 · 갸웃"),
    "down_talk": ("하락이", "손가락 하나 세우고 말하기(리포트 칼럼 결론 말풍선 옆)"), "up_talk": ("상승이", "두 손 왼쪽으로 펴 설명하기(리포트 칼럼 결론 말풍선 옆)"),
    "mid_talk": ("분석이", "날개 펴 왼쪽 가리키기(리포트 칼럼 결론 말풍선 옆)"),
    "merger_gift": ("상승이", "선물 상자를 받아 듦 · 작은 로켓(합병 · 웃돈 받는 쪽)"), "merger_look": ("하락이", "돋보기로 손 위 별을 들여다봄(수혜주는 아직 기대)"), "merger_keep": ("상승이", "선물 상자를 품에 꼭 안고 윙크 · 작은 로켓(합병 무산 · 웃돈을 내지 않게 된 쪽)"),
}
KO_WAR = {   # 전장 일지 컷(군모 · 배낭 차림) — 강좌 컷과 열쇠가 겹쳐 따로
    "down_arms": "팔짱 · 눈 감음", "down_box": "상자 나르기", "down_grumpy": "못마땅", "down_nod": "끄덕", "down_pack": "짐 싸기", "down_point": "가리키기", "down_shrug": "으쓱",
    "down_sky": "하늘 올려다봄", "down_smile": "미소", "down_stop": "멈춰 손짓", "down_tea": "그루터기에서 차 한 잔", "down_walk": "걷기", "down_wave": "손 흔들기", "down_wide": "놀란 눈",
    "duo_carry": "둘이 짐 나르기", "duo_five": "하이파이브", "duo_rest": "둘이 쉬기",
    "mid_chalk": "지시봉으로 짚기", "mid_clap": "박수", "mid_halt": "정지 손짓", "mid_lamp": "등불 들기", "mid_ledger": "장부 쓰기", "mid_map": "지도 보기", "mid_nod": "끄덕",
    "mid_pointer": "지휘봉", "mid_radio": "무전기", "mid_scope": "망원경", "mid_sigh": "한숨", "mid_think": "생각",
    "up_bandage": "붕대 · 다침", "up_doze": "졸음", "up_flag": "깃발 들고 전진", "up_go": "돌격 가리킴", "up_head": "머리 쥠", "up_hurray": "만세", "up_jump": "깜짝 뜀",
    "up_listen": "귀 기울임", "up_lookback": "뒤돌아봄 · 식은땀", "up_pant": "헐떡임", "up_sit": "주저앉아 한숨", "up_sweat": "식은땀", "up_tilt": "갸웃", "up_tiptoe": "살금살금",
}
AVATAR = {"a": "동물", "p": "히어로", "f": "음식", "g": "식물", "j": "직업", "m": "Newfact 가상 투자자"}
GLYPH_KO = {"calendar": "달력", "news": "뉴스", "trend": "오름 추세", "trend_down": "내림 추세", "pulse": "맥박 · 변동", "bars": "막대", "volume": "거래량", "target": "과녁 · 목표가",
            "gauge": "계기판", "range": "범위", "pie": "원그래프 · 비중", "building": "건물 · 기업", "scale": "저울 · 비교", "clock": "시계", "person": "사람 · 인물",
            "t_air": "항공", "t_travel": "여행", "t_chem": "화학", "t_build": "건설", "t_defense": "방산", "t_oil": "원유", "t_refine": "정유", "t_ship": "조선 · 해운", "t_car": "자동차",
            "t_phone": "휴대폰", "t_shop": "쇼핑 · 경기소비재", "t_steel": "철강", "t_solar": "태양광", "t_chip": "반도체 · 기술", "t_tool": "기계 · 산업재",
            "s_fin": "금융", "s_health": "헬스케어", "s_estate": "부동산", "s_comm": "커뮤니케이션", "s_staples": "필수소비재", "s_util": "유틸리티", "s_material": "소재", "gift": "선물 · 연말"}

GROUP_USE = {   # 묶음 → 지금 쓰는 화면(표 머리 요약)
    "강좌 캐릭터 컷": "주식 공부 강좌 글 · 칼럼(강조 줄 · 대결 · 말풍선) · 댓글 스티커", "댓글 스티커": "댓글 · 토론 스티커, 강좌 입문 과정 강조 줄 일부",
    "입문 과정 혼자 컷": "주식 처음 시작하기(입문) 대사 줄", "입문 과정 장면": "주식 처음 시작하기(입문) 이야기 그림", "소품 아이콘": "강좌 · 칼럼 소제목 · 체크 목록, 소개 페이지 일부",
    "강좌 편 아이콘": "주식 공부 목록 페이지", "차트 읽기 컷": "종목 페이지 `차트 읽기` · 댓글 스티커(인사 · 중간 · 끝인사)", "전장 일지 컷": "가상 전장 지도 삽화 재료(발행 전)",
    "소개 삽화": "Newfact 소개 페이지", "소개 아이콘": "Newfact 소개 페이지 항목 아이콘", "댓글 프로필": "댓글 · 토론 프로필(회원 · 캐릭터)", "전망 등급": "내가 생각한 전망 시나리오(발행 전)",
    "배너": "홈 · 글 위 띠 · 강좌 목록 · 시황 해설 · 앱 아이콘", "선 아이콘 — 카드 머리": "리포트 · 종목 페이지 카드 제목 옆(dk 카드 머리)", "선 아이콘 — 업종": "수혜 테마 · 업종 카드",
    "원형 아이콘": "소제목 · 구획 제목 앞(기본형 회색 원) · 검색 · 수혜 테마 · 시황 업종 줄", "네모 아이콘": "강조 카드 · 질문 줄 · 홈 카드 제목 앞(강조형 색 네모)",
    "안내 아이콘": "안내 글 · 주의 · 툴팁 · 링크", "전장 일지 바탕": "전장 일지 삽화 바탕 카드(발행 전)",
}
TOKEN = {v: k for k, v in RC.CHARS.items()}                       # up_buy → 상승이-매수
TOKEN.update({v[0]: k for k, v in RC.WIDE.items()})                # pair_box → 둘-같은상자
EMOJI = {}
for e, n in RC.ICONS.items():
    EMOJI.setdefault(n, []).append(e)
STK_DIR = os.path.join(HERE, "comments", "output", "stickers")


def who_of(key):
    return WHO.get(key.split("_")[0], "")


def rows():
    """[(묶음, 누구, 뜻, 글에서 쓰는 말, 파일(저장소 기준), 발행 주소, 그림 경로 또는 SVG)]"""
    R = []
    add = lambda *a: R.append(a)   # noqa: E731
    C = os.path.join(HERE, "course", "chars")
    # 1 강좌 캐릭터 컷(원본 있는 것) — 초안 `{이름}` 으로 부름
    for f in sorted(glob.glob(os.path.join(C, "*.webp"))):
        k = os.path.basename(f)[:-5]
        if k.startswith(("c_", "t_", "solo_", "scene_", "column_")):
            continue
        tok = TOKEN.get(k)
        use = (f"[컷] {{{tok}}} | 한 줄 글" if k in {v[0] for v in RC.WIDE.values()} else f"{{{tok}}}") if tok else "CHARS 표에 줄을 더해야 씀"
        add("강좌 캐릭터 컷", who_of(k), KO.get(k, ""), use, f"experiments/course/chars/{k}.webp", IMG + f"study/{k}.webp", f)
    # 2 스티커(c_ 만 있는 것 + 위 컷의 스티커 판)
    for f in sorted(glob.glob(os.path.join(C, "c_*.webp"))):
        k = os.path.basename(f)[2:-5]
        base = os.path.exists(os.path.join(C, k + ".webp"))
        if base:
            continue   # 위 묶음과 같은 그림 — 스티커 판 주소는 문서 머리말에 규칙으로
        tok = TOKEN.get(k)
        use = f"댓글 스티커 `{k}`" + (f" · 강좌 강조 줄 `> {{{tok}}} 문장`" if tok else " · 글에 쓰려면 CHARS 표에 줄 더하기(강조 줄만)")
        stk = os.path.exists(os.path.join(STK_DIR, f"c_{k}.webp"))
        add("댓글 스티커", who_of(k), KO.get(k, ""), use, f"experiments/course/chars/c_{k}.webp", (IMG + f"board/stickers/c_{k}.webp") if stk else IMG + f"study/c_{k}.webp", f)
    # 칼럼 홈 카드 컷 — 홈 `Newfact 칼럼` 카드 오른쪽 그림(칼럼 한 편에 한 장)
    for f in sorted(glob.glob(os.path.join(C, "column_*.webp"))):
        k = os.path.basename(f)[7:-5]
        who, ko = COLUMN.get(k, ("", ""))
        use = "칼럼 1편 본문 결론 말풍선 왼쪽(`[대결]` `{상승이-산타모자}`)" if k == "santa_hat" else "칼럼 1편 본문 결론 말풍선 오른쪽 · 홈 `Newfact 칼럼` 카드 예비" if k == "santa_no" else "홈 `Newfact 칼럼` 카드 그림(future-diary/mock_home_column.py CARDS img)"
        add("칼럼 홈 카드 컷", who, ko, use, f"experiments/course/chars/column_{k}.webp", IMG + f"study/column_{k}.webp", f)
    # 3 입문 과정 혼자 컷 · 장면
    for f in sorted(glob.glob(os.path.join(C, "solo_*.webp"))):
        k = os.path.basename(f)[5:-5]
        add("입문 과정 혼자 컷", k.split("-")[0], k.split("-", 1)[1], f"{{{k}}}", f"experiments/course/chars/solo_{k}.webp", IMG + f"study/solo_{k}.webp", f)
    for f in sorted(glob.glob(os.path.join(C, "scene_*.webp"))):
        k = os.path.basename(f)[6:-5]
        add("입문 과정 장면(가로 16:9)", "장면", k.replace("-", " "), f"[장면] {k} | 그림 설명", f"experiments/course/chars/scene_{k}.webp", IMG + f"study/scene_{k}.webp", f)
    # 4 소품 아이콘
    for f in sorted(glob.glob(os.path.join(HERE, "course", "icons", "*.webp"))):
        k = os.path.basename(f)[:-5]
        if k.startswith("col_"):
            n = k[4:]
            d, w = CI_NAMES.get(n, ("", []))
            add("칼럼 소품 아이콘", "소품", d.split(" — ")[0], "홈 칼럼 카드 그림 64px(column_icons.pick) · 낱말: " + " · ".join(w), f"experiments/course/icons/{k}.webp", IMG + f"study/{k}.webp", f)
        elif k.startswith("mi_"):
            add("모의투자 아이콘", "소품", KO.get(k, ""), "모의투자 `다시 시작` 카드 남은 장(mock_invest.settings_parts) — 쓴 장은 _used", f"experiments/course/icons/{k}.webp", IMG + f"study/{k}.webp", f)
        elif k.startswith("ep_"):
            add("강좌 편 아이콘", "소품", "강좌 목록 " + k[3:] + "편", "강좌 목록(render_list.py)이 편 번호로 부름", f"experiments/course/icons/{k}.webp", IMG + f"study/{k}.webp", f)
        else:
            add("소품 아이콘(소제목)", "소품", KO.get(k, ""), "`## " + " ".join(EMOJI.get(k, ["?"])) + " 제목` · `- [v]` 는 check", f"experiments/course/icons/{k}.webp", IMG + f"study/{k}.webp", f)
    # 5 차트 읽기
    for sub, note in (("", ""), ("unused", " (올리지 않음)")):
        for f in sorted(glob.glob(os.path.join(HERE, "chart-talk", "chars", sub, "*.webp"))):
            k = os.path.basename(f)[:-5]
            add("차트 읽기 컷" + note, who_of(k), KO.get(k, ""), "종목 페이지 `차트 읽기`(chart_talk.FACE) · 댓글 스티커 hello · middle · byebye", f"experiments/chart-talk/chars/{sub + '/' if sub else ''}{k}.webp",
                "" if sub else IMG + f"chart/{k}.webp", f)
    # 6 전장 컷
    for f in sorted(glob.glob(os.path.join(HERE, "war-map", "cells", "*.webp"))):
        k = os.path.basename(f)[:-5]
        add("전장 일지 컷(군모 · 배낭)", who_of(k), KO_WAR.get(k, ""), "전장 일지 삽화 재료(war-map) — 발행 주소 없음", f"experiments/war-map/cells/{k}.webp", "", f)
    # 7 소개 페이지
    for f in sorted(glob.glob(os.path.join(HERE, "site-pages", "output", "about", "*.webp"))):
        k = os.path.basename(f)[:-5]
        g = "소개 아이콘(주황 · 굵은 선)" if k.startswith("ic_") else "소개 삽화 · 강조 캐릭터"
        add(g, "소품" if k.startswith("ic_") else "장면", KO.get(k, ""), "소개 페이지(render_site_pages.ABOUT_IMG)", f"experiments/site-pages/output/about/{k}.webp", IMG + f"about/{k}.webp", f)
    # 8 댓글 프로필
    for f in sorted(glob.glob(os.path.join(HERE, "comments", "output", "avatars", "*.webp"))):
        k = os.path.basename(f)[:-5]
        add("댓글 프로필 그림", "프로필", AVATAR.get(k[0], "") + " " + k[1:], f"프로필 id `{k}`", f"experiments/comments/output/avatars/{k}.webp", "" if k[0] == "m" else IMG + f"board/avatars/{k}.webp", f)   # m = Newfact 가상 투자자(목업만, 아직 그림 저장소에 안 올림)
    # 8-1 캐릭터 소개 장면 그림 — 인물마다 한 장(personas.json intro.scenes), 아직 발행 주소 없음
    for f in sorted(glob.glob(os.path.join(HERE, "comments", "output", "personas", "*.webp"))):
        k = os.path.basename(f)[:-5]
        add("캐릭터 소개 장면 그림", "장면", KO.get("persona_" + k, ""), "캐릭터 자기소개 글 머리 줄 아래(mock_personas.scene_html)", f"experiments/comments/output/personas/{k}.webp", "", f)
    # 8-2 투자법 상단 그림 — 투자법마다 한 장(사람 없는 상징 물건), 아직 발행 주소 없음
    for f in sorted(glob.glob(os.path.join(HERE, "comments", "output", "methods", "*.webp"))):
        k = os.path.basename(f)[:-5]
        add("투자법 상단 그림", "장면", KO.get("method_" + k, ""), "시장의 투자법들 한 페이지 맨 위(mock_methods.scene_html)", f"experiments/comments/output/methods/{k}.webp", "", f)
    # 9 전망 등급 · 배역
    G = os.path.join(HERE, "my-forecast", "output", "grade")
    for f in sorted(glob.glob(os.path.join(G, "g[1-8].png"))) + sorted(glob.glob(os.path.join(G, "cast_[1-8].webp"))):
        k = os.path.splitext(os.path.basename(f))[0]
        add("전망 등급 아이콘 · 배역 그림", "소품" if k.startswith("g") else "장면", KO.get(k, "등급 " + k[-1] + "단계 배역 그림"), "내가 생각한 전망 시나리오(grade_icons.py · cast)", f"experiments/my-forecast/output/grade/{os.path.basename(f)}", "", f)
    # 10 배너
    for pat, where in (("course/banner/*.webp", "study/"), ("course/banner/share_*.jpg", "study/"), ("comments/output/share/share_*.jpg", "board/share/"), ("market-commentary/static/mood/*.webp", ""), ("market-commentary/static/default/*.webp", "")):
        for f in sorted(glob.glob(os.path.join(HERE, pat))):
            k = os.path.splitext(os.path.basename(f))[0]
            add("배너", "배너", KO.get(k, ""), "강좌 · 홈 배너" if "course" in pat else "카카오톡 공유 · og:image(publish_investors_page · publish_methods_page)" if "share" in pat else "시황 해설 배너(banner.py)", "experiments/" + pat.rsplit("/", 1)[0] + "/" + os.path.basename(f), (IMG + where + os.path.basename(f)) if where else "", f)
    for f in sorted(glob.glob(os.path.join(HERE, "..", "pwa", "*.png")) + glob.glob(os.path.join(HERE, "..", "pwa", "logo_newfact.svg"))):
        k = os.path.splitext(os.path.basename(f))[0]
        src = f'<img src="data:image/svg+xml;base64,{base64.b64encode(open(f, "rb").read()).decode()}" alt="" style="max-width:100%;max-height:60px">' if f.endswith(".svg") else f
        add("로고 · 앱 아이콘", "로고", KO.get(k, ""), "공식 로고 원본 — 새 로고 그림은 여기서 만든다" if k == "logo_newfact" else "앱 아이콘 · 공유 그림(pwa/)", "pwa/" + os.path.basename(f), "", src)
    # 11 선 아이콘(코드 안 SVG)
    svg = lambda inner: (f'<svg viewBox="0 0 16 16" width="44" height="44" fill="none" stroke="#111" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')   # noqa: E731
    for k, inner in dk.ICON_GLYPHS.items():
        g = "선 아이콘 — 업종 · 테마" if k[:2] in ("t_", "s_") else "선 아이콘 — 카드 머리"
        add(g, "선", GLYPH_KO.get(k, ""), f"dk.ICON_GLYPHS[\"{k}\"]", "experiments/design_kit.py", "", svg(inner))
    # 12 원형 아이콘(기본형 — 회색 면 원 안 선 그림) · 네모 아이콘(강조형 — 색 면 네모 안 흰 그림) · 안내 아이콘(가이드라인 8절)
    sys.path.insert(0, os.path.join(HERE, "design-samples"))
    sys.path.insert(0, os.path.join(HERE, "issue_store"))
    import build_samples as BS  # noqa: E402 — 기본형 쓰는 곳 표 · 홈 카드 제목 아이콘
    big = lambda h: h.replace('width="22px"', "").replace("width:22px;height:22px", "width:44px;height:44px")   # noqa: E731
    for k, u in BS.SOFT_USES:
        add("원형 아이콘 — 소제목 · 검색", "원형", GLYPH_KO.get(k, k), f"dk.soft_icon(\"{k}\") — {u}", "experiments/design_kit.py", "", dk.soft_icon(k, size=44))
    for k, u in BS.THEME_USES:
        add("원형 아이콘 — 수혜 테마", "원형", u, f"dk.soft_icon(\"{k}\") — Hot Issue `수혜주는?` 테마 이름 앞", "experiments/design_kit.py", "", dk.soft_icon(k, size=44))
    for name, k in dk.SECTOR_ICON.items():
        add("원형 아이콘 — 업종", "원형", name, f"dk.soft_icon(\"{k}\") — 시황 해설 업종 줄 앞(dk.SECTOR_ICON)", "experiments/design_kit.py", "", dk.soft_icon(k, size=44))
    import hypo_pages as HP  # noqa: E402
    add("네모 아이콘 — 강조", "네모", "증시 전망 저울", "hypo_pages.scale_icon(24) — 질문 줄 · 목록 줄(18)", "experiments/issue_store/hypo_pages.py", "", HP.scale_icon(44))
    for c, h in BS.home_icons():
        add("네모 아이콘 — 강조", "네모", "홈 카드 제목 " + c, "홈 카드 제목 앞(.report-icon) — 새로 만들 때 dk.solid_icon(그림, 색)", "alphaflow-home.html", "",
            h.replace("width:24px;height:24px;border-radius:6px", "width:44px;height:44px;border-radius:11px").replace('width="16" height="16"', 'width="29" height="29"'))
    for name, ko, use in (("INFO_ICON", "안내 i", "안내 글 앞(dk.guide)"), ("EXCL_ICON", "느낌표", "주의 · 한계 한 줄 앞"), ("QUESTION_ICON", "물음표", "툴팁 — 누르면 팝업"),
                          ("LINK_ICON", "링크", "링크 줄"), ("OUT_ICON", "바깥 링크", "바깥 사이트로")):
        icon = getattr(dk, name, None) or getattr(HP, name, "")
        add("안내 아이콘", "안내", ko, f"dk.{name} — {use}", "experiments/design_kit.py", "", f'<span style="display:inline-flex;color:#4B5563;transform:scale(2.4);">{icon}</span>')
    # 13 전장 일지 바탕 카드(삽화 바탕 — 칸마다 고르는 후보, war-map/cells/bases.json)
    import json
    for b in json.load(open(os.path.join(HERE, "war-map", "cells", "bases.json"), encoding="utf-8"))["bases"]:
        f = os.path.join(HERE, "war-map", "cells", b["file"])
        if os.path.exists(f):
            add("전장 일지 바탕 카드", "장면", f"{b.get('id', '')} {b.get('group', '')} · {b.get('place', '')} · {b.get('action') or b.get('pose', '')}" + ("" if b.get("valid") else " (안 씀)"),
                "전장 일지 삽화 바탕(pick_cards.py 가 칸마다 고름)", f"experiments/war-map/cells/{b['file']}", "", f)
    return R


TABS = [   # (큰 탭, [작은 탭]) — 순서 = 화면 순서. 아이콘이 먼저(12-05 사용자)
    ("아이콘", ["선", "원형", "네모", "컬러면", "외곽선 없음", "등급"]),   # 선 = 안내 아이콘 포함 · 컬러면 = 강좌 소품 · 소개 아이콘(색이 칠해진 그림 아이콘) · 외곽선 없음 = 칼럼 소품 아이콘(캐릭터 그림체)
    ("캐릭터", ["상승이", "하락이", "분석이", "함께"]),
    ("프로필", []),
    ("배경 그림", ["전장 일지", "전망", "시황", "강좌", "소개"]),   # 만드는 중인 것 앞 · 끝난 것 뒤(12-05)
    ("로고", []),
]


def place(group, who, path):
    """묶음 → (큰 탭, 작은 탭). 새 묶음을 rows() 에 더하면 여기 한 줄."""
    if group.startswith(("소품 아이콘", "강좌 편 아이콘", "소개 아이콘")):
        return "아이콘", "컬러면"
    if group.startswith("칼럼 소품 아이콘"):
        return "아이콘", "외곽선 없음"
    if group.startswith("선 아이콘"):
        return "아이콘", "선"
    if group.startswith("원형 아이콘"):
        return "아이콘", "원형"
    if group.startswith("네모 아이콘"):
        return "아이콘", "네모"
    if group.startswith("안내 아이콘"):
        return "아이콘", "선"
    if group.startswith("전망 등급"):
        return ("아이콘", "등급") if who == "소품" else ("배경 그림", "전망")
    if group.startswith("댓글 프로필"):
        return "프로필", ""
    if group.startswith(("입문 과정 장면",)):
        return "배경 그림", "강좌"
    if group.startswith("전장 일지 바탕"):
        return "배경 그림", "전장 일지"
    if group.startswith("소개 삽화"):
        return "배경 그림", "소개"
    if group.startswith("로고"):
        return "로고", ""
    if group == "배너":
        return "배경 그림", ("시황" if "market-commentary" in path else "강좌")
    return "캐릭터", (who if who in ("상승이", "하락이", "분석이") else "함께")   # 강좌 · 스티커 · 칼럼 · 입문 혼자 · 차트 읽기 · 전장 컷


def thumb(path, px=96):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((px * 2, px), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=70)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


CSS = """
*{box-sizing:border-box}body{margin:0;font-family:'Noto Sans KR',system-ui,sans-serif;color:#111;background:#F8FAFC}
.top{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #E2E8F0;padding:12px 14px}
h1{font-size:19px;line-height:26px;margin:0 0 4px}.sub{font-size:13px;line-height:19px;color:#64748B;margin:0 0 10px}
#q{width:100%;font-size:16px;padding:9px 12px;border:1px solid #CBD5E1;border-radius:9px;background:#fff}
.chips{display:flex;gap:6px;overflow-x:auto;padding:9px 0 0}.chip{flex:none;font-size:13px;line-height:18px;padding:5px 10px;border:1px solid #E2E8F0;border-radius:14px;background:#fff;color:#475569;cursor:pointer}
.chip[aria-pressed=true]{border-color:#111;color:#111;font-weight:700}.chip .n{margin-left:5px;color:#94A3B8;font-weight:400}
.subs{display:flex;gap:6px;overflow-x:auto;padding:7px 0 0}.subs[hidden]{display:none}.chip.sm{font-size:12px;line-height:16px;padding:4px 9px;background:#F8FAFC}
h2{font-size:16px;line-height:22px;margin:22px 14px 8px}.cnt{font-weight:400;color:#64748B;font-size:13px;margin-left:5px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:8px;padding:0 14px}
.card{background:#fff;border:1px solid #E2E8F0;border-radius:11px;padding:9px;display:flex;flex-direction:column;gap:5px;min-width:0}
.pic{height:96px;display:flex;align-items:center;justify-content:center;background:#F8FAFC;border-radius:8px}.pic img{max-width:100%;max-height:96px;display:block}
.ko{font-size:14px;line-height:19px;font-weight:700}.who{font-size:12px;line-height:16px;color:#64748B}
.use{font-size:12px;line-height:17px;color:#0F766E;background:#F0FDFA;border:1px solid #CCFBF1;border-radius:6px;padding:4px 6px;cursor:pointer;overflow-wrap:anywhere;text-align:left;font-family:inherit}
.f{font-size:11px;line-height:15px;color:#94A3B8;overflow-wrap:anywhere}.none{color:#B45309}
#toast{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);background:#fff;border:1px solid #111;border-radius:9px;padding:8px 14px;font-size:14px;display:none}
"""
JS = """
var q=document.getElementById('q'),tabs=[].slice.call(document.querySelectorAll('.chips .chip')),T=tabs.length?tabs[0].getAttribute('data-t'):'',S='';
function firstSub(){var d=document.querySelector('.subs[data-t="'+T+'"]');S='';if(d){var c=d.querySelectorAll('.chip');c.forEach(function(x,i){x.setAttribute('aria-pressed',i===0);});if(c.length)S=c[0].getAttribute('data-s');}}   // 작은 탭 = 첫 칸을 고른 채로(전체 없음)
function run(){var t=q.value.trim().toLowerCase();document.querySelectorAll('section').forEach(function(s){
var on=t?true:(s.getAttribute('data-t')===T&&(!S||s.getAttribute('data-sb')===S)),n=0;   // 찾기 = 모든 탭에서
s.querySelectorAll('.card').forEach(function(c){var ok=on&&(!t||c.getAttribute('data-s').indexOf(t)>=0);c.style.display=ok?'':'none';if(ok)n++;});
s.style.display=n?'':'none';s.querySelector('.cnt').textContent=n+'개';});}
tabs.forEach(function(b){b.addEventListener('click',function(){T=b.getAttribute('data-t');S='';tabs.forEach(function(x){x.setAttribute('aria-pressed',x===b);});
document.querySelectorAll('.subs').forEach(function(d){var me=d.getAttribute('data-t')===T;d.hidden=!me;});firstSub();run();window.scrollTo(0,0);});});
document.querySelectorAll('.subs .chip').forEach(function(b){b.addEventListener('click',function(){S=b.getAttribute('data-s');b.parentNode.querySelectorAll('.chip').forEach(function(x){x.setAttribute('aria-pressed',x===b);});run();window.scrollTo(0,0);});});
q.addEventListener('input',run);firstSub();run();
document.addEventListener('click',function(e){var u=e.target.closest('.use');if(!u)return;var v=u.getAttribute('data-copy');(navigator.clipboard?navigator.clipboard.writeText(v):Promise.reject()).catch(function(){});
var t=document.getElementById('toast');t.textContent='복사: '+v;t.style.display='block';clearTimeout(window._tt);window._tt=setTimeout(function(){t.style.display='none';},1400);});
"""


def page(R):
    groups, order = {}, []
    for r in R:
        key = place(r[0], r[1], r[4]) + (r[0],)
        if key not in groups:
            order.append(key)
        groups.setdefault(key, []).append(r)
    rank = {t: (i, {sb: j for j, sb in enumerate(subs)}) for i, (t, subs) in enumerate(TABS)}
    order.sort(key=lambda k: (rank[k[0]][0], rank[k[0]][1].get(k[1], 99)))   # 큰 탭 → 작은 탭 순, 같은 칸 안은 rows() 순
    n_tab = {t: sum(len(groups[k]) for k in order if k[0] == t) for t, _ in TABS}
    n_sub = {}
    for k in order:
        n_sub[(k[0], k[1])] = n_sub.get((k[0], k[1]), 0) + len(groups[k])
    tabs = "".join(f'<button class="chip" type="button" data-t="{t}" aria-pressed="{str(i == 0).lower()}">{t}<span class="n">{n_tab[t]}</span></button>'
                   for i, (t, _) in enumerate(TABS) if n_tab[t])
    subs = "".join(f'<div class="subs" data-t="{t}"{"" if i == 0 else " hidden"}>' + "".join(f'<button class="chip sm" type="button" data-s="{sb}" aria-pressed="false">{sb}<span class="n">{n_sub[(t, sb)]}</span></button>' for sb in sb_list if n_sub.get((t, sb)))
                   + "</div>" for i, (t, sb_list) in enumerate(TABS) if sb_list and n_tab[t])
    secs = []
    for key in order:
        t, sb, g = key
        cards = []
        for (_, who, ko, use, path, url, src) in groups[key]:
            pic = src if src.lstrip().startswith(("<svg", "<span", "<img")) else f'<img loading="lazy" src="{thumb(src)}" alt="">'
            copy = use.split("`")[1] if "`" in use and not use.startswith(("{", "dk.")) else use.split(" — ")[0]
            s = html.escape(" ".join([g, t, sb, who, ko, use, path]).lower(), quote=True)
            cards.append(f'<div class="card" data-s="{s}"><div class="pic">{pic}</div><div class="ko{"" if ko else " none"}">{html.escape(ko or "뜻 없음 — KO 에 한 줄")}</div>'
                         f'<div class="who">{html.escape(who)}</div><button class="use" type="button" data-copy="{html.escape(copy, quote=True)}">{html.escape(use)}</button>'
                         f'<div class="f">{html.escape(path)}</div>' + (f'<div class="f">{html.escape(url)}</div>' if url else '<div class="f none">발행 주소 없음</div>') + "</div>")
        head = f"{sb} · {g}" if t == "캐릭터" else g   # 캐릭터 = 같은 묶음이 누구별로 나뉘어 이름 앞에 누구
        secs.append(f'<section data-t="{t}" data-sb="{sb}"><h2>{html.escape(head)}<span class="cnt">{len(cards)}개</span></h2><div class="grid">{"".join(cards)}</div></section>')
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>그림 자산 대장 — 목업</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700&display=swap" rel="stylesheet">'
            f"<style>{CSS}</style></head><body><div class=\"top\"><h1>그림 자산 대장</h1><p class=\"sub\">모든 화면의 아이콘 · 캐릭터 · 배경 그림 {len(R)}개. 새 글 · 새 화면은 여기서 먼저 찾아 다시 씁니다. "
            '청록 칸을 누르면 글에 적는 말이 복사됩니다.</p><input id="q" type="search" placeholder="뜻 · 이름으로 찾기 (예: 기다림, 돋보기, 축하, 반도체)" autocomplete="off">'
            f'<div class="chips">{tabs}</div>{subs}</div>{"".join(secs)}<div style="height:40px"></div><div id="toast"></div><script>{JS}</script></body></html>')


def markdown(R):
    R = sorted(R, key=lambda r: (lambda k: ([t for t, _ in TABS].index(k[0]), dict(TABS)[k[0]].index(k[1]) if k[1] in dict(TABS)[k[0]] else 99))(place(r[0], r[1], r[4])))
    groups, order = {}, []
    for r in R:
        if r[0] not in groups:
            order.append(r[0])
        groups.setdefault(r[0], []).append(r)
    out = ["# 그림 자산 대장 — 캐릭터 그림 · 스티커 · 아이콘 통합 표", "",
           "**이 파일은 `python experiments/asset_catalog.py` 가 만든다 — 손으로 고치지 않는다.** 뜻(한글)을 고치려면 그 스크립트의 `KO` 표를, 묶음을 더하려면 `rows()` 를 고치고 다시 돌린다.",
           "그림으로 보기 = 목업 목록(http://localhost:8800/) → `그림 자산 대장`(찾기 · 누구별 고르기 · 누르면 복사).", "",
           "## 쓰는 법", "",
           "1. 새 글 · 새 화면에 그림이 필요하면 **이 표에서 먼저 찾는다**(뜻 칸으로 찾기). 있으면 다시 쓴다.",
           "2. 강좌 문법으로 쓰는 글(강좌 · 칼럼)은 `글에서 쓰는 말` 칸을 초안에 그대로 적는다 — `> {상승이-기다림} 문장`(강조 줄) · `> 💬{분석이-설명} 문장`(말풍선) · `[대결]` · `[컷]` · `[장면]` · `## 🔍 제목`(소품 아이콘).",
           "3. 스티커뿐인 그림(`c_` 만 있음)을 글에 쓰려면 `render_course.py` `CHARS` 에 `\"상승이-뜻\": \"up_열쇠\"` 한 줄 — 강조 줄에서만 쓸 수 있다(대결 · 말풍선용 `t_` · 원본 그림이 없다).",
           "4. 같은 그림의 세 판: 원본 `이름.webp`(말풍선 아래) · `c_이름.webp`(가운데 맞춤 = 강조 줄 · 스티커) · `t_이름.webp`(위 여백 자름 = 대결). 발행 주소는 모두 `img.newfact.app/study/`.",
           "5. 없어서 새로 만들면: 원본을 해당 폴더에 → (발행할 묶음이면 `img_store.py` `SOURCES` 확인) → 이 스크립트 `KO` 에 뜻 한 줄 → 다시 돌려 표 · 목업 갱신 → 같은 커밋.",
           "6. 색 규칙: 상승이 = 주황(빨간 캐릭터) · 하락이 = 파랑 · 분석이 = 노랑. 강좌 역할 = 상승이(신호 보고 산 사람) · 하락이(아무 날 산 사람) · 분석이(안내역). 다른 글에서 역할이 다르면 초안 `발행 전 확인`에 적는다.", "",
           f"모두 {len(R)}개. 묶음 {len(order)}개.", "",
           "| 묶음 | 개수 | 쓰는 화면 |", "|---|---|---|"]
    for g in order:
        out.append(f"| {g} | {len(groups[g])} | {next((v for k, v in GROUP_USE.items() if g.startswith(k)), '')} |")
    for g in order:
        out += ["", f"## {g} ({len(groups[g])})", "", "| 누구 | 뜻 | 글에서 쓰는 말 | 파일 | 발행 주소 |", "|---|---|---|---|---|"]
        for (_, who, ko, use, path, url, _src) in groups[g]:
            out.append(f"| {who} | {ko or '뜻 없음'} | {use.replace('|', '¦')} | `{path}` | {url or '없음'} |")
    return "\n".join(out) + "\n"


def main():
    R = rows()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page(R))
    print(f"[자산 대장] {len(R)}개 → {OUT}")
    miss = [r[4] for r in R if not r[2]]
    if miss:
        print(f"  뜻 없는 그림 {len(miss)}개: " + ", ".join(os.path.basename(m) for m in miss[:20]))
    if "--no-md" not in ARGS and os.path.isdir(os.path.dirname(MD)):
        open(MD, "w", encoding="utf-8", newline="\n").write(markdown(R))
        print(f"  표 → {MD}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
