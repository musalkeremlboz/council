// The page of all works (../medya.js) with the elements of this look; its signs are characters.
import * as K from "./sahne-kit.js";
import * as R from "./raflar.js";
import { giydir, medya } from "../medya.js";

const AD = { series: "[>]", film: "[#]", game: "[+]", book: "[=]", podcast: "(o)", tik: "✓", carpi: "×", geri: "‹ ", ara: "/" };
export const sahne = medya({ ...K, ...R, isaret: (ad) => K.el("span", "isaret_", AD[ad] || "") });
await giydir();
