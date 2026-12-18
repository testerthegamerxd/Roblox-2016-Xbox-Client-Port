#!/usr/bin/env python3
"""Read-only web frontend and Roblox public API bridge."""

import argparse
import json
import logging
import re
import threading
import uuid
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
MAX_UPSTREAM_BYTES = 2 * 1024 * 1024
MAX_IMAGE_BYTES = 2 * 1024 * 1024
MAX_CACHED_IMAGES = 128
SORT_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{1,120}$")
MAX_U64 = (1 << 64) - 1
IMAGE_CACHE = OrderedDict()
IMAGE_CACHE_LOCK = threading.Lock()


class UpstreamError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def fetch_json(host, path, query):
    url = "https://" + host + path + "?" + urlencode(query)
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Roblox2016XboxBrowser/1.0 (read-only public catalog)",
        },
    )
    try:
        with urlopen(request, timeout=15) as response:
            if response.status < 200 or response.status >= 300:
                raise UpstreamError(502, "Roblox returned HTTP %d." % response.status)
            body = response.read(MAX_UPSTREAM_BYTES + 1)
    except HTTPError as error:
        raise UpstreamError(502, "Roblox returned HTTP %d." % error.code)
    except (TimeoutError, URLError, OSError) as error:
        raise UpstreamError(502, "Could not reach Roblox: %s" % error)
    if len(body) > MAX_UPSTREAM_BYTES:
        raise UpstreamError(502, "Roblox returned an oversized response.")
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise UpstreamError(502, "Roblox returned invalid JSON.")


def normalize_game(game):
    if not isinstance(game, dict):
        return None
    universe_id = game.get("universeId")
    place_id = game.get("rootPlaceId")
    if (
        not isinstance(universe_id, int)
        or isinstance(universe_id, bool)
        or not isinstance(place_id, int)
        or isinstance(place_id, bool)
    ):
        return None
    if universe_id <= 0 or place_id <= 0:
        return None
    return {
        "universeId": universe_id,
        "rootPlaceId": place_id,
        "name": str(game.get("name") or "Untitled experience")[:200],
        "playerCount": game.get("playerCount", game.get("playing", 0)),
        "creatorName": str(game.get("creatorName") or "")[:120],
        "genre": str(game.get("genreL1") or game.get("genre_l1") or "")[:80],
    }


def normalize_games(games):
    result = []
    seen = set()
    for game in games:
        normalized = normalize_game(game)
        if normalized and normalized["universeId"] not in seen:
            result.append(normalized)
            seen.add(normalized["universeId"])
    return result


def validate_thumbnail_url(value):
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname or ""
        has_port = parsed.port is not None
    except (AttributeError, ValueError):
        raise ValueError("Invalid thumbnail URL.")
    if (
        parsed.scheme != "https"
        or has_port
        or parsed.username is not None
        or parsed.password is not None
        or not (hostname == "rbxcdn.com" or hostname.endswith(".rbxcdn.com"))
    ):
        raise ValueError("Thumbnail URL must use Roblox's image CDN.")
    return value


def fetch_image(url):
    with IMAGE_CACHE_LOCK:
        cached = IMAGE_CACHE.get(url)
        if cached is not None:
            IMAGE_CACHE.move_to_end(url)
            return cached
    request = Request(url, headers={"User-Agent": "Roblox2016XboxBrowser/1.0"})
    try:
        with urlopen(request, timeout=15) as response:
            content_type = response.headers.get_content_type()
            if content_type not in ("image/png", "image/jpeg", "image/webp"):
                raise UpstreamError(502, "Roblox returned an unsupported image type.")
            body = response.read(MAX_IMAGE_BYTES + 1)
    except HTTPError as error:
        raise UpstreamError(502, "Roblox image request returned HTTP %d." % error.code)
    except (TimeoutError, URLError, OSError) as error:
        raise UpstreamError(502, "Could not load the Roblox image: %s" % error)
    if len(body) > MAX_IMAGE_BYTES:
        raise UpstreamError(502, "Roblox returned an oversized image.")
    result = (body, content_type)
    with IMAGE_CACHE_LOCK:
        IMAGE_CACHE[url] = result
        IMAGE_CACHE.move_to_end(url)
        while len(IMAGE_CACHE) > MAX_CACHED_IMAGES:
            IMAGE_CACHE.popitem(last=False)
    return result


class WebHandler(BaseHTTPRequestHandler):
    server_version = "Roblox2016XboxWeb/1.0"
    sys_version = ""

    def do_GET(self):
        parsed = urlsplit(self.path)
        params = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/sorts":
                self.respond_json(self.get_sorts())
            elif parsed.path == "/api/sort-content":
                self.respond_json(self.get_sort_content(params))
            elif parsed.path == "/api/search":
                self.respond_json(self.get_search(params))
            elif parsed.path == "/api/game":
                self.respond_json(self.get_game(params))
            elif parsed.path == "/api/icons":
                self.respond_json(self.get_icons(params))
            elif parsed.path == "/api/image":
                self.serve_image(params)
            elif parsed.path == "/api/health":
                self.respond_json({"ok": True})
            else:
                self.serve_static(parsed.path)
        except UpstreamError as error:
            self.respond_json({"error": str(error)}, error.status)
        except ValueError as error:
            self.respond_json({"error": str(error)}, 400)

    def get_sorts(self):
        response = fetch_json(
            "apis.roblox.com",
            "/explore-api/v1/get-sorts",
            {
                "sessionId": str(self.server.session_id),
                "device": "console",
                "country": "all",
            },
        )
        if not isinstance(response, dict) or not isinstance(response.get("sorts"), list):
            raise UpstreamError(502, "Roblox returned an unexpected categories response.")
        sorts = []
        for item in response["sorts"]:
            if not isinstance(item, dict):
                continue
            if (
                item.get("contentType") == "Games"
                and item.get("treatmentType") == "Carousel"
                and SORT_ID_RE.fullmatch(str(item.get("sortId", "")))
            ):
                sorts.append(
                    {
                        "sortId": item["sortId"],
                        "displayName": str(
                            item.get("sortDisplayName") or item["sortId"]
                        )[:80],
                    }
                )
        if not sorts:
            raise UpstreamError(502, "Roblox returned no game categories.")
        return {"sorts": sorts}

    def get_sort_content(self, params):
        sort_id = single_param(params, "sortId", 120)
        if not SORT_ID_RE.fullmatch(sort_id):
            raise ValueError("Invalid category.")
        response = fetch_json(
            "apis.roblox.com",
            "/explore-api/v1/get-sort-content",
            {
                "sessionId": str(self.server.session_id),
                "sortId": sort_id,
                "device": "console",
            },
        )
        if not isinstance(response, dict) or not isinstance(response.get("games"), list):
            raise UpstreamError(502, "Roblox returned an unexpected category response.")
        games = normalize_games(response["games"])
        return self.with_icons(games)

    def get_search(self, params):
        query = single_param(params, "q", 80).strip()
        if not query:
            raise ValueError("Enter a search term.")
        response = fetch_json(
            "apis.roblox.com",
            "/search-api/omni-search",
            {
                "searchQuery": query,
                "sessionId": str(self.server.session_id),
                "pageToken": "",
                "pageType": "all",
            },
        )
        if not isinstance(response, dict) or not isinstance(
            response.get("searchResults"), list
        ):
            raise UpstreamError(502, "Roblox returned an unexpected search response.")
        games = []
        for group in response["searchResults"]:
            if isinstance(group, dict):
                contents = group.get("contents")
                if not isinstance(contents, list):
                    continue
                games.extend(
                    item
                    for item in contents
                    if isinstance(item, dict)
                    and (
                        not item.get("contentType")
                        or item.get("contentType") == "Game"
                    )
                )
        return self.with_icons(normalize_games(games))

    def get_game(self, params):
        universe_id = positive_id(single_param(params, "universeId", 20))
        response = fetch_json(
            "games.roblox.com",
            "/v1/games",
            {"universeIds": str(universe_id)},
        )
        games = response.get("data") if isinstance(response, dict) else None
        if not isinstance(games, list):
            raise UpstreamError(502, "Roblox returned an unexpected experience response.")
        if not games:
            raise UpstreamError(404, "Experience not found.")
        game = games[0]
        if not isinstance(game, dict):
            raise UpstreamError(502, "Roblox returned an invalid experience.")
        creator = game.get("creator") or {}
        if not isinstance(creator, dict):
            creator = {}
        return {
            "game": {
                "universeId": game.get("id", universe_id),
                "rootPlaceId": game.get("rootPlaceId", 0),
                "name": str(game.get("name") or "Untitled experience")[:200],
                "description": str(game.get("description") or "")[:4000],
                "creatorName": str(creator.get("name") or "")[:120],
                "playerCount": game.get("playing", 0),
                "visits": game.get("visits", 0),
                "maxPlayers": game.get("maxPlayers", 0),
                "genre": str(game.get("genre_l1") or "")[:80],
                "created": str(game.get("created") or "")[:40],
                "updated": str(game.get("updated") or "")[:40],
            }
        }

    def get_icons(self, params):
        raw_ids = single_param(params, "universeIds", 1200)
        ids = []
        for raw_id in raw_ids.split(","):
            ids.append(str(positive_id(raw_id)))
            if len(ids) > 50:
                raise ValueError("Request no more than 50 images at a time.")
        return self.fetch_icons(ids)

    def with_icons(self, games):
        if not games:
            return {"games": [], "iconError": False}
        ids = [str(game["universeId"]) for game in games]
        icons = {}
        icon_error = False
        for start in range(0, len(ids), 50):
            try:
                icons.update(self.fetch_icons(ids[start : start + 50]))
            except UpstreamError:
                icon_error = True
        for game in games:
            image_url = icons.get(str(game["universeId"]), "")
            game["imageUrl"] = (
                "/api/image?" + urlencode({"url": image_url}) if image_url else ""
            )
        return {"games": games, "iconError": icon_error}

    def serve_image(self, params):
        source = validate_thumbnail_url(single_param(params, "url", 2048))
        body, content_type = fetch_image(source)
        self.send_bytes(
            body,
            content_type,
            cache_control="public, max-age=86400",
        )

    @staticmethod
    def fetch_icons(ids):
        response = fetch_json(
            "thumbnails.roblox.com",
            "/v1/games/icons",
            {
                "universeIds": ",".join(ids),
                "returnPolicy": "PlaceHolder",
                "size": "512x512",
                "format": "Png",
                "isCircular": "false",
            },
        )
        if not isinstance(response, dict) or not isinstance(response.get("data"), list):
            raise UpstreamError(502, "Roblox returned an unexpected image response.")
        return {
            str(item.get("targetId")): str(item.get("imageUrl") or "")
            for item in response["data"]
            if isinstance(item, dict) and item.get("targetId") is not None
        }

    def serve_static(self, path):
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "application/javascript; charset=utf-8"),
            "/config.js": ("config.js", "application/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
        }
        entry = files.get(path)
        if not entry:
            self.send_error(404)
            return
        name, content_type = entry
        body = (ROOT / name).read_bytes()
        self.send_bytes(body, content_type)

    def respond_json(self, value, status=200):
        body = json.dumps(value, ensure_ascii=True).encode("utf-8")
        self.send_bytes(body, "application/json; charset=utf-8", status)

    def send_bytes(self, body, content_type, status=200, cache_control="no-store"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' https: data:; "
            "style-src 'self'; script-src 'self'; connect-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        # Do not log search terms from query strings.
        path = urlsplit(self.path).path
        logging.info("%s %s", self.command, path)


def single_param(params, name, maximum):
    values = params.get(name, [])
    if len(values) != 1 or len(values[0]) > maximum:
        raise ValueError("Invalid %s." % name)
    return values[0]


def positive_id(value):
    if not re.fullmatch(r"[0-9]{1,20}", value):
        raise ValueError("Invalid experience ID.")
    number = int(value)
    if number < 1 or number > MAX_U64:
        raise ValueError("Invalid experience ID.")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="listen address (use 0.0.0.0 to allow Wii U devices on your LAN)",
    )
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.port < 1 or args.port > 65535:
        parser.error("--port must be between 1 and 65535")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.host not in ("127.0.0.1", "::1", "localhost"):
        logging.warning(
            "Listening beyond localhost. This read-only server is unauthenticated; "
            "keep it on a trusted LAN and do not expose it to the internet."
        )
    server = ThreadingHTTPServer((args.host, args.port), WebHandler)
    server.session_id = uuid.uuid4()
    logging.info("Open http://%s:%d/ in the Wii U browser.", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
