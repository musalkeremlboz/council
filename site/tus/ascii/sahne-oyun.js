// The games. Two views: the one that is being played (its cover, all its hours, a clock) and the whole collection as covers with
// what became of each and its stars; a cover touched there opens what can be done with it.
import { dugme, el, kutu, secenek, sinirla } from "./sahne-kit.js";
import { cbar, degistiyse, eser, kapakResmi, oynak, puan, puanSor, rakam, sekmeler } from "./raflar.js";

const iki = (x) => String(x).padStart(2, "0"), sayi = (x) => String(Math.round(x * 10) / 10).replace(".", ",");
const sayac = (sn) => `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}`;
const sureYazi = (saat) => { const dk = Math.round(saat * 60), s = Math.floor(dk / 60); return s ? `${s} sa${dk % 60 ? ` ${dk % 60} dk` : ""}` : `${dk} dk`; };
/** What can become of a game: its name in a list, its sign on a cover. */
const HAL = { playing: ["Oynuyorum", "►"], paused: ["Ara verdim", "‖"], wish: ["İstek", "♥"], done: ["Bitirdim", "✓"], dropped: ["Bıraktım", "×"] };
const KOL = ["   _________\n  /  _   o  \\\n | -|_|-  o  |\n  \\___/ \\___/"];
const ATES = ["  ) \n ( )\n(_^_)", " (  \n ) (\n(_^_)", "  ( \n () )\n(_^_)"];

export function sahne({ bas, soyle }) {
  let d = null, sec = "", alindi = 0, saat = 0, sekme = "simdi", suzgec = "", acik = "";
  const e = eser(24, KOL), n = rakam(), ates = oynak(ATES, "", 300), alt = el("div", "soluk"), ana = dugme("", "Başla"), dk = kutu("Kaç dakika", "numeric");
  const ust = sekmeler([["simdi", "Şimdi"], ["raf", "Raf"]], (x) => { sekme = x; ver(d); });
  const oyunla = (is) => (sec ? is(sec) : soyle("Önce oyunu seç.", true));
  const ekler = [[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([m, y]) => { const b = dugme("cip", y); b.addEventListener("click", () => oyunla((g) => bas(b, "add", { game: g, minutes: m }))); return b; });
  const saniye = () => d.running.seconds + (performance.now() - alindi) / 1000, unutuldu = () => Boolean(d.running && (d.unutuldu || saniye() > 43200));
  ana.addEventListener("click", () => {
    if (!d.running) return oyunla((g) => bas(ana, "start", { game: g }));
    const m = Number(dk.value);
    if (unutuldu() && !(Number.isInteger(m) && m >= 5 && m <= 720)) return soyle("Kaç dakika oynadın? (5-720)", true);
    return bas(ana, "stop", unutuldu() ? { minutes: m } : {}).then((o) => { if (o) dk.value = ""; });
  });
  dk.addEventListener("keydown", (k) => { if (k.key === "Enter" && !ana.disabled) ana.click(); });
  e.geri.addEventListener("click", () => bas(e.geri, "undo"));
  // the week, and how much of it the owner wants to play; touched, it offers the hours
  const hafta = dugme("haftasi", ""), sinir = el("div", "secimler sinir"), raf = el("div", "kapaklar"), suz = el("div", "secimler suz"), ayrinti = el("div", "rafayr"), soru = el("div", "puansor sahne duz");
  let seciyor = false;
  hafta.addEventListener("click", () => { seciyor = !seciyor; ver(d); });
  e.tuslar.append(dk, ana, ...ekler); e.durum.append(el("div", "okuyor", ates, n.kok), alt, hafta); e.kok.append(sinir);
  const rafkok = el("div", "sahne duz rafsayfa", suz, raf, ayrinti), kok = el("div", "raflik", e.dis, rafkok, soru);
  kok.style.setProperty("--ton", 24); rafkok.style.setProperty("--ton", 24);
  const goster = () => n.yaz(sayac(sinirla(saniye(), 0, 359999)));
  const hepsi = () => [...d.games.map((g) => ({ ...g, is: "playing", stars: 0 })), ...(d.shelf || [])];

  function rafCiz() {
    const l = hepsi().filter((g) => !suzgec || g.is === suzgec), x = l.find((g) => g.id === acik);
    if (!x) acik = "";
    suz.replaceChildren(...[["", "Hepsi", hepsi().length], ...Object.entries(HAL).map(([k, [ad]]) => [k, ad, k === "playing" ? d.games.length : d.counts?.[k] || 0])].filter(([k, , c]) => !k || c).map(([k, ad, c]) => secenek(`${ad} ${c}`, suzgec === k, () => { suzgec = k; ver(d); })));
    suz.hidden = Boolean(acik);
    degistiyse(raf, [l, acik], () => (l.length ? l.map((g) => {
      const b = dugme(`rafkap${g.id === acik ? " acik" : ""}`, "", `${g.name}: ${HAL[g.is][0]}`);
      b.title = g.name; b.setAttribute("aria-pressed", String(g.id === acik));
      b.append(kapakResmi(g.name, g.cover), el("span", "rozet", HAL[g.is][1]), ...(g.stars ? [el("span", "rafyildiz", `★${g.stars}`)] : []));
      b.addEventListener("click", () => { acik = acik === g.id ? "" : g.id; ver(d); });
      return b;
    }) : [el("div", "bosyazi", "Rafta oyun yok")]));
    ayrinti.hidden = !acik;
    if (x) ayrinti.replaceChildren(el("div", "ayrust", el("b", "tek ink", x.name), ...(x.is === "playing" ? [] : [puan(x.stars, (s, b) => bas(b, "rate", { item: x.id, stars: s }), x.name)])),
      el("div", "secimler", ...Object.entries(HAL).map(([k, [ad]]) => secenek(ad, x.is === k, (b) => (x.is === k ? null : bas(b, "status", { game: x.id, to: k }))))));
  }
  function ver(yeni) {
    d = yeni; alindi = performance.now();
    if (d.running?.id) sec = d.running.id; else if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    const oyun = d.games.find((g) => g.id === sec), simdi = sekme === "simdi";
    ust.kok.hidden = !d.shelf; if (!d.shelf) sekme = "simdi"; ust.ver(sekme, { raf: hepsi().length });
    e.yaz(d.running?.name || oyun?.name || "", "Oynadığın oyun yok", d.running && !d.running.id ? "" : oyun?.cover);
    e.secenek(d.running ? [] : d.games.map((g) => g.id), sec, (id) => { sec = id; ver(d); });
    e.geri.hidden = !d.undo; e.yonCiz();
    ana.textContent = d.running ? "Bitir" : "Başla"; ana.hidden = !d.games.length && !d.running; dk.hidden = !unutuldu();
    for (const b of ekler) b.hidden = Boolean(d.running) || !d.games.length;
    e.tuslar.hidden = seciyor || (ana.hidden && dk.hidden); sinir.hidden = !seciyor; hafta.hidden = d.week === undefined; hafta.setAttribute("aria-expanded", String(seciyor));
    ates.hidden = !d.running;
    e.dis.hidden = !simdi; rafkok.hidden = simdi;
    if (!simdi) rafCiz();
    if (d.week !== undefined) {
      hafta.replaceChildren(el("span", "tek", d.limit ? `Hafta ${sayi(d.week)} / ${d.limit} sa` : `Bu hafta ${sureYazi(d.week)}`), ...(d.limit ? [cbar(d.week / d.limit)] : []));
      hafta.classList.toggle("asti", Boolean(d.limit) && d.week > d.limit);
      sinir.replaceChildren(...[0, 5, 8, 12, 20].map((h) => secenek(h ? `${h} sa` : "Sınırsız", (d.limit || 0) === h, (b) => bas(b, "limit", { hours: h }).then(() => { seciyor = false; ver(d); }))));
    }
    clearInterval(saat);
    if (d.running) { goster(); alt.textContent = `${d.running.since} başladı`; saat = setInterval(() => { if (!document.hidden) goster(); }, 1000); }
    else { const m = Math.round(d.today * 60); n.yaz(m >= 60 ? `${Math.floor(m / 60)}:${iki(m % 60)}` : m, m >= 60 ? "sa" : "dk"); alt.textContent = oyun?.hours ? `Bugün, toplam ${sayi(oyun.hours)} sa` : "Bugün"; }
    puanSor(soru, d, bas);
  }
  return { kok, yan: ust.kok, ver };
}
