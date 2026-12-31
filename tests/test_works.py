"""works.py against small recorded answers; nothing here touches the network."""
from __future__ import annotations

import io
import json
import socket
import urllib.request
from email.message import Message
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest

from council import works
from council.works import Unavailable, Works


def web(*routes):
    """A fake ``get``: the first route whose words are all in the address answers it."""
    asked: list[str] = []

    def get(address: str) -> bytes:
        asked.append(address)
        for words, answer in routes:
            if all(word in address for word in ([words] if isinstance(words, str) else words)):
                if isinstance(answer, Exception):
                    raise answer
                return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        raise Unavailable(f"no route for {address}")

    get.asked = asked
    return get


def claim(value, **more):
    return [{"rank": "normal", "mainsnak": {"datavalue": {"value": value}}, **more}]


def day(date, precision=11):
    return {"time": f"+{date}T00:00:00Z", "precision": precision}


def entity(key, en, tr=None, links=None, said="", **claims):
    labels = {"en": {"value": en}} | ({"tr": {"value": tr}} if tr else {})
    out = {}
    for prop, values in claims.items():
        out[prop] = [c for v in values for c in claim({"id": v} if str(v).startswith("Q") and prop != "P648" else v)]
    return {"id": key, "labels": labels, "claims": out, "sitelinks": links or {},
            "descriptions": {"en": {"value": said}} if said else {}}


def hits(*ids):
    return {"query": {"search": [{"title": i} for i in ids]}}


def ents(*found):
    return {"entities": {e["id"]: e for e in found}}


def named(**names):
    return ents(*(entity(k, v) for k, v in names.items()))


def article(text, picture="", width=1000, height=1500):
    page = {"extract": text} | ({"original": {"source": picture, "width": width, "height": height}} if picture else {})
    return {"query": {"pages": {"1": page}}}


INCEPTION = entity("Q1", "Inception", "Başlangıç", {"enwiki": {"title": "Inception"}, "trwiki": {"title": "Başlangıç"}},
                   "2010 film by Christopher Nolan", P577=[day("2010-07-16"), day("2010-07-08")], P1476=[{"text": "Inception"}],
                   P57=["Q2"], P161=["Q3"], P136=["Q4"],
                   P2047=[{"amount": "+148", "unit": "http://www.wikidata.org/entity/Q7727"}],
                   P345=["tt1375666"])

SHOP = {"response": {"store_items": [
    {"appid": 774361, "type": 0, "release": {"steam_release_date": 1568073600},
     "basic_info": {"developers": [{"name": "Kitchen"}]},
     "platforms": {"steam_deck_compat_category": 3},
     "assets": {"asset_url_format": "steam/apps/774361/${FILENAME}?t=1", "library_capsule_2x": "tall.jpg",
                "library_hero": "wide.jpg"}},
    {"appid": 99, "type": 11}]}}
DETAILS = {"774361": {"success": True, "data": {
    "name": "Blasphemous", "developers": ["Kitchen"], "publishers": ["Team17"], "genres": [{"id": "1"}, {"id": "23"}],
    "platforms": {"windows": True, "mac": True, "linux": True}, "short_description": "Zor <b>bir</b> oyun.", "website": None}}}


# ---------------------------------------------------------------- refs and kinds
@pytest.mark.parametrize("ref", ["", "steam", "steam:", "steam:12a", "steam:1\n", "steam:1/2", "STEAM:1", "tmdb:1", "wd:12",
                                 "ol:OL1", "steam:" + "1" * 21, "https://example.com", None, 5])
def test_wrong_ref_is_refused_before_anything_is_asked(ref):
    get = web()
    found = Works(get)
    for call in (found.episodes, found.achievements, found.feed, lambda r: found.facts("game", r)):
        with pytest.raises(ValueError):
            call(ref)
    assert not get.asked


def test_a_ref_of_another_kind_and_an_unknown_kind_are_refused():
    found = Works(web())
    for call in (lambda: found.facts("film", "steam:1"), lambda: found.episodes("steam:1"), lambda: found.feed("wd:Q1"),
                 lambda: found.achievements("tvmaze:1"), lambda: found.facts("song", "wd:Q1"), lambda: found.search("song", "x")):
        with pytest.raises(ValueError):
            call()
    assert found.search("film", "  ?! ") == []


def test_likeness():
    assert works._likeness("kürk mantolu madonna", "Kurk Mantolu Madonna!") == 100
    assert works._likeness("Hades", "Hades II") >= 50
    assert works._likeness("Severanc", "Severance") >= 40
    assert works._likeness("Inception", "Alien") == 0


# ---------------------------------------------------------------- films
def test_film_search_and_facts():
    get = web(("list=search", hits("Q1")),
              (("wbgetentities", "ids=Q1&"), ents(INCEPTION)),
              (("wbgetentities", "Q2"), named(Q2="Christopher Nolan", Q3="Leonardo DiCaprio", Q4="science fiction action film")),
              (("en.wikipedia", "pithumbsize"), {"query": {"pages": {"1": {"title": "Inception", "thumbnail": {
                  "source": "https://upload.wikimedia.org/a.jpg?x=1"}}}}}),
              ("tr.wikipedia", article("Bir rüya filmi.", "https://upload.wikimedia.org/tr.jpg")),
              ("en.wikipedia", article("A dream film.", "https://upload.wikimedia.org/en.jpg", 200, 300)))
    found = Works(get)
    assert found.search("film", "Inception") == [{"ref": "wd:Q1", "name": "Başlangıç", "year": 2010, "by": "Christopher Nolan",
                                                  "cover": "https://upload.wikimedia.org/a.jpg"}]
    assert len(get.asked) == 3
    facts = found.facts("film", "wd:Q1")
    assert facts == {"name": "Başlangıç", "original": "Inception", "year": 2010, "released": "2010-07-08",
                     "cover": "https://upload.wikimedia.org/tr.jpg", "by": ["Christopher Nolan"],
                     "genres": ["Bilim kurgu", "Aksiyon"], "minutes": 148, "cast": ["Leonardo DiCaprio"],
                     "link": "https://www.imdb.com/title/tt1375666/", "about": "Bir rüya filmi."}


# ---------------------------------------------------------------- series
def show(key, name, year, **more):
    return {"id": key, "name": name, "premiered": f"{year}-01-01", "weight": 50, **more}


def test_series_with_like_names_are_told_apart_by_title_and_year():
    listed = [{"show": show(1, "Doctor Who Confidential", 2005)}, {"show": show(2, "Doctor Who", 2005)},
              {"show": show(3, "Doctor Who", 1963)}, {"show": show(4, "Something Else", 1963)}]
    found = Works(web(("search/shows", listed)))
    assert [h["ref"] for h in found.search("series", "doctor who!")] == ["tvmaze:2", "tvmaze:3", "tvmaze:1"]
    assert [h["ref"] for h in found.search("series", "Doctor Who (1963)")][:2] == ["tvmaze:3", "tvmaze:2"]


def test_series_asked_by_its_turkish_name_goes_through_wikidata():
    dizi = entity("Q9", "Money Heist", "Kağıt Ev", P580=[day("2017-05-02")], P8600=["27436"])
    get = web(("search/shows", []), ("list=search", hits("Q9")), ("wbgetentities", ents(dizi)))
    assert Works(get).search("series", "Kağıt Ev") == [{"ref": "tvmaze:27436", "name": "Kağıt Ev", "year": 2017, "by": "",
                                                        "cover": ""}]
    assert len(get.asked) == 3


def test_series_facts_and_episodes():
    episodes = [{"season": 1, "number": 2, "name": "B", "airdate": "2022-02-25", "runtime": 50},
                {"season": 1, "number": 1, "name": "A", "airdate": "2022-02-18", "runtime": 57},
                {"season": 1, "number": None, "name": "Special"},
                {"season": 2, "number": 1, "name": "C", "airdate": "", "runtime": None}]
    full = show(44933, "Severance", 2022, genres=["Drama", "Science-Fiction", "Mystery"], averageRuntime=49,
                network=None, webChannel={"name": "Apple TV"}, officialSite="https://tv.apple.com/s",
                summary="<p>Mark <b>Scout</b>.</p>", image={"original": "https://static.tvmaze.com/p.jpg"})
    full["_embedded"] = {
        "episodes": episodes, "seasons": [{"number": 1, "episodeOrder": 2}, {"number": 2, "episodeOrder": 10},
                                          {"number": 3, "episodeOrder": None}],
        "crew": [{"type": "Creator", "person": {"name": "Dan Erickson"}}, {"type": "Producer", "person": {"name": "X"}}],
        "cast": [{"person": {"name": n}} for n in ("A", "A", "B", "C", "D", "E")],
        "images": [{"type": "poster"}, {"type": "background",
                                        "resolutions": {"original": {"url": "https://s.tvmaze.com/w.jpg"}}}]}
    found = Works(web(("shows/44933/episodes", episodes), ("shows/44933?", full)))
    facts = found.facts("series", "tvmaze:44933")
    assert facts["seasons"] == "2,10" and facts["by"] == ["Dan Erickson"] and facts["cast"] == ["A", "B", "C", "D"]
    assert facts["genres"] == ["Dram", "Bilim kurgu", "Gizem"] and facts["wide"] == "https://s.tvmaze.com/w.jpg"
    assert facts["about"] == "Mark Scout." and facts["minutes"] == 49 and facts["publisher"] == "Apple TV"
    listed = found.episodes("tvmaze:44933")
    assert [(e["season"], e["number"]) for e in listed] == [(1, 1), (1, 2), (2, 1)]
    assert listed[0] == {"season": 1, "number": 1, "name": "A", "date": "2022-02-18", "minutes": 57}
    assert listed[2]["date"] == "" and listed[2]["minutes"] is None


# ---------------------------------------------------------------- games
def test_game_search_from_steam():
    get = web(("storesearch", {"items": [{"id": 99, "name": "Blasphemous Comic"}, {"id": 774361, "name": "Blasphemous"},
                                         {"id": 5, "name": "Blasphemous Soundtrack"}]}), ("GetItems", SHOP))
    found = Works(get).search("game", "Blasphemous")
    assert found == [{"ref": "steam:774361", "name": "Blasphemous", "year": 2019, "by": "Kitchen",
                      "cover": "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/774361/tall.jpg"}]
    assert len(get.asked) == 2


def test_game_that_steam_does_not_sell():
    zelda = entity("Q5", "The Legend of Zelda: Breath of the Wild", P577=[day("2017-03-03")], P400=["Q6", "Q7"], P136=["Q8"])
    get = web(("storesearch", {"items": []}), ("list=search", hits("Q5")), (("wbgetentities", "ids=Q5&"), ents(zelda)),
              ("wbgetentities", named(Q6="Nintendo Switch", Q7="Wii U", Q8="action-adventure game")))
    found = Works(get)
    hit = found.search("game", "Zelda Breath of the Wild")[0]
    assert (hit["ref"], hit["year"]) == ("wd:Q5", 2017) and len(get.asked) == 3
    facts = found.facts("game", "wd:Q5")
    assert facts["platforms"] == ["Switch"] and facts["genres"] == ["Aksiyon", "Macera"] and facts["released"] == "2017-03-03"


def test_game_facts_join_steam_and_wikidata():
    game = entity("Q5", "Blasphemous", P577=[day("2019-09-10")], P400=["Q6", "Q7", "Q9"], P136=["Q8"], P178=["Q10"],
                  P1733=["774361"])
    get = web(("appdetails", DETAILS), ("GetItems", SHOP), ("list=search", hits("Q5")),
              (("wbgetentities", "ids=Q5&"), ents(game)),
              ("wbgetentities", named(Q6="PlayStation 4", Q7="Xbox One", Q9="iOS", Q8="Metroidvania", Q10="Other")))
    facts = Works(get).facts("game", "steam:774361")
    assert facts["platforms"] == ["PC", "Steam Deck", "PlayStation 4", "Xbox", "Telefon", "Mac"]
    assert facts["genres"] == ["Aksiyon", "Bağımsız", "Platform"] and facts["by"] == ["Kitchen"]
    assert facts["publisher"] == "Team17"
    assert facts["released"] == "2019-09-10" and facts["wide"].endswith("/wide.jpg") and facts["about"] == "Zor bir oyun."
    assert facts["link"] == "https://store.steampowered.com/app/774361/"


def test_game_facts_stand_when_wikidata_is_down_and_fail_when_steam_is():
    steam = (("appdetails", DETAILS), ("GetItems", SHOP))
    assert Works(web(*steam)).facts("game", "steam:774361")["name"] == "Blasphemous"
    with pytest.raises(Unavailable):
        Works(web(("appdetails", {"774361": {"success": False}}))).facts("game", "steam:774361")


def page(data) -> bytes:
    inner = json.dumps({"renderContext": {"queryData": json.dumps({"queries": data})}}).replace("<", "\\u003c")
    return f'<html><script>var a = "<h3>";</script><script type="application/json" id="valve-ssr-data">{inner}</script>'.encode()


def query(key, data):
    return {"queryKey": ["achievements", 1, key], "state": {"data": data}}


def test_achievements_most_common_first():
    rows = [{"internal_key": 1, "name": "Rare", "description": "Hard.", "icon_achieved": "ab12.jpg"},
            {"internal_key": 2, "name": "Common", "description": "", "icon_achieved": "../x"},
            {"internal_key": 3, "name": "Unknown", "icon_achieved": "cd.jpg"}]
    body = page([query("schema_v2", {"groups": [{"achievements": rows}]}),
                 query("globalpercentages", {"percentages": {"1": 2.7999999, "2": 93.4000015}})])
    get = web(("steamcommunity.com/stats/1/achievements/?l=turkish", body))
    found = Works(get).achievements("steam:1")
    assert [(a["name"], a["share"]) for a in found] == [("Common", 93.4), ("Rare", 2.8), ("Unknown", None)]
    assert found[0]["icon"] == "" and found[1]["icon"] == works.ICONS + "1/ab12.jpg"


@pytest.mark.parametrize("body", [b"<html><body>No achievements here</body></html>", b"", page([])])
def test_a_page_without_achievements(body):
    assert Works(web(("steamcommunity", body))).achievements("steam:1") == []


def test_a_broken_achievement_page():
    with pytest.raises(Unavailable):
        Works(web(("steamcommunity", b'<script id="valve-ssr-data">{"renderContext": </script>'))).achievements("steam:1")


# ---------------------------------------------------------------- books
RECORD = {"key": "/works/OL2W", "title": "Ostatnie życzenie", "author_name": ["Andrzej Sapkowski"], "first_publish_year": 2001,
          "edition_count": 40, "number_of_pages_median": 320, "subject": ["Fiction, fantasy, general", "Short stories"],
          "cover_i": 7, "editions": {"docs": [{"title": "The Last Wish"}]}}
WIEDZMIN = entity("Q20", "The Last Wish", "Son Dilek", said="1993 book by Andrzej Sapkowski", P577=[day("1993-01-01", 9)],
                  P50=["Q21"], P1476=[{"text": "Ostatnie życzenie"}])
EDITIONS = {"entries": [
    {"title": "The last wish", "languages": [{"key": "/languages/eng"}], "number_of_pages": 288},
    {"title": "Son Dilek", "languages": [{"key": "/languages/tur"}], "number_of_pages": 339, "isbn_13": ["9786052990186"],
     "publishers": ["Pegasus"]}]}


def test_book_search_takes_the_first_year_from_wikidata():
    get = web(("search.json", {"docs": [RECORD]}), ("list=search", hits("Q20")), ("wbgetentities", ents(WIEDZMIN)))
    assert Works(get).search("book", "The Last Wish") == [
        {"ref": "ol:OL2W", "name": "The Last Wish", "year": 1993, "by": "Andrzej Sapkowski",
         "cover": "https://covers.openlibrary.org/b/id/7-M.jpg"}]
    assert len(get.asked) == 3


def book_web(*first):
    return web(*first, ("search.json", {"docs": [RECORD]}), ("editions.json", EDITIONS),
               ("works/OL2W.json", {"description": {"value": "A witcher."}}), ("list=search", hits("Q20")),
               (("wbgetentities", "ids=Q20&"), ents(WIEDZMIN)), ("wbgetentities", named(Q21="Andrzej Sapkowski")),
               (("itunes", "country=US", "Last+Wish"), {"results": [
                   {"trackName": "The Last Wish", "artistName": "Andrzej Sapkowski",
                    "artworkUrl100": "https://is1-ssl.mzstatic.com/a/100x100bb.jpg"}]}), ("itunes", {"results": []}))


def test_book_facts():
    facts = Works(book_web()).facts("book", "ol:OL2W")
    assert facts == {"name": "Son Dilek", "original": "Ostatnie życzenie", "year": 1993, "by": ["Andrzej Sapkowski"],
                     "pages": 339, "isbn": "9786052990186", "publisher": "Pegasus", "genres": ["Fantastik", "Öykü"],
                     "about": "A witcher.", "link": "https://openlibrary.org/works/OL2W",
                     "cover": "https://is1-ssl.mzstatic.com/a/900x900bb.jpg"}


def test_book_year_is_left_out_while_wikidata_cannot_be_asked():
    facts = Works(book_web(("wikidata", Unavailable("429")))).facts("book", "ol:OL2W")
    assert "year" not in facts and facts["pages"] == 339


# ---------------------------------------------------------------- podcasts
FEED = """<?xml version="1.0"?><rss xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel>
<link>https://show.example.org</link><description>About &lt;b&gt;us&lt;/b&gt;</description>
<item><title>Old</title><pubDate>Mon, 01 Jun 2026 10:00:00 GMT</pubDate><itunes:duration>01:02:00</itunes:duration>
<link>https://show.example.org/</link><enclosure url="https://cdn.example.org/old.mp3"/></item>
<item><title>New</title><pubDate>Tue, 02 Jun 2026 10:00:00 GMT</pubDate><itunes:duration>1800</itunes:duration>
<link>https://show.example.org/new</link></item></channel></rss>""".encode()
SHOW = {"wrapperType": "track", "kind": "podcast", "collectionName": "Entellik", "artistName": "Podbee",
        "feedUrl": "https://feeds.example.org/rss", "genreIds": ["1324", "26"],
        "artworkUrl600": "https://is1-ssl.mzstatic.com/x/600x600bb.jpg",
        "collectionViewUrl": "https://podcasts.apple.com/tr/podcast/x/id5?uo=4"}


def told(number):
    return {"wrapperType": "podcastEpisode", "trackName": f"E{number}", "releaseDate": f"2026-06-{number:02}T10:00:00Z",
            "trackTimeMillis": number * 60000, "trackViewUrl": f"https://podcasts.apple.com/e?i={number}&uo=4"}


def test_podcast_search_facts_and_feed():
    get = web(("itunes.apple.com/search", {"results": [{"collectionId": 5, "collectionName": "Entellik", "artistName": "Podbee",
                                                        "artworkUrl600": SHOW["artworkUrl600"]}]}),
              ("lookup", {"results": [SHOW] + [told(n) for n in range(1, 26)]}), ("feeds.example.org", FEED))
    found = Works(get)
    assert found.search("podcast", "Entellik") == [{"ref": "itunes:5", "name": "Entellik", "year": None, "by": "Podbee",
                                                    "cover": SHOW["artworkUrl600"]}]
    facts = found.facts("podcast", "itunes:5")
    assert facts["cover"].endswith("/1400x1400bb.jpg") and facts["genres"] == ["Kültür"]
    assert facts["about"] == "About us" and facts["link"] == "https://show.example.org" and facts["minutes"] == 16
    listed = found.feed("itunes:5")
    assert len(listed) == 20 and listed[0] == {"name": "E25", "date": "2026-06-25", "minutes": 25,
                                               "link": "https://podcasts.apple.com/e?i=25"}


def test_the_feed_stands_in_when_itunes_lists_no_episodes():
    found = Works(web(("lookup", {"results": [SHOW]}), ("feeds.example.org", FEED)))
    assert found.feed("itunes:5") == [
        {"name": "New", "date": "2026-06-02", "minutes": 30, "link": "https://show.example.org/new"},
        {"name": "Old", "date": "2026-06-01", "minutes": 62, "link": "https://cdn.example.org/old.mp3"}]


@pytest.mark.parametrize("body", [
    b'<?xml version="1.0"?><!DOCTYPE rss [<!ENTITY a "aaaa">]><rss><channel><title>&a;</title></channel></rss>',
    b"<!doctype rss><rss><channel/></rss>",
    '<?xml version="1.0" encoding="utf-16"?><!DOCTYPE rss [<!ENTITY a "a">]><rss><channel/></rss>'.encode("utf-16"),
    b" " * 6000 + b'<!DOCTYPE rss [<!ENTITY a "a">]><rss><channel/></rss>',
    b"<rss><channel>", b"<rss/>", b'<?xml version="1.0" encoding="nope"?><rss/>'])
def test_a_bad_feed_is_not_read(body):
    found = Works(web(("lookup", {"results": [SHOW]}), ("feeds.example.org", body)))
    with pytest.raises(Unavailable):
        found.feed("itunes:5")
    assert "about" not in found.facts("podcast", "itunes:5")


# ---------------------------------------------------------------- broken answers
@pytest.mark.parametrize("body", [b"not json", b"\xff\xfe", b"[1", b"{}", b"[1, 2]", b"null", b"[" * 100000])
def test_broken_answers(body):
    found = Works(web(("", body)))
    for call in (lambda: found.search("film", "x"), lambda: found.search("book", "x"), lambda: found.search("podcast", "x"),
                 lambda: found.facts("series", "tvmaze:1"), lambda: found.facts("game", "steam:1"),
                 lambda: found.facts("podcast", "itunes:1"), lambda: found.feed("itunes:1"),
                 lambda: found.facts("film", "wd:Q1")):
        with pytest.raises(Unavailable):
            call()


def test_a_busy_source_is_asked_once_more_after_the_wait_it_names(monkeypatch):
    waited, answers = [], []
    monkeypatch.setattr(works.time, "sleep", waited.append)

    def get(address):
        answers.append(address)
        if len(answers) == 1:
            busy = Unavailable("429")
            busy.wait = 3
            raise busy
        return b"[]"

    assert Works(get).episodes("tvmaze:1") == [] and waited == [3] and len(answers) == 2


# ---------------------------------------------------------------- the network's guard
class Answer(io.BytesIO):
    pass


class Opener:
    def __init__(self, result):
        self.result = result

    def open(self, request, timeout):
        assert request.get_header("User-agent") == works.UA and timeout == 10
        if isinstance(self.result, Exception):
            raise self.result
        return Answer(self.result)


@pytest.mark.parametrize("address", [
    "http://itunes.apple.com/search", "https://example.com/", "https://itunes.apple.com.evil.example/", "ftp://itunes.apple.com/",
    "https://itunes.apple.com:8443/", "https://user@itunes.apple.com/", "https://evil.example@example.com/", "https://[::1/",
    "file:///etc/passwd"])
def test_fetch_refuses_other_hosts(address, monkeypatch):
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a: pytest.fail("asked"))
    with pytest.raises(Unavailable):
        works.fetch(address)


@pytest.mark.parametrize("fetching, start, target", [
    (works.HOSTS, "https://itunes.apple.com/a", "https://example.com/b"),
    (works.HOSTS, "https://itunes.apple.com/a", "http://itunes.apple.com/b"),
    (None, "https://feeds.example.org/a", "https://127.0.0.1/b"),
    (None, "https://feeds.example.org/a", "http://feeds.example.org/b")])
def test_a_redirect_is_held_to_the_same_rule(fetching, start, target):
    with pytest.raises(Unavailable):
        works._Guard(fetching).redirect_request(urllib.request.Request(start), None, 302, "Found", Message(), target)


def test_an_allowed_redirect_is_followed():
    request = urllib.request.Request("https://steamcommunity.com/stats/1/achievements/")
    again = works._Guard(works.HOSTS).redirect_request(request, None, 302, "Found", Message(),
                                                       "https://steamcommunity.com/achievements/1")
    assert again.full_url.endswith("/achievements/1")


def test_size_limit_errors_and_retry_after(monkeypatch):
    monkeypatch.setattr(works, "MAX_BYTES", 10)
    address = "https://itunes.apple.com/x"
    assert works._download(address, Opener(b"0123456789")) == b"0123456789"
    with pytest.raises(Unavailable, match="too large"):
        works._download(address, Opener(b"0123456789a"))
    with pytest.raises(Unavailable):
        works._download(address, Opener(TimeoutError()))
    headers = Message()
    headers["Retry-After"] = "7"
    with pytest.raises(Unavailable) as busy:
        works._download(address, Opener(HTTPError(address, 429, "Too many", headers, None)))
    assert busy.value.wait == 7


@pytest.mark.parametrize("address", [
    "https://localhost/rss", "https://127.0.0.1/rss", "https://[::1]/rss", "https://2130706433/rss", "https://127.1/rss",
    "https://0x7f.0.0.0x1/rss", "https://printer.local/rss", "https://db.internal/rss", "https://intranet/rss",
    "http://feeds.example.org/rss", "https://93.184.216.34/rss"])
def test_a_feed_address_that_is_not_a_public_name(address, monkeypatch):
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a: pytest.fail("asked"))
    with pytest.raises(Unavailable):
        works.fetch_feed(address)


@pytest.mark.parametrize("ips", [["10.0.0.5"], ["127.0.0.1"], ["169.254.169.254"], ["100.64.0.1"],
                                 ["93.184.216.34", "192.168.1.1"],
                                 ["::1"], ["fd00::1"], ["::ffff:10.0.0.1"], ["64:ff9b::a00:1"], ["224.0.0.1"], []])
def test_a_name_that_resolves_to_a_private_address(ips, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", (ip, 443)) for ip in ips])
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: pytest.fail("connected"))
    with pytest.raises(Unavailable):
        works.fetch_feed("https://feeds.example.org/rss")


def test_the_checked_address_is_the_one_connected_to(monkeypatch):
    reached = []
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", ("93.184.216.34", 443))])

    def connect(address, timeout):
        reached.append(address)
        raise ConnectionRefusedError

    monkeypatch.setattr(socket, "create_connection", connect)
    with pytest.raises(Unavailable):
        works.fetch_feed("https://feeds.example.org/rss")
    assert reached == [("93.184.216.34", 443)]


def test_the_feed_of_a_real_instance_takes_the_careful_path():
    assert Works().get is works.fetch and Works().get_feed is Works(works.fetch_calmly).get_feed is works.fetch_feed
    get = web()
    assert Works(get).get_feed is get


def test_hosts_are_the_sources_and_nothing_else():
    assert {urlsplit(a).hostname for a in (works.WD, works.OL, works.TVMAZE, works.STORE, works.ITUNES)} <= works.HOSTS
    assert parse_qs(urlsplit(works._address(works.WD, srsearch="a&b=c")).query) == {"srsearch": ["a&b=c"]}
