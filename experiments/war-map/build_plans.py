"""전장 일지 1안 · 2안 나란히 보는 목업 — 같은 사흘을 두 가지 방식으로 쓴 글.

    python experiments/war-map/build_plans.py

- 1안 = 부대 · 주인공 종목 중심(장면 몇 줄 → 한 병사의 일지 → 역사의 기록). 재료 = 그날 부대별 등락.
- 2안 = 그날 증시 시황 글을 전장 말로 다시 쓴 것(그림 두 컷, 컷마다 서너 문장). 재료 = 그날 시황 글.
- 3안 = 뉴스로 다 아는 소식만, 이름은 실제 이름 그대로, 전장 말은 동작과 분위기에만, 숫자 한두 개.
- 그림은 장면 시험 결과(output/scene-test)에서 맞는 것을 빌려 온 임시 그림이다.
- 출력: output/mock_plan_compare.html, 그림은 output/img/plan_*.webp
"""
import html
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
IMG = os.path.join(OUT, "img")
SRC = os.path.join(OUT, "scene-test")

DAYS = [
    {
        "key": "1123",
        "c": {'title': '비는 바다 건너에서 왔다', 'alts': ['우산 없이 맞은 월요일', '아무도 버티지 못한 참호'], 'weather': '비', 'scene': 'D3 급락 · 주인공 하락이 · 강도 3 · 수정 지시 = 비', 'board': '코스피 −3.31% · 2연패', 'say': ('하락이', '우산은 내일도 챙겨야겠다.'), 'cuts': [(None, 'v6/D1A', '밤사이 바다 건너 미국 전선에서 나쁜 소식이 왔다. 엔비디아가 크게 무너졌다는 것이다. 아침이 되자 그 충격이 우리 전선 바로 옆에 떨어졌다. 삼성전자와 SK하이닉스가 나란히 물러섰고, 하락이는 빗속에서 참호 안으로 몸을 던졌다. 버틴 곳이 한 군데도 없었다. 이틀째 패배, 그것도 크게 진 하루다.'), ('밤에 온 전갈', 'v6/M1A', '밤늦게 진지에 소식이 돌았다. 정부가 증안펀드에 출동 준비를 시켰다는 것이다. 너무 작다는 사람도 있고, 바닥이 가깝다는 사람도 있다. 병사들은 바다 건너 하늘만 보고 있다. 바다 건너의 후퇴는 오늘 밤 멈출까.')], 'names': ['엔비디아', '삼성전자', 'SK하이닉스']}, "tab": "11.23 한국", "mood": "하락",
        "where": "우리 전선(한국) · 2026년 11월 23일 월요일", "index": "코스피 −3.31%",
        "a": {
            "title": "공장은 버텼다, 금은 다른 데서 갔다",
            "img": "v4b/down-dusk-1",
            "scenes": [
                ("월요일 아침, 공장 도시.", "모두가 굴뚝을 올려다본다. 금요일의 연기가 아직 눈에 선하다."),
                ("같은 시각, 주력군 진지.", "아무도 이쪽을 보지 않는다. 통신병이 무전기 앞에 앉는다."),
            ],
            "who": "주력군 통신병의 일지",
            "diary": """오늘 아침에도 다들 공장 쪽만 봤다. 나도 그랬다. 금요일에 삼성전자가 하루에 7%를 내주는 걸 봤으니, 월요일에 무슨 일이 나도 거기서 날 줄 알았다.
공장은 버텼다. 삼성전자가 3%쯤, SK하이닉스가 2% 남짓 밀렸다. 공장 전체로도 3%가 안 된다. 금요일에 비하면 숨을 고른 셈이다. 굴뚝 연기는 가늘어도 끊기지 않았다.
무너진 건 우리였다.
맨 먼저 NHN이 쓰러졌다. 하루에 18%다. 지난 목요일에도 11%를 다쳐서 붕대를 감고 있던 친구다. 그 붕대 위를 또 맞았다. 옆에 있던 삼성에스디에스가 15%, LG씨엔에스가 14%. 셋이 한 줄로 서 있다가 한 줄로 넘어갔다. 우리 주력군 전체가 9% 가까이 밀렸다. 오늘 열세 부대 가운데 우리가 제일 깊다.
솔직히 억울하다. 석 달 내내 맞은 건 공장이었다. 9월에 가장 멀리 나갔던 깃발이 지금 3분의 1이나 뒤로 와 있는데, 그 길을 끌고 온 것도 공장이고 얻어맞은 것도 공장이었다. 우리는 그 옆에서 조용히 자리를 지켰다. 그런데 공장이 겨우 숨을 돌린 날, 매는 우리한테 왔다.
우리만 맞은 것도 아니다. 수송대가 5%, 통신 · 정찰대도 5% 가까이, 연료 보급이 4% 넘게 밀렸다. 오늘은 열세 부대가 하나도 빠짐없이 뒤로 갔다. 350명 가운데 290명 가까이가 물러섰고, 앞으로 간 사람은 60명이 안 된다.
그 60명 가운데 한 명이 눈에 띄었다. 돌격부대의 휴림로봇이다. 다들 뒤로 걷는 길을 혼자 거슬러 30%를 치고 나갔다. 왜 나갔는지는 나도 모른다.
저녁에 반장님이 전황판에 줄을 하나 그었다. 2연패. 최근 열두 번을 세어 보니 네 번 이기고 여덟 번 졌다.
자기 전에 굴뚝을 한 번 더 봤다. 연기는 아직 오른다. 그런데 오늘부터는 굴뚝만 보고 있으면 안 될 것 같다.""",
            "history": "훗날 역사는 이날을 이렇게 적는다. 2026년 11월 23일, 한국 전선은 3%쯤 물러났다. 사람들은 공장을 지켜봤으나 공장은 버텼고, 가장 깊은 상처는 주력군에서 났다. 석 달의 후퇴가 처음으로 공장 담장 밖에서 더 깊었던 날이다.",
            "names": ["삼성전자", "SK하이닉스", "NHN", "삼성에스디에스", "LG씨엔에스", "휴림로봇"],
        },
        "b": {
            "title": "비는 바다 건너에서 왔다",
            "weather": "비",
            "cuts": [
                ("낮의 전투", "v6/D1A",
                 "아침부터 비가 내렸다. 주말 사이 바다 건너 전선이 크게 무너졌다는 소식이 먼저 와 있었다. 지난주 엿새 내리 짐을 싼 외국 지원군의 빈자리는 컸고, 빗줄기는 낮이 되면서 더 굵어졌다. 참호는 처음부터 끝까지 한 군데도 빠짐없이 뒤로 밀렸다. 해 질 무렵 전선은 3.3% 물러나 있었다."),
                ("밤의 진지", "v6/M1A",
                 "밤이 되자 본국 사령부에서 전갈이 왔다. 예비대에게 출동 채비를 시켰다는 것이다. 천막 안에서는 말이 갈렸다. 예비대가 너무 작다는 사람이 있었고, 사령부가 움직였으니 바닥이 가깝다는 사람이 있었다. 촛불 아래 지도에서 모두의 눈은 한곳에 가 있다. 오늘 밤, 바다 건너의 후퇴가 멈추는가."),
            ],
            "names": [],
        },
    },
    {
        "key": "1130",
        "c": {'title': '호각이 울릴 만큼 달렸다', 'alts': ['기다리던 지원군이 도착했다', '빼앗긴 고지에 다시 깃발을'], 'weather': '맑음', 'scene': 'S1 상승 사흘째 · 주인공 상승이 + 하락이 · 강도 3 · 수정 지시 = 맑은 낮 금빛 햇살', 'board': '코스피 +6.21% · 3연승 · 5,000 고지 탈환', 'say': ('상승이', '헹가래는 처음이라 멀미가 난다!'), 'cuts': [(None, 'v6/U3A', '기다리던 증안펀드가 드디어 우리 전선에 도착했다. 맨 앞에서 달린 것은 삼성전자와 SK하이닉스다. 너무 빨리 달려서 사이드카 호각까지 울렸다. 지난주에 내준 5,000 고지에 깃발이 다시 섰다. 사흘째 승리, 그것도 대승이다. 상승이는 고지 위에서 헹가래를 받았다.'), ('돌아온 외국인', 'v6/U4B', '떠났던 외국인이 큰 무리로 돌아왔다. 오늘 승리의 절반은 이들 몫이다. 팔 만큼 팔았다는 말이 바다 건너에서도 들려온다.'), ('아직 짐도 못 푼 지원군', 'v6/M1B', '저녁 진지는 오랜만에 시끄럽다. 그래도 증안펀드는 이제 막 짐을 풀었을 뿐이다. 바다 건너 미국 전선에서는 엔비디아의 젠슨 황이 청문회에 불려 간다는 소식이 돈다. 바다 건너 하늘은 오늘 밤 맑을까.')], 'names': ['삼성전자', 'SK하이닉스', '엔비디아']}, "tab": "11.30 한국", "mood": "급등",
        "where": "우리 전선(한국) · 2026년 11월 30일 월요일", "index": "코스피 +6.21%",
        "a": {
            "title": "굴뚝 일흔아홉 개에 모두 불이 들어왔다",
            "img": "v3/up-dawn-2",
            "scenes": [
                ("아침, 공장 도시 정문.", "수레가 줄지어 들어온다. 짐칸마다 본국 사령부의 도장이 찍혀 있다."),
                ("낮, 큰길.", "호각이 울린다. 너무 빨리 나아간다고, 잠깐 서라고. 아무도 불평하지 않는다."),
                ("해 질 녘, 5,000 고지.", "지난 수요일에 뽑아 갔던 깃발이 다시 꽂힌다."),
            ],
            "who": "군수 공장 화부의 일지",
            "diary": """오늘은 삽을 내려놓을 틈이 없었다. 화로에 불을 넣는 게 내 일인데, 모든 화로가 한꺼번에 달아오른 날은 처음 본다.
우리 공장 식구가 일흔아홉이다. 일흔아홉이 하나도 빠짐없이 앞으로 갔다. 공장 전체로 9% 가까이 나아갔다. 삼성전자가 7%, SK하이닉스는 11%를 넘겼다. 지난 수요일을 생각하면 믿기지 않는다. 그날 두 굴뚝이 하루에 10%씩 내려앉는 걸 내 눈으로 봤다. 닷새 만에 그 자리를 되찾고도 조금 더 나아갔다.
까닭은 다들 안다. 말로만 돌던 예비대가 진짜로 움직였다. 10조가 넘는 군자금이 오늘부터 들어온다고 한다. 그 소식에 떠났던 외국 지원군이 돌아왔는데, 그 사람들이 제일 먼저 찾은 곳이 우리 공장이었다.
골목 안 작업장들이 더 신났다. 엑시콘이 18%, 파두가 17%, LG이노텍이 16%. 큰 굴뚝이 서니까 작은 작업장까지 불이 번진 거다.
담장 밖도 좋았다. 전깃줄을 까는 공병대의 가온전선이 17%를 뛰었고, 금고지기 SK스퀘어와 한국금융지주가 12%쯤씩 나아갔다. 350명 가운데 300명 가까이가 앞으로 걸었다.
다 그런 건 아니다. 식량을 나르는 보급부대는 제자리였고, 연구소도 거의 움직이지 않았다. 후방 도시의 LG생활건강은 오히려 6% 가까이 물러났다. 다들 앞으로 뛰는 날에 뒤로 가는 사람은 눈에 더 띈다.
반장님 전황판에 오늘 3연승이 적혔다. 그래도 9월에 가장 멀리 나갔던 깃발까지는 아직 4분의 1이 남았다.
밤 교대를 하면서 생각했다. 오늘 불은 우리가 땐 게 아니다. 바깥에서 장작이 들어왔다. 장작이 끊겨도 화로가 버틸지, 그건 내일부터 봐야 안다.""",
            "history": "훗날 역사는 이날을 이렇게 적는다. 2026년 11월 30일, 한국 전선은 6%를 나아가 5,000 고지를 되찾았다. 예비대의 군자금이 처음 들어온 날이고, 공장 도시의 굴뚝 일흔아홉 개가 모두 연기를 올린 날이다. 사람들은 이날의 불이 안에서 붙은 것인지 밖에서 온 것인지를 오래 따졌다.",
            "names": ["삼성전자", "SK하이닉스", "엑시콘", "파두", "LG이노텍", "가온전선", "SK스퀘어", "한국금융지주", "LG생활건강"],
        },
        "b": {
            "title": "예비대가 움직인 날",
            "weather": "맑음",
            "cuts": [
                ("낮의 전투", "v6/U3A",
                 "말로만 듣던 예비대가 정말로 움직이기 시작했다. 본국 사령부가 약속한 10조가 넘는 군자금이 오늘부터 들어온다. 그 소식에 떠났던 외국 지원군이 큰 무리로 돌아왔고, 맨 앞에는 공장 도시의 큰 굴뚝들이 섰다. 너무 빨리 나아가는 바람에 호각이 한 번 울려 걸음을 잠깐 세워야 했다. 전선은 하루에 6.2%를 나아갔고, 지난주에 내주었던 5,000 고지에 깃발이 다시 섰다."),
                ("밤의 진지", "v6/U1A",
                 "저녁 진지는 오랜만에 시끄럽다. 그래도 지도 앞에 앉은 사람들은 조용하다. 예비대는 이제 막 짐을 풀었을 뿐이고, 오늘 돌아온 지원군이 내일도 남을지는 아무도 모른다. 바다 건너에서는 가장 큰 무기 공장의 주인이 의회에 불려 간다. 날씨를 정하는 회의도 남아 있다."),
            ],
            "names": [],
        },
    },
    {
        "key": "1201",
        "c": {'title': '대장이 불려 간 날, 깃발은 나아갔다', 'alts': ['구름 아래에서도 멈추지 않았다', '앞줄만 뜨거운 승리'], 'weather': '구름 조금', 'scene': 'U1 상승 · 주인공 상승이 · 강도 2 · 수정 지시 = 구름 낀 하늘', 'board': '나스닥 +1.45% · S&P 500 +0.65% · 2연승', 'say': ('상승이', '구름은 꼈어도 비는 안 왔다.'), 'cuts': [(None, 'v6/base_up', '우리 전선이 올려다본 바다 건너 하늘은 맑지 않았다. 젠슨 황이 의회 청문회에 불려 간다는 소식에 구름이 끼어 있었다. 그런데 엔비디아는 물러서지 않았다. 알파벳이 크게 앞으로 달려 나갔고, 상승이도 함성을 지르며 뒤를 따랐다. 11월의 마지막 전투는 승리다.'), ('뒷줄은 조용히 물러섰다', 'v6/M2A', '모두가 이긴 날은 아니다. 필수소비재와 금융은 조용히 뒤로 물러섰다. 앞줄만 뜨거운 승리다. 날이 밝으면 이 소식이 우리 전선에 닿는다. 나흘째 승리를 노리는 우리 전선에 순풍이 될까.')], 'names': ['엔비디아', '알파벳']}, "tab": "12.01 미국", "mood": "상승",
        "where": "바다 건너 전선(미국) · 2026년 11월 30일 월요일(현지)", "index": "나스닥 +1.45% · S&P 500 +0.65%",
        "a": {
            "title": "이겼는데, 물러선 병사가 더 많았다",
            "img": "v6/U4B",
            "scenes": [
                ("아침, 본국 의사당 쪽 하늘.", "구름이 낮다. 가장 큰 공장의 주인이 의회에 불려 간다는 소문이 진지를 돈다."),
                ("주력군 진지.", "알파벳이 먼저 참호를 넘는다. 뒤를 돌아보지 않는다."),
                ("같은 시각, 후방 창고.", "줄이 짧아졌다. 창고지기가 고개를 든다."),
            ],
            "who": "주력군 기수의 일지",
            "diary": """오늘 우리 진지에서 제일 먼저 뛰쳐나간 건 알파벳이다. 하루에 7%. 그 큰 몸으로 그렇게 뛰는 건 오랜만에 봤다. 팰러앨토 네트웍스가 10%, 크라우드스트라이크가 8%로 뒤를 따랐다. 우리 주력군 전체로는 2% 남짓 나아갔다.
우리 얼굴인 애플은 오늘 한 발 물러섰다. 1%쯤이다. 지난달 공장이 불타던 때에는 혼자 앞에 서 있던 친구인데, 다들 나아가는 날에는 쉬어 간다. 묘한 친구다.
군수 공장에도 불이 다시 들어온다. 쉰여덟 가운데 마흔다섯이 앞으로 갔다. 창고를 짓는 시게이트와 웨스턴 디지털이 10%씩 뛰었다. 공장장 엔비디아는 1% 남짓, 조심스럽게 걸었다. 주인이 의회에 불려 간다는데 그 정도면 잘 버틴 거다.
돌격부대의 블룸 에너지는 혼자 18%를 달렸다. 저 부대는 늘 저렇다.
그런데 저녁 점호 때 이상한 걸 알았다. 오늘은 이긴 날이다. 전선은 0.7%쯤 나아갔고 이틀 내리 이겼다. 그런데 머릿수를 세어 보니 502명 가운데 앞으로 간 사람이 189명뿐이다. 313명은 뒤로 갔다.
물러선 사람들은 거의 후방에 있었다. 보급부대 예순셋 가운데 앞으로 간 사람은 열한 명뿐이다. 월마트가 2% 넘게 밀렸다. 군자금도, 원자재 광산도 조용히 뒤로 갔다.
지난달을 기억한다. 공장이 불타던 서른세 날 동안 병사들은 전선을 떠나 후방으로 걸어갔다. 그때 후방 창고 앞에는 줄이 길었다. 오늘은 발자국이 반대로 나 있다. 후방에서 전선 쪽으로.
돌아오는 발소리는 반갑다. 다만 앞줄만 나아가고 뒷줄이 물러서는 승리가 며칠이나 가는지, 나는 아직 본 적이 없다.""",
            "history": "훗날 역사는 이날을 이렇게 적는다. 2026년 11월 30일, 미국 전선은 이틀째 이겼다. 그러나 나아간 것은 다섯 가운데 둘이었고 셋은 물러섰다. 공장이 불탄 뒤 후방으로 떠났던 병력이 전선 쪽으로 되돌아오는 발자국이 찍힌 날이다.",
            "names": ["알파벳", "팰러앨토 네트웍스", "크라우드스트라이크", "애플", "시게이트", "웨스턴 디지털", "엔비디아", "블룸 에너지", "월마트"],
        },
        "b": {
            "title": "불려 가는 날에도 깃발은 나아갔다",
            "weather": "구름 조금",
            "cuts": [
                ("낮의 전투", "v6/base_up",
                 "원정군 전선에 구름이 걸려 있었다. 가장 큰 무기 공장 엔비디아의 주인이 의회에 불려 간다는 소식 때문이다. 그런데 공장은 멈추지 않았다. 그 뒤를 따라 기술 부대들이 하나둘 참호를 넘었다. 11월의 마지막 전투는 승리로 끝났고, 기술 부대의 깃발은 1.5% 가까이 나아갔다."),
                ("밤의 진지", "v6/M1B",
                 "모두가 나아간 날은 아니다. 식량과 군자금을 맡은 후방은 오늘 조용히 뒤로 물러앉았다. 앞줄만 뜨거운 승리다. 밤의 천막에는 숙제가 둘 놓여 있다. 청문회가 구름을 걷어 낼지, 금요일에 나올 일자리 보고가 날씨를 어느 쪽으로 돌릴지. 바다 건너 공장 도시는 날이 밝는 대로 이 소식을 받는다."),
            ],
            "names": ["엔비디아"],
        },
    },
    {'key': '1201kr', 'tab': '12.01 한국', 'mood': '상승', 'where': '우리 전선(한국) · 2026년 12월 1일 화요일', 'index': '코스피 +1.21%', 'c': {'title': '순풍은 불었고, 고지는 눈앞이었다', 'alts': ['나흘째, 어깨동무', '올라섰다 한 발 내려온 고지'], 'weather': '맑음 · 순풍', 'scene': 'S1 상승 나흘째 · 주인공 상승이 + 하락이 · 강도 3 · 수정 지시 = 깃발이 날리는 바람', 'board': '코스피 +1.21% · 4연승 · 장중 5,300 고지', 'say': ('하락이', '나흘째 할 일이 없다. 나쁘지 않다.'), 'cuts': [(None, 'v6/U2B', '순풍이 됐다. 밤사이 바다 건너에서 온 승전 소식을 받아 우리 전선은 나흘째 이겼다. 요새 도시에서는 반도체 수출이 역대 최대라는 소식이 올라왔고, 외국인은 사흘째 전선에 남았다. 한때 5,300 고지에 올라섰지만 해 질 녘에는 한 발 아래로 내려왔다. 그래도 승리다. 상승이와 하락이가 어깨동무를 했다.'), ('옆 전선은 따라오지 못했다', 'v6/M3A', '다만 코스닥 쪽은 오늘 조금 물러섰다. 금융과 조선이 앞장선 날이고, 헬스케어는 쉬어 갔다. 오늘 밤에는 드디어 젠슨 황의 청문회가 열린다. 눈앞의 고지는 내일 우리 것이 될까.')], 'names': []}},
]

CSS = """
:root{--ink:#222;--paper:#fffdf6;--line:rgba(0,0,0,.14);--sub:#6b6b6b;--page:#f4f1ea;--gold:#b08a2e;--on:#2b2b2b;--onink:#fff;--chip:#ece7da}
@media (prefers-color-scheme:dark){:root{--ink:#eee;--paper:#1f1f1f;--line:rgba(255,255,255,.16);--sub:#aaa;--page:#141414;--on:#eee;--onink:#141414;--chip:#2a2a2a}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.75}
.wrap{max-width:1560px;margin:0 auto;padding:18px 16px 60px}
h1{font-size:1.2rem;margin:.1em 0 .6em}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
.tabs button{font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--paper);color:var(--ink);border-radius:999px;padding:.3em .9em;cursor:pointer}
.tabs button.on{background:var(--on);color:var(--onink);border-color:var(--on);font-weight:700}
.tabs button small{font-weight:400;opacity:.75;margin-left:.3em}
.day{display:none}.day.on{display:block}
.where{color:var(--sub);font-size:.88rem;margin:10px 0 12px}
.cols{display:grid;grid-template-columns:1fr 1fr 1fr;gap:18px;align-items:start}
.plan{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:16px 16px 12px;min-width:0}
.tag{display:inline-block;font-size:.78rem;font-weight:700;background:var(--chip);border-radius:4px;padding:.1em .55em;margin-bottom:.5em}
.plan h2{font-size:1.2rem;line-height:1.4;margin:0 0 .5em}
.plan img{display:block;width:100%;border-radius:6px;aspect-ratio:16/9;object-fit:cover;background:#cfe3f5}
.scenes{margin:14px 0 4px;padding:0;list-style:none;font-size:.95rem}
.scenes li{margin:0 0 .45em}
.scenes b{font-weight:700}
.plan h3{font-size:.95rem;margin:1.3em 0 .5em;color:var(--sub)}
.plan p{margin:0 0 .9em}
.history{margin:16px 0 6px;padding:12px 14px;border-left:4px solid var(--gold);background:var(--chip);border-radius:0 6px 6px 0}
.history b{display:block;font-size:.82rem;color:var(--sub);margin-bottom:.2em}
.cut{margin:0 0 20px}
.cut .lab{font-size:.82rem;font-weight:700;color:var(--sub);margin:0 0 .4em}
.cut p{margin:.7em 0 0}.cut h4{font-size:1.05rem;margin:.8em 0 -.3em}
.wx{color:var(--sub);font-size:.85rem;margin:-.2em 0 .9em}
.meta{margin-top:10px;padding-top:8px;border-top:1px dashed var(--line);color:var(--sub);font-size:.8rem}
.alts{font-size:.9rem;margin:0 0 6px}.alts b{display:block;font-size:.8rem;color:var(--sub);font-weight:700}.alts span{display:block}
.say{margin:4px 0 14px;padding:10px 14px;border-radius:14px;background:var(--chip);font-weight:600}.say b{display:block;font-size:.8rem;color:var(--sub);font-weight:700}
.board{margin:0 0 14px;padding:8px 12px;border:1px solid var(--line);border-radius:6px;font-size:.9rem}.board b{display:block;font-size:.78rem;color:var(--sub)}
.cap{color:var(--sub);font-size:.8rem;margin:20px 0 0}
.pick{display:none}
@media (max-width:1100px){
  .cols{grid-template-columns:1fr}
  .pick{display:flex;gap:6px;margin:0 0 10px;position:sticky;top:0;background:var(--page);padding:6px 0;z-index:2}
  .pick button{flex:1;font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--paper);color:var(--ink);border-radius:8px;padding:.45em 0;cursor:pointer}
  .pick button.on{background:var(--on);color:var(--onink);border-color:var(--on);font-weight:700}
  body:not([data-plan="a"]) .plan.a,body:not([data-plan="b"]) .plan.b,body:not([data-plan="c"]) .plan.c{display:none}
}
"""

JS = """
var KEY='warPlanCompare3';
function get(){try{return JSON.parse(localStorage.getItem(KEY))||{}}catch(e){return {}}}
function put(o){try{localStorage.setItem(KEY,JSON.stringify(o))}catch(e){}}
function show(day,plan){
  document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+day)});
  document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===day)});
  document.querySelectorAll('.pick button').forEach(function(b){b.classList.toggle('on',b.dataset.plan===plan)});
  document.body.dataset.plan=plan;put({day:day,plan:plan});
}
var s=get(),day=s.day||'%s',plan=s.plan||'c';
if(!document.getElementById('d'+day))day='%s';
document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){day=b.dataset.day;show(day,plan);window.scrollTo(0,0)}});
document.querySelectorAll('.pick button').forEach(function(b){b.onclick=function(){plan=b.dataset.plan;show(day,plan)}});
show(day,plan);
"""


def img(src, name):
    """장면 시험 그림을 output/img/plan_<name>.webp 로 가져온다."""
    os.makedirs(IMG, exist_ok=True)
    dst = os.path.join(IMG, f"plan_{name}.webp")
    shutil.copyfile(os.path.join(SRC, src + ".webp"), dst)
    return f"img/plan_{name}.webp"


def meta(text, names):
    """글 길이 · 숫자 · 종목 이름 수 — 두 안을 견줄 때 보는 값."""
    body = re.sub(r"\s", "", text)
    nums = re.findall(r"\d[\d,.]*", text)
    return f"글 {len(body):,}자 · 숫자 {len(nums)}개 · 종목 이름 {len(names)}개"


def paras(text):
    return "".join(f"<p>{html.escape(x)}</p>" for x in text.split("\n") if x.strip())


def plan_a(d):
    a = d["a"]
    sc = "".join(f"<li><b>{html.escape(h)}</b> {html.escape(t)}</li>" for h, t in a["scenes"])
    full = " ".join(t for _, t in a["scenes"]) + a["diary"] + a["history"]
    return f"""<section class="plan a"><span class="tag">1안 · 부대와 주인공의 일지</span>
<h2>{html.escape(a["title"])}</h2>
<img src="{img(a["img"], d["key"] + "_a")}" alt="">
<ul class="scenes">{sc}</ul>
<h3>{html.escape(a["who"])}</h3>{paras(a["diary"])}
<div class="history"><b>역사의 기록</b>{html.escape(a["history"])}</div>
<div class="meta">{meta(full, a["names"])}</div></section>"""


def plan_b(d):
    b = d["b"]
    cuts = "".join(
        f'<div class="cut"><div class="lab">{html.escape(lab)}</div>'
        f'<img src="{img(src, d["key"] + "_b" + str(i + 1))}" alt="">{paras(text)}</div>'
        for i, (lab, src, text) in enumerate(b["cuts"]))
    full = " ".join(t for _, _, t in b["cuts"])
    return f"""<section class="plan b"><span class="tag">2안 · 시황을 전장 말로</span>
<h2>{html.escape(b["title"])}</h2>
<div class="wx">오늘의 날씨 · {html.escape(b["weather"])}</div>
{cuts}
<div class="meta">{meta(full, b["names"])}</div></section>"""


def plan_c(d):
    c = d["c"]
    cuts = "".join(
        f'<div class="cut"><img src="{img(src, d["key"] + "_c" + str(i + 1))}" alt="">'
        + (f"<h4>{html.escape(t)}</h4>" if t else "") + paras(x) + "</div>"
        for i, (t, src, x) in enumerate(c["cuts"]))
    full = " ".join(x for _, _, x in c["cuts"])
    who, line = c["say"]
    return f"""<section class="plan c"><span class="tag">3안 · 다 아는 소식을 전장 말로</span>
<h2>{html.escape(c["title"])}</h2>
<div class="wx">오늘의 날씨 · {html.escape(c["weather"])}</div>
{cuts}
<div class="say"><b>{html.escape(who)}</b>“{html.escape(line)}”</div>
<div class="board"><b>오늘의 전황판</b>{html.escape(c["board"])}</div>
<div class="alts"><b>제목 다른 시안</b>{"".join("<span>" + html.escape(x) + "</span>" for x in c["alts"])}</div>
<div class="meta">{meta(full, c["names"])} · 그림 {len(c["cuts"])}장<br>첫 그림 장면 = {html.escape(c["scene"])}</div></section>"""


def none(cls, name):
    return f'<section class="plan {cls}"><span class="tag">{name}</span><p class="wx">이 날은 3안만 썼습니다.</p></section>'


def page():
    tabs = "".join(f'<button data-day="{d["key"]}">{d["tab"]}<small>{d["mood"]}</small></button>' for d in DAYS)
    days = "".join(
        f'<div class="day" id="d{d["key"]}"><div class="where">{html.escape(d["where"])} · {html.escape(d["index"])}</div>'
        f'<div class="cols">{plan_c(d)}{plan_b(d) if "b" in d else none("b", "2안")}{plan_a(d) if "a" in d else none("a", "1안")}</div></div>' for d in DAYS)
    first = DAYS[0]["key"]
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>전장 일지 1안 · 2안 · 3안 나란히</title><style>{CSS}</style></head>
<body data-plan="c"><div class="wrap">
<h1>전장 일지 — 3안 · 2안 · 1안 나란히</h1>
<div class="tabs">{tabs}</div>
<div class="pick"><button data-plan="c">3안</button><button data-plan="b">2안</button><button data-plan="a">1안</button></div>
{days}
<p class="cap">목업 — 그림은 장면 시험에서 빌려 온 임시 그림. 숫자는 그날 종가 기준 어림.</p>
</div><script>{JS % (first, first)}</script></body></html>"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "mock_plan_compare.html"), "w", encoding="utf-8") as f:
        f.write(page())
    print("ok")
