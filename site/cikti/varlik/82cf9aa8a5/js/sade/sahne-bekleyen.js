// What waits for the owner: a list with a checkbox for each, its next step under it. "yeni iş" is its last row.
import { bos, dugme, el, etiket, tik, yeniSatir } from "./sahne-kit.js";

export const kalan = (gun) => (gun === null || gun === undefined ? null : etiket(gun < 0 ? `${-gun} gün geçti` : gun === 0 ? "Bugün" : gun === 1 ? "Yarın" : `${gun} gün`, gun < 0 ? 8 : gun <= 3 ? 2 : 0));

/** A task as a row: ticking it is "done"; its words open when they are touched, and with them what puts it off. */
export function isSatiri(t, bas, ertele = false) {
  const s = el("li", "satir is"), b = tik(false, `${t.name} bitti`, (x) => bas(x, "done", { task: t.id })), yazi = el("div", "isyazi", el("span", "isad", t.name), t.next && el("span", "soluk", t.next));
  yazi.title = t.next || "";
  yazi.addEventListener("click", () => s.classList.toggle("acik"));
  if (ertele) yazi.append(el("div", "satirek", ...[["tomorrow", "Yarın"], ["weekend", "Hafta sonu"]].map(([to, ad]) => { const e = dugme("bitir", ad, `${t.name}: ${ad.toLocaleLowerCase("tr")} hatırlat`); e.addEventListener("click", (o) => { o.stopPropagation(); bas(e, "later", { task: t.id, to }); }); return e; })));
  s.append(b, yazi, el("div", "isyan", kalan(t.days), t.area && etiket(t.area)));
  return s;
}

export function sahne({ bas }) {
  const liste = el("ul", "liste ikili"), yeni = yeniSatir("Yeni iş", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne bekle", liste, yeni);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.tasks.map((t) => isSatiri(t, bas, d.edit?.some((x) => x.id === t.id))));
      if (!d.tasks.length) liste.append(bos("tik", "Seni bekleyen iş yok"));
      liste.scrollTop = kay;
    },
  };
}
