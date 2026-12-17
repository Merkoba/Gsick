# Gsick

**Every word is a place.** Type a word, go there, leave one mark.

That's the whole thing. `/rain` is a place. So is `/monday`, and `/regret`, and whatever
you just thought of. Nobody created them; they exist because words exist. Most are empty
until someone wanders in and says something. The front page is one of them: it is the
word `gsick`, a place like any other.

![The soup channel, with seven marks](screenshots/soup.png)

## What it looks like

Every word gets its own colours, worked out from the word itself.

| | |
| --- | --- |
| ![The front page](screenshots/home.png) | ![A word nobody has visited yet](screenshots/empty.png) |
| The front door, which is just `/gsick`. | Somewhere nobody has been yet. |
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
| `enter` | leave your mark (or rewrite it; it asks twice before replacing one) |
| `enter` on a lone word | travel there |
| `esc` | travel to another word |
| click a word in a mark | travel there (`ctrl`/`cmd`/`shift` click opens it in a new tab) |
| `space` on an empty input | drift somewhere random |

A single bare word in the box is a place, so `soup` takes you to `/soup`. To leave one
word as your mark, give it some punctuation: `soup.`

Every word inside a mark is a place too. Hover one and a reticle locks onto it; click
and you go. Selecting text by dragging still works as usual, and
each mark has a `copy` button in its corner for taking the whole thing.

A mark holds up to 500 characters, a word up to 25. Web addresses in a mark become
links. Places refresh on their own, so you can sit in one and watch.

A YouTube link shows the video's title instead of its address. Click it and the video
plays inside the mark; click again to put it away (`ctrl`/`cmd`/`shift` click opens
YouTube instead). Nothing is loaded from YouTube until somebody clicks, so reading a
place stays between you and the site.

## Run it

The short way, which keeps the data in `~/.local/share/gsick` and falls back to
`nix develop` if Flask isn't installed:

    ./run.sh                    # http://127.0.0.1:3386  (PORT=8080 ./run.sh to change)

By hand:

    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python app.py                              # development, http://127.0.0.1:3386
    .venv/bin/gunicorn -w 2 -b 127.0.0.1:3386 app:app    # production

It's one Flask app and one SQLite file. There is no build step.

## Host it

The usual setup is gunicorn listening on localhost, kept alive by systemd, with a web
server in front for HTTPS. The examples assume the code is in `/home/joe/gsick`, runs as
the user `joe`, and is served at `gsick.example.com`; change those to suit.

### 1. Install

    git clone <this repo> /home/joe/gsick && cd /home/joe/gsick
    python3 -m venv venv && venv/bin/pip install -r requirements.txt

### 2. The service

Save this as `/etc/systemd/system/gsick.service`:

    [Unit]
    Description=gsick (gunicorn)
    After=network.target

    [Service]
    User=joe
    WorkingDirectory=/home/joe/gsick
    Environment=GSICK_PROXIES=1
    ExecStart=/home/joe/gsick/venv/bin/python -m gunicorn -w 4 -b 127.0.0.1:3386 app:app
    Restart=on-failure
    TimeoutStopSec=3

    [Install]
    WantedBy=multi-user.target

Then start it, now and on every boot:

    sudo systemctl daemon-reload
    sudo systemctl enable --now gsick

Things that are easy to get wrong:

- **`GSICK_PROXIES=1` is not optional behind a web server.** Without it every visitor looks
  like the web server itself, so everyone gets the same name and overwrites each other's
  marks. It goes on its own `Environment=` line; systemd does not understand
  `VAR=value command`.
- **Set `User=`.** Without it the service runs as root.
- **The data lives in `/home/joe/gsick/instance`** (the database and `secret.key`), because
  the service does not go through `run.sh`. Back that folder up. To keep it elsewhere, add
  `Environment=GSICK_DATA=/some/path` and make sure the user can write there.
- **Keep gunicorn on `127.0.0.1`.** If it were reachable directly while `GSICK_PROXIES=1`,
  visitors could claim any address they liked.

### 3. The web server

Pick one. Each of these passes the visitor's real address along in `X-Forwarded-For`,
which is what `GSICK_PROXIES=1` tells the app to trust.

**Apache** (needs `sudo a2enmod proxy proxy_http ssl headers`):

    <VirtualHost *:443>
        ServerName gsick.example.com
        SSLEngine on
        SSLCertificateFile /path/to/fullchain.crt
        SSLCertificateKeyFile /path/to/private.key
        ProxyPreserveHost On
        RequestHeader set X-Forwarded-Proto "https"
        ProxyPass / http://127.0.0.1:3386/
        ProxyPassReverse / http://127.0.0.1:3386/
        ErrorLog ${APACHE_LOG_DIR}/error.log
        CustomLog ${APACHE_LOG_DIR}/access.log combined
    </VirtualHost>

**nginx:**

    server {
        listen 443 ssl;
        server_name gsick.example.com;
        ssl_certificate /path/to/fullchain.crt;
        ssl_certificate_key /path/to/private.key;

        location / {
            proxy_pass http://127.0.0.1:3386;
            proxy_set_header Host $host;
            proxy_set_header X-Forwarded-For $remote_addr;
            proxy_set_header X-Forwarded-Host $host;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }

**Caddy** (gets its own certificate and sets the headers by itself):

    gsick.example.com {
        reverse_proxy 127.0.0.1:3386
    }

If there is another proxy in front of that one (a CDN such as Cloudflare, or a load
balancer), count it too: `GSICK_PROXIES=2`.

### 4. Check it

Open the site from two different networks, say a computer and a phone on mobile data.
You should get **two different names**. If both show the same name, the app is not seeing
real addresses: check that `GSICK_PROXIES` is set (`systemctl show gsick -p Environment`)
and that the service was restarted afterwards.

Two people on the same home or office network do share a name. That is on purpose: an
address is a person here.

### Updating and admin

    cd /home/joe/gsick && git pull && sudo systemctl restart gsick
    cd /home/joe/gsick && venv/bin/python admin.py stats     # same data folder as the service
    journalctl -u gsick -f                                   # logs

If you set `GSICK_DATA` in the service, set it for `admin.py` as well, or it will look at
an empty database.

## Settings (environment)

- `GSICK_PROXIES`: number of reverse proxies in front of the app (default `0`).
  **Set this to `1` behind Apache, nginx or Caddy.** Otherwise every visitor appears to come
  from the proxy's address, shares one name, and the whole site gets one mark per channel.
  Leave it at `0` if the app is reached directly, or visitors could fake their address.
- `GSICK_DATA`: where the database and secret key live (default `./instance`).
- `GSICK_YOUTUBE`: set to `0` to leave YouTube links as plain links (default `1`). When on,
  the server asks YouTube for a video's title once, when a mark linking to it is left (no
  API key needed), and the page is allowed to frame `youtube-nocookie.com` for the player.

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
    python admin.py seed                     # fill the site with starter marks

`seed` leaves a few hundred marks across some fifty words (`/soup`, `/3am`, `/pigeon`...),
so a new site is not empty when the first visitors arrive. They come from made-up visitors
at addresses nobody can have, and they fade after 30 days like any other mark. Running it
again renews them without making duplicates. The text lives in `seed.py`.

With the run script, `./run.sh admin stats` runs the same commands against its data folder.

## Tests

    pip install pytest && python -m pytest tests

## Lint

    ./scripts/check.sh          # ruff, with the rules in ruff.toml
    ./scripts/check.sh --fix    # also apply the safe fixes

## License

GNU Affero General Public License v3.0 — see [LICENSE](LICENSE). If you run a modified
version as a public site, the AGPL asks you to offer its source to the people who use it.
