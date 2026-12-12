// The adapter: live source over a fake connector, the sample source, error mapping, timeout, proof cache.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  SUNUCU, OKUMA_ARACI, KANIT_ARACI, ZAMAN_ASIMI, KANIT_SAKLA, KaynakHatasi, hataDurumu, zamanAsimi,
  baglantiKaynagi, ornekKaynagi, bekleme,
} from "../../pano/kaynak/js/kaynak.js";
import { ornekVeri } from "../../pano/kaynak/js/ornek.js";

function sahteMcp(cevaplar) {
  const calls = [];
  const kuyruk = [...cevaplar];
  return {
    calls,
    async callTool(...args) {
      calls.push(args);
      const c = kuyruk.length > 1 ? kuyruk.shift() : kuyruk[0];
      if (typeof c === "function") return c();
      if (c && c.reject) throw c.reject;
      return c;
    },
  };
}
const yuk = (payload) => ({ content: [], payload });
const BEKLE = (e) => ({ reject: e });

async function durumu(p) {
  try { await p; } catch (e) { assert.ok(e instanceof KaynakHatasi, "rejects with KaynakHatasi"); return e.durum; }
  assert.fail("did not reject");
}

test("names and limits", () => {
  assert.equal(SUNUCU, "COUNCIL");
  assert.equal(OKUMA_ARACI, "council_board_read");
  assert.equal(KANIT_ARACI, "council_board_proof");
  assert.equal(ZAMAN_ASIMI, 20000);
  assert.equal(KANIT_SAKLA, 40);
});

test("table read passes since and never caches", async () => {
  const mcp = sahteMcp([yuk({ mark: "7.abc", changed: false })]);
  const t = await baglantiKaynagi(mcp).anlik("7.abc");
  assert.deepEqual(mcp.calls[0], ["COUNCIL", "council_board_read", { since: "7.abc" }, { cache: false }]);
  assert.equal(t.changed, false);
});

test("first read sends no since", async () => {
  const mcp = sahteMcp([yuk({ mark: "1.a", changed: true, projects: [], archive: [] })]);
  await baglantiKaynagi(mcp).anlik();
  assert.deepEqual(mcp.calls[0][2], {});
});

test("project page read", async () => {
  const mcp = sahteMcp([yuk({ project: { slug: "kitaplik" }, live: [], papers: [] })]);
  const s = await baglantiKaynagi(mcp).sayfa("kitaplik");
  assert.deepEqual(mcp.calls[0], ["COUNCIL", "council_board_read", { project: "kitaplik" }, { cache: false }]);
  assert.equal(s.project.slug, "kitaplik");
});

test("the read falls back to structuredContent, then to the JSON text block", async () => {
  const govde = { mark: "m1", changed: true, projects: [], archive: [] };
  const a = baglantiKaynagi(sahteMcp([{ content: [], structuredContent: govde }]));
  assert.deepEqual(await a.anlik(), govde);
  const b = baglantiKaynagi(sahteMcp([{ content: [{ type: "text", text: JSON.stringify(govde) }] }]));
  assert.deepEqual(await b.anlik(), govde);
  const c = baglantiKaynagi(sahteMcp([{ content: [{ type: "text", text: JSON.stringify(govde) }], structuredContent: { mark: "s" }, payload: { mark: "p" } }]));
  assert.equal((await c.anlik()).mark, "p");
  const d = baglantiKaynagi(sahteMcp([{ content: [{ type: "text", text: JSON.stringify(govde) }], structuredContent: { mark: "s" } }]));
  assert.equal((await d.anlik()).mark, "s");
});

test("a read with no object anywhere is gecici", async () => {
  for (const sonuc of [
    { content: [{ type: "text", text: "not json" }] },
    { content: [{ type: "text", text: "[1,2]" }] },
    { content: [{ type: "image", data: "A", mimeType: "image/png" }] },
    { content: [] },
    {},
  ]) {
    assert.equal(await durumu(baglantiKaynagi(sahteMcp([sonuc])).anlik()), "gecici");
  }
});

test("a structuredContent or text error is read like a payload error", async () => {
  const a = baglantiKaynagi(sahteMcp([{ content: [], structuredContent: { error: "board is off" } }]));
  assert.equal(await durumu(a.anlik()), "kapali");
  const b = baglantiKaynagi(sahteMcp([{ content: [{ type: "text", text: JSON.stringify({ error: "boom" }) }] }]));
  assert.equal(await durumu(b.anlik()), "gecici");
});

test("payload error about the board is kapali", async () => {
  const mcp = sahteMcp([yuk({ error: "the board is unavailable: disk full" })]);
  assert.equal(await durumu(baglantiKaynagi(mcp).anlik()), "kapali");
  const mcp2 = sahteMcp([yuk({ error: "the board is off" })]);
  assert.equal(await durumu(baglantiKaynagi(mcp2).anlik()), "kapali");
});

test("other payload errors are gecici, an unknown project too", async () => {
  assert.equal(await durumu(baglantiKaynagi(sahteMcp([yuk({ error: "no such project" })])).sayfa("x")), "gecici");
  assert.equal(await durumu(baglantiKaynagi(sahteMcp([yuk({ error: "something odd" })])).anlik()), "gecici");
  assert.equal(await durumu(baglantiKaynagi(sahteMcp([yuk(undefined)])).anlik()), "gecici");
});

test("rejections map to page states", async () => {
  const tablo = {
    yok: ["not_granted", "capability_disabled", "capability_removed", "held_export"],
    bagliDegil: ["server_not_connected", "server_not_found", "selection_required"],
    izin: ["not_in_manifest", "approval_required", "blocked_by_policy", "consent_required"],
    yenidenGiris: ["needs_reauth"],
    kapali: ["tool_error"],
    buyuk: ["response_too_large"],
    gecici: ["server_unavailable", "rate_limited", "upstream_error", "cancelled", "sayfa_zaman_asimi", "baska_bir_sey"],
  };
  for (const [durum, kodlar] of Object.entries(tablo)) {
    for (const code of kodlar) {
      assert.equal(hataDurumu({ code, message: "x" }), durum, code);
      const mcp = sahteMcp([BEKLE({ code, message: "x" })]);
      assert.equal(await durumu(baglantiKaynagi(mcp).anlik()), durum, `${code} via the source`);
    }
  }
  assert.equal(hataDurumu({}), "gecici");
  assert.equal(hataDurumu("x"), "gecici");
  assert.equal(hataDurumu(null), "gecici");
  assert.equal(hataDurumu(new KaynakHatasi("izin", "m")), "izin");
  assert.equal(hataDurumu(new TypeError("boom")), "gecici");
});

test("a read that never answers times out as gecici", async () => {
  await assert.rejects(zamanAsimi(new Promise(() => {}), 10), (e) => e.code === "sayfa_zaman_asimi");
  assert.equal(await zamanAsimi(Promise.resolve(5), 10), 5);
  assert.equal(hataDurumu({ code: "sayfa_zaman_asimi" }), "gecici");
});

const resim = { content: [{ type: "text", text: "ok" }, { type: "image", data: "AAA", mimeType: "image/png" }] };

test("proof is a data url and is asked once", async () => {
  const mcp = sahteMcp([resim]);
  const k = baglantiKaynagi(mcp);
  assert.equal(await k.kanit("9f8e7d6c5b4a3921"), "data:image/png;base64,AAA");
  assert.equal(await k.kanit("9f8e7d6c5b4a3921"), "data:image/png;base64,AAA");
  assert.equal(mcp.calls.length, 1);
  assert.deepEqual(mcp.calls[0], ["COUNCIL", "council_board_proof", { id: "9f8e7d6c5b4a3921" }, { cache: false }]);
});

test("proof without image block is buyuk and is not asked again", async () => {
  const mcp = sahteMcp([{ content: [{ type: "text", text: "nope" }] }]);
  const k = baglantiKaynagi(mcp);
  assert.equal(await durumu(k.kanit("aaaaaaaaaaaaaaaa")), "buyuk");
  assert.equal(await durumu(k.kanit("aaaaaaaaaaaaaaaa")), "buyuk");
  assert.equal(mcp.calls.length, 1);
});

test("a failed proof read is remembered as failed", async () => {
  const mcp = sahteMcp([BEKLE({ code: "response_too_large", message: "x" }), resim]);
  const k = baglantiKaynagi(mcp);
  assert.equal(await durumu(k.kanit("bbbbbbbbbbbbbbbb")), "buyuk");
  assert.equal(await durumu(k.kanit("bbbbbbbbbbbbbbbb")), "buyuk");
  assert.equal(mcp.calls.length, 1);
});

test("a transient proof failure is not remembered: the next call reads again", async () => {
  for (const kod of ["sayfa_zaman_asimi", "server_not_connected", "approval_required", "needs_reauth"]) {
    const mcp = sahteMcp([BEKLE({ code: kod, message: "x" }), resim]);
    const k = baglantiKaynagi(mcp);
    await durumu(k.kanit("cccccccccccccccc"));
    assert.equal(await k.kanit("cccccccccccccccc"), "data:image/png;base64,AAA", kod);
    assert.equal(mcp.calls.length, 2, kod);
  }
});

test("the board being off while a proof is read is not remembered", async () => {
  const mcp = sahteMcp([BEKLE({ code: "tool_error", message: "the board is unavailable: restarting" }), resim]);
  const k = baglantiKaynagi(mcp);
  assert.equal(await durumu(k.kanit("ffffffffffffffff")), "kapali");
  assert.equal(await k.kanit("ffffffffffffffff"), "data:image/png;base64,AAA");
  assert.equal(mcp.calls.length, 2);
});

test("a permanent proof failure rejects again at once with its first state", async () => {
  for (const [yanit, durum] of [
    [BEKLE({ code: "tool_error", message: "no such proof" }), "kapali"],
    [BEKLE({ code: "response_too_large", message: "x" }), "buyuk"],
    [{ content: [{ type: "text", text: "not an image" }] }, "buyuk"],
  ]) {
    const mcp = sahteMcp([yanit, resim]);
    const k = baglantiKaynagi(mcp);
    assert.equal(await durumu(k.kanit("dddddddddddddddd")), durum);
    assert.equal(await durumu(k.kanit("dddddddddddddddd")), durum);
    assert.equal(mcp.calls.length, 1);
  }
});

test("proof reads in flight are shared", async () => {
  const mcp = sahteMcp([resim]);
  const k = baglantiKaynagi(mcp);
  const [a, b] = await Promise.all([k.kanit("eeeeeeeeeeeeeeee"), k.kanit("eeeeeeeeeeeeeeee")]);
  assert.equal(a, b);
  assert.equal(mcp.calls.length, 1);
});

test("proof cache keeps forty", async () => {
  const mcp = sahteMcp([resim]);
  const k = baglantiKaynagi(mcp);
  const id = (i) => String(i).padStart(16, "0");
  for (let i = 0; i < 41; i++) await k.kanit(id(i));
  assert.equal(mcp.calls.length, 41);
  await k.kanit(id(40));
  assert.equal(mcp.calls.length, 41, "the newest is kept");
  await k.kanit(id(0));
  assert.equal(mcp.calls.length, 42, "the oldest was dropped");
});

test("a proof hit moves to the end", async () => {
  const mcp = sahteMcp([resim]);
  const k = baglantiKaynagi(mcp);
  const id = (i) => String(i).padStart(16, "0");
  for (let i = 0; i < 40; i++) await k.kanit(id(i));
  await k.kanit(id(0));            // hit: now the newest
  await k.kanit(id(40));           // pushes out id(1)
  const n = mcp.calls.length;
  await k.kanit(id(0));
  assert.equal(mcp.calls.length, n, "0 stayed");
  await k.kanit(id(1));
  assert.equal(mcp.calls.length, n + 1, "1 was dropped");
});

test("bekleme", () => {
  const simdi = 10000;
  assert.equal(bekleme({ calisanVar: true, sonDegisim: 0, simdi, gizli: true }), null);
  assert.equal(bekleme({ calisanVar: true, sonDegisim: 0, simdi, gizli: false }), 4000);
  assert.equal(bekleme({ calisanVar: false, sonDegisim: simdi - 60, simdi, gizli: false }), 4000);
  assert.equal(bekleme({ calisanVar: false, sonDegisim: simdi - 300, simdi, gizli: false }), 20000);
});

// ---- the sample ----

test("sample: four projects, one waiting question, two working, four archived", () => {
  const o = ornekVeri();
  const t = o.anlik();
  assert.equal(t.changed, true);
  assert.equal(t.projects.length, 4);
  assert.equal(t.archive.length, 4);
  assert.deepEqual(t.projects.map((p) => p.slug).sort(), ["bisiklet", "butce", "firin", "kitaplik"]);
  const live = t.projects.flatMap((p) => p.live);
  assert.equal(live.filter((l) => l.state === "waiting").length, 1);
  assert.equal(live.filter((l) => l.state === "working").length, 2);
  const w = live.find((l) => l.state === "waiting");
  assert.equal(w.question, "Ana sayfadaki fotoğrafı hangisinden alayım?");
  assert.ok(Math.abs(t.now - w.asked - 1200) < 5, "asked twenty minutes before");
  const kit = t.projects.find((p) => p.slug === "kitaplik");
  assert.ok(kit.live.some((l) => l.family === "claude" && l.state === "working" && l.helpers.includes("gemini")));
  const butce = t.projects.find((p) => p.slug === "butce");
  assert.deepEqual(butce.stages, []);
  assert.equal(butce.live.length, 0);
  assert.ok(Math.abs(t.now - butce.changed - 3 * 86400) < 5);
  assert.deepEqual(t.projects[0].slug, "firin", "the waiting project comes first");
});

test("sample: every 6th tick a paper is filed", () => {
  const o = ornekVeri();
  const ilk = o.anlik();
  const kit0 = ilk.projects.find((p) => p.slug === "kitaplik");
  const yaziyor0 = kit0.live.find((l) => l.state === "working" && l.family === "claude");
  let son;
  for (let i = 0; i < 5; i++) son = o.anlik();
  const kit1 = son.projects.find((p) => p.slug === "kitaplik");
  assert.equal(kit1.papers, kit0.papers + 1);
  const yaziyor1 = kit1.live.find((l) => l.state === "working" && l.family === "claude");
  assert.notEqual(yaziyor1.paper, yaziyor0.paper);
  assert.equal(o.tik, 6);
  const sf = o.sayfa("kitaplik");
  assert.equal(sf.papers[0].id, yaziyor0.paper, "the finished paper is the newest on the page");
});

test("sample: working agents' kinds rotate", () => {
  const o = ornekVeri();
  const turlar = new Set();
  for (let i = 0; i < 24; i++) {
    const t = o.anlik();
    for (const p of t.projects) for (const l of p.live) if (l.state === "working") turlar.add(l.kind);
  }
  for (const k of ["write", "read", "test", "think"]) assert.ok(turlar.has(k), k);
});

test("sample: since equal to its mark answers unchanged", () => {
  const o = ornekVeri();
  const a = o.anlik();
  const b = o.anlik(a.mark);
  assert.equal(b.changed, false);
  assert.equal(b.mark, a.mark);
  assert.equal(b.projects, undefined);
  const c = o.anlik("zzz");
  assert.equal(c.changed, true);
});

test("sample: the project page and its papers", () => {
  const o = ornekVeri();
  o.anlik();
  const s = o.sayfa("kitaplik");
  assert.equal(s.project.slug, "kitaplik");
  assert.ok(s.project.tasks.some((t) => t.state === "todo"));
  assert.ok(s.project.tasks.some((t) => t.state === "doing"));
  assert.ok(s.project.tasks.some((t) => t.state === "done"));
  assert.ok(s.project.workers.claude.papers >= 1);
  const layouts = new Set(o.sayfa("kitaplik").papers.concat(o.sayfa("firin").papers, o.sayfa("bisiklet").papers).map((p) => p.layout));
  for (const l of ["side", "steps", "options"]) assert.ok(layouts.has(l), l);
  const hepsi = ["kitaplik", "firin", "bisiklet", "butce"].flatMap((s2) => o.sayfa(s2).papers);
  assert.ok(hepsi.some((p) => p.proofs.length === 0), "a paper without proofs");
  assert.ok(hepsi.some((p) => p.proofs.length > 0 && p.proofs.every((x) => !x.image)), "a text-only paper");
  assert.ok(hepsi.some((p) => p.proofs.some((x) => x.mark)), "a marked proof");
  assert.ok(hepsi.some((p) => p.proofs.some((x) => x.chosen)), "a chosen proof");
  assert.ok(hepsi.some((p) => p.try_link.startsWith("https://")));
  assert.deepEqual(o.sayfa("yok-boyle"), { error: "no such project" });
});

test("sample: proofs are svg data urls", () => {
  const o = ornekVeri();
  const s = o.sayfa("kitaplik");
  const id = s.papers.flatMap((p) => p.proofs).find((p) => p.image).image;
  assert.match(id, /^[0-9a-f]{16}$/);
  const url = o.kanit(id);
  assert.match(url, /^data:image\/svg\+xml;base64,/);
  const svg = Buffer.from(url.split(",")[1], "base64").toString("utf8");
  assert.match(svg, /^<svg /);
});

test("sample source wraps the sample with the same shape and rejects as KaynakHatasi", async () => {
  const k = ornekKaynagi(ornekVeri());
  assert.equal(k.tur, "ornek");
  assert.equal(baglantiKaynagi(sahteMcp([yuk({})])).tur, "baglanti");
  const t = await k.anlik();
  assert.equal(t.projects.length, 4);
  const s = await k.sayfa("firin");
  assert.equal(s.project.slug, "firin");
  const id = s.papers.flatMap((p) => p.proofs).find((p) => p.image)?.image
    ?? (await k.sayfa("kitaplik")).papers.flatMap((p) => p.proofs).find((p) => p.image).image;
  assert.match(await k.kanit(id), /^data:image\/svg\+xml/);
  assert.equal(await durumu(k.sayfa("yok-boyle")), "gecici");
  assert.equal(await durumu(k.kanit("0000000000000000")), "buyuk");
});

test("sample: archived projects answer a quiet page", () => {
  const o = ornekVeri();
  for (const { slug, name } of o.anlik().archive) {
    const s = o.sayfa(slug);
    assert.equal(s.error, undefined, slug);
    assert.equal(s.project.slug, slug);
    assert.equal(s.project.name, name);
    assert.deepEqual(s.live, []);
    assert.ok(s.project.tasks.length > 0 && s.project.tasks.every((t) => t.state === "done"), slug);
    for (const p of s.papers) assert.deepEqual(p.proofs, []);
  }
});

test("sample: filed papers have no digit in their title and stay distinct", () => {
  const o = ornekVeri();
  for (let i = 0; i < 6 * 8; i++) o.anlik();
  const basliklar = o.sayfa("kitaplik").papers.map((p) => p.title);
  for (const b of basliklar) assert.ok(!/\d/.test(b), b);
  const kimlikler = o.sayfa("kitaplik").papers.map((p) => p.id);
  assert.equal(new Set(kimlikler).size, kimlikler.length);
});

test("sample uses only made-up names", () => {
  const o = ornekVeri();
  const t = o.anlik();
  const yasak = ["council", "halka", "havuz", "alkapack"];
  const metin = JSON.stringify([t, ...["kitaplik", "firin", "bisiklet", "butce"].map((s) => o.sayfa(s))]).toLocaleLowerCase("tr");
  for (const y of yasak) assert.ok(!metin.includes(y), y);
  for (const p of t.projects.concat(t.archive)) assert.ok(!yasak.includes(p.slug));
});
