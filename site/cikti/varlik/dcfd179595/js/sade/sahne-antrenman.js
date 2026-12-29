// Training: the week as seven boxes to tick, and the chosen day's session, exercise by exercise, behind a toggle.
import { GUNLER, dugme, el, etiket, kapat, simge, tik } from "./sahne-kit.js";

/** What the day is called: of two programs that take turns, the one whose turn it is. */
export const isim = (g) => (g.part && g.part !== g.program ? g.part : g.name);
const kilo = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
export const olcu = (m) => (m.sets && m.reps ? `${m.sets} × ${m.reps}` : m.reps || (m.sets ? `${m.sets} set` : ""));

export function sahne({ bas }) {
  let d = null, sec = null, acik = true;
  const hafta = el("div", "hafta"), ad = el("div", "eserad"), etler = el("div", "isyan"), not = el("div", "soluk"), ok = simge("ok"), gor = dugme("ac", ok, "Antrenmanı gör"), sayi = el("span", "soluk"), liste = el("div", "hareketler"), yap = dugme("mavi", "Bugün yaptım"), yan = el("div", "", yap);
  gor.append("Antrenmanı gör", sayi);
  gor.addEventListener("click", () => { acik = !acik; goster(); });
  yap.addEventListener("click", () => bas(yap, "done", {}));
  const kok = el("div", "sahne antren", hafta, el("div", "antrbas", ad, etler), not, gor, liste);
  function goster() {
    const g = d.week[sec], hareket = g.moves || [];
    ad.textContent = isim(g) || "Boş gün";
    etler.replaceChildren(...[sec === d.weekday ? etiket("Bugün", 5) : etiket(GUNLER[sec], 0), g.minutes ? etiket(`${g.minutes} dk`, 0) : null, g.done ? etiket("Yapıldı", 4) : null].filter(Boolean));
    not.textContent = g.note || ""; not.hidden = !g.note;
    gor.hidden = !hareket.length; sayi.textContent = `${hareket.length} hareket`;
    gor.classList.toggle("acik", acik); gor.setAttribute("aria-expanded", String(acik));
    liste.hidden = !acik || !hareket.length;
    liste.replaceChildren(...hareket.map((m) => el("div", "hareket", el("span", "tek", m.name), el("b", "", olcu(m)), (m.muscle || m.kilos?.length || m.note) ? el("div", "soluk", ...[m.muscle, m.kilos?.length ? `${m.kilos.map((x) => kilo.format(x)).join(" / ")} kg` : "", m.note].filter(Boolean).map((x) => el("span", "", x))) : null)));
    [...hafta.children].forEach((b, i) => b.classList.toggle("secili", i === sec));
  }
  return {
    kok, yan,
    ver(yeni) {
      if (sec === null || (d && d.weekday !== yeni.weekday)) sec = yeni.weekday;
      d = yeni;
      hafta.replaceChildren(...d.week.map((g, i) => {
        const b = dugme("gunad", GUNLER[i][0], `${GUNLER[i]}: ${isim(g) || "boş"}`), basilir = i <= d.weekday && !g.done && g.name;
        b.title = isim(g) || ""; b.addEventListener("click", () => { sec = i; goster(); });
        return el("div", `haftagun${i === d.weekday ? " bugun" : ""}${i > d.weekday ? " gelecek" : ""}`, b, tik(g.done, `${GUNLER[i]} yaptım`, basilir ? (x) => bas(x, "done", i === d.weekday ? {} : { ago: d.weekday - i }) : null));
      }));
      const b = d.week[d.weekday];
      yap.textContent = b.done ? "Yapıldı" : "Bugün yaptım"; kapat(yap, b.done || !b.name);
      goster();
    },
  };
}
