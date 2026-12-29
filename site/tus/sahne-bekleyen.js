// What waits for the owner: how many, and a list with a checkbox for each, its next step under it. "yeni iş" is its last row.
import { bosKapak, buyuk, el, etiket, ikili, on, tik, yeniSatir } from "./sahne-kit.js";

export const kalan = (gun) => (gun === null || gun === undefined ? null : etiket(gun < 0 ? `${-gun} gün geçti` : gun === 0 ? "Bugün" : gun === 1 ? "Yarın" : `${gun} gün`, gun < 0 ? 8 : gun <= 3 ? 2 : 0));

/** A task as a row: ticking it is "done"; its words open when they are touched. */
export function isSatiri(t, bas) {
  const s = el("li", "satir is"), b = tik(false, `${t.name} bitti`, (x) => { s.classList.add("gidiyor"); bas(x, "done", { task: t.id }).then((o) => { if (!o) s.classList.remove("gidiyor"); }); }), yazi = el("div", "isyazi", el("span", "isad", t.name), t.next && el("span", "soluk", t.next));
  yazi.title = t.next || "";
  yazi.addEventListener("click", () => s.classList.toggle("acik"));
  s.append(b, yazi, el("div", "isyan", kalan(t.days), t.area && etiket(t.area)));
  return s;
}

export function sahne({ bas }) {
  const n = buyuk(), acele = el("div", "alt"), resim = ikili("bekleyen", "bos"), liste = el("ul", "liste ikili_"), yeni = yeniSatir("Yeni iş", (ad, b) => bas(b, "add", { name: ad }));
  const kok = el("div", "sahne genis bekle", on("turuncu", resim.kok, n.kok, acele), el("div", "govde", liste, yeni));
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop, yakin = d.tasks.filter((t) => t.days !== null && t.days !== undefined && t.days <= 1).length;
      if (!bosKapak(kok, n, !d.tasks.length, "Seni bekleyen iş yok")) n.yaz(d.tasks.length, "iş"); acele.textContent = yakin ? `${yakin} tanesi acil` : "";
      resim.v(!d.tasks.length);
      liste.replaceChildren(...d.tasks.map((t) => isSatiri(t, bas)));
      liste.scrollTop = kay;
    },
  };
}
