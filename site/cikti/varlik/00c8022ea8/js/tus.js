// Button panels for a Notion page (an embed): ?w= one of PANELLER, each drawn by a file of its own (sahneDosyasi): a pastel
// cover with an ink drawing and one large number, and rows or buttons in Notion's visual language under it. The panel key comes from the part of the address after "#", goes out in one request header and is never shown.
// Every number, date and time on screen comes from the server's answer. The panel's name stands above it; &sayfa=<id of a
// Notion page> makes it a link there.
import { cizim, dugme, el, simge } from "./sahne-kit.js";
import { tazele } from "./tazele.js";

const PANELLER = { su: "water", uyku: "sleep", oyun: "game", kitap: "book", aliskanlik: "habit", bekleyen: "wait", suren: "doing",
  tarihler: "dates", takvim: "month", kisiler: "people", butce: "budget", odeme: "pay", market: "market", antrenman: "train",
  planlar: "plans", saglik: "health", hafiza: "memory", izle: "watch", podcast: "podcast" };
const SIK = ["habit", "wait", "doing", "dates", "budget", "pay", "train", "health"];   // COUNCIL's own records: a look costs no time
const BASLIK = { water: ["Su", "damla"], sleep: ["Uyku", "ay"], game: ["Oyunlar", "oyun"], book: ["Kitaplık", "kitapAcik"], habit: ["Alışkanlıklar", "hedef"],
  wait: ["Beni bekleyenler", "saat"], doing: ["Devam edenler", "oynat"], dates: ["Yaklaşan tarihler", "bayrak"], month: ["Takvim", "takvim"],
  people: ["Doğum günleri", "pastaDogum"], budget: ["Bütçe", "pasta"], pay: ["Yaklaşan ödemeler", "kart"], market: ["Market", "sepet"],
  train: ["Antrenman", "halter"], plans: ["Planlarım", "harita"], health: ["Sağlık", "kalp"], memory: ["Hafızada son değişenler", "beyin"],
  watch: ["İzleme", "film"], podcast: ["Podcast", "kulaklik"] };

export const panelAdi = (arama) => PANELLER[new URLSearchParams(arama).get("w")] || null;

/** What stands above the panel: its icon and name, and the Notion page it leads to, if the address says one. */
export function baslik(arama) {
  const a = new URLSearchParams(arama), ad = panelAdi(arama), sayfa = (a.get("sayfa") || "").replaceAll("-", ""), [yazi, sim] = BASLIK[ad] || ["", null];
  return { yazi: ad === "habit" && a.get("gorunum") === "gecmis" ? "Geçmiş" : yazi, simge: sim, sayfa: /^[0-9a-f]{32}$/.test(sayfa) ? sayfa : null };
}

/** The file that draws a panel. */
export function sahneDosyasi(arama) {
  const w = new URLSearchParams(arama).get("w");
  return !panelAdi(arama) ? null : w === "aliskanlik" ? "./yolculuk.js" : `./sahne-${w}.js`;
}

export function anahtar(diyez) {
  const m = /^#k=([A-Za-z0-9_-]{1,100})$/.exec(diyez || "");
  return m ? m[1] : "";
}

const yeniNo = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, "0")).join("");

function baslat(ana) {
  const haber = document.getElementById("haber"), ad = panelAdi(location.search), k = anahtar(location.hash);
  const bekleyen = {};   // request ids of presses whose answer never came
  const dosya = sahneDosyasi(location.search);
  let yol = null, sahne = null;   // the panel's own drawing, brought in only for it
  const yan = document.getElementById("yan"), kalem = document.getElementById("duzenle"), geri = document.getElementById("geri");
  const eskiler = new URLSearchParams(location.search).get("gorunum") === "gecmis";   // the past half year: only to look at
  let duzen = null, duzenle = null;   // the open form for its rows (duzenle.js), and the file that makes one
  let durum = null, gec = false, mesgul = false, bagli = true, sira = 0, sus = 0;
  document.body.dataset.w = ad || "";
  const bas_ = baslik(location.search), ust = document.getElementById("baslik");
  ust.append(...[bas_.simge && simge(bas_.simge), el("span", "tek", bas_.yazi || "COUNCIL")].filter(Boolean));
  if (bas_.sayfa) { ust.href = ust.dataset.yer + bas_.sayfa; ust.target = "_top"; }
  geri.append(simge("geri"));

  /** A line that comes up as low in the panel as it covers nothing that can be pressed: gone again in a while, unless something went wrong. */
  function soyle(yazi, hata = false) {
    clearTimeout(sus);
    haber.textContent = yazi; haber.classList.toggle("hata", hata);
    if (yazi) yerles(); else haber.classList.remove("yerde");
    if (yazi && !hata) sus = setTimeout(() => { soyle(""); }, 3500);
  }

  function yerles() {
    haber.classList.remove("yerde");
    const { offsetWidth: en, offsetHeight: boy } = haber, sol = (innerWidth - en) / 2 - 3, dolu = [...document.querySelectorAll("header button, main button:not(.kapak), main input, main select")].filter((e) => e.offsetHeight).map((e) => e.getBoundingClientRect());
    let alt = 8;
    while (alt < innerHeight - boy - 34 && dolu.some((r) => r.left < sol + en + 6 && r.right > sol && r.top < innerHeight - alt + 3 && r.bottom > innerHeight - alt - boy - 3)) alt += 4;
    const yok = alt >= innerHeight - boy - 34;
    haber.style.bottom = yok ? "" : `${alt}px`; haber.classList.toggle("yerde", yok);   // no such place: it gets a row of its own under the panel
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

  async function yenile(sozKalsin = false, kacinci = 0) {
    if (mesgul || !bagli) return;
    const no = ++sira;
    try {
      const [kod, c] = await iste();
      if (no !== sira) return;   // a press was made meanwhile: its answer is newer
      if (kod === 200) { durum = c.state; if (!sozKalsin && haber.classList.contains("hata")) soyle(""); }
      else { bagli = !kopuk(kod, c); soyle(c.error || "Bir şey ters gitti.", true); }
      if (c.soon && kacinci < 6) setTimeout(() => { if (!document.hidden) yenile(true, kacinci + 1); }, 1500);   // the owner's list is being read just now
    } catch {
      if (no === sira) soyle("Sunucuya ulaşılamıyor.", true);
    }
    ciz();
  }

  const tuslar = () => document.querySelectorAll("#tus button, #yan button, #geri, #duzenle");
  async function bas(b, action, args = {}) {
    if (mesgul) return false;
    mesgul = true;
    sira++;
    const imza = JSON.stringify([action, args]), no = bekleyen[imza] || yeniNo();
    b.classList.add("basili");
    for (const e of tuslar()) e.disabled = true;
    let oldu = false, yeniDurum = false;
    try {
      const [kod, c] = await iste({ action, id: no, ...args });
      delete bekleyen[imza];
      if (c.state) { durum = c.state; yeniDurum = true; }
      oldu = kod === 200;
      bagli = !kopuk(kod, c);
      soyle(oldu ? c.note || "Tamam." : c.error || "Yazılamadı.", !oldu);
      if (c.code === "forgotten") durum.unutuldu = true;
    } catch {
      bekleyen[imza] = no;   // the same id again: if it did arrive, it is not written twice
      soyle("Yanıt gelmedi. Aynı tuşa tekrar basabilirsin.", true);
    }
    mesgul = false;
    ciz();
    for (const e of tuslar()) { e.disabled = e.dataset.kapali === "1"; e.classList.remove("basili"); }
    b.classList.remove("basili");
    if (bagli && (durum === null || !(oldu || yeniDurum))) yenile(true);   // a press was turned down: it may have been changed elsewhere
    return oldu;
  }

  function sahneCiz() {
    if (!yol) return [iskelet];
    if (yol.gecmis && eskiler) return [yol.gecmis(durum)];
    if (!sahne) { sahne = yol.sahne({ bas, soyle }); if (sahne.yan) yan.append(sahne.yan); }
    if (duzen) { duzen.ver(durum); return [duzen.kok]; }
    sahne.ver(durum);
    return [sahne.kok];
  }

  async function kalemle() {
    if (duzen) duzen = null;
    else {
      try { duzenle ||= (await import("./duzenle.js")).duzenle; } catch { return soyle("Yüklenemedi. Sayfayı yenile.", true); }
      duzen = duzenle({ ad, bas, soyle, kapat: kalemle });
    }
    soyle("");
    ciz();
    if (!duzen) kalem.focus({ preventScroll: true });
  }
  kalem.addEventListener("click", () => { if (!mesgul) kalemle(); });
  geri.addEventListener("click", () => bas(geri, "undo"));

  const iskelet = el("div", "iskelet", el("i"), el("i"), el("i"), el("i"));   // grey lines while the first answer is on its way
  const uyari = (resim, yazi, alt, ...ek) => el("div", "bos uyari", cizim(resim), el("b", "", yazi), alt && el("span", "", alt), ...ek);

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
    yan.hidden = !acik || Boolean(duzen);
    if (odak) ana.querySelector(`[data-k="${CSS.escape(odak)}"]`)?.focus({ preventScroll: true });
  }

  ciz();
  addEventListener("hashchange", () => location.reload());   // Notion may add the key to a frame that is already open
  tazele(() => !mesgul && !duzen && ![...ana.querySelectorAll("input")].some((i) => i.value || i === document.activeElement));
  if (!ad || !k) return;
  import(dosya).then((m) => { yol = m; if (durum) ciz(); }).catch(() => soyle("Çizim yüklenemedi. Sayfayı yenile.", true));
  yenile();
  setTimeout(() => { gec = true; if (!durum) ciz(); }, 5000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) yenile(); });
  setInterval(() => { if (!document.hidden) yenile(); }, SIK.includes(ad) ? 20000 : 60000);
}

if (typeof document !== "undefined") baslat(document.getElementById("tus"));
