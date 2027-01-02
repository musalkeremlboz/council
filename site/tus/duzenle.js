// Editing what a panel shows, in the panel: its rows in a list, and the chosen one (or a new one) in a form with its name and
// the few cells that panel has. The server decides what may be changed (council/panels_edit.py) and answers with the rows.
import { AYLAR, dugme, el, gunParca, kutu, simge, tl } from "./sahne-kit.js";

// a cell: its icon, its name, what its box takes and an example of it
const HUCRE = { next: ["yazi", "Sıradaki adım", "text", "Boş"], note: ["yazi", "Not", "text", "Boş"], date: ["gun", "Tarih", "decimal", "gün.ay.yıl"], amount: ["sayi", "Tutar", "decimal", "Boş"], count: ["sayi", "Adet", "numeric", "1"] };
const PANEL = { habit: [], quit: ["date"], wait: ["next", "date"], doing: ["next", "date"], dates: ["date", "note"], pay: ["amount", "date"], people: ["date"], market: ["count"] };
const YILSIZ = 1904;   // a birthday whose year is not known, kept in a year that has a 29 February
const iki = (n) => String(n).padStart(2, "0");

export const duzenlenir = (ad) => Object.hasOwn(PANEL, ad);

/** "2027-01-16" as it is typed: "16.01.2027". */
export function tarihYaz(iso) {
  if (!iso) return "";
  const [y, a, g] = gunParca(iso);
  return `${iki(g)}.${iki(a + 1)}${y < 1905 ? "" : `.${y}`}`;
}

/** "16.1.2027", "16/1", "16 ocak" as "2027-01-16", or null. Without a year: a birthday of no known year, the last such day (`gecmis`), else the next one. */
export function tarihOku(yazi, bugun, dogum = false, gecmis = false) {
  const m = /^(\d{1,2})[\s./,-]+(\d{1,2}|\p{L}{3,})(?:[\s./,-]+(\d{4}|\d{2}))?\.?$/u.exec(yazi.trim().toLocaleLowerCase("tr"));
  if (!m) return null;
  const g = Number(m[1]), a = /\d/.test(m[2]) ? Number(m[2]) : AYLAR.findIndex((x) => x.toLocaleLowerCase("tr").startsWith(m[2])) + 1, [by] = gunParca(bugun);
  const iso = (y) => `${y}-${iki(a)}-${iki(g)}`, var_ = (y) => { const d = new Date(Date.UTC(y, a - 1, g)); return a > 0 && d.getUTCMonth() === a - 1 && d.getUTCDate() === g; };
  if (m[3]) { let y = Number(m[3]); if (m[3].length === 2) y += dogum && y > by % 100 ? 1900 : 2000; return var_(y) ? iso(y) : null; }
  if (dogum) return var_(YILSIZ) ? iso(YILSIZ) : null;
  for (let y = by, n = 0; n < 5; n++, y += gecmis ? -1 : 1) if (var_(y) && (gecmis ? iso(y) <= bugun : iso(y) >= bugun)) return iso(y);
  return null;
}

/** "1.250,50" as 1250.5, or null. */
export function tutarOku(yazi) {
  const s = yazi.trim();
  return /^(\d{1,3}(\.\d{3})+|\d+)([.,]\d{1,2})?$/.test(s) ? Number(s.replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".")) : null;
}

const goster = (x, alan) => (alan === "date" ? tarihYaz(x.date) : alan === "amount" ? (x.amount ? tl(x.amount) : "") : alan === "count" ? (x.count > 1 ? `${x.count} adet` : "") : "");
const yazilan = (x, alan) => (alan === "date" ? tarihYaz(x.date) : String(x[alan] ?? "").replace(".", alan === "amount" ? "," : "."));

export function duzenle({ ad, bas, soyle, kapat }) {
  const alanlar = PANEL[ad], kok = el("div", "sahne duzen");
  let d = null, acik = null;   // acik: null for the list, else { id, isim, kutular } with id "" for a new row

  function oku() {   // what the form says, only what differs from the row; null when something cannot be read
    const x = d.edit.find((r) => r.id === acik.id) || {}, out = {}, isim = acik.isim.value.trim();
    if (!isim) return soyle("Bir ad yaz.", true), null;
    if (isim !== x.name) out.name = isim;
    for (const [alan, i] of Object.entries(acik.kutular)) {
      const y = i.value.trim();
      if (y === yazilan(x, alan).trim()) continue;
      if (!y) { if (alan !== "count") out[alan] = alan === "amount" ? 0 : ""; continue; }
      out[alan] = alan === "date" ? tarihOku(y, d.today || new Date().toLocaleDateString("sv"), ad === "people", ad === "quit") : alan === "amount" ? tutarOku(y) : alan === "count" ? (/^\d{1,2}$/.test(y) ? Number(y) : null) : y;
      if (out[alan] === null) return soyle(alan === "date" ? "Tarihi 16.01.2027 gibi yaz." : "Bir sayı yaz.", true), null;
    }
    return out;
  }
  async function kaydet(b) {
    const yeni = !acik.id, yazi = oku();
    if (!yazi) return;
    if (!Object.keys(yazi).length) return listele();
    if (await bas(b, yeni ? "add" : "edit", yeni ? yazi : { item: acik.id, ...yazi })) listele();
  }

  function form(x) {
    const isim = kutu("Ad"), kutular = {}, yaz = dugme("dg", x ? "Kaydet" : "Ekle"), don = dugme("dg acik", "Vazgeç"), sil = x && dugme("dg acik sil", "Sil", `${x.name}: sil`);
    isim.className = "duzad"; isim.maxLength = 200; isim.value = x?.name || "";
    const satirlar = alanlar.map((alan) => {
      const [sim, isim__, tur, ornek] = HUCRE[alan], isim_ = ad === "quit" ? "Başlangıç" : isim__, i = kutular[alan] = kutu(isim_, tur);
      i.placeholder = ornek; i.maxLength = 300; i.value = x ? yazilan(x, alan) : "";
      return el("label", "alan", el("span", "alanad", simge(sim), isim_), i);
    });
    acik = { id: x?.id || "", isim, kutular };
    for (const i of [isim, ...Object.values(kutular)]) i.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); if (!yaz.disabled) kaydet(yaz); } });
    yaz.addEventListener("click", () => kaydet(yaz));
    don.addEventListener("click", () => { soyle(""); listele(); });
    sil?.addEventListener("click", async () => { if (await bas(sil, "remove", { item: x.id })) listele(); });
    kok.replaceChildren(el("div", "duzform", isim, ...satirlar), el("div", "tuslar", yaz, don, sil));
    isim.focus({ preventScroll: true });
  }

  function listele() {
    acik = null;
    const yeni = dugme("yeni", "", "Yeni ekle"), liste = el("div", "duzliste satirlar");
    yeni.append(simge("arti"), "Yeni");
    yeni.disabled = Boolean(d.full); yeni.dataset.kapali = d.full ? "1" : "";
    yeni.addEventListener("click", () => { soyle(""); form(null); });
    for (const x of d.edit) {
      const b = dugme("satir", "", `${x.name}: düzenle`), yan = alanlar.map((a) => goster(x, a)).filter(Boolean).join(", ");
      b.append(el("span", "tek ad", x.name), el("span", "soluk", yan), simge("kalem"));
      b.addEventListener("click", () => { soyle(""); form(x); });
      liste.append(b);
    }
    if (!d.edit.length) liste.append(el("div", "bosyazi", "Burada bir şey yok"));
    kok.replaceChildren(liste, yeni);
  }

  kok.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); if (acik && d.edit.length) listele(); else kapat(); } });
  return {
    kok,
    ver(yeni) {   // an open form stays as it is typed, unless its row is gone
      const ilk = d === null; d = yeni;
      if (ilk && !d.edit.length) form(null); else if (!acik || (acik.id && !d.edit.some((x) => x.id === acik.id))) { const kay = kok.querySelector(".duzliste")?.scrollTop || 0; listele(); kok.querySelector(".duzliste").scrollTop = kay; }
    },
  };
}
