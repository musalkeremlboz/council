// The glass look: a wallpaper of folded ribbons, and clear slabs on it whose rims bend what lies behind them. The bending is
// worked out here, once, on the canvas of the wallpaper: it looks the same in every browser and costs nothing while the page is
// scrolled. Numbers and buttons are the system's own typeface on glass; a drawing is an icon of glass.
import { el, simge, sinirla, svg } from "../sahne-kit.js";

const kar = (a, b, t) => { const p = (h, i) => parseInt(h.slice(1 + i * 2, 3 + i * 2), 16); return `rgb(${[0, 1, 2].map((i) => Math.round(p(a, i) + (p(b, i) - p(a, i)) * t)).join(",")})`; };
const zar = (n) => () => { n = (Math.imul(n, 1664525) + 1013904223) >>> 0; return n / 4294967296; };
const tuval = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };

// five colours each, for a light page and for a dark one
const PAL = {
  gun: [["#ffd9b8", "#ff9f7a", "#ff6f91", "#c86bdc", "#7d8cff"], ["#2a1240", "#7a1f6b", "#d23c6a", "#ff7a45", "#4a2a9a"]],
  deniz: [["#d3efff", "#7fcbff", "#3fa2ff", "#2476f5", "#5fd9d6"], ["#04152e", "#063a78", "#0a6fd1", "#19b5e8", "#0b2a5c"]],
  gece: [["#c9ccff", "#8f95ff", "#6a66ea", "#d58fcf", "#ffc6b8"], ["#090a24", "#1b1c5a", "#3a37a8", "#7a4fd0", "#101238"]],
  cayir: [["#dcfae6", "#93e9b4", "#3fca90", "#2fb0aa", "#cdee7c"], ["#031f1c", "#075247", "#0c9a77", "#56d987", "#053832"]],
  gunes: [["#fff0d2", "#ffd27f", "#ffab5c", "#ff8a73", "#ffc1d2"], ["#2b0d12", "#7c1d2a", "#e0483f", "#ff9a3d", "#4a1430"]],
  gul: [["#ffe3ec", "#ffb3cd", "#ff7fa9", "#e36bc6", "#ffcf9e"], ["#2a0a1f", "#6a1546", "#c92d73", "#ff6f91", "#4b1a5e"]],
  leylak: [["#ede4ff", "#c8b2ff", "#a07cf7", "#7c6cf0", "#ffb8dd"], ["#160b33", "#3a1f7a", "#6a3fd0", "#b06bf0", "#23124f"]],
};
const YER = { water: "deniz", sleep: "gece", game: "leylak", book: "gunes", habit: "gun", wait: "gunes", doing: "deniz", dates: "leylak", month: "gun", people: "gul", budget: "cayir", pay: "gunes", market: "cayir", train: "gul", plans: "deniz", health: "gul", memory: "leylak", watch: "gece", podcast: "cayir", exam: "deniz", today: "gun", timer: "leylak", morning: "gunes", diary: "gece", week: "gunes", debt: "cayir",
  gezegen: "gece", saat: "gun", ay: "gece", yil: "cayir", "geri-sayim": "leylak", telefon: "deniz" };

function duvar(w, h, k, P, koyu, tohum) {   // glossy ribbons folded over each other
  const F = tuval(w * k, h * k), c = F.getContext("2d"), r = zar(tohum), g = c.createLinearGradient(0, 0, w * 0.6, h), S = Math.max(h, 230);
  c.scale(k, k); g.addColorStop(0, P[0]); g.addColorStop(1, P[1]); c.fillStyle = g; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 7; i++) {
    const y = h * (0.05 + i * 0.16), a = S * (0.1 + r() * 0.15), f = r() * 6, L = Math.max(260, Math.min(w, 700)) * (0.55 + r() * 0.5), egim = Math.min(0.55 * h, w * 0.4), yy = (x) => y + Math.sin(x / L * 4 + f) * a - (x / w - 0.5) * egim;
    c.beginPath(); c.moveTo(0, h + 90); for (let x = 0; x <= w + 6; x += 6) c.lineTo(x, yy(x)); c.lineTo(w, h + 90); c.closePath();
    const q = c.createLinearGradient(0, y - a - h * 0.25, w * 0.35, y + h * 0.5), A = P[1 + i % 4], B = P[1 + (i + 1) % 4];
    q.addColorStop(0, kar(A, "#ffffff", koyu ? 0.16 : 0.42)); q.addColorStop(0.22, A); q.addColorStop(1, B);
    c.save(); c.shadowColor = koyu ? "rgba(0,0,0,.6)" : "rgba(60,30,90,.28)"; c.shadowBlur = 34 * k; c.shadowOffsetY = -7 * k; c.fillStyle = q; c.fill(); c.restore();
    c.beginPath(); for (let x = 0; x <= w + 6; x += 6) c.lineTo(x, yy(x) + 1); c.strokeStyle = `rgba(255,255,255,${koyu ? 0.3 : 0.7})`; c.lineWidth = 1.3; c.stroke();
  }
  return F;
}
/** The wallpaper out of focus: halved step by step, and doubled again. */
function bulanik(F, adim) {
  const kopya = (a, w, h) => { const b = tuval(w, h), c = b.getContext("2d"); c.imageSmoothingEnabled = true; c.imageSmoothingQuality = "high"; c.drawImage(a, 0, 0, b.width, b.height); return b; }, boy = [[F.width, F.height]];
  let a = F;
  for (let i = 0; i < adim; i++) { boy.push([a.width, a.height]); a = kopya(a, a.width / 2, a.height / 2); }
  for (let i = adim; i > 0; i--) a = kopya(a, ...boy[i]);
  return a;
}

/** A slab: out of focus inside, and along its rim the wallpaper bent inwards like at the edge of a lens. */
function levha(c, B, V, x, y, w, h, r, k) {
  x = Math.round(x * k); y = Math.round(y * k); w = Math.round(w * k); h = Math.round(h * k); r = Math.min(r * k, w / 2, h / 2);
  if (w < 6 || h < 6) return;
  c.save(); c.beginPath(); c.roundRect(x, y, w, h, r); c.clip(); c.drawImage(B, x, y, w, h, x, y, w, h);
  const D = c.getImageData(x, y, w, h), d = D.data, en = Math.min(20 * k, h * 0.42, w * 0.42), gen = en * 1.5, W = B.width, H = B.height;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    if (i === Math.ceil(en + r) && j > en + r && j < h - en - r) i = Math.max(i, w - Math.ceil(en + r));   // nothing bends in the middle
    const px = i + 0.5 - w / 2, py = j + 0.5 - h / 2, qx = Math.abs(px) - (w / 2 - r), qy = Math.abs(py) - (h / 2 - r), ax = Math.max(qx, 0), ay = Math.max(qy, 0), m = Math.hypot(ax, ay), ic = r - m - Math.min(Math.max(qx, qy), 0);
    if (ic > en || ic < -1) continue;
    let nx, ny; if (m > 0) { nx = ax / m * Math.sign(px); ny = ay / m * Math.sign(py); } else if (qx > qy) { nx = Math.sign(px); ny = 0; } else { nx = 0; ny = Math.sign(py); }
    const t = sinirla(1 - ic / en), g = t * t * (3 - 2 * t) * gen, sx = Math.min(W - 1, Math.max(0, Math.round(x + i - nx * g))), sy = Math.min(H - 1, Math.max(0, Math.round(y + j - ny * g))), s = (sy * W + sx) * 4, q = (j * w + i) * 4, o = sinirla(t * 2.2);
    for (let z = 0; z < 3; z++) d[q + z] = d[q + z] * (1 - o) + V[s + z] * o;
  }
  const u = tuval(w, h); u.getContext("2d").putImageData(D, 0, 0); c.drawImage(u, x, y); c.restore();
}

/** What lies on the wallpaper as glass; what scrolls inside a slab is not glass of its own. */
const CAM = ".dg, .sec, .alkart, .butsat, .kapsul, .camlevha, .satirlar, .liste, .duraklar, .hareketler, .projeler, .cizgigraf, main input, main select, .hafta, .bos, .kare .camtas, .siradaki, .cevaplar, .ders.on, .eskiler";
const KAYAN = ".yeni, .satirlar, .liste, .duraklar, .hareketler, .alkart, .gecmis, .siradaki";
export function kur() {
  const t = tuval(1, 1), c = t.getContext("2d", { willReadFrequently: false }), koyu = matchMedia("(prefers-color-scheme: dark)"), ana = document.querySelector("main");
  t.className = "duvar"; t.setAttribute("aria-hidden", "true"); document.body.prepend(t);
  let F = null, B = null, V = null, no = "", son = "", istek = 0;
  function ciz() {
    istek = 0;
    const w = innerWidth, h = innerHeight, k = Math.min(2, devicePixelRatio || 1), ad = document.body.dataset.w || ana?.dataset.ad || "habit", b = `${w} ${h} ${k} ${koyu.matches} ${ad}`;
    if (!w || !h) return;
    if (b !== no) { no = b; son = ""; F = duvar(w, h, k, PAL[YER[ad] || "gun"][koyu.matches ? 1 : 0], koyu.matches, 3 + [...ad].reduce((n, x) => n * 7 + x.charCodeAt(0), 0) % 9973); B = bulanik(F, k > 1 ? 5 : 4); V = bulanik(F, k > 1 ? 2 : 1).getContext("2d").getImageData(0, 0, F.width, F.height).data; t.width = F.width; t.height = F.height; }
    const l = [...document.querySelectorAll(CAM)].filter((e) => e.offsetWidth && !e.parentElement.closest(KAYAN)).map((e) => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height, parseFloat(getComputedStyle(e).borderTopLeftRadius) || 0].map((x) => Math.round(x * 2) / 2); }), yer = JSON.stringify(l);
    if (yer === son) return;
    son = yer; c.clearRect(0, 0, t.width, t.height); c.drawImage(F, 0, 0);
    for (const [x, y, w_, h_, r] of l) levha(c, B, V, x, y, w_, h_, r, k);
  }
  const iste = () => { istek ||= requestAnimationFrame(ciz); };
  new ResizeObserver(iste).observe(document.body); new MutationObserver(iste).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["class", "hidden"] });
  koyu.addEventListener("change", iste); addEventListener("transitionend", iste); iste();
  document.fonts?.ready.then(iste);
}

// ---------------------------------------------------------------- the icons

const HAT = { spor: "M6.500 8v8M4 10v4M17.500 8v8M20 10v4M6.500 12h11", meditasyon: "M12 5.500a2 2 0 1 0 0-.01M12 9c-2.600 0-3.600 1.600-4 4l-3 2.600M12 9c2.600 0 3.600 1.600 4 4l3 2.600M5.500 19c3 .2 4.600-1 6.500-3 1.900 2 3.500 3.200 6.500 3", planlama: "M5 7h2M5 12h2M5 17h2M10 7h9M10 12h9M10 17h6", gitar: "M9 18V6l10-2v11M9 18a2.600 2.600 0 1 1-.5-1.600M19 15a2.600 2.600 0 1 1-.5-1.600", kitap: "M12 7c-2-1.600-4.600-2-7-1.800v11.600c2.400-.2 5 .2 7 1.800 2-1.600 4.600-2 7-1.800V5.200c-2.400-.2-5 .2-7 1.800Zm0 0v11.600", is: "M5 12.500l4.500 4.500L19 7" };
const DOLU = { antrenman: "halter", market: "sepet", butce: "pasta", odeme: "kart", takvim: "takvim", tarihler: "bayrak", kisiler: "pastaDogum", saglik: "kalp", planlar: "harita", suren: "oynat", hafiza: "beyin", bekleyen: "saat", oyun: "oyun", "bos-oyun": "oyun", izle: "film", podcast: "kulaklik", kitap: "kitapAcik", "bos-raf": "kitapAcik", uyku: "ay", uyanik: "ay", gecmis: "hedef", gezegen: "yildiz", saat: "saat", telefon: "saat", ay: "ay", yil: "takvim", "geri-sayim": "bayrak",
  sinav: "kep", "sinav-dogru": "tik", "sinav-yanlis": "carpi", "sinav-bitti": "kep", bugun: "yapilacak", "bugun-bos": "tik", sayac: "kumsaati", sabah: "gunes", gunluk: "defterim", karne: "cubuk", borc: "zincir" };
const halka = (ad, sinif) => el("span", `fig halkali ${sinif}`, svg("svg", { viewBox: "0 0 100 100", "aria-hidden": "true" }, svg("circle", { cx: 50, cy: 50, r: 42 }), svg("circle", { class: "dolu", pathLength: 1, cx: 50, cy: 50, r: 42 }), svg("g", { transform: "translate(27.500 27.500) scale(1.875)" }, svg("path", { d: HAT[ad] || HAT.is }))));
function tas(ad, sinif) {
  const c = svg("path", { d: "M4.500 10.500 8.200 14.200 15.700 6" });
  return el("span", `fig camtas ${sinif}`, DOLU[ad] ? simge(DOLU[ad]) : svg("svg", { viewBox: "0 0 20 20", class: "sim cizgi", "aria-hidden": "true" }, c));
}

/** Today's water: a capsule that fills, like the sliders of the system. */
function kapsul() {
  const dalga = (k, y) => `M-60 ${y}${Array.from({ length: 8 }, () => `q15 ${-k} 30 0t30 0`).join("")}V400H-60Z`;
  const kok = el("div", "fig bardak kapsul", el("div", "icki", svg("svg", { viewBox: "0 0 100 300", preserveAspectRatio: "xMidYMin slice", "aria-hidden": "true" }, svg("path", { class: "arka", d: dalga(7, 6) }), svg("path", { class: "on_", d: dalga(-7, 9) }))), el("div", "damlasi", simge("damla")));
  return { kok, ver(oran, kuru) { kok.style.setProperty("--s", sinirla(oran).toFixed(3)); kok.classList.toggle("kuru", kuru); } };
}
export const EK = {
  cizim: (ad, sinif) => (document.body.dataset.w === "habit" || ad.endsWith("-once") ? halka(ad.replace("-once", ""), sinif) : tas(ad, sinif)),
  bardak: kapsul,
  simge: (ad) => (ad === "yildiz" ? svg("svg", { viewBox: "0 0 20 20", class: "sim", "aria-hidden": "true" }, svg("path", { d: "M10 1.200c.6 4.900 3.900 8.200 8.800 8.800-4.900.6-8.200 3.900-8.800 8.800-.6-4.900-3.900-8.200-8.800-8.800 4.900-.6 8.200-3.900 8.800-8.800Z" })) : null),
};

