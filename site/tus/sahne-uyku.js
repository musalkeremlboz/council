// Sleep: the same bed awake and asleep, the last seven nights as columns, and what this night was like.
import { EK, KISA_GUN, buyuk, dugme, el, haftaGunu, ikili, on, saatDk, secenek, sutunlar } from "./sahne-kit.js";

export const NOT_RENK = [4, 5, 3, 8];   // the four grades, best first: green, blue, yellow, red

export function sahne({ bas }) {
  let d = null, alindi = 0, saat = 0;
  const n = buyuk(), alt = el("div", "alt"), ay = EK.gece?.(), resim = ay || ikili("uyanik", "uyku"), graf = el("div", "sutunlar grafik"), kalite = el("div", "secimler"), etken = el("div", "secimler");
  const yat = dugme("dg", "Yatıyorum"), kalk = dugme("dg", "Uyandım"), kalk2 = dugme("dg acik", "Uyandım"), once = dugme("dg acik", "−15 dk", "15 dakika öncesi"), sil = dugme("dg acik", "Sil", "saati sil");
  yat.addEventListener("click", () => bas(yat, "bed"));
  for (const b of [kalk, kalk2]) b.addEventListener("click", () => bas(b, "wake"));
  const hangi = () => (d.wake ? "wake" : "bed"), gecen = () => Math.floor((performance.now() - alindi) / 60000);
  once.addEventListener("click", () => { const dk = Math.max(0, d[`${hangi()}_ago`] + gecen()) + 15; if (dk <= 720) bas(once, hangi(), { minutes_ago: dk }); });
  sil.addEventListener("click", () => bas(sil, "clear", { what: hangi() }));
  const kok = on("gece", resim.kok, el("div", "ortasi", el("div", "sol", n.kok, alt)), graf, kalite, etken, el("div", "tuslar", yat, kalk, kalk2, once, sil));
  kok.classList.add("sahne", "tam", "uyku");
  function ciz() {
    const uyuyor = d.bed && !d.wake ? Math.max(0, d.bed_ago + gecen()) : null, enc = 600, dolu = d.week.filter((g) => g.minutes), son = dolu.at(-1);
    sutunlar(graf, d.week.map((g, i, l) => {
      const bu = i === l.length - 1, dk = bu && uyuyor !== null ? uyuyor : g.minutes, r = d.options.quality.indexOf(g.quality);
      return { yazi: KISA_GUN[haftaGunu(g.date)], pay: (dk || 0) / enc, ust: dk ? saatDk(dk) : "", sinif: `${r >= 0 ? `e${NOT_RENK[r]}` : "e6"}${bu ? " on" : ""}${bu && uyuyor !== null ? " canli" : ""}`, ad: g.quality || "" };
    }));
    ay?.ver((uyuyor ?? d.minutes ?? son?.minutes ?? 0) / 480, uyuyor !== null);   // full at eight hours
    kok.classList.toggle("gecesiz", !dolu.length && !d.bed && !d.wake);
    if (uyuyor !== null) n.yaz(saatDk(uyuyor), "sa"); else if (d.minutes || son) n.yaz(saatDk(d.minutes || son.minutes), "sa"); else n.yaz("", "");
    alt.replaceChildren(...(d.bed || d.wake ? [el("div", "", `${d.bed || "?"} yattın`), d.wake && el("div", "", `${d.wake} kalktın`)] : son ? [el("div", "", son === d.week.at(-2) ? "Dün gece" : "Son gece")] : [el("div", "", "Henüz gece yok")]).filter(Boolean), ...(!d.bed && !d.wake ? (d.why || []).slice(0, 1).map((x) => el("div", "", `${x.name}: −${-x.minutes} dk`)) : []));
  }
  return {
    kok,
    ver(yeni) {
      d = yeni; alindi = performance.now();
      const sabah = !d.bed && !d.wake && d.next === "wake", yatmadi = !d.bed && !d.wake;
      yat.hidden = !yatmadi || sabah; kalk2.hidden = yat.hidden; kalk.hidden = Boolean(d.wake) || !yat.hidden; once.hidden = sil.hidden = yatmadi;
      resim.v?.(d.bed && !d.wake);
      ciz();
      kalite.hidden = etken.hidden = !d.wake; kok.classList.toggle("kalkti", Boolean(d.wake));
      if (d.wake) {
        kalite.replaceChildren(...d.options.quality.map((q, i) => secenek(q, d.quality === q, (b) => bas(b, "quality", { value: q }), NOT_RENK[Math.min(i, 3)])));
        etken.replaceChildren(...d.options.factors.map((f) => secenek(f, d.factors.includes(f), (b) => bas(b, "factor", { value: f }))));
      }
      clearInterval(saat);
      if (d.bed && !d.wake) saat = setInterval(() => { if (!document.hidden) ciz(); }, 60000);
    },
  };
}
