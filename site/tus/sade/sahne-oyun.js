// Playing: the game's page made small. The clock runs in its own field while it is played.
import { alan, dugme, el, eserli, etiket, kutu, sinirla } from "./sahne-kit.js";

const iki = (x) => String(x).padStart(2, "0");
/** A running clock, H:MM:SS. */
export const sayac = (sn) => `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}`;
/** Hours as words. */
export const sureYazi = (saat) => { const dk = Math.round(saat * 60), s = Math.floor(dk / 60); return s ? `${s} sa${dk % 60 ? ` ${dk % 60} dk` : ""}` : `${dk} dk`; };

export function sahne({ bas, soyle }) {
  let d = null, sec = "", alindi = 0, saat = 0;
  const eser = eserli("oyun", 6), ana = dugme("mavi", "Başla"), dk = kutu("dakika", "numeric"), calisan = el("b", "sayac");
  const oyunla = (is) => (sec ? is(sec) : soyle("Önce oyunu seç.", true));
  const ekler = [[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([n, y]) => { const b = dugme("duz", y); b.addEventListener("click", () => oyunla((g) => bas(b, "add", { game: g, minutes: n }))); return b; });
  const saniye = () => d.running.seconds + (performance.now() - alindi) / 1000, unutuldu = () => Boolean(d.running && (d.unutuldu || saniye() > 43200));
  ana.addEventListener("click", () => {
    if (!d.running) return oyunla((g) => bas(ana, "start", { game: g }));
    const n = Number(dk.value);
    if (unutuldu() && !(Number.isInteger(n) && n >= 5 && n <= 720)) return soyle("Kaç dakika oynadın? (5-720)", true);
    return bas(ana, "stop", unutuldu() ? { minutes: n } : {}).then((o) => { if (o) dk.value = ""; });
  });
  eser.tuslar.append(ana, dk, ...ekler);
  const say = () => { calisan.textContent = sayac(sinirla(saniye(), 0, 359999)); };
  function ver(yeni) {
    d = yeni; alindi = performance.now();
    if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    eser.yaz(d.running?.name || d.games.find((g) => g.id === sec)?.name || (d.games.length ? "Oyununu seç" : ""), "Oynadığın oyun yok", d.running && !d.running.id ? "" : d.games.find((g) => g.id === (d.running?.id || sec))?.cover);
    eser.sec(d.running ? [] : d.games, sec, (id) => { sec = id; ver(d); });
    eser.alanlar.replaceChildren(alan("secim", "Durum", d.running ? etiket("Oynanıyor", 5) : etiket("Bekliyor", 0), d.running && el("span", "soluk", `${d.running.since} başladı`)),
      d.running ? alan("saatc", "Süre", unutuldu() ? "Unutulmuş görünüyor, kaç dakika?" : calisan) : alan("saatc", "Bugün", sureYazi(d.today)));
    ana.textContent = d.running ? "Bitir" : "Başla"; ana.className = d.running ? "kirmizi" : "mavi";
    dk.hidden = !unutuldu();
    for (const b of ekler) b.hidden = Boolean(d.running);
    clearInterval(saat);
    if (d.running) { say(); saat = setInterval(() => { if (!document.hidden) say(); }, 1000); }
  }
  return { kok: eser.kok, ver };
}
