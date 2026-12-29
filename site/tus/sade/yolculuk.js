// Habits: a table with a checkbox for each day of the week (?w=aliskanlik), and the past half year as small squares
// (&gorunum=gecmis). Nothing here knows the date: it all comes from the server's answer.
import { GUNLER, bar, bos, el, tik, yeniSatir } from "./sahne-kit.js";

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
  const govde = el("div", "tablo"), yeni = yeniSatir("Yeni alışkanlık", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne alis", govde, yeni);
  return {
    kok,
    ver(d) {
      const kay = govde.scrollTop, gunSinif = (i) => (i === d.weekday ? " bugun" : i > d.weekday ? " gelecek" : "");
      yeni.hidden = Boolean(d.full);
      govde.style.setProperty("--n", d.habits.length);
      govde.replaceChildren(el("div", "tsat tbas", el("span", "", "Ad"), ...GUNLER.map((g, i) => { const s = el("span", `tgun${gunSinif(i)}`, g[0]); s.title = g; return s; }), el("span", "tseri", "Seri"), el("span", "ttop", "Toplam")),
        ...d.habits.map((h) => el("div", "tsat", el("span", "tad tek", h.name),
          ...h.week.map((v, i) => {   // empty, done, excused (twice a month), and round again
            const m = Boolean(h.excused?.[i]), gun = { habit: h.id, ...(i === d.weekday ? {} : { ago: d.weekday - i }) };
            const k = tik(v, `${h.name}, ${GUNLER[i]}: ${v ? "yapıldı" : m ? "mazeret" : "yapılmadı"}`, i > d.weekday ? null : (b) => (m || (v && h.excuses > 0) ? bas(b, "excuse", gun) : bas(b, "tick", { ...gun, done: !v })));
            if (m) { k.classList.add("mazeret"); k.title = `${GUNLER[i]}, mazeret`; }
            return el("span", `tgun${gunSinif(i)}`, k);
          }),
          el("span", "tseri", h.streak ? `${h.streak} gün` : ""), el("span", "ttop", bar(h.total / d.goal), el("span", "", `${h.total}`)))));
      if (!d.habits.length) govde.append(bos("hedef", "Henüz alışkanlık yok"));
      govde.scrollTop = kay;
    },
  };
}

// ---------------------------------------------------------------- the past half year

export function gecmis(durum) {
  if (!durum.habits.length) return bos("hedef", "Henüz alışkanlık yok");
  return el("div", "gecmis", ...durum.habits.map((h) => {
    const cizim = el("div", "kareler", ...haftalar(durum.today, h.days, 26).flatMap((w) => w.map((v) => el("i", v ? "on" : v === null ? "yok" : ""))));
    cizim.setAttribute("role", "img");
    cizim.setAttribute("aria-label", `${h.name}: son 26 haftada ${h.days.length} gün`);
    return el("section", "gecm", el("div", "isad", h.name), cizim, el("div", "soluk", `Toplam ${h.total}, seri ${h.streak}, en uzun ${h.best}`));
  }));
}
