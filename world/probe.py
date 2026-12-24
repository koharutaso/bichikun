import re, subprocess, urllib.request
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; stock-updater)"}), timeout=40)
        return r.status, r.read()
    except Exception as e:
        return repr(e), b""
B = "https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl001/"
E = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
S = "https://www.eia.gov/outlooks/steo/report/energysecurity/article.php"
for u in [B, B + "results.html", B + "pdf/2026/261215oil.pdf", E + "nrg_stk_oem?format=JSON&stk_flow=STK_EUE_DIR&unit=NR&lastTimePeriod=3",
          E + "nrg_stk_oilm?format=JSON&stk_flow=STKCL_EUE&siec=O4000&lastTimePeriod=3", S, "https://www.eia.gov/robots.txt",
          "https://ec.europa.eu/robots.txt", "https://www.enecho.meti.go.jp/robots.txt"]:
    s, b = get(u)
    print("=====", u, s, len(b))
    if u.endswith(".pdf") and b:
        open("a.pdf", "wb").write(b)
        subprocess.run("sudo apt-get install -y -qq poppler-utils >/dev/null 2>&1; pdftotext -layout a.pdf - | head -45", shell=True)
    elif "robots" in u:
        print(b.decode("utf8", "replace")[:2500])
    elif u == S:
        t = b.decode("utf8", "replace")
        print(re.findall(r'href="([^"]*(?:xls|csv|json)[^"]*)"', t)[:20])
        for m in re.findall(r"<table.*?</table>", t, re.S)[:3]:
            print(m[:6000])
    elif "eurostat" in u:
        print(b.decode()[:1800])
    else:
        print(re.findall(r'href="([^"]+)"', b.decode("utf8", "replace"))[40:110])
