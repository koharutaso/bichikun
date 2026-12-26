// 電気のページの数字。https://bichikun.com/denki/now
// 電力広域的運営推進機関「広域予備率Web公表システム」のCSVから、今日と明日（出ていれば）の広域予備率を地域ごとにまとめて返す。
// 見る人の数だけ取りに行かないように、10分は同じ返事を使いまわす。取れないときは、12時間以内の前の返事を返す
const AREAS = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州", "沖縄"];
const SOURCE = "https://web-kohyo.occto.or.jp/kks-web-public/download/downloadCsv?jhSybt=02";
const FRESH = 600, KEEP = 12 * 3600;
const slots = Array.from({ length: 48 }, (_, i) => `${String((i + 1) >> 1).padStart(2, "0")}:${i % 2 ? "00" : "30"}`);     // 30分のこまの、終わりの時刻

export const jst = (ms) => new Date(ms + 9 * 3600e3).toISOString().slice(0, 10);

export function parse(text, today) {
  const rows = text.replace(/^\uFEFF/, "").trim().split(/\r?\n/).map((l) => l.replace(/^"|"$/g, "").split('","'));
  const up = /^(\d{4})\/(\d\d)\/(\d\d) (\d\d:\d\d) UPDATE$/.exec(rows[0]?.[0]);
  if (!up || rows[1]?.[0] !== "対象年月日" || rows[1][1] !== "時刻" || rows[1][3] !== "エリア名" || rows[1][7] !== "広域予備率(%)") throw new Error("CSVの形が変わった");
  const got = {};
  for (const r of rows.slice(2)) if (r[7]?.trim()) ((got[r[0].replaceAll("/", "-")] ??= {})[r[3]] ??= {})[r[1]] = Number(r[7]);
  const days = [];
  for (const date of Object.keys(got).sort()) {
    const v = AREAS.map((a) => slots.map((s) => got[date][a]?.[s]));
    if (v.flat().every((x) => Number.isFinite(x) && x > -100 && x < 1000)) days.push({ date, v });
    else if (date === today) throw new Error("今日の数字が欠けている");      // 明日の分は、そろうまで出さない
  }
  if (days[0]?.date !== today) throw new Error("今日の数字がない");
  return { up: `${up[1]}-${up[2]}-${up[3]}T${up[4]}:00+09:00`, days };
}

const reply = (body, age, status = 200) => new Response(body, { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": age ? `public, max-age=${age}` : "no-store" } });

export async function onRequestGet({ request, waitUntil }) {
  const now = Date.now(), today = jst(now), cache = caches.default;
  const key = new Request(new URL(`/denki/now?day=${today}`, request.url));      // 日付が変わったら使いまわさない
  const old = await cache.match(key);
  const body = old && (await old.text());
  if (old && now - Number(old.headers.get("x-got")) < FRESH * 1000) return reply(body, 120);
  try {
    const d = (s) => s.replaceAll("-", "/");
    const r = await fetch(`${SOURCE}&tgtYmdFrom=${d(today)}&tgtYmdTo=${d(jst(now + 864e5))}`, { headers: { "user-agent": "denki-now/1.0", accept: "text/csv" }, signal: AbortSignal.timeout(15000) });
    if (!r.ok) throw new Error(`データ元の返事が ${r.status} ${r.headers.get("server")} ${(await r.text()).slice(0, 300)}`);
    const fresh = JSON.stringify(parse(await r.text(), today));
    waitUntil(cache.put(key, new Response(fresh, { headers: { "cache-control": `public, max-age=${KEEP}`, "x-got": String(now) } })));
    return reply(fresh, 120);
  } catch (e) {
    return body ? reply(body, 120) : reply(JSON.stringify({ error: String(e.message), name: e.name, cause: String(e.cause ?? "") }), 0, 200);
  }
}
