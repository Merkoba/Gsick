"""Storage, identity and text rules. Shared by the web app and the admin script."""

import functools
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import time
import unicodedata
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple
from urllib.parse import parse_qs, urlencode, urlsplit

BASE = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("GSICK_DATA") or BASE / "instance")
DB_PATH = DATA_DIR / "gsick.db"
SECRET_PATH = DATA_DIR / "secret.key"
MAX_POST = 500  # characters in a mark
MAX_CHANNEL = 25  # characters in a channel name
TTL_MS = 30 * 24 * 3600 * 1000  # marks fade after 30 days
RATE_LIMIT = 10  # marks per address...
RATE_WINDOW_MS = 10 * 60 * 1000  # ...per ten minutes
PAGE = 200  # newest marks shown per channel
YOUTUBE = os.environ.get("GSICK_YOUTUBE", "1") != "0"  # look up the titles of YouTube links
MAX_VIDEOS = 3  # YouTube links per mark that get a title
MAX_TITLE = 120  # characters kept of a video's title
VIDEO_TIMEOUT = 2.5  # seconds to wait for YouTube before giving up on a title

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT    NOT NULL,
    author  TEXT    NOT NULL,
    name    TEXT    NOT NULL,
    hue     INTEGER NOT NULL,
    body    TEXT    NOT NULL,
    ts      INTEGER NOT NULL,
    UNIQUE (channel, author)
);
CREATE INDEX IF NOT EXISTS posts_channel_ts ON posts (channel, ts);
CREATE INDEX IF NOT EXISTS posts_ts ON posts (ts);
CREATE INDEX IF NOT EXISTS posts_author ON posts (author);
CREATE TABLE IF NOT EXISTS rate (author TEXT NOT NULL, ts INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS rate_author_ts ON rate (author, ts);
CREATE TABLE IF NOT EXISTS bans (author TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS videos (id TEXT PRIMARY KEY, title TEXT NOT NULL, ts INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS videos_ts ON videos (ts);
"""

# Where "drift" lands when there is nowhere else to go.
WORDS = (
    "amber anchor atlas aurora bloom cinder cobalt comet coral dusk echo ember "
    "fable fathom fern flint frost garden ghost glacier harbor hollow honey iris "
    "ivory juniper lantern lichen lumen marrow meadow mirror monsoon moss nectar "
    "night oasis orbit orchid pebble prism quartz quiet rain raven river salt "
    "shadow signal silver smoke solstice static thunder tide timber velvet violet "
    "wander willow winter zenith"
).split()

_CONSONANTS = "bcdfghjklmnprstvwz"
_VOWELS = "aeiou"
_UNFORTUNATE = ("nig", "fag", "fuc", "fuk", "cum", "rape", "pedo", "nazi", "kike", "homo", "tit", "dic", "dik", "coc", "kok")


def now_ms() -> int:
    return int(time.time() * 1000)


# ---------------------------------------------------------------- identity

class Identity(NamedTuple):
    key: str  # keyed hash of the address; the address itself is never stored
    name: str
    hue: int


def _secret() -> bytes:
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)

    try:
        fd = os.open(SECRET_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        # Another worker may have created the file and not written it yet.
        for _ in range(50):
            key = SECRET_PATH.read_bytes()

            if len(key) >= 32:
                return key

            time.sleep(0.02)

        raise RuntimeError(f"{SECRET_PATH} is empty or cut short; delete it to make a new key") from None

    with os.fdopen(fd, "wb") as f:
        key = secrets.token_bytes(32)
        f.write(key)

    return key


@functools.cache
def secret() -> bytes:
    """The key that addresses are hashed with, read from disk once per process."""
    return _secret()


def make_name(seed: bytes) -> str:
    """A pronounceable word such as Cajewo, fully determined by the seed."""
    counter = 0

    while True:
        b = hashlib.sha256(seed + bytes([counter])).digest()

        word = "".join(
            _CONSONANTS[b[2 * i] % len(_CONSONANTS)] + _VOWELS[b[2 * i + 1] % len(_VOWELS)]
            for i in range(3)
        )

        if not any(bad in word for bad in _UNFORTUNATE) or counter == 255:
            return word.capitalize()

        counter += 1


def identify(raw_ip: str):
    """Turn a client address into an Identity, or None if it is not an address."""

    try:
        ip = ipaddress.ip_address((raw_ip or "").split("%")[0].strip())
    except ValueError:
        return None

    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped

    if ip.version == 6:
        # One household gets a whole /64, so that is the unit of "a person".
        canon = "6:" + format(int(ip) >> 64, "x")
    else:
        canon = "4:" + str(ip)

    digest = hmac.new(secret(), canon.encode(), hashlib.sha256).digest()

    return Identity(
        key=digest[:16].hex(),
        name=make_name(digest[16:24]),
        hue=int.from_bytes(digest[24:26], "big") % 360,
    )


# -------------------------------------------------------------------- text

def slug(raw: str) -> str:
    """Channel names are just letters and digits: 'Hello, World!' -> 'helloworld'."""
    s = raw[:200]

    # Repeat until nothing changes: dropping a character can let its neighbours
    # combine, and a name that is not its own slug would never stop redirecting.
    for _ in range(5):
        prev = s
        s = unicodedata.normalize("NFKC", s).casefold()
        s = "".join(ch for ch in s if ch.isalnum())[:MAX_CHANNEL]

        if s == prev:
            break

    return s


def clean_text(raw: str) -> str:
    """One line of plain text: no control or invisible characters, no stacked marks."""
    out = []
    marks = 0

    for ch in unicodedata.normalize("NFC", raw):
        cat = unicodedata.category(ch)

        if ch.isspace() or cat[0] == "Z":
            out.append(" ")
            marks = 0
            continue

        if cat in ("Cc", "Cs", "Co") or (cat == "Cf" and ch != "‍"):
            continue

        if cat in ("Mn", "Me"):
            marks += 1

            if marks > 2:
                continue
        else:
            marks = 0

        out.append(ch)

    return " ".join("".join(out).split())


def channel_hue(channel: str) -> int:
    return int(hashlib.sha256(channel.encode()).hexdigest()[:4], 16) % 360


def channel_sig(channel: str) -> str:
    return hashlib.sha256(channel.encode()).hexdigest()[4:10].upper()


# ------------------------------------------------------------------ videos

URL_RE = re.compile(r"""https?://[^\s<>"'`]+""", re.IGNORECASE)
VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
VIDEO_PATH_RE = re.compile(r"/(?:shorts|embed|live|v)/([^/]+)")
YOUTUBE_HOSTS = ("youtube.com", "youtube-nocookie.com")


def video_id(url: str) -> str:
    """The YouTube video an address points at, or '' if it is not one. app.js has a twin."""

    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return ""

    host = re.sub(r"^(www|m|music)\.", "", host)
    found = ""

    if host == "youtu.be":
        found = parts.path[1:].split("/")[0]
    elif host in YOUTUBE_HOSTS and parts.path == "/watch":
        found = (parse_qs(parts.query).get("v") or [""])[0]
    elif host in YOUTUBE_HOSTS:
        match = VIDEO_PATH_RE.match(parts.path)
        found = match.group(1) if match else ""

    return found if VIDEO_ID_RE.fullmatch(found) else ""


def video_ids(body: str) -> list:
    """The distinct YouTube videos linked in a mark, in order, up to MAX_VIDEOS."""
    ids = []

    for raw in URL_RE.findall(body):
        # Trailing punctuation usually belongs to the sentence, not the address.
        found = video_id(raw.rstrip(".,;:!?)]}"))

        if found and found not in ids:
            ids.append(found)

    return ids[:MAX_VIDEOS]


def fetch_title(video: str):
    """Ask YouTube's oEmbed endpoint (no key needed) for a video's title. None if it has none to give."""
    query = urlencode({"url": f"https://www.youtube.com/watch?v={video}", "format": "json"})

    try:
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?{query}", timeout=VIDEO_TIMEOUT) as resp:
            data = json.loads(resp.read(65536))
    except (OSError, ValueError, http.client.HTTPException):
        # Missing, private and not-embeddable videos all end up here, and stay plain links.
        return None

    title = data.get("title") if isinstance(data, dict) else None

    if not isinstance(title, str):
        return None

    return clean_text(title)[:MAX_TITLE].strip() or None


def video_titles(db, ids) -> dict:
    """The titles already known for these video ids, as {id: title}."""
    ids = list(dict.fromkeys(ids))

    if not ids or not YOUTUBE:
        return {}

    marks = ",".join("?" * len(ids))
    rows = db.execute(f"SELECT id, title FROM videos WHERE id IN ({marks})", ids).fetchall()
    return {r["id"]: r["title"] for r in rows}


def learn_videos(db, body: str) -> dict:
    """Look up the titles of the videos linked in a new mark. Returns {id: title}.

    Titles are kept so a video is only asked about once, and each use renews the
    row, so a title always outlives the marks that link to it. This talks to
    YouTube, so it must not be called inside a transaction.
    """
    ids = video_ids(body) if YOUTUBE else []

    if not ids:
        return {}

    titles = video_titles(db, ids)

    for video in ids:
        if video not in titles:
            title = fetch_title(video)

            if title:
                titles[video] = title

    t = now_ms()

    with write(db):
        for video, title in titles.items():
            db.execute(
                "INSERT INTO videos (id, title, ts) VALUES (?, ?, ?) "
                "ON CONFLICT (id) DO UPDATE SET ts = excluded.ts",
                (video, title, t),
            )

    return titles


# ---------------------------------------------------------------- database

def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA busy_timeout = 10000")
    return db


def init_db() -> None:
    # Several workers start at once, and switching a new database to WAL does
    # not wait for the lock the way ordinary statements do. So retry.
    for attempt in range(50):
        db = connect()

        try:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(SCHEMA)
            return
        except sqlite3.OperationalError as err:
            if "locked" not in str(err) or attempt == 49:
                raise

            time.sleep(0.1)
        finally:
            db.close()


@contextmanager
def write(db):
    db.execute("BEGIN IMMEDIATE")

    try:
        yield db
    except BaseException:
        # Some errors have already rolled the transaction back.
        if db.in_transaction:
            db.execute("ROLLBACK")

        raise
    else:
        db.execute("COMMIT")


def _public(row, me_key: str, titles: dict) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "hue": row["hue"],
        "body": row["body"],
        "mine": row["author"] == me_key,
        # Titles of the YouTube links in the body, for the ones that have a known title.
        "videos": {v: titles[v] for v in video_ids(row["body"]) if v in titles} if titles else {},
    }


def fetch_posts(db, channel: str, me_key: str):
    alive = now_ms() - TTL_MS

    rows = db.execute(
        "SELECT id, author, name, hue, body FROM posts WHERE channel = ? AND ts > ? "
        "ORDER BY ts DESC, id DESC LIMIT ?",
        (channel, alive, PAGE),
    ).fetchall()

    count = db.execute(
        "SELECT COUNT(*) FROM posts WHERE channel = ? AND ts > ?", (channel, alive)
    ).fetchone()[0]

    titles = video_titles(db, [v for r in rows for v in video_ids(r["body"])])
    return [_public(r, me_key, titles) for r in rows], count


def leave_post(db, channel: str, ident: Identity, body: str):
    """Leave or rewrite this person's one mark. Returns (status, post, replaced)."""
    t = now_ms()

    with write(db):
        if db.execute("SELECT 1 FROM bans WHERE author = ?", (ident.key,)).fetchone():
            return "banned", None, False

        recent = db.execute(
            "SELECT COUNT(*) FROM rate WHERE author = ? AND ts > ?",
            (ident.key, t - RATE_WINDOW_MS),
        ).fetchone()[0]

        if recent >= RATE_LIMIT:
            return "toomuch", None, False

        db.execute("INSERT INTO rate (author, ts) VALUES (?, ?)", (ident.key, t))

        old = db.execute(
            "SELECT ts FROM posts WHERE channel = ? AND author = ?", (channel, ident.key)
        ).fetchone()

        replaced = old is not None and old["ts"] > t - TTL_MS

        db.execute(
            "INSERT INTO posts (channel, author, name, hue, body, ts) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (channel, author) DO UPDATE SET "
            "name = excluded.name, hue = excluded.hue, body = excluded.body, ts = excluded.ts",
            (channel, ident.key, ident.name, ident.hue, body, t),
        )

        row = db.execute(
            "SELECT id, author, name, hue, body FROM posts WHERE channel = ? AND author = ?",
            (channel, ident.key),
        ).fetchone()

    return "ok", _public(row, ident.key, {}), replaced


def random_channel(db, exclude: str = ""):
    row = db.execute(
        "SELECT channel FROM (SELECT DISTINCT channel FROM posts WHERE ts > ? AND channel != ?) "
        "ORDER BY RANDOM() LIMIT 1",
        (now_ms() - TTL_MS, exclude),
    ).fetchone()

    return row["channel"] if row else None


def purge(db) -> int:
    """Delete everything that has faded. Returns how many marks were removed."""
    t = now_ms()

    with write(db):
        gone = db.execute("DELETE FROM posts WHERE ts <= ?", (t - TTL_MS,)).rowcount
        db.execute("DELETE FROM rate WHERE ts <= ?", (t - RATE_WINDOW_MS,))
        db.execute("DELETE FROM videos WHERE ts <= ?", (t - TTL_MS,))

    return gone
