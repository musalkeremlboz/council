// What the page around a panel (../tus.js) takes from this look.
import { dugme as asil, el } from "./sahne-kit.js";
import { simge as ciz } from "./simge.js";
export { el };
export const dugme = (sinif, yazi, ad) => asil(sinif === "dg" ? "" : sinif, yazi, ad);
const AD = { kitapAcik: "kitap", pastaDogum: "pasta", pasta: "sikke", harita: "tabela", beyin: "kitaplar", firca: "tabela" };   // its own names for some
export const simge = (ad) => ciz(AD[ad] || ad);
export const cizim = () => el("span");
export const uyari = (_, yazi, alt, ...ek) => el("div", "sahne uyari", el("div", "eserbos", el("div", "", yazi)), alt && el("div", "soz", alt), ...ek);

/** A small plate over the foot of the picture, where it covers no button; without a picture it stands above the last row. */
export function yerles(haber, ana) {
  const r = [...ana.querySelectorAll("canvas")].find((c) => c.offsetHeight > 60)?.getBoundingClientRect(), en = r && Math.min(innerWidth - 12, Math.max(200, r.width - 24));
  haber.style.cssText = r ? `bottom: ${Math.round(innerHeight - r.bottom + 10)}px; max-width: ${Math.round(en)}px; left: ${Math.round(Math.max(haber.offsetWidth ? Math.min(haber.offsetWidth, en) / 2 + 6 : 0, r.x + r.width / 2))}px` : "";
}
