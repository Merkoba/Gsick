"""gsick: every word is a place. One input, one mark per person per word."""

import os
import secrets
import time
from urllib.parse import urlsplit

from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

import core

app = Flask(__name__, static_url_path="/-/static")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024

# Number of reverse proxies in front of the app. With 0 the socket address is
# used; behind nginx/caddy set GSICK_PROXIES=1 or everyone shares one identity.
_proxies = int(os.environ.get("GSICK_PROXIES", "0"))

if _proxies:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=_proxies, x_host=_proxies, x_proto=_proxies)

core.init_db()
core.secret()
PURGE_EVERY = 600

# The front page is not special: it is this word's place, served at "/".
HOME = "gsick"

# Kept in a dict so the post handler can update it without a `global` statement.
purge_state = {"last": 0.0}

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)

# The one thing allowed in from outside: the player a visitor opens by clicking a video link.
if core.YOUTUBE:
    CSP += "; frame-src https://www.youtube-nocookie.com"


def db():
    if "db" not in g:
        g.db = core.connect()

    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)

    if conn is not None:
        conn.close()


@app.after_request
def harden(resp):
    h = resp.headers
    h["Content-Security-Policy"] = CSP
    h["X-Content-Type-Options"] = "nosniff"
    h["X-Frame-Options"] = "DENY"
    h["Referrer-Policy"] = "no-referrer"
    h["Cross-Origin-Opener-Policy"] = "same-origin"
    h["Cross-Origin-Resource-Policy"] = "same-origin"
    h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), interest-cohort=()"
    h["X-Robots-Tag"] = "noindex, nofollow"

    if request.endpoint != "static":
        h["Cache-Control"] = "no-store"

    return resp


@app.errorhandler(HTTPException)
def on_error(err):
    if request.path.startswith("/-/"):
        return jsonify(error="bad"), err.code

    return Response(f"{err.code}\n", status=err.code, mimetype="text/plain")


def who() -> core.Identity:
    ident = core.identify(request.remote_addr or "")

    if ident is None:
        abort(400)

    return ident


def same_origin() -> bool:
    """Your address is your identity, so other sites must not be able to post as you."""

    if request.mimetype != "application/json":
        return False

    site = request.headers.get("Sec-Fetch-Site")

    if site is not None and site != "same-origin":
        return False

    origin = request.headers.get("Origin")
    return origin is None or urlsplit(origin).netloc == request.host


def page(channel: str):
    me = who()
    posts, count = core.fetch_posts(db(), channel, me.key)

    return render_template(
        "page.html",
        channel=channel,
        hue=core.channel_hue(channel),
        sig=core.channel_sig(channel),
        me=me,
        posts=posts,
        count=count,
        mine=any(p["mine"] for p in posts),
        max_post=core.MAX_POST,
        max_channel=core.MAX_CHANNEL,
    )


@app.get("/")
def home():
    return page(HOME)


@app.get("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /\n", mimetype="text/plain")


@app.get("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="icon.svg"), code=302)


@app.get("/<string(maxlength=200):name>")
def channel(name):
    canon = core.slug(name)

    # The home word has one address, the front page, so it is never shown twice.
    if not canon or canon == HOME:
        return redirect(url_for("home"), code=302)

    if canon != name:
        return redirect(url_for("channel", name=canon), code=302)

    return page(canon)


@app.get("/-/posts/<string(maxlength=200):name>")
def posts(name):
    canon = core.slug(name)

    if not canon:
        abort(404)

    items, count = core.fetch_posts(db(), canon, who().key)
    return jsonify(posts=items, count=count)


@app.get("/-/drift")
def drift():
    here = core.slug(request.args.get("from", ""))
    target = core.random_channel(db(), exclude=here)

    if target is None:
        target = secrets.choice([w for w in core.WORDS if w != here])

    return redirect(url_for("channel", name=target), code=302)


@app.post("/-/post")
def post():
    if not same_origin():
        return jsonify(error="bad"), 403

    me = who()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="bad"), 400

    raw_channel, raw_body = data.get("channel"), data.get("body")

    if not isinstance(raw_channel, str) or not isinstance(raw_body, str):
        return jsonify(error="bad"), 400

    name = core.slug(raw_channel)

    if not name:
        return jsonify(error="bad"), 400

    body = core.clean_text(raw_body)

    if not body:
        return jsonify(error="empty"), 400

    if len(body) > core.MAX_POST:
        return jsonify(error="toobig"), 400

    conn = db()

    if time.monotonic() - purge_state["last"] > PURGE_EVERY:
        purge_state["last"] = time.monotonic()
        core.purge(conn)

    status, item, replaced = core.leave_post(conn, name, me, body)

    if status == "banned":
        return jsonify(error="banned"), 403

    if status == "toomuch":
        return jsonify(error="toomuch"), 429

    # Done after the mark is safely left, so a slow answer from YouTube cannot lose it.
    item["videos"] = core.learn_videos(conn, body)

    _, count = core.fetch_posts(conn, name, me.key)
    return jsonify(post=item, replaced=replaced, count=count)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "3386")))
