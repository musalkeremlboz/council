// What the shelf panels share (books, games, watching, listening): tabs for the header, a work beside its cover, bars and
// numbers made of characters, rows, covers and stars.
import { bloklar, dugme, el, eserli, sinirla } from "./sahne-kit.js";

export function sekmeler(adlar, is) {
  const tuslar = adlar.map(([no, yazi]) => { const b = dugme("sekme", ""); b.addEventListener("click", () => is(no)); return [no, yazi, b]; }), kok = el("div", "sekmeler", ...tuslar.map((t) => t[2]));
  return { kok, ver(simdi, sayi = {}) { for (const [no, yazi, b] of tuslar) { b.replaceChildren(yazi, ...(sayi[no] ? [" ", el("i", "", String(sayi[no]))] : [])); b.setAttribute("aria-pressed", String(no === simdi)); } } };
}

/** A share as a line of characters as wide as its room. */
export function cbar(pay, sinif = "") {
  const dolu = el("i", "", "#".repeat(160));
  dolu.style.width = `${(sinirla(pay) * 100).toFixed(1)}%`;
  const k = el("div", `cbar ${sinif}`, el("span", "", "·".repeat(160)), dolu);
  k.setAttribute("aria-hidden", "true");
  return k;
}

/** A number in blocks with words beside it. */
export function rakam() {
  const pre = el("pre", "rk"), on = el("span", "soluk"), yazi = el("span", "soluk"), duz = el("b", "duzsayi"), kok = el("div", "rakamsat", on, pre, duz, yazi);
  duz.setAttribute("aria-hidden", "true");
  pre.setAttribute("role", "img");
  return { kok, yaz(sayi, sonra = "", once = "") { pre.textContent = bloklar(sayi); kok.classList.toggle("uzun", String(sayi).length > 5); duz.textContent = sayi; pre.setAttribute("aria-label", String(sayi)); yazi.textContent = sonra; on.textContent = once; on.hidden = !once; } };
}

/** A few pictures of characters shown one after another; the first one stays where no motion is wanted. */
export function oynak(kareler, sinif = "", ara = 380) {
  const p = el("pre", `oynak ${sinif}`, kareler[0]);
  p.setAttribute("aria-hidden", "true");
  let i = 0;
  if (kareler.length > 1 && !matchMedia("(prefers-reduced-motion: reduce)").matches) setInterval(() => { if (!document.hidden && p.isConnected && p.offsetParent) p.textContent = kareler[++i % kareler.length]; }, ara);
  return p;
}

/** The work a panel is about: its name over the cover and what is said of it; `yoksa` and a drawing where there is none. */
export function eser(ton, resim) {
  const kok = el("div", "sahne rafic"), e = eserli(kok, ton), once = dugme("cip ok", "‹", "Önceki"), sonra = dugme("cip ok", "›", "Sonraki"), geri = dugme("cip geri", "geri al"), yon = el("div", "yon", once, sonra, geri);
  const durum = el("div", "raficdurum"), tuslar = el("div", "tuslar");
  let sira = [], simdi = "", sec = null;
  for (const [b, y] of [[once, -1], [sonra, 1]]) b.addEventListener("click", () => sec(sira[(sira.indexOf(simdi) + y + sira.length) % sira.length]));
  kok.querySelector(".eserbos").prepend(oynak(resim, "bosresim", 700));
  kok.append(yon, durum, tuslar);
  return {
    dis: e.dis, kok, durum, tuslar, geri, yaz: e.yaz,
    secenek(ids, secili, is) { sira = ids; simdi = secili; sec = is; once.hidden = sonra.hidden = ids.length < 2; },
    yonCiz() { yon.hidden = once.hidden && geri.hidden; },
  };
}

/** A small cover: its picture, or the first letters of its name in a frame. */
export function kapakResmi(ad, adres, sinif = "") {
  const harf = ad.split(/\s+/).slice(0, 2).map((s) => s[0] || "").join("").toLocaleUpperCase("tr"), k = el("span", `kapakr ${sinif}`, el("span", "kapakad", harf));
  let u = null; try { u = new URL(adres); } catch { /* it has none */ }
  if (u && (u.protocol === "https:" || u.origin === location.origin)) {
    const i = el("img"); i.alt = ""; i.decoding = "async"; i.referrerPolicy = "no-referrer"; i.addEventListener("error", () => i.remove()); i.src = adres; k.append(i);
  }
  return k;
}

/** Rows are drawn again only when what they show has changed: a picture's address changes with every answer. */
export function degistiyse(kok, veri, ciz) {
  const no = JSON.stringify(veri, (k, v) => (k === "cover" && typeof v === "string" ? v.split("?")[0] : v));
  if (kok.dataset.no === no) return;
  const kay = kok.scrollTop;
  kok.dataset.no = no; kok.replaceChildren(...ciz()); kok.scrollTop = kay;
}

/** Five stars to touch; `is(n, b)`. */
export function puan(deger, is, ad = "") {
  return el("div", "puan", ...[1, 2, 3, 4, 5].map((n) => {
    const b = dugme(`yildiz${n <= deger ? " on" : ""}`, n <= deger ? "★" : "☆", `${ad} ${n} yıldız`.trim());
    b.setAttribute("aria-pressed", String(n <= deger));
    b.addEventListener("click", () => is(n === deger ? 0 : n, b));
    return b;
  }));
}

/** What has just been finished asks for its stars, once. */
export function puanSor(kok, d, bas) {
  kok.hidden = !d.rate;
  if (!d.rate) return kok.replaceChildren();
  const git = (n, b) => bas(b, "rate", { item: d.rate.id, stars: n }), yok = dugme("cip", "×", "Puan verme");
  yok.addEventListener("click", () => git(0, yok));
  kok.replaceChildren(el("span", "tek", el("b", "", d.rate.name), " nasıldı?"), puan(0, git, d.rate.name), yok);
}
