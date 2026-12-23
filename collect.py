"""버블 판독기 자동 수집. 실행: python3 -I collect.py  -> 표준출력 JSON {"values":{key:{v,date,src}}, "failed":{key:이유}}
파일 경로를 주면(python3 collect.py site/data.json) 그 파일에 합쳐 저장한다.
네이버 금융은 robots.txt가 자동 수집을 전면 금지하므로 쓰지 않는다."""
import csv, io, json, re, subprocess, sys, tempfile, datetime as dt

def get(url):
    # FRED는 브라우저를 흉내 낸 User-Agent에 응답하지 않아 curl 기본값을 쓴다
    r = subprocess.run(["curl", "-sSfL", "-m", "60", "--retry", "2", url], capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-200:].strip())
    return r.stdout

def fred(sid):
    t = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + sid).decode()
    return [(d, float(v)) for d, v in list(csv.reader(io.StringIO(t)))[1:] if v not in ("", ".")]

def q(d):
    return f"{d[:4]}년 {(int(d[5:7]) + 2) // 3}분기"

def y10us():
    d, v = fred("DGS10")[-1]
    return {"us.y10": (v, d, "FRED DGS10")}

def gdpus():
    d, v = fred("GDP")[-1]
    return {"us.gdp": (round(v / 1000, 2), q(d), "FRED GDP, 연율")}

def capus():
    d, v = fred("NCBEILQ027S")[-1]
    return {"us.cap": (round(v / 1e6, 1), q(d) + " 말", "연준 Z.1 비금융기업 주식(FRED). 금융주 제외")}

def gdpkr():
    s = fred("NGDPSAXDCKRQ")[-4:]
    gap = (int(s[3][0][:4]) - int(s[0][0][:4])) * 12 + int(s[3][0][5:7]) - int(s[0][0][5:7])
    if gap != 9:
        raise ValueError("최근 4개 분기가 연속이 아님")
    return {"kr.gdp": (round(sum(v for _, v in s) / 1e6), q(s[3][0]) + "까지 4개 분기 합", "IMF(FRED)")}

def y10kr():
    d, v = fred("IRLTLT01KRM156N")[-1]
    return {"kr.y10": (v, d[:7] + " 월평균", "OECD(FRED)")}

def margin():
    import openpyxl
    page = get("https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics").decode()
    link = re.search(r'href="([^"]*margin-statistics[^"]*\.xlsx)"', page).group(1)
    link = link if link.startswith("http") else "https://www.finra.org" + link
    if not link.startswith("https://www.finra.org/"):
        raise ValueError("예상 밖의 다운로드 주소")
    rows = openpyxl.load_workbook(io.BytesIO(get(link)), read_only=True).active.iter_rows(min_row=2, values_only=True)
    s = sorted((str(r[0]), r[1] / 1000) for r in rows if r[0] and r[1])[-24:]
    lo = min(s, key=lambda x: x[1])
    return {"us.mar": (round(s[-1][1], 1), s[-1][0] + " 말", "FINRA"),
            "us.low": (round(lo[1], 1), lo[0] + " 말", "FINRA, 최근 24개월 최저")}

# 단위가 바뀌거나 표가 깨졌을 때 엉뚱한 값을 막는 넓은 범위
OK = {"us.y10": (-1, 20), "us.gdp": (25, 80), "us.cap": (20, 300), "kr.gdp": (2000, 9000), "kr.y10": (-1, 20),
      "us.mar": (400, 6000), "us.low": (400, 6000)}
values, failed = {}, {}
for f in (y10us, gdpus, capus, gdpkr, y10kr, margin):
    try:
        for k, (v, d, src) in f().items():
            if OK[k][0] < v < OK[k][1]:
                values[k] = {"v": v, "date": d, "src": src}
            else:
                failed[k] = f"범위를 벗어난 값 {v}"
    except Exception as e:
        failed[f.__name__] = f"{type(e).__name__}: {e}"[:300]
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
out = {"at": now.strftime("%Y-%m-%d %H:%M"), "values": values, "failed": failed}
if len(sys.argv) > 1:  # 파일에 합치기: 실패한 항목은 이전 값과 날짜를 그대로 둔다
    try:
        old = json.load(open(sys.argv[1], encoding="utf-8"))
    except FileNotFoundError:
        old = {"at": "", "values": {}}
    out["values"] = {**old["values"], **values}
    if not values:
        out["at"] = old["at"]
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("수집", sorted(values), "실패", failed)
    sys.exit(0 if values else 1)
json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
sys.exit(1 if failed else 0)
