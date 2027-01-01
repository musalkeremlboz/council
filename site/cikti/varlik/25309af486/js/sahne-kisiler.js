// Birthdays: the next one on the cover with a cake on its way, and people as rows, each with a round picture of their initials.
import { bosKapak, buyuk, cizim, el, etiket, gunAy, on, renkNo } from "./sahne-kit.js";
import { sure } from "./sahne-bekleyen.js";

const harf = (ad) => ad.trim().split(/\s+/).slice(0, 2).map((x) => x[0]).join("").toLocaleUpperCase("tr");

export function sahne() {
  const n = buyuk(), ad = el("div", "alt guclu iki_"), yas = el("div", "alt"), liste = el("div", "satirlar kisiler"), kok = el("div", "sahne", on("pembe", cizim("kisiler"), n.kok, ad, yas), liste);
  return {
    kok,
    ver(d) {
      const p = d.people[0];
      if (!bosKapak(kok, n, !p, "Yazılı doğum günü yok")) n.yaz(p.days || "Bugün", p.days ? "gün" : ""); ad.textContent = p?.name || ""; yas.textContent = p?.age ? `${p.age} yaş` : "";
      liste.replaceChildren(...d.people.map((x) => el("div", `satir${x.days === 0 ? " bugun" : ""}`, el("span", `yuz e${renkNo(x.name)}`, harf(x.name)), el("div", "isyazi", el("span", "isad", x.name), el("span", "soluk", [gunAy(x.date), x.age ? `${x.age} yaş` : ""].filter(Boolean).join(", "))),
        el("div", "isyan", x.group && etiket(x.group), sure(etiket(x.days === 0 ? "Bugün" : x.days === 1 ? "Yarın" : `${x.days} gün`, x.days <= 7 ? 2 : 0))))));
    },
  };
}
