"""야후 요청을 아시아 서버로 보내는 연결 — GitHub · Cloudflare 처럼 미국에서 돌 때 쓴다.

왜: 야후 미국 서버의 종목별 등급 변경 표는 11월 중순 뒤 줄이 비어 있다. 아시아 서버는 최신이다
(12-12 맥에서 두 서버를 골라 비교 · HWM 미국 = 11-03 까지, 아시아 = 12-11 까지). 어느 서버로 갈지는 요청하는 컴퓨터가
DNS 로 정하므로 IP(VPN)를 바꿔도 미국에서는 미국 서버로 간다.

아시아 서버 주소는 고정하지 않는다 — 실행마다 야후 이름 서버에 "한국에서 물으면 어디냐"(EDNS client subnet)를 묻는다.

    from yahoo_asia import session
    s = session()                       # curl_cffi 세션, 야후 주소가 모두 아시아 서버로
    yf.Ticker("HWM", session=s).upgrades_downgrades
"""
import subprocess

HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")   # 자료 주소만 — 웹페이지(finance.yahoo.com) · 쿠키는 다른 서버라 묶지 않는다
_EDGE = "edge.gycpi.b.yahoodns.net"          # query1 · query2 가 가리키는 이름
_KR_HOST = "kns.kornet.net"                  # 한국 통신사(KT) DNS — 이 주소의 /24 를 "한국에서 묻는다" 표시로 쓴다


def _dig(*args):
    try:
        return subprocess.run(["dig", "+short", "+time=5", "+tries=2", *args], capture_output=True, text=True,
                              timeout=30).stdout.split()
    except Exception:  # noqa: BLE001
        return []


def asia_ips():
    """야후 이름 서버에 한국 대역으로 물은 query 서버 주소들. 못 구하면 빈 목록."""
    kr = next((x for x in _dig(_KR_HOST, "A") if x[:1].isdigit()), "")
    if not kr:
        return []
    kr = ".".join(kr.split(".")[:3]) + ".0/24"
    for ns in _dig("NS", "b.yahoodns.net") + _dig("NS", "gycpi.b.yahoodns.net"):
        ips = [x for x in _dig(f"+subnet={kr}", f"@{ns}", _EDGE, "A") if x[:1].isdigit()]
        if ips:
            return ips
    return []


def session(**kw):
    """야후 주소를 아시아 서버로 묶은 curl_cffi 세션. 아시아 주소를 못 구하면 RuntimeError — 미국 서버로 몰래 받지 않는다."""
    from curl_cffi import requests as cr
    from curl_cffi.const import CurlOpt
    ips = asia_ips()
    if not ips:
        raise RuntimeError("야후 아시아 서버 주소를 구하지 못함")
    return cr.Session(impersonate="chrome", curl_options={CurlOpt.RESOLVE: [f"{h}:443:{ips[0]}" for h in HOSTS]}, **kw)


def use_for_yfinance():
    """yfinance 가 이 프로세스에서 쓰는 세션을 아시아 서버 세션으로 바꾼다 — 등급 변경 표를 받기 바로 앞에서 부른다.
    yf.download 는 부를 때마다 세션을 새로 만들어 기본 서버로 되돌린다 — 일봉을 받은 뒤라면 다시 불러야 한다.
    주소를 못 구하면 경고만 하고 그대로 둔다(화면 발행은 막지 않음 — 등급 변경이 옛 표일 수 있다는 것만 로그에)."""
    try:
        s = session()
    except Exception as e:  # noqa: BLE001
        print(f"::warning::야후 아시아 서버 주소를 못 구함 — 기본 서버로 받음(등급 변경이 옛 표일 수 있음): {e}")
        return False
    from yfinance.data import YfData
    YfData(session=s)
    return True
