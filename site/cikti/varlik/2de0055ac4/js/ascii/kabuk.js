// What the page around a panel (../tus.js) takes from this look.
import { dugme as asil, el } from "./sahne-kit.js";
export { el };
export const dugme = (sinif, yazi, ad) => asil(sinif === "dg" ? "" : sinif, yazi, ad);
export const simge = (ad) => (ad === "geri" ? document.createTextNode("geri al") : null);   // names stand alone here
export const cizim = () => el("span");
export const uyari = (_, yazi, alt, ...ek) => el("div", "sahne uyari", el("div", "eserbos", el("div", "", yazi)), alt && el("div", "soz", alt), ...ek);
/** What was done stands in a line of its own under the panel. */
export const yerles = () => {};
