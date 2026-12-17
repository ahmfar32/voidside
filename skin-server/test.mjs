import assert from "node:assert";
import worker from "./index.js";

class FakeKV {
  constructor() { this.map = new Map(); }
  async get(key, type) {
    const entry = this.map.get(key);
    if (!entry) return null;
    return type === "arrayBuffer" ? entry.value.slice().buffer : entry.value;
  }
  async getWithMetadata(key, type) {
    const entry = this.map.get(key);
    if (!entry) return { value: null, metadata: null };
    const value = type === "arrayBuffer" ? entry.value.slice().buffer : entry.value;
    return { value, metadata: entry.metadata || null };
  }
  async put(key, value, options = {}) {
    this.map.set(key, {
      value: typeof value === "string" ? value : new Uint8Array(value),
      metadata: options.metadata || null,
    });
  }
}

const skin = new Uint8Array(120).fill(7);
const env = { SKINS: new FakeKV(), UPLOAD_KEY: "" };
const base = "https://skins.example";
let upstreamCalls = 0;

globalThis.fetch = async (input) => {
  const url = String(input);
  upstreamCalls++;
  if (url.toLowerCase().includes("api.mojang.com/users/profiles/minecraft/nobody")) {
    return new Response("{}", { status: 404 });
  }
  if (url.includes("api.mojang.com/users/profiles/minecraft/")) {
    return new Response(JSON.stringify({ id: "abc123", name: "TestName" }), { status: 200 });
  }
  if (url.includes("sessionserver.mojang.com")) {
    const value = Buffer.from(JSON.stringify(
      { textures: { SKIN: { url: "https://textures.minecraft.net/texture/abc" } } }
    )).toString("base64");
    return new Response(JSON.stringify({ properties: [{ name: "textures", value }] }),
      { status: 200 });
  }
  if (url.startsWith("https://textures.minecraft.net")) {
    return new Response(skin, { status: 200 });
  }
  return new Response("nope", { status: 404 });
};

const call = (path, init) => worker.fetch(new Request(base + path, init), env);

// 1) upload + read back
let response = await call("/skin/Ahmed", { method: "PUT", body: skin });
let data = await response.json();
assert.equal(response.status, 200);
const hash = data.hash;
assert.ok(hash);

response = await call("/csl/ahmed.json");
data = await response.json();
assert.equal(data.username, "ahmed");
assert.equal(data.skins.default, hash);

response = await call(`/textures/${hash}`);
assert.equal(response.status, 200);
assert.equal((await response.arrayBuffer()).byteLength, skin.length);
console.log("upload + serve OK");

// 2) aggregate from Mojang and cache it
upstreamCalls = 0;
response = await call("/csl/TestName.json");
data = await response.json();
assert.equal(response.status, 200);
assert.ok(data.skins.default);
assert.ok(upstreamCalls >= 2, upstreamCalls);
const callsAfterFirst = upstreamCalls;
response = await call("/csl/TestName.json");
assert.equal(response.status, 200);
assert.equal(upstreamCalls, callsAfterFirst, "second lookup must come from the cache");
console.log("aggregation + cache OK");

// 3) unknown player is a cached miss
response = await call("/csl/Nobody.json");
assert.equal(response.status, 404);
const callsAfterMiss = upstreamCalls;
response = await call("/csl/Nobody.json");
assert.equal(response.status, 404);
assert.equal(upstreamCalls, callsAfterMiss, "miss must be cached");
console.log("negative cache OK");

// 4) upload key protection
env.UPLOAD_KEY = "secret";
response = await call("/skin/Other", { method: "PUT", body: skin });
assert.equal(response.status, 401);
response = await call("/skin/Other", { method: "PUT", body: skin,
  headers: { "X-Upload-Key": "secret" } });
assert.equal(response.status, 200);
console.log("upload key OK");

console.log("SKIN SERVER OK");
