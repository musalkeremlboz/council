// What waits for the owner: a radar. Every waiting task is an echo; the beam lights it as it passes. Choosing one in the list
// locks onto it, "bitti" takes it down. An empty screen is the reward.
import { KANAL } from "../sohbet.js";
import { RAMPA, TAU, dokular, dugme, el, goster, karma, kutu, sinirla, tohum, tuval, yakla } from "./sahne-kit.js";

const YESIL = 152;

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne bekle"), liste = el("div", "liste"), bosluk = el("div", "ekran"), ad = kutu("yeni iş"), ekle = dugme("dar", "ekle"), geri = dugme("dar cip", "geri al");
  kok.style.setProperty("--ton", YESIL);
  let d = null, aci = 0, kilit = "", kx = 0, ky = 0, boyutTam = 0;
  const eko = new Map();
  const yaz = async () => { const n = ad.value.trim(); if (!n) return soyle("Önce işin adını yaz.", true); if (await k.vur(() => bas(ekle, "add", { name: n }), { yer: { x: merkez().x, y: merkez().y }, h: YESIL, oldu: () => k.dalga(merkez().x, merkez().y, { h: YESIL, basik: 1, guc: 0.6 }) })) ad.value = ""; };
  ekle.addEventListener("click", yaz);
  ad.addEventListener("keydown", (e) => { if (e.key === "Enter") yaz(); });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { yer: merkez(), h: YESIL }));
  kok.append(bosluk, el("div", "yanliste", liste, el("div", "dizi", ad, ekle, geri)));

  const merkez = () => { const x = bosluk.offsetLeft + bosluk.offsetWidth / 2, y = bosluk.offsetTop + bosluk.offsetHeight / 2; return { x, y, r: Math.min(bosluk.offsetWidth, bosluk.offsetHeight) / 2 - 4 }; };
  const konum = (e, m) => ({ x: m.x + Math.cos(e.a) * m.r * e.r, y: m.y + Math.sin(e.a) * m.r * e.r });

  function bitir(id, b) {
    const e = eko.get(id), p = konum(e, merkez());
    kilit = id;
    return k.vur(() => bas(b, "done", { task: id }), { yer: p, h: 28, bekle: 520, oldu: () => {
      const q = konum(e, merkez());
      k.patlat(q.x, q.y, { kac: 70, guc: 0.8, h: 28, sap: -110 });
      k.dalga(q.x, q.y, { h: 40, guc: 0.9, basik: 1 });
      k.sars(9);
      eko.delete(id); kilit = "";
    } });
  }

  const k = tuval(kok, {
    hucre: 8.2, fps: 30,
    hareketli: () => kilit && boyutTam < 0.97,
    adim(dt) {
      aci = (aci + dt * 1.15) % TAU;
      const m = merkez();
      for (const e of eko.values()) {
        const fark = (aci - e.a + TAU * 2) % TAU;
        if (fark < dt * 1.4 + 0.02) e.parlak = 1;
        e.parlak = Math.max(e.id === kilit ? 0.95 : 0.24, e.parlak * Math.exp(-0.55 * dt));
        e.dogus = Math.min(1, e.dogus + dt * 1.6);
      }
      const e = eko.get(kilit), h = e ? konum(e, m) : m;
      kx = yakla(kx, h.x, 9, dt); ky = yakla(ky, h.y, 9, dt); boyutTam = yakla(boyutTam, e ? 1 : 0, 7, dt);
      if (k.sarj?.x) k.topla(k.sarj.x, k.sarj.y, dt, { h: k.sarj.h, r: 46 });
    },
    ciz() {
      if (!d) return;
      const { x: mx, y: my, r } = merkez(), S = k.saat;
      for (let j = Math.floor((my - r) / k.hh); j <= (my + r) / k.hh; j++) for (let i = Math.floor((mx - r) / k.hw); i <= (mx + r) / k.hw; i++) {
        const x = (i + 0.5) * k.hw - mx, y = (j + 0.5) * k.hh - my, q = Math.hypot(x, y) / r;
        if (q > 1.02) continue;
        const fark = (aci - Math.atan2(y, x) + TAU * 2) % TAU, iz = Math.pow(sinirla(1 - fark / 2.1), 2.2), n = dokular(x * 0.05 + 40, y * 0.07 + 40, 2);
        const halka = Math.abs(q - 1) < 0.03 || Math.abs(q - 0.66) < 0.02 || Math.abs(q - 0.33) < 0.024, eksen = Math.abs(x) < k.hw * 0.6 || Math.abs(y) < k.hh * 0.6;
        const v = iz * (0.55 + n * 0.55) + (halka ? 0.3 : eksen ? 0.17 : 0);
        if (v > 0.1) k.nokta(i, j, halka && iz < 0.3 ? "·" : RAMPA[sinirla(Math.round(v * 8), 1, 8)], k.renk(YESIL, 0.12 + v * 0.75, 60));
      }
      for (const e of eko.values()) {
        const p = konum(e, { x: mx, y: my, r }), v = e.parlak * e.dogus, h = e.gun !== null && e.gun <= 7 ? 28 : YESIL, tit = k.sarj && e.id === kilit ? Math.sin(S * 60) * 2.5 : 0;
        for (const [a, b, c] of [[0, 0, "@"], [-1, 0, "("], [1, 0, ")"]]) k.koy(c, p.x + a * k.hw + tit, p.y + b * k.hh, k.renk(h, c === "@" ? 0.35 + v * 0.65 : v * 0.8, 85));
        if (e.parlak > 0.85 && e.id !== kilit) for (let i = 0; i < 8; i++) { const q = i / 8 * TAU, u = (1.15 - e.parlak) * 90 + 10; k.koy(".", p.x + Math.cos(q) * u, p.y + Math.sin(q) * u, k.renk(h, 0.4)); }
      }
      if (boyutTam > 0.05) {   // the lock
        const u = 17 + (1 - boyutTam) * 60 + Math.sin(S * 5) * 1.5;
        for (const [a, b, c] of [[-1, -1, "┌"], [1, -1, "┐"], [-1, 1, "└"], [1, 1, "┘"]]) k.koy(c, kx + a * u, ky + b * u * 0.8, k.renk(28, boyutTam, 90));
        k.cizgi(mx, my, kx, ky, k.renk(28, 0.3 * boyutTam, 60), "·");
      }
      if (!d.tasks.length) { k.sil(mx - 32, my - 9, 64, 16); k.yaz("TEMİZ", mx, my, 14, k.renk(YESIL, 1), "center"); }
      else k.rakam(d.tasks.length, bosluk.offsetLeft + 3, bosluk.offsetTop + 3, k.renk(YESIL, 0.95, 50));
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    geri.hidden = !d.undo;
    const var_ = new Set(d.tasks.map((t) => t.id));
    for (const id of [...eko.keys()]) if (!var_.has(id)) eko.delete(id);
    d.tasks.forEach((t, i) => {
      const s = tohum(t.id), e = eko.get(t.id) || { id: t.id, a: (i * 2.399 + karma(s | 0, 1) * 0.5) % TAU, r: 0.34 + 0.56 * karma(s | 0, i, 7), parlak: 1, dogus: 0 };
      e.gun = t.days;
      eko.set(t.id, e);
    });
    const sorBtn = (t) => { const e = dugme("cip", "Ajana sor", `${t.name}: ajana sor`); e.addEventListener("click", () => { try { new BroadcastChannel(KANAL).postMessage(t.id); } catch { /* its panel has the same list */ } }); return e; };
    liste.replaceChildren(...d.tasks.map((t) => {
      const sec = dugme("yalin is", el("div", "ink tek", t.name), t.name + (t.next ? `: ${t.next}` : "")), b = dugme("cip dar", "bitti", `${t.name} bitti`), satir = el("div", `satir${kilit === t.id ? " acik" : ""}`, sec, b);
      if (d.edit?.some((x) => x.id === t.id)) satir.append(el("div", "satirek", ...[["tomorrow", "Yarın"], ["weekend", "Hafta sonu"]].map(([to, ad_]) => { const e = dugme("cip", ad_, `${t.name}: ${ad_.toLocaleLowerCase("tr")} hatırlat`); e.addEventListener("click", () => bas(e, "later", { task: t.id, to })); return e; }), sorBtn(t)));
      sec.append(el("div", "soz tek kucukyazi", t.next || t.area || ""));
      sec.title = [t.area, t.next].filter(Boolean).join(", ");
      sec.addEventListener("click", () => { kilit = kilit === t.id ? "" : t.id; liste.querySelectorAll(".satir").forEach((x) => x.classList.toggle("acik", x === satir && Boolean(kilit))); requestAnimationFrame(() => goster(liste, satir)); soyle(kilit ? [t.area, t.next, t.days === null || t.days === undefined ? "" : `${t.days} gün`].filter(Boolean).join(", ") : ""); k.calis(); });
      b.addEventListener("click", () => bitir(t.id, b));
      return satir;
    }));
    if (!d.tasks.length) liste.append(el("div", "soz", "Seni bekleyen iş yok."));
  });
  return { kok, ver };
}
