/**
 * VoidSide skin server.
 *
 * A CustomSkinAPI-compatible aggregator:
 *   PUT  /skin/<username>      upload a PNG (optional X-Upload-Key)
 *   GET  /csl/<username>.json  CustomSkinLoader profile
 *   GET  /textures/<hash>      skin PNG
 *
 * It reads skins from Mojang, LittleSkin and Ely.by, caches them in KV,
 * and anyone with CustomSkinLoader can read from us in the same way.
 */

const LOOKUP_TTL = 60 * 60 * 6;
const MISS_TTL = 60 * 30;
const CORS = { "Access-Control-Allow-Origin": "*" };

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...CORS },
  });
}

async function sha1Hex(buffer) {
  const digest = await crypto.subtle.digest("SHA-1", buffer);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function storeTexture(env, png) {
  const hash = await sha1Hex(png);
  await env.SKINS.put(`tex:${hash}`, png, { metadata: { at: Date.now() } });
  return hash;
}

// ------------------------------------------------------------ upstreams
async function lookupMojang(name) {
  const profile = await fetch(
    `https://api.mojang.com/users/profiles/minecraft/${encodeURIComponent(name)}`);
  if (!profile.ok) return null;
  const { id } = await profile.json();
  const session = await fetch(
    `https://sessionserver.mojang.com/session/minecraft/profile/${id}`);
  if (!session.ok) return null;
  const data = await session.json();
  const property = (data.properties || []).find((p) => p.name === "textures");
  if (!property) return null;
  const textures = JSON.parse(atob(property.value));
  const url = textures && textures.textures && textures.textures.SKIN
    && textures.textures.SKIN.url;
  if (!url) return null;
  const png = await fetch(url);
  if (!png.ok) return null;
  return new Uint8Array(await png.arrayBuffer());
}

async function lookupLittleSkin(name) {
  const profile = await fetch(
    `https://littleskin.cn/csl/${encodeURIComponent(name)}.json`);
  if (!profile.ok) return null;
  const data = await profile.json();
  const hash = data && data.skins && data.skins.default;
  if (!hash) return null;
  const png = await fetch(`https://littleskin.cn/textures/${hash}`);
  if (!png.ok) return null;
  return new Uint8Array(await png.arrayBuffer());
}

async function lookupElyBy(name) {
  const png = await fetch(
    `https://skinsystem.ely.by/textures/${encodeURIComponent(name)}.png`);
  if (!png.ok) return null;
  return new Uint8Array(await png.arrayBuffer());
}

const SOURCES = [lookupMojang, lookupLittleSkin, lookupElyBy];

async function lookup(env, name) {
  const cached = await env.SKINS.get(`lookup:${name}`);
  if (cached !== null) {
    return cached === "miss" ? null : cached;
  }
  for (const source of SOURCES) {
    try {
      const png = await source(name);
      if (!png) continue;
      const hash = await storeTexture(env, png);
      await env.SKINS.put(`lookup:${name}`, hash, { expirationTtl: LOOKUP_TTL });
      return hash;
    } catch (error) {
      // try the next source
    }
  }
  await env.SKINS.put(`lookup:${name}`, "miss", { expirationTtl: MISS_TTL });
  return null;
}

// ------------------------------------------------------------ upload
async function upload(request, env, name) {
  const key = env.UPLOAD_KEY || "";
  if (key && request.headers.get("X-Upload-Key") !== key) {
    return json({ error: "unauthorized" }, 401);
  }
  const png = new Uint8Array(await request.arrayBuffer());
  if (png.length < 64) return json({ error: "empty skin" }, 400);
  const hash = await storeTexture(env, png);
  await env.SKINS.put(`own:${name}`, png, { metadata: { hash } });
  await env.SKINS.put(`lookup:${name}`, hash, { expirationTtl: LOOKUP_TTL });
  return json({ ok: true, username: name, hash, source: "voidside" });
}

// ------------------------------------------------------------ routes
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const parts = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);

    if (request.method === "OPTIONS") {
      return new Response(null, { headers: { ...CORS,
        "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, X-Upload-Key" } });
    }

    if (request.method === "PUT" && parts[0] === "skin" && parts[1]) {
      return upload(request, env, parts[1].toLowerCase());
    }

    if (request.method === "GET" && parts[0] === "csl"
        && parts[1] && parts[1].endsWith(".json")) {
      const name = parts[1].slice(0, -5).toLowerCase();
      const own = await env.SKINS.getWithMetadata(`own:${name}`);
      const hash = own.value ? own.metadata.hash : await lookup(env, name);
      if (!hash) return json({}, 404);
      return json({ username: name, skins: { default: hash }, model: "auto" });
    }

    if (request.method === "GET" && parts[0] === "textures" && parts[1]) {
      const png = await env.SKINS.get(`tex:${parts[1]}`, "arrayBuffer");
      if (!png) return new Response("Not found", { status: 404 });
      return new Response(png, { headers: {
        "Content-Type": "image/png",
        "Cache-Control": "public, max-age=604800",
        ...CORS } });
    }

    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/index.html")) {
      return new Response(HOME_PAGE, {
        headers: { "Content-Type": "text/html; charset=utf-8" } });
    }

    return json({ error: "not found" }, 404);
  },
};

const HOME_PAGE = `<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VoidSide Skins</title>
<style>
body{margin:0;font-family:"Segoe UI",Tahoma,sans-serif;background:#0b0b1e;color:#f2f2f5;
display:grid;place-items:center;min-height:100vh}
.card{background:#151a27;border:1px solid #2b3348;border-radius:18px;padding:28px;width:min(92vw,420px)}
h1{margin:0 0 4px;font-size:22px}p{color:#9b9ba5;font-size:13px;margin:0 0 18px}
input,button{width:100%;box-sizing:border-box;border-radius:10px;border:1px solid #2b3348;
padding:11px 12px;margin-bottom:10px;font:inherit;background:#0d1018;color:#f2f2f5}
button{background:#ff3b30;border:0;font-weight:700;cursor:pointer}
button:hover{background:#ff5c53}#out{font-size:12px;color:#8fb8ff;word-break:break-all}
</style></head><body><div class="card">
<h1>VoidSide Skins</h1>
<p>ارفع سكنك (PNG 64×64) باسمك في ماينكرافت عشان يظهر لكل اللي يستخدم سيرفرنا.</p>
<input id="name" placeholder="اسم اللاعب">
<input id="key" placeholder="مفتاح الرفع (لو مطلوب)">
<input id="file" type="file" accept="image/png">
<button id="send">ارفع السكن</button>
<div id="out"></div>
</div><script>
document.getElementById("send").onclick = async () => {
  const out = document.getElementById("out");
  const name = document.getElementById("name").value.trim();
  const file = document.getElementById("file").files[0];
  if (!name || !file) { out.textContent = "اكتب الاسم واختر ملف PNG"; return; }
  out.textContent = "جاري الرفع…";
  try {
    const response = await fetch("/skin/" + encodeURIComponent(name), {
      method: "PUT", body: file,
      headers: { "Content-Type": "image/png",
                 "X-Upload-Key": document.getElementById("key").value.trim() } });
    const data = await response.json();
    out.textContent = response.ok ? "تم الرفع ✔ " + (data.hash || "") : "فشل: " + (data.error || response.status);
  } catch (error) { out.textContent = "خطأ: " + error; }
};
</script></body></html>`;
