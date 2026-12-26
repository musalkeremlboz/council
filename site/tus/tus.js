// Button panels for a Notion page (an embed): ?w= one of PANELLER. Each has a scene of its own (SAHNELER), drawn behind its
// buttons; &gorunum=tus shows su, uyku, oyun and kitap as plain buttons, &boy=kucuk those in a compact form.
// The panel key comes from the part of the address after "#", goes out in one request header and is never shown.
// Every number, date and time on screen comes from the server's answer. The panel's name stands above it; &sayfa=<id of a
// Notion page> makes it a link there.
import { tazele } from "./tazele.js";

const PANELLER = { su: "water", uyku: "sleep", oyun: "game", kitap: "book", aliskanlik: "habit", bekleyen: "wait", suren: "doing",
  tarihler: "dates", takvim: "month", kisiler: "people", butce: "budget", odeme: "pay", market: "market", antrenman: "train",
  planlar: "plans", saglik: "health", hafiza: "memory", izle: "watch", podcast: "podcast" };
const SIK = ["habit", "wait", "doing", "dates", "budget", "pay", "train", "health"];   // COUNCIL's own records: a look costs no time
const TURLER = { water: "Su", tea: "Çay", coffee: "Kahve" };
const BASLIK = { water: "Su", sleep: "Uyku", game: "Oyunlar", book: "Kitaplık", habit: "Alışkanlıklar", wait: "Beni bekleyenler", doing: "Devam edenler",
  dates: "Yaklaşan tarihler", month: "Takvim", people: "Doğum günleri", budget: "Bütçe", pay: "Yaklaşan ödemeler", market: "Market", train: "Antrenman",
  plans: "Planlarım", health: "Sağlık", memory: "Hafızada son değişenler", watch: "İzleme", podcast: "Podcast" };

export const panelAdi = (arama) => PANELLER[new URLSearchParams(arama).get("w")] || null;

/** What stands above the panel: its name, and the Notion page it leads to, if the address says one. */
export function baslik(arama) {
  const a = new URLSearchParams(arama), ad = panelAdi(arama), sayfa = (a.get("sayfa") || "").replaceAll("-", "");
  return { yazi: ad === "habit" && a.get("gorunum") === "gecmis" ? "Geçmiş" : BASLIK[ad] || "", sayfa: /^[0-9a-f]{32}$/.test(sayfa) ? sayfa : null };
}

/** The file that draws a panel, or null when it is shown as plain buttons. */
export function sahneDosyasi(arama) {
  const a = new URLSearchParams(arama), w = a.get("w");
  if (!panelAdi(arama) || ["su", "uyku", "oyun", "kitap"].includes(w) && (a.get("gorunum") === "tus" || a.get("boy") === "kucuk")) return null;
  return w === "aliskanlik" ? "./yolculuk.js" : `./sahne-${w}.js`;
}

export function anahtar(diyez) {
  const m = /^#k=([A-Za-z0-9_-]{1,100})$/.exec(diyez || "");
  return m ? m[1] : "";
}

export function cubuk(pay, n) {
  const k = Math.floor(Math.max(0, Math.min(1, pay || 0)) * n + 0.001);
  return "[" + "#".repeat(k) + ".".repeat(n - k) + "]";
}

const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717" };

export function rakamlar(yazi) {
  const satir = (r) => [...yazi].map((c) => (c === ":" ? (r === 1 || r === 3 ? "##" : "  ")
    : [4, 2, 1].map((b) => (RAKAM[c][r] & b ? "##" : "  ")).join(""))).join(" ");
  return [0, 1, 2, 3, 4].map(satir).join("\n");
}

const iki = (x) => String(x).padStart(2, "0");

/** A running clock, H:MM:SS. */
export const sayac = (sn) => `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}`;

/** Minutes as words. */
export function sure(dk) {
  const s = Math.floor(dk / 60), d = Math.round(dk % 60);
  return s ? `${s} sa ${d} dk` : `${d} dk`;
}

export const saat = (s) => `${String(Math.round(s * 100) / 100).replace(".", ",")} sa`;

/** minutes_ago that moves a written time 15 minutes back, or null when that is too far. */
export function geriDakika(once, gecen) {
  if (once === null || once === undefined) return null;
  const dk = Math.max(0, once + Math.floor(gecen / 60)) + 15;
  return dk <= 720 ? dk : null;
}

/** A whole number typed into a box, or null. */
export function sayi(yazi) {
  return /^\s*\d{1,5}\s*$/.test(yazi || "") ? Number(yazi) : null;
}

const yeniNo = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, "0")).join("");

function baslat(ana) {
  const haber = document.getElementById("haber"), ad = panelAdi(location.search), k = anahtar(location.hash);
  const taslak = {}, bekleyen = {};   // what is typed; request ids of presses whose answer never came
  const dosya = sahneDosyasi(location.search);
  let yol = null, sahne = null;   // the panel's own drawing, brought in only for it
  const kalem = document.getElementById("duzenle");
  const eskiler = new URLSearchParams(location.search).get("gorunum") === "gecmis";   // the past half year: only to look at
  let duzen = null, duzenle = null;   // the open form for its rows (duzenle.js), and the file that makes one
  let durum = null, gec = false, alindi = 0, mesgul = false, bagli = true, secilen = "", tur = "water", sira = 0;
  document.body.classList.toggle("kucuk", new URLSearchParams(location.search).get("boy") === "kucuk");
  const bas_ = baslik(location.search), ust = document.getElementById("baslik");
  ust.textContent = bas_.yazi || "COUNCIL";
  if (bas_.sayfa) { ust.href = ust.dataset.yer + bas_.sayfa; ust.target = "_top"; }

  const el = (etiket, sinif, ...ic) => {
    const e = document.createElement(etiket);
    if (sinif) e.className = sinif;
    e.append(...ic.filter((x) => x !== null && x !== undefined && x !== false));
    return e;
  };
  const tus = (yazi, is, { sinif = "", ad: no = yazi, basili = null, renk = null } = {}) => {
    const b = el("button", sinif, renk === null ? null : el("span", `renk r${renk}`), yazi);
    b.type = "button";
    b.dataset.k = no;
    if (basili !== null) { b.setAttribute("aria-pressed", String(basili)); if (basili) b.classList.add("secili"); }
    b.addEventListener("click", () => is(b));
    return b;
  };
  const soyle = (yazi, hata = false) => { haber.textContent = yazi; haber.classList.toggle("hata", hata); };
  const genislik = () => {   // characters that fit across the page
    const e = el("pre", "", "0".repeat(20));
    e.style.cssText = "position:absolute;visibility:hidden";
    document.body.append(e);
    const bir = e.scrollWidth / 20;
    e.remove();
    return Math.max(10, Math.floor((ana.clientWidth || 260) / (bir || 8.4)) - 2);
  };

  function kutu(no, ipucu, tusYazi, gonderilen) {
    const i = el("input");
    i.inputMode = "numeric";
    i.placeholder = ipucu;
    i.setAttribute("aria-label", ipucu);
    i.dataset.k = no;
    i.value = taslak[no] || "";
    i.addEventListener("input", () => { taslak[no] = i.value; });
    const git = (b) => {
      const n = sayi(i.value);
      if (n === null) return soyle("Kutuya bir sayı yaz.", true);
      gonderilen(n, b).then((oldu) => { if (oldu) { taslak[no] = ""; ciz(); } });
    };
    const b = tus(tusYazi, git, { ad: `${no}-tus` });
    i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !mesgul) git(b); });
    return el("div", "kutu", i, b);
  }

  async function iste(govde) {
    const r = await fetch(`/api/panel/${ad}`, {
      method: govde ? "POST" : "GET", cache: "no-store", credentials: "omit",
      headers: { Authorization: `Panel ${k}`, ...(govde ? { "Content-Type": "application/json" } : {}) },
      body: govde ? JSON.stringify(govde) : undefined, signal: AbortSignal.timeout(45000),
    });
    return [r.status, await r.json()];
  }
  const al = (yeni) => { durum = yeni; alindi = Date.now(); };
  const kopuk = (kod, c) => kod === 401 || (kod === 404 && c.code === "off");

  async function yenile(sozKalsin = false, kacinci = 0) {
    if (mesgul || !bagli) return;
    const no = ++sira;
    try {
      const [kod, c] = await iste();
      if (no !== sira) return;   // a press was made meanwhile: its answer is newer
      if (kod === 200) { al(c.state); if (!sozKalsin && haber.classList.contains("hata")) soyle(""); }
      else { bagli = !kopuk(kod, c); soyle(c.error || "Bir şey ters gitti.", true); }
      if (c.soon && kacinci < 6) setTimeout(() => { if (!document.hidden) yenile(true, kacinci + 1); }, 1500);   // the owner's list is being read just now
    } catch {
      if (no === sira) soyle("Sunucuya ulaşılamıyor.", true);
    }
    ciz();
  }

  async function bas(b, action, args = {}) {
    if (mesgul) return false;
    mesgul = true;
    sira++;
    const imza = JSON.stringify([action, args]), no = bekleyen[imza] || yeniNo();
    b.classList.add("basili");
    for (const e of ana.querySelectorAll("button")) e.disabled = true;
    if (!dosya) soyle("Yazılıyor…");   // in a scene the press itself shows it
    let oldu = false, yeniDurum = false;
    try {
      const [kod, c] = await iste({ action, id: no, ...args });
      delete bekleyen[imza];
      if (c.state) { al(c.state); yeniDurum = true; }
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
    if (sahne) for (const e of ana.querySelectorAll("button")) { e.disabled = e.dataset.kapali === "1"; e.classList.remove("basili"); }
    if (bagli && (durum === null || !(oldu || yeniDurum))) yenile(true);   // a press was turned down: it may have been changed elsewhere
    return oldu;
  }

  /** The last line: what was done, with the way back beside it. */
  const son = (yazi) => (yazi || durum.undo) && el("div", "son", el("div", "soz", yazi),
    durum.undo ? tus("geri al", (b) => bas(b, "undo"), { sinif: "ufak" }) : null);

  const CIZ = {
    water() {
      const d = durum;
      const ekle = (ml, b) => bas(b, "add", { ml, kind: tur });
      return [
        el("pre", "", cubuk(d.goal ? d.total / d.goal : 0, genislik() - 2)),
        el("div", "baslik", d.goal ? `${d.total} / ${d.goal} ml` : `${d.total} ml`),
        el("div", "uc", ...[200, 330, 500].map((ml) => tus(`${ml} ml`, (b) => ekle(ml, b)))),
        el("div", "uc ek", ...d.kinds.map((t) => tus(TURLER[t] || t, () => { tur = t; ciz(); }, { basili: tur === t }))),
        kutu("ml", "başka miktar (ml)", "ekle", ekle),
        son(d.drinks.slice(0, 2).map((i) => `${i.time} ${i.ml} ${TURLER[i.kind] || "ml"}`).join(" · ")),
      ];
    },
    sleep() {
      const d = durum, gecen = (Date.now() - alindi) / 1000;
      const saatli = (hangi, yazi, ad_) => {   // the button, and once pressed the time in its place
        if (!d[hangi]) return tus(yazi, (b) => bas(b, hangi), { sinif: d.next === hangi ? "ana" : "" });
        const geri = geriDakika(d[`${hangi}_ago`], gecen);
        return el("div", "saatli", el("div", "baslik", `${ad_} ${d[hangi]}`), el("div", "ikili ek",
          geri === null ? null : tus("-15 dk", (b) => bas(b, hangi, { minutes_ago: geri }), { ad: `${hangi}-geri`, sinif: "ufak" }),
          tus("sil", (b) => bas(b, "clear", { what: hangi }), { ad: `${hangi}-sil`, sinif: "ufak" })));
      };
      return [
        el("div", "ikili", saatli("bed", "Yatıyorum", "Yatış"), saatli("wake", "Uyandım", "Uyanış")),
        d.minutes === null ? null : el("div", "baslik", `Uyku: ${sure(d.minutes)}`),
        el("div", "dort", ...d.options.quality.map((q, i) => tus(q, (b) => bas(b, "quality", { value: q }), { basili: d.quality === q, renk: Math.min(i, 3) }))),
        el("div", "uc ek ufaklar", ...d.options.factors.map((f) => tus(f, (b) => bas(b, "factor", { value: f }), { basili: d.factors.includes(f), sinif: "ufak" }))),
      ];
    },
    game() {
      const d = durum;
      if (!d.games.some((g) => g.id === secilen)) secilen = d.games.length === 1 ? d.games[0].id : "";
      const oyunla = (is) => (b) => (secilen ? is(b) : soyle("Önce oyunu seç.", true));
      const parca = [];
      if (d.games.length > 1) parca.push(el("div", "sira", ...d.games.map((g) =>
        tus(g.name, () => { secilen = g.id; soyle(""); ciz(); }, { ad: g.id, basili: secilen === g.id }))));
      else if (d.games.length) { if (!d.running) parca.push(el("div", "baslik", d.games[0].name)); }
      else parca.push(el("div", "soz", "Oynanıyor durumunda oyun yok."));
      if (d.running) {
        const sn = d.running.seconds + (Date.now() - alindi) / 1000, unutuldu = d.unutuldu || sn > 12 * 3600;
        const s = el("pre", "buyuk sayac", rakamlar(sayac(sn)));
        parca.push(el("div", "soz", `${d.running.name} · ${d.running.since} başladı`), s,
          unutuldu ? el("div", "soz", "Unutulmuş görünüyor. Kaç dakika oynadın?") : null,
          unutuldu ? kutu("dk", "dakika (5-720)", "Bitir", (minutes, b) => bas(b, "stop", { minutes }))
            : tus("Bitir", (b) => bas(b, "stop"), { sinif: "ana" }));
      } else if (d.games.length) {
        parca.push(tus("Başla", oyunla((b) => bas(b, "start", { game: secilen })), { sinif: "ana" }));
      }
      if (d.games.length) parca.push(el("div", "uc ek", ...[[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([dk, yazi]) =>
        tus(yazi, oyunla((b) => bas(b, "add", { game: secilen, minutes: dk }))))));
      parca.push(son(`Bugün ${saat(d.today)}`));
      return parca;
    },
    book() {
      if (!durum.books.length) return [el("div", "soz", "Okunuyor durumunda kitap yok.")];
      return durum.books.flatMap((x) => {
        const yaz = (page, b) => bas(b, "page", { book: x.id, page });
        return [
          el("div", "baslik", x.name),
          el("pre", "", cubuk(x.pages ? x.page / x.pages : 0, genislik() - 2)),
          el("div", "soz", x.pages ? `${x.page} / ${x.pages} sayfa` : "Sayfa sayısı yazılı değil"),
          x.pages ? kutu(`s-${x.id}`, "kaldığın sayfa", "kaydet", yaz) : null,
          x.pages ? el("div", "uc", ...[5, 10, 25].map((n) =>
            tus(`+${n}`, (b) => yaz(Math.min(x.pages, x.page + n), b), { ad: `arti${n}-${x.id}` }))) : null,
        ];
      });
    },
  };

  function sahneCiz() {
    if (!yol) return [el("pre", "", "[ .. ]")];
    if (yol.gecmis && eskiler) return [yol.gecmis(durum)];
    sahne ||= yol.sahne({ bas, soyle });
    if (duzen) { duzen.ver(durum); return [duzen.kok]; }
    sahne.ver(durum);
    return [sahne.kok];
  }

  async function kalemle() {
    if (duzen) duzen = null;
    else {
      try { duzenle ||= (await import("./duzenle.js")).duzenle; } catch { return soyle("Yüklenemedi. Sayfayı yenile.", true); }
      const kok = sahne?.kok, renkli = kok && (kok.matches("[style*='--ton']") ? kok : kok.querySelector("[style*='--ton']"));
      duzen = duzenle({ ad, ton: renkli?.style.getPropertyValue("--ton"), bas, soyle, kapat: kalemle });
    }
    soyle("");
    ciz();
    if (!duzen) kalem.focus({ preventScroll: true });
  }
  kalem.addEventListener("click", () => { if (!mesgul) kalemle(); });

  function ciz() {
    const odak = document.activeElement?.dataset?.k;
    let parca;
    if (!ad) parca = [el("div", "soz", `Panel seçilmedi: ?w=${Object.keys(PANELLER).join(", ")}`)];
    else if (!k || !bagli) parca = [el("pre", "", "[ -- ]"), el("div", "baslik", "bağlı değil"), el("div", "soz", "Sunucuda: council notion panels on")];
    else if (!durum) parca = [el("pre", "bekle", "[ .. ]"), ...(gec ? [el("div", "soz", "Bekleniyor"), tus("yenile", () => yenile())] : [])];
    else parca = dosya ? sahneCiz() : CIZ[ad]();
    parca = parca.filter(Boolean);
    if (parca.length !== ana.childNodes.length || parca.some((p, i) => p !== ana.childNodes[i])) ana.replaceChildren(...parca);
    if (mesgul) for (const e of ana.querySelectorAll("button")) e.disabled = true;
    kalem.hidden = !(dosya && yol && bagli && durum?.edit) || eskiler;
    kalem.textContent = duzen ? "kapat" : "düzenle";
    if (odak) ana.querySelector(`[data-k="${CSS.escape(odak)}"]`)?.focus({ preventScroll: true });
  }

  ciz();
  addEventListener("hashchange", () => location.reload());   // Notion may add the key to a frame that is already open
  tazele(() => !mesgul && !duzen && ![...ana.querySelectorAll("input")].some((i) => i.value || i === document.activeElement));
  if (!ad || !k) return;
  if (dosya) import(dosya).then((m) => { yol = m; if (durum) ciz(); }).catch(() => soyle("Çizim yüklenemedi. Sayfayı yenile.", true));
  yenile();
  setTimeout(() => { gec = true; if (!durum) ciz(); }, 5000);
  document.fonts.ready.then(ciz);
  addEventListener("resize", ciz);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) yenile(); });
  setInterval(() => { if (!document.hidden) yenile(); }, SIK.includes(ad) ? 20000 : 60000);
  setInterval(() => {   // only the running clock moves between two answers
    const s = ana.querySelector(".sayac");
    if (s && durum?.running && !document.hidden) s.textContent = rakamlar(sayac(durum.running.seconds + (Date.now() - alindi) / 1000));
  }, 1000);
}

if (typeof document !== "undefined") baslat(document.getElementById("tus"));
