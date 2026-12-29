// The journal look: a leather-bound book of handmade paper that somebody keeps for himself. He cannot draw and writes in a
// hurry: shaky doodles that draw themselves line by line, crossed-out words, the first person.
import { el, sinirla, svg } from "../sahne-kit.js";

const yer = (ad) => new URL(`../../resim/defter/${ad}`, import.meta.url).href, gelen = new Map();
/** A doodle as an element whose lines can be drawn one after another. */
function karalama(ad, sinif) {
  const k = el("span", `fig kar ${sinif}`);
  if (!gelen.has(ad)) gelen.set(ad, fetch(yer(`${ad}.svg`)).then((r) => (r.ok ? r.text() : "")).catch(() => ""));
  gelen.get(ad).then((y) => {
    const s = new DOMParser().parseFromString(y, "image/svg+xml").documentElement;
    if (s.nodeName === "svg") { s.setAttribute("aria-hidden", "true"); k.append(document.importNode(s, true)); }
  });
  return k;
}

/** The sea behind today's water: it rises as it is drunk, a boat rides on it, and at the goal somebody looks out of it. */
function deniz() {
  const dalga = (y, a, n, sinif) => {   // one line of waves in ballpoint, never twice the same
    let d = `M-20 ${y}`;
    for (let x = -20, i = 0; x < 340; i++) { const en = 17 + ((i * 7 + n * 5) % 9), h = a * (0.65 + ((i * 5 + n * 3) % 7) / 9); d += `q${en / 2} ${-h * 2} ${en} ${(i + n) % 3 ? 0 : 1.6}`; x += en; }
    return svg("path", { d, class: sinif });
  };
  const su = svg("g", { class: "denizsu" }, dalga(0, 4.5, 1, "ust"), ...Array.from({ length: 13 }, (_, i) => dalga(15 + i * 15, 2.6, i + 2, i % 4 === 2 ? "ince koyu" : "ince")));
  const tekne = el("div", "tekne", karalama("tekne", "")), canavar = el("div", "canavar", karalama("canavar", "")), yuzen = el("div", "yuzen", canavar, tekne), kok = el("div", "fig bardak deniz", yuzen, svg("svg", { viewBox: "0 0 300 200", preserveAspectRatio: "xMidYMin slice", "aria-hidden": "true" }, su));
  return { kok, ver(oran, kuru) { kok.style.setProperty("--s", sinirla(oran).toFixed(3)); kok.classList.toggle("kuru", kuru); kok.classList.toggle("tamam", oran >= 1); } };
}

const BEN = { ml: "ml içtim", iş: "iş beni bekliyor", "iş sürüyor": "işle uğraşıyorum", "TL aşıldı": "TL aştım", ürün: "şey alacağım", kg: "kiloyum", not: "not tutmuşum", sa: { sleep: "sa uyudum", game: "sa oynadım" }, dk: { game: "dk oynadım" }, gün: "gün var",
  "Seni bekleyen iş yok": "Beni bekleyen iş yok", "Süren iş yok": "Elimde iş yok", "Bekleyen ödeme yok": "Ödeyeceğim bir şey yok", "Henüz ölçüm yok": "Daha tartılmadım", "Alınacak bir şey yok": "Alacağım bir şey yok", "Yeni başlıyor": "Yeni başladım",
  "Oynadığın oyun yok": "Oynadığım oyun yok", "Okuduğun kitap yok": "Okuduğum kitap yok", "İzlediğin bir şey yok": "İzlediğim bir şey yok", "Kulaklıkta bir şey yok": "Kulaklığımda bir şey yok" };
/** What the panels say, as he would write it about himself. */
export function soz(yazi) {
  const b = Object.hasOwn(BEN, yazi) ? BEN[yazi] : null, w = document.body.dataset.w;
  return b ? (typeof b === "string" ? b : b[w] || yazi) : yazi.replace(/^Hedef /, "Hedefim ").replace(/^Toplam (\d+) gün$/, "Toplam $1 gün yaptım");
}

export const EK = {
  cizim: (ad, sinif) => (ad === "is-once" ? karalama("is-bos", `kursun ${sinif}`) : ad.endsWith("-once") ? karalama(ad.slice(0, -5), `kursun ${sinif}`) : karalama(ad, sinif)),
  bardak: deniz, soz,
};
export function kur() {
  const k = document.createElement("div");   // the binding on the left of the page
  k.className = "cilt"; k.setAttribute("aria-hidden", "true");
  k.append(svg("svg", { width: 0, height: 0 }, svg("filter", { id: "el", x: "-10%", y: "-10%", width: "120%", height: "120%" }, svg("feTurbulence", { type: "fractalNoise", baseFrequency: 0.022, numOctaves: 2, seed: 4 }), svg("feDisplacementMap", { in: "SourceGraphic", scale: 9 }))));   // what a compass would have drawn too well
  document.body.append(k);
}
