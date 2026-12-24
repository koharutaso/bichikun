import io, json, re, subprocess, urllib.request, zipfile
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "stock-updater"}), timeout=60)
        return r.status, r.read()
    except Exception as e:
        return repr(e), b""
for u in ["https://api.eia.gov/bulk/manifest.txt", "https://api.eia.gov/bulk/STEO.zip", "https://www.e-stat.go.jp/robots.txt",
          "https://www.e-stat.go.jp/stat-search/files?toukei=00551140", "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040491305&fileKind=2"]:
    s, b = get(u)
    print("=====", u, s, len(b))
    if u.endswith("STEO.zip") and b:
        z = zipfile.ZipFile(io.BytesIO(b)); print(z.namelist())
        rows = [json.loads(l) for l in z.read(z.namelist()[0]).decode().splitlines()]
        rows = [r for r in rows if "series_id" in r]
        print(len(rows))
        for r in rows:
            if re.search(r"strategic|SPR|(stock|inventor).*(china|japan|korea|india|saudi|iran|emirates|oecd)|(china|japan|korea|india|saudi|iran|emirates).*(stock|inventor)", r["name"], re.I):
                print(r["series_id"], "|", r["name"], "|", r.get("units"), r.get("last_updated"), r["data"][:3])
    elif "fileKind=2" in u and b:
        open("a.pdf", "wb").write(b)
        subprocess.run("sudo apt-get install -y -qq poppler-utils >/dev/null 2>&1; pdftotext -layout a.pdf - | head -32", shell=True)
    elif "manifest" in u:
        d = json.loads(b or b'{"dataset":{}}')["dataset"]; print({k: v.get("last_updated") for k, v in d.items()})
    elif "files?" in u:
        t = b.decode("utf8", "replace"); print(sorted(set(re.findall(r'statInfId=\d+[^"]*|href="([^"]*00551140[^"]*)"', t)))[:40]); print(re.findall(r"statInfId=\d+", t)[:10], re.findall(r"20\d\d年\d+月", t)[:20])
    else:
        print(b.decode("utf8", "replace")[:800])
