// What is being given up (?w=birak): the other half of the habits' frame. A day without it counts by itself; the owner only says
// when it did not go well. The thing falls apart dot by dot as the days go by, and a slip does not bring it back.
import { EK, GUNLER, bos, buyuk, cizim, dugme, el, simge, soz, yeniSatir } from "./sahne-kit.js";

/** Which thing stands for it, by a word in its name. */
const RESIM = [[/sigara|tütün|puro|nargile|vape|[iı]qos|nikotin/, "b-sigara"], [/telefon|ekran|[iı]nsta|tiktok|twitter|youtube|reels|sosyal|kaydır/, "b-telefon"], [/alkol|içki|bira(?!z)|şarap|rakı/, "b-icki"],
  [/tatlı|şeker|çikolata|abur|cips|fast|hamur|atıştır/, "b-tatli"], [/kahve|kola|enerji|gazoz|asit/, "b-bardak"], [/kumar|bahis|iddaa|şans oyun/, "b-zar"], [/oyun/, "oyun"], [/alışveriş|harca|sipariş/, "market"], [/tırnak|parmak/, "b-tirnak"]];
export const birakResmi = (ad) => RESIM.find(([r]) => r.test(ad.toLocaleLowerCase("tr")))?.[1] || "b-dugum";

/** How much of the thing is gone: the first days show most. */
export const giden = (gun, hedef) => Math.min(1, Math.max(0, gun) / hedef) ** 0.6;

export function sahne({ bas }) {
  const govde = el("div", "alislar birakilan"), yeni = yeniSatir("Bırakmak istediğin", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne alis", govde, yeni), kartlar = new Map();
  let d = null;
  function kart(ilk) {
    const resim = EK.eriyen?.(birakResmi(ilk.name)) || { kok: EK.cizim ? cizim("is") : simge("hedef"), ver() {} }, kapak = el("div", "kapak", resim.kok), ad = el("span", "tek"), gun = buyuk(), uzun = el("div", "alt tek"), hafta = el("div", "hafta7"), kut = dugme("bitir", "Bozdum");
    const k = { kok: el("article", "alkart", kapak, el("div", "alic", el("div", "alad", ad, gun.kok), uzun, el("div", "birakalt", hafta, kut))) }, bozuk = () => k.q.week[d.weekday] === false;
    kut.addEventListener("click", () => bas(kut, "slip", { quit: k.q.id, on: !bozuk() }));
    kapak.addEventListener("pointerenter", (e) => { if (e.pointerType !== "touch") resim.ver(giden(k.q.total, d.goal), true); });
    k.ver = (q) => {
      const once = k.q; k.q = q; ad.textContent = ad.title = q.name;
      const yeniBozuk = Boolean(once) && bozuk() && once.week[d.weekday] !== false;
      if (!q.streak && !bozuk()) gun.yaz("Bugün", ""); else gun.yaz(q.streak, "gün");
      uzun.textContent = soz(q.best > q.streak ? `En uzun ${q.best} gün` : q.streak ? "En uzun süren bu" : "Yeni başlıyor");
      resim.ver(giden(q.total, d.goal), yeniBozuk);
      kut.setAttribute("aria-pressed", String(bozuk())); kut.classList.toggle("on", bozuk()); kut.setAttribute("aria-label", `${q.name}, bugün: ${bozuk() ? "bozuldu, geri al" : "bozdum"}`);
      hafta.replaceChildren(...q.week.map((v, j) => {
        const b = dugme(`g7${v ? " on" : v === false ? " bozuk" : ""}${j === d.weekday ? " bugun" : ""}`, "", `${q.name}, ${GUNLER[j]}: ${v ? "temiz" : v === false ? "bozuldu" : "sayılmıyor"}`);
        b.title = GUNLER[j];
        if (v === null) { b.disabled = true; b.dataset.kapali = "1"; } else b.addEventListener("click", () => bas(b, "slip", { quit: q.id, on: v, ...(j === d.weekday ? {} : { ago: d.weekday - j }) }));
        return b;
      }));
    };
    return k;
  }
  return {
    kok,
    ver(durum) {
      d = durum;
      yeni.hidden = Boolean(d.full) || d.quits.length >= 4;   // four fill the frame; more are added with "Düzenle"
      for (const [id, k] of [...kartlar]) if (!d.quits.some((q) => q.id === id && k.adi === q.name)) kartlar.delete(id);
      const sira = d.quits.map((q) => { if (!kartlar.has(q.id)) kartlar.set(q.id, Object.assign(kart(q), { adi: q.name })); const k = kartlar.get(q.id); k.ver(q); return k.kok; });
      govde.style.setProperty("--n", Math.max(1, d.quits.length));
      const son = sira.length ? sira : [EK.cizim ? bos(EK.eriyen ? "b-dugum" : "is-once", "Henüz bir şey yok") : el("div", "bos", simge("hedef"), el("span", "", "Henüz bir şey yok"))];
      if (sira.length ? son.length !== govde.childNodes.length || son.some((x, i) => x !== govde.childNodes[i]) : !govde.querySelector(".bos")) govde.replaceChildren(...son);
    },
  };
}
