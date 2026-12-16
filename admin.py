#!/usr/bin/env python3
"""Terminal admin for gsick. Run `python admin.py --help`."""

import argparse
import sys

import core
import seed


def confirm(question: str, yes: bool) -> bool:
    if yes:
        return True

    return input(f"{question} [y/N] ").strip().lower() == "y"


def cmd_stats(db, _args):
    posts = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    channels = db.execute("SELECT COUNT(DISTINCT channel) FROM posts").fetchone()[0]
    authors = db.execute("SELECT COUNT(DISTINCT author) FROM posts").fetchone()[0]
    bans = db.execute("SELECT COUNT(*) FROM bans").fetchone()[0]
    print(f"{posts} marks in {channels} channels by {authors} people, {bans} banned")


def cmd_channels(db, _args):
    for row in db.execute(
        "SELECT channel, COUNT(*) AS n FROM posts GROUP BY channel ORDER BY n DESC, channel"
    ):
        print(f"{row['n']:>6}  {row['channel']}")


def cmd_show(db, args):
    name = core.slug(args.channel)

    rows = db.execute(
        "SELECT id, name, body FROM posts WHERE channel = ? ORDER BY ts DESC, id DESC", (name,)
    ).fetchall()

    if not rows:
        print(f"nothing in '{name}'")

    for row in rows:
        print(f"{row['id']:>6}  {row['name']:<8} {row['body']}")


def cmd_delete_channel(db, args):
    for raw in args.channels:
        name = core.slug(raw)

        with core.write(db):
            n = db.execute("DELETE FROM posts WHERE channel = ?", (name,)).rowcount

        print(f"deleted {n} marks from '{name}'")


def cmd_delete_post(db, args):
    for post_id in args.ids:
        with core.write(db):
            n = db.execute("DELETE FROM posts WHERE id = ?", (post_id,)).rowcount

        print(f"post {post_id}: {'deleted' if n else 'not found'}")


def _author_of(db, post_id):
    row = db.execute("SELECT author, name FROM posts WHERE id = ?", (post_id,)).fetchone()

    if row is None:
        sys.exit(f"post {post_id} not found")

    return row["author"], row["name"]


def cmd_delete_author(db, args):
    author, name = _author_of(db, args.id)

    with core.write(db):
        n = db.execute("DELETE FROM posts WHERE author = ?", (author,)).rowcount

    print(f"deleted {n} marks by {name}")


def cmd_ban(db, args):
    author, name = _author_of(db, args.id)

    with core.write(db):
        db.execute("INSERT OR IGNORE INTO bans (author) VALUES (?)", (author,))
        n = db.execute("DELETE FROM posts WHERE author = ?", (author,)).rowcount

    print(f"banned {name} and deleted {n} marks")


def cmd_unban_all(db, _args):
    with core.write(db):
        n = db.execute("DELETE FROM bans").rowcount

    print(f"lifted {n} bans")


def cmd_purge(db, _args):
    print(f"purged {core.purge(db)} faded marks")


def cmd_seed(db, _args):
    marks, channels = seed.seed(db)
    print(f"left {marks} starter marks in {channels} channels")


def cmd_delete_all(db, args):
    if not confirm("delete EVERY mark in EVERY channel?", args.yes):
        sys.exit("nothing deleted")

    with core.write(db):
        n = db.execute("DELETE FROM posts").rowcount
        db.execute("DELETE FROM rate")
        db.execute("DELETE FROM videos")

    print(f"deleted {n} marks")


def main():
    parser = argparse.ArgumentParser(description="gsick admin")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("stats", help="totals").set_defaults(fn=cmd_stats)
    sub.add_parser("channels", help="list channels by size").set_defaults(fn=cmd_channels)
    p = sub.add_parser("show", help="list the marks in a channel, with their ids")
    p.add_argument("channel")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("delete-channel", help="delete one or more channels")
    p.add_argument("channels", nargs="+")
    p.set_defaults(fn=cmd_delete_channel)
    p = sub.add_parser("delete-post", help="delete marks by id")
    p.add_argument("ids", nargs="+", type=int)
    p.set_defaults(fn=cmd_delete_post)
    p = sub.add_parser("delete-author", help="delete every mark by whoever wrote this post id")
    p.add_argument("id", type=int)
    p.set_defaults(fn=cmd_delete_author)
    p = sub.add_parser("ban", help="like delete-author, and stop them posting again")
    p.add_argument("id", type=int)
    p.set_defaults(fn=cmd_ban)
    sub.add_parser("unban-all", help="lift every ban").set_defaults(fn=cmd_unban_all)
    sub.add_parser("purge", help="delete marks older than 30 days now").set_defaults(fn=cmd_purge)
    sub.add_parser("seed", help="fill the site with starter marks from made-up visitors").set_defaults(fn=cmd_seed)
    p = sub.add_parser("delete-all", help="delete everything")
    p.add_argument("--yes", action="store_true", help="do not ask")
    p.set_defaults(fn=cmd_delete_all)
    args = parser.parse_args()
    core.init_db()
    db = core.connect()

    try:
        args.fn(db, args)
    finally:
        db.close()


if __name__ == "__main__":
    main()
