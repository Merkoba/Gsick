import os
import sys
import tempfile
from pathlib import Path

os.environ["GSICK_DATA"] = tempfile.mkdtemp(prefix="gsick-test-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import app as gsick
import core
import seed


@pytest.fixture(autouse=True)
def clean():
    db = core.connect()

    for table in ("posts", "rate", "bans", "videos"):
        db.execute(f"DELETE FROM {table}")

    db.close()


def client(ip="203.0.113.7"):
    c = gsick.app.test_client()
    c.environ_base["REMOTE_ADDR"] = ip
    return c


def leave(c, channel, body, **kw):
    return c.post("/-/post", json={"channel": channel, "body": body}, **kw)


def test_one_mark_per_person_per_channel():
    a, b = client("203.0.113.1"), client("203.0.113.2")
    first = leave(a, "music", "hello").get_json()
    assert first["replaced"] is False
    assert first["count"] == 1
    again = leave(a, "music", "hello again").get_json()
    assert again["replaced"] is True
    assert again["count"] == 1
    assert again["post"]["id"] == first["post"]["id"]
    assert leave(b, "music", "hi").get_json()["count"] == 2
    assert leave(a, "other", "elsewhere").get_json()["count"] == 1
    seen = a.get("/-/posts/music").get_json()
    assert [p["body"] for p in seen["posts"]] == ["hi", "hello again"]
    assert [p["mine"] for p in seen["posts"]] == [False, True]


def test_names_are_stable_and_addresses_are_not_stored():
    a = client("203.0.113.1")
    n1 = leave(a, "one", "x").get_json()["post"]["name"]
    n2 = leave(a, "two", "x").get_json()["post"]["name"]
    assert n1 == n2
    assert len(n1) == 6
    assert n1.isalpha()
    assert n1[0].isupper()
    assert leave(client("203.0.113.2"), "one", "x").get_json()["post"]["name"] != n1
    raw = Path(core.DB_PATH).read_bytes()
    assert b"203.0.113.1" not in raw


def test_ipv6_is_grouped_by_slash_64():
    a = core.identify("2001:db8:1:2::1")
    assert a == core.identify("2001:db8:1:2:ffff::9")
    assert a != core.identify("2001:db8:1:3::1")
    assert core.identify("::ffff:203.0.113.1") == core.identify("203.0.113.1")
    assert core.identify("not an ip") is None


def test_text_is_escaped_and_cleaned():
    c = client()
    evil = '<script>alert(1)</script> <img src=x onerror=alert(1)> "quoted"'
    assert leave(c, "xss", evil).status_code == 200
    html = c.get("/xss").get_data(as_text=True)
    assert "<script>alert" not in html
    assert "<img" not in html
    assert "&lt;script&gt;" in html
    assert core.clean_text("a‮b\x00c​\nd\t e") == "abc d e"
    assert core.clean_text("7" + "́" * 40) == "7́́"
    assert core.clean_text("\ud800ok") == "ok"
    assert leave(c, "xss", " \n​ ").get_json()["error"] == "empty"
    assert leave(c, "xss", "x" * (core.MAX_POST + 1)).get_json()["error"] == "toobig"
    assert leave(c, "xss", "x" * core.MAX_POST).status_code == 200


def test_channel_names():
    assert core.slug("Hello, World!") == "helloworld"
    assert core.slug("../../etc/passwd") == "etcpasswd"
    assert core.slug("ñandú") == "ñandú"
    assert len(core.slug("a" * 100)) == core.MAX_CHANNEL
    c = client()
    assert c.get("/Hello!").headers["Location"].endswith("/hello")
    assert c.get("/!!!").headers["Location"].endswith("/")
    assert c.get("/a/b").status_code == 404
    assert leave(c, "!!!", "x").status_code == 400
    assert leave(c, "Mixed Case", "x").status_code == 200
    assert c.get("/-/posts/mixedcase").get_json()["count"] == 1


def test_bad_requests_are_refused():
    c = client()
    assert c.post("/-/post", data={"channel": "a", "body": "b"}).status_code == 403
    assert c.post("/-/post", data="{}", content_type="text/plain").status_code == 403
    assert leave(c, "a", "b", headers={"Origin": "https://evil.example"}).status_code == 403
    assert leave(c, "a", "b", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert leave(c, "a", "b", headers={"Origin": "http://localhost", "Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert c.post("/-/post", json=["a", "b"]).status_code == 400
    assert c.post("/-/post", json={"channel": 1, "body": "b"}).status_code == 400
    assert c.post("/-/post", json={"channel": "a", "body": {"x": 1}}).status_code == 400
    assert c.post("/-/post", data="{not json", content_type="application/json").status_code == 400
    assert leave(c, "a", "x" * 20000).status_code == 413
    assert c.get("/-/post").status_code == 405
    assert c.get("/-/nope").get_json() == {"error": "bad"}


def test_rate_limit():
    c = client()

    for i in range(core.RATE_LIMIT):
        assert leave(c, f"room{i}", "x").status_code == 200

    r = leave(c, "onemore", "x")
    assert r.status_code == 429
    assert r.get_json()["error"] == "toomuch"
    assert leave(client("203.0.113.99"), "onemore", "x").status_code == 200


def test_marks_fade():
    c = client()
    leave(c, "old", "soon gone")
    db = core.connect()
    db.execute("UPDATE posts SET ts = ts - ?", (core.TTL_MS + 1000,))
    assert c.get("/-/posts/old").get_json() == {"posts": [], "count": 0}
    assert "soon gone" not in c.get("/old").get_data(as_text=True)
    assert leave(c, "old", "new").get_json()["replaced"] is False
    db.execute("UPDATE posts SET ts = ts - ?", (core.TTL_MS + 1000,))
    assert core.purge(db) == 1
    assert db.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0
    db.close()


def test_ban():
    c = client()
    post_id = leave(c, "a", "x").get_json()["post"]["id"]
    db = core.connect()
    author = db.execute("SELECT author FROM posts WHERE id = ?", (post_id,)).fetchone()[0]
    db.execute("INSERT INTO bans (author) VALUES (?)", (author,))
    db.close()
    r = leave(c, "b", "y")
    assert r.status_code == 403
    assert r.get_json()["error"] == "banned"
    assert c.get("/a").status_code == 200


def test_front_page_is_the_gsick_channel():
    c = client()
    assert leave(c, "gsick", "hello from the door").status_code == 200
    page = c.get("/").get_data(as_text=True)
    assert "hello from the door" in page
    assert 'data-channel="gsick"' in page
    assert c.get("/gsick").headers["Location"].endswith("/")
    assert c.get("/GSICK!").headers["Location"].endswith("/")


def test_drift_and_headers():
    c = client()
    target = c.get("/-/drift").headers["Location"].rsplit("/", 1)[1]
    assert target in core.WORDS
    leave(c, "here", "x")
    leave(c, "there", "x")
    assert c.get("/-/drift?from=here").headers["Location"].endswith("/there")
    r = c.get("/")
    assert r.status_code == 200
    assert "script-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Cache-Control"] == "no-store"
    assert "Set-Cookie" not in r.headers
    assert c.get("/robots.txt").get_data(as_text=True).startswith("User-agent")
    assert c.get("/-/static/app.js").status_code == 200


def test_slug_is_its_own_slug():
    # Dropping the hyphen lets the two Korean letters combine into one syllable.
    for raw in ["ᄀ-ᅡ", "Hello, World!", "İstanbul", "Straße", "x" * 300]:
        once = core.slug(raw)
        assert core.slug(once) == once

    assert leave(client(), "ᄀ-ᅡ", "hi").status_code == 200
    assert client().get("/" + core.slug("ᄀ-ᅡ")).status_code == 200


def test_secret_key_cut_short_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA_DIR", tmp_path)
    monkeypatch.setattr(core, "SECRET_PATH", tmp_path / "secret.key")
    monkeypatch.setattr(core.time, "sleep", lambda _s: None)
    (tmp_path / "secret.key").write_bytes(b"")

    with pytest.raises(RuntimeError):
        core._secret()

    (tmp_path / "secret.key").unlink()
    assert len(core._secret()) == 32
    assert core._secret() == core._secret()


def test_video_ids():
    vid = "dQw4w9WgXcQ"
    assert core.video_id(f"https://www.youtube.com/watch?v={vid}&t=42") == vid
    assert core.video_id(f"https://youtu.be/{vid}?si=abc") == vid
    assert core.video_id(f"http://m.youtube.com/shorts/{vid}") == vid
    assert core.video_id(f"https://music.youtube.com/watch?v={vid}") == vid
    assert core.video_id(f"https://www.youtube-nocookie.com/embed/{vid}") == vid
    assert core.video_id(f"https://youtube.com.evil.example/watch?v={vid}") == ""
    assert core.video_id("https://www.youtube.com/watch?v=tooshort") == ""
    assert core.video_id("https://www.youtube.com/@somebody") == ""
    assert core.video_id("https://[bad") == ""
    body = f"look (https://youtu.be/{vid}). again https://youtube.com/watch?v={vid} and https://example.com/"
    assert core.video_ids(body) == [vid]
    many = " ".join(f"https://youtu.be/{i:011d}" for i in range(9))
    assert len(core.video_ids(many)) == core.MAX_VIDEOS


def test_video_links_get_titles(monkeypatch):
    asked = []
    titles = {"dQw4w9WgXcQ": "A <b>song</b>", "aaaaaaaaaaa": None}

    def fake(video):
        asked.append(video)
        return titles[video]

    monkeypatch.setattr(core, "fetch_title", fake)
    a, b = client("203.0.113.1"), client("203.0.113.2")
    made = leave(a, "tunes", "this https://youtu.be/dQw4w9WgXcQ not https://youtu.be/aaaaaaaaaaa").get_json()
    assert made["post"]["videos"] == {"dQw4w9WgXcQ": "A <b>song</b>"}
    assert asked == ["dQw4w9WgXcQ", "aaaaaaaaaaa"]
    assert a.get("/-/posts/tunes").get_json()["posts"][0]["videos"] == {"dQw4w9WgXcQ": "A <b>song</b>"}

    # The title reaches the page as data for the script, and never as markup.
    html = a.get("/tunes").get_data(as_text=True)
    assert "data-videos=" in html
    assert "<b>song</b>" not in html

    # A video already known is not asked about again.
    asked.clear()
    assert leave(b, "tunes", "https://www.youtube.com/watch?v=dQw4w9WgXcQ").get_json()["post"]["videos"]
    assert asked == []
    assert leave(b, "plain", "no links here").get_json()["post"]["videos"] == {}
    assert "frame-src https://www.youtube-nocookie.com" in a.get("/").headers["Content-Security-Policy"]

    # Titles fade along with everything else.
    db = core.connect()
    db.execute("UPDATE videos SET ts = ts - ?", (core.TTL_MS + 1000,))
    core.purge(db)
    assert db.execute("SELECT COUNT(*) FROM videos").fetchone()[0] == 0
    db.close()


def test_video_lookups_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(core, "YOUTUBE", False)
    monkeypatch.setattr(core, "fetch_title", lambda _video: pytest.fail("asked YouTube"))
    c = client()
    assert leave(c, "tunes", "https://youtu.be/dQw4w9WgXcQ").get_json()["post"]["videos"] == {}
    assert c.get("/-/posts/tunes").get_json()["posts"][0]["videos"] == {}


def test_seed_fills_the_site_and_can_be_repeated():
    db = core.connect()
    marks, channels = seed.seed(db)
    assert marks == sum(len(bodies) for bodies in seed.MARKS.values())
    assert channels == len(seed.MARKS)
    assert seed.seed(db) == (marks, channels)
    assert db.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == marks
    db.close()
    data = client().get("/-/posts/soup").get_json()
    assert data["count"] == len(seed.MARKS["soup"])
    assert not any(p["mine"] for p in data["posts"])


def test_seed_never_leaves_a_lone_word():
    # A bare word in the box travels instead of posting, so no visitor could leave one.
    assert seed.lone("soft")
    assert not seed.lone("soft.")
    assert not seed.lone("two words")
    assert not any(seed.lone(core.clean_text(body)) for bodies in seed.MARKS.values() for body in bodies)
