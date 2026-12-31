// Playing: the game with its cover, how long it was played today, and a clock that runs while it is played.
import { bar, buyuk, dugme, el, eserli, kutu, secenek, sinirla } from "./sahne-kit.js";

const iki = (x) => String(x).padStart(2, "0");
/** A running clock, H:MM:SS. */
export const sayac = (sn) => `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}`;
/** Hours as words. */
export const sureYazi = (saat) => { const dk = Math.round(saat * 60), s = Math.floor(dk / 60); return s ? `${s} sa${dk % 60 ? ` ${dk % 60} dk` : ""}` : `${dk} dk`; };

export function sahne({ bas, soyle }) {
  let d = null, sec = "", alindi = 0, saat = 0;
  const eser = eserli("sari", "oyun", "bos-oyun"), n = buyuk(), alt = el("div", "alt"), ana = dugme("dg", "Başla"), dk = kutu("Kaç dakika", "numeric");
  const oyunla = (is) => (sec ? is(sec) : soyle("Önce oyunu seç.", true));
  const ekler = [[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([m, y]) => { const b = dugme("dg acik", y); b.addEventListener("click", () => oyunla((g) => bas(b, "add", { game: g, minutes: m }))); return b; });
  const saniye = () => d.running.seconds + (performance.now() - alindi) / 1000, unutuldu = () => Boolean(d.running && (d.unutuldu || saniye() > 43200));
  ana.addEventListener("click", () => {
    if (!d.running) return oyunla((g) => bas(ana, "start", { game: g }));
    const m = Number(dk.value);
    if (unutuldu() && !(Number.isInteger(m) && m >= 5 && m <= 720)) return soyle("Kaç dakika oynadın? (5-720)", true);
    return bas(ana, "stop", unutuldu() ? { minutes: m } : {}).then((o) => { if (o) dk.value = ""; });
  });
  // the week, and how much of it the owner wants to play; touched, it offers the hours
  const hafta = dugme("haftasi", ""), sinir = el("div", "secimler sinir");
  let seciyor = false;
  hafta.addEventListener("click", () => { seciyor = !seciyor; ver(d); });
  eser.tuslar.append(dk, ana, ...ekler); eser.durum.append(n.kok, alt, hafta); eser.kok.append(sinir);
  const goster = () => n.yaz(sayac(sinirla(saniye(), 0, 359999)));
  function ver(yeni) {
    d = yeni; alindi = performance.now();
    if (d.running?.id) sec = d.running.id; else if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    const oyun = d.games.find((g) => g.id === sec);
    eser.yaz(d.running?.name || oyun?.name || "", "Oynadığın oyun yok", d.running && !d.running.id ? "" : oyun?.cover);
    eser.secenek(d.running ? [] : d.games.map((g) => g.id), sec, (id) => { sec = id; ver(d); });
    eser.kok.classList.toggle("canli", Boolean(d.running)); n.kok.classList.toggle("saatli", Boolean(d.running));
    ana.textContent = d.running ? "Bitir" : "Başla"; ana.hidden = !d.games.length && !d.running; dk.hidden = !unutuldu();
    for (const b of ekler) b.hidden = Boolean(d.running) || !d.games.length;
    eser.tuslar.hidden = seciyor; sinir.hidden = !seciyor; hafta.hidden = d.week === undefined;
    if (d.week !== undefined) {
      hafta.replaceChildren(el("span", "", d.limit ? `Hafta ${String(Math.round(d.week * 10) / 10).replace(".", ",")} / ${d.limit} sa` : `Bu hafta ${sureYazi(d.week)}`), ...(d.limit ? [bar(d.week / d.limit, d.week > d.limit ? "asti" : "")] : []));
      sinir.replaceChildren(...[0, 5, 8, 12, 20].map((h) => secenek(h ? `${h} sa` : "Sınırsız", (d.limit || 0) === h, (b) => bas(b, "limit", { hours: h }).then(() => { seciyor = false; ver(d); }))));
    }
    clearInterval(saat);
    if (d.running) { goster(); alt.textContent = `${d.running.since} başladı`; saat = setInterval(() => { if (!document.hidden) goster(); }, 1000); }
    else { const m = Math.round(d.today * 60); n.yaz(m >= 60 ? `${Math.floor(m / 60)}:${iki(m % 60)}` : m, m >= 60 ? "sa" : "dk"); alt.textContent = "Bugün"; }
  }
  return { kok: eser.kok, ver };
}
