"""world/map.json（Natural Earth 日本の立場版、パブリックドメイン）から、海峡のページ用の軽い地図 map.json を作る。
国境は線を引かずに陸をひとつにまとめる。海峡の場所を変えたときだけ動かす（pip install shapely）
  land, japan  世界地図の陸と日本   route  中東から日本への船の道のめやす   s  海峡ごとの[番号, x, y, 拡大図の半径, 拡大図の陸]"""
import json, math, re
from pathlib import Path
from shapely import Polygon, box, unary_union
HERE = Path(__file__).parent
M = json.loads((HERE.parent / "world" / "map.json").read_text())
K = M["W"] / (2 * math.pi)
my = lambda lat: K * math.log(math.tan(math.pi / 4 + lat * math.pi / 360))
at = lambda lon, lat: (round((lon + 30) % 360 / 360 * M["W"], 1), round(my(78) - my(lat), 1))      # 左の端が西経30度
TOP, RIGHT, BOTTOM = at(0, 67)[1], at(-52, 0)[0], at(0, -45)[1]
# 番号: 経度, 緯度, 拡大図の半径
P = {6: (56.5, 26.5, 85), 5: (100.6, 3.3, 115), 4: (43.35, 12.6, 85), 1: (32.4, 30.4, 75), 7: (18.5, -35.2, 130), 2: (-79.7, 9.1, 85),
     11: (119.6, 24.4, 75), 12: (129.6, 34.4, 65), 13: (140.5, 41.4, 55), 3: (29.1, 41.1, 75), 8: (-5.6, 35.95, 75), 9: (1.4, 51, 75)}
ROUTE = [(50, 27.6), (54.5, 25.8), (56.5, 26.5), (58.5, 25), (64, 20.5), (73, 9.5), (80, 4.8), (88, 5.6), (95, 6.2), (98.5, 5), (101, 2.8), (103.8, 1.1), (105.2, 3), (110, 10), (115, 17), (120.8, 20.6), (126, 25), (133, 31.2), (138.6, 34)]

def rings(d):
    for part in re.findall(r"M([^M]*?)z", d):
        head, tail = part.split("l")
        x, y = map(int, head.split(","))
        q, v = [(x, y)], list(map(int, re.findall(r"-?\d+", tail)))
        for a, b in zip(v[::2], v[1::2]):
            x, y = x + a, y + b
            q.append((x, y))
        yield Polygon(q).buffer(0)

def path(g, small, dx=0, dy=0):
    out = ""
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area < small:
            continue
        for r in [p.exterior, *(h for h in p.interiors if Polygon(h).area > small * 4)]:
            q = []
            for x, y in r.coords:
                v = round(x - dx), round(y - dy)
                if not q or q[-1] != v:
                    q.append(v)
            if len(q) > 3:
                out += f"M{q[0][0]} {q[0][1]}l" + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(q, q[1:-1])) + "z"
    return out.replace(" -", "-")

land = unary_union([r for c in M["c"] for r in rings(c[2])]).buffer(.6).buffer(-.6)
japan = unary_union([r for c in M["c"] if c[0] == "JPN" for r in rings(c[2])])
view = box(0, TOP, RIGHT, BOTTOM)
S = []
for i, (lon, lat, r) in P.items():
    x, y = at(lon, lat)
    S.append([i, x, round(y - TOP, 1), r, path(land.intersection(box(x - r, y - r, x + r, y + r)).simplify(.7), 2, x - r, y - r)])
o = {"w": round(RIGHT), "h": round(BOTTOM - TOP), "land": path(land.intersection(view).simplify(2.5), 30, 0, TOP), "japan": path(japan.simplify(1.5), 12, 0, TOP),
     "route": [[x, round(y - TOP, 1)] for x, y in (at(*q) for q in ROUTE)], "s": S}
(HERE / "map.json").write_text(json.dumps(o, separators=(",", ":")) + "\n")
print(o["w"], o["h"], {k: len(str(v)) for k, v in o.items()})
