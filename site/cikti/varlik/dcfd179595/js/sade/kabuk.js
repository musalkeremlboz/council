// What the page around a panel (../tus.js) takes from this look.
import { bilinenSimge, dugme as asil, el, simge as ciz } from "./sahne-kit.js";
import { yerles } from "../kabuk.js";
export { el, yerles };
export const dugme = (sinif, yazi, ad) => asil(sinif === "dg" ? "duz" : sinif, yazi, ad);
export const simge = (ad) => ciz(bilinenSimge(ad) ? ad : "secim");
export const cizim = (ad) => simge({ takvim: "liste", kopuk: "carpi", tarihler: "saatc" }[ad] || "liste");
export const uyari = (sim, yazi, alt, ...ek) => el("div", "bos uyari", cizim(sim), el("b", "", yazi), alt && el("span", "", alt), ...ek);
