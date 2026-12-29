// The month: Notion's calendar, with what falls on each day as chips. A day opens on touch and tells all of it.
import { AYLAR, GUNLER, KISA_GUN, dugme, el, gunParca, kapat, kutu, simge, sinirla } from "./sahne-kit.js";

export const TUR = { task: ["İş", 5], pay: ["Ödeme", 8], workout: ["Antrenman", 4], birthday: ["Doğum günü", 7], show: ["Yeni bölüm", 6] };
const GUN = 86400000, iso = (u) => new Date(u).toISOString().slice(0, 10);

/** The days a month's page shows: whole weeks from Monday, as dates. */
export function ayGunleri(yil, ay) {
  const ilk = Date.UTC(yil, ay, 1), bas = ilk - ((new Date(ilk).getUTCDay() + 6) % 7) * GUN, son = Date.UTC(yil, ay + 1, 0), hafta = Math.ceil(((son - bas) / GUN + 1) / 7);
  return Array.from({ length: hafta * 7 }, (_, i) => iso(bas + i * GUN));
}

export function sahne({ bas }) {
  let d = null, kay = 0, sec = "";
  const ad = el("span", "ayad"), once = dugme("hayalet simgeli", simge("sol"), "önceki ay"), sonra = dugme("hayalet simgeli", simge("ok"), "sonraki ay"), bugun = dugme("hayalet", "Bugün"), izgara = el("div", "ayizgara"), kart = el("div", "gunkart");
  const yan = el("div", "", ad, once, bugun, sonra), kok = el("div", "sahne takvimli", el("div", "aybas", ...KISA_GUN.map((g) => el("span", "", g))), izgara, kart);
  // the day that was touched: something new for it, and whether it is free of work
  const yeni = kutu("Yeni iş"), ekle = dugme("mavi", "Ekle"), izin = dugme("duz izin", "İzinliyim"), satir = el("div", "tuslar gunsatir", yeni, ekle, izin);
  const eklet = async () => { const name = yeni.value.trim(); if (name && await bas(ekle, "add", { name, date: sec })) yeni.value = ""; else yeni.focus(); };
  yeni.maxLength = 80; ekle.addEventListener("click", eklet);
  yeni.addEventListener("keydown", (e) => { if (e.key === "Enter") eklet(); });
  izin.addEventListener("click", () => bas(izin, "off", { date: sec, on: !d.off.includes(sec) }));
  once.addEventListener("click", () => { kay--; ciz(); });
  sonra.addEventListener("click", () => { kay++; ciz(); });
  bugun.addEventListener("click", () => { kay = 0; sec = ""; ciz(); });
  kok.addEventListener("keydown", (e) => { if (e.key === "Escape") { sec = ""; kartCiz(); } });
  const olaylar = (g) => d.events.filter((x) => x.date === g), cip = (x) => { const c = el("span", `et e${TUR[x.kind]?.[1] ?? 0}`, x.name); c.title = `${TUR[x.kind]?.[0] || ""}: ${x.name}`; return c; };
  function kartCiz() {
    kart.hidden = !sec;
    for (const b of izgara.children) b.classList.toggle("secili", b.dataset.g === sec);
    if (!sec) return;
    const [y, a, g] = gunParca(sec), u = Date.UTC(y, a, g), fark = Math.round((u - Date.UTC(...gunParca(d.today))) / GUN), o = olaylar(sec), bosta = Boolean(d.off?.includes(sec));
    izin.setAttribute("aria-pressed", String(bosta));
    kart.replaceChildren(el("div", "gunbas", el("b", "", `${g} ${AYLAR[a]} ${GUNLER[(new Date(u).getUTCDay() + 6) % 7]}`), el("span", "soluk", fark === 0 ? "bugün" : fark === 1 ? "yarın" : fark > 0 ? `${fark} gün sonra` : `${-fark} gün önce`)), o.length || bosta ? el("div", "secimler", ...o.map(cip), ...(bosta ? [el("span", "et e4", "İzinli")] : [])) : el("span", "soluk", "Bir şey yok"), ...(d.off ? [satir] : []));
  }
  function ciz() {
    kay = sinirla(kay, 0, 3);
    const [by, ba] = gunParca(d.today), t = new Date(Date.UTC(by, ba + kay, 1)), y = t.getUTCFullYear(), a = t.getUTCMonth();
    ad.textContent = `${AYLAR[a]} ${y}`;
    kapat(once, kay <= 0); kapat(sonra, kay >= 3); bugun.hidden = !kay;
    izgara.replaceChildren(...ayGunleri(y, a).map((g) => {
      const [, ga, gn] = gunParca(g), o = olaylar(g), b = dugme(`gun${ga === a ? "" : " baska"}${g === d.today ? " bugun" : ""}${g < d.today ? " gecti" : ""}${d.off?.includes(g) ? " izin" : ""}`, "", `${gn} ${AYLAR[ga]}${o.length ? `: ${o.map((x) => x.name).join(", ")}` : ""}`);
      b.dataset.g = g;
      b.append(el("span", "no", String(gn)), el("span", "olaylar", ...o.slice(0, 3).map(cip)), o.length > 1 ? el("span", "fazla", `+${o.length - 1}`) : "");
      b.addEventListener("click", () => { sec = sec === g ? "" : g; kartCiz(); });
      return b;
    }));
    kartCiz();
  }
  return { kok, yan, ver(yeni) { if (d && d.today !== yeni.today) { kay = 0; sec = ""; } d = yeni; ciz(); } };
}
