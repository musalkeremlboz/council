// The page of all works (../medya.js) with the elements and signs of this look.
import * as K from "./sahne-kit.js";
import { simge } from "./simge.js";
import { giydir, medya } from "../medya.js";

const AD = { series: "film", film: "film", game: "oyun", book: "kitap", podcast: "kulaklik", tik: "tik", carpi: "carpi", geri: "geri" };
export const sahne = medya({ ...K, isaret: (ad) => (AD[ad] ? simge(AD[ad]) : null) });
await giydir();
