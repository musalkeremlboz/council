// What waits for the owner: a rack of candles under a rose window. Every waiting task is a flame; the nearer its day, the
// higher it burns. Choosing one in the list makes its candle glow, "Bitti" puts it out. When none is left it is morning.
import { TAU, dugme, el, karma, kutu, yakla } from "./sahne-kit.js";
import { PAL, bay, mum, oda, piksel, rampa, sayac } from "./piksel.js";
import { KANAL } from "../sohbet.js";

const CAM = [rampa(212, 62), rampa(276, 50)];

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne bekle"), liste = el("div", "liste"), ekran = el("div", "ekran"), ad = kutu("Yeni iş"), ekle = dugme("dar", "Ekle");
  kok.style.setProperty("--ton", 38);
  let d = null, kilit = "", sabah = 0;
  const duman = [], sayi = sayac();
  const eko = new Map();
  const yaz = async () => { const n = ad.value.trim(); if (!n) return soyle("Önce işin adını yaz.", true); if (await k.vur(() => bas(ekle, "add", { name: n }), { oldu: () => k.sars(2) })) ad.value = ""; };
  ekle.addEventListener("click", yaz);
  ad.addEventListener("keydown", (e) => { if (e.key === "Enter") yaz(); });
  kok.append(ekran, sayi.kutu, el("div", "yanliste", liste, el("div", "dizi", ad, ekle)));

  function bitir(id, b) {
    const e = eko.get(id); kilit = id;
    return k.vur(() => bas(b, "done", { task: id }), { bekle: 520, oldu: () => {
      const m = yuva(e.n), y = m.y - 14; for (let i = 0; i < 16; i++) duman.push({ x: m.x, y: y - i * 0.6, t: -i * 0.05, s: i });
      k.patlat(m.x, y, { kac: 26, guc: 0.3, r: PAL.sicak, yukari: 14 }); k.sars(3); eko.delete(id); kilit = "";
    } });
  }

  /** Where the n-th candle stands: tiers of brass, the nearest first, filled from the middle out. */
  const yuva = (n) => { const s = Math.max(3, Math.floor((k.W - 26) / 13)), kat = Math.floor(n / s), i = n % s, sag = i % 2 ? -1 : 1, x = k.W / 2 + sag * Math.ceil(i / 2) * 13; return { x: Math.round(x), y: Math.round(k.H - 15 - kat * 19), kat }; };
  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 14,
    hareketli: () => Boolean(kilit),
    dur() { sabah = d && !d.tasks.length ? 1 : 0; for (const e of eko.values()) e.dogus = 1; },
    adim(dt) {
      sabah = yakla(sabah, d && !d.tasks.length ? 1 : 0, 0.9, dt);
      for (const e of eko.values()) { e.dogus = Math.min(1, e.dogus + dt * 1.6); e.parlak = yakla(e.parlak, e.id === kilit ? 1 : 0, 6, dt); }
      for (let i = duman.length - 1; i >= 0; i--) { const s = duman[i]; s.t += dt; s.y -= 9 * dt; s.x += Math.sin(s.t * 3 + s.s) * 6 * dt; if (s.t > 2.6) duman.splice(i, 1); }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, q = Math.floor(t * 6) % 3, yer = H - 9, L = [...eko.values()].sort((a, b) => b.n - a.n), cx = W / 2, R = Math.min(W * 0.33, H * 0.25), cy = R + 5, im = L.map((e) => e.n).join(), acik = k.acik(), isik = 0.34 + 0.66 * sabah;
      k.arka(`oda ${q} ${im} ${Math.round(sabah * 6)}`, (a) => oda(a, yer, L.map((e) => { const y = yuva(e.n); return [y.x, y.y - 16, 0.5 + q * 0.05, 230]; }), (acik ? 0.75 : 0.36) + sabah * 0.5, (x, y) => { const u = Math.hypot(x - cx, y - cy); return u < R + 4 && u >= R ? 0.75 + (x < cx ? 0.12 : -0.12) : undefined; }));
      for (let y = Math.floor(cy - R); y <= cy + R; y++) for (let x = Math.floor(cx - R); x <= cx + R; x++) {   // the rose window
        const dx = x + 0.5 - cx, dy = y + 0.5 - cy, u = Math.hypot(dx, dy) / R; if (u > 1) continue;
        const a = (Math.atan2(dy, dx) / TAU + 1.0417) % 1, d1 = a * 12 % 1, i = Math.floor(a * 12), kurs = Math.abs(u - 0.34) < 0.045 || Math.abs(u - 0.72) < 0.04 || u > 0.96 || (u > 0.34 && Math.abs(d1 - 0.5) > 0.5 - 0.055 / u) || (u > 0.72 && Math.abs(Math.hypot((d1 - 0.5) * u * 0.52, u - 0.84) - 0.1) < 0.014);
        if (kurs) { p.t(x, y, PAL.tas, 0.34 - dx / R * 0.1); continue; }
        const r = u < 0.34 ? PAL.altin : u < 0.72 ? [PAL.kan, CAM[0], CAM[1]][i % 3] : [CAM[1], PAL.kan][i % 2]; p.t(x, y, r, (0.2 + 0.32 * karma(Math.floor(u * 9), i) + 0.3 * (1 - u)) * (0.62 + isik * 0.8) + 0.08 * Math.sin(t * 0.8 + i));
      }
      if (sabah > 0.05) for (let y = Math.floor(cy); y < H; y++) for (let x = 0; x < W; x++) { const u = (x - cx) - (y - cy) * 0.35, w = R * 0.7 + (y - cy) * 0.22; if (Math.abs(u) < w && Math.sin(u * 0.33) > -0.2 && bay(x, y) < 0.34 * sabah * (1 - (y - cy) / H * 0.5)) p.t(x, y, PAL.safak, 0.66 + 0.3 * (1 - y / H)); }
      const kat = L.length ? Math.max(...L.map((e) => yuva(e.n).kat)) : 0, yarim = Math.floor((W - 18) / 2);
      for (let i = kat; i >= 0; i--) {
        const y0 = H - 15 - i * 19;
        for (let x = -yarim; x <= yarim; x++) { p.t(cx + x, y0 + 1, PAL.altin, 0.75 - Math.abs(x) / yarim * 0.25); p.t(cx + x, y0 + 2, PAL.altin, 0.36); if ((x + 700) % 13 === 5) p.t(cx + x, y0 + 3, PAL.altin, 0.5); }
        for (const s of [-1, 1]) for (let y = y0 + 3; y < H - 4; y++) p.t(cx + s * (yarim - 3), y, PAL.altin, 0.42);
        for (const e of L) {
          const m = yuva(e.n); if (m.kat !== i) continue;
          const boy = 7 + Math.round(karma(e.n, 5) * 5), acil = e.gun !== null && e.gun !== undefined && e.gun <= 7, al = (acil ? 9 : 6.5) * e.dogus * (k.sarj && e.id === kilit ? 0.5 + 0.4 * Math.sin(k.sarj.t * 40) : 1) + e.parlak * 2.5;
          if (e.parlak > 0.03) for (let y = -13; y <= 13; y++) for (let x = -13; x <= 13; x++) { const u = Math.hypot(x, y) / 13; if (u < 1 && bay(m.x + x, m.y + y) < (1 - u) * 0.75 * e.parlak) p.t(m.x + x, m.y - boy - 4 + y, PAL.sicak, 0.45 + 0.5 * (1 - u)); }
          mum(p, m.x, m.y - boy, m.y + 1, t, e.n, al > 1, Math.max(2, al)); if (acil) for (let y = 0; y < boy; y += 3) p.t(m.x + 2, m.y - y, PAL.kan, 0.5);
        }
      }
      for (const s of duman) p.t(s.x, s.y, PAL.duman, 0.9 - s.t * 0.28);
      sayi.yaz(d.tasks.length || "", d.tasks.length ? "" : "");
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    const var_ = new Set(d.tasks.map((t) => t.id));
    for (const id of [...eko.keys()]) if (!var_.has(id)) eko.delete(id);
    d.tasks.forEach((t) => {
      let e = eko.get(t.id); if (!e) { const dolu = new Set([...eko.values()].map((x) => x.n)); let n = 0; while (dolu.has(n)) n++; e = { id: t.id, n, parlak: 0, dogus: 0 }; }   // the first free place on the rack
      e.gun = t.days;
      eko.set(t.id, e);
    });
    liste.replaceChildren(...d.tasks.map((t) => {
      const sec = dugme("yalin is", el("div", "ink tek", t.name), t.name + (t.next ? `: ${t.next}` : "")), b = dugme("cip dar", "Bitti", `${t.name} bitti`), satir = el("div", `satir${kilit === t.id ? " acik" : ""}`, sec, b);
      if (d.edit?.some((x) => x.id === t.id)) {
        const sor = dugme("cip", "Ajana sor", `${t.name}: ajana sor`);
        sor.addEventListener("click", () => { try { new BroadcastChannel(KANAL).postMessage(t.id); } catch { /* its panel has the same list */ } });
        satir.append(el("div", "satirek", ...[["tomorrow", "Yarın"], ["weekend", "Hafta sonu"]].map(([to, ne]) => { const e = dugme("cip", ne, `${t.name}: ${ne.toLocaleLowerCase("tr")} hatırlat`); e.addEventListener("click", () => bas(e, "later", { task: t.id, to })); return e; }), sor));
      }
      sec.append(el("div", "soz tek kucukyazi", t.next || t.area || ""));
      sec.title = [t.area, t.next].filter(Boolean).join(", ");
      sec.addEventListener("click", () => { kilit = kilit === t.id ? "" : t.id; liste.querySelectorAll(".satir").forEach((x) => x.classList.toggle("acik", x === satir && kilit)); soyle(kilit ? [t.area, t.next, t.days === null || t.days === undefined ? "" : `${t.days} gün`].filter(Boolean).join(", ") : ""); k.calis(); });
      b.addEventListener("click", () => bitir(t.id, b));
      return satir;
    }));
    if (!d.tasks.length) liste.append(el("div", "soz", "Seni bekleyen iş yok"));
  });
  return { kok, ver };
}
