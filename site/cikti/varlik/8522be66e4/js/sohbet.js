// A line to one of the owner's agents, and what it answers. The panel for the shelves (sahne-raf.js) says what to put on them; the
// one beside what waits for the owner (sahne-sor.js) asks about it. What an agent writes is shown as words, never as anything else.
import { degistiyse, dugme, el, gunAy, kutu, on, secenek, simge } from "./sahne-kit.js";

/** Panels on the same page tell each other which task is asked about. */
export const KANAL = "council-sor";

export function sohbet({ bas }, { renk, ipucu, ornek, sinif }) {
  let d = null, is = "";
  const metin = kutu(ipucu), yolla = dugme("dg yolla", simge("gonder"), "Gönder"), isler = el("div", "secimler sorulan"), konusma = el("div", "konusma"), kapali = el("div", "alt ajankapali"), ornekler = el("div", "secimler ornekler"), sil = dugme("hayalet", "Temizle");
  metin.maxLength = 500;
  const gonder = async () => { const t = metin.value.trim(); if (t.length < 2) return metin.focus(); if (await bas(yolla, "send", { text: t, ...(is ? { task: is } : {}) })) metin.value = ""; };
  yolla.addEventListener("click", gonder); metin.addEventListener("keydown", (e) => { if (e.key === "Enter" && !yolla.disabled) { e.preventDefault(); gonder(); } });
  sil.addEventListener("click", () => bas(sil, "clear"));
  const kok = on(renk, null, isler, el("div", "yazmasatiri tuslar genisyaz", metin, yolla), kapali, ornekler, konusma);
  kok.classList.add("sahne", "tam", "sohbetli", ...sinif.split(" "));
  try { new BroadcastChannel(KANAL).onmessage = (e) => { if (d?.tasks?.some((t) => t.id === e.data)) { is = e.data; ver(d); metin.focus(); } }; } catch { /* the row above can be touched instead */ }
  function satir(x) {
    const cevap = x.status === "working" ? el("div", "cevap_ yazan_", el("i"), el("i"), el("i")) : el("div", `cevap_${x.status === "done" ? "" : " olmadi"}`, x.answer);
    if (x.status === "working") cevap.setAttribute("aria-label", "Yazıyor");
    return el("article", "soz_", el("div", "soru_", el("span", "", x.text), el("small", "", [x.about, x.date === d.today ? x.time : gunAy(x.date)].filter(Boolean).join(", "))), cevap);
  }
  function ver(yeni) {
    d = yeni;
    const l = [...d.talk].reverse();
    if (is && !d.tasks?.some((t) => t.id === is)) is = "";
    isler.hidden = !d.tasks?.length;
    if (d.tasks) isler.replaceChildren(...d.tasks.map((t) => secenek(t.name, t.id === is, () => { is = is === t.id ? "" : t.id; ver(d); metin.focus({ preventScroll: true }); })));
    metin.placeholder = is ? "Ne sormak istersin?" : ipucu; metin.disabled = !d.ready; yolla.dataset.kapali = d.ready ? "" : "1"; yolla.disabled = !d.ready;
    kapali.hidden = d.ready; kapali.textContent = d.ready ? "" : `${d.agent} şu an mesaj almıyor`;
    const hazir = ornek(is); ornekler.hidden = !d.ready || (l.length > 0 && !is) || !hazir.length;
    ornekler.replaceChildren(...hazir.map((o) => { const b = dugme("sec", o); b.addEventListener("click", () => { metin.value = o; if (is) gonder(); else metin.focus(); }); return b; }));
    sil.hidden = !l.some((x) => x.status !== "working"); konusma.hidden = !l.length;
    degistiyse(konusma, l, () => l.map(satir));
  }
  return { kok, yan: el("div", "", sil), ver };
}
