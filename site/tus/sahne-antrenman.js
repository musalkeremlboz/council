// Training: the chosen day's session on the cover, the week as seven boxes to tick, and the session exercise by exercise.
import { GUNLER, KISA_GUN, cizim, dugme, el, kapat, on, tik } from "./sahne-kit.js";

/** What the day is called: of two programs that take turns, the one whose turn it is. */
export const isim = (g) => (g.part && g.part !== g.program ? g.part : g.name);
const kilo = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
export const olcu = (m) => (m.sets && m.reps ? `${m.sets} × ${m.reps}` : m.reps || (m.sets ? `${m.sets} set` : ""));

export function sahne({ bas }) {
  let d = null, sec = null;
  const hafta = el("div", "hafta"), ad = el("div", "eserad"), alt = el("div", "alt"), not = el("div", "soluk notu"), liste = el("div", "hareketler"), yap = dugme("dg", "Bugün yaptım");
  yap.addEventListener("click", () => bas(yap, "done", {}));
  const kok = el("div", "sahne antren", on("mercan", cizim("antrenman"), ad, alt, el("div", "tuslar", yap)), hafta, not, liste);
  function goster() {
    const g = d.week[sec], hareket = g.moves || [];
    ad.textContent = isim(g) || "Boş gün";
    alt.textContent = [sec === d.weekday ? "Bugün" : GUNLER[sec], g.minutes ? `${g.minutes} dk` : "", hareket.length ? `${hareket.length} hareket` : "", g.done && sec !== d.weekday ? "yapıldı" : ""].filter(Boolean).join(", ");
    not.textContent = g.note || ""; not.hidden = !g.note;
    liste.replaceChildren(...hareket.map((m) => el("div", "hareket", el("span", "tek", m.name), el("b", "", olcu(m)), (m.muscle || m.kilos?.length || m.note) ? el("div", "soluk", ...[m.muscle, m.kilos?.length ? `${m.kilos.map((x) => kilo.format(x)).join(" / ")} kg` : "", m.note].filter(Boolean).map((x) => el("span", "", x))) : null)));
    [...hafta.children].forEach((b, i) => b.classList.toggle("secili", i === sec));
  }
  return {
    kok,
    ver(yeni) {
      if (sec === null || (d && d.weekday !== yeni.weekday)) sec = yeni.weekday;
      d = yeni;
      hafta.replaceChildren(...d.week.map((g, i) => {
        const b = dugme("gunad", KISA_GUN[i], `${GUNLER[i]}: ${isim(g) || "boş"}`), basilir = i <= d.weekday && !g.done && g.name;
        b.title = isim(g) || ""; b.addEventListener("click", () => { sec = i; goster(); });
        return el("div", `haftagun${i === d.weekday ? " bugun" : ""}${i > d.weekday ? " gelecek" : ""}`, b, tik(g.done, `${GUNLER[i]} yaptım`, basilir ? (x) => bas(x, "done", i === d.weekday ? {} : { ago: d.weekday - i }) : null));
      }));
      const b = d.week[d.weekday];
      yap.textContent = b.done ? "Yapıldı" : "Bugün yaptım"; kapat(yap, b.done || !b.name); yap.hidden = !b.name;
      goster();
    },
  };
}
