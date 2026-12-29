// Birthdays: people as rows, the next one first, each with a round picture of their initials.
import { bos, el, etiket, gunAy, renkNo } from "./sahne-kit.js";

const harf = (ad) => ad.trim().split(/\s+/).slice(0, 2).map((x) => x[0]).join("").toLocaleUpperCase("tr");

export function sahne() {
  const liste = el("div", "satirlar kisiler"), kok = el("div", "sahne", liste);
  return {
    kok,
    ver(d) {
      liste.replaceChildren(...d.people.map((p) => {
        const s = el("div", `satir${p.days === 0 ? " bugun" : ""}`, el("span", `yuz e${renkNo(p.name)}`, harf(p.name)), el("div", "isyazi", el("span", "isad", p.name), el("span", "soluk", [gunAy(p.date), p.age ? `${p.age} yaş` : ""].filter(Boolean).join(", "))), el("div", "isyan", p.group && etiket(p.group), etiket(p.days === 0 ? "Bugün" : p.days === 1 ? "Yarın" : `${p.days} gün`, p.days <= 7 ? 7 : 0)));
        return s;
      }));
      if (!d.people.length) liste.append(bos("pastaDogum", "Yazılı doğum günü yok"));
    },
  };
}
