// Birthdays: paper lanterns over a lake. The nearer the day, the nearer and brighter its lantern; they sway, shy away from the
// pointer and rise when touched. On the day itself the sky goes off.
import { ara, dokular, dugme, el, gunAy, gurultu, karma, sinirla, yakla } from "./sahne-kit.js";
import { PAL, bay, gokyuzu, piksel, rampa, ustu } from "./piksel.js";


export function sahne() {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt), secim = el("div", "dizi");
  kok.style.setProperty("--ton", 26);
  yazi.style.textAlign = "center";
  kok.append(yazi, secim);
  let d = null, sec = 0, sonraki = 0;
  const fener = new Map();

  function secil(i, zipla = true) {
    const p = d.people[i];
    if (!p) return;
    sec = i;
    ad.textContent = p.name;
    alt.textContent = [p.days === 0 ? "bugün doğum günü" : p.days === 1 ? "yarın" : `${p.days} gün sonra`, gunAy(p.date), p.age ? `${p.age} yaş` : "", p.group].filter(Boolean).join(" · ");
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    const b = fener.get(p.id);
    if (zipla && b?.x) { b.vy -= 85; b.vx += (Math.random() - 0.5) * 80; k.patlat(b.x, b.y, { kac: 18, guc: 0.35, r: rampa(b.h, 82), ag: 60 }); }
    k.calis();
  }
  const kisiler = () => (d.people.length ? d.people.slice(0, 6) : [{ id: "bos1", days: 150, bos: true }, { id: "bos2", days: 60, bos: true }, { id: "bos3", days: 220, bos: true }]);
  const k = piksel(kok, {
    yer: ustu(kok, yazi, secim), fps: 15,
    tikla(x, y) { let en = 1e9, i = -1; d.people.forEach((p, j) => { const b = fener.get(p.id), u = b ? Math.hypot(b.x - x, b.y - y) : 1e9; if (u < en) { en = u; i = j; } }); if (en < 24) secil(i); },
    adim(dt) {
      if (!d) return;
      const A = k.H * 0.72, kisi = kisiler();
      kisi.forEach((p, i) => {
        if (!fener.has(p.id)) fener.set(p.id, { h: 34 });
        const b = fener.get(p.id), u = sinirla(Math.log(1 + p.days) / Math.log(366));
        b.r = yakla(b.r ?? 2, sinirla(k.W / (kisi.length * 2 + 3.2), 6, Math.min(15, k.H * 0.17)) * ara(1.15, 0.5, u), 3, dt);
        const hx = k.W * (i + 0.5) / kisi.length + Math.sin(k.saat * 0.55 + i * 1.9) * 4, hy = ara(A * 0.62, b.r + 7, u) + Math.sin(k.saat * 0.8 + i) * 2;
        b.x ??= hx; b.y ??= A + 20; b.vx ??= 0; b.vy ??= 0;
        b.vx += ((hx - b.x) * 9 - b.vx * 1.9) * dt; b.vy += ((hy - b.y) * 9 - b.vy * 1.9) * dt;
        if (k.imlec.var) { const ux = b.x - k.imlec.x, uy = b.y - k.imlec.y, q = Math.hypot(ux, uy); if (q < b.r + 16) { b.vx += ux / (q || 1) * 210 * dt; b.vy += uy / (q || 1) * 150 * dt; } }
        b.x += b.vx * dt; b.y += b.vy * dt;
      });
      if (kisi.some((p) => p.days === 0) && k.saat > sonraki) { sonraki = k.saat + (k.saat < 8 || k.imlec.var ? 0.7 : 6) + Math.random(); k.patlat(Math.random() * k.W, 10 + Math.random() * A * 0.5, { kac: 46, guc: 0.6, r: rampa(Math.random() * 360, 80), ag: 30 }); }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, G = k.acik() ? PAL.aksam : PAL.gece, su = Math.round(H * 0.76), L = kisiler().map((q, i) => ({ q, i, b: fener.get(q.id), v: q.bos ? 0.5 : i === sec ? 1 : 0.8 })).filter((l) => l.b?.x !== undefined).sort((a, b) => a.b.r - b.b.r);
      k.arka("gol", (a) => {
        gokyuzu(a, su, 0, { r: G, alttan: 0.42 }); for (let x = 0; x < W; x++) { const y0 = su - 3 - dokular(x * 0.03 + 3, 8) * H * 0.26, y1 = su - 1 - gurultu(x * 0.12, 5) * 5; for (let y = Math.floor(y0); y < su; y++) a.t(x, y, y > y1 ? PAL.yosun : PAL.tas, y > y1 ? 0.12 : 0.08 + (y - y0 < 1.3 ? 0.2 : 0)); }
        for (let i = 0; i < 7; i++) { const x = Math.round(W * (0.08 + karma(i, 31) * 0.86)), w = 6 + Math.floor(karma(i, 32) * 4); a.kare(x, su - 6, w, 6, PAL.tas, 0.2); for (let y = 0; y < 5; y++) a.kare(x - 1 + y, su - 7 - y, w + 2 - y * 2, 1, PAL.tahta, 0.36 - y * 0.03); a.kare(x + 2, su - 4, 2, 2, PAL.ates, 0.7); }
      });
      for (let i = 0; i < 18; i++) if (Math.sin(t * (1 + karma(i, 23)) + i * 2) > 0) p.t(karma(i, 21) * W, karma(i, 22) * su * 0.6, G, 0.95);
      for (let y = su; y < H; y++) for (let x = 0; x < W; x++) { const q = (y - su) / (H - su), n = gurultu(x * 0.07, y * 0.9, t * 0.7); let v = 0.1 + 0.18 * (1 - q) + (n > 0.7 ? 0.14 : 0), s = 0; for (const l of L) { const u = Math.abs(x - l.b.x + (n - 0.5) * (6 + q * 16)) / (l.b.r * 0.55 + q * 3); if (u < 1) s = Math.max(s, (1 - u * 0.6) * (0.95 - q * 0.5) * l.v * (n > 0.4 ? 1 : 0.35)); } if (s > 0.3) p.t(x, y, PAL.ates, 0.2 + s * 0.62); else p.t(x, y, G, v); }
      for (const { q, i, b, v } of L) {
        const m = rampa(b.h, 82), r = b.r, bo = r * 1.32, isik = v * (0.9 + 0.12 * gurultu(t * 5, i)), g = r * 2.3;
        for (let y = -g; y <= g; y++) for (let x = -g; x <= g; x++) { const u = Math.hypot(x, y) / g; if (u < 1 && bay(Math.floor(b.x + x), Math.floor(b.y + y)) < (1 - u) ** 1.7 * 0.62 * isik) p.t(b.x + x, b.y + y, m, 0.42 + (1 - u) * 0.3); }
        for (let y = -bo; y <= bo; y++) { const s = y / bo, w = r * (s < 0 ? Math.sqrt(Math.max(0, 1 - (s * 0.98) ** 4)) : 1 - s * s * 0.36); for (let x = Math.ceil(-w); x <= w; x++) { const u = x / w; p.t(b.x + x, b.y + y, m, isik * (0.44 + 0.5 * sinirla(s * 0.6 + 0.5) * (1 - u * u * 0.6) + (Math.abs(((u + 1) * 2.5) % 1 - 0.5) > 0.42 ? -0.14 : 0)) + (Math.abs(u) > 0.86 ? -0.1 : 0)); } }
        for (let x = -r * 0.62; x <= r * 0.62; x++) p.t(b.x + x, b.y + bo + 1, PAL.tahta, 0.55); p.kare(b.x - 1, b.y + bo - 2, 3, 3, PAL.ates, 0.92);
        if (!q.bos && r > 6.5) { const y = String(q.days); if (y.length * 4 - 1 < r * 1.5) p.rakam(y, Math.round(b.x - (y.length * 4 - 1) / 2), Math.round(b.y - 4), 1, PAL.tahta, 0.05); }
      }
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.people[sec]?.id;
    d = yeni;
    d.people.forEach((p, i) => { if (!fener.has(p.id)) fener.set(p.id, {}); fener.get(p.id).h = [30, 346, 48, 12, 284, 196][i % 6]; });
    secim.replaceChildren(...d.people.slice(0, 4).map((p, i) => { const b = dugme("cip tek", p.name.split(" ")[0], p.name); b.addEventListener("click", () => secil(i)); return b; }));
    secim.hidden = d.people.length < 2;
    if (!d.people.length) { ad.textContent = "Yazılı doğum günü yok"; alt.textContent = ""; }
    secil(Math.max(0, d.people.findIndex((p) => p.id === once)), false);
  });
  return { kok, ver };
}
