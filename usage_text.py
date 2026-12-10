'''
Helpers for rendering the Usage Guidance text, which may contain simple HTML markup
'''

from html import escape
from html.parser import HTMLParser

ALLOWED_TAGS = {"b", "strong", "i", "em", "u", "br", "p", "ul", "ol", "li"}
VOID_TAGS = {"br"}


class _SafeHtmlParser(HTMLParser):
    '''Re-emits only whitelisted markup; everything else is escaped or dropped'''

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.open_tags = []

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED_TAGS:
            return
        self.parts.append("<%s>" % tag)
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in ALLOWED_TAGS:
            self.parts.append("<%s>" % tag if tag in VOID_TAGS else "<%s></%s>" % (tag, tag))

    def handle_endtag(self, tag):
        if tag in self.open_tags:
            while self.open_tags:
                openTag = self.open_tags.pop()
                self.parts.append("</%s>" % openTag)
                if openTag == tag:
                    break

    def handle_data(self, data):
        self.parts.append(escape(data))

    def close(self):
        super().close()
        while self.open_tags:
            self.parts.append("</%s>" % self.open_tags.pop())


class _PlainTextParser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.parts.append("\n- ")
        elif tag in ("br", "p", "ul", "ol"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("p", "ul", "ol"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def to_safe_html(text):
    '''Return text with only simple formatting tags preserved so it renders in the HTML report'''
    parser = _SafeHtmlParser()
    parser.feed(text)
    parser.close()
    return "".join(parser.parts)


def to_plain_text(text):
    '''Return text with all HTML tags removed, keeping line breaks and list bullets'''
    parser = _PlainTextParser()
    parser.feed(text)
    parser.close()
    lines = [line.strip() for line in "".join(parser.parts).splitlines()]
    result = []
    for line in lines:
        if line or (result and result[-1]):
            result.append(line)
    return "\n".join(result).strip()
