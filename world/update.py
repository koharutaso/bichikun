"""「世界のせきゆ びちくん」の stocks.csv を新しくする。おかしな点があれば何も書かずに失敗で終わる。
  update.py             日本(e-Stat)とヨーロッパ(Eurostat)を取り直す。毎日動かしてよい
  update.py eia 2026-09 CHN=1460 USA=283 KOR=82 SAU=72 IRN=87 ARE=32 IND=21
                        米EIAの表(3か月ごと)を人かClaudeが読んで足す。EIAは自動プログラムを受けつけないため
  update.py check       EIAの分が古くなっていないかを見る
列: mbbl=百万バレル, ktonnes=千トン, days=輸入の何日分, asof=時点, gov=うち国の分(百万バレル、日本だけ)"""
import csv, datetime as dt, json, re, subprocess, sys, tempfile, time, unicodedata, urllib.request
from pathlib import Path

CSV = Path(__file__).parent / "stocks.csv"
ESTAT = "https://www.e-stat.go.jp"
LIST = ESTAT + "/stat-search/files?page=1&layout=dataset&toukei=00551140&tstat=000001025732"
EURO = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
TONNES = EURO + "nrg_stk_oilm?format=JSON&stk_flow=STKCL_EUE&siec=O4000&lastTimePeriod=6"
DAYS = EURO + "nrg_stk_oem?format=JSON&stk_flow=STK_EUE_DIR&unit=NR&lastTimePeriod=6"
GEO = dict(BE="BEL", BG="BGR", CZ="CZE", DK="DNK", DE="DEU", EE="EST", IE="IRL", EL="GRC", ES="ESP", FR="FRA", HR="HRV", IT="ITA",
           CY="CYP", LV="LVA", LT="LTU", LU="LUX", HU="HUN", MT="MLT", NL="NLD", AT="AUT", PL="POL", PT="PRT", RO="ROU", SI="SVN",
           SK="SVK", FI="FIN", SE="SWE", RS="SRB")
EIA = {"CHN", "USA", "KOR", "SAU", "IRN", "ARE", "IND"}
KL = 6.28981 / 100      # 1万kl = 約0.0629百万バレル
MAX_JUMP = .5           # 前の値からこれより大きく動いたら、読み間違いを疑う
JP_STALE, EU_STALE, EIA_STALE = 100, 150, 170   # 時点の月末からこの日数をすぎたら、更新が止まっている

class Problem(Exception):
    pass

def fetch(url):
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "stock-updater"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except OSError as e:
            if i == 2:
                raise Problem(f"{url} を読めない: {e}")
            time.sleep(30)

def series(d):
    """Eurostatの応答を {国: {月: 値}} にする"""
    if d["id"][-2:] != ["geo", "time"] or any(n != 1 for n in d["size"][:-2]):
        raise Problem(f"Eurostatの並びが変わった: {d['id']} {d['size']}")
    ix = lambda k: {i: c for c, i in d["dimension"][k]["category"]["index"].items()}
    geo, time, out = ix("geo"), ix("time"), {}
    for k, v in d["value"].items():
        g, t = divmod(int(k), len(time))
        out.setdefault(geo[g], {})[time[t]] = v
    return out

def europe(tonnes, days):
    t, d = series(tonnes), series(days)
    for m, total in t.get("EU27_2020", {}).items():       # EU全体が出ている月は、足し算が合うかを見る
        s = sum(t.get(g, {}).get(m, 0) for g in GEO if g != "RS")
        if abs(s - total) > total * .005:
            raise Problem(f"EUの{m}の合計が合わない: {s:.0f} と {total:.0f}")
    out = {}
    for g, c in GEO.items():
        both = sorted(m for m in t.get(g, {}) if t[g][m] > 0 and d.get(g, {}).get(m, 0) > 0)
        if not both:
            raise Problem(f"Eurostatに {g} の数字がない")
        out[c] = dict(ktonnes=f"{t[g][both[-1]]:.3f}", days=f"{d[g][both[-1]]:.3f}", asof=both[-1])
    return out

def latest_pdf(html):
    ids = re.findall(r"公開（更新）日(?:&nbsp;|\s|</span>)*(\d{4}-\d\d-\d\d).*?file-download\?statInfId=(\d+)&(?:amp;)?fileKind=2", html, re.S)
    if not ids:
        raise Problem("e-Statの一覧から石油備蓄の現況のPDFが見つからない")
    return f"{ESTAT}/stat-search/file-download?statInfId={max(ids)[1]}&fileKind=2"

def japan(text):
    s = re.sub(r"[\s,]", "", unicodedata.normalize("NFKC", text))
    def pick(p, what):
        m = re.search(p, s)
        if not m:
            raise Problem(f"PDFから{what}を読めない")
        return m
    y, mo = map(int, pick(r"令和(\d+)年(\d+)月末現在", "時点").groups())
    blk = pick(r"【保有量】国家備蓄(.*?)民間備蓄(.*?)産油国共同備蓄(.*?)合計(.*?)\(注\)", "表").groups()
    def nums(b):
        iea = re.search(r"(\d+)日分<IEA基準>", b)
        hold = [int(v) for v in re.findall(r"(?:原油|製品|合計)(\d+)万kl", b)]
        if not iea or not hold:
            raise Problem(f"PDFの表を読めない: {b[:80]}")
        return int(iea[1]), sum(hold)
    (nd, nk), (pd, pk), (jd, jk), (td, tk) = map(nums, blk)
    if abs(nd + pd + jd - td) > 2 or abs(nk + pk + jk - tk) > 3:
        raise Problem(f"日本の合計と内訳が合わない: {nd, pd, jd, td} {nk, pk, jk, tk}")
    return {"JPN": dict(mbbl=f"{tk * KL:.1f}", days=str(td), asof=f"{2018 + y}-{mo:02}", gov=f"{nk * KL:.0f}")}

def age(asof, today):
    y, m = map(int, asof.split("-"))
    return (today - (dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(1))).days

def merge(rows, new, today, limit=None):
    """新しい数字をあてはめる。前より古い、動きが大きすぎる、未来の日付、古すぎるものは止める"""
    if miss := set(new) - {r["code"] for r in rows}:
        raise Problem(f"知らない国: {miss}")
    log, out = [], []
    for r in rows:
        n = {**r, **new.get(r["code"], {})}
        out.append(n)
        if r["code"] not in new:
            continue
        a = age(n["asof"], today)
        if n["asof"] < r["asof"] or a < 0 or (limit and a > limit[r["code"]]):
            raise Problem(f"{r['name']} の時点がおかしい: {r['asof']} → {n['asof']}")
        for k in ("mbbl", "ktonnes", "days"):
            if n[k] and r[k]:
                o, v = float(r[k]), float(n[k])
                if v <= 0 or abs(v - o) > o * MAX_JUMP:
                    raise Problem(f"{r['name']} の {k} の動きが大きすぎる: {o} → {v}")
        if n != r:
            log.append(f"{r['name']} {r['asof']}→{n['asof']} " + " ".join(f"{k}:{r[k]}→{n[k]}" for k in n if k != "asof" and n[k] != r[k]))
    return out, log

def main(argv):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    with CSV.open() as f:
        rows = list(csv.DictReader(f))
    if argv == ["check"]:
        old = [r["name"] for r in rows if r["code"] in EIA and age(r["asof"], today) > EIA_STALE]
        if old:
            raise Problem(f"EIAの新しい表を読んで足す時期: {old}")
        return print("OK EIAの分は古くない")
    if argv and argv[0] == "eia":
        new = {a.split("=")[0]: dict(mbbl=str(float(a.split("=")[1])).removesuffix(".0"), asof=argv[1]) for a in argv[2:]}
        if set(new) != EIA or not re.fullmatch(r"20\d\d-(03|06|09|12)", argv[1]):
            raise Problem(f"7か国ぶんと四半期末の月が必要: {sorted(EIA)}")
        rows, log = merge(rows, new, today)
    elif not argv:
        new = europe(json.loads(fetch(TONNES)), json.loads(fetch(DAYS)))
        with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
            t.write(fetch(latest_pdf(fetch(LIST).decode("utf-8"))))
            t.flush()
            new |= japan(subprocess.run(["pdftotext", "-layout", t.name, "-"], capture_output=True, text=True, check=True).stdout)
        rows, log = merge(rows, new, today, {c: JP_STALE if c == "JPN" else EU_STALE for c in new})
    else:
        sys.exit(__doc__)
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(new)}か国を確認、{len(log)}か国が変わった", *log, sep="\n  ")

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"::error::{e}")
