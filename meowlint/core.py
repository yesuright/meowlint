"""Conservative, source-preserving Markdown sentence meowification."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
import re

SUFFIX = "喵～"
CLAUSE_SUFFIX = "喵"
BOUNDARY = re.compile(r"[，,]|[。！？!?]+|…+|\.{2,}|\.")
PREFIX = re.compile(r"^(?: {0,3}>[ \t]?)*[ \t]*(?:(?:[-+*]|\d{1,9}[.)])[ \t]+(?:\[[ xX]\][ \t]+)?)?")
LIST = re.compile(r"^(?: {0,3}>[ \t]?)* {0,3}(?:[-+*]|\d{1,9}[.)])[ \t]+")
HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+|$)")
RULE = re.compile(r"^ {0,3}(?:[-*_][ \t]*){3,}$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:")
SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
TABLE_DELIM = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")
HTML_TAG = re.compile(r"</?[A-Za-z][^<>]*>|<!--[\s\S]*?-->|<\?[\s\S]*?\?>")
URL = re.compile(r"(?:https?://|ftp://|www\.)[^\s<>`\"'，。！？；]+", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
ABBR = re.compile(
    r"(?:(?i:\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|a\.m|p\.m|Ph\.D|No)\.)|(?:\b[A-Z]\.){1,})$",
)
CLOSERS = "\"'”’」』】）)]}》*_~"
HTML_BLOCK = re.compile(r"^ {0,3}<(?:!--|/?(?:div|details|summary|table|pre|script|style|section|article|ul|ol|li|p|h[1-6]|blockquote)(?:\s|>|/))", re.I)


@dataclass(frozen=True)
class Finding:
    """One missing or noncanonical suffix, positioned against the original source."""

    line: int
    column: int


def _balanced(s: str, start: int, opening: str, closing: str) -> int | None:
    depth = 0
    i = start
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == opening:
            depth += 1
        elif c == closing:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def _inline_spans(s: str) -> list[tuple[int, int]]:
    """Protect source syntax and opaque inline objects from sentence scanning."""
    spans: list[tuple[int, int]] = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            spans.append((i, i + 2))
            i += 2
            continue
        if s[i] == "`":
            j = i + 1
            while j < len(s) and s[j] == "`":
                j += 1
            token = s[i:j]
            close = re.search(r"(?<!`)" + re.escape(token) + r"(?!`)", s[j:])
            if close:
                end = j + close.end()
                spans.append((i, end))
                i = end
                continue
            i = j
            continue
        if s[i] == "[" or s.startswith("![", i):
            start = i + int(s[i] == "!")
            j = _balanced(s, start, "[", "]")
            if j:
                if j < len(s) and s[j] in "([":
                    k = _balanced(s, j, s[j], ")" if s[j] == "(" else "]")
                    if k:
                        spans.append((i, k))
                        i = k
                        continue
                spans.append((i, j))
                i = j
                continue
        if s[i] == "<":
            m = HTML_TAG.match(s, i)
            if not m:
                m = re.match(r"<(?:https?://|mailto:)[^>]+>", s[i:], re.I)
                if m:
                    end = i + m.end()
                    spans.append((i, end))
                    i = end
                    continue
            if m:
                spans.append((i, m.end()))
                i = m.end()
                continue
        m = URL.match(s, i)
        if m:
            end = m.end()
            while end > i and s[end - 1] in ".,;:!?":
                end -= 1
            if end > i:
                spans.append((i, end))
                i = end
                continue
        m = EMAIL.match(s, i)
        if m:
            spans.append((i, m.end()))
            i = m.end()
            continue
        i += 1
    return spans


def _paragraph_edits(s: str) -> list[tuple[int, int, str]]:
    """Build edits against the original text without changing protected Markdown."""
    protected = [False] * len(s)
    spans = _inline_spans(s)
    for line in re.finditer(r"[^\r\n]+", s):
        if m := PREFIX.match(line.group()):
            if m.end():
                spans.append((line.start(), line.start() + m.end()))
    for a, b in spans:
        protected[a:b] = [True] * (b - a)

    def has_prose(a: int, b: int) -> bool:
        return any(not protected[j] and s[j].isalnum() for j in range(a, b))

    def after_punctuation(pos: int) -> int:
        while pos < len(s) and s[pos] in CLOSERS and not protected[pos]:
            pos += 1
        return pos

    def suffix_before(a: int, b: int) -> tuple[int, int] | None:
        # Capture optional legacy ASCII wave as part of the suffix, not markup.
        trailing = " \t\r\n;:；：" + CLOSERS
        m = re.search(r"喵[～~]?(?=[" + re.escape(trailing) + r"]*$)", s[a:b])
        if m and not any(protected[a + m.start():a + m.end()]):
            return a + m.start(), a + m.end()
        return None

    edits: list[tuple[int, int, str]] = []

    def add_suffix(a: int, pos: int, desired: str) -> None:
        if not has_prose(a, pos):
            return
        if existing := suffix_before(a, pos):
            x, y = existing
            if s[x:y] != desired:
                edits.append((x, y, desired))
            return
        before = s[pos - 1] if pos else ""
        sep = " " if before.isascii() and (before.isalnum() or before in "/)]`") else ""
        edits.append((pos, pos, sep + desired))

    start = 0
    for m in BOUNDARY.finditer(s):
        a, b = m.span()
        if a < start or any(protected[a:b]):
            continue
        comma = m.group() in (",", "，")
        if comma and a > 0 and b < len(s) and s[a - 1].isdigit() and s[b].isdigit():
            continue
        if m.group()[0] in ".!?":
            if b < len(s) and s[b] not in CLOSERS and not s[b].isspace() and not s.startswith(SUFFIX, b) and not (ord(s[b]) > 127 and s[b].isalnum()):
                continue
            if m.group() == "." and ABBR.search(s[max(start, a - 20):b]):
                if s[after_punctuation(b):].strip():
                    continue
        boundary = after_punctuation(b)
        desired = CLAUSE_SUFFIX if comma else SUFFIX

        # Migrate a detached legacy suffix such as "上传，喵～" or "Done.喵～".
        # A dangling comma immediately before a standalone suffix is the only
        # punctuation we remove: it is not an actual clause separator.
        legacy = re.match(r"[ \t]*喵[～~](?=$|[ \t\r\n。！？!?.,，;:；：…])", s[boundary:])
        if legacy and has_prose(start, a):
            tail = boundary + legacy.end()
            if not any(protected[boundary:tail]):
                rest = s[tail:].strip()
                if comma and boundary == b and (not rest or re.fullmatch(r"[。！？!?…\.]+", rest)):
                    add_suffix(start, a, SUFFIX)
                    edits.append((a, tail, ""))
                else:
                    add_suffix(start, a, desired)
                    edits.append((boundary, tail, ""))
                start = tail
                continue

        add_suffix(start, a, desired)
        start = boundary

    # The last unpunctuated prose fragment gets the longer, sentence-final meow.
    end = len(s.rstrip())
    if start < end and has_prose(start, end):
        pos = end
        # Find a suffix before stripping Markdown closers/colon. In particular,
        # an ASCII wave in a legacy suffix must be replaced, not left behind.
        if existing := suffix_before(start, end):
            x, y = existing
            if s[x:y] != SUFFIX:
                edits.append((x, y, SUFFIX))
        else:
            while pos > start and s[pos - 1] in "*_~;:；：" and not protected[pos - 1]:
                pos -= 1
            add_suffix(start, pos, SUFFIX)
    return edits


def _eligible_blocks(text: str) -> list[tuple[int, int]]:
    """Return source ranges for prose paragraphs, not structural/code blocks."""
    lines = text.splitlines(keepends=True)
    offsets: list[int] = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    blocks: list[tuple[int, int]] = []
    first: int | None = None
    fence: tuple[str, int] | None = None
    frontmatter = bool(lines and lines[0].rstrip("\r\n") == "---" and any(line.rstrip("\r\n") in ("---", "...") for line in lines[1:]))
    html_until: str | None = None
    table = False

    def flush(i: int) -> None:
        nonlocal first
        if first is not None:
            blocks.append((offsets[first], offsets[i]))
            first = None

    for i, line in enumerate(lines):
        raw = line.rstrip("\r\n")
        clean = re.sub(r"^(?: {0,3}>[ \t]?)+", "", raw)
        if frontmatter:
            if i > 0 and raw in ("---", "..."):
                frontmatter = False
            continue
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*", clean):
                fence = None
            continue
        if m := FENCE.match(clean):
            flush(i)
            fence = (m.group(1)[0], len(m.group(1)))
            continue
        if html_until:
            if html_until in raw.lower() or not raw.strip() and html_until != "-->":
                html_until = None
            continue
        if HTML_BLOCK.match(clean):
            flush(i)
            if clean.lstrip().startswith("<!--"):
                if "-->" not in clean:
                    html_until = "-->"
            else:
                tag = re.match(r"\s*<([a-zA-Z][\w-]*)", clean)
                if tag and f"</{tag.group(1).lower()}>" not in clean.lower() and not clean.rstrip().endswith("/>"):
                    html_until = f"</{tag.group(1).lower()}>"
            continue
        if not clean.strip():
            flush(i)
            table = False
            continue
        if i + 1 < len(lines) and TABLE_DELIM.match(lines[i + 1].rstrip("\r\n")):
            flush(i)
            table = True
            continue
        if table:
            if "|" in clean:
                continue
            table = False
        if TABLE_DELIM.match(clean) or clean.lstrip().startswith("|"):
            flush(i)
            continue
        if i + 1 < len(lines) and SETEXT.fullmatch(lines[i + 1].rstrip("\r\n")):
            flush(i)
            continue
        if HEADING.match(clean) or RULE.match(clean) or SETEXT.fullmatch(clean) or REFERENCE.match(clean):
            flush(i)
            continue
        if clean.startswith(("    ", "\t")):
            # Conservative: indented lines may be code or nested list continuation.
            flush(i)
            continue
        if LIST.match(raw) or raw.lstrip().startswith(">") != (first is not None and lines[first].lstrip().startswith(">")):
            flush(i)
        if first is None:
            first = i
    flush(len(lines))
    return blocks


def transform(text: str) -> tuple[str, tuple[Finding, ...]]:
    """Return fixed text and missing or noncanonical suffix locations."""
    edits: list[tuple[int, int, str]] = []
    for a, b in _eligible_blocks(text):
        edits.extend((a + x, a + y, replacement) for x, y, replacement in _paragraph_edits(text[a:b]))
    edits.sort(key=lambda edit: (edit[0], edit[1]))
    if not edits:
        return text, ()
    starts = [0, *(m.end() for m in re.finditer(r"\r\n|\n|\r", text))]
    findings: list[Finding] = []
    chunks: list[str] = []
    cursor = 0
    for x, y, replacement in edits:
        line = bisect_right(starts, x)
        findings.append(Finding(line, x - starts[line - 1] + 1))
        chunks.extend((text[cursor:x], replacement))
        cursor = y
    chunks.append(text[cursor:])
    return "".join(chunks), tuple(findings)
