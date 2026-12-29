// Habits: a card for each, whose drawing goes from "before" to "done" when it is ticked, with the week as squares to touch
// (?w=aliskanlik); and the past half year as small squares (&gorunum=gecmis). Nothing here knows the date: it all comes from
// the server's answer.
import { GUNLER, bos, cizim, dugme, el, ikili, soz, tik, yeniSatir } from "./sahne-kit.js";

/** Which pair of drawings a habit has, by a word in its name, and the colour that goes with it. */
const RESIM = [[/spor|yürü|koş|bisiklet|yüz/, "spor", "mercan"], [/medit|nefes|dua|namaz/, "meditasyon", "mor"], [/plan|düzen|günlük/, "planlama", "sari"], [/gitar|müzik|enstr/, "gitar", "yesil"], [/kitap|oku/, "kitap", "turuncu"]];
const SIRA = ["mavi", "pembe", "yesil", "sari", "mor", "mercan"];
export function habitResmi(ad, i = 0) {
  const k = ad.toLocaleLowerCase("tr"), b = RESIM.find(([r]) => r.test(k));
  return b ? { ad: b[1], renk: b[2] } : { ad: "is", renk: SIRA[i % SIRA.length] };
}

/** The weeks up to today, oldest first: each a Monday-first list of true, false or null (still to come). */
export function haftalar(bugun, gunler, kac = 26) {
  const [y, a, g] = bugun.split("-").map(Number), son = Date.UTC(y, a - 1, g), var_ = new Set(gunler);
  const pazartesi = son - ((new Date(son).getUTCDay() + 6) % 7) * 86400000;
  return Array.from({ length: kac }, (_, i) => Array.from({ length: 7 }, (_, j) => {
    const gun = pazartesi + ((i - kac + 1) * 7 + j) * 86400000;
    return gun > son ? null : var_.has(new Date(gun).toISOString().slice(0, 10));
  }));
}

export function sahne({ bas }) {
  const govde = el("div", "alislar"), yeni = yeniSatir("Yeni alışkanlık", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne alis", govde, yeni), kartlar = new Map();
  let d = null;
  /** A card stays the same element from answer to answer, so its drawing can turn. */
  function kart(h, i) {
    const r = habitResmi(h.name, i), resim = ikili(`${r.ad}-once`, r.ad), kapak = dugme("kapak", resim.kok), ad = el("span", "tek"), kut = tik(false, "", () => cevir()), seri = el("div", "alt tek"), hafta = el("div", "hafta7");
    const k = { kok: el("article", `alkart r-${r.renk}`, kapak, el("div", "alic", el("div", "alad", kut, ad), seri, hafta)) }, oldu = () => Boolean(k.h.week[d.weekday]), cevir = () => bas(kut, "tick", { habit: k.h.id, done: !oldu() });
    kapak.addEventListener("click", cevir);
    k.ver = (yeni_) => {
      k.h = yeni_; const bugun = oldu(); ad.textContent = ad.title = yeni_.name;
      k.kok.classList.toggle("v", bugun); resim.v(bugun);
      kut.classList.toggle("on", bugun); kut.setAttribute("aria-pressed", String(bugun));
      for (const b of [kut, kapak]) b.setAttribute("aria-label", `${yeni_.name}, bugün: ${bugun ? "yapıldı" : "yapılmadı"}`);
      seri.textContent = soz(yeni_.streak > 1 ? `${yeni_.streak} gün üst üste` : yeni_.total ? `Toplam ${yeni_.total} gün` : "Yeni başlıyor");
      hafta.replaceChildren(...yeni_.week.map((v, j) => {
        const m = Boolean(yeni_.excused?.[j]), b = dugme(`g7${v ? " on" : ""}${m ? " mazeret" : ""}${j === d.weekday ? " bugun" : ""}`, "", `${yeni_.name}, ${GUNLER[j]}: ${v ? "yapıldı" : m ? "mazeret" : "yapılmadı"}`);
        b.title = `${GUNLER[j]}${m ? ", mazeret" : ""}`; b.setAttribute("aria-pressed", String(Boolean(v)));
        if (j > d.weekday) { b.disabled = true; b.dataset.kapali = "1"; } else b.addEventListener("click", () => {   // empty, done, excused (twice a month), and round again
          const gun = { habit: yeni_.id, ...(j === d.weekday ? {} : { ago: d.weekday - j }) };
          return m || (v && yeni_.excuses > 0) ? bas(b, "excuse", gun) : bas(b, "tick", { ...gun, done: !v });
        });
        return b;
      }));
    };
    return k;
  }
  return {
    kok,
    ver(yeniDurum) {
      d = yeniDurum;
      yeni.hidden = Boolean(d.full) || d.habits.length >= 4;   // four fill the frame; more are added with "Düzenle"
      for (const id of [...kartlar.keys()]) if (!d.habits.some((h) => h.id === id && kartlar.get(id).adi === h.name)) kartlar.delete(id);
      const sira = d.habits.map((h, i) => { if (!kartlar.has(h.id)) kartlar.set(h.id, Object.assign(kart(h, i), { adi: h.name })); const k = kartlar.get(h.id); k.ver(h); return k.kok; });
      govde.style.setProperty("--n", Math.max(1, d.habits.length));
      const son = sira.length ? sira : [bos("is-once", "Henüz alışkanlık yok")];
      if (son.length !== govde.childNodes.length || son.some((x, i) => x !== govde.childNodes[i])) govde.replaceChildren(...son);
    },
  };
}

// ---------------------------------------------------------------- the past half year

export function gecmis(durum) {
  if (!durum.habits.length) return bos("gecmis", "Henüz alışkanlık yok");
  return el("div", "gecmis", ...durum.habits.map((h, i) => {
    const r = habitResmi(h.name, i), kareler = el("div", "kareler", ...haftalar(durum.today, h.days, 26).flatMap((w) => w.map((v) => el("i", v ? "on" : v === null ? "yok" : ""))));
    kareler.setAttribute("role", "img");
    kareler.setAttribute("aria-label", `${h.name}: son 26 haftada ${h.days.length} gün`);
    return el("section", `gecm r-${r.renk}`, el("div", "gecbas", el("div", "isad", h.name), cizim(r.ad)), kareler, el("div", "alt", `Toplam ${h.total}, seri ${h.streak}, en uzun ${h.best}`));
  }));
}
