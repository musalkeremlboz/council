// The words and numbers of the small widgets, worked out from a moment. Nothing here draws.
export const GUN = 86400000;
export const iki = (x) => String(x).padStart(2, "0");
const gunBasi = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** Whole days from now to a YYYY-MM-DD day, or null when it is not a real day. */
export function kalanGun(simdi, tarih) {
  const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(tarih || "");
  if (!m) return null;
  const hedef = new Date(+m[1], m[2] - 1, +m[3]);
  if (hedef.getMonth() !== m[2] - 1 || hedef.getDate() !== +m[3]) return null;
  return Math.round((hedef - gunBasi(simdi)) / GUN);
}

export function yil(simdi) {
  const bas = new Date(simdi.getFullYear(), 0, 1), son = new Date(simdi.getFullYear() + 1, 0, 1);
  return (simdi - bas) / (son - bas);
}

/** The Turkish ending after a percentage: %98'i, %99'u, %40'ı. */
export function ek(n) {
  if (n === 0 || n === 100) return n ? "ü" : "ı";
  return n % 10 ? ["", "i", "si", "ü", "ü", "i", "sı", "si", "i", "u"][n % 10] : ["", "u", "si", "u", "ı", "si", "ı", "i", "i", "ı"][n / 10];
}

const EVRELER = ["Yeni ay", "Hilal", "İlk dördün", "Şişkin ay", "Dolunay", "Şişkin ay", "Son dördün", "Hilal"];
/** The moon's age as a share of its month (0 new, 0.5 full) and its name. */
export function ay(simdi) {
  const p = (((simdi.getTime() - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853) % 1 + 1) % 1;
  return { pay: p, ad: EVRELER[Math.round(p * 8) % 8] };
}

/** What a widget says: ust over the number, sayi, alt under it, satirlar [name, value], pay a share. `ters` is the second text a click shows. */
export function sozler(w, simdi, { ters = false, tarih, ad } = {}) {
  const uzun = { day: "numeric", month: "long", weekday: "long" };
  if (w === "ay") {
    const a = ay(simdi), dolunay = [...Array(31).keys()].find((g) => ay(new Date(+simdi + g * GUN)).ad === "Dolunay");
    return { pay: a.pay, alt: ters ? (dolunay ? `Dolunaya ${dolunay} gün` : "Bu gece dolunay") : a.ad };
  }
  if (w === "yil") {
    const y = yil(simdi), yuzde = Math.floor(y * 100);
    return { pay: y, alt: ters ? `Yeni yıla ${kalanGun(simdi, `${simdi.getFullYear() + 1}-01-01`)} gün` : `${simdi.getFullYear()} yılının %${yuzde}'${ek(yuzde)} bitti` };
  }
  const n = kalanGun(simdi, tarih);
  if (w === "geri-sayim") {
    if (n === null) return { alt: "Tarih yok: &tarih=2030-01-31" };
    return { ust: (ad || "").slice(0, 40), sayi: n > 0 ? String(n) : "", alt: ters ? new Date(`${tarih}T12:00`).toLocaleDateString("tr-TR", uzun) : n > 0 ? "gün kaldı" : n === 0 ? "Bugün" : "Geçti" };
  }
  if (w !== "saat" && w !== "telefon") return {};
  const gun = Math.round((gunBasi(simdi) - new Date(simdi.getFullYear(), 0, 1)) / GUN) + 1;
  const s = { sayi: `${iki(simdi.getHours())}:${iki(simdi.getMinutes())}`, pay: simdi.getSeconds() / 59, alt: ters ? `Yılın ${gun}. günü` : simdi.toLocaleDateString("tr-TR", uzun) };
  if (w === "telefon") {
    if (!ters) s.alt += ` · ${ay(simdi).ad}`;
    s.satirlar = [["Yılın geçen kısmı", `%${Math.floor(yil(simdi) * 100)}`]];
    if (n !== null && n >= 0) s.satirlar.unshift([(ad || "Kalan").slice(0, 40), n ? `${n} gün` : "bugün"]);
  }
  return s;
}
