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
    izinYok: ["not_granted", "capability_disabled", "capability_removed", "held_export"],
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

test("sample: four projects, one waiting question, three working, four archived", () => {
  const o = ornekVeri();
  const t = o.anlik();
  assert.equal(t.changed, true);
  assert.equal(t.projects.length, 4);
  assert.equal(t.archive.length, 4);
  assert.deepEqual(t.projects.map((p) => p.slug).sort(), ["bisiklet", "butce", "firin", "kitaplik"]);
  const live = t.projects.flatMap((p) => p.live);
  assert.equal(live.filter((l) => l.state === "waiting").length, 1);
  assert.equal(live.filter((l) => l.state === "working").length, 3);
  const w = live.find((l) => l.state === "waiting");
  assert.equal(w.question, "Ana sayfadaki fotoğrafı hangisinden alayım?");
  assert.ok(Math.abs(t.now - w.asked - 1200) < 5, "asked twenty minutes before");
  const kit = t.projects.find((p) => p.slug === "kitaplik");
  assert.ok(kit.live.some((l) => l.family === "claude" && l.state === "working" && l.helpers.includes("gemini")));
  assert.ok(kit.live.some((l) => l.family === "gemini" && l.kind === "read" && l.state === "working"), "a second agent stacks under the first");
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

test("sample uses only its own made-up projects", () => {
  // Only these invented projects may appear; anything else would be a name from somewhere real.
  const uydurma = ["kitaplik", "firin", "bisiklet", "butce", "eski-1", "eski-2", "eski-3", "eski-4"];
  const o = ornekVeri();
  for (let i = 0; i < 12; i++) {
    const t = o.anlik();
    for (const p of t.projects.concat(t.archive)) assert.ok(uydurma.includes(p.slug), p.slug);
  }
  assert.ok(!JSON.stringify(o.anlik()).toLocaleLowerCase("tr").includes("council"));
});

// ---------- Task 7: boot, refresh loop, desktop app ----------
import { kaynakSec, Dongu } from "../../pano/kaynak/js/ana.js";
import { uygulamaKur, PENCERE } from "../../pano/kaynak/js/uygulama.js";
import { METIN, saat } from "../../pano/kaynak/js/metin.js";

const SIMDI = 1_800_000_000;
const eskiAjan = { name: "Kitaplık", slug: "kitaplik", summary: "x", stages: ["Fikir", "Yapım"], current: 1, papers: 3, changed: SIMDI - 3600, live: [] };
const calisanAjan = { ...eskiAjan, live: [{ state: "working", kind: "write", family: "claude", agent: "claude", paper: "0a1b2c3d4e5f6071", since: SIMDI - 30 }] };
const tabloYuk = (mark, projects, extra = {}) => ({ mark, changed: true, now: SIMDI, projects, archive: [], ...extra });

function sahneKur({ kaynakCevap, gizli = false, defterAcik = null } = {}) {
  const k = { anlikCagri: [], sayfaCagri: [] };
  const kuyruk = [...kaynakCevap];
  k.kaynak = {
    tur: "sahte",
    anlik(since) {
      k.anlikCagri.push(since);
      const c = kuyruk.length > 1 ? kuyruk.shift() : kuyruk[0];
      return typeof c === "function" ? c() : c instanceof Error ? Promise.reject(c) : Promise.resolve(c);
    },
    sayfa(slug) { k.sayfaCagri.push(slug); return Promise.resolve({ project: { name: "Kitaplık", summary: "x", stages: [], current: null, tasks: [], workers: {} }, live: [], papers: [] }); },
    kanit() { return Promise.reject(new Error("no")); },
  };
  k.cizildi = []; k.notlar = []; k.yenilenen = []; k.defterYenile = [];
  k.masa = {
    ciz: (m, o) => k.cizildi.push({ m, o }),
    merkezNot: (t) => k.notlar.push(t),
    sureleriYenile: (m) => k.yenilenen.push(m),
    durdur() {},
    ornekIsaret() {},
  };
  k.defter = { get acik() { return defterAcik; }, yenile: (m) => k.defterYenile.push(m), ac() {} };
  k.zaman = [];
  k.gizli = gizli;
  k.saatDeger = SIMDI;
  k.dongu = new Dongu({
    kaynak: k.kaynak, masa: k.masa, defter: k.defter,
    saat: () => k.saatDeger, gizli: () => k.gizli,
    zamanla: (fn, ms) => { const id = k.zaman.length; k.zaman.push({ fn, ms, id, iptal: false }); return id; },
    iptal: (id) => { if (k.zaman[id]) k.zaman[id].iptal = true; },
  });
  k.bekleyen = () => k.zaman.filter((z) => !z.iptal && z.ms !== 60000);
  k.sonOkuma = () => k.bekleyen().at(-1);
  return k;
}
const hataKodu = (code) => Object.assign(new Error(code), { code });

test("kaynakSec: hash forces the sample", async () => {
  const mcp = { callTool: async () => { throw new Error("must not be called"); } };
  const s = await kaynakSec({ hash: "#ornek", claude: { use: async () => mcp } });
  assert.equal(s.kaynak.tur, "ornek");
  assert.equal(s.not, METIN.ornek.isaret);
  const t = await kaynakSec({ hash: "", claude: undefined });
  assert.equal(t.kaynak.tur, "ornek");
  assert.equal(t.not, METIN.ornek.isaret);
});

test("kaynakSec: null mcp gives the sample with the note", async () => {
  const s = await kaynakSec({ hash: "", claude: { use: async () => null } });
  assert.equal(s.kaynak.tur, "ornek");
  assert.equal(s.not, METIN.hata.yok);
  const t = await kaynakSec({ hash: "", claude: { use: async () => { throw new Error("nope"); } } });
  assert.equal(t.not, METIN.hata.yok);
});

test("kaynakSec: a namespace gives the live source", async () => {
  const mcp = { callTool: async () => ({ content: [], payload: {} }) };
  const s = await kaynakSec({ hash: "", claude: { use: async (ad) => { assert.equal(ad, "mcp"); return mcp; } } });
  assert.equal(s.kaynak.tur, "baglanti");
  assert.equal(s.not, null);
});

test("dongu: first read sends no since, second sends the mark", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), tabloYuk("m2", [eskiAjan])] });
  await k.dongu.tik();
  await k.dongu.tik();
  assert.deepEqual(k.anlikCagri, [undefined, "m1"]);
});

test("dongu: unchanged answer draws nothing", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), { mark: "m1", changed: false }] });
  await k.dongu.tik();
  await k.dongu.tik();
  assert.equal(k.cizildi.length, 1);
  assert.equal(k.anlikCagri[1], "m1");
});

test("dongu: 4 s while someone works, 20 s when calm", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [calisanAjan])] });
  await k.dongu.tik();
  assert.equal(k.sonOkuma().ms, 4000);
  const k2 = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k2.dongu.tik();
  assert.equal(k2.sonOkuma().ms, 20000);
  const k3 = sahneKur({ kaynakCevap: [tabloYuk("m1", [{ ...eskiAjan, changed: SIMDI - 60 }])] });
  await k3.dongu.tik();
  assert.equal(k3.sonOkuma().ms, 4000, "within two minutes of the last change");
});

test("dongu: hidden schedules nothing and reads nothing", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])], gizli: true });
  await k.dongu.baslat();
  await k.dongu.tik();
  assert.equal(k.anlikCagri.length, 0);
  assert.equal(k.cizildi.length, 0);
  assert.equal(k.zaman.filter((z) => !z.iptal).length, 0);
});

test("dongu: becoming hidden cancels the timers and visible reads at once", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k.dongu.baslat();
  assert.ok(k.zaman.some((z) => !z.iptal));
  k.gizli = true;
  k.dongu.gorunurluk();
  assert.equal(k.zaman.filter((z) => !z.iptal).length, 0);
  k.gizli = false;
  await k.dongu.gorunurluk();
  assert.equal(k.anlikCagri.length, 2);
  assert.ok(k.bekleyen().length >= 1);
});

test("dongu: an answer that arrives while hidden is not drawn", async () => {
  let coz;
  const k = sahneKur({ kaynakCevap: [() => new Promise((r) => { coz = r; })] });
  const p = k.dongu.tik();
  k.gizli = true;
  coz(tabloYuk("m1", [eskiAjan]));
  await p;
  assert.equal(k.cizildi.length, 0);
  assert.equal(k.bekleyen().length, 0);
});

test("dongu: keeps the last data and adds the stale note", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), hataKodu("sayfa_zaman_asimi")] });
  await k.dongu.tik();
  k.saatDeger = SIMDI + 30;
  await k.dongu.tik();
  assert.equal(k.notlar.length, 0, "no centre sentence once data came");
  const son = k.yenilenen.at(-1);
  assert.ok(son.gun.satir.endsWith(`${METIN.gun.sonGuncelleme} ${saat(SIMDI)}`), son.gun.satir);
  assert.ok(k.sonOkuma(), "the timer keeps going");
  await k.dongu.tik();
});

test("dongu: stale note goes away when a read works again", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), hataKodu("x"), { mark: "m1", changed: false }] });
  await k.dongu.tik(); await k.dongu.tik(); await k.dongu.tik();
  assert.ok(!k.yenilenen.at(-1).gun.satir.includes(METIN.gun.sonGuncelleme));
});

test("dongu: no data and not connected shows the sentence", async () => {
  const k = sahneKur({ kaynakCevap: [hataKodu("server_not_connected")] });
  // the live adapter maps codes; here the fake source throws the mapped error as the adapter would
  k.kaynak.anlik = () => Promise.reject(new KaynakHatasi("bagliDegil"));
  await k.dongu.tik();
  assert.equal(k.notlar.at(-1), METIN.hata.bagliDegil);
  assert.equal(k.sonOkuma().ms, 20000);
  assert.equal(k.cizildi.length, 0);
});

test("dongu: a transient error with no data says it will retry; recovery clears the sentence", async () => {
  const k = sahneKur({ kaynakCevap: [new KaynakHatasi("gecici"), tabloYuk("m1", [eskiAjan])] });
  await k.dongu.tik();
  assert.equal(k.notlar.at(-1), METIN.hata.gecici);
  await k.dongu.tik();
  assert.equal(k.notlar.at(-1), null);
});

test("dongu: the permission state offers the button", async () => {
  const k = sahneKur({ kaynakCevap: [new KaynakHatasi("izin")] });
  const cagri = [];
  k.dongu.izinDugmesi = (goster) => cagri.push(goster);
  await k.dongu.tik();
  assert.equal(k.notlar.at(-1), METIN.hata.izin);
  assert.deepEqual(cagri, [true]);
});

test("dongu: never two reads at once", async () => {
  let coz;
  const k = sahneKur({ kaynakCevap: [() => new Promise((r) => { coz = r; })] });
  const a = k.dongu.tik();
  const b = k.dongu.tik();
  coz(tabloYuk("m1", [eskiAjan]));
  await Promise.all([a, b]);
  assert.equal(k.anlikCagri.length, 1);
});

test("dongu: open booklet is re-read only when the table changed", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), { mark: "m1", changed: false }, tabloYuk("m2", [eskiAjan])], defterAcik: "kitaplik" });
  await k.dongu.tik();
  assert.deepEqual(k.sayfaCagri, ["kitaplik"]);
  await k.dongu.tik();
  assert.deepEqual(k.sayfaCagri, ["kitaplik"], "unchanged: no page read");
  await k.dongu.tik();
  assert.deepEqual(k.sayfaCagri, ["kitaplik", "kitaplik"]);
  assert.equal(k.defterYenile.length, 2);
});

test("dongu: a filed sample paper reaches masa.ciz as an event", async () => {
  const k = sahneKur({ kaynakCevap: [null] });
  k.kaynak = ornekKaynagi(ornekVeri());
  k.dongu = new Dongu({ kaynak: k.kaynak, masa: k.masa, defter: k.defter, saat: () => Date.now() / 1000, gizli: () => false, zamanla: () => 0, iptal: () => {} });
  for (let i = 0; i < 8; i++) await k.dongu.tik();
  const olaylar = k.cizildi.flatMap((c) => c.o);
  assert.ok(olaylar.some((o) => o.tur === "dosyalandi"), JSON.stringify(olaylar));
});

test("dongu: the minute timer refreshes the durations without reading", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k.dongu.baslat();
  const dakika = k.zaman.find((z) => z.ms === 60000 && !z.iptal);
  assert.ok(dakika);
  const once = k.anlikCagri.length;
  k.saatDeger += 60;
  dakika.fn();
  assert.equal(k.anlikCagri.length, once);
  assert.equal(k.yenilenen.length, 1);
});

function sahteMasaustu(durum, uygulamaIci = false) {
  const cagri = [];
  const d = {
    cagri,
    install: { state: async () => durum, request: async () => { cagri.push("request"); }, open: async () => { cagri.push("open"); } },
  };
  if (uygulamaIci) {
    d.app = { dock: { setIcon: async (u) => cagri.push(["icon", u]) } };
    d.window = { setOptions: async (o) => cagri.push(["options", o]) };
  }
  return d;
}
function sahteDugme() {
  const o = { hidden: true, textContent: "", dinleyici: null, addEventListener(t, f) { if (t === "click") this.dinleyici = f; } };
  return o;
}

test("uygulama: PENCERE is the planned options", () => {
  assert.deepEqual(PENCERE, { titleBarStyle: "hiddenInset", dragHeight: 28, backgroundColor: "#111416", width: 1280, height: 800, minWidth: 390, minHeight: 600 });
});

test("uygulama: inside the app the icon and window options are set once", async () => {
  const d = sahteMasaustu("installed", true);
  const dugme = sahteDugme();
  await uygulamaKur(d, dugme, { png: () => "data:image/png;base64,AAAA", sinif: () => {} });
  assert.deepEqual(d.cagri.map((c) => c[0]), ["icon", "options"]);
  assert.equal(d.cagri[1][1], PENCERE);
  assert.equal(dugme.hidden, true);
});

test("uygulama: window options failing does not break the page", async () => {
  const d = sahteMasaustu("installed", true);
  d.window.setOptions = async () => { throw new Error("x"); };
  await uygulamaKur(d, sahteDugme(), { png: () => "data:,", sinif: () => {} });
});

test("uygulama: outside, available shows the install button and installs on click", async () => {
  const d = sahteMasaustu("available");
  const dugme = sahteDugme();
  await uygulamaKur(d, dugme, {});
  assert.equal(dugme.hidden, false);
  assert.equal(dugme.textContent, METIN.uygulama.kur);
  await dugme.dinleyici();
  assert.deepEqual(d.cagri, ["request"]);
});

test("uygulama: installed outside offers to open; unavailable and null stay hidden", async () => {
  const d = sahteMasaustu("installed");
  const dugme = sahteDugme();
  await uygulamaKur(d, dugme, {});
  assert.equal(dugme.hidden, false);
  assert.equal(dugme.textContent, METIN.uygulama.ac);
  await dugme.dinleyici();
  assert.deepEqual(d.cagri, ["open"]);
  for (const x of [sahteMasaustu("unavailable"), null, undefined, {}]) {
    const g = sahteDugme();
    await uygulamaKur(x, g, {});
    assert.equal(g.hidden, true);
  }
});

// ---------- Task 7 fix round 1 ----------
import { kaynakTutucu } from "../../pano/kaynak/js/ana.js";

test("dongu: a draw that throws does not stop the loop and the next read draws again", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), tabloYuk("m1", [eskiAjan])] });
  let say = 0;
  k.masa.ciz = (m, o) => { say += 1; if (say === 1) throw new Error("draw failed"); k.cizildi.push({ m, o }); };
  await k.dongu.tik();
  assert.ok(k.sonOkuma(), "next read is armed");
  await k.dongu.tik();
  assert.equal(k.anlikCagri[1], undefined, "the mark did not advance past the failed draw");
  assert.equal(k.cizildi.length, 1);
});

test("dongu: baslat never rejects even if the draw throws", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  k.masa.ciz = () => { throw new Error("x"); };
  await k.dongu.baslat();
  assert.ok(k.sonOkuma());
});

test("dongu: a throwing minute tick arms the next one first", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k.dongu.baslat();
  k.masa.sureleriYenile = () => { throw new Error("x"); };
  const dakika = k.zaman.find((z) => z.ms === 60000 && !z.iptal);
  dakika.iptal = true; // it fired
  assert.doesNotThrow(() => dakika.fn());
  assert.equal(k.zaman.filter((z) => z.ms === 60000 && !z.iptal).length, 1);
});

test("dongu: repeated transient failures back off to 20 s", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [calisanAjan]), new KaynakHatasi("gecici"), new KaynakHatasi("gecici")] });
  await k.dongu.tik();
  assert.equal(k.sonOkuma().ms, 4000);
  await k.dongu.tik();
  assert.equal(k.sonOkuma().ms, 4000, "first failure keeps the cadence");
  await k.dongu.tik();
  assert.equal(k.sonOkuma().ms, 20000, "second in a row waits");
});

test("kaynakTutucu: the booklet gets a getter that yields the live source and its proofs", async () => {
  const { kaynak } = await kaynakSec({ hash: "#ornek", claude: undefined });
  const dongu = { kaynak: null };
  const al = kaynakTutucu(dongu);
  assert.equal(typeof al, "function");
  dongu.kaynak = kaynak;
  const tablo = await al().anlik();
  const sayfa = await al().sayfa("kitaplik");
  const id = sayfa.papers.flatMap((p) => p.proofs).find((p) => p.image)?.image;
  assert.ok(id);
  assert.match(await al().kanit(id), /^data:image\//);
  assert.ok(tablo.projects.length);
});

test("uygulama: PENCERE is frozen", () => {
  assert.ok(Object.isFrozen(PENCERE));
});

// ---------- Final-review fix wave ----------
test("live yok codes get their own state and sentence at the centre, slow cadence", async () => {
  assert.notEqual(METIN.hata.izinYok, METIN.hata.yok);
  assert.ok(METIN.hata.izinYok.includes("COUNCIL"));
  const k = sahneKur({ kaynakCevap: [new KaynakHatasi("izinYok")] });
  await k.dongu.tik();
  assert.equal(k.notlar.at(-1), METIN.hata.izinYok);
  assert.equal(k.sonOkuma().ms, 20000);
});

test("a proof block that is not an image is a failure", async () => {
  const mcp = sahteMcp([{ content: [{ type: "image", mimeType: "text/html", data: "AAAA" }] }]);
  assert.equal(await durumu(baglantiKaynagi(mcp).kanit("9f8e7d6c5b4a3921")), "buyuk");
  const iyi = sahteMcp([{ content: [{ type: "image", mimeType: "image/png", data: "AAAA" }] }]);
  assert.equal(await baglantiKaynagi(iyi).kanit("9f8e7d6c5b4a3922"), "data:image/png;base64,AAAA");
});

for (const durum of ["yenidenGiris", "bagliDegil", "izin", "izinYok"]) {
  test(`dongu: with data and state ${durum} the day line says what to do, the board stays`, async () => {
    const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan]), new KaynakHatasi(durum)] });
    await k.dongu.tik();
    await k.dongu.tik();
    assert.equal(k.notlar.length, 0);
    const satir = k.yenilenen.at(-1).gun.satir;
    assert.ok(satir.includes(METIN.gun.sonGuncelleme) && satir.endsWith(METIN.gun.bayat[durum]), satir);
  });
}

test("dongu: a draw failure is logged in one line", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  k.masa.ciz = () => { throw new Error("draw failed"); };
  const eski = console.error;
  const satirlar = [];
  console.error = (...a) => satirlar.push(a);
  try { await k.dongu.tik(); } finally { console.error = eski; }
  assert.equal(satirlar.length, 1);
});

test("dongu: a booklet that fails to open says so for a few seconds", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k.dongu.tik();
  k.kaynak.sayfa = () => Promise.reject(new KaynakHatasi("gecici"));
  await k.dongu.defterAc("kitaplik");
  assert.equal(k.notlar.at(-1), METIN.defter.acilamadi);
  const temizle = k.zaman.find((z) => z.ms === 5000 && !z.iptal);
  assert.ok(temizle);
  temizle.fn();
  assert.equal(k.notlar.at(-1), null);
});

test("dongu: two quick folder clicks keep the latest, older answers are dropped", async () => {
  const k = sahneKur({ kaynakCevap: [tabloYuk("m1", [eskiAjan])] });
  await k.dongu.tik();
  const bekleyen = {};
  k.kaynak.sayfa = (slug) => new Promise((r) => { bekleyen[slug] = r; });
  const acilan = [];
  k.defter.ac = (slug) => acilan.push(slug);
  const a = k.dongu.defterAc("firin");
  const b = k.dongu.defterAc("kitaplik");
  const sayfa = { project: { name: "x", summary: "x", stages: [], current: null, tasks: [], workers: {} }, live: [], papers: [] };
  bekleyen.kitaplik(sayfa);
  await b;
  bekleyen.firin(sayfa);
  await a;
  assert.deepEqual(acilan, ["kitaplik"]);
});
