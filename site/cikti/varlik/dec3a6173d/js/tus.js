// Button panels for a Notion page (an embed): ?w= one of PANELLER, each drawn by a file of its own (sahneDosyasi) in the look
// the owner has chosen (tema.js): most looks share the scenes beside this file, two have their own in a folder.
// The panel key comes from the part of the address after "#", goes out in one request header and is never shown.
// Every number, date and time on screen comes from the server's answer. The panel's name stands above it; &sayfa=<id of a
// Notion page> makes it a link there.
import { bosken, duy, hazirla } from "./tema.js";
import { kurSigdir } from "./sigdir.js";
import { tazele } from "./tazele.js";

const PANELLER = { su: "water", uyku: "sleep", oyun: "game", kitap: "book", aliskanlik: "habit", birak: "quit", bekleyen: "wait", suren: "doing",
  tarihler: "dates", takvim: "month", kisiler: "people", butce: "budget", odeme: "pay", market: "market", antrenman: "train",
  planlar: "plans", saglik: "health", hafiza: "memory", izle: "watch", podcast: "podcast", tema: "theme",
  sinav: "exam", bugun: "today", sayac: "timer", sabah: "morning", gunluk: "diary", karne: "week", borc: "debt",
  ajan: "chat", raf: "chat", sor: "chat", medya: "library" };   // raf and sor: two small boxes the talk took the place of
const SIK = ["habit", "quit", "wait", "doing", "dates", "budget", "pay", "train", "health"];   // COUNCIL's own records: a look costs no time
const BASLIK = { water: ["Su", "damla"], sleep: ["Uyku", "ay"], game: ["Oyunlar", "oyun"], book: ["Kitaplık", "kitapAcik", "Kitap"], habit: ["Alışkanlıklar", "hedef"], quit: ["Alışkanlıklar", "hedef"],
  wait: ["Beni bekleyenler", "saat", "Bekleyenler"], doing: ["Devam edenler", "oynat"], dates: ["Yaklaşan tarihler", "bayrak", "Tarihler"], month: ["Takvim", "takvim", "Takvim"],
  people: ["Doğum günleri", "pastaDogum"], budget: ["Bütçe", "pasta"], pay: ["Yaklaşan ödemeler", "kart", "Ödemeler"], market: ["Market", "sepet"],
  train: ["Antrenman", "halter"], plans: ["Planlarım", "harita"], health: ["Sağlık", "kalp"], memory: ["Hafızada son değişenler", "beyin"],
  watch: ["İzleme", "film"], podcast: ["Podcast", "kulaklik"], theme: ["Tema", "firca"],
  exam: ["Sınava hazırlık", "kep"], today: ["Bugün", "yapilacak"], timer: ["Sayaç", "kumsaati"], morning: ["Sabah yoklaması", "gunes"], diary: ["Günün cümlesi", "defterim"], week: ["Haftanın karnesi", "cubuk"], debt: ["Borçlarım", "zincir"],
  chat: ["Ajanım", "sohbet"], library: ["Medya", "film"] };

const IKIZ = [["aliskanlik", "Yap"], ["birak", "Bırak"]];   // two panels in one frame: what stands beside the name turns from one to the other

export const panelAdi = (arama) => PANELLER[new URLSearchParams(arama).get("w")] || null;

/** What stands above the panel: its icon and name, and the Notion page it leads to, if the address says one. */
export function baslik(arama) {
  const a = new URLSearchParams(arama), ad = panelAdi(arama), sayfa = (a.get("sayfa") || "").replaceAll("-", ""), [yazi, sim, kisa] = BASLIK[ad] || ["", null];   // the third is the name on a phone, where the page around covers the right of the head
  return { yazi: ad === "habit" && a.get("gorunum") === "gecmis" ? "Geçmiş" : yazi, simge: sim, ...(kisa && { kisa }), sayfa: /^[0-9a-f]{32}$/.test(sayfa) ? sayfa : null };
}

/** The file that draws a panel; a look with scenes of its own has them in its folder, but the choice of the look and the talk are one for all. */
export function sahneDosyasi(arama, kendi = "./") {
  const w = new URLSearchParams(arama).get("w");
  return !panelAdi(arama) ? null : w === "tema" ? "./sahne-tema.js" : panelAdi(arama) === "chat" ? "./sahne-ajan.js" : w === "birak" ? "./sahne-birak.js" : w === "aliskanlik" ? `${kendi}yolculuk.js` : `${kendi}sahne-${w}.js`;
}

export function anahtar(diyez) {
  const m = /^#k=([A-Za-z0-9_-]{1,100})$/.exec(diyez || "");
  return m ? m[1] : "";
}

const yeniNo = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, "0")).join("");

function baslat(ana, { kendi = "./" }, { cizim, dugme, el, sekmeler, simge, uyari, yerles }) {
  const haber = document.getElementById("haber"), k = anahtar(location.hash);
  let ad = panelAdi(location.search);
  const bekleyen = {};   // request ids of presses whose answer never came
  let yol = null, sahne = null;   // the panel's own drawing, brought in only for it
  const yan = document.getElementById("yan"), kalem = document.getElementById("duzenle"), geri = document.getElementById("geri");
  const eskiler = new URLSearchParams(location.search).get("gorunum") === "gecmis";   // the past half year: only to look at
  let duzen = null, duzenle = null;   // the open form for its rows (duzenle.js), and the file that makes one
  const cift = !eskiler && sekmeler && IKIZ.some(([w]) => PANELLER[w] === ad) ? sekmeler(IKIZ, degis) : null, oteki = {};   // oteki: what the half that is not shown had
  if (cift) { yan.append(cift.kok); yan.parentNode.classList.add("ikizli"); }
  let durum = null, gec = false, mesgul = false, bagli = true, sira = 0, sus = 0, cevap = 0;
  document.body.dataset.w = ad || "";
  const bas_ = baslik(location.search), ust = document.getElementById("baslik");
  ust.append(...[bas_.simge && simge(bas_.simge), el("span", "tek", bas_.yazi || "COUNCIL"), bas_.kisa && el("span", "tek kisa", bas_.kisa)].filter(Boolean)); ust.classList.toggle("kisali", Boolean(bas_.kisa));
  if (bas_.sayfa) { ust.href = ust.dataset.yer + bas_.sayfa; ust.target = "_top"; }
  geri.append(simge("geri"));

  /** A line that comes up as low in the panel as it covers nothing that can be pressed: gone again in a while, unless something went wrong. */
  function soyle(yazi, hata = false) {
    clearTimeout(sus);
    haber.textContent = yazi; haber.classList.toggle("hata", hata);
    if (yazi) yerles(haber, ana); else { haber.classList.remove("yerde"); haber.style.cssText = ""; }
    if (yazi && !hata) sus = setTimeout(() => { soyle(""); }, 3500);
  }

  async function iste(govde) {
    const r = await fetch(`/api/panel/${ad}`, {
      method: govde ? "POST" : "GET", cache: "no-store", credentials: "omit",
      headers: { Authorization: `Panel ${k}`, ...(govde ? { "Content-Type": "application/json" } : {}) },
      body: govde ? JSON.stringify(govde) : undefined, signal: AbortSignal.timeout(45000),
    });
    return [r.status, await r.json()];
  }
  const kopuk = (kod, c) => kod === 401 || (kod === 404 && c.code === "off");

  /** A look that changes nothing: the other buttons stay on meanwhile, and the state is left as it is. */
  async function bak(action, args = {}) {
    try {
      const [kod, c] = await iste({ action, id: yeniNo(), ...args });
      if (kod === 200) return c.state;
      soyle(c.error || "Bulunamadı.", true);
    } catch { soyle("Yanıt gelmedi. Biraz sonra yeniden dene.", true); }
    return null;
  }

  async function yenile(sozKalsin = false, kacinci = 0) {
    if (mesgul || !bagli) return;
    const no = ++sira;
    try {
      const [kod, c] = await iste();
      if (no !== sira) return;   // a press was made meanwhile: its answer is newer
      if (kod === 200) { durum = c.state; duy(c.theme); if (!sozKalsin && haber.classList.contains("hata")) soyle(""); }
      else { bagli = !kopuk(kod, c); soyle(c.error || "Bir şey ters gitti.", true); }
      if (c.soon && kacinci < 6) setTimeout(() => { if (!document.hidden) yenile(true, kacinci + 1); }, 1500);   // the owner's list is being read just now
    } catch {
      if (no === sira) soyle("Sunucuya ulaşılamıyor.", true);
    }
    ciz();
    clearTimeout(cevap);
    if (durum?.busy && bagli) cevap = setTimeout(() => { if (!document.hidden) yenile(true); }, 3000);   // an agent is writing
  }

  const sigdir = kurSigdir(ana);
  const tuslar = () => document.querySelectorAll("#tus button, #yan button, #geri, #duzenle");
  async function bas(b, action, args = {}) {
    if (mesgul) return false;
    mesgul = true;
    sira++;
    const imza = JSON.stringify([action, args]), no = bekleyen[imza] || yeniNo();
    b.classList.add("basili");
    for (const e of tuslar()) e.disabled = true;
    let oldu = false, yeniDurum = false, gorunum = null;
    try {
      const [kod, c] = await iste({ action, id: no, ...args });
      gorunum = c.theme;
      delete bekleyen[imza];
      if (c.state) { durum = c.state; yeniDurum = true; }
      oldu = kod === 200;
      bagli = !kopuk(kod, c);
      soyle(oldu ? c.note ?? "Tamam." : c.error || "Yazılamadı.", !oldu);
      if (c.code === "forgotten") durum.unutuldu = true;
    } catch {
      bekleyen[imza] = no;   // the same id again: if it did arrive, it is not written twice
      soyle("Yanıt gelmedi. Aynı tuşa tekrar basabilirsin.", true);
    }
    mesgul = false;
    ciz();
    for (const e of tuslar()) { e.disabled = e.dataset.kapali === "1"; e.classList.remove("basili"); }
    b.classList.remove("basili");
    duy(gorunum);
    if (durum?.busy) { clearTimeout(cevap); cevap = setTimeout(() => yenile(true), 2500); }
    if (bagli && (durum === null || !(oldu || yeniDurum))) yenile(true);   // a press was turned down: it may have been changed elsewhere
    return oldu;
  }

  /** Brings in the file that draws the panel of an address. */
  function getir(w) {
    const bu = ad;
    if (!yol) import(sahneDosyasi(`?w=${w}`, kendi)).then((m) => { if (bu !== ad) return; yol = m; if (durum) ciz(); }).catch(() => soyle("Çizim yüklenemedi. Sayfayı yenile.", true));
  }
  /** Turns to the other half of the frame; each keeps its drawing and its last answer. */
  function degis(w) {
    if (mesgul || PANELLER[w] === ad) return;
    oteki[ad] = { yol, sahne, durum };
    ad = PANELLER[w]; ({ yol = null, sahne = null, durum = null } = oteki[ad] || {});
    duzen = null; sira++; clearTimeout(cevap); document.body.dataset.w = ad;
    soyle(""); getir(w); ciz(); yenile();
  }

  function sahneCiz() {
    if (!yol) return [iskelet];
    if (yol.gecmis && eskiler) return [yol.gecmis(durum)];
    if (!sahne) { sahne = yol.sahne({ bas, bak, soyle }); if (sahne.yan) yan.append(sahne.yan); }
    if (duzen) { duzen.ver(durum); return [duzen.kok]; }
    sahne.ver(durum);
    return [sahne.kok];
  }

  async function kalemle() {
    if (duzen) duzen = null;
    else {
      try { duzenle ||= (await import(`${kendi}duzenle.js`)).duzenle; } catch { return soyle("Yüklenemedi. Sayfayı yenile.", true); }
      const kok = sahne?.kok, renkli = kok && (kok.matches("[style*='--ton']") ? kok : kok.querySelector("[style*='--ton']"));   // the drawn looks give the form the colour of its panel
      duzen = duzenle({ ad, ton: renkli?.style.getPropertyValue("--ton"), bas, soyle, kapat: kalemle });
    }
    soyle("");
    ciz();
    if (!duzen) kalem.focus({ preventScroll: true });
  }
  kalem.addEventListener("click", () => { if (!mesgul) kalemle(); });
  geri.addEventListener("click", () => bas(geri, "undo"));

  const iskelet = el("div", "iskelet", el("i"), el("i"), el("i"), el("i"));   // grey lines while the first answer is on its way

  function ciz() {
    const odak = document.activeElement?.dataset?.k;
    let parca;
    if (!ad) parca = [uyari("takvim", "Panel seçilmedi", `?w=${Object.keys(PANELLER).join(", ")}`)];
    else if (!k || !bagli) parca = [uyari("kopuk", "Bağlı değil", "Sunucuda: council notion panels on")];
    else if (!durum) {
      const y = gec && dugme("dg", "Yenile");
      if (y) y.addEventListener("click", () => yenile());
      parca = gec ? [uyari("tarihler", "Bekleniyor", "", y)] : [iskelet];
    } else parca = sahneCiz();
    if (parca.length !== ana.childNodes.length || parca.some((p, i) => p !== ana.childNodes[i])) ana.replaceChildren(...parca);
    if (mesgul) for (const e of tuslar()) e.disabled = true;
    const acik = Boolean(yol && bagli && durum && k) && !eskiler;
    kalem.hidden = !(acik && durum.edit);
    kalem.textContent = duzen ? "Bitti" : "Düzenle";
    geri.hidden = !(acik && durum.undo);
    yan.hidden = !(acik || (cift && k && bagli)) || Boolean(duzen);
    cift?.ver(IKIZ.find(([w]) => PANELLER[w] === ad)[0]);
    if (durum && !ana.classList.contains("duruldu")) setTimeout(() => ana.classList.add("duruldu"), 1500);   // what grows in does it once
    if (odak) ana.querySelector(`[data-k="${CSS.escape(odak)}"]`)?.focus({ preventScroll: true });
    sigdir();
  }

  ciz();
  addEventListener("hashchange", () => location.reload());   // Notion may add the key to a frame that is already open
  const rahat = () => !mesgul && !duzen && ![...ana.querySelectorAll("input")].some((i) => i.value || i === document.activeElement) && !ana.querySelector("textarea:focus, .yolla.hazir, .suruyor");
  bosken(rahat);
  tazele(rahat);
  if (!ad || !k) return;
  getir(new URLSearchParams(location.search).get("w"));
  yenile();
  setTimeout(() => { gec = true; if (!durum) ciz(); }, 5000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) yenile(); });
  setInterval(() => { if (!document.hidden) yenile(); }, SIK.includes(ad) ? 20000 : 60000);
}

if (typeof document !== "undefined") hazirla("css").then(async (t) => {
  const kabuk = await import(t.kendi ? `${t.kendi}kabuk.js` : "./kabuk.js");
  if (t.ek) kabuk.ekle(await import(t.ek));
  baslat(document.getElementById("tus"), t, kabuk);
});
