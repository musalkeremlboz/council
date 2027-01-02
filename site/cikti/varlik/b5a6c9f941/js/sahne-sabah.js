// The morning: how it is, and what the body says. A sign that must not wait turns the panel into one sentence and one call;
// it gives no diagnosis and no share of anything done.
import { KISA_GUN, buyuk, cizim, el, haftaGunu, on, secenek, soz } from "./sahne-kit.js";

const RENK = [4, 5, 3, 2, 8];   // the five answers, best first
export function sahne({ bas }) {
  const n = buyuk(), nasil = el("div", "secimler nasil"), belirti = el("div", "secimler belirti"), uyari = el("div", "acil"), hafta = el("div", "yedigun"), alt = el("div", "alt");
  const kok = on("sari", cizim("sabah"), el("div", "ortasi", el("div", "sol", n.kok, alt)), uyari, nasil, belirti, hafta);
  kok.classList.add("sahne", "tam", "sabahli"); n.kok.classList.add("soz");
  return {
    kok,
    ver(d) {
      const acil = d.signs.filter((x) => x.on && x.stop);
      kok.classList.toggle("acilde", acil.length > 0);
      n.yaz(acil.length ? "Dur ve yardım iste" : "Bu sabah nasılsın?");
      alt.textContent = !acil.length && d.level !== null ? soz(d.signs.some((x) => x.on) ? "Geçmezse hekimine sor" : "Yazıldı") : "";
      uyari.hidden = !acil.length;
      if (acil.length) { const ara = el("a", "dg", "112'yi ara"); ara.href = "tel:112"; ara.target = "_top"; uyari.replaceChildren(el("p", "", `${acil.map((x) => x.name).join(", ")} beklemez. Oruçtaysan bırak, yalnız kalma.`), ara); }
      nasil.replaceChildren(...d.levels.map((x, i) => { const b = secenek(x, d.level === i, (y) => bas(y, "level", { value: i })); b.classList.add(`e${RENK[i]}`); return b; }));
      belirti.replaceChildren(...d.signs.map((x) => { const b = secenek(x.name, x.on, (y) => bas(y, "sign", { value: x.name })); if (x.stop) b.classList.add("dur_"); return b; }));
      hafta.replaceChildren(...d.week.map((g) => { const s = el("span", g.level === null ? "" : `e${RENK[g.level]} var_`, el("i"), KISA_GUN[haftaGunu(g.date)]); s.title = g.level === null ? "" : d.levels[g.level]; return s; }));
    },
  };
}
