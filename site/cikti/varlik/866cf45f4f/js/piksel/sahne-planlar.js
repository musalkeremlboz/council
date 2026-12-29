// Plans: a road through a dark country, one country for each plan, its parts as signposts by the road. There is no counter and
// no share done here on purpose: it shows where the road goes, not how far anyone is.
import { dokular, dugme, el, gurultu, karma, sinirla, tohum, yakla } from "./sahne-kit.js";
import { PAL, bay, bulutSeridi, gezgin, gokyuzu, piksel, ustu } from "./piksel.js";


export function sahne() {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt), secim = el("div", "dizi");
  yazi.style.textAlign = "center";
  // a stop that has words opens with them, over the road
  const duraklar = el("div", "dizi duraklar"), durakyazi = el("div", "plist durakyazi");
  let okunan = -1;
  durakyazi.hidden = true;
  function durak() {
    const p = d.plans[sec], var_ = Boolean(p?.texts?.some(Boolean));
    duraklar.hidden = !var_; durakyazi.hidden = !var_ || okunan < 0; kok.classList.toggle("okuyor", !durakyazi.hidden);
    const kay = duraklar.scrollLeft;
    duraklar.replaceChildren(...(var_ ? p.stops.map((s, i) => {
      if (!p.texts[i]) return el("span", "soz", s);
      const b = dugme("cip", s); b.classList.toggle("secili", i === okunan); b.setAttribute("aria-expanded", String(i === okunan));
      b.addEventListener("click", () => { okunan = okunan === i ? -1 : i; durak(); k.yenile(); });
      return b;
    }) : []));
    duraklar.scrollLeft = kay;
    if (!durakyazi.hidden) { durakyazi.replaceChildren(el("div", "ink", p.stops[okunan]), ...p.texts[okunan].split("\n").map((x) => el("p", "", x))); durakyazi.scrollTop = 0; }
  }
  kok.append(durakyazi, yazi, duraklar, secim);
  let d = null, sec = 0, yol = 60, hiz = 1, T = 0, sicra = 0;
  const TON = [24, 204, 14, 212, 330], tabela = el("div", "levha tabela"), bos = el("div", "eserbos", el("div", "", "Yazılı plan yok"));
  tabela.setAttribute("aria-hidden", "true"); tabela.hidden = true;
  kok.prepend(tabela, bos);
  function secil(i) {
    const p = d.plans[i];
    if (!p) return;
    if (i !== sec) { sicra = 1; hiz = 9; okunan = -1; }
    sec = i; T = tohum(p.name);
    kok.style.setProperty("--ton", TON[i % TON.length]);
    ad.textContent = p.name;
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    durak();
    k.calis();
  }
  const DURAK = 104;   // pixels from one signpost to the next
  const k = piksel(kok, {
    yer: ustu(kok, yazi, duraklar, secim), fps: 15,
    hareketli: () => sicra > 0.05,
    dur() { yol = 60; hiz = 1; sicra = 0; },
    tikla() { if (d?.plans.length) secil((sec + 1) % d.plans.length); },
    adim(dt) { hiz = yakla(hiz, k.imlec.var ? 1.9 : 1, 2.2, dt); sicra = yakla(sicra, 0, 2, dt); yol += dt * 10 * hiz; },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, P = d.plans[sec], G = [PAL.aksam, PAL.gece, PAL.safak, PAL.gece, PAL.aksam][k.acik() ? (sec % 2 ? 2 : 0) : sec % 5], koyu_ = G === PAL.gece, yer = H * 0.8, bulut = k.sakla(`bulut${sec}`, () => bulutSeridi(W, H, 0.5, 3 + sec)), ay = koyu_ ? [W * 0.72, H * 0.24, Math.min(9, H * 0.11)] : [W * 0.68, H * 0.42, Math.min(12, H * 0.14)];
      k.arka(`gok ${sec}`, (a) => gokyuzu(a, Math.ceil(yer), 0, { r: G, ay, bulut, alttan: koyu_ ? 0.42 : 0.66, yildiz: koyu_ }));
      const kat = (hizi, s, taban, g, sik, r, v, kenar) => { const X = yol * hizi; for (let x = 0; x < W; x++) { const y0 = taban - dokular((x + X) * sik + T + s, s) * g; for (let y = Math.max(0, Math.floor(y0)); y < H; y++) p.t(x, y, r, v + (y - y0 < 1.3 ? kenar : 0) + (y - y0) / H * 0.12); } };
      kat(0.1, 3, yer - H * 0.06, H * 0.56, 0.021, G, koyu_ ? 0.2 : 0.3, 0.14); kat(0.22, 9, yer - H * 0.02, H * 0.4, 0.034, G, koyu_ ? 0.12 : 0.18, 0.1);
      { const X = yol * 0.45; for (let i = Math.floor(X / 9) - 2; i < (X + W) / 9 + 2; i++) if (karma(i, 5 + sec) > 0.3) { const x = i * 9 - X + karma(i, 6) * 6, b = H * (0.12 + karma(i, 7) * 0.16), y0 = yer + 2 - gurultu(i * 0.3, 2) * 4; for (let j = 0; j < b; j++) { const w = ((j % 6) + 2) * 0.35 + j / b * 3.4; for (let e = -w; e <= w; e++) p.t(x + e, y0 - b + j, PAL.yosun, 0.06 + (e < -w * 0.4 ? 0.12 : 0) + (koyu_ ? 0 : 0.08)); } } }
      const cizgi = (x) => yer + Math.sin((x + yol) * 0.021 + T) * H * 0.035 + (gurultu((x + yol) * 0.11, 4) - 0.5) * 2, gx = Math.round(W * 0.3), gy = cizgi(gx), isik = 0.9 + 0.12 * gurultu(t * 6, 2);
      for (let x = 0; x < W; x++) { const y0 = cizgi(x); for (let y = Math.floor(y0); y < H; y++) { const X = Math.floor(x + yol), u = y - y0, tas = karma(X >> 2, Math.floor(u) >> 1, 8) > 0.72 && u > 2 ? 0.16 : 0, f = isik * Math.exp(-(((x - gx - 7) / 20) ** 2) - (u / 10) ** 2); if (f > bay(x, y) * 0.8 + 0.16) p.t(x, y, PAL.sicak, 0.24 + f * 0.5 + tas); else p.t(x, y, u < 1.6 ? PAL.yosun : PAL.tas, u < 1.6 ? 0.46 : 0.2 + tas - u * 0.006 + (koyu_ ? 0 : 0.1)); } }
      for (let i = Math.floor(yol / 5) - 1; i < (yol + W) / 5 + 1; i++) if (karma(i, 9) > 0.55) { const x = i * 5 - yol + karma(i, 10) * 4, b = 2 + karma(i, 11) * 3; p.cizgi(x, cizgi(x), x + Math.sin(t * 1.6 + i) * 0.9, cizgi(x) - b, PAL.yosun, 0.36 + karma(i, 12) * 0.3); }
      const D = P?.stops || []; let yakin = null;
      if (D.length) for (let i = Math.floor(yol / DURAK) - 1; i < (yol + W) / DURAK + 1; i++) {
        const x = Math.round(i * DURAK - yol + 20), y = Math.round(cizgi(x)); if (x < -14 || x > W + 14) continue;
        p.kare(x - 1, y - 25, 3, 26, PAL.tahta, (e) => 0.64 - e * 0.18); for (let j = 0; j < 8; j++) for (let e = -9; e <= 11 - Math.abs(j - 3.5) * 0.9; e++) p.t(x + e, y - 24 + j, PAL.tahta, (j === 0 || e === -9 ? 0.86 : 0.62) - j * 0.03 - (j === 7 ? 0.2 : 0)); for (const j of [2, 4]) for (let e = -6; e < 6; e++) if (karma(e, j, i) > 0.35) p.t(x + e, y - 24 + j, PAL.tahta, 0.12);
        const u = Math.abs(x - W * 0.55); if (x > 26 && x < W - 26 && (!yakin || u < yakin.u)) yakin = { u, x, y, ad: D[((i % D.length) + D.length) % D.length] };
      }
      gezgin(p, gx, Math.round(gy) + 1, yol * 0.32, 1, isik, t);
      tabela.hidden = !yakin || !durakyazi.hidden;
      if (yakin) { if (tabela.textContent !== yakin.ad) tabela.textContent = yakin.ad; const w = tabela.offsetWidth; tabela.style.transform = `translate(${Math.round(sinirla(yakin.x * 2 - w / 2, 2, W * 2 - w - 2) / 2) * 2}px, ${Math.max(2, Math.round((yakin.y - 28) * 2 - tabela.offsetHeight))}px)`; }
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.plans[sec]?.id;
    d = yeni;
    secim.replaceChildren(...d.plans.slice(0, 4).map((p, i) => { const b = dugme("cip tek", p.name); b.addEventListener("click", () => secil(i)); return b; }));
    secim.hidden = d.plans.length < 2; yazi.hidden = !d.plans.length; bos.hidden = Boolean(d.plans.length); if (!d.plans.length) kok.style.setProperty("--ton", 24);
    sec = Math.max(0, d.plans.findIndex((p) => p.id === once));
    secil(sec);
  });
  return { kok, ver };
}
