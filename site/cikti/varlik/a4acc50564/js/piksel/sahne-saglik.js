// Health: a heart that beats in a golden shrine, a small fire on it. What is measured is written beside it as a line; the
// numbers get no goal, praise or blame.
import { dugme, el, gunAy, gurultu, kutu, sayiOku, yakla, yanDugme, yazmaSatiri } from "./sahne-kit.js";
import { PAL, alev, kemer, mum, oda, piksel, sayac, ustu } from "./piksel.js";


const yaz1 = (v) => v.toFixed(1).replace(".", ",");
const TAU_ = Math.PI * 2;

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), alt = el("div", "soz tek kucukyazi"), kilo = kutu("Kilo", "decimal"), yaz = dugme("dar", "Yaz"), giris = el("div", "dizi", kilo, yaz);
  kok.style.setProperty("--ton", 350);
  alt.style.textAlign = "center";
  const olcu = sayac(); olcu.kutu.classList.add("sagda");
  // results of a laboratory: each beside the one before it
  const liste = el("div", "plist tahliller"), neyi = kutu("Tahlil"), kac = kutu("Sonuç", "decimal"), birim = kutu("Birim"), ondalik = (v) => String(v).replace(".", ",");
  const tahlil = yazmaSatiri([neyi, kac, birim], "Yaz", (b) => { const v = sayiOku(kac.value), ne = neyi.value.trim(); return !ne ? soyle("Tahlilin adını yaz.", true) : v === null ? soyle("Sonucu 12,5 gibi yaz.", true) : bas(b, "lab", { name: ne, value: v, ...(birim.value.trim() ? { unit: birim.value.trim() } : {}) }); });
  let tahlilde = false;
  const yan = yanDugme("Tahliller", (v) => { tahlilde = v; goster_(); });
  function goster_() { liste.hidden = tahlil.hidden = !tahlilde; giris.hidden = olcu.kutu.hidden = tahlilde; alt.hidden = tahlilde || !alt.textContent; kok.classList.toggle("tahlilde", tahlilde); }
  liste.hidden = tahlil.hidden = true; neyi.maxLength = 40; birim.maxLength = 12; tahlil.classList.add("tahlilyaz");
  kok.append(olcu.kutu, alt, liste, giris, tahlil);
  let d = null, nabiz = 0, sayi = 0, heyecan = 0;
  const kaydet = async () => {
    const n = Number(kilo.value.trim().replace(",", "."));
    if (!(n >= 20 && n <= 400)) return soyle("Kiloyu 82,4 gibi yaz.", true);
    if (await k.vur(() => bas(yaz, "weight", { value: Math.round(n * 10) / 10 }), { oldu: () => { const m = yer(); heyecan = 1; nabiz = 0; k.dalga(m.x, m.y, { guc: 0.9, basik: 1 }); k.patlat(m.x, m.y, { kac: 60, guc: 0.6, r: PAL.altin }); k.sars(5); } })) kilo.value = "";
  };
  yaz.addEventListener("click", kaydet);
  kilo.addEventListener("keydown", (e) => { if (e.key === "Enter") kaydet(); });
  const yer = () => ({ x: Math.round(k.W * 0.31), y: Math.round(k.H * 0.47), r: Math.min(k.W * 0.16, k.H * 0.25) });
  const vurus = (t) => { t %= 1; return Math.exp(-Math.pow((t - 0.12) / 0.055, 2)) + 0.6 * Math.exp(-Math.pow((t - 0.34) / 0.07, 2)); };

  const k = piksel(kok, {
    yer: ustu(kok, alt, giris), fps: 15,
    hareketli: () => heyecan > 0.1,
    dur() { sayi = d?.weight.at(-1)?.value || 0; },
    tikla(x) { if (x < k.W * 0.6) { nabiz = 0.02; heyecan = 0.7; const m = yer(); k.dalga(m.x, m.y, { r: PAL.kan, guc: 0.5, basik: 1 }); } },
    adim(dt) { heyecan = yakla(heyecan, 0, 0.7, dt); nabiz += dt * (1 + heyecan * 0.9 + (k.sarj ? 1.2 : 0)); const v = d?.weight.at(-1)?.value; if (v) sayi = yakla(sayi || v, v, 5, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, m = yer(), q = Math.floor(t * 6) % 3, b = vurus(nabiz), R = m.r * (1 + b * 0.075), yerY = Math.round(H * 0.86), M = [[m.x - m.r - 9, yerY - 17], [m.x - m.r - 18, yerY - 9], [m.x + m.r + 9, yerY - 12]].map(([x, y]) => [Math.round(x), Math.round(y)]).filter((c) => c[0] > 4);
      k.arka(`nis ${q}`, (a) => oda(a, yerY, M.map((c) => [c[0], c[1] - 5, 0.5 + q * 0.05, 240]).concat([[m.x, m.y - m.r, 0.45, 500]]), k.acik() ? 0.76 : 0.4, (x, y) => { const dx = x - m.x, hw = m.r + 7; return y >= yerY ? (y - yerY < 2 ? 0.85 : undefined) : kemer(dx, y, H * 0.42, hw) ? 0.14 + 0.08 * gurultu(x * 0.2, y * 0.2) : kemer(dx, y, H * 0.42, hw + 3) ? 0.7 - (dx > 0 ? 0.16 : 0) : undefined; }));
      for (let i = 0; i < 28; i++) { const a = i / 28 * TAU_ + t * 0.05, u0 = m.r * 1.12, u1 = m.r * (i % 2 ? 1.36 : 1.62) * (1 + b * 0.05); for (let u = u0; u < u1; u++) p.t(m.x + Math.cos(a) * u, m.y - m.r * 0.06 + Math.sin(a) * u, PAL.altin, 0.85 - (u - u0) / (u1 - u0) * 0.5 - (Math.cos(a) > 0 ? 0.12 : 0)); }   // the rays
      // the heart: a height over the plane, lit from the upper left
      const yuk = (x, y) => { const s = x * x + y * y - 1; return Math.max(0, -(s * s * s - x * x * y * y * y)); };   // y up
      for (let j = Math.floor(-R * 1.3); j <= R * 1.25; j++) for (let i = Math.floor(-R * 1.25); i <= R * 1.25; i++) {
        const x = i / R * 1.02, y = -j / R * 1.02 + 0.12, h = yuk(x, y); if (h <= 0) continue;
        const z = Math.pow(h, 0.3), e = 0.05, gx = (Math.pow(yuk(x + e, y), 0.3) - Math.pow(yuk(x - e, y), 0.3)) / (2 * e), gy = (Math.pow(yuk(x, y + e), 0.3) - Math.pow(yuk(x, y - e), 0.3)) / (2 * e), L = Math.hypot(gx, gy, 1.1);
        let v = 0.14 + 0.72 * Math.max(0, (gx * 0.5 - gy * 0.55 + 0.72) / L) + b * 0.08; const damar = Math.abs(gurultu(x * 2.6 + 3, y * 2.2 + x) - 0.5); if (damar < 0.035 && z > 0.5) v += 0.16; if (Math.hypot(x + 0.42, y - 0.52) < 0.13) v = 0.98;
        p.t(m.x + i, m.y + j, PAL.kan, v);
      }
      const ty = m.y - R * 0.86; for (let i = -5; i <= 5; i++) for (let j = 0; j < 4; j++) p.t(m.x + i * R / 26, ty - j + 1, PAL.altin, 0.85 - j * 0.12 - i * 0.04 - (i % 2 && j > 2 ? 0.6 : 0)); alev(p, m.x, ty - 3, Math.max(6, R * 0.44) * (1 + b * 0.2), t, 4);
      for (const c of M) mum(p, c[0], c[1], yerY, t, c[0], true, 6);
      // the pulse along the foot of the wall, and what was weighed
      const nx = Math.floor((nabiz % 3) / 3 * W); for (let x = 0; x < W; x++) { const s = ((x / W * 3) % 1), y = H - 4 - (vurus(s) - 0.35 * Math.exp(-(((s - 0.2) / 0.03) ** 2))) * 7, u = (nx - x + W) % W; if (u < W * 0.72) { p.t(x, y, PAL.kan, 0.86 - u / W * 0.8); p.t(x, y + 1, PAL.kan, 0.4 - u / W * 0.4); } }
      const son = d.weight.at(-1), X = m.x + m.r + 26;
      if (d.weight.length > 1 && W - X > 30) { const w = d.weight.slice(-24), a = Math.min(...w.map((q) => q.value)), c = Math.max(...w.map((q) => q.value)), en = W - X - 14, y0 = H * 0.52, boy = H * 0.24, N = w.map((q, i) => [X + i / (w.length - 1) * en, y0 + (c > a ? 1 - (q.value - a) / (c - a) : 0.5) * boy]); N.forEach((n, i) => { if (i) p.cizgi(...N[i - 1], ...n, PAL.altin, 0.62); }); N.forEach((n, i) => p.kare(n[0] - 1, n[1] - 1, 3, 3, PAL.altin, i === N.length - 1 ? 0.98 : 0.78)); }
      olcu.yaz(son ? yaz1(sayi) : "", son ? `kg · ${gunAy(son.date)}` : "Henüz ölçüm yok");
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    alt.textContent = d.others.map((o) => `${o.name} ${String(o.value).replace(".", ",")}${o.unit ? ` ${o.unit}` : ""}`).join(" · ") || ""; goster_();
    liste.replaceChildren(...(d.others.length ? d.others.map((x) => el("div", "tahlil", el("div", "pyazi", el("div", "", x.name), el("div", "soz kucukyazi", x.before ? `${gunAy(x.before.date)}: ${ondalik(x.before.value)}` : x.date ? gunAy(x.date) : "")), el("div", "karnesayi", el("b", "", ondalik(x.value)), el("span", "soz kucukyazi", x.unit || "")))) : [el("div", "soz", "Henüz tahlil yok")]));
  });
  return { kok, yan, ver };
}
