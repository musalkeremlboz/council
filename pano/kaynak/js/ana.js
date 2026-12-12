// ana: boot - pick the source, the refresh loop, visibility, errors, minute tick.
// Reads only through the adapter; never touches storage or any tool but the two read-only ones.
import { METIN, saat } from "./metin.js";
import { masaModeli, degisimler, defterModeli } from "./model.js";
import { ornekVeri } from "./ornek.js";
import { SUNUCU, baglantiKaynagi, ornekKaynagi, hataDurumu, bekleme } from "./kaynak.js";
import { masaKur } from "./masa.js";
import { defterKur } from "./defter.js";
import { uygulamaKur } from "./uygulama.js";

const DAKIKA_MS = 60000;
const SAKIN_MS = 20000;
// States where trying every few seconds is pointless: the owner has to do something first.
const YAVAS_DURUMLAR = new Set(["yok", "izinYok", "bagliDegil", "izin", "yenidenGiris", "kapali"]);

// Which source feeds the page: the sample (forced by #ornek, or when there is no connector) or the live one.
export async function kaynakSec({ hash, claude }) {
  if (hash === "#ornek" || !claude) return { kaynak: ornekKaynagi(ornekVeri()), not: METIN.ornek.isaret };
  let mcp = null;
  try {
    mcp = (await claude.use?.("mcp")) ?? null;
  } catch {
    mcp = null;
  }
  if (!mcp) return { kaynak: ornekKaynagi(ornekVeri()), not: METIN.hata.yok };
  return { kaynak: baglantiKaynagi(mcp), not: null };
}

// The refresh loop. One read at a time; nothing is read or drawn while the page is hidden.
export class Dongu {
  constructor({ kaynak, masa, defter, saat: saatFn, gizli, zamanla, iptal }) {
    this.kaynak = kaynak;
    this.masa = masa;
    this.defter = defter;
    this.saat = saatFn;
    this.gizli = gizli;
    this.zamanla = zamanla;
    this.iptal = iptal;
    this.izinDugmesi = () => {};
    this.mark = null;
    this.tablo = null; // last table payload
    this.model = null; // its model
    this.sonDegisim = 0; // page clock, seconds
    this.skew = 0;
    this.sonBasari = null; // page clock of the last good read
    this.bayat = false;
    this.notVar = false;
    this.sonHata = null; // state of the last failed read while data is on screen
    this.istenen = null; // folder the owner asked for last
    this.defterNotSayaci = null;
    this.yolda = null;
    this.ardisik = 0; // consecutive transient failures
    this.okumaSayaci = null;
    this.dakikaSayaci = null;
  }

  simdi() {
    return this.saat() + this.skew;
  }

  baslat() {
    if (!this.gizli()) this.dakikaKur();
    return this.tik();
  }

  durdur() {
    this.zamanlariTemizle();
  }

  zamanlariTemizle() {
    if (this.okumaSayaci !== null) this.iptal(this.okumaSayaci);
    if (this.dakikaSayaci !== null) this.iptal(this.dakikaSayaci);
    this.okumaSayaci = null;
    this.dakikaSayaci = null;
  }

  dakikaKur() {
    if (this.dakikaSayaci !== null) this.iptal(this.dakikaSayaci);
    this.dakikaSayaci = this.zamanla(() => {
      this.dakikaSayaci = null;
      if (this.gizli()) return;
      this.dakikaKur(); // armed first: a failed draw must not end the minute tick
      try {
        if (this.tablo) this.masa.sureleriYenile(this.gosterim());
      } catch {
        // drawn again next minute
      }
    }, DAKIKA_MS);
  }

  // The page became hidden or visible.
  gorunurluk() {
    if (this.gizli()) {
      this.zamanlariTemizle();
      return undefined;
    }
    this.dakikaKur();
    return this.tik();
  }

  tik() {
    if (this.yolda) return this.yolda;
    if (this.okumaSayaci !== null) this.iptal(this.okumaSayaci);
    this.okumaSayaci = null;
    if (this.gizli()) return Promise.resolve();
    this.yolda = this.oku().finally(() => { this.yolda = null; });
    return this.yolda;
  }

  gosterim() {
    const m = masaModeli(this.tablo, this.simdi());
    if (!this.bayat || this.sonBasari === null) return m;
    const ne = METIN.gun.bayat[this.sonHata];
    const son = `${METIN.gun.sonGuncelleme} ${saat(this.sonBasari)}`;
    return { ...m, gun: { ...m.gun, satir: `${m.gun.satir} · ${son}${ne ? ` · ${ne}` : ""}` } };
  }

  async oku() {
    let durum = null;
    try {
      let yuk;
      let hata = null;
      try {
        yuk = await this.kaynak.anlik(this.mark ?? undefined);
      } catch (e) {
        hata = e;
      }
      if (this.gizli()) return; // the visible event reads again; nothing is drawn from a hidden page
      if (hata) {
        durum = hataDurumu(hata);
        await this.hataIsle(durum);
      } else {
        await this.yukIsle(yuk);
        this.ardisik = 0;
      }
    } catch (e) {
      console.error(`pano: draw failed: ${e && e.message ? e.message : e}`);
      durum = "gecici"; // a draw failed: the mark did not advance, so the next read draws again
    } finally {
      this.ardisik = durum === "gecici" ? this.ardisik + 1 : durum ? this.ardisik : 0;
      this.sonrakiniKur(durum);
    }
  }

  async yukIsle(yuk) {
    const onceki = this.bayat || this.notVar;
    if (typeof yuk.now === "number") this.skew = yuk.now - this.saat();
    this.sonBasari = this.simdi();
    this.bayat = false;
    if (this.notVar) {
      this.notVar = false;
      this.masa.merkezNot(null);
      this.izinDugmesi(false);
    }
    if (!yuk.changed && this.tablo) {
      if (onceki) this.masa.sureleriYenile(this.gosterim());
      return;
    }
    const yeni = masaModeli(yuk, this.simdi());
    const olaylar = degisimler(this.model, yeni);
    this.masa.ciz(yeni, olaylar); // if this throws nothing below is kept, so the next read draws again
    this.mark = yuk.mark ?? this.mark;
    this.tablo = yuk;
    this.model = yeni;
    const degisenler = (yuk.projects ?? []).map((p) => p.changed).filter((x) => typeof x === "number");
    this.sonDegisim = degisenler.length ? Math.max(...degisenler) : this.simdi();
    await this.defterYenile();
  }

  async hataIsle(durum) {
    if (this.tablo) {
      this.bayat = true;
      this.sonHata = durum;
      this.masa.sureleriYenile(this.gosterim());
      return;
    }
    this.notVar = true;
    this.masa.merkezNot(METIN.hata[durum] ?? METIN.hata.gecici);
    this.izinDugmesi(durum === "izin");
  }

  sonrakiniKur(durum) {
    let ms = bekleme({ calisanVar: !!this.model?.calisanVar, sonDegisim: this.sonDegisim, simdi: this.simdi(), gizli: this.gizli() });
    if (ms !== null && durum && (YAVAS_DURUMLAR.has(durum) || this.ardisik >= 2)) ms = SAKIN_MS;
    if (ms === null) return;
    this.okumaSayaci = this.zamanla(() => { this.okumaSayaci = null; this.tik(); }, ms);
  }

  // The open booklet shows a project page; it is re-read only after the table said something changed.
  async defterYenile() {
    const slug = this.defter?.acik;
    if (!slug) return;
    try {
      const sayfa = await this.kaynak.sayfa(slug);
      this.defter.yenile(defterModeli(sayfa, this.model.koltuklar.find((k) => k.slug === slug), this.simdi()));
    } catch {
      // the old pages stay; the next change tries again
    }
  }

  async defterAc(slug) {
    this.istenen = slug;
    try {
      const sayfa = await this.kaynak.sayfa(slug);
      if (this.istenen !== slug) return; // a later click wins
      this.defter.ac(slug, defterModeli(sayfa, this.model?.koltuklar.find((k) => k.slug === slug), this.simdi()));
    } catch {
      if (this.istenen !== slug) return;
      this.defterNotu();
    }
  }

  // A short note at the centre for a few seconds; a connection sentence that is already there stays.
  defterNotu() {
    if (this.notVar) return;
    if (this.defterNotSayaci !== null) this.iptal(this.defterNotSayaci);
    this.masa.merkezNot(METIN.defter.acilamadi);
    this.defterNotSayaci = this.zamanla(() => {
      this.defterNotSayaci = null;
      if (!this.notVar) this.masa.merkezNot(null);
    }, 5000);
  }
}

// The booklet asks for the source at the moment it needs it, so it gets a getter, not the object.
export function kaynakTutucu(dongu) {
  return () => dongu.kaynak;
}

// "İzin ver": one more try after the owner allowed the page. Lives under the centre sentence.
function izinDugmesiKur(belge, calistir) {
  const dugme = belge.createElement("button");
  dugme.type = "button";
  dugme.className = "c-dugme c-dugme--k c-dugme--ikincil izin-dugme";
  dugme.textContent = METIN.hata.izinDugme;
  dugme.hidden = true;
  dugme.addEventListener("click", calistir);
  belge.getElementById("masa").append(dugme);
  return (goster) => { dugme.hidden = !goster; };
}

async function ana() {
  const belge = document;
  const gunEl = belge.getElementById("gun");
  gunEl.textContent = METIN.gun.bekleniyor;
  try { await belge.fonts?.ready; } catch { /* fonts are only polish */ }
  const claude = typeof window !== "undefined" ? window.claude : undefined;

  // Placeholders until the connection is settled: the table is empty and says so.
  const dongu = new Dongu({
    kaynak: null, masa: null, defter: null,
    saat: () => Date.now() / 1000, gizli: () => belge.hidden,
    zamanla: (fn, ms) => setTimeout(fn, ms), iptal: (id) => clearTimeout(id),
  });
  const { kaynak, not } = await kaynakSec({ hash: location.hash, claude });
  const defter = defterKur(belge.getElementById("defter"), kaynakTutucu(dongu));
  const masa = masaKur(belge.getElementById("masa"), { defterAc: (slug) => dongu.defterAc(slug) });
  Object.assign(dongu, { kaynak, masa, defter });
  if (not !== null) {
    // with no connector the sentence stands in the mark itself, so touch and keyboard readers see it too
    masa.ornekIsaret(not === METIN.hata.yok ? `${METIN.ornek.isaret} · ${not}` : METIN.ornek.isaret);
    if (not === METIN.hata.yok) belge.getElementById("ornek-isaret").title = not;
  }
  dongu.izinDugmesi = izinDugmesiKur(belge, () => dongu.tik());
  belge.addEventListener("visibilitychange", () => dongu.gorunurluk());

  // the board starts first; the desktop part never holds it back
  const baslangic = dongu.baslat();
  try {
    const masaustu = (await claude?.use?.("desktop")) ?? null;
    await uygulamaKur(masaustu, belge.getElementById("kur"));
  } catch {
    // no desktop features
  }
  await baslangic;
}

if (typeof document !== "undefined" && typeof location !== "undefined") ana();
