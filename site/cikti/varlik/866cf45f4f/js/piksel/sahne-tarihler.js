// Dates on their way: comets over a sleeping town. How near a comet is says how few days are left; the glass on the tower
// follows the chosen one.
import { ara, dugme, el, gunAy, gunYazi, gurultu, karma, kutu, sinirla, yakla, yazmaSatiri } from "./sahne-kit.js";
import { PAL, bay, bulutSeridi, gokyuzu, piksel, rampa, sayac, ustu } from "./piksel.js";


export function sahne({ bas }) {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), secim = el("div", "dizi"), yazi = el("div", "", ad, alt);
  kok.style.setProperty("--ton", 204);
  yazi.style.textAlign = "center";
  kok.append(yazi, secim);
  let d = null, sec = 0, sayi = 0, titrek = 0;
  const sayac_ = sayac(), bos = el("div", "eserbos", el("div", "", "Yaklaşan tarih yok"));
  kok.prepend(sayac_.kutu, bos);
  // touched again, the chosen date opens what has to be ready until then
  const adimlar = el("div", "plist adimlar"), adb = dugme("yalin adimac", "");
  let acik = false;
  adimlar.hidden = true; ad.replaceChildren(adb);
  kok.insertBefore(adimlar, secim);
  adb.addEventListener("click", () => { acik = !acik; secil(sec); });
  function hazirlik(t) {
    adimlar.hidden = !(acik && t?.steps); sayac_.kutu.classList.toggle("gizli", !adimlar.hidden); kok.classList.toggle("acikadim", !adimlar.hidden); adb.setAttribute("aria-expanded", String(!adimlar.hidden));
    if (adimlar.hidden) return;
    const kay = adimlar.scrollTop, ne = kutu("Hazırlık ekle"), ekle = yazmaSatiri([ne], "Ekle", (b) => (ne.value.trim() ? bas(b, "plan", { item: t.id, text: ne.value.trim() }) : ne.focus()));
    ne.maxLength = 80;
    adimlar.replaceChildren(...t.steps.map((a, i) => {
      const tik = dugme("tik", a.done ? "✓" : "", a.text), sil = dugme("tik", "✕", `${a.text}: sil`);
      tik.setAttribute("aria-pressed", String(Boolean(a.done)));
      tik.addEventListener("click", () => bas(tik, "step", { item: t.id, step: i }));
      sil.addEventListener("click", () => bas(sil, "unplan", { item: t.id, step: i }));
      return el("div", `psatir${a.done ? " bitti" : ""}`, tik, el("div", "pyazi", el("div", "", a.text)), sil);
    }), ekle);
    adimlar.scrollTop = kay;
  }
  const kuyruk = new Map();
  const uzak = (gun) => sinirla(Math.log(1 + Math.max(0, gun)) / Math.log(400));   // 0 here, 1 more than a year away

  function secil(i) {
    if (!d.dates[i]) return hazirlik(null);
    sec = i; titrek = 0.5;
    const t = d.dates[i], c = kuyruk.get(t.id);
    adb.textContent = t.name;
    alt.textContent = [gunAy(t.date), t.area, t.note, t.steps?.length ? `Hazırlık ${t.steps.filter((a) => a.done).length}/${t.steps.length}` : ""].filter(Boolean).join(" · ");
    hazirlik(t);
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    if (c?.x) k.dalga(c.x, c.y, { r: rampa(c.h, 74), guc: 0.3, basik: 1 });
    k.calis();
  }
  const k = piksel(kok, {
    yer: ustu(kok, yazi, secim), fps: 15,
    dur() { sayi = d?.dates[sec]?.days ?? 0; },
    tikla(x, y) { let en = 1e9, i = -1; d.dates.forEach((t, j) => { const c = kuyruk.get(t.id), u = Math.hypot(c.x - x, c.y - y); if (u < en) { en = u; i = j; } }); if (en < 30) secil(i); },
    adim(dt) {
      const t = d?.dates[sec]; if (!t) return;
      sayi = yakla(sayi, Math.abs(t.days), 6, dt); titrek = Math.max(0, titrek - dt);
      const A = k.H * 0.74, L0 = Math.hypot(k.W, A);
      d.dates.forEach((t, i) => {
        const c = kuyruk.get(t.id), u = uzak(t.days), a = -0.3 - 0.62 * ((i * 0.41 + 0.13) % 1), L = L0 * ara(0.36, 0.95, u);
        c.x = yakla(c.x ?? k.W + 40, sinirla(Math.cos(a) * L * 0.98, 20, k.W - 12), 2, dt); c.y = yakla(c.y ?? -20, sinirla(A + 6 + Math.sin(a) * L * 0.82 + Math.sin(k.saat * 0.7 + i), 13, A - 12), 2, dt);
        c.r = yakla(c.r ?? 1, (i === sec ? 5.6 : 2.6) * (1.3 - u * 0.45), 5, dt);
      });
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, G = k.acik() ? PAL.aksam : PAL.gece, yer = Math.round(H * 0.8), c0 = kuyruk.get(d.dates[sec]?.id), bulut = k.sakla("bulut", () => bulutSeridi(W, H, 0.56, 9));
      k.arka("kent", (a) => {
        gokyuzu(a, H, 0, { r: G, bulut, alttan: 0.42 });
        const B = (x, w, h, sivri, v) => { for (let y = yer - h; y < H; y++) for (let i = 0; i < w; i++) a.t(x + i, y, PAL.tas, v + (i === 0 ? 0.16 : 0) + (y === yer - h ? 0.12 : 0) + (karma(x + i, y, 4) - 0.5) * 0.05); if (sivri) for (let y = 0; y < sivri; y++) { const g = w / 2 * (1 - y / sivri); for (let i = -g; i <= g; i++) a.t(x + w / 2 + i, yer - h - y, PAL.tas, v + (i < 0 ? 0.13 : 0.02)); } };
        for (let x = -4, i = 0; x < W; i++) { const w = 6 + Math.floor(karma(i, 1) * 10); B(x, w, H * (0.05 + karma(i, 2) * 0.1), karma(i, 3) > 0.45 ? 3 + karma(i, 4) * 6 : 0, 0.1); x += w; }
        const kx = Math.round(W * 0.62); B(kx, 16, H * 0.2, 0, 0.17); B(kx - 6, 8, H * 0.27, H * 0.15, 0.2); B(kx + 14, 8, H * 0.27, H * 0.15, 0.17); B(kx + 6, 4, H * 0.24, H * 0.17, 0.19);
        for (let y = -3; y <= 3; y++) for (let x = -3; x <= 3; x++) if (Math.hypot(x, y) < 3.3) a.t(kx + 8 + x, yer - H * 0.13 + y, PAL.kan, 0.62 - Math.hypot(x, y) * 0.08);
        for (let x = -4, i = 0; x < W; i++) { const w = 9 + Math.floor(karma(i, 11) * 12); B(x, w, H * karma(i, 12) * 0.07, karma(i, 13) > 0.3 ? 4 + karma(i, 14) * 5 : 0, 0.05); for (let n = 0; n < 2; n++) if (karma(i, n, 15) > 0.45) a.kare(x + 2 + n * 4, yer + 3 + Math.floor(karma(i, n, 16) * Math.max(1, H - yer - 7)), 2, 2, PAL.ates, 0.6 + karma(i, n, 17) * 0.2); x += w; }
      });
      for (let i = 0; i < 26; i++) { const x = Math.floor(karma(i, 21) * W), y = Math.floor(karma(i, 22) * yer * 0.7), v = 0.5 + 0.5 * Math.sin(t * (1 + karma(i, 23) * 2) + i); if (v > 0.35) { p.t(x, y, G, 0.55 + v * 0.45); if (i % 6 === 0 && v > 0.8) for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.t(x + a, y + b, G, 0.7); } }
      d.dates.slice().map((q, i) => [q, i]).sort((a, b) => (a[1] === sec) - (b[1] === sec)).forEach(([q, i]) => {
        const c = kuyruk.get(q.id); if (c?.r === undefined) return;
        const m = rampa(c.h, 74), uz = c.r * (i === sec ? 9.5 : 6.5), yn = [0.84, -0.54], g = i === sec ? 1 : 0.72;
        for (let j = uz; j > 0; j -= 0.8) { const u = j / uz, w = c.r * (0.95 - u * 0.35) * (0.75 + 0.5 * gurultu(j * 0.16 - t * 3.4, i)); for (let e = -w; e <= w; e += 0.8) { const x = c.x + yn[0] * j - yn[1] * e, y = c.y + yn[1] * j + yn[0] * e, v = (1 - u) ** 1.35 * (1 - (Math.abs(e) / w) ** 2 * 0.55); if (bay(Math.floor(x), Math.floor(y)) < v * 1.5) p.t(x, y, m, (0.3 + v * 0.66) * g); } }
        p.top(c.x, c.y, c.r, m, { isik: [-0.6, 0.5, 0.62], amb: 0.42 * g, guc: 0.62, v: (l, nx, ny) => l + (gurultu(nx * 2.4 + i * 7, ny * 2.4) - 0.5) * 0.35 });
        if (i === sec) for (let n = 0; n < 3; n++) { const v = (t * 0.9 + n / 3) % 1; p.t(c.x + yn[0] * v * uz + (karma(n, Math.floor(t * 0.9 + n / 3)) - 0.5) * 12, c.y + yn[1] * v * uz + (karma(n, 5, Math.floor(t * 0.9 + n / 3)) - 0.5) * 12, m, 0.95 - v * 0.5); }
      });
      const tx = Math.round(W * 0.2), ty = yer - Math.round(H * 0.1), a = c0?.x !== undefined ? Math.atan2(c0.y - ty + 6, c0.x - tx) : -0.7;   // the tower and its glass
      p.kare(tx - 7, ty, 14, H - ty, PAL.tas, (i, j) => 0.3 - i * 0.012 + (j % 6 === 0 ? -0.1 : 0) + (karma(i >> 2, j >> 1) - 0.5) * 0.08); for (let i = 0; i < 9; i++) p.cizgi(tx - 1 + Math.cos(a) * i * 1.6, ty - 5 + Math.sin(a) * i * 1.6, tx + Math.cos(a) * (i * 1.6 + 1), ty - 4 + Math.sin(a) * i * 1.6, PAL.altin, 0.75 - i * 0.03, i > 5 ? 3 : 2);
      p.top(tx, ty + 1, 7, PAL.celik, { rx: 8, amb: 0.14, guc: 0.6 }); p.kare(tx - 9, ty, 18, 2, PAL.tas, 0.5); p.kare(tx - 2, ty + 6, 3, 4, PAL.ates, 0.72);
      const q = d.dates[sec]; if (q) sayac_.yaz(titrek ? Math.floor(karma(Math.floor(t * 30), 1) * 10 ** String(Math.abs(q.days)).length) : Math.round(sayi), q.days < 0 ? "gün geçti" : "gün");
      sayac_.kutu.hidden = !q;
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.dates[sec]?.id;
    d = yeni;
    d.dates.forEach((t, i) => { if (!kuyruk.has(t.id)) kuyruk.set(t.id, {}); kuyruk.get(t.id).h = [28, 186, 268, 330, 140][i % 5]; });
    secim.replaceChildren(...d.dates.slice(0, 5).map((t, i) => { const b = dugme("cip", t.days < 0 ? "geçti" : gunYazi(t.days), `${t.name}, ${gunYazi(t.days)}`); b.addEventListener("click", () => { acik = i === sec ? !acik : acik; secil(i); }); return b; }));
    secim.hidden = d.dates.length < 2; yazi.hidden = !d.dates.length; bos.hidden = Boolean(d.dates.length);
    secil(Math.max(0, d.dates.findIndex((t) => t.id === once)));
  });
  return { kok, ver };
}
