// Water: a glass that fills up as the day's water is drunk. One touch is one drink; what it was is chosen once and stays. The
// week is seven small glasses, each as full as its day was.
import { EK, KISA_GUN, buyuk, degistiyse, dugme, el, haftaGunu, kutu, on, say, sinirla, simge, soz } from "./sahne-kit.js";

const TURLER = { water: ["Su", "bardak"], tea: ["Çay", "cay"], coffee: ["Kahve", "kahve"] };
export function sahne({ bas, soyle }) {
  let d = null, tur = "water", once = null, elde = false;
  const cam = EK.bardak(), bardak = cam.kok;   // what fills up as the day's water is drunk: every look that shares this scene draws its own
  const n = buyuk(), hedef = el("div", "alt"), hafta = el("div", "yudumlar");
  const ic = (ml, b) => bas(b, "add", { ml, kind: tur });
  const miktar = [200, 330, 500].map((ml, i) => { const yazi = el("span", "", `${ml} ml`), b = dugme(`dg ml ml${i}`, "", `${ml} ml iç`); b.append(simge("bardak"), yazi); b.addEventListener("click", () => ic(d?.amounts?.[i] || ml, b)); return b; });
  const baskaTus = dugme("dg acik baskaml", "ml"), baska = kutu("Kaç ml?", "numeric"), ekle = dugme("dg", "Ekle"), vazgec = dugme("dg acik baskaml", simge("carpi"), "Vazgeç");
  const cevir = (v) => { elde = v; for (const b of [...miktar, baskaTus]) b.hidden = v; for (const b of [baska, ekle, vazgec]) b.hidden = !v; if (v) baska.focus({ preventScroll: true }); };
  const elle = () => (/^\s*\d{1,4}\s*$/.test(baska.value) ? ic(Number(baska.value), ekle).then((o) => { if (o) { baska.value = ""; cevir(false); } }) : soyle("Kutuya bir sayı yaz.", true));
  baskaTus.setAttribute("aria-label", "Başka miktar"); baskaTus.addEventListener("click", () => cevir(true)); vazgec.addEventListener("click", () => cevir(false));
  ekle.addEventListener("click", elle); baska.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const turler = el("div", "secimler icecek");
  const kok = on("mavi", null, el("div", "ortasi", el("div", "sol", n.kok, hedef, hafta), bardak), turler, el("div", "tuslar", ...miktar, baskaTus, baska, ekle, vazgec));
  kok.classList.add("sahne", "tam", "su"); cevir(false);
  const turCiz = () => turler.replaceChildren(...d.kinds.filter((t) => TURLER[t]).map((t) => { const b = dugme(`sec${t === tur ? " on" : ""}`, ""); b.append(simge(TURLER[t][1]), TURLER[t][0]); b.setAttribute("aria-pressed", String(t === tur)); b.addEventListener("click", () => { tur = t; turCiz(); }); return b; }));
  return {
    kok,
    ver(yeni) {
      d = yeni;
      const oran = d.goal ? d.total / d.goal : sinirla(d.total / 2500), enc = d.goal || Math.max(...(d.week || []).map((g) => g.ml), 1);
      if (!d.kinds.includes(tur)) tur = d.kinds[0];
      miktar.forEach((b, i) => { if (d.amounts?.[i]) { b.lastChild.textContent = `${d.amounts[i]} ml`; b.setAttribute("aria-label", `${d.amounts[i]} ml iç`); } });
      cam.ver(sinirla(oran), !d.total);
      if (once !== null && d.total > once) { bardak.classList.remove("salla"); void bardak.offsetWidth; bardak.classList.add("salla"); }
      once = d.total;
      const kalan = d.goal ? d.goal - d.total : 0;
      n.yaz(say(d.total), "ml"); hedef.textContent = !d.goal ? "" : soz(kalan > 0 ? `${say(kalan)} ml kaldı` : "Bugünlük tamam");
      degistiyse(hafta, d.week, () => (d.week || []).map((g, i, l) => { const s = el("span", i === l.length - 1 ? "on" : "", el("i"), el("em", "", KISA_GUN[haftaGunu(g.date)])); s.firstChild.style.setProperty("--d", `${(sinirla(g.ml / enc) * 100).toFixed(0)}%`); s.title = `${g.date.slice(8)}.${g.date.slice(5, 7)}: ${say(g.ml)} ml`; return s; }));
      turler.hidden = d.kinds.length < 2; turCiz();
    },
  };
}
