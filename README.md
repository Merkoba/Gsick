# gsick

**Every word is a place.** Type a word, go there, leave one mark.

That's the whole thing. `/rain` is a place. So is `/monday`, and `/regret`, and whatever
you just thought of. Nobody created them; they exist because words exist. Most are empty
until someone wanders in and says something.

![The soup channel, with seven marks](screenshots/soup.png)

## What it looks like

Every word gets its own colours, worked out from the word itself.

| | |
| --- | --- |
| ![The front page](screenshots/home.png) | ![A word nobody has visited yet](screenshots/empty.png) |
| The front door: say a word. | Somewhere nobody has been yet. |
| ![The rain channel](screenshots/rain.png) | ![The monday channel](screenshots/monday.png) |
| `/rain` | `/monday` |
| ![The 3am channel](screenshots/3am.png) | ![The moss channel](screenshots/moss.png) |
| `/3am` | `/moss` |

It fits on a phone too:

<img src="screenshots/phone.png" alt="The soup channel on a phone" width="300">

## Why it's fun

- **You get one mark per word.** Not a thread, not a feed. One. Post again and you rewrite
  it. It turns out people choose their words differently when they only get one go.
- **Everything fades after 30 days.** Nothing here is forever, so nothing has to be
  important. A place stays alive only as long as people keep passing through.
- **There is nothing to join.** No accounts, no passwords, no cookies. You show up and
  you're already someone: your address decides your name (something like `Cajewo`) and
  your colour. You didn't pick it, and neither did anyone else.
- **You can get lost on purpose.** Hit `space` and drift to a random place where somebody
  has been. Or type any word and find out whether you're the first one there.

There are no likes, replies, profiles or follower counts, which leaves very little to do
except read what strangers left under a word and add your own.

## Getting around

| Key | What it does |
| --- | --- |
| `enter` | leave your mark (or rewrite it) |
| `esc` | travel to another word |
| `space` on an empty input | drift somewhere random |

A mark holds up to 500 characters, a word up to 25. Places refresh on their own, so you
can sit in one and watch.

## Run it

The short way, which keeps the data in `~/.local/share/gsick` and falls back to
`nix develop` if Flask isn't installed:

    ./run.sh                    # http://127.0.0.1:3386  (PORT=8080 ./run.sh to change)

By hand:

    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python app.py                              # development, http://127.0.0.1:3386
    .venv/bin/gunicorn -w 2 -b 127.0.0.1:3386 app:app    # production

It's one Flask app and one SQLite file. There is no build step.

## Settings (environment)

- `GSICK_PROXIES`: number of reverse proxies in front of the app (default `0`).
  **Set this to `1` behind nginx or caddy.** Otherwise every visitor appears to come from the
  proxy's address, shares one name, and the whole site gets one mark per channel.
  Leave it at `0` if the app is reached directly, or visitors could fake their address.
- `GSICK_DATA`: where the database and secret key live (default `./instance`).

`instance/secret.key` is created on first run. Addresses are stored only as a hash keyed with it.
If the key is lost, everyone gets a new name and can post once more in each channel.

Limits (mark length, fade time, rate limit) are constants at the top of `core.py`.

## Admin

    python admin.py stats
    python admin.py channels
    python admin.py show music               # marks with their ids
    python admin.py delete-channel music spam
    python admin.py delete-post 12 13
    python admin.py delete-author 12         # every mark by whoever wrote post 12
    python admin.py ban 12                   # the same, and they cannot post again
    python admin.py unban-all
    python admin.py purge                    # drop faded marks now (also happens on its own)
    python admin.py delete-all

With the run script, `./run.sh admin stats` runs the same commands against its data folder.

## Tests

    pip install pytest && python -m pytest tests

## Lint

    ./scripts/check.sh          # ruff, with the rules in ruff.toml
    ./scripts/check.sh --fix    # also apply the safe fixes
