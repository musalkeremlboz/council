// The page of all works (medya.js) in the looks that share these scenes.
import * as K from "./sahne-kit.js";
import { giydir, medya } from "./medya.js";

const AD = { series: "film", game: "oyun", book: "kitapAcik", podcast: "kulaklik", geri: "sol" };
export const sahne = medya({ ...K, isaret: (ad) => K.simge(AD[ad] || ad) });
await giydir();
