// The week beside the one before it: a small card for each thing with two columns, this week in colour and the last one in grey,
// filled by the other panels. It gives no grade.
import { el, gunAy, sinirla } from "./sahne-kit.js";

export function sahne() {
  const aralik = el("b"), liste = el("div", "karneler"), anahtar = el("div", "karne anahtar", aralik, el("span", "", el("i", "e5"), "Bu hafta"), el("span", "", el("i", "gecen"), "Geçen hafta")), kok = el("div", "sahne karneli", liste);
  return {
    kok,
    ver(d) {
      aralik.replaceChildren(el("span", "", gunAy(d.from)), el("span", "", gunAy(d.to)));
      const kay = liste.scrollTop;
      liste.replaceChildren(anahtar, ...d.rows.map((x, i) => {
        const enc = Math.max(x.now, x.before, 1e-9), sutun = (v, s) => { const c = el("i", s); c.style.height = `${(sinirla(v / enc) * 100).toFixed(1)}%`; return c; };
        const k = el("div", `karne e${1 + (i * 3 + 4) % 8}`, el("span", "soluk tek", x.name), el("b", "tek", x.text), el("span", "ciftsutun", sutun(x.before, "gecen"), sutun(x.now, "bu")), el("span", "soluk tek", x.old));
        k.title = `${x.name}: bu hafta ${x.text}, geçen hafta ${x.old}`;
        return k;
      }));
      liste.scrollTop = kay;
    },
  };
}
