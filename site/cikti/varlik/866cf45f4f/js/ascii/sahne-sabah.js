// The morning: how it is, and what the body says; the sun comes up over the sea, the higher the better it is. A sign that must
// not wait turns the panel into a warning, one sentence and one call; it gives no diagnosis and no share of anything done.
import { KISA_GUN, el, haftaGunu, sahnecik, secenek } from "./sahne-kit.js";

const RENK = [140, 180, 44, 24, 4];   // the five answers, best first
const GUNES = ["\\  |  /", " .---. ", "-(     )-", " '---' "];
const UYARI = ["           /\\           ", "          /  \\          ", "         / || \\         ", "        /  ||  \\        ", "       /   ..   \\       ", "      /__________\\      "];

export function sahne({ bas }) {
  const kok = el("div", "sahne sabahli"), fig = el("div", "fig sabahfig"), n = el("div", "sayi ink"), alt = el("div", "soz kucukyazi"), uyari = el("div", "acil");
  const nasil = el("div", "dizi orta sarar"), belirti = el("div", "dizi orta sarar"), hafta = el("div", "yedigun");
  kok.style.setProperty("--ton", 36);
  kok.append(fig, el("div", "baslikyazi", n, alt), el("div", "alan_", uyari, nasil, belirti), hafta);
  let d = null, acil = [], once = "";
  const k = sahnecik(kok, fig, [24, 6], (k, x, y, an) => {
    if (!d) return;
    if (acil.length) { k.resim(UYARI, x, y, (c) => k.renk(4, an < 1.6 && Math.floor(an * 6) % 2 ? 0.55 : 1, 85)); return; }
    const yuk = d.level === null ? 0 : [4, 3, 2, 1, 1][d.level], t = Math.min(1, an / 1.3), j = d.level === null ? 5 - t * 2 : 3 - (yuk - 1) * t;   // the row its rays stand on
    const ufuk = y + 5 * k.hh, h = d.level === null ? 36 : [44, 40, 36, 24, 12][d.level];
    GUNES.forEach((satir, i) => {
      const yy = y + (j + i - 0.5) * k.hh;
      if (yy + k.hh * 0.5 < ufuk && yy > y - k.hh * 1.2) k.satir(i === 0 && an < 1.6 && Math.floor(an * 5) % 2 ? " | \\ / | " : satir, x + 12 * k.hw, yy + k.hh * 0.5, k.renk(h, 0.95, 90), true);
    });
    k.satir("________________________", x, ufuk, k.renk(28, 0.7, 40));
    k.satir(an < 1.6 && Math.floor(an * 5) % 2 ? " ~  ~  ~  ~  ~  ~  ~  ~" : "~  ~  ~  ~  ~  ~  ~  ~ ", x, ufuk + k.hh, k.renk(210, 0.65, 55));
    if (d.level !== null && d.level < 2 && an > 1) { k.satir("v", x + 3 * k.hw, y + k.hh, k.renk(220, 0.7, 25)); k.satir("v", x + 20 * k.hw, y + 2 * k.hh, k.renk(220, 0.7, 25)); }
  });
  function ver(d_) {
    d = d_;
    acil = d.signs.filter((x) => x.on && x.stop);
    kok.classList.toggle("acilde", acil.length > 0);
    n.textContent = acil.length ? "Dur ve yardım iste" : "Bu sabah nasılsın?";
    alt.textContent = !acil.length && d.level !== null ? (d.signs.some((x) => x.on) ? "Geçmezse hekimine sor" : "Yazıldı") : "";
    uyari.hidden = !acil.length;
    if (acil.length) { const ara = el("a", "ara", "[ 112'yi ara ]"); ara.href = "tel:112"; ara.target = "_top"; uyari.replaceChildren(el("p", "", `${acil.map((x) => x.name).join(", ")} beklemez. Oruçtaysan bırak, yalnız kalma.`), ara); }
    nasil.replaceChildren(...d.levels.map((x, i) => { const b = secenek(x, d.level === i, (t) => bas(t, "level", { value: i })); b.style.setProperty("--hat", `hsl(${RENK[i]} 55% 46%)`); return b; }));
    belirti.replaceChildren(...d.signs.map((x) => { const b = secenek(x.name, x.on, (t) => bas(t, "sign", { value: x.name })); if (x.stop) b.classList.add("durdur"); return b; }));
    hafta.replaceChildren(...d.week.map((g) => {
      const s = el("span", "", el("i", "", "."), KISA_GUN[haftaGunu(g.date)]);
      if (g.level !== null) { s.firstChild.textContent = ["@", "O", "o", "~", "x"][g.level]; s.firstChild.style.color = `hsl(${RENK[g.level]} 65% 45%)`; }
      s.title = g.level === null ? "" : d.levels[g.level];
      s.setAttribute("aria-label", `${KISA_GUN[haftaGunu(g.date)]}: ${s.title || "yazılmadı"}`);
      return s;
    }));
    const yeni = `${d.level} ${acil.length}`;
    if (once !== yeni) { once = yeni; k.oyna(); if (acil.length) k.sars(8); }
  }
  return { kok, ver: k.durum(ver) };
}
