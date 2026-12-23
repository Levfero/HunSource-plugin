"""Reading the HTML pages of trackers."""

import re

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.core.errors import InvalidRequest, Unavailable

type Page = LexborHTMLParser | LexborNode

_IMDB_ID = re.compile(r"/title/(tt\d+)")


class UnreadableError(Unavailable):
    """A part that should be there is missing: the page has probably changed."""

    def __init__(self, what: str) -> None:
        super().__init__("A tracker oldala megváltozott, ez hiányzik róla: {what}", what=what)


def find_attribute(page: Page, selector: str, name: str = "href") -> str | None:
    node = page.css_first(selector)
    return node.attributes.get(name) if node else None


def attribute(page: Page, selector: str, name: str = "href") -> str:
    """The attribute of the first match, which has to exist."""
    if value := find_attribute(page, selector, name):
        return value
    raise UnreadableError(selector)


def url_parameter(url: str, name: str) -> str:
    """A query parameter of a link, which has to exist."""
    if value := httpx.URL(url).params.get(name):
        return value
    raise UnreadableError(name)


def find_url_parameter(node: LexborNode, name: str) -> str:
    """A query parameter of a link, or nothing."""
    return httpx.URL(node.attributes.get("href") or "").params.get(name, "")


def url_parameters(page: Page, selector: str, name: str) -> set[str]:
    """The same query parameter from every matching link."""
    return {url_parameter(node.attributes.get("href") or "", name) for node in page.css(selector)}


def path_part(url: str, before: str) -> str:
    """The part of a link's path that follows `before`, e.g. the identifier in `/torrent/123/title`."""
    if found := re.search(re.escape(before) + r"([^/?#]+)", url):
        return found[1]
    raise UnreadableError(before)


def link_text(page: Page, selector: str) -> str:
    """The longest text of the matching links, because a picture may lead to the same place; may be empty."""
    links = page.css(selector)
    texts = (text for link in links for text in (link.attributes.get("title"), link.text(strip=True)) if text)
    return max(texts, key=len, default="")


def find_imdb_id(page: Page) -> str | None:
    found = _IMDB_ID.search(find_attribute(page, 'a[href*="imdb.com/title/"]') or "")
    return found[1] if found else None


def number(node: LexborNode | None) -> int:
    """The digits in the text as a number; 0 if there are none."""
    return int("".join(re.findall(r"\d", node.text())) or 0) if node else 0


def read_cookies(text: str) -> dict[str, str]:
    """The cookies in a `Cookie` header, the way people copy it from a browser."""
    text = re.sub(r"^\s*cookie\s*:", "", text, flags=re.IGNORECASE)
    pairs = [part.strip().partition("=") for part in re.split(r"[;\r\n]+", text)]
    cookies = {name.strip(): value.strip() for name, _, value in pairs if name.strip() and value.strip()}
    if not cookies or not all(f"{name}{value}".isascii() for name, value in cookies.items()):
        raise InvalidRequest("Ez nem süti. Ilyesminek kell lennie: nev=ertek; masiknev=masikertek")
    return cookies
