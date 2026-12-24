import re, subprocess, urllib.request
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "stock-updater"}), timeout=60)
        return r.status, r.read()
    except Exception as e:
        return repr(e), b""
print("=====", get("https://www.e-stat.go.jp/robots.txt")[1].decode()[800:])
L = "https://www.e-stat.go.jp/stat-search/files?page=1&layout=dataset&toukei=00551140&tstat=000001025732"
s, b = get(L); t = b.decode("utf8", "replace")
print("=====", s, len(b))
i = [m.start() for m in re.finditer(r"statInfId|file-download", t)][:3]
print([t[max(0, k-900):k+200] for k in i[:1]])
txt = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S))
k = txt.find("石油備蓄の現況"); print(txt[k:k+2500])
s, b = get("https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040491305&fileKind=2")
open("a.pdf", "wb").write(b); print("=====", b[:8])
print(subprocess.run("sudo apt-get update -qq; sudo apt-get install -y -qq poppler-utils poppler-data 2>&1 | tail -1; pdffonts a.pdf; pdftotext -layout a.pdf - | head -40", shell=True, capture_output=True, text=True).stdout)
