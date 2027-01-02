"""English texts of the home page. The Turkish source is the original; kur.sh writes a translated copy of it with this
file and builds that copy into en.html and site-en.wasm.

    python3 ingilizce.py KAYNAK HEDEF    copies canli/ and sayfa/ from KAYNAK to HEDEF, translated

Every pair must be found in its file: when a Turkish text changes, the build stops here until its English changes too.
A Turkish letter left in a text stops it as well."""
import re
import shutil
import sys
from pathlib import Path

ANA = [
    ('"toplantı perşembeye alındı"', '"meeting moved to thursday"'),
    ('m: "bisiklet tamirde", nerede: "telefon"', 'm: "bike is at the shop", nerede: "phone"'),
    ('nerede: "telefon", bitti: false', 'nerede: "phone", bitti: false'),
    ('m: "domates fidesi al", nerede: "bilgisayar"', 'm: "buy tomato seedlings", nerede: "computer"'),
    ("<span>kopyala</span>", "<span>copy</span>"),
    ('{ "kopyalandı" } else { "seçildi" }', '{ "copied" } else { "selected" }'),
]

BOLUMLER = [
    # tekrar yok
    ('["kaç yardımcın var", "kaç cihazın var", "kaç yeni sohbet"]', '["how many agents", "how many devices", "how many new chats"]'),
    ('["iki yardımcı", "dört yardımcı", "sekiz yardımcı"], ["telefon, bilgisayar", "tablet de varsa", "iş bilgisayarı da"], ["bir hafta", "bir ay", "bir yıl"]',
     '["two agents", "four agents", "eight agents"], ["phone, computer", "plus a tablet", "plus a work one"], ["a week", "a month", "a year"]'),
    ("daha az anlatırsın. sekiz yardımcın varsa adını bir kere söylersin.", "less explaining. with eight agents, you still say your name once."),
    ("daha az anlatırsın. dört cihazda da aynı şeyi baştan kurmazsın.", "less explaining. four devices, and none of them starts from scratch."),
    ("daha az anlatırsın. her gün yeni sohbet açsan da kendini bir kere tanıtırsın.", "less explaining. open a new chat every day and still introduce yourself once."),
    ("$n× daha az", "$n× less"),
    ('"$n kere"', '"$n times"'),
    # hatırlar
    ('["sen", "kurallar", "projeler", "günlük"]', '["you", "rules", "projects", "log"]'),
    ('"ad": "Deniz"', '"name": "Robin"'), ('"dil": "Türkçe"', '"language": "English"'), ('"cevaplar": "kısa ve net"', '"answers": "short and clear"'),
    ('"hitap": "Ayşe Hanım"', '"greeting": "Ms. Carter"'), ('"tarih": "gün, ay, yıl"', '"date": "day, month, year"'), ('"uzunluk": "tek sayfa"', '"length": "one page"'),
    ("projects/bahce.md", "projects/garden.md"), ('"iş": "balkon bahçesi"', '"project": "balcony garden"'), ('"durum": "toprak alındı"', '"status": "soil bought"'), ('"sıradaki": "domates fidesi"', '"next": "tomato seedlings"'),
    ('"gün": "12 mart"', '"day": "march 12"'), ('"bisiklet": "tamirde"', '"bike": "at the shop"'), ('"kim yazdı": "telefon"', '"written by": "phone"'),
    ("{k:#} Sen", "{k:#} You"), ("ad{p::} Deniz", "name{p::} Robin"), ("dil{p::} Türkçe", "language{p::} English"), ("cevaplar{p::} {m:kısa ve net}  {n:bir kere söyledin}", "answers{p::} {m:short and clear}  {n:you said it once}"),
    ('{s:"tarihi gün, ay, yıl diye yaz"}', '{s:"write dates as day, month, year"}'), ("{k:#} Kurallar", "{k:#} Rules"), ('mektuplarda {s:"Ayşe Hanım"} diye hitap et', 'in letters, write {s:"Ms. Carter"}'),
    ("{m:tarihi gün, ay, yıl} diye yaz  {n:bir düzeltmeden öğrendi}", "write dates as {m:day, month, year}  {n:learned from one correction}"),
    ("{k:#} Balkon bahçesi", "{k:#} Balcony garden"), ("karar{p::} saksılar güneye dizilecek", "decision{p::} pots go on the south side"), ("durum{p::} toprak alındı", "status{p::} soil bought"), ("sıradaki{p::} {m:domates fidesi}  {n:kaldığın yer}", "next{p::} {m:tomato seedlings}  {n:where you left off}"),
    ('{s:"bisiklet tamire verildi"}', '{s:"bike taken to the shop"}'), ("{k:#} Mart 2026", "{k:#} March 2026"), ("{t:09.03} toprak alındı", "{t:09.03} soil bought"), ("{m:bisiklet tamire verildi}  {n:telefondan yazıldı}", "{m:bike taken to the shop}  {n:written from the phone}"),
    ("dosya: <b>", "file: <b>"),
    # çakışmaz
    ('"süt silindi"', '"milk is gone"'), ('"ikisi de duruyor"', '"both are there"'),
    ("telefon notu açtı. kalemi elinde.", "the phone opened the note. pen in hand."),
    ("bilgisayar da aynı notu açtı. iki kalem, tek satır.", "the computer opened the same note. two pens, one line."),
    ("telefon “süt” yazıyor.", "the phone is writing “milk”."),
    ("bilgisayar aynı satırın üstüne “ekmek” yazıyor.", "the computer writes “bread” over the same line."),
    ("ikisi birden yazdı. son yazan, öncekinin sözünü sildi.", "both wrote at once. the last one wiped out the first."),
    ("telefon notu açtı. kalem onda.", "the phone opened the note. it has the pen."),
    ("bilgisayar geldi. kalemi kâğıttan uzak, bekliyor.", "the computer arrives. it keeps its pen off the paper and waits."),
    ("telefon “süt” yazıp çekiliyor.", "the phone writes “milk” and steps back."),
    ("sıra bilgisayarda. önce son hâli okuyor: “süt”.", "the computer's turn. first it reads what is there: “milk”."),
    ("bilgisayar “ekmek”i altına ekledi. hiçbir söz kaybolmadı.", "the computer added “bread” below. not a word was lost."),
    ('"açık"', '"open"'), ('"yazıyor"', '"writing"'), ('"bitti"', '"done"'), ('"bekliyor"', '"waiting"'), ('"okuyor"', '"reading"'),
    ('{k:iş} {s:"alışveriş notu"} {p:(}telefon{p:,} bilgisayar{p:)}', '{k:job} {s:"shopping note"} {p:(}phone{p:,} computer{p:)}'),
    ("    sıra{p::} {m:bir yazar, biri bekler}", "    turns{p::} {m:one writes, one waits}"), ("    {k:oku}   son hâl", "    {k:read}   latest version"), ("    {k:yaz}   altına ekle", "    {k:write}  add below"),
    ("{p:→} süt{p:,} ekmek", "{p:→} milk{p:,} bread"), ("    sıra{p::} {m:yok}  {nu:ikisi birden açık}", "    turns{p::} {m:none}  {nu:both open at once}"), ("    {k:yaz}   aynı satıra", "    {k:write}  on the same line"), ('"{p:→} ekmek"', '"{p:→} bread"'),
    (">alışveriş</text>", ">shopping</text>"), (">domates</text>", ">tomatoes</text>"), (">süt</text>", ">milk</text>"), (">ekmek</text>", ">bread</text>"),
    ("8.0 + 44.0 * p0", "8.0 + 58.0 * p0"), ("-70.0 + 43.0 * p0", "-70.0 + 57.0 * p0"),   # "milk" is a letter longer than "süt"
    ('{ "telefon" } else { "bilgisayar" }', '{ "phone" } else { "computer" }'), ("let x: f32 = if i == 0 { 34.0 }", "let x: f32 = if i == 0 { 24.0 }"),
    # her cihazda
    ('["council · defter", "Defter", "defter"]', '["council · notebook", "Notebook", "notebook"]'), ('["tarayıcı", "bilgisayar", "telefon"]', '["browser", "computer", "phone"]'),
    ("{k:#} Defter", "{k:#} Notebook"), ("{p:$n satır, $biten tanesi bitti}", "{p:$n lines, $biten done}"), ("{p:aynı dosya, üç cihaz}", "{p:same file, three devices}"),
    # bağlanır
    ("{f:sabah}", "{f:morning}"), ('{k:sen}  {s:"toplantı perşembeye alındı"}', '{k:you}   {s:"the meeting moved to thursday"}'), ("{k:not}  takvim{p::} perşembe", "{k:note}  calendar{p::} thursday"),
    ("{f:akşam}", "{f:evening}"), ('{k:sen}  {s:"bu hafta ne var?"}', '{k:you}   {s:"what is on this week?"}'), ("{k:bak}  {m:takvim}", "{k:look}  {m:calendar}"), ("perşembe toplantın var", "you have a meeting on thursday"),
    ('"telefona söylediğini", "bilgisayardaki yardımcın bildi."', '"you told your phone.", "the agent on your computer knew."'),
    ("{f:eski telefon}", "{f:old phone}"), ("{k:not}  iki yıllık hafıza", "{k:note}  two years of memory"), ("{f:yeni bilgisayar}", "{f:new computer}"), ("{k:bağla}  {m:bir kere}", "{k:connect}  {m:once}"),
    ('{k:sen}  {s:"en son neredeydik?"}', '{k:you}   {s:"where were we?"}'), ("balkon bahçesi, sırada fide", "the balcony garden, seedlings are next"), ("tanışma yok, baştan anlatma yok.", "no introductions, no starting over."),
    ('{ "akşam 19:40" } else { "ilk gün" }', '{ "evening 19:40" } else { "first day" }'),
    # bir düzeltme yeter
    ("mektup ve e-posta yenilendi. özet hiç değişmedi.", "the letter and the email were redone. the summary never changed."),
    ("e-posta ve özet yenilendi. mektup hiç değişmedi.", "the email and the summary were redone. the letter never changed."),
    ("mektup ve özet yenilendi. e-posta hiç değişmedi.", "the letter and the summary were redone. the email never changed."),
    ('KURAL_AD: [str; 3] = ["hitap", "uzunluk", "tarih"]', 'KURAL_AD: [str; 3] = ["greeting", "length", "date"]'),
    ('["Merhaba değerli müşterimiz,", "üç sayfa, uzun girişli", "2026-03-12"]', '["Dear valued customer,", "three pages, long intro", "2026-03-12"]'),
    ('["Merhaba Ayşe Hanım,", "tek sayfa, önce sonuç", "12 Mart 2026"]', '["Dear Ms. Carter,", "one page, result first", "12 March 2026"]'),
    ('{ "özet" } else { "haftalık özet" }', '{ "summary" } else { "weekly summary" }'), (">kural</span>", ">rule</span>"),
    # geriye bakar
    ('["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]',
     '["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]'),
    ('["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]',
     '["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]'),
    ('["bahçe için plan yapıldı", "mektuplarda hitap düzeltildi", "bisiklet tamire verildi", "tatil temmuza alındı", "bisiklet geri geldi", "sunum üç kere değişti", "tatil, on gün", "saksılar yer değiştirdi", "okul işleri başladı", "toplantılar perşembeye alındı", "kış lastikleri takıldı", "yılın özeti çıkarıldı"]',
     '["garden plan made", "greeting fixed in letters", "bike taken to the shop", "holiday moved to july", "bike came back", "slides changed three times", "holiday, ten days", "pots moved around", "school started", "meetings moved to thursday", "winter tires on", "the year summed up"]'),
    ('{ "daha tanışmadınız" } else { "daha yaşanmadı" }', '{ "you had not met" } else { "has not happened" }'),
    ("bu tarihten önce kayıt yok.", "there is no record before this."), ("on üçüncü ay yok. olmayanı uydurmaz, yok der.", "there is no thirteenth month. it says so instead of making one up."),
    ("{m:böyle bir not yok}", "{m:no such note}"), ("kayıt. ilk sırada: ", "entries. first up: "), ("{p:- ve ${AY_KAYIT[k] - 1} satır daha}", "{p:- and ${AY_KAYIT[k] - 1} more lines}"),
    # tek hafıza
    ('["telefon     ", "bilgisayar  ", "tarayıcı    "]', '["phone     ", "computer  ", "browser   "]'), ("[7.0, 10.0, 8.0]", "[5.0, 8.0, 7.0]"),
    ('["tarihi gün, ay, yıl yaz", "domates fidesi al", "tatil temmuza alındı", "hitap: Ayşe Hanım", "bisiklet tamirde", "cevaplar kısa ve net", "toplantı perşembede", "saksılar güneye dizildi", "sunum üç sayfa oldu"]',
     '["dates: day, month, year", "buy tomato seedlings", "holiday moved to july", "greeting: Ms. Carter", "bike is at the shop", "answers short and clear", "meeting is on thursday", "pots on the south side", "slides down to three"]'),
    ("sohbetler yolda.", "chats on their way."), ("3 sohbet, hepsi aynı ay'da.", "3 chats, all on the same moon."), ("$n sohbet oldu, hepsi aynı ay'da.", "$n chats now, all on the same moon."),
    ("{p:iz  $ad$soz}", "{p:mark  $ad$soz}"), ("{k:iz}  ", "{k:mark}  "),
    # birlikte çalışır
    ("dördü aynı anda kalkar. iş en uzun süren kadar sürer.", "all four take off together. the job takes as long as the longest one."),
    ("biri konmadan öbürü kalkmaz. her biri öncekinin notunu okur.", "none takes off before the last one lands. each reads the note before it."),
    ("çizen yarıda düştü. yazan nottan okuyup sürdürdü.", "the artist fell halfway. the writer read the note and carried on."),
    ("bitti. dört parça tek notta.", "done. four parts in one note."), ("bitti. her adım öncekinin üstüne kondu.", "done. each step built on the one before."), ("bitti. yarım kalan iş baştan başlamadı.", "done. the unfinished part did not start over."),
    ('"yolda", "kondu", "düştü", "çizenin işini sürdürüyor", "ikisini de bitirdi"', '"on its way", "landed", "fell", "carrying on for the artist", "finished both"'),
    ('"yolda", "kondu", "düştü", "sürdürüyor", "ikisi de bitti"', '"flying", "landed", "fell", "carrying on", "both done"'),
    ("çalışıyorlar.", "working."), ('{k:iş} {s:"davetiye"}', '{k:job} {s:"invitation"}'),
    ('    arayan       {s:"adresleri bul"}', '    finder       {s:"find the addresses"}'), ('    {m:yazan}        {s:"metni yaz"}  {n:en uzun süren}', '    {m:writer}       {s:"write the text"}  {n:takes longest}'),
    ('    çizen        {s:"resmi çiz"}"#, r#"    denetleyen   {s:"yazımı denetle"}', '    artist       {s:"draw the picture"}"#, r#"    checker      {s:"check the spelling"}'), ("davetiye.md", "invitation.md"),
    ("    yazan        {m:arayandan sonra}", "    writer       {m:after the finder}"), ("    çizen        {m:yazandan sonra}", "    artist       {m:after the writer}"), ("    denetleyen   {m:en son}", "    checker      {m:last}"),
    ('    çizen        {s:"resmi çiz"}  {nu:yarıda kaldı}', '    artist       {s:"draw the picture"}  {nu:stopped halfway}'), ('    {k:not}          {s:"çerçeve bitti, renkler kaldı"}', '    {k:note}         {s:"frame done, colors left"}'),
    ("    yazan        {m:kaldığı yerden sürdürdü}", "    writer       {m:picked up where it stopped}"),
    # arar
    ('["Ayşe Hanım diye hitap et", "toprak alındı", "<b class=\'k2\'>bisiklet</b> tamire verildi", "<b class=\'k3\'>tatil</b> temmuza alındı", "saksılar güneye dizildi", "sunum üç sayfa oldu", "<b class=\'k6\'>bisiklet</b> geri geldi", "domates fidesi ekildi", "toplantı perşembeye alındı"]',
     '["write Ms. Carter in letters", "soil bought", "<b class=\'k2\'>bike</b> taken to the shop", "<b class=\'k3\'>holiday</b> moved to july", "pots on the south side", "slides down to three", "<b class=\'k6\'>bike</b> came back", "tomato seedlings planted", "meeting moved to thursday"]'),
    ('ARA_SOZ: [str; 3] = ["bisiklet", "tatil", "şifre"]', 'ARA_SOZ: [str; 3] = ["bike", "holiday", "password"]'),
    ('{m:"bisiklet"}', '{m:"bike"}'), ("  bisiklet tamire verildi", "  bike taken to the shop"), ("  bisiklet geri geldi", "  bike came back"), ('{m:"tatil"}', '{m:"holiday"}'), ("  tatil temmuza alındı", "  holiday moved to july"), ('{m:"şifre"}', '{m:"password"}'), ("{t:sonuç yok}", "{t:no results}"),
    ('"arıyor."', '"searching."'), ('"2 yerde", "geçiyor. yalnız o satırlar okunur, gerisi karanlıkta kalır."', '"2 places", "found. only those lines are read, the rest stays in the dark."'),
    ('"1 yerde", "geçiyor. yalnız o satır okunur, gerisi karanlıkta kalır."', '"1 place", "found. only that line is read, the rest stays in the dark."'), ('"yok", "notlarda böyle bir söz geçmiyor. şifreler nota yazılmaz."', '"none", "the notes do not mention it. passwords do not belong in notes."'),
]

SAYFA = [
    ('<html lang="tr">', '<html lang="en">'),
    ("Bütün yapay zekâ yardımcıların için tek hafıza. Bir kere söyle, hepsi bilsin.", "One memory for all your AI agents. Say it once, and every one of them knows."),
    ("sürüm notları</a><i></i><a href='en/' hreflang='en' lang='en'>english</a>", "release notes</a><i></i><a href='../' hreflang='tr' lang='tr'>türkçe</a>"),
    ("aria-label='Ses' title='Ses'", "aria-label='Sound' title='Sound'"),
    ("COUNCIL logosuna not at", "Drop a note into the COUNCIL logo"), ("COUNCIL: bütün yapay zekâ yardımcıların için tek hafıza", "COUNCIL: one memory for all your AI agents"),
    ("bütün yapay zekâ yardımcıların için <a class='damga' href='#tek'>tek hafıza</a>.<br><a class='damga' href='#tekrar'>bir kere söyle</a>, <a class='damga' href='#cihaz'>her cihazda</a> bilinsin, <a class='damga' href='#ogrenir'>düzeltince öğrensin</a>.<br>notların kimseye kilitli değil. hepsi <a class='damga' href='#hatirlar'>düz yazı dosyası</a>.",
     "<a class='damga' href='#tek'>one memory</a> for all your AI agents.<br><a class='damga' href='#tekrar'>say it once</a>, known <a class='damga' href='#cihaz'>everywhere</a>, <a class='damga' href='#ogrenir'>learns when corrected</a>.<br>your notes are locked to no one. they are all <a class='damga' href='#hatirlar'>plain text files</a>."),
    ("<b>erken sürüm.</b> eklentiler hazırlanıyor, uygulamalar yolda. notlara şifre yazma.", "<b>early release.</b> plugins are in the works, apps are on the way. keep passwords out of your notes."),
    ('"Kurulum yolu", ["yardımcı", "terminal"]', '"Way to install", ["agent", "terminal"]'), ("Şu yönergeyi oku ve COUNCIL'i kur:", "Read these instructions and set up COUNCIL:"), ("<span>kopyala</span>", "<span>copy</span>"),
    ("GitHub'da yıldızla", "Star on GitHub"), ("nasıl çalışır $OK", "how it works $OK"),
    ("<span>tek tek<i>", "<span>one by one<i>"), ("<span class='sag'>tek tek</span>", "<span class='sag'>each</span>"), ("1 kere", "once"),
    ("<b>senin sözün</b>", "<b>your word</b>"),
    ('''    for a in ["hitap", "uzunluk", "tarih"] {
        h.push("<button id='ag-$a' data-b='kural' data-i='$i'><b>$a</b></button>")''', '''    for (a, s) in [("hitap", "greeting"), ("uzunluk", "length"), ("tarih", "date")] {
        h.push("<button id='ag-$a' data-b='kural' data-i='$i'><b>$s</b></button>")'''),
    ('("mektup", "mektup"), ("eposta", "e-posta"), ("ozet", "haftalık özet")', '("mektup", "letter"), ("eposta", "email"), ("ozet", "weekly summary")'),
    ('("m2", "yarınki mektup"), ("e2", "yarınki e-posta"), ("o2", "pazar özeti")', '("m2", "next letter"), ("e2", "next email"), ("o2", "sunday summary")'), ("<small>yenilendi</small>", "<small>redone</small>"),
    ('"tekrar yok"', '"no repeats"'), ("daha az anlatırsın. sekiz yardımcın varsa adını bir kere söylersin.", "less explaining. with eight agents, you still say your name once."),
    ('"Neye göre", ["yardımcı", "cihaz", "sohbet"]', '"Count by", ["agents", "devices", "chats"]'),
    ('["sen", "kurallar", "projeler", "günlük"]', '["you", "rules", "projects", "log"]'), ("$a çekmecesi", "$a drawer"), ('"hatırlar"', '"remembers"'),
    ("<code>COUNCIL</code> seni düz yazı notlarda tutar. her bilginin bir çekmecesi vardır.", "<code>COUNCIL</code> keeps you in plain text notes. every fact has its drawer."), ("notları sen de açıp okursun, istersen elinle değiştirirsin.", "you can open and read the notes too, and change them by hand."),
    ('"Çekmeceler"', '"Drawers"'), ('"bir kart dolabı.", "bir çekmece aç."', '"a card cabinet.", "open a drawer."'), ("${k + 1}. adım", "step ${k + 1}"),
    ('"çakışmaz"', '"no collisions"'), ("iki yardımcı aynı nota yazmak isterse biri bekler. sırası gelince önce son hâli okur, sonra yazar.", "when two agents want the same note, one waits. on its turn it reads the latest version first, then writes."),
    ('"Hangi yol", ["sırasız", "sırayla"]', '"Which way", ["at once", "in turn"]'), (">yeniden</button>", ">again</button>"), ('"iki kalem, tek alışveriş notu.", "iki yolu karşılaştır."', '"two pens, one shopping note.", "compare the two ways."'),
    ('"her cihazda"', '"every device"'), ("tarayıcıdaki, bilgisayardaki ve telefondaki yardımcın aynı deftere bakar. birine söylediğin öbürlerinde de durur.", "your agents in the browser, on your computer and on your phone look at the same notebook. tell one, and the others have it."), ("son sürüm $OK", "latest release $OK"),
    ('"Cihaz", ["tarayıcı", "macOS", "telefon"]', '"Device", ["browser", "macOS", "phone"]'), ('"küçük bir defter.", "yeni bir söz yaz ya da bir satıra dokun."', '"a small notebook.", "write something new or tap a line."'), ("placeholder='yeni bir söz yaz' aria-label='Yeni söz'><button>yaz</button>", "placeholder='write something new' aria-label='New line'><button>add</button>"),
    ('"bağlanır"', '"connects"'), ("yardımcın nerede çalışırsa çalışsın, sormadan önce COUNCIL'e bakar.", "wherever your agent runs, it checks COUNCIL before it asks you."), ("<code>yeni cihaz</code> sıfırdan başlamaz. bir kere bağlarsın, bildikleri gelir.", "a <code>new device</code> does not start from zero. connect it once, and what COUNCIL knows comes along."),
    ('"Durum", ["aynı gün", "yeni cihaz"]', '"Case", ["same day", "new device"]'), ('"sabah söyledin, akşam sordun.", "iki durumu karşılaştır."', '"said in the morning, asked in the evening.", "compare the two cases."'),
    ("<p>telefon<small>sabah 09:12</small>", "<p>phone<small>morning 09:12</small>"), ("<p>bilgisayar<small id='dizustu-alt'>akşam 19:40</small>", "<p>computer<small id='dizustu-alt'>evening 19:40</small>"),
    ('"bir düzeltme yeter"', '"one correction is enough"'), ("yanlışı bir kere düzeltirsin. kural olur, o kurala bakan her iş yenilenir.", "correct a mistake once. it becomes a rule, and all work that follows the rule is redone."),
    ('"Kural", ["hitap", "uzunluk", "tarih"]', '"Rule", ["greeting", "length", "date"]'), ('"üç kural, üç iş.", "bir kurala dokun."', '"three rules, three jobs.", "tap a rule."'),
    ('"geriye bakar"', '"looks back"'), ("günlük her gün biraz uzar. <code>mart</code> dediğinde o ayın sayfası açılır.", "the log grows a little every day. say <code>march</code> and that month opens."), ("yaşanmamış ayı uydurmaz.", "it never makes up a month that has not happened."),
    ('"bir yılın günlüğü.", "işareti sürükle."', '"a year of the log.", "drag the marker."'), ("aria-label='Ay' ", "aria-label='Month' "), ("<span>önce</span><span>kayıtlı aylar</span><span>sonra</span>", "<span>before</span><span>months on record</span><span>after</span>"),
    ('["telefon", "bilgisayar", "tarayıcı"]', '["phone", "computer", "browser"]'), ("$a: yeni sohbet", "$a: new chat"), ('"tek hafıza"', '"one memory"'),
    ("her sohbet ay'a bir iz bırakır. nerede konuşursan konuş, hepsi aynı ay'da durur.", "every chat leaves a mark on the moon. wherever you talk, they are all on the same one."), ("ay'da rüzgâr esmez. sen silmedikçe iz kalır.", "no wind blows on the moon. a mark stays until you erase it."),
    ('"her gece gördüğün ay.", "bir cihaza ya da ay\'a dokun, iz kalsın."', '"the moon you see every night.", "tap a device or the moon to leave a mark."'),
    ('["arayan", "yazan", "çizen", "denetleyen"]', '["finder", "writer", "artist", "checker"]'), ('"birlikte çalışır"', '"works together"'),
    ("bir işi birkaç yardımcıya böl. kim ne yaptı, hepsi aynı notta durur.", "split a job between several agents. who did what stays in one note."), ("biri yarıda kalırsa öbürü nottan okuyup sürdürür.", "if one stops halfway, another reads the note and carries on."),
    ('"Çalışma yolu", ["hep birden", "sırayla", "biri düşerse"]', '"Way of working", ["all at once", "in turn", "if one falls"]'), ('"dört kâğıt uçak, tek iş.", "bir yol seç, kalksınlar."', '"four paper planes, one job.", "pick a way and let them fly."'),
    ('bant("arar", "arar"', 'bant("arar", "searches"'), ("bütün notları yutmaz. sorduğun sözün geçtiği yeri bulur, yalnız orayı okur.", "it does not swallow every note. it finds where your word appears and reads only that."),
    ('"Aranan söz", ["bisiklet", "tatil", "şifre"]', '"Word to find", ["bike", "holiday", "password"]'), ('"üç ayın notu, karanlıkta.", "feneri gezdir."', '"three months of notes, in the dark.", "move the flashlight."'),
    ('"blood ile yazıldı"', '"written in blood"'), ("bu sitenin dili <a class='damga' href='https://blood-lang.org'>Blood</a>. metni, hafızası ve hareketi bu dille yazıldı.", "this site is written in <a class='damga' href='https://blood-lang.org'>Blood</a>, a programming language. its text, its memory and its motion."),
    ("görünümü de Blood'un açık kaynaklı sitesinden esinlendi.", "its look was inspired by Blood's own open source site."), ('"bu sayfanın kendi kodu.", "yukarıda ay\'a bir sohbet düşünce burası çalışır."', '"this page\'s own code.", "it runs when a chat lands on the moon above."'),
    ("aria-label='Başa dön'", "aria-label='Back to top'"), ("'>sürüm notları</a> · <a href='$GIT'>github</a>", "'>release notes</a> · <a href='$GIT'>github</a>"), (">kurulum</a>", ">install</a>"), (">lisanslar</a>", ">licenses</a>"), (">Blood diliyle yazıldı</a>", ">written in Blood</a>"),
    ("<script src='kopru.js'>", "<script src='kopru.js' data-program='site-en.wasm'>"),
]

HARF = re.compile("[ğışİĞŞüöçÜÖÇâ]")
IZIN = re.compile(r"türkçe</a>|<!--.*?-->|//[^\n]*")   # the link back, comments


def cevir(metin: str, ciftler: list, ad: str) -> str:
    for eski, yeni in ciftler:
        if eski not in metin:
            raise SystemExit(f"ingilizce.py: {ad} içinde yok, çevirisi yenilenmeli: {eski[:90]}")
        metin = metin.replace(eski, yeni)
    kalan = [s.strip()[:140] for s in IZIN.sub("", metin).split("\n") if HARF.search(s)]
    if kalan:
        raise SystemExit(f"ingilizce.py: {ad} içinde çevrilmemiş söz var:\n" + "\n".join(kalan))
    return metin


def main(kaynak: Path, hedef: Path) -> None:
    for klasor in ("canli", "sayfa"):
        shutil.copytree(kaynak / klasor, hedef / klasor)
    for ad, ciftler in (("canli/ana.blood", ANA), ("canli/bolumler.blood", BOLUMLER), ("sayfa/main.blood", SAYFA)):
        yol = hedef / ad
        yol.write_text(cevir(yol.read_text(encoding="utf-8"), ciftler, ad), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
