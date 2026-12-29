// The month: a calendar with what falls on each day as chips. The chosen day (today, at first) stands on the cover with all of it.
import { AYLAR, GUNLER, KISA_GUN, buyuk, cizim, dugme, el, gunParca, kapat, on, simge, sinirla } from "./sahne-kit.js";

export const TUR = { task: ["İş", 5], pay: ["Ödeme", 8], workout: ["Antrenman", 4], birthday: ["Doğum günü", 7] };
const GUN = 86400000, iso = (u) => new Date(u).toISOString().slice(0, 10);

/** The days a month's page shows: whole weeks from Monday, as dates. */
export function ayGunleri(yil, ay) {
  const ilk = Date.UTC(yil, ay, 1), bas = ilk - ((new Date(ilk).getUTCDay() + 6) % 7) * GUN, son = Date.UTC(yil, ay + 1, 0), hafta = Math.ceil(((son - bas) / GUN + 1) / 7);
  return Array.from({ length: hafta * 7 }, (_, i) => iso(bas + i * GUN));
}

export function sahne() {
  let d = null, kay = 0, sec = "";
  const ad = el("span", "ayad"), once = dugme("hayalet simgeli", simge("sol"), "önceki ay"), sonra = dugme("hayalet simgeli", simge("ok"), "sonraki ay"), bugun = dugme("hayalet", "Bugün"), izgara = el("div", "ayizgara");
  const n = buyuk(), fark_ = el("div", "alt"), olay = el("div", "gunolay");
  const yan = el("div", "", ad, bugun, once, sonra), kok = el("div", "sahne genis takvimli", on("mercan", cizim("takvim"), n.kok, fark_, olay), el("div", "govde", el("div", "aybas", ...KISA_GUN.map((g) => el("span", "", g))), izgara));
  once.addEventListener("click", () => { kay--; ciz(); });
  sonra.addEventListener("click", () => { kay++; ciz(); });
  bugun.addEventListener("click", () => { kay = 0; sec = d.today; ciz(); });
  const olaylar = (g) => d.events.filter((x) => x.date === g), cip = (x) => { const c = el("span", `et e${TUR[x.kind]?.[1] ?? 0}`, x.name); c.title = `${TUR[x.kind]?.[0] || ""}: ${x.name}`; return c; };
  function gunCiz() {
    for (const b of izgara.children) b.classList.toggle("secili", b.dataset.g === sec);
    const [y, a, g] = gunParca(sec), u = Date.UTC(y, a, g), fark = Math.round((u - Date.UTC(...gunParca(d.today))) / GUN), o = olaylar(sec);
    n.yaz(g, AYLAR[a]); fark_.textContent = `${GUNLER[(new Date(u).getUTCDay() + 6) % 7]}${fark === 0 ? "" : fark === 1 ? ", yarın" : fark > 0 ? `, ${fark} gün sonra` : `, ${-fark} gün önce`}`;
    olay.replaceChildren(...o.map(cip));
  }
  function ciz() {
    kay = sinirla(kay, 0, 3);
    const [by, ba] = gunParca(d.today), t = new Date(Date.UTC(by, ba + kay, 1)), y = t.getUTCFullYear(), a = t.getUTCMonth();
    ad.textContent = `${AYLAR[a]} ${y}`;
    kapat(once, kay <= 0); kapat(sonra, kay >= 3); bugun.hidden = !kay && sec === d.today;
    izgara.replaceChildren(...ayGunleri(y, a).map((g) => {
      const [, ga, gn] = gunParca(g), o = olaylar(g), b = dugme(`gun${ga === a ? "" : " baska"}${g === d.today ? " bugun" : ""}${g < d.today ? " gecti" : ""}`, "", `${gn} ${AYLAR[ga]}${o.length ? `: ${o.map((x) => x.name).join(", ")}` : ""}`);
      b.dataset.g = g;
      b.append(el("span", "no", String(gn)), el("span", "olaylar", ...o.slice(0, 3).map(cip)), o.length > 1 ? el("span", "fazla", `+${o.length - 1}`) : "");
      b.addEventListener("click", () => { sec = g; gunCiz(); bugun.hidden = !kay && sec === d.today; });
      return b;
    }));
    gunCiz();
  }
  return { kok, yan, ver(yeni) { if (!sec || (d && d.today !== yeni.today)) { kay = 0; sec = yeni.today; } d = yeni; ciz(); } };
}
