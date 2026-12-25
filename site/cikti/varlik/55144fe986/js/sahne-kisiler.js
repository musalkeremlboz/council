// Birthdays: balloons on strings. The nearer the day, the higher the balloon; they sway, shy away from the pointer and jump
// when touched. On the day itself the sky goes off.
import { RAMPA, ara, dugme, el, gunAy, sinirla, tuval, yakla } from "./sahne-kit.js";

export function sahne() {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt), secim = el("div", "dizi");
  kok.style.setProperty("--ton", 336);
  yazi.style.textAlign = "center"; yazi.dataset.delik = 0;
  kok.append(yazi, secim);
  let d = null, sec = 0, sonraki = 0;
  const balon = new Map();

  function secil(i, zipla = true) {
    const p = d.people[i];
    if (!p) return;
    sec = i;
    ad.textContent = p.name;
    alt.textContent = [p.days === 0 ? "bugün doğum günü" : p.days === 1 ? "yarın" : `${p.days} gün sonra`, gunAy(p.date), p.age ? `${p.age} yaş` : "", p.group].filter(Boolean).join(" · ");
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    const b = balon.get(p.id);
    if (zipla && b?.x) { b.vy -= 170; b.vx += (Math.random() - 0.5) * 160; k.patlat(b.x, b.y, { kac: 18, guc: 0.45, h: b.h, harf: "*+.°'", ag: 200 }); }
    k.calis();
  }
  const kisiler = () => (d.people.length ? d.people.slice(0, 6) : [{ id: "bos1", days: 150, bos: true }, { id: "bos2", days: 60, bos: true }, { id: "bos3", days: 220, bos: true }]);
  const k = tuval(kok, {
    hucre: 7.4, fps: 30,
    tikla(x, y) { let en = 1e9, i = -1; d.people.forEach((p, j) => { const b = balon.get(p.id), u = b ? Math.hypot(b.x - x, b.y - y) : 1e9; if (u < en) { en = u; i = j; } }); if (en < 46) secil(i); },
    adim(dt) {
      if (!d) return;
      const alan = yazi.offsetTop - 8, kisi = kisiler();
      kisi.forEach((p, i) => {
        if (!balon.has(p.id)) balon.set(p.id, { h: 336 });
        const b = balon.get(p.id), u = sinirla(Math.log(1 + p.days) / Math.log(366));
        b.r = yakla(b.r ?? 4, sinirla(k.en / (kisi.length * 2 + 3.2), 13, 31) * ara(1.18, 0.72, u), 3, dt);
        b.kx = k.en * (i + 0.5) / kisi.length; b.ky = alan + 4;
        const hx = b.kx + Math.sin(k.saat * 0.55 + i * 1.9) * 7, hy = ara(b.r + 6, alan * 0.62, u) + Math.sin(k.saat * 0.8 + i) * 4;
        b.x ??= b.kx; b.y ??= alan + 60; b.vx ??= 0; b.vy ??= 0;
        b.vx += ((hx - b.x) * 9 - b.vx * 1.9) * dt; b.vy += ((hy - b.y) * 9 - b.vy * 1.9) * dt;
        if (k.imlec.var) { const ux = b.x - k.imlec.x, uy = b.y - k.imlec.y, q = Math.hypot(ux, uy); if (q < b.r + 34) { b.vx += ux / (q || 1) * 420 * dt; b.vy += uy / (q || 1) * 300 * dt; } }
        b.x += b.vx * dt; b.y += b.vy * dt;
      });
      if (kisi.some((p) => p.days === 0) && k.saat > sonraki) { sonraki = k.saat + (k.saat < 8 || k.imlec.var ? 0.7 : 6) + Math.random(); const x = Math.random() * k.en, y = 20 + Math.random() * alan * 0.6, h = Math.random() * 360; k.patlat(x, y, { kac: 46, guc: 0.6, h, harf: "*+.°@", ag: 110 }); k.dalga(x, y, { h, guc: 0.4, basik: 1, omur: 0.6 }); }
    },
    ciz() {
      if (!d) return;
      kisiler().forEach((p, i) => {
        const b = balon.get(p.id), v = p.bos ? 0.42 : i === sec ? 1 : 0.72;
        if (!b || b.x === undefined) return;
        for (let n = 0; n <= 20; n++) { const u = n / 20, y = ara(b.y + b.r * 1.25, b.ky, u); k.koy(u < 0.05 ? "^" : "|", ara(b.x, b.kx, u) + Math.sin(u * 5 + k.saat * 1.1 + i) * 5 * u * (1 - u) * 3, y, k.renk(b.h, 0.4, 25)); }
        for (let y = -b.r * 1.22; y <= b.r * 1.22; y += k.hh * 0.98) for (let x = -b.r; x <= b.r; x += k.hw * 0.98) {
          const nx = x / b.r, ny = y / (b.r * 1.2), gen = y > 0 ? 1 - ny * ny * 0.22 : 1, q = (nx / gen) ** 2 + ny * ny;
          if (q > 1) continue;
          const nz = Math.sqrt(1 - q), l = sinirla(nx * -0.5 + ny * -0.6 + nz * 0.62), par = Math.pow(sinirla(nx * -0.42 + ny * -0.52 + nz * 0.74), 26);
          k.koy(par > 0.45 ? "@" : RAMPA[sinirla(Math.round((0.18 + l * 0.72) * 9), 2, 8)], b.x + x, b.y + y, k.renk(par > 0.45 ? 48 : b.h, sinirla((0.22 + l * 0.8) * v + par), par > 0.45 ? 40 : 80));
        }
        const t = String(p.days), w = t.length * k.hw;   // the days, printed on it
        if (b.r > 15 && !p.bos) { k.sil(b.x - w / 2 - 1, b.y - 2, w - 2, 2); k.satir(t, b.x + (t.length % 2 ? 0 : k.hw / 2), b.y, k.renk(b.h, 1, 30), true); }
      });
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.people[sec]?.id;
    d = yeni;
    d.people.forEach((p, i) => { if (!balon.has(p.id)) balon.set(p.id, {}); balon.get(p.id).h = [336, 200, 268, 150, 28, 48][i % 6]; });
    secim.replaceChildren(...d.people.slice(0, 4).map((p, i) => { const b = dugme("cip tek", p.name.split(" ")[0], p.name); b.dataset.delik = 1; b.addEventListener("click", () => secil(i)); return b; }));
    secim.hidden = d.people.length < 2;
    if (!d.people.length) { ad.textContent = "Yazılı doğum günü yok"; alt.textContent = ""; }
    secil(Math.max(0, d.people.findIndex((p) => p.id === once)), false);
  });
  return { kok, ver };
}
