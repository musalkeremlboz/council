// Pure board placement and the storage wrapper.
import { test } from "node:test";
import assert from "node:assert/strict";
import { TAHTA_ARA, TAHTA_KENAR, tahtaDuzeni, bosYer, ustUsteMi, kaydiOranla, kaydiBirlestir, kaydiCoz, tahtaDeposu } from "../../pano/kaynak/js/tahta.js";

const kutu = (y, b) => ({ x: y.x, y: y.y, w: b.w, h: b.h });
const birim = (slug, w = 300, h = 140) => ({ slug, w, h });
const hicbiri = (kutular) => {
  for (let i = 0; i < kutular.length; i++) for (let j = i + 1; j < kutular.length; j++) assert.equal(ustUsteMi(kutular[i], kutular[j]), false, `${i} touches ${j}`);
};
const kutular = (d, birimler) => birimler.map((b) => kutu(d.yerler.get(b.slug), b));

test("start order fills rows left to right under the question", () => {
  const b = [0, 1, 2, 3].map((i) => birim("p" + i));
  const d = tahtaDuzeni({ W: 1200, Hg: 700, ust: 200, birimler: b, kayitli: {}, engeller: [] });
  const k = kutular(d, b);
  k.forEach((x) => { assert.ok(x.y >= 200); assert.ok(x.x + x.w <= 1200 - TAHTA_KENAR); });
  assert.equal(k[0].y, k[1].y);
  assert.ok(k[1].x > k[0].x);
  hicbiri(k);
});

test("saved positions are clamped and separated", () => {
  const b = [birim("a"), birim("b")];
  const kayitli = { a: { fx: 0.95, fy: 0.2 }, b: { fx: 0.95, fy: 0.2 } };
  const d = tahtaDuzeni({ W: 800, Hg: 700, ust: 0, birimler: b, kayitli, engeller: [] });
  const k = kutular(d, b);
  k.forEach((x) => { assert.ok(x.x >= TAHTA_KENAR); assert.ok(x.x + x.w <= 800 - TAHTA_KENAR); assert.ok(x.y >= TAHTA_KENAR); });
  hicbiri(k);
});

test("a grown unit pushes the later one", () => {
  const b = [birim("a", 300, 300), birim("b", 300, 140)];
  const kayitli = { a: { fx: 0.1, fy: 0.1 }, b: { fx: 0.1, fy: 0.35 } }; // b sat below a when a was short
  const d = tahtaDuzeni({ W: 1000, Hg: 800, ust: 0, birimler: b, kayitli, engeller: [] });
  assert.deepEqual(d.yerler.get("a"), { x: 100, y: 80 });
  assert.notDeepEqual(d.yerler.get("b"), { x: 100, y: 280 });
  hicbiri(kutular(d, b));
});

test("obstacles are avoided", () => {
  const engel = { x: 400, y: 0, w: 400, h: 150 };
  const b = [0, 1, 2, 3, 4].map((i) => birim("p" + i, 250, 120));
  const d = tahtaDuzeni({ W: 1200, Hg: 700, ust: 0, birimler: b, kayitli: {}, engeller: [engel] });
  kutular(d, b).forEach((k) => assert.equal(ustUsteMi(k, engel), false));
});

test("board grows instead of cutting", () => {
  const b = Array.from({ length: 8 }, (_, i) => birim("p" + i, 420, 220));
  const d = tahtaDuzeni({ W: 900, Hg: 400, ust: 0, birimler: b, kayitli: {}, engeller: [] });
  assert.ok(d.H > 400);
  kutular(d, b).forEach((k) => { assert.ok(k.y + k.h <= d.H); assert.ok(k.x + k.w <= 900 - TAHTA_KENAR); });
  hicbiri(kutular(d, b));
});

test("bosYer reading order vs nearest", () => {
  assert.deepEqual(bosYer({ x: 101, y: 203, w: 100, h: 100 }, [], 1000, "yakin"), { x: 104, y: 200 });
  const dolu = [{ x: 8, y: 8, w: 200, h: 200 }];
  const istek = { x: 50, y: 50, w: 100, h: 100 };
  for (const sira of ["yakin", "okuma"]) {
    const p = bosYer(istek, dolu, 1000, sira);
    assert.equal(ustUsteMi({ ...p, w: 100, h: 100 }, dolu[0]), false);
  }
  const o = bosYer(istek, dolu, 1000, "okuma");
  assert.ok(o.y >= 50);
  const y = bosYer(istek, dolu, 1000, "yakin");
  assert.ok(Math.hypot(y.x - 50, y.y - 50) <= Math.hypot(o.x - 50, o.y - 50));
});

test("fractions round-trip", () => {
  const b = [birim("a"), birim("b")];
  const ilk = tahtaDuzeni({ W: 1000, Hg: 600, ust: 100, birimler: b, kayitli: {}, engeller: [] });
  const kayit = kaydiOranla(ilk.yerler, 1000, 600);
  const yine = tahtaDuzeni({ W: 1000, Hg: 600, ust: 100, birimler: b, kayitli: kayit, engeller: [] });
  for (const { slug } of b) {
    assert.ok(Math.abs(ilk.yerler.get(slug).x - yine.yerler.get(slug).x) <= 1);
    assert.ok(Math.abs(ilk.yerler.get(slug).y - yine.yerler.get(slug).y) <= 1);
  }
});

test("saved layout parser rejects junk", () => {
  for (const x of [null, "x", "[]", '{"a":{"fx":"1","fy":0}}', '{"a":{"fx":NaN}}', "5", "null"]) assert.deepEqual({ ...kaydiCoz(x) }, {});
  const kirli = kaydiCoz('{"__proto__":{"fx":0.1,"fy":0.1}}');
  assert.equal(({}).fx, undefined);
  assert.equal(Object.getPrototypeOf(kirli), null);
  const cok = {};
  for (let i = 0; i < 60; i++) cok["k" + i] = { fx: 0.5, fy: 0.5 };
  assert.equal(Object.keys(kaydiCoz(JSON.stringify(cok))).length, 50);
  assert.deepEqual({ ...kaydiCoz('{"a":{"fx":3,"fy":-1}}') }, { a: { fx: 1, fy: 0 } });
  assert.deepEqual({ ...kaydiCoz('{"a":{"fx":0.5,"fy":25}}') }, { a: { fx: 0.5, fy: 20 } });
});

test("a unit below the visible height comes back there", () => {
  const b = [birim("a")];
  const kayit = kaydiOranla(new Map([["a", { x: 40, y: 900 }]]), 1000, 600); // y = 1.5 x Hg
  assert.equal(kayit.a.fy, 1.5);
  const geri = kaydiCoz(JSON.stringify(kayit));
  assert.equal(geri.a.fy, 1.5);
  const d = tahtaDuzeni({ W: 1000, Hg: 600, ust: 100, birimler: b, kayitli: geri, engeller: [] });
  assert.equal(d.yerler.get("a").y, 900);
  assert.ok(d.H >= 900 + b[0].h);
});

test("a non-finite saved entry counts as unsaved", () => {
  const b = [birim("a")];
  const d = tahtaDuzeni({ W: 1000, Hg: 600, ust: 100, birimler: b, kayitli: { a: { fx: Infinity, fy: NaN } }, engeller: [] });
  const e = tahtaDuzeni({ W: 1000, Hg: 600, ust: 100, birimler: b, kayitli: {}, engeller: [] });
  assert.deepEqual(d.yerler.get("a"), e.yerler.get("a"));
});

test("storage wrapper survives a throwing store", () => {
  const atar = { get localStorage() { throw new Error("blocked"); } };
  const d = tahtaDeposu(atar);
  assert.deepEqual({ ...d.oku() }, {});
  d.yaz({ a: { fx: 0.1, fy: 0.2 } });
  d.sil();
  const veri = new Map();
  const depo = tahtaDeposu({ localStorage: { getItem: (k) => (veri.has(k) ? veri.get(k) : null), setItem: (k, v) => veri.set(k, v), removeItem: (k) => veri.delete(k) } });
  depo.yaz({ a: { fx: 0.1, fy: 0.2 } });
  assert.ok(veri.has("pano.tahta.1"));
  assert.deepEqual({ ...depo.oku() }, { a: { fx: 0.1, fy: 0.2 } });
  depo.sil();
  assert.equal(veri.size, 0);
  const bozuk = tahtaDeposu({ localStorage: { getItem() { throw new Error("x"); }, setItem() { throw new Error("x"); }, removeItem() { throw new Error("x"); } } });
  assert.deepEqual({ ...bozuk.oku() }, {});
  bozuk.yaz({}); bozuk.sil();
  assert.equal(TAHTA_ARA, 12);
});

test("a move merges into the saved record", () => {
  const eski = { a: { fx: 0.1, fy: 0.1 }, gone: { fx: 0.9, fy: 0.9 } };
  const yerler = new Map([["a", { x: 700, y: 300 }], ["b", { x: 100, y: 60 }], ["c", { x: 500, y: 120 }]]);
  const r = kaydiBirlestir(eski, yerler, "c", 1000, 600);
  assert.deepEqual(r.a, { fx: 0.1, fy: 0.1 }); // untouched and already saved: keeps its home
  assert.deepEqual(r.b, { fx: 0.1, fy: 0.1 }); // unsaved: its current spot
  assert.deepEqual(r.c, { fx: 0.5, fy: 0.2 }); // moved
  assert.deepEqual(r.gone, { fx: 0.9, fy: 0.9 }); // absent project survives
  const m = kaydiBirlestir(eski, yerler, "a", 1000, 600);
  assert.deepEqual(m.a, { fx: 0.7, fy: 0.5 });
});

test("the merged record stays under the cap and keeps the moved unit", () => {
  const eski = {};
  for (let i = 0; i < 50; i++) eski["x" + i] = { fx: 0.5, fy: 0.5 };
  const r = kaydiBirlestir(eski, new Map([["n", { x: 10, y: 10 }]]), "n", 1000, 600);
  assert.equal(Object.keys(r).length, 50);
  assert.ok(r.n);
  assert.ok(!("x0" in r));
});
