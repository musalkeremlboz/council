// Plans: a country seen from the air, one for each plan, with the plan's parts as flags along the road. There is no counter
// and no share done here on purpose: it shows where the road goes, not how far anyone is.
import { RAMPA, ara, dokular, dugme, el, gurultu, sinirla, tohum, tuval, yakla } from "./sahne-kit.js";

export function sahne() {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "durakdizi kucukyazi"), yazi = el("div", "", ad, alt), secim = el("div", "dizi"), metin = el("div", "ortu");
  yazi.style.textAlign = "center"; yazi.dataset.delik = 0;
  metin.hidden = true; metin.dataset.delik = 0;
  kok.append(metin, yazi, secim);
  // a stop that has words opens with them over the land
  let okunan = -1;
  metin.addEventListener("click", (e) => e.stopPropagation());
  function duraklar(p) {
    alt.replaceChildren(...(p.stops.length ? p.stops.map((s, i) => {
      if (!p.texts?.[i]) return el("span", "soz", s);
      const b = dugme("cip", s);
      b.classList.toggle("secili", okunan === i); b.setAttribute("aria-expanded", String(okunan === i)); b.dataset.delik = 1;
      b.addEventListener("click", () => { okunan = okunan === i ? -1 : i; duraklar(p); k.yenile(); });
      return b;
    }) : [el("span", "soz", p.area || "")]));
    const yazi_ = p.texts?.[okunan];
    metin.hidden = !yazi_;
    metin.replaceChildren(...(yazi_ ? [el("div", "ink", p.stops[okunan]), ...yazi_.split("\n").map((x) => el("p", "", x))] : []));
  }
  let d = null, sec = 0, yol = 0, hiz = 1, T = 0, sicra = 0;
  const TON = [24, 196, 268, 140, 330], ARA = 7;
  function secil(i) {
    const p = d.plans[i];
    if (!p) return;
    if (i !== sec) { sicra = 1; hiz = 14; okunan = -1; }
    sec = i; T = tohum(p.name);
    kok.style.setProperty("--ton", TON[i % TON.length]);
    ad.textContent = p.name;
    duraklar(p);
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    k.calis();
  }
  const rota = (z) => Math.sin(z * 0.31 + T) * 1.5 + Math.sin(z * 0.13 + T * 2) * 1.3;
  const yuk = (x, z) => { const u = Math.abs(x - rota(z)), vadi = sinirla((u - 0.3) / 1.9); return Math.pow(dokular(x * 0.5 + T, z * 0.5, 4), 1.6) * 6.4 * vadi * vadi + gurultu(x * 1.7, z * 1.7, 2) * 0.1; };
  const k = tuval(kok, {
    hucre: 7.2, fps: 26,
    hareketli: () => sicra > 0.05,
    dur() { yol = 2; hiz = 1; },
    tikla() { if (d?.plans.length) secil((sec + 1) % d.plans.length); },
    adim(dt) { hiz = yakla(hiz, k.imlec.var ? 1.9 : 1, 2.2, dt); sicra = yakla(sicra, 0, 2, dt); yol += dt * 0.85 * hiz; },
    ciz() {
      if (!d) return;
      const p = d.plans[sec], alan = yazi.offsetTop - 4;
      if (!p) return k.yaz("plan notu yok", k.en / 2, k.boy / 2, 13, k.renk(24, 0.8), "center");
      const h = TON[sec % TON.length], uf = alan * 0.46, H = Math.floor(alan / k.hh), F = k.en * 0.62, kx = rota(yol + 1.2) * 0.75 + (k.imlec.var ? (k.imlec.x / k.en - 0.5) * 1.6 : 0), ky = 1.45 + Math.sin(k.saat * 0.4) * 0.08, OLCEK = alan * 0.62;
      const gx = k.en * 0.7, gy = uf * 0.42, gr = Math.min(24, alan * 0.14);
      for (let y = -gr; y <= gr; y += k.hh) for (let x = -gr; x <= gr; x += k.hw) if (x * x + y * y < gr * gr && !(Math.floor(y / k.hh) % 2 && y > 0)) k.koy("#", gx + x, gy + y, k.renk(h, 0.95 - (y / gr + 1) * 0.16, 80));
      for (let i = 0; i < k.W; i++) {   // column by column from near to far; what is nearer hides what is behind it
        const sx = ((i + 0.5) * k.hw - k.en / 2) / F;
        let alcak = H;
        for (let z = 0.7, dz = 0.1; z < 15 && alcak > 0; z += dz, dz *= 1.07) {
          const wx = kx + sx * z, wz = yol + z, y = yuk(wx, wz), j = Math.floor((uf + (ky - y) / z * OLCEK * 0.62) / k.hh);
          if (j >= alcak) continue;
          const uzak = sinirla(z / 15), yolda = Math.abs(wx - rota(wz)) < 0.055 + z * 0.004, egim = yuk(wx + 0.12, wz) - y, isik = sinirla(0.3 - egim * 2.1 + y * 0.13), v = isik * (1 - uzak * 0.7);
          for (let q = Math.max(0, j); q < alcak; q++) k.nokta(i, q, yolda ? ((Math.floor(wz * 2.6) & 1) ? "=" : "#") : q === j && y > 0.7 ? "^" : RAMPA[sinirla(Math.round(v * 8.5), 1, 8)], yolda ? k.renk(48, 1 - uzak * 0.7, 90) : k.renk(ara(h, h + 44, sinirla(y / 2.4)), (q === j && y > 0.7 ? 0.3 : 0.12) + v * 0.8, 52));
          alcak = Math.max(0, j);
        }
      }
      const say = p.stops.length;
      if (say) for (let n = Math.ceil((yol + 1.2) / ARA) + 1; n >= Math.ceil((yol + 1.2) / ARA); n--) {   // the next two flags
        const wz = n * ARA, z = wz - yol, dal = p.stops[((n % say) + say) % say], y0 = yuk(rota(wz), wz), x = k.en / 2 + (rota(wz) - kx) / z * F, Y = (y) => uf + (ky - y) / z * OLCEK * 0.62;
        if (z > 13) continue;
        const ust = Y(y0 + 0.95), v = sinirla(1.25 - z / 13);
        k.cizgi(x, Y(y0), x, ust, k.renk(48, v, 90), "|");
        for (let a = 0; a < 3; a++) for (let b = 0; b < 5 - Math.abs(a - 1); b++) k.koy(">", x + (b + 1) * k.hw * sinirla(4 / z, 0.6, 1.4), ust + a * k.hh * sinirla(4 / z, 0.6, 1.2) + Math.sin(k.saat * 5 - b) * 1.5, k.renk(h, v, 85));
        if (z < 9 && metin.hidden) { const m = dal.length * 6.4, X = sinirla(x, m / 2 + 4, k.en - m / 2 - 4); k.sil(X - m / 2, ust - 19, m, 8); k.yaz(dal, X, ust - 12, 11, k.renk(48, v, 60), "center"); }
      }
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.plans[sec]?.id;
    d = yeni;
    secim.replaceChildren(...d.plans.slice(0, 4).map((p, i) => { const b = dugme("cip tek", p.name); b.dataset.delik = 1; b.addEventListener("click", () => secil(i)); return b; }));
    secim.hidden = d.plans.length < 2; yazi.hidden = !d.plans.length;
    sec = Math.max(0, d.plans.findIndex((p) => p.id === once));
    secil(sec);
  });
  return { kok, ver };
}
