// お問い合わせフォーム（/about/）の内容を、運営者のメールへ送る。Cloudflare Pages が /api/contact で動かす
// 送り先などはリポジトリに書かず、Cloudflareの管理画面（Settings > Variables and Secrets）に暗号化して入れる
//   MAIL_TO     運営者のアドレス。Email Routing の Destination Addresses で確認ずみのもの（無料で送れるのは確認ずみの宛先だけ）
//   MAIL_TOKEN  Email Sending: Edit だけの権限のAPIトークン
//   ACCOUNT_ID  CloudflareのアカウントID
const FROM = "contact@bichikun.com";
const answer = (status) => new Response(null, { status, headers: { "Cache-Control": "no-store" } });

export async function onRequestPost({ request, env }) {
  if (request.headers.get("Origin") !== new URL(request.url).origin) return answer(403);
  if (Number(request.headers.get("Content-Length") || 0) > 20000) return answer(413);
  let q;
  try { q = await request.json(); } catch { return answer(400); }
  const line = (v, n) => String(v ?? "").replace(/[\r\n\t]+/g, " ").trim().slice(0, n);
  const name = line(q?.name, 60), email = line(q?.email, 200), body = String(q?.body ?? "").trim().slice(0, 3000);
  if (q?.site || !(q?.ms > 2500)) return answer(204); // 人には見えない欄に書くか、開いてすぐ送るのは自動の迷惑送信。気づかせずに捨てる
  if (!body || (email && !/^[^\s@<>,;"]+@[^\s@<>,;"]+\.[^\s@<>,;"]+$/.test(email))) return answer(400);
  if (!env.MAIL_TO || !env.MAIL_TOKEN || !env.ACCOUNT_ID) return answer(503);
  const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${env.ACCOUNT_ID}/email/sending/send`, {
    method: "POST",
    headers: { Authorization: `Bearer ${env.MAIL_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: FROM, to: env.MAIL_TO, subject: "びちくんへのお問い合わせ",
      text: `お名前: ${name || "（なし）"}\n返信先: ${email || "（なし）"}\n\n${body}`,
      ...(email && { reply_to: email }),
    }),
  });
  const j = await r.json().catch(() => null);
  if (!r.ok || !j?.success) { console.log("送れない", r.status, JSON.stringify(j?.errors)); return answer(502); }
  return answer(204);
}
