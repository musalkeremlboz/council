// COUNCIL site: page boot. The measuring hook (?denetim=1) starts first so it sees the identity moment build the
// wordmark; then the identity moment (once per session), the copy buttons and, on the home page, the ASCII orbit
// (yorunge.js, loaded only where its canvas is). Without JS, with reduced motion or when a file does not load, the page
// stays as written. The page holds every text: a copy button carries its result labels (data-tamam, data-hata).
import { denetimKur } from "./denetim.js";
import { baslat as yaziKur } from "./sahne/yazi-kur.js";

const GOSTER = 2000;   // ms a copy button shows its result

// Copies the text; false when there is no clipboard or it refuses. Never throws.
export async function kopyala(metin, pano = globalThis.navigator?.clipboard) {
  try {
    if (typeof pano?.writeText !== "function") return false;
    await pano.writeText(metin);
    return true;
  } catch {
    return false;
  }
}

// [data-kopyala="<id>"] copies that element's text. When copying fails the text is selected for the visitor to copy.
function kopyaKur(doc) {
  for (const dugme of doc.querySelectorAll("[data-kopyala]")) {
    const hedef = doc.getElementById(dugme.dataset.kopyala);
    if (!hedef) continue;
    const ilk = dugme.textContent;
    let zaman = 0;
    dugme.addEventListener("click", async () => {
      const tamam = await kopyala(hedef.textContent);
      if (!tamam) doc.getSelection()?.selectAllChildren(hedef);
      dugme.textContent = tamam ? dugme.dataset.tamam : dugme.dataset.hata;
      clearTimeout(zaman);
      zaman = setTimeout(() => { dugme.textContent = ilk; }, GOSTER);
    });
    dugme.hidden = false;
  }
}

// The orbit loads only on the home page, where its canvas is. If it fails, the scenes stay stacked and readable, as without JS.
async function yorunge(doc) {
  if (!doc.getElementById("uzay")) return;
  try {
    await import("./yorunge.js");
  } catch {
    doc.documentElement.classList.remove("yorunge-js", "dogdu", "yedek");
    for (const kimlik of ["uzay", "kare", "soyle", "gun", "oku", "sondur"]) doc.getElementById(kimlik).hidden = true;
    for (const s of doc.querySelectorAll(".sahne")) s.removeAttribute("style");
    doc.querySelector(".s-ust").classList.add("s-ust--dolu");
  }
}

if (globalThis.document) {
  denetimKur(document);
  yaziKur(document);
  kopyaKur(document);
  yorunge(document);
}
