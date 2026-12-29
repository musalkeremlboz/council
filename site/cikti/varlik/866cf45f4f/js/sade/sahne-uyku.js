// Sleep: a chart of the last seven nights, each in the colour of how it was slept, and the fields of this one under it.
import { alan, dugme, el, haftaGunu, GUNLER, saatDk, secenek, sutunlar } from "./sahne-kit.js";

export const NOT_RENK = [4, 5, 3, 8];   // the four grades, best first: green, blue, yellow, red

export function sahne({ bas }) {
  let d = null, alindi = 0, saat = 0;
  const graf = el("div", "sutunlar grafik"), alanlar = el("div", "alanlar"), kalite = el("div", "secimler"), etken = el("div", "secimler"), neden = el("div", "soluk ortali");
  const yat = dugme("mavi", "Yatıyorum"), kalk = dugme("mavi", "Uyandım"), kalk2 = dugme("duz", "Uyandım"), yan = el("div", "", kalk2, yat, kalk);
  yat.addEventListener("click", () => bas(yat, "bed"));
  for (const b of [kalk, kalk2]) b.addEventListener("click", () => bas(b, "wake"));
  const hangi = () => (d.wake ? "wake" : "bed"), gecen = () => Math.floor((performance.now() - alindi) / 60000);
  const once = dugme("hayalet", "−15 dk", "15 dakika öncesi"), sil = dugme("hayalet", "Sil", "saati sil");
  once.addEventListener("click", () => { const dk = Math.max(0, d[`${hangi()}_ago`] + gecen()) + 15; if (dk <= 720) bas(once, hangi(), { minutes_ago: dk }); });
  sil.addEventListener("click", () => bas(sil, "clear", { what: hangi() }));
  const kok = el("div", "sahne uyku", graf, neden, alanlar, kalite, etken);
  function grafCiz() {
    const uyuyor = d.bed && !d.wake ? d.bed_ago + gecen() : null, enc = 600;
    sutunlar(graf, d.week.map((g, i, l) => {
      const son = i === l.length - 1, dk = son && uyuyor !== null ? uyuyor : g.minutes, r = d.options.quality.indexOf(g.quality);
      return { yazi: GUNLER[haftaGunu(g.date)][0], pay: (dk || 0) / enc, ust: dk ? saatDk(dk) : "", sinif: `${r >= 0 ? `e${NOT_RENK[r]}` : "e6"}${son ? " on" : ""}${son && uyuyor !== null ? " canli" : ""}`, ad: g.quality || "" };
    }));
  }
  return {
    kok, yan,
    ver(yeni) {
      d = yeni; alindi = performance.now();
      const sabah = !d.bed && !d.wake && d.next === "wake";
      yat.hidden = Boolean(d.bed || d.wake || sabah); kalk2.hidden = yat.hidden; kalk.hidden = Boolean(d.wake) || !yat.hidden;
      grafCiz();
      const az = !d.bed && !d.wake ? d.why?.[0] : null;   // what the shorter nights had in common
      neden.hidden = !az; neden.textContent = az ? `${az.name}: −${-az.minutes} dk` : "";
      alanlar.hidden = !d.bed && !d.wake;
      if (!alanlar.hidden) {
        const duzelt = () => [once, sil];
        alanlar.replaceChildren(alan("saatc", "Yattım", el("span", "", d.bed || "Boş"), ...(hangi() === "bed" ? duzelt() : [])), ...(d.wake ? [alan("saatc", "Kalktım", el("span", "", d.wake), ...duzelt())] : []));
      }
      kalite.hidden = etken.hidden = !d.wake;
      if (d.wake) {
        kalite.replaceChildren(...d.options.quality.map((q, i) => secenek(q, d.quality === q, (b) => bas(b, "quality", { value: q }), NOT_RENK[Math.min(i, 3)])));
        etken.replaceChildren(...d.options.factors.map((f) => secenek(f, d.factors.includes(f), (b) => bas(b, "factor", { value: f }), 0)));
      }
      clearInterval(saat);
      if (d.bed && !d.wake) saat = setInterval(() => { if (!document.hidden) grafCiz(); }, 60000);
    },
  };
}
