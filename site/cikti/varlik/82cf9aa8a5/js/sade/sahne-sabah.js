// The morning: how it is, and what the body says, as tags to choose. A sign that must not wait turns the panel into one callout
// with one call; it gives no diagnosis and no share of anything done.
import { KISA_GUN, el, haftaGunu, secenek } from "./sahne-kit.js";

const RENK = [4, 5, 3, 2, 8];   // the five answers, best first
export function sahne({ bas }) {
  const soru = el("div", "eserad"), alt = el("span", "soluk"), nasil = el("div", "secimler boy nasil"), belirti = el("div", "secimler boy belirti"), uyari = el("div", "acil"), hafta = el("div", "yedigun");
  const kok = el("div", "sahne sabahli", el("div", "sabahbas", soru, alt), uyari, nasil, el("div", "soluk ara", "Belirtiler"), belirti, hafta);
  return {
    kok,
    ver(d) {
      const acil = d.signs.filter((x) => x.on && x.stop);
      kok.classList.toggle("acilde", acil.length > 0);
      soru.textContent = acil.length ? "Dur ve yardım iste" : "Bu sabah nasılsın?";
      alt.textContent = !acil.length && d.level !== null ? (d.signs.some((x) => x.on) ? "Geçmezse hekimine sor" : "Yazıldı") : "";
      uyari.hidden = !acil.length;
      if (acil.length) { const ara = el("a", "kirmizi", "112'yi ara"); ara.href = "tel:112"; ara.target = "_top"; uyari.replaceChildren(el("p", "", `${acil.map((x) => x.name).join(", ")} beklemez. Oruçtaysan bırak, yalnız kalma.`), ara); }
      nasil.replaceChildren(...d.levels.map((x, i) => secenek(x, d.level === i, (y) => bas(y, "level", { value: i }), RENK[i])));
      belirti.replaceChildren(...d.signs.map((x) => secenek(x.name, x.on, (y) => bas(y, "sign", { value: x.name }), x.stop ? 8 : 0)));
      hafta.replaceChildren(...d.week.map((g) => { const s = el("span", g.level === null ? "" : `e${RENK[g.level]} var_`, el("i"), KISA_GUN[haftaGunu(g.date)]); s.title = g.level === null ? "" : d.levels[g.level]; return s; }));
    },
  };
}
