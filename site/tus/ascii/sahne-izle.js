// Watching. Two views: what goes on, a row each with its cover, where it was left and one tick for the next episode; and what
// waits to be begun. A film is seen in one sitting: it only waits, until it is seen.
import { dugme, el, gunAy } from "./sahne-kit.js";
import { cbar, degistiyse, kapakResmi, oynak, puanSor, sekmeler } from "./raflar.js";

const filmMi = (s) => !s.counts?.length && /film/i.test(s.kind);
const EKRAN = [" __________\n|          |\n|    |>    |\n|__________|\n   /    \\"];

export function sahne({ bas }) {
  let d = null, sekme = "simdi";
  const ust = sekmeler([["simdi", "Devam"], ["sira", "Sırada"]], (x) => { sekme = x; ver(d); });
  const diziler = el("ul", "raflist diziler"), sira = el("ul", "raflist"), bos = el("div", "rafbos", oynak(EKRAN), el("div", "ink", "İzlediğin bir şey yok")), soru = el("div", "puansor"), yil = el("span", "soluk tek"), geri = dugme("cip geri", "geri al"), dip = el("div", "rafdip", yil, geri);
  geri.addEventListener("click", () => bas(geri, "undo"));
  const kok = el("div", "sahne duz raflik", bos, diziler, sira, dip, soru);
  kok.style.setProperty("--ton", 200);

  function dizi(s) {
    const film = filmMi(s), n = s.counts[(s.season || 1) - 1] || 0, i = s.episode || 0, toplam = s.counts.reduce((a, b) => a + b, 0), izlenen = toplam && toplam - (s.left ?? 0);
    const sonraki = n && i >= n ? `S${(s.season || 1) + 1} B1` : `S${s.season || 1} B${i + 1}`, son = s.left === 0 && toplam > 0;
    const b = dugme("izledim", "✓", `${s.name}: ${film ? "izledim" : son ? "bitti" : `${sonraki} izlendi`}`);
    b.addEventListener("click", () => bas(b, "next", { show: s.id }));
    const alt = film ? [s.kind, s.minutes && `${s.minutes} dk`] : son ? ["Hepsi izlendi"] : [sonraki, s.called || (s.minutes && `${s.minutes} dk`)];
    return el("li", "rafsat", kapakResmi(s.name, s.cover), el("div", "rafyazi", el("span", "ink", s.name), el("span", "soluk", alt.filter(Boolean).join(", ")), !film && toplam ? cbar(izlenen / toplam) : null,
      !film && (s.next || s.left) ? el("span", "soluk ufakyazi", s.next ? `Yeni bölüm ${gunAy(s.next.date)}` : `${s.left} bölüm kaldı`) : null), b);
  }
  function siradaki(x) {
    const b = dugme("cip", x.film ? "İzledim" : "Başla", `${x.name}: ${x.film ? "izledim" : "izlemeye başla"}`);
    b.addEventListener("click", () => x.film ? bas(b, "watched", { show: x.id }) : bas(b, "start", { show: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return el("li", "rafsat", kapakResmi(x.name, x.cover), el("div", "rafyazi", el("span", "ink", x.name), el("span", "soluk", [x.kind, x.minutes && `${x.minutes} dk`].filter(Boolean).join(", "))), el("div", "rafyan", b));
  }
  function ver(yeni) {
    d = yeni;
    ust.kok.hidden = !d.soon; if (!d.soon) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting });
    const simdi = sekme === "simdi", yok = simdi && !d.shows.length;
    bos.hidden = !yok; diziler.hidden = !simdi || yok; sira.hidden = simdi;
    degistiyse(diziler, d.shows, () => d.shows.map(dizi));
    if (d.soon) degistiyse(sira, d.soon, () => (d.soon.length ? d.soon.map(siradaki) : [el("li", "bosyazi", "Sırada bir şey yok")]));
    yil.textContent = !simdi && d.finished ? `Bu yıl ${d.finished} tane bitirdin` : "";
    geri.hidden = !d.undo; dip.hidden = geri.hidden && !yil.textContent;
    puanSor(soru, d, bas);
  }
  return { kok, yan: ust.kok, ver };
}
