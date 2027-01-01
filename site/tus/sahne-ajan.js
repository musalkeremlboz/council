// The owner's talk with their agents: who they are on the left, what was said in the middle, the newest at the bottom beside the box
// to write in. One file and one sheet (sohbet.css) for every look. What an agent writes is shown as words, never as anything else.
import { AYLAR, cizim, dugme, el, gunParca, simge } from "./sahne-kit.js";
import { dinle } from "./kanal.js";
import { stil, tema } from "./tema.js";

const SORULAR = ["Bu iş ne, şu an ne durumda?", "Bunu nasıl yapacağım?", "İlk adım ne?"], UZUN = 4000;

/** An agent's words: lines, rows of a list and what it made bold. Everything goes in as text. */
function yazi(metin) {
  const parca = (s) => s.split(/\*\*(.+?)\*\*/).map((x, i) => (i % 2 ? el("b", "", x) : x)), cikti = [];
  for (const ham of metin.split("\n")) {
    const s = ham.trim().replace(/`/g, ""), m = /^(?:[-*•]|(\d{1,2}[.)]))\s+(.*)$/.exec(s), b = /^#{1,6}\s+(.*)$/.exec(s);
    if (!s) continue;
    cikti.push(m ? el("div", `sira_${m[1] ? " no" : ""}`, el("i", "", m[1] || ""), el("span", "", ...parca(m[2]))) : b ? el("p", "", el("b", "", b[1].replaceAll("**", ""))) : el("p", "", ...parca(s)));
  }
  return cikti;
}

export function sahne({ bas }) {
  let d = null, kim = "", is = "", giden = null, ilk = true, altta = true, silme = 0;
  const dugum = new Map();   // what was said, already drawn
  const kimler = el("nav", "kimler"), sozler = el("div", "sozler"), hakkinda = el("div", "hakkinda"), metin = el("textarea"), yolla = dugme("dg yolla", simge("gonder"), "Gönder"), yeni = dugme("hayalet", "Yeni konuşma");
  const resim = () => (tema() === "karbon" ? cizim("sohbet") : null), fig = resim(), yan = el("div", "sohbetyan", kimler, fig);
  const kok = el("div", "sahne sohbet", el("div", "sohbetic", yan, el("section", "akis_", sozler, hakkinda, el("div", "yazar", metin, yolla))));
  sozler.setAttribute("role", "log"); sozler.tabIndex = 0; sozler.setAttribute("aria-label", "Konuşma"); metin.rows = 1; metin.maxLength = UZUN; metin.enterKeyHint = "send";
  const bu = () => d.agents.find((a) => a.id === kim), dibe = () => { altta = true; sozler.scrollTop = sozler.scrollHeight; };
  sozler.addEventListener("scroll", () => { altta = sozler.scrollHeight - sozler.scrollTop - sozler.clientHeight < 48; }, { passive: true });

  /** The box grows with what is in it. */
  function boyla() { const alt = altta; metin.style.height = "0"; metin.style.height = `${Math.min(metin.scrollHeight, Math.max(44, innerHeight * 0.34))}px`; yolla.classList.toggle("hazir", Boolean(metin.value.trim())); if (alt) dibe(); }
  const koy = (t) => { metin.value = t; boyla(); metin.focus({ preventScroll: true }); metin.setSelectionRange(t.length, t.length); };
  async function gonder(t = metin.value.trim()) {
    if (!t || giden || !bu()?.ready) return metin.focus();
    const eski = metin.value, gorev = is;
    giden = { kim, text: t, son: bu().talk.at(-1)?.id }; is = ""; metin.value = ""; boyla(); ver(d); dibe();
    const oldu = await bas(yolla, "send", { agent: kim, text: t, ...(gorev ? { task: gorev } : {}) });
    giden = null;
    if (!oldu) { is = gorev; if (!metin.value) metin.value = eski || t; boyla(); }   // nothing that was typed is lost
    ver(d); dibe();
  }
  yolla.addEventListener("click", () => gonder());
  metin.addEventListener("input", boyla);
  metin.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !matchMedia("(pointer: coarse)").matches) { e.preventDefault(); gonder(); } });
  yeni.addEventListener("click", () => {   // asks once more: what stood here is gone then
    clearTimeout(silme);
    if (yeni.classList.contains("emin")) { yeni.classList.remove("emin"); yeni.textContent = "Yeni konuşma"; return bas(yeni, "clear", { agent: kim }); }
    yeni.classList.add("emin"); yeni.textContent = "Burası boşalsın mı?";
    silme = setTimeout(() => { yeni.classList.remove("emin"); yeni.textContent = "Yeni konuşma"; }, 3500);
  });
  setInterval(() => { if (!document.hidden && d?.agents.some((a) => a.talk.some((x) => x.status === "working"))) fig?.dispatchEvent(new Event("oyna")); }, 1900);   // the dots jump while an agent works
  dinle((id) => { if (!d?.tasks.some((t) => t.id === id)) return false; kim = d.agents[0].id; is = id; ver(d); dibe(); metin.focus(); return true; });
  new ResizeObserver(boyla).observe(kok);

  const gun = (iso) => { const fark = Math.round((Date.UTC(...gunParca(d.today)) - Date.UTC(...gunParca(iso))) / 864e5), [, a, g] = gunParca(iso); return fark === 0 ? "Bugün" : fark === 1 ? "Dün" : `${g} ${AYLAR[a]}`; };
  const noktalar = () => el("span", "noktalar", el("i"), el("i"), el("i"));
  const ben = (x) => el("article", "soz ben", x.about && el("small", "konu", x.about), el("div", "balon", x.text), el("small", "saat_", x.time || ""));
  function o(x, ad) {
    if (x.status === "working") { const s = el("article", "soz o calisan", noktalar(), el("span", "", `${ad} çalışıyor`)); return s; }
    return el("article", `soz o${x.status === "done" ? "" : " olmadi"}`, el("div", "balon", ...(x.status === "done" ? yazi(x.answer) : [x.answer])));
  }
  /** Each thing said is drawn once; only what changed comes in. */
  const al = (no, yap) => { if (!dugum.has(no)) { const e = yap(); if (!ilk) e.classList.add("gelir"); dugum.set(no, e); } return dugum.get(no); };

  function baslangic(a) {
    return el("div", "baslangic", resim(), el("div", "ilkler", ...a.starts.map((s) => {
      const b = dugme("ilk_", s); b.addEventListener("click", () => (/…$|\.\.\.$/.test(s) ? koy(s.replace(/(…|\.\.\.)$/, "")) : gonder(s))); return b; })));
  }

  function ver(yeniDurum) {
    const once = d && bu()?.talk.at(-1); d = yeniDurum;
    if (!bu()) kim = (d.agents.filter((a) => a.talk.length).sort((a, b) => `${b.talk.at(-1).date}${b.talk.at(-1).time}`.localeCompare(`${a.talk.at(-1).date}${a.talk.at(-1).time}`))[0] || d.agents[0])?.id || "";
    const a = bu(); if (!a) return;
    if (giden && a.talk.at(-1)?.id !== giden.son) giden = null;   // it is among what was said by now
    if (is && !d.tasks.some((t) => t.id === is)) is = "";

    kok.classList.toggle("tek_", d.agents.length < 2);
    kimler.replaceChildren(...d.agents.map((x) => {
      const calisiyor = x.talk.some((y) => y.status === "working"), ad = el("b", "", x.name), b = dugme("kim", ad, x.name); ad.lang = "en";   // in capitals an i of these names has no dot
      b.append(calisiyor ? noktalar() : el("span", "", x.ready ? x.does : "Kapalı"));
      b.setAttribute("aria-pressed", String(x.id === kim)); b.classList.toggle("yok_", !x.ready);
      b.addEventListener("click", () => { if (kim === x.id) return metin.focus(); kim = x.id; is = ""; ilk = true; ver(d); dibe(); ilk = false; if (!matchMedia("(pointer: coarse)").matches) metin.focus({ preventScroll: true }); });
      return b;
    }));

    const alt = ilk || altta, satirlar = []; let g = "";
    for (const x of a.talk) {
      if (x.date !== g) { g = x.date; satirlar.push(al(`${kim} ${g} ${gun(g)}`, () => el("div", "gun_", gun(g)))); }
      satirlar.push(al(x.id, () => ben(x)), al(`${x.id} ${x.status}`, () => o(x, a.name)));
    }
    if (giden?.kim === kim) satirlar.push(al("giden", () => ben(giden)), al("giden o", () => o({ status: "working" }, a.name))); else { dugum.delete("giden"); dugum.delete("giden o"); }
    if (!satirlar.length) satirlar.push(al(`bos ${kim} ${a.starts.join()}`, () => baslangic(a)));
    if (satirlar.length !== sozler.childNodes.length || satirlar.some((s, i) => s !== sozler.childNodes[i])) sozler.replaceChildren(...satirlar);
    sozler.classList.toggle("bosken_", !a.talk.length && !giden);
    for (const b of sozler.querySelectorAll(".ilk_")) b.dataset.kapali = a.ready ? "" : "1";
    if (alt) {
      dibe();
      const son = a.talk.at(-1), cevap = son && son.id === once?.id && once.status === "working" && son.status === "done" && dugum.get(son.id);   // a long answer is read from its beginning
      if (cevap) sozler.scrollTop = Math.min(sozler.scrollTop, cevap.offsetTop - sozler.offsetTop - 4);
    }

    const t = d.tasks.find((x) => x.id === is);
    hakkinda.hidden = !t;
    if (t && hakkinda.dataset.is !== is) {
      const birak = dugme("birak", simge("carpi"), "Bu işi bırak"); birak.addEventListener("click", () => { is = ""; ver(d); metin.focus(); });
      hakkinda.replaceChildren(el("span", "konu_", el("b", "tek", t.name), birak), ...SORULAR.map((s) => { const b = dugme("sec", s); b.addEventListener("click", () => gonder(s)); return b; }));
    }
    hakkinda.dataset.is = is;
    metin.disabled = !a.ready; yolla.dataset.kapali = a.ready ? "" : "1"; yolla.disabled = !a.ready;
    metin.placeholder = a.ready ? (t ? "Bu iş hakkında ne soracaksın?" : "Mesajını yaz") : `${a.name} şu an mesaj almıyor`; metin.setAttribute("aria-label", `${a.name}: ${metin.placeholder}`);
    yeni.hidden = !a.talk.some((x) => x.status !== "working");
    ilk = false;
  }
  return { kok, yan: el("div", "", yeni), ver };
}
await stil("sohbet");
