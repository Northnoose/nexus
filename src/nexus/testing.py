"""Test helpers that read a rendered page the way a user meets it, its visible text and its links, so tests keep passing when only the markup changes."""
from html.parser import HTMLParser


class _PageReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.links, self._hidden = [], set(), 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template"):
            self._hidden += 1
        if tag == "a" and dict(attrs).get("href"):
            self.links.add(dict(attrs)["href"])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self._hidden:
            self._hidden -= 1

    def handle_data(self, data):
        if not self._hidden:
            self.text.append(data)


def _read(response):
    reader = _PageReader()
    reader.feed(response.content.decode())
    return reader


def page_text(response):
    """Return the page's visible text with all runs of whitespace collapsed to one space."""
    return " ".join(" ".join(_read(response).text).split())


def page_links(response):
    """Return the set of href values of the page's links."""
    return _read(response).links
