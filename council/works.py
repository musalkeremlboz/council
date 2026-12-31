"""Public facts about films, series, games, books and podcasts, so that nobody has to type them.

Only free sources without a key or an account: Wikidata, Wikipedia, Open Library, Steam, TVMaze, iTunes and the feed a
podcast publishes. All that leaves is the title that was typed and the sources' own ids. Nothing is guessed: a fact no
source gave is absent. Ported from the owner's kunye.py, which is not imported.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from html.parser import HTMLParser
from statistics import median
from urllib.parse import urlencode, urlsplit

KINDS = ("film", "series", "game", "book", "podcast")
HOSTS = frozenset({"www.wikidata.org", "en.wikipedia.org", "tr.wikipedia.org", "openlibrary.org", "store.steampowered.com",
                   "api.steampowered.com", "steamcommunity.com", "api.tvmaze.com", "itunes.apple.com"})
UA = "media-list/1.0"
TIMEOUT = 10
MAX_BYTES = 5 * 1024 * 1024
FOUND, CAST, ABOUT, NEWEST = 6, 4, 1200, 20
PACE, CALM = 0.8, 7.0  # seconds between two requests to Wikimedia: when somebody waits, and when nobody does (it takes ten a minute)
PATIENCE = 8           # seconds a "too many requests" may ask to be waited, once

WD = "https://www.wikidata.org/w/api.php"
OL = "https://openlibrary.org"
TVMAZE = "https://api.tvmaze.com"
STORE = "https://store.steampowered.com/api"
ASSETS = "https://shared.akamai.steamstatic.com/store_item_assets/"
ITUNES = "https://itunes.apple.com"
ICONS = "https://shared.fastly.steamstatic.com/community_assets/images/apps/"
ITUNES_NS = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"

# which refs each kind understands, and what the id of each source looks like
SOURCES = {"film": ("wd",), "series": ("tvmaze",), "game": ("steam", "wd"), "book": ("ol", "wd"), "podcast": ("itunes",)}
IDS = {"wd": r"Q[0-9]+", "ol": r"OL[0-9]+W", "tvmaze": r"[0-9]+", "steam": r"[0-9]+", "itunes": r"[0-9]+"}
TYPES = {
    "film": ("Q11424", "Q24869", "Q202866", "Q29168811", "Q506240"),
    "series": ("Q5398426", "Q1259759", "Q63952888", "Q581714", "Q526877"),
    "game": ("Q7889",),
    "book": ("Q7725634", "Q47461344", "Q8261", "Q571", "Q277759"),
}

# (what a source may call it, the word in the owner's list); the first that fits a label wins unless it is a game's
GAME_GENRES = (("action", "Aksiyon"), ("adventure", "Macera"), ("role-playing", "Rol yapma"), ("rpg", "Rol yapma"),
               ("shooter", "Nişancı"), ("platform", "Platform"), ("metroidvania", "Platform"), ("puzzle", "Bulmaca"),
               ("strategy", "Strateji"), ("tactic", "Strateji"), ("simulat", "Simülasyon"), ("sports", "Spor"),
               ("racing", "Yarış"),
               ("fighting", "Dövüş"), ("horror", "Korku"), ("survival", "Hayatta kalma"), ("indie", "Bağımsız"))
STORY_GENRES = (("science fiction", "Bilim kurgu"), ("science-fiction", "Bilim kurgu"), ("fantasy", "Fantastik"),
                ("action", "Aksiyon"), ("adventure", "Macera"), ("thriller", "Gerilim"), ("horror", "Korku"), ("crime", "Suç"),
                ("heist", "Suç"), ("detective", "Gizem"), ("mystery", "Gizem"), ("romance", "Romantik"), ("romantic", "Romantik"),
                ("animat", "Animasyon"), ("anime", "Animasyon"), ("documentary", "Belgesel"), ("western", "Western"),
                ("histor", "Tarih"), ("biograph", "Biyografi"), ("comedy", "Komedi"), ("drama", "Dram"), ("famil", "Aile"),
                ("music", "Müzik"), ("war film", "Savaş"), ("war television", "Savaş"))
BOOK_GENRES = (("comics", "Çizgi roman"), ("graphic novel", "Çizgi roman"), ("self-help", "Kişisel gelişim"), ("essay", "Deneme"),
               ("science fiction", "Bilimkurgu"), ("fantasy", "Fantastik"), ("detective", "Polisiye"), ("crime", "Polisiye"),
               ("thriller", "Gerilim"), ("horror", "Korku"), ("romance", "Romantik"), ("love stor", "Romantik"),
               ("adventure", "Macera"), ("histor", "Tarih"), ("biograph", "Biyografi"), ("poetry", "Şiir"), ("poems", "Şiir"),
               ("short stor", "Öykü"), ("philosoph", "Felsefe"), ("psycholog", "Psikoloji"), ("novel", "Roman"))
PODCAST_GENRES = {"1301": "Sanat", "1303": "Mizah", "1304": "Eğitim", "1305": "Çocuk ve aile", "1309": "TV ve sinema",
                  "1310": "Müzik", "1314": "Din ve maneviyat", "1318": "Teknoloji", "1321": "Ekonomi", "1324": "Kültür",
                  "1483": "Kurgu", "1487": "Tarih", "1488": "Gerçek suç", "1489": "Haber", "1502": "Boş zaman",
                  "1511": "Kamu yönetimi", "1512": "Sağlık ve spor", "1533": "Bilim", "1545": "Spor"}
STEAM_GENRES = {"1": "Aksiyon", "2": "Strateji", "3": "Rol yapma", "9": "Yarış", "18": "Spor", "23": "Bağımsız", "25": "Macera",
                "28": "Simülasyon"}
PLATFORMS = ("PC", "Steam Deck", "PlayStation 5", "PlayStation 4", "Xbox", "Switch", "Telefon", "Mac")
PLATFORM_WORDS = (("microsoft windows", "PC"), ("linux", "PC"), ("steamos", "PC"), ("playstation 5", "PlayStation 5"),
                  ("playstation 4", "PlayStation 4"), ("xbox", "Xbox"), ("nintendo switch", "Switch"), ("ios", "Telefon"),
                  ("android", "Telefon"), ("macos", "Mac"), ("mac os", "Mac"))


class Unavailable(Exception):
    """A source could not be asked, or answered something that cannot be read."""

    wait: int | None = None     # seconds the source asked to be left alone


# what a source's unexpected shape raises while it is being read
BROKEN = (AttributeError, IndexError, KeyError, TypeError, ValueError, OverflowError)


# ---------------------------------------------------------------- the network
def _checked(address: str, hosts: frozenset[str] | None) -> str:
    """The host of an address that may be asked: https on its own port, and one of ``hosts`` or else a public name."""
    try:
        parts = urlsplit(address)
        host, port = (parts.hostname or "").rstrip("."), parts.port
    except ValueError:
        raise Unavailable("bad address") from None
    if parts.scheme != "https" or port not in (None, 443) or parts.username or parts.password or not host:
        raise Unavailable("only plain https addresses are asked")
    if hosts is not None:
        if host not in hosts:
            raise Unavailable(f"host not allowed: {host}")
    else:
        last = host.rsplit(".", 1)[-1]
        # a name whose last part is a number or hex is an address in disguise
        numeric = re.fullmatch(r"[0-9]+|0x[0-9a-f]*", last)
        if "." not in host or ":" in host or numeric or last in ("localhost", "local", "internal"):
            raise Unavailable(f"host not allowed: {host}")
    return host


def _public(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if ip.version == 6:
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif ip in ipaddress.ip_network("64:ff9b::/96"):
            ip = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
    return ip.is_global and not ip.is_multicast


def _addresses(host: str) -> list[str]:
    """Every address of a name, refused unless all of them are on the public internet."""
    found = [info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    if not found or not all(_public(address) for address in found):
        raise Unavailable(f"not a public address: {host}")
    return found


class _Pinned(http.client.HTTPSConnection):
    """Connects to the very address that was checked, so that a second lookup cannot answer something else."""

    def connect(self) -> None:
        last: OSError | None = None
        for address in _addresses(self.host):
            try:
                raw = socket.create_connection((address, 443), self.timeout)
            except OSError as error:
                last = error
                continue
            self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=self.host)
            return
        raise last or OSError("no address")


class _PinnedHandler(urllib.request.HTTPSHandler):
    def https_open(self, request):
        return self.do_open(_Pinned, request)


class _Guard(urllib.request.HTTPRedirectHandler):
    """A redirect is asked about like the first address."""

    def __init__(self, hosts: frozenset[str] | None):
        self.hosts = hosts

    def redirect_request(self, request, answer, code, message, headers, address):
        _checked(address, self.hosts)
        return super().redirect_request(request, answer, code, message, headers, address)


def _download(address: str, opener: urllib.request.OpenerDirector) -> bytes:
    until, got = time.monotonic() + TIMEOUT, bytearray()
    try:
        request = urllib.request.Request(address, headers={"User-Agent": UA})
        with opener.open(request, timeout=TIMEOUT) as answer:
            while block := answer.read1(65536):
                got += block
                if len(got) > MAX_BYTES:
                    raise Unavailable("the answer is too large")
                if time.monotonic() > until:
                    raise Unavailable("the answer is too slow")
    except Unavailable:
        raise
    except Exception as error:
        failed = Unavailable(f"{urlsplit(address).hostname}: {getattr(error, 'code', None) or type(error).__name__}")
        if getattr(error, "code", None) == 429:
            asked = error.headers.get("Retry-After", "")
            failed.wait = int(asked) if asked.isdigit() else 2
        raise failed from None
    return bytes(got)


_asked_wikimedia = 0.0


def _pace(host: str, pace: float) -> None:
    global _asked_wikimedia
    if host.endswith((".wikidata.org", ".wikipedia.org")):
        time.sleep(max(0.0, _asked_wikimedia + pace - time.monotonic()))
        _asked_wikimedia = time.monotonic()


def fetch(address: str, pace: float | None = None) -> bytes:
    """One GET from one of the known sources."""
    _pace(_checked(address, HOSTS), PACE if pace is None else pace)
    return _download(address, urllib.request.build_opener(_Guard(HOSTS)))


def fetch_calmly(address: str) -> bytes:
    """The same for a round nobody waits for."""
    return fetch(address, CALM)


def fetch_feed(address: str) -> bytes:
    """One GET of a podcast's feed, which may live anywhere public. No proxy, so the checked address is the one reached."""
    _checked(address, None)
    return _download(address, urllib.request.build_opener(urllib.request.ProxyHandler({}), _PinnedHandler(), _Guard(None)))


# ---------------------------------------------------------------- reading
def _address(base: str, **query) -> str:
    return f"{base}?{urlencode(query)}"


def _plain_words(text: str | None) -> str:
    text = (text or "").replace("ı", "i").replace("İ", "I")
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join(re.findall(r"\w+", "".join(c for c in text if not unicodedata.combining(c))))


def _likeness(wanted: str, *names: str | None) -> int:
    """100 for the same title, less the more the two differ."""
    a, best = _plain_words(wanted), 0
    for name in names:
        b = _plain_words(name)
        if not a or not b:
            continue
        if a == b:
            return 100
        ours, theirs = set(a.split()), set(b.split())
        if ours <= theirs:
            best = max(best, 80 - min(len(theirs - ours) * 5, 30))
        elif len(a) >= 4 and b.startswith(a):
            best = max(best, 55)
        else:
            best = max(best, int(50 * len(ours & theirs) / len(ours | theirs)))
    return best


def _text(value: str | None) -> str:
    """Markup taken out, at most ABOUT characters."""
    value = re.sub(r"(?i)<br\s*/?>|</p>", "\n", value or "")
    value = html.unescape(re.sub(r"<[^>]+>", "", value))
    return re.sub(r"\n\s*\n+", "\n", value).strip()[:ABOUT].rstrip()


def _https(value) -> str:
    return value if isinstance(value, str) and value.startswith("https://") else ""


def _link(value) -> str:
    return value if isinstance(value, str) and value.startswith(("https://", "http://")) else ""


def _year(date: str | None) -> int | None:
    return int(date[:4]) if date and date[:4].isdigit() else None


def _unique(values) -> list:
    return list(dict.fromkeys(v for v in values if v))


def _genres(labels, table) -> list[str]:
    out: list[str] = []
    for label in labels:
        low = str(label or "").lower()
        fits = [word for key, word in table if key in low]
        out += fits if table is GAME_GENRES else fits[:2]
    return _unique(out)[:5]


def _kept(facts: dict) -> dict:
    return {key: value for key, value in facts.items() if value not in (None, "", [], {})}


def _merge(facts: dict, more: dict) -> None:
    """Adds what is still unknown."""
    for key, value in more.items():
        if value not in (None, "", [], {}) and not facts.get(key):
            facts[key] = value


def _hit(ref: str, name: str, year: int | None, by: str, cover: str) -> dict:
    return {"ref": ref, "name": name, "year": year, "by": by or "", "cover": _https(cover)}


def _ranked(found: list[tuple[int, int | None, int, dict]], year: int | None) -> list[dict]:
    """(likeness, year, how well known, the answer): the same title first, then the year asked for, then the better known."""
    found = [f for f in found if f[0] >= 40]
    found.sort(key=lambda f: (f[0] != 100, year is not None and f[1] != year, -f[0], -f[2]))
    out, seen = [], set()
    for f in found:
        if f[3]["ref"] not in seen:
            seen.add(f[3]["ref"])
            out.append(f[3])
    return out[:FOUND]


# ---------------------------------------------------------------- Wikidata
def _values(entity: dict, prop: str) -> list:
    claims = [c for c in entity.get("claims", {}).get(prop, []) if c.get("rank") != "deprecated"]
    claims.sort(key=lambda c: c.get("rank") != "preferred")
    return [c["mainsnak"]["datavalue"]["value"] for c in claims if "datavalue" in c["mainsnak"]]


def _linked(entity: dict, prop: str) -> list[str]:
    return [v["id"] for v in _values(entity, prop) if isinstance(v, dict) and "id" in v]


def _first_date(entity: dict, prop: str = "P577") -> tuple[str, int | None]:
    """The earliest date; "" for the day when only the year of it is known."""
    dates = [(v["time"][1:11], v["precision"]) for v in _values(entity, prop) if v.get("precision", 0) >= 9]
    if not dates:
        return "", None
    year = min(d[:4] for d, _ in dates)
    days = sorted(d for d, precision in dates if precision >= 11 and d[:4] == year)
    return (days[0] if days else ""), int(year)


def _label(entity: dict, languages=("tr", "en", "mul")) -> str:
    labels = entity.get("labels", {})
    for language in languages:
        if language in labels:
            return labels[language]["value"]
    return next(iter(labels.values()))["value"] if labels else ""


def _said(records: dict, ids: list[str], languages=("mul", "en", "tr")) -> list[str]:
    return [name for i in ids if i in records and (name := _label(records[i], languages))]


def _names(entity: dict) -> list[str]:
    names = [v["value"] for k, v in entity.get("labels", {}).items() if k in ("tr", "en", "mul")]
    names += [x["value"] for k, v in entity.get("aliases", {}).items() if k in ("tr", "en", "mul") for x in v]
    return names + [v["text"] for v in _values(entity, "P1476")]


def _original(entity: dict) -> str:
    return next((v["text"] for v in _values(entity, "P1476")), "")


class _PageData(HTMLParser):
    """The data Steam's public page of achievements carries along to draw itself."""

    def __init__(self):
        super().__init__()
        self.inside = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.inside = tag == "script" and dict(attrs).get("id") == "valve-ssr-data"

    def handle_endtag(self, tag):
        self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)


def _achievement_rows(data: str, appid: str) -> list[dict]:
    """Its rows, with the share of players beside each; [] for a page that lists none."""
    queries = json.loads(json.loads(data)["renderContext"]["queryData"])["queries"]
    found = {q["queryKey"][-1]: q["state"].get("data") for q in queries if q["queryKey"][0] == "achievements"}
    shares = (found.get("globalpercentages") or {}).get("percentages", {})
    out = []
    for group in (found.get("schema_v2") or {}).get("groups", []):
        for row in group.get("achievements", []):
            name, icon = (row.get("name") or "").strip(), row.get("icon_achieved") or ""
            share = shares.get(str(row.get("internal_key")))
            if name:
                out.append({"name": name, "text": (row.get("description") or "").strip(),
                            "icon": f"{ICONS}{appid}/{icon}" if re.fullmatch(r"\w+\.(jpg|png)", icon) else "",
                            "share": None if share is None else round(float(share), 1)})
    return sorted(out, key=lambda a: -(a["share"] or 0))


def _feed_minutes(value: str | None) -> int | None:
    """"01:02:03", "62:03" or seconds."""
    try:
        seconds = 0.0
        for part in (value or "").strip().split(":"):
            seconds = seconds * 60 + float(part)
        return round(seconds / 60) or None
    except (ValueError, OverflowError):
        return None


class Works:
    """``get(address) -> bytes`` reaches the sources; the tests give their own."""

    def __init__(self, get: Callable[[str], bytes] = fetch):
        self.get = get
        self.get_feed = fetch_feed if get in (fetch, fetch_calmly) else get

    # ---------- plumbing ----------
    def _json(self, address: str) -> dict | list:
        try:
            try:
                raw = self.get(address)
            except Unavailable as busy:
                if busy.wait is None or busy.wait > PATIENCE:
                    raise
                time.sleep(busy.wait)
                raw = self.get(address)
            return json.loads(raw.decode("utf-8-sig"))
        except (ValueError, RecursionError):
            raise Unavailable(f"{urlsplit(address).hostname}: an answer that cannot be read") from None

    def _try(self, function, *args):
        """A second source: when it fails, what the others said still stands."""
        try:
            return function(*args)
        except (Unavailable, *BROKEN):
            return None

    def _ref(self, ref: str, sources: tuple[str, ...]) -> tuple[str, str]:
        match = re.fullmatch(r"([a-z]+):([A-Za-z0-9]{1,20})", ref) if isinstance(ref, str) else None
        if not match or match[1] not in sources or not re.fullmatch(IDS[match[1]], match[2]):
            raise ValueError("not a ref of this kind")
        return match[1], match[2]

    def _read(self, function, *args):
        try:
            return function(*args)
        except BROKEN:
            raise Unavailable("an answer that cannot be read") from None

    # ---------- the public side ----------
    def search(self, kind: str, text: str) -> list[dict]:
        """Up to six works that fit the title, best first; "Title (1999)" asks for that year."""
        if kind not in KINDS:
            raise ValueError("unknown kind")
        text, year = " ".join(str(text).split())[:150], None
        if asked := re.fullmatch(r"(.+?) ?\((1[89]\d\d|20\d\d)\)", text):
            text, year = asked[1], int(asked[2])
        if not _plain_words(text):
            return []
        return self._read(getattr(self, f"_search_{kind}"), text, year)

    def facts(self, kind: str, ref: str) -> dict:
        """What the sources say about one work; only what was found."""
        if kind not in KINDS:
            raise ValueError("unknown kind")
        source, key = self._ref(ref, SOURCES[kind])
        return _kept(self._read(getattr(self, f"_facts_{kind}"), source, key))

    def episodes(self, ref: str) -> list[dict]:
        """Every regular episode of a series, in order."""
        _, key = self._ref(ref, ("tvmaze",))
        return self._read(self._episodes, key)

    def achievements(self, ref: str) -> list[dict]:
        """Every achievement of a Steam game, the most common first."""
        _, key = self._ref(ref, ("steam",))
        return self._read(self._achievements, key)

    def feed(self, ref: str) -> list[dict]:
        """The newest episodes of a podcast."""
        _, key = self._ref(ref, ("itunes",))
        return self._read(self._feed, key)

    # ---------- Wikidata and Wikipedia ----------
    def _entities(self, ids: list[str], props: str) -> dict:
        found = self._json(_address(WD, action="wbgetentities", format="json", ids="|".join(ids[:50]), props=props,
                                    languages="tr|en|mul"))
        return found["entities"]

    def _wd_search(self, query: str, limit: int = 8) -> list[str]:
        found = self._json(_address(WD, action="query", list="search", format="json", srlimit=limit, srsearch=query))
        return [hit["title"] for hit in found["query"]["search"]]

    def _wd_found(self, kind: str, text: str) -> list[tuple[int, dict, int]]:
        """(likeness, entity, its place) for the works of this kind that Wikidata knows by the text; two requests."""
        types = "|".join(f"P31={t}" for t in TYPES[kind])
        ids = self._wd_search(f"{text.replace(':', ' ')} haswbstatement:{types}")
        if not ids:
            return []
        found = self._entities(ids, "labels|aliases|descriptions|claims|sitelinks")
        return [(_likeness(text, *_names(found[i])), found[i], n) for n, i in enumerate(ids) if i in found]

    def _records(self, ids: list[str]) -> dict[str, dict]:
        """The names of many things in one request: Wikimedia lets a caller like this one ask only a few times a minute."""
        ids = _unique(ids)
        return self._entities(ids, "labels") if ids else {}

    def _page(self, entity: dict, language: str) -> dict:
        """The opening words and the infobox picture of the entity's article, if it has one in this language."""
        title = entity.get("sitelinks", {}).get(f"{language}wiki", {}).get("title")
        if not title:
            return {}
        found = self._json(_address(f"https://{language}.wikipedia.org/w/api.php", action="query", format="json", titles=title,
                                    prop="extracts|pageimages", exintro=1, explaintext=1, pilicense="any", piprop="original"))
        page = next(iter(found["query"]["pages"].values()))
        picture = page.get("original", {})
        source = (picture.get("source") or "").split("?")[0]
        upright = picture.get("height", 0) > picture.get("width", 0) and re.search(r"(?i)\.(jpe?g|png|webp)$", source)
        return {"about": _text(page.get("extract")), "cover": _https(source) if upright else "",
                "height": picture.get("height", 0) if upright else 0}

    def _article(self, entity: dict) -> dict:
        """Turkish words where there are any, and the taller of the two covers."""
        pages = [self._try(self._page, entity, language) or {} for language in ("tr", "en")]
        best = max(pages, key=lambda p: p.get("height", 0))
        return {"about": next((p["about"] for p in pages if p.get("about")), ""), "cover": best.get("cover", ""),
                "height": best.get("height", 0)}

    # ---------- films ----------
    def _search_film(self, text: str, year: int | None) -> list[dict]:
        found = [f for f in self._wd_found("film", text) if f[0] >= 40]
        titles = {f[1]["id"]: f[1].get("sitelinks", {}).get("enwiki", {}).get("title") for f in found}
        covers = self._try(self._thumbnails, [t for t in titles.values() if t]) or {}
        out = []
        for likeness, entity, place in found:
            date = _first_date(entity)[1]
            said = entity.get("descriptions", {}).get("en", {}).get("value", "")
            maker = re.search(r"\b(?:film|movie|directed) by (.+)$", said)
            out.append((likeness, date, len(entity.get("sitelinks", {})) * 10 - place,
                        _hit(f"wd:{entity['id']}", _label(entity), date, maker[1] if maker else "",
                             covers.get(titles[entity["id"]], ""))))
        return _ranked(out, year)

    def _thumbnails(self, titles: list[str]) -> dict[str, str]:
        if not titles:
            return {}
        found = self._json(_address("https://en.wikipedia.org/w/api.php", action="query", format="json",
                                    titles="|".join(titles[:20]), prop="pageimages",
                                    pilicense="any", piprop="thumbnail", pithumbsize=300, pilimit=20))
        return {p["title"]: p["thumbnail"]["source"].split("?")[0] for p in found["query"]["pages"].values() if "thumbnail" in p}

    def _facts_film(self, source: str, key: str) -> dict:
        entity = self._entities([key], "labels|claims|sitelinks")[key]
        directors, cast, kinds = _linked(entity, "P57"), _linked(entity, "P161")[:CAST], _linked(entity, "P136")
        makers = _linked(entity, "P272")[:1]
        records = self._try(self._records, directors + cast + makers + kinds) or {}
        date, year = _first_date(entity)
        length = next((v for v in _values(entity, "P2047") if v.get("unit", "").endswith("Q7727")), None)
        imdb = next(iter(_values(entity, "P345")), "")
        article = self._article(entity)
        return {"name": _label(entity), "original": _original(entity), "year": year, "released": date,
                "cover": article["cover"], "by": _said(records, directors),
                "publisher": ", ".join(_said(records, makers)),
                "genres": _genres(_said(records, kinds, ("en", "mul")), STORY_GENRES),
                "minutes": round(float(length["amount"])) if length else None,
                "cast": _said(records, cast),
                "link": _link(next(iter(_values(entity, "P856")), "")) or
                (f"https://www.imdb.com/title/{imdb}/" if re.fullmatch(r"tt\d+", imdb) else ""),
                "about": article["about"]}

    # ---------- series ----------
    def _search_series(self, text: str, year: int | None) -> list[dict]:
        found = []
        for place, hit in enumerate(self._json(_address(f"{TVMAZE}/search/shows", q=text))):
            show = hit["show"]
            date = _year(show.get("premiered"))
            channel = show.get("network") or show.get("webChannel") or {}
            found.append((_likeness(text, show["name"]), date, show.get("weight", 0) * 10 - place,
                          _hit(f"tvmaze:{show['id']}", show["name"], date, channel.get("name", ""),
                               (show.get("image") or {}).get("medium", ""))))
        if not any(f[0] == 100 for f in found):
            # a foreign series asked for by its Turkish name: Wikidata knows both names, and TVMaze's number
            for likeness, entity, place in self._try(self._wd_found, "series", text) or []:
                key = next(iter(_values(entity, "P8600")), "")
                if re.fullmatch(r"\d{1,20}", key):
                    date = _first_date(entity, "P580")[1] or _first_date(entity)[1]
                    found = [f for f in found if f[3]["ref"] != f"tvmaze:{key}" or f[0] >= likeness]
                    found.append((likeness, date, len(entity.get("sitelinks", {})) * 10 - place,
                                  _hit(f"tvmaze:{key}", _label(entity), date, "", "")))
        return _ranked(found, year)

    def _facts_series(self, source: str, key: str) -> dict:
        embeds = [("embed[]", e) for e in ("cast", "crew", "seasons", "episodes", "images")]
        show = self._json(f"{TVMAZE}/shows/{key}?{urlencode(embeds)}")
        more = show["_embedded"]
        counts: dict[int, int] = {}
        for episode in more["episodes"]:
            if episode.get("number") is not None:
                counts[episode["season"]] = counts.get(episode["season"], 0) + 1
        for season in more["seasons"]:
            number = season.get("number")
            if number:
                counts[number] = max(counts.get(number, 0), season.get("episodeOrder") or 0)
        seasons = [counts.get(n, 0) for n in range(1, min(max(counts, default=0), 100) + 1)]
        while seasons and not seasons[-1]:
            seasons.pop()
        pictures = [i for i in more["images"] if i.get("type") == "background"]
        pictures.sort(key=lambda i: not i.get("main"))
        channel = show.get("network") or show.get("webChannel") or {}
        return {"name": show["name"], "original": show["name"], "year": _year(show.get("premiered")),
                "released": show.get("premiered"), "cover": _https((show.get("image") or {}).get("original")),
                "wide": _https(pictures[0]["resolutions"]["original"]["url"]) if pictures else "",
                "by": _unique(c["person"]["name"] for c in more["crew"] if c["type"] == "Creator"),
                "publisher": channel.get("name"), "genres": _genres(show.get("genres", []), STORY_GENRES),
                "minutes": show.get("averageRuntime") or show.get("runtime"),
                "seasons": ",".join(str(n) for n in seasons),
                "cast": _unique(c["person"]["name"] for c in more["cast"])[:CAST],
                "link": _link(show.get("officialSite")) or _link(show.get("url")), "about": _text(show.get("summary"))}

    def _episodes(self, key: str) -> list[dict]:
        out = [{"season": e["season"], "number": e["number"], "name": e.get("name") or "", "date": e.get("airdate") or "",
                "minutes": e.get("runtime")}
               for e in self._json(f"{TVMAZE}/shows/{key}/episodes") if e.get("number") is not None]
        return sorted(out, key=lambda e: (e["season"], e["number"]))

    # ---------- games ----------
    def _items(self, ids: list[str]) -> dict[str, dict]:
        """Steam's shop records: the only way to the real addresses of the artwork."""
        asked = {"ids": [{"appid": int(i)} for i in ids], "context": {"language": "turkish", "country_code": "TR"},
                 "data_request": {"include_assets": True, "include_release": True, "include_basic_info": True,
                                  "include_platforms": True}}
        found = self._json(_address("https://api.steampowered.com/IStoreBrowseService/GetItems/v1",
                                    input_json=json.dumps(asked, separators=(",", ":"))))
        return {str(item["appid"]): item for item in found["response"]["store_items"] if item.get("appid")}

    def _art(self, item: dict, *names: str) -> str:
        assets = item.get("assets", {})
        pattern = assets.get("asset_url_format", "").split("?")[0]
        file = next((assets[n] for n in names if assets.get(n)), "")
        return ASSETS + pattern.replace("${FILENAME}", file.split("?")[0]) if file and "${FILENAME}" in pattern else ""

    def _search_game(self, text: str, year: int | None) -> list[dict]:
        answer = self._try(self._json, _address(f"{STORE}/storesearch/", term=text, l="turkish", cc="TR"))
        shop = []
        for place, item in enumerate((answer or {}).get("items", [])):
            likeness = _likeness(text, item.get("name"))
            if likeness >= 40 and not re.search(r"(?i)soundtrack|artbook|\bdemo\b|\bdlc\b|\bpass\b", item["name"]):
                shop.append((likeness, place, str(int(item["id"])), item["name"]))
        shop.sort(key=lambda s: (-s[0], s[1]))
        found = []
        if any(s[0] >= 50 for s in shop):
            records = self._try(self._items, [s[2] for s in shop[:10]]) or {}
            for likeness, place, key, name in shop[:10]:
                item = records.get(key, {})
                if item.get("type", 0) != 0:      # soundtracks, add-ons and the like
                    continue
                stamp = item.get("release", {}).get("steam_release_date")
                date = dt.datetime.fromtimestamp(stamp, dt.timezone.utc).year if stamp else None
                makers = item.get("basic_info", {}).get("developers", [])
                found.append((likeness, date, -place, _hit(f"steam:{key}", name, date, makers[0]["name"] if makers else "",
                                                           self._art(item, "library_capsule", "library_capsule_2x", "header"))))
        else:
            # not sold on Steam (a console's own game): Wikidata
            wikidata = self._try(self._wd_found, "game", text)
            if wikidata is None and answer is None:
                raise Unavailable("neither Steam nor Wikidata answered")
            for likeness, entity, place in wikidata or []:
                date = _first_date(entity)[1]
                key = next(iter(_values(entity, "P1733")), "")
                ref = f"steam:{key}" if re.fullmatch(r"\d{1,20}", key) else f"wd:{entity['id']}"
                found.append((likeness, date, len(entity.get("sitelinks", {})) * 10 - place,
                              _hit(ref, _label(entity, ("en", "mul", "tr")), date, "", "")))
            found += [(likeness, None, -place, _hit(f"steam:{key}", name, None, "", "")) for likeness, place, key, name in shop]
        return _ranked(found, year)

    def _facts_game(self, source: str, key: str) -> dict:
        if source == "steam":
            entity, appid = self._try(self._by_property, "P1733", key), key
        else:
            entity = self._entities([key], "labels|claims|sitelinks")[key]
            appid = next((i for i in _values(entity, "P1733") if re.fullmatch(r"\d{1,20}", i)), "")
        facts: dict = {}
        if appid:
            facts = (self._steam(appid) if source == "steam" else self._try(self._steam, appid)) or {}
        if entity:
            wiki = self._wiki_game(entity)
            # a game that reached Steam years after it came out keeps its first year
            if wiki["year"] and facts.get("year") and facts["year"] - wiki["year"] > 2:
                facts["year"], facts["released"] = wiki["year"], wiki["released"]
            elif facts.get("year"):
                wiki["year"], wiki["released"] = None, ""
            runs = facts.get("platforms", []) + wiki.pop("platforms")
            facts["platforms"] = [p for p in PLATFORMS if p in runs]
            facts["genres"] = _unique(facts.get("genres", []) + wiki.pop("genres"))[:6]
            _merge(facts, wiki)
        return facts

    def _by_property(self, prop: str, value: str) -> dict | None:
        ids = self._wd_search(f"haswbstatement:{prop}={value}", 1)
        return self._entities(ids, "labels|claims|sitelinks")[ids[0]] if ids else None

    def _steam(self, appid: str) -> dict:
        answer = self._json(_address(f"{STORE}/appdetails", appids=appid, l="turkish", cc="TR"))[appid]
        if not answer.get("success"):
            raise Unavailable("Steam has no page for it")
        data = answer["data"]
        item = (self._try(self._items, [appid]) or {}).get(appid, {})
        release = item.get("release", {})
        stamp = None if release.get("is_coming_soon") else release.get("steam_release_date")
        date = dt.datetime.fromtimestamp(stamp, dt.timezone.utc).date().isoformat() if stamp else ""
        runs = data.get("platforms", {})
        platforms = [name for key, name in (("windows", "PC"), ("mac", "Mac")) if runs.get(key)]
        if item.get("platforms", {}).get("steam_deck_compat_category") in (2, 3):   # playable, verified
            platforms.append("Steam Deck")
        return {"name": data["name"], "year": _year(date), "released": date,
                "cover": self._art(item, "library_capsule_2x", "library_capsule"),
                "wide": self._art(item, "library_hero_2x", "library_hero", "header"),
                "by": data.get("developers", []), "publisher": ", ".join(data.get("publishers", [])[:2]),
                "genres": _unique(STEAM_GENRES.get(str(g.get("id"))) for g in data.get("genres", [])),
                "platforms": platforms,
                "link": _link(data.get("website")) or f"https://store.steampowered.com/app/{appid}/",
                "about": _text(data.get("short_description"))}

    def _wiki_game(self, entity: dict) -> dict:
        makers, sellers = _linked(entity, "P178"), _linked(entity, "P123")[:2]
        systems, kinds = _linked(entity, "P400"), _linked(entity, "P136")
        records = self._try(self._records, makers + sellers + systems + kinds) or {}
        english = ("en", "mul", "tr")
        runs = [name.lower() for name in _said(records, systems, english)]
        date, year = _first_date(entity)
        article = self._article(entity)
        return {"name": _label(entity, ("en", "mul", "tr")), "year": year, "released": date, "cover": article["cover"],
                "by": _said(records, makers, english), "publisher": ", ".join(_said(records, sellers, english)),
                "genres": _genres(_said(records, kinds, english), GAME_GENRES),
                "platforms": [name for word, name in PLATFORM_WORDS if any(re.search(rf"\b{word}\b", r) for r in runs)],
                "link": _link(next(iter(_values(entity, "P856")), "")), "about": article["about"]}

    def _achievements(self, appid: str) -> list[dict]:
        page = _PageData()
        page.feed(self.get(f"https://steamcommunity.com/stats/{appid}/achievements/?l=turkish").decode("utf-8", "replace"))
        page.close()
        return _achievement_rows("".join(page.parts), appid) if page.parts else []

    # ---------- books ----------
    def _ol_search(self, query: str, limit: int) -> list[dict]:
        return self._json(_address(f"{OL}/search.json", q=query, lang="tr", limit=limit,
                                   fields="key,title,author_name,first_publish_year,edition_count,number_of_pages_median,"
                                          "subject,cover_i,editions,editions.title"))["docs"]

    def _search_book(self, text: str, year: int | None) -> list[dict]:
        docs = self._try(self._ol_search, text, 20)
        works: dict[tuple, list] = {}
        for doc in docs or []:
            titles = [e.get("title") for e in doc.get("editions", {}).get("docs", [])] + [doc["title"]]
            name = max(filter(None, titles), key=lambda t: _likeness(text, t))
            author = (doc.get("author_name") or [""])[0]
            likeness, known = _likeness(text, name), doc.get("edition_count", 0)
            date, cover = doc.get("first_publish_year"), doc.get("cover_i")
            entry = [likeness, date, known if author else -1,
                     _hit(f"ol:{doc['key'].rsplit('/', 1)[-1]}", name.rstrip(" ."), date, author,
                          f"https://covers.openlibrary.org/b/id/{int(cover)}-M.jpg" if cover else "")]
            # one book often has several records: the fullest one stands for all
            same = (_plain_words(name), _plain_words(author))
            if same not in works or known > works[same][2]:
                works[same] = entry
        # Open Library's year is often that of a later printing: Wikidata's wins when its description names the same author
        wikidata = self._try(self._wd_found, "book", text)
        if wikidata is None and docs is None:
            raise Unavailable("neither Open Library nor Wikidata answered")
        for entry in works.values():
            author = _plain_words(entry[3]["by"])
            for likeness, entity, _ in wikidata or []:
                said = " ".join(v["value"] for v in entity.get("descriptions", {}).values())
                date = _first_date(entity)[1]
                if author and date and likeness == entry[0] == 100 and author in _plain_words(said):
                    entry[1] = entry[3]["year"] = date
                    entry[2] += 1000
                    break
        found = [tuple(entry) for entry in works.values()]
        if not any(f[0] >= 70 for f in found):
            for likeness, entity, place in wikidata or []:
                date = _first_date(entity)[1]
                found.append((likeness, date, len(entity.get("sitelinks", {})) * 10 - place,
                              _hit(f"wd:{entity['id']}", _label(entity), date, "", "")))
        return _ranked(found, year)

    def _facts_book(self, source: str, key: str) -> dict:
        entity, work, unsure = None, key if source == "ol" else "", False
        if source == "wd":
            entity = self._entities([key], "labels|claims|sitelinks")[key]
            work = next((i for i in _values(entity, "P648") if re.fullmatch(r"OL\d{1,18}W", i)), "")
        else:
            try:
                entity = self._by_property("P648", key)
            except (Unavailable, *BROKEN):
                unsure = True
        shop: dict = {}
        if work:
            shop = (self._open_library(work) if source == "ol" else self._try(self._open_library, work)) or {}
        if source == "ol" and not entity and shop.get("by"):
            try:
                entity = self._book_entity(shop["work_title"], shop["by"])
                unsure = False
            except (Unavailable, *BROKEN):
                unsure = True
        if unsure:      # its year is too often a later printing's to be shown unchecked
            shop.pop("year", None)
        facts = self._wiki_book(entity) if entity else {}
        author_genres = facts.pop("genres", [])
        turkish = shop.pop("turkish", "")
        title = shop.pop("work_title", "")
        english = facts.pop("english", "") or title
        name = turkish or facts.get("name") or title
        original = facts.get("original") or title
        _merge(facts, {k: v for k, v in shop.items() if k != "genres"})
        facts["name"] = name
        facts["original"] = original
        facts["genres"] = _unique(author_genres + shop.get("genres", []))[:4]
        if facts.get("by") and (facts.get("height") or 0) < 600:
            cover = self._try(self._apple_book, {"TR": name, "US": english}, [name, english, original], facts["by"][0])
            if cover:
                facts["cover"] = cover
        facts.pop("height", None)
        return facts

    def _open_library(self, key: str) -> dict:
        doc = next((d for d in self._ol_search(f"key:/works/{key}", 1)), {})
        work = self._try(self._json, f"{OL}/works/{key}.json") or {}
        editions = (self._try(self._json, f"{OL}/works/{key}/editions.json?limit=300") or {}).get("entries", [])
        title = doc.get("title") or work.get("title") or ""

        def turkish(edition):
            return any(x["key"].endswith("/tur") for x in edition.get("languages", []))

        def worth(edition):
            numbered = bool(edition.get("isbn_13") or edition.get("isbn_10"))
            return (turkish(edition), bool(edition.get("number_of_pages")), numbered,
                    _likeness(title, edition.get("title")), str(edition.get("publish_date", ""))[-4:])

        local = [e for e in editions if turkish(e)]
        best = max(local, key=worth) if local else None
        described = work.get("description")
        facts = {"work_title": title, "turkish": (best or {}).get("title", "").rstrip(" ."),
                 "by": doc.get("author_name", []), "year": doc.get("first_publish_year"),
                 "genres": _genres(doc.get("subject", []), BOOK_GENRES)[:3],
                 "about": _text(described.get("value") if isinstance(described, dict) else described),
                 "link": f"{OL}/works/{key}"}
        if best:
            isbn = (best.get("isbn_13") or best.get("isbn_10") or [""])[0]
            facts.update(isbn=isbn, pages=best.get("number_of_pages"), publisher=(best.get("publishers") or [""])[0])
        if not facts.get("pages"):
            facts["pages"] = doc.get("number_of_pages_median")
        return facts

    def _book_entity(self, title: str, authors: list[str]) -> dict | None:
        """For a book whose Wikidata record does not name Open Library: the title and the author must both fit."""
        wanted = {_plain_words(a) for a in authors}
        for likeness, entity, _ in self._wd_found("book", title):
            if likeness == 100:
                authors = _linked(entity, "P50")
                if wanted & {_plain_words(a) for a in _said(self._records(authors), authors)}:
                    return entity
        return None

    def _wiki_book(self, entity: dict) -> dict:
        authors, kinds = _linked(entity, "P50"), _linked(entity, "P136")
        records = self._try(self._records, authors + kinds) or {}
        date, year = _first_date(entity)
        article = self._article(entity)
        return {"name": _label(entity), "english": _label(entity, ("en",)), "original": _original(entity), "year": year,
                "released": date, "by": _said(records, authors),
                "genres": _genres(_said(records, kinds, ("en", "mul")), BOOK_GENRES),
                "cover": article["cover"], "height": article["height"], "about": article["about"],
                "link": _link(next(iter(_values(entity, "P856")), ""))}

    def _apple_book(self, asked: dict[str, str], titles: list[str], author: str) -> str:
        """An upright cover that answers without a redirect; the edition may be in another language."""
        wanted = {_plain_words(t) for t in titles if t}
        written = set(_plain_words(author).split())
        for country, title in asked.items():
            found = self._json(_address(f"{ITUNES}/search", term=f"{title} {author}", entity="ebook", country=country, limit=5))
            for book in found["results"]:
                if _plain_words(book.get("trackName")) in wanted and written & set(_plain_words(book.get("artistName")).split()):
                    return _https(book.get("artworkUrl100", "").replace("100x100bb", "900x900bb"))
        return ""

    # ---------- podcasts ----------
    def _search_podcast(self, text: str, year: int | None) -> list[dict]:
        found, failed = [], None
        for country in ("TR", "US"):
            try:
                results = self._json(_address(f"{ITUNES}/search", term=text, media="podcast", entity="podcast",
                                              country=country, limit=10))["results"]
            except Unavailable as error:
                failed = error
                continue
            for place, show in enumerate(results):
                likeness = max(_likeness(text, show.get("collectionName")), min(_likeness(text, show.get("artistName")), 60))
                found.append((likeness, None, -place, _hit(f"itunes:{int(show['collectionId'])}", show["collectionName"], None,
                                                           show.get("artistName", ""), show.get("artworkUrl600", ""))))
            if any(f[0] == 100 for f in found):
                break
        if failed and not found:
            raise failed
        return _ranked(found, year)

    def _lookup(self, key: str) -> tuple[dict, list[dict]]:
        """The podcast and its newest episodes, from iTunes."""
        results: list = []
        for country in ("TR", "US"):
            results = self._json(_address(f"{ITUNES}/lookup", id=key, entity="podcastEpisode", limit=NEWEST,
                                          country=country))["results"]
            if results:
                break
        show = next((r for r in results if r.get("kind") == "podcast" or r.get("wrapperType") == "track"), None)
        if not show:
            raise Unavailable("iTunes does not know this podcast")
        episodes = [{"name": (e.get("trackName") or "").strip(), "date": (e.get("releaseDate") or "")[:10],
                     "minutes": round(e["trackTimeMillis"] / 60000) or None if e.get("trackTimeMillis") else None,
                     "link": _https((e.get("trackViewUrl") or "").split("&uo")[0])}
                    for e in results if e.get("wrapperType") == "podcastEpisode"]
        return show, sorted(episodes, key=lambda e: e["date"], reverse=True)[:NEWEST]

    def _channel(self, address: str) -> ET.Element:
        raw = self.get_feed(address)
        # no feed needs a DTD, and entities are how XML is made to blow up; without the zero bytes a UTF-16 one shows too
        if re.search(rb"<!(DOCTYPE|ENTITY)", raw.replace(b"\x00", b""), re.IGNORECASE):
            raise Unavailable("a feed with a DTD is not read")
        try:
            channel = ET.fromstring(raw).find("channel")
        except (ET.ParseError, LookupError, ValueError):
            raise Unavailable("the feed cannot be read") from None
        if channel is None:
            raise Unavailable("not a podcast feed")
        return channel

    def _facts_podcast(self, source: str, key: str) -> dict:
        show, episodes = self._lookup(key)
        cover = show.get("artworkUrl600", "")
        lengths = [e["minutes"] for e in episodes if e["minutes"]]
        facts = {"name": show["collectionName"], "cover": _https(cover.replace("600x600bb", "1400x1400bb")),
                 "by": [show["artistName"]] if show.get("artistName") else [],
                 "genres": _unique(PODCAST_GENRES.get(str(i)) for i in show.get("genreIds", [])),
                 "minutes": round(median(lengths)) if lengths else None,
                 "link": _https((show.get("collectionViewUrl") or "").split("?")[0])}
        channel = self._try(self._channel, show.get("feedUrl") or "")
        if channel is not None:
            facts["about"] = _text(channel.findtext("description"))
            facts["link"] = _link((channel.findtext("link") or "").strip()) or facts["link"]
        return facts

    def _feed(self, key: str) -> list[dict]:
        show, episodes = self._lookup(key)
        if episodes:
            return episodes
        channel = self._channel(show.get("feedUrl") or "")
        home = (channel.findtext("link") or "").strip().rstrip("/")
        out = []
        for item in channel.findall("item"):
            try:
                date = email.utils.parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
            except BROKEN:
                date = ""
            page = (item.findtext("link") or "").strip()
            if page.rstrip("/") == home:      # the programme's own page, not the episode's
                page = ""
            sound = item.find("enclosure")
            out.append({"name": (item.findtext("title") or "").strip(), "date": date,
                        "minutes": _feed_minutes(item.findtext(f"{ITUNES_NS}duration")),
                        "link": _https(page) or _https(sound.get("url") if sound is not None else "")})
        return sorted(out, key=lambda e: e["date"], reverse=True)[:NEWEST]
