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
const YAVAS_DURUMLAR = new Set(["yok", "bagliDegil", "izin", "yenidenGiris", "kapali"]);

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
    this.yolda = null;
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
      if (this.tablo) this.masa.sureleriYenile(this.gosterim());
      this.dakikaKur();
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
    return { ...m, gun: { ...m.gun, satir: `${m.gun.satir} · ${METIN.gun.sonGuncelleme} ${saat(this.sonBasari)}` } };
  }

  async oku() {
    let yuk;
    let hata = null;
    try {
      yuk = await this.kaynak.anlik(this.mark ?? undefined);
    } catch (e) {
      hata = e;
    }
    if (this.gizli()) return; // the visible event reads again; nothing is drawn from a hidden page
    let durum = null;
    if (hata) {
      durum = hataDurumu(hata);
      await this.hataIsle(durum);
    } else {
      await this.yukIsle(yuk);
    }
    this.sonrakiniKur(durum);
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
    this.mark = yuk.mark ?? this.mark;
    this.tablo = yuk;
    const yeni = masaModeli(yuk, this.simdi());
    const olaylar = degisimler(this.model, yeni);
    this.model = yeni;
    const degisenler = (yuk.projects ?? []).map((p) => p.changed).filter((x) => typeof x === "number");
    this.sonDegisim = degisenler.length ? Math.max(...degisenler) : this.simdi();
    this.masa.ciz(yeni, olaylar);
    await this.defterYenile();
  }

  async hataIsle(durum) {
    if (this.tablo) {
      this.bayat = true;
      this.masa.sureleriYenile(this.gosterim());
      return;
    }
    this.notVar = true;
    this.masa.merkezNot(METIN.hata[durum] ?? METIN.hata.gecici);
    this.izinDugmesi(durum === "izin");
  }

  sonrakiniKur(durum) {
    let ms = bekleme({ calisanVar: !!this.model?.calisanVar, sonDegisim: this.sonDegisim, simdi: this.simdi(), gizli: this.gizli() });
    if (ms !== null && durum && YAVAS_DURUMLAR.has(durum)) ms = SAKIN_MS;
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
    try {
      const sayfa = await this.kaynak.sayfa(slug);
      this.defter.ac(slug, defterModeli(sayfa, this.model?.koltuklar.find((k) => k.slug === slug), this.simdi()));
    } catch {
      // nothing to show; the table stays as it is
    }
  }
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
  const defter = defterKur(belge.getElementById("defter"), kaynak);
  const masa = masaKur(belge.getElementById("masa"), { defterAc: (slug) => dongu.defterAc(slug) });
  Object.assign(dongu, { kaynak, masa, defter });
  if (not !== null) {
    masa.ornekIsaret(METIN.ornek.isaret);
    if (not === METIN.hata.yok) belge.getElementById("ornek-isaret").title = not;
  }
  dongu.izinDugmesi = izinDugmesiKur(belge, () => dongu.tik());
  belge.addEventListener("visibilitychange", () => dongu.gorunurluk());

  const masaustu = await (async () => {
    try { return (await claude?.use?.("desktop")) ?? null; } catch { return null; }
  })();
  await uygulamaKur(masaustu, belge.getElementById("kur"));
  await dongu.baslat();
}

if (typeof document !== "undefined" && typeof location !== "undefined") ana();
