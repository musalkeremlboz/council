// Payments on their way: blocks as heavy as their sum, turning in the dark, the next one in front. "Ödendi" breaks it.
import { ara, dugme, el, gunAy, gunYazi, kapat, karma, sinirla, tl, tuval, yakla, yumusak } from "./sahne-kit.js";

export function sahne({ bas }) {
  const kok = el("div", "sahne"), ad = dugme("yalin ink iri tek odemead", ""), alt = el("div", "soz tek kucukyazi"), aylik = dugme("cip", "Her ay"), ek = el("div", "dizi orta", aylik), yazi = el("div", "", ad, alt, ek);
  let acik = false;
  ek.hidden = true; aylik.dataset.delik = 1;
  ad.addEventListener("click", () => { acik = !acik; secil(sec, 0.001); });
  aylik.addEventListener("click", () => { const p = d.pays[sec]; bas(aylik, "repeat", { pay: p.id, on: !p.repeat }); });
  const once = dugme("dar", "‹", "önceki"), sonra = dugme("dar", "›", "sonraki"), tamam = dugme("", "Ödendi"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  yazi.style.textAlign = "center"; yazi.dataset.delik = 0;
  for (const b of [once, sonra, tamam, geri]) b.dataset.delik = 1;
  kok.append(kose, yazi, el("div", "dizi", once, tamam, sonra));
  let d = null, sec = 0, kay = 0, hiz = 0.6, a = 0.5, dogus = 0;

  const agir = (p) => ara(0.5, 1, Math.sqrt(p.amount / Math.max(...d.pays.map((x) => x.amount), 1)));
  const ton = (p) => (p.days <= 0 ? 4 : p.days <= 7 ? 28 : 262);
  function secil(i, yon = 0) {
    sec = sinirla(i, 0, Math.max(0, d.pays.length - 1));
    const p = d.pays[sec];
    if (!yon || Math.abs(yon) === 1) acik = false;
    ek.hidden = !acik || !p; ad.setAttribute("aria-expanded", String(acik)); ad.disabled = !p;
    if (p) { aylik.classList.toggle("secili", Boolean(p.repeat)); aylik.setAttribute("aria-pressed", String(Boolean(p.repeat))); aylik.setAttribute("aria-label", `${p.name}: her ay`); }
    kay = yon * 1; if (!yon) dogus = 0;
    if (p) { ad.textContent = p.name; alt.textContent = [p.days < 0 ? gunYazi(p.days) : p.days < 2 ? gunYazi(p.days) : `${gunYazi(p.days)} sonra`, gunAy(p.date), p.to, p.repeat ? "her ay" : ""].filter(Boolean).join(" · "); kok.style.setProperty("--ton", ton(p)); }
    else { ad.textContent = "Bekleyen ödeme yok"; alt.textContent = ""; kok.style.setProperty("--ton", 150); }
    kapat(once, sec <= 0); kapat(sonra, sec >= d.pays.length - 1); kapat(tamam, !p);
    k.calis();
  }
  once.addEventListener("click", () => secil(sec - 1, -1));
  sonra.addEventListener("click", () => secil(sec + 1, 1));
  tamam.addEventListener("click", () => { const p = d.pays[sec], m = yer(0); k.vur(() => bas(tamam, "paid", { pay: p.id }), { bekle: 700, h: ton(p), oldu: () => { k.patlat(m.x, m.y, { kac: 150, guc: 1.15, h: ton(p), r: 34 * agir(p), harf: "#%=@+/\\", sap: -30, boy: 10 }); k.dalga(m.x, m.y, { h: ton(p), guc: 1.3 }); k.sars(14); } }); });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 262 }));

  /** Where the n-th block from the chosen one stands: a line going away to the right. */
  const yer = (n) => { const alan = yazi.offsetTop, z = 1 / (1 + Math.max(0, n) * 0.62); return { x: n >= 0 ? k.en * (0.42 + 0.62 * (1 - z)) : k.en * (0.42 + n * 0.75), y: alan * (0.67 - 0.3 * (1 - z)), r: Math.min(alan * 0.26, k.en * 0.16) * z, z }; };

  /** A turned cube, cell by cell: the ray meets the face, the face and its edges choose the character. */
  function kup(m, r, donus, egim, h, v, catlak = 0) {
    const cy = Math.cos(donus), sy = Math.sin(donus), cx = Math.cos(egim), sx = Math.sin(egim), R = r * 1.75;
    for (let y = -R; y <= R; y += k.hh * 0.99) for (let x = -R; x <= R; x += k.hw * 0.99) {
      const u = x / r, w = y / r, oy = w * cx, oz0 = w * sx, dy = -sx, dz0 = cx;   // the ray runs along +z, seen from the block
      const ox = u * cy - oz0 * sy, oz = u * sy + oz0 * cy, dx = -dz0 * sy, dz = dz0 * cy;
      let t0 = -9, t1 = 9, yuz = 0;
      for (const [n, o, q] of [[0, ox, dx], [1, oy, dy], [2, oz, dz]]) {
        if (Math.abs(q) < 1e-5) { if (Math.abs(o) > 1) t0 = 99; continue; }
        let p = (-1 - o) / q, s = (1 - o) / q; if (p > s) [p, s] = [s, p];
        if (p > t0) { t0 = p; yuz = n; } t1 = Math.min(t1, s);
      }
      if (t0 > t1) continue;
      const P = [ox + dx * t0, oy + dy * t0, oz + dz * t0], [e1, e2] = P.filter((_, n) => n !== yuz), kenar = Math.max(Math.abs(e1), Math.abs(e2)) > 0.86;
      const yon = P[yuz] > 0 ? 1 : -1, isik = yuz === 1 ? (yon < 0 ? 0.95 : 0.2) : yuz === 0 ? 0.42 + 0.32 * Math.sin(donus + yon) : 0.55 + 0.3 * Math.cos(donus + yon);
      if (catlak > 0 && karma(Math.round(e1 * 5), Math.round(e2 * 5), yuz) < catlak * 0.55) { if (karma(Math.round(e1 * 9), Math.round(e2 * 9), 3) < 0.5) k.koy("*", m.x + x, m.y + y, k.renk(48, 1, 95)); continue; }
      const c = kenar ? "#" : isik > 0.8 ? "=" : isik > 0.5 ? "+" : isik > 0.32 ? ":" : ".";
      k.koy(c, m.x + x, m.y + y, k.renk(h, sinirla((kenar ? isik * 0.45 + 0.55 : isik * 0.75) * v), 70));
    }
  }
  const k = tuval(kok, {
    hucre: 7, fps: 30,
    dur() { kay = 0; dogus = 1; },
    adim(dt) { hiz = yakla(hiz, k.sarj ? 11 : 0.6, k.sarj ? 4 : 5, dt); a += hiz * dt; kay = yakla(kay, 0, 6, dt); dogus = yakla(dogus, 1, 4, dt); if (k.sarj) k.titre = Math.max(k.titre, k.sarj.t * 9); },
    ciz() {
      if (!d) return;
      const S = k.saat, alan = yazi.offsetTop - 2;
      for (let i = 0; i < 9; i++) { const y = alan * (0.66 + 0.36 * Math.pow(i / 8, 1.7)); for (let x = (i % 2) * 6; x < k.en; x += 12 + i * 3) k.koy("·", x, y, k.renk(262, 0.12 + i * 0.03, 20)); }
      if (!d.pays.length) return k.yaz("hepsi ödendi", k.en / 2, alan * 0.45, 13, k.renk(150, 1), "center");
      for (let i = Math.min(d.pays.length - 1, sec + 4); i >= Math.max(0, sec - 1); i--) {
        const p = d.pays[i], n = i - sec + kay, m = yer(n), r = m.r * agir(p) * (i === sec ? ara(0.55, 1, dogus) * (k.sarj ? 1 - 0.18 * yumusak(k.sarj.t / 0.6) : 1) : 1);
        if (n < -0.98) continue;
        kup({ x: m.x, y: m.y + Math.sin(S * 1.1 + i) * 3 }, r, i === sec ? a : S * 0.4 + i, 0.5 + Math.sin(S * 0.4 + i) * 0.1, ton(p), i === sec ? 1 : 0.75 * m.z + 0.1, i === sec && k.sarj ? yumusak(k.sarj.t / 0.7) : 0);
      }
      const p = d.pays[sec], t = Math.round(p.amount);
      k.rakam(t, 5, 5, k.renk(ton(p), 1, 65), { bos: true });
      k.yaz("TL", 5 + (String(t).length * 7 + 0.5) * k.hw, 5 + 4.5 * k.hh, 12, k.renk(ton(p), 0.85, 40));
      if (d.pays.length > 1) k.sil(0, 5 + 5.8 * k.hh, 176, k.hh);
      if (d.pays.length > 1) k.yaz(`${sec + 1}/${d.pays.length} · 31 günde ${tl(d.due)}`, 6, 5 + 6.6 * k.hh, 11, k.renk(262, 0.7, 20));
    },
  });
  const ver = k.durum((yeni) => {
    const eski = d?.pays[sec]?.id;
    d = yeni;
    geri.hidden = kose.hidden = !d.undo;
    const i = d.pays.findIndex((p) => p.id === eski);
    if (i >= 0) { sec = i; secil(i, 0.001); } else secil(Math.min(sec, d.pays.length - 1), eski ? 1 : 0);
  });
  return { kok, ver };
}
