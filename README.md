# gsick

Every word is a place. Type a word, go there, leave one mark. Marks fade after 30 days.

No accounts, no cookies. A person is their IP address: it decides their name (like `Cajewo`),
their colour, and their one mark per channel. Posting again in a channel rewrites that mark.

## Run

    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python app.py                              # development, http://127.0.0.1:3386
    .venv/bin/gunicorn -w 2 -b 127.0.0.1:3386 app:app    # production

Keys: `enter` leaves a mark, `esc` travels to another word, `space` on an empty input drifts to a random channel.

## Settings (environment)

- `GSICK_PROXIES`: number of reverse proxies in front of the app (default `0`).
  **Set this to `1` behind nginx or caddy.** Otherwise every visitor appears to come from the
  proxy's address, shares one name, and the whole site gets one mark per channel.
  Leave it at `0` if the app is reached directly, or visitors could fake their address.
- `GSICK_DATA`: where the database and secret key live (default `./instance`).

`instance/secret.key` is created on first run. Addresses are stored only as a hash keyed with it.
If the key is lost, everyone gets a new name and can post once more in each channel.

Limits are constants at the top of `core.py`.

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

## Tests

    pip install pytest && python -m pytest tests

## Lint

    ./scripts/check.sh          # ruff, with the rules in ruff.toml
    ./scripts/check.sh --fix    # also apply the safe fixes
