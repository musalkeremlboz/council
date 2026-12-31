// Water: the panel is the tank. What was drunk today is its level; a press hangs a drop from the ceiling, its fall lifts the
// surface, tea and coffee bleed into it for a while, fish come as the day fills up and a whale when it is full.
import { KISA_GUN, RAMPA, TAU, ara, dokular, dugme, el, haftaGunu, karma, kutu, say, sinirla, tuval, yakla, yumusak } from "./sahne-kit.js";

const TURLER = { water: ["Su", 204], tea: ["Çay", 22], coffee: ["Kahve", 30] };
const BALINA = [
  ["      .--''''--.      ", "  .-'            '. __", " (  o              `  >", "  '-._______.--.__.-'~ ", "      \\_\\              "],
  [" __      .--''''--.      ", "<  `  .'            '-.  ", " >  `              o   ) ", "  ~'-.__.--._______.-'   ", "              /_/        "]];

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne sulu");
  kok.style.setProperty("--ton", 204);
  let d = null, tur = "water", seviye = 0, seviyeHiz = 0, hedefSeviye = 0, sayi = 0, damla = null, Y = [], V = [];
  const boya = [], kabarcik = [], baliklar = [];

  const geri = dugme("cip dar", "geri al");
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { oldu: () => { dalgalan(k.en / 2, -26, 60); } }));
  const miktarlar = [200, 330, 500].map((ml, i) => { const b = dugme("", `${ml} ml`); b.addEventListener("click", () => ic(d?.amounts?.[i] || ml, b)); return b; });
  const turler = Object.keys(TURLER).map((t) => { const b = dugme("cip", TURLER[t][0]); b.addEventListener("click", () => { tur = t; sec(); }); return [t, b]; });
  const baska = kutu("Kaç ml?", "numeric"), ekle = dugme("dar", "Ekle"), baskaTus = dugme("dar", "ml", "Başka miktar"), vazgec = dugme("cip dar", "×", "Vazgeç");
  const cevir = (v) => { for (const b of [...miktarlar, baskaTus]) b.hidden = v; alt2.hidden = !v; if (v) baska.focus({ preventScroll: true }); };
  const elle = () => (/^\s*\d{1,4}\s*$/.test(baska.value) ? ic(Number(baska.value), ekle).then((o) => { if (o) { baska.value = ""; cevir(false); } }) : soyle("Kutuya bir sayı yaz.", true));
  baskaTus.addEventListener("click", () => cevir(true)); vazgec.addEventListener("click", () => cevir(false));
  ekle.addEventListener("click", elle);
  baska.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const ust = el("div", "dizi", ...turler.map((x) => x[1]), geri), alt1 = el("div", "dizi sudipi", ...miktarlar, baskaTus), alt2 = el("div", "dizi sudipi", baska, ekle, vazgec);
  for (const e of [...miktarlar, ...turler.map((x) => x[1]), baska, ekle, baskaTus, vazgec, geri]) e.dataset.delik = 1;
  alt2.hidden = true;
  kok.append(ust, alt1, alt2);
  const sec = () => turler.forEach(([t, b]) => { b.classList.toggle("secili", t === tur); b.setAttribute("aria-pressed", String(t === tur)); });
  sec();

  const yuzey = (x) => k.boy * (1 - ara(0.035, 0.8, seviye)) + (Y[sinirla(Math.round(x / k.hw), 0, Y.length - 1)] || 0);
  function dalgalan(x, guc, en = 26) { for (let i = 0; i < V.length; i++) { const u = (i * k.hw - x) / en; V[i] += guc * Math.exp(-u * u) * 7; } }

  function ic(ml, b) {
    const r = b.getBoundingClientRect(), q = kok.getBoundingClientRect(), x = sinirla(r.x - q.x + r.width / 2, 60, k.en - 60), [, h] = TURLER[tur];
    damla = { x, y: 16, vy: 0, r: 0, tam: 7 + Math.sqrt(ml) * 0.42, h, t: 0, dusuyor: false, tur };
    return k.vur(() => bas(b, "add", { ml, kind: tur }), { h, oldu: () => { damla.dusuyor = true; } }).then((o) => { if (!o) damla = null; return o; });
  }

  function vur() {   // the drop meets the surface
    const y = yuzey(damla.x), guc = damla.tam;
    dalgalan(damla.x, guc * 2.2, 20 + guc);
    k.patlat(damla.x, y, { kac: 26 + guc * 2, guc: 0.35 + guc * 0.012, h: damla.h === 204 ? 200 : damla.h, sap: 10, harf: "°o.*'", ag: 520, yukari: 120 + guc * 5 });
    k.sars(3 + guc * 0.3);
    if (damla.tur !== "water") boya.push({ x: damla.x, y: y + 12, h: damla.h, t: 0, r: guc });
    for (let i = 0; i < 9; i++) kabarcik.push({ x: damla.x + (Math.random() - 0.5) * 30, y: y + 20 + Math.random() * 60, f: Math.random() * TAU, hiz: 26 + Math.random() * 30, g: "oO°"[i % 3] });
    hedefSeviye = d.goal ? Math.min(1.08, d.total / d.goal) : 0.4;
    damla = null;
  }

  const k = tuval(kok, {
    hucre: 7.4,
    hareketli: () => damla || boya.length || Math.abs(seviyeHiz) > 0.002 || V.some((v) => Math.abs(v) > 6),
    olc() { if (Y.length !== k.W) { Y = new Array(k.W).fill(0); V = new Array(k.W).fill(0); } },
    dur() { seviye = hedefSeviye = d?.goal ? Math.min(1.08, d.total / d.goal) : 0; sayi = d?.total || 0; damla = null; Y.fill(0); V.fill(0); },
    adim(dt) {
      if (!d) return;
      seviyeHiz += ((hedefSeviye - seviye) * 34 - seviyeHiz * 6.5) * dt;   // it rises too far and settles
      seviye += seviyeHiz * dt;
      sayi = Math.abs(d.total - sayi) < 1 ? d.total : damla ? sayi : yakla(sayi, d.total, 5, dt);
      for (let n = 0; n < 2; n++) {
        const s = dt / 2;
        for (let i = 0; i < Y.length; i++) V[i] += ((Y[i - 1] ?? Y[i]) + (Y[i + 1] ?? Y[i]) - 2 * Y[i]) * 900 * s - Y[i] * 26 * s;
        for (let i = 0; i < Y.length; i++) { V[i] *= Math.exp(-1.5 * s); Y[i] = sinirla(Y[i] + V[i] * s, -60, 60); }
      }
      if (k.imlec.var && Math.abs(k.imlec.y - yuzey(k.imlec.x)) < 26) dalgalan(k.imlec.x, 0.5, 14);
      if (damla) {
        damla.t += dt;
        if (damla.dusuyor) { damla.vy += 1500 * dt; damla.y += damla.vy * dt; if (damla.y + damla.tam * 0.4 >= yuzey(damla.x)) vur(); }
        else damla.r = damla.tam * yumusak(damla.t / 0.45) * (1 + Math.sin(damla.t * 26) * 0.05);
      }
      for (let i = boya.length - 1; i >= 0; i--) { const b = boya[i]; b.t += dt; b.y += 9 * dt; b.r += 26 * dt * Math.exp(-b.t * 0.5); if (b.t > 5) boya.splice(i, 1); }
      if (Math.random() < dt * (0.5 + seviye * 2.4)) kabarcik.push({ x: Math.random() * k.en, y: k.boy + 4, f: Math.random() * TAU, hiz: 14 + Math.random() * 26, g: ".°o"[Math.floor(Math.random() * 3)] });
      for (let i = kabarcik.length - 1; i >= 0; i--) {
        const b = kabarcik[i];
        b.y -= b.hiz * dt; b.f += dt * 3;
        if (b.y < yuzey(b.x) + 4) { dalgalan(b.x, 0.7, 7); kabarcik.splice(i, 1); }
      }
      const kac = Math.min(5, Math.floor(seviye * 5 + 0.05));
      while (baliklar.length < kac) baliklar.push({ x: Math.random() * k.en, d: 0.2 + 0.6 * karma(baliklar.length, 4), yon: Math.random() < 0.5 ? 1 : -1, hiz: 12 + Math.random() * 14, s: ["><>", "><((°>", ">°)>", "><>", "><(('>"][baliklar.length % 5] });
      baliklar.length = Math.min(baliklar.length, kac);
      for (const b of baliklar) { b.x += b.yon * b.hiz * dt; if (b.x > k.en + 50) b.yon = -1; if (b.x < -50) b.yon = 1; }
    },
    ciz() {
      if (!d) return;
      const S = k.saat;
      const hedefY = Math.floor(k.boy * 0.2 / k.hh);
      for (let i = 0; i < k.W; i += 2) k.nokta(i, hedefY, "-", k.renk(204, 0.2, 30));   // the day's goal
      for (let i = 0; i < k.W; i++) {
        const x = (i + 0.5) * k.hw, ys = yuzey(x) + Math.sin(x * 0.035 + S * 1.3) * 2.4 + Math.sin(x * 0.021 - S * 0.9) * 2;
        for (let j = Math.max(0, Math.floor(ys / k.hh)); j < k.H; j++) {
          const y = (j + 0.5) * k.hh, dr = y - ys;
          if (dr < -k.hh * 0.5) continue;
          if (dr < k.hh * 0.5) { k.nokta(i, j, dr < -k.hh * 0.16 ? "_" : dr < k.hh * 0.2 ? "~" : "=", k.renk(194, 1, 85)); continue; }
          // light from above falls in slanting shafts and breaks into a net below the surface
          const n = dokular(x * 0.03 + S * 0.07, y * 0.045 - S * 0.1, S * 0.2), ag = Math.pow(1 - Math.abs(n - 0.5) * 2, 7), derin = sinirla(dr / (k.boy * 0.85));
          const huzme = Math.pow(sinirla(0.5 + 0.5 * Math.sin(x * 0.03 - y * 0.022 + S * 0.25 + Math.sin(x * 0.011) * 3)), 3) * (1 - derin) * 0.4;
          const isik = ag * (1 - derin * 0.6);
          let h = 200 + derin * 34, v = 0.42 - derin * 0.3 + isik * 0.5 + huzme, doy = 72;
          for (const b of boya) {
            const u = Math.hypot(x - b.x, (y - b.y) * 1.3) / (b.r * 2.4 * (0.7 + n * 0.8));
            if (u < 1) { const q = (1 - u) * (1 - b.t / 5); if (q > 0.12) { h = b.h; v = 0.3 + q * 0.6; doy = 74; } }
          }
          k.nokta(i, j, RAMPA[sinirla(Math.round(v * 8.4), 1, 8)], k.renk(h, v, doy));
        }
      }
      for (const b of kabarcik) k.koy(b.g, b.x + Math.sin(b.f) * 4, b.y, k.renk(196, 0.95, 60));
      for (const b of baliklar) {
        const y0 = yuzey(b.x) + 14, y = y0 + (k.boy - y0 - 12) * b.d + Math.sin(S * 1.4 + b.d * 20) * 4;
        k.satir(b.yon > 0 ? b.s : [...b.s].reverse().map((c) => ({ ">": "<", "<": ">", "(": ")", ")": "(" })[c] || c).join(""), b.x, y, k.renk(34 + b.d * 40, 0.9, 80));
      }
      if (d.goal && d.total >= d.goal && !damla) {
        const w = 24 * k.hw, q = (S * 13) % (2 * (k.en + w)), sag = q < k.en + w, x = sag ? q - w : 2 * (k.en + w) - q - w, y = yuzey(x + w / 2) + 6 + Math.sin(S) * 3;
        k.resim(BALINA[sag ? 1 : 0], x, y, k.renk(214, 0.98, 60));
        if (Math.sin(S * 0.9) > 0.7) k.parca({ x: x + (sag ? w * 0.7 : w * 0.35), y: y - 2, vx: (Math.random() - 0.5) * 40, vy: -120, ag: 260, omur: 0.8, sakin: true, boy: 8, g: "'", h: 200 });
      }
      if (damla) {
        const r = damla.r || damla.tam, uz = damla.dusuyor ? 1.5 : 1.15;
        for (let y = -r * 2.1; y <= r; y += k.hh) for (let x = -r; x <= r; x += k.hw) {
          const t = y < 0 ? 1 + y / (r * 2.1) : 1, gen = r * (y < 0 ? Math.pow(t, 1.5) : Math.sqrt(1 - (y / r) ** 2));
          if (Math.abs(x) <= gen) k.koy(x < -gen * 0.25 && y < r * 0.4 ? "@" : "#", damla.x + x, damla.y + (y + r * 1.4) * uz, k.renk(damla.h, x < 0 ? 1 : 0.72, 75));
        }
        if (!damla.dusuyor) for (let i = -3; i <= 3; i++) k.koy("=", damla.x + i * k.hw, 2, k.renk(damla.h, 0.7));
      }
      const tepe = ust.offsetHeight + 12;   // under the drinks
      k.rakam(Math.round(sayi), 6, tepe, k.renk(196, 1, 70), { bos: true });
      const kalan = d.goal ? d.goal - d.total : 0;
      const yazilar = [d.goal ? `/ ${d.goal} ml` : "ml", ...(d.goal ? [kalan > 0 ? `${say(kalan)} ml kaldı` : "Bugünlük tamam"] : [])];
      yazilar.forEach((y, i) => { const Y = tepe + k.hh * (6.4 + i * 2); k.sil(0, Y - k.hh / 2, y.length * 7 + 6, k.hh); k.yaz(y, 5, Y, 11.5, k.renk(204, i ? 1 : 0.85, 40)); });
      // the last seven days, a small glass each, today last
      const hafta = d.week || [], adim = k.en >= 340 ? 5 : 4, x0 = k.en - hafta.length * adim * k.hw - 2, enCok = Math.max(d.goal || 0, ...hafta.map((g) => g.ml), 1);
      if (hafta.length) k.sil(x0 - k.hw, tepe - 2, k.en, 7.6 * k.hh);
      hafta.forEach((g, i) => {
        const dolu = g.ml / enCok * 5, bugun = i === hafta.length - 1, x = x0 + i * adim * k.hw, cizgi = k.renk(204, bugun ? 1 : 0.5, 30);
        for (let j = 0; j < 5; j++) {
          const y = tepe + (4 - j) * k.hh;
          k.koy("|", x, y, cizgi); k.koy("|", x + 3 * k.hw, y, cizgi);
          if (j < dolu) for (let n = 1; n < 3; n++) k.koy(dolu - j < 0.5 ? "_" : "#", x + n * k.hw, y, k.renk(204, bugun ? 1 : 0.65, bugun ? 85 : 55));
        }
        k.satir("'--'", x, tepe + 5 * k.hh, cizgi);
        k.yaz(KISA_GUN[haftaGunu(g.date)], x + 2 * k.hw, tepe + 6.7 * k.hh, 8.5, k.renk(204, bugun ? 1 : 0.7, 30), "center");
      });
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d, once = d;
    d = yeni;
    geri.hidden = !d.undo;
    miktarlar.forEach((b, i) => { if (d.amounts?.[i]) b.textContent = `${d.amounts[i]} ml`; });
    if (!d.kinds.includes(tur)) { tur = d.kinds[0]; sec(); }
    for (const [t, b] of turler) b.hidden = d.kinds.length < 2 || !d.kinds.includes(t);
    kok.setAttribute("aria-label", [`${say(d.total)} ml`, d.goal ? (d.goal > d.total ? `${say(d.goal - d.total)} ml kaldı` : "Bugünlük tamam") : "", ...(d.week || []).map((g) => `${KISA_GUN[haftaGunu(g.date)]} ${say(g.ml)} ml`)].filter(Boolean).join(", "));
    kok.setAttribute("role", "group");
    const s = d.goal ? Math.min(1.08, d.total / d.goal) : sinirla(d.total / 2500);
    if (ilk) { sayi = d.total; hedefSeviye = s; seviye = 0; dalgalan(0, 30, 90); }
    else if (!damla) { hedefSeviye = s; if (once.total !== d.total) dalgalan(k.en / 2, 14, 50); }
  });
  return { kok, ver };
}
