// The look of everything embedded in the owner's page: button panels and small widgets. One choice for all of them, kept by the
// server (/api/panel/theme) and remembered here so that a page opens in it at once. When it changes, every open frame loads
// itself again in the new one; the dividers are pictures in the page, and the server changes those (council/panels_look.py). &tema=<name> in an address holds that frame to one look (previews, tests).

const YER = "council-tema", KANAL = "council-tema";
/** kabuk: the file with what the page itself needs from a look; css: its sheets, for the panels and for the small widgets;
    resim: the folder of its drawings, when they are files; ek: what it changes in the shared scenes; kendi: a look with scenes of its own. */
export const TEMALAR = {
  karbon: { ad: "Karbon", css: ["tus", "karbon"], wcss: ["widget", "karbon-widget"], ek: "./karbon/ek.js" },
  notion: { ad: "Notion", css: ["tus", "cizim", "mor"], wcss: ["widget", "cizim", "mor-widget"], ek: "./notion/ek.js" },
  renkli: { ad: "Notion renkli", css: ["tus", "cizim"], wcss: ["widget", "cizim"], ek: "./notion/ek.js" },
  kuzu: { ad: "Cult of the Lamb", css: ["tus", "kuzu"], wcss: ["widget", "kuzu-widget"], ek: "./kuzu/ek.js", resim: "kuzu/" },
  piksel: { ad: "Piksel", css: ["piksel"], wcss: ["piksel-widget"], kendi: "./piksel/" },
  ascii: { ad: "ASCII", css: ["ascii"], wcss: ["ascii-widget"], kendi: "./ascii/" },
};
export const ILK = "karbon";
export const bilinen = (ad) => typeof ad === "string" && Object.hasOwn(TEMALAR, ad);

const sabit = (arama) => { const t = new URLSearchParams(arama).get("tema"); return bilinen(t) ? t : ""; };
const oku = () => { try { const t = localStorage.getItem(YER); return bilinen(t) ? t : ""; } catch { return ""; } };   // the browser may keep nothing for a frame
const yaz = (t) => { try { localStorage.setItem(YER, t); } catch { /* then the server is asked each time */ } };

let simdi = ILK, tutulan = false, kanal = null, bos = () => true, bekleyen = 0;
/** The look this frame is shown in. */
export const tema = () => simdi;

async function sor(ms) {
  try {
    const r = await fetch("/api/panel/theme", { cache: "no-store", credentials: "omit", signal: AbortSignal.timeout(ms) }), c = r.ok ? await r.json() : null;
    return bilinen(c?.theme) ? c.theme : "";
  } catch { return ""; }
}

/** Another look: remembered, told to the other frames, and this one loads itself again in it as soon as nothing would be lost. */
export function gec(yeni, duyur = true) {
  if (!bilinen(yeni) || tutulan) return;
  yaz(yeni);
  if (duyur) kanal?.postMessage(yeni);
  clearTimeout(bekleyen);
  if (yeni === simdi) return;
  if (!bos()) { bekleyen = setTimeout(() => gec(yeni, false), 1500); return; }
  document.documentElement.classList.add("gidiyor-tema");   // fades out (stil below), then the new one fades in
  setTimeout(() => location.reload(), matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 170);
}
/** What an answer of the server said about the look; silent when it says nothing. */
export const duy = (yeni) => { if (bilinen(yeni) && yeni !== simdi) gec(yeni); };
/** `f` says whether nothing would be lost by loading again now. */
export const bosken = (f) => { bos = f; };

/** Brings a sheet in; a scene with a sheet of its own (medya.js) asks for it here. */
export const stil = (ad) => new Promise((tamam) => {
  const l = document.createElement("link");
  l.rel = "stylesheet"; l.href = new URL(`../css/${ad}.css`, import.meta.url).href; l.onload = l.onerror = tamam;
  document.head.append(l);
});

/** Chooses the look, brings its sheets in, and answers with it. `css` is "css" for a panel, "wcss" for a small widget. */
export async function hazirla(css) {
  const tut = sabit(location.search), bilinenSon = oku();
  tutulan = Boolean(tut);
  simdi = tut || bilinenSon || await sor(1500) || ILK;
  if (!tut) {
    if (!bilinenSon) yaz(simdi);
    try { kanal = new BroadcastChannel(KANAL); kanal.onmessage = (e) => gec(e.data, false); } catch { /* the storage event says the same */ }
    addEventListener("storage", (e) => { if (e.key === YER) gec(e.newValue, false); });
    if (bilinenSon) sor(8000).then(duy);
    let son = Date.now();
    document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - son > 60000) { son = Date.now(); sor(8000).then(duy); } });
  }
  document.documentElement.dataset.tema = simdi;
  await Promise.all((TEMALAR[simdi][css] || []).map(stil));
  document.documentElement.classList.add("hazir");
  return TEMALAR[simdi];
}
