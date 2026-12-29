"""Small helpers for X (Twitter) IDs, links and post text. No dependencies, no network."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Iterable, List, NamedTuple, Optional, Union
from urllib.parse import quote, urlsplit

from ._data import PICTOGRAPHIC, TLDS

__version__ = "0.1.0"
__all__ = [
    "SNOWFLAKE_EPOCH_MS", "FIRST_SNOWFLAKE_ID", "MAX_POST_LENGTH", "URL_LENGTH", "PostRef",
    "snowflake_to_datetime", "datetime_to_snowflake", "parse_post_url", "parse_username", "intent_url",
    "weighted_length", "remaining", "is_valid_length", "split_thread",
    "extract_urls", "extract_mentions", "extract_hashtags", "engagement_rate",
]

SNOWFLAKE_EPOCH_MS = 1288834974657
FIRST_SNOWFLAKE_ID = 29700859247  # smaller post IDs are sequential and carry no date
MAX_POST_LENGTH = 280
URL_LENGTH = 23

_MAX_ID = (1 << 63) - 1
_UNIX = datetime(1970, 1, 1, tzinfo=timezone.utc)

# ---------- IDs ----------


def snowflake_to_datetime(post_id: Union[int, str]) -> Optional[datetime]:
    """Creation time in UTC, or None when the ID is invalid or predates snowflake IDs (Nov 4, 2010)."""
    s = str(post_id).strip()
    if not re.fullmatch(r"[0-9]{1,19}", s):
        return None
    n = int(s)
    if not FIRST_SNOWFLAKE_ID <= n <= _MAX_ID:
        return None
    return _UNIX + timedelta(milliseconds=(n >> 22) + SNOWFLAKE_EPOCH_MS)


def datetime_to_snowflake(moment: datetime) -> int:
    """Smallest ID possible at a given moment. A datetime without a timezone is read as UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    ms = (moment - _UNIX) // timedelta(milliseconds=1)
    if ms < SNOWFLAKE_EPOCH_MS:
        raise ValueError("Snowflake IDs start on November 4, 2010.")
    return (ms - SNOWFLAKE_EPOCH_MS) << 22


# ---------- Links ----------

_HOST = re.compile(r"(?:(?:www|mobile|m)\.)?(?:twitter|x)\.com", re.I)
_NAME = re.compile(r"[A-Za-z0-9_]{1,15}")
_RESERVED = frozenset(
    "i home explore search settings intent share hashtag messages notifications compose login signup tos privacy about jobs".split()
)


class PostRef(NamedTuple):
    id: str
    username: Optional[str]
    url: str


def _x_path(value: str) -> Optional[List[str]]:
    try:
        parts = urlsplit(value if re.match(r"https?://", value, re.I) else "https://" + value)
        host = parts.hostname or ""
    except ValueError:
        return None
    return [p for p in parts.path.split("/") if p] if _HOST.fullmatch(host) else None


def parse_post_url(value: Union[int, str]) -> Optional[PostRef]:
    """Read a post link (or a bare ID). Returns PostRef(id, username, url) or None."""
    s = str(value).strip()
    if re.fullmatch(r"[0-9]{1,19}", s):
        return PostRef(s, None, f"https://x.com/i/status/{s}")
    parts = _x_path(s)
    if not parts:
        return None
    i = next((n for n, p in enumerate(parts) if p in ("status", "statuses")), 0)
    if i < 1 or i + 1 >= len(parts) or not re.fullmatch(r"[0-9]{1,19}", parts[i + 1]):
        return None
    username = parts[0] if parts[0] != "i" and _NAME.fullmatch(parts[0]) else None
    return PostRef(parts[i + 1], username, f"https://x.com/{username or 'i'}/status/{parts[i + 1]}")


def parse_username(value: str) -> Optional[str]:
    """"@name", "name" or a profile/post link -> "name", or None."""
    s = value.strip()
    s = s[1:] if s.startswith("@") else s
    if _NAME.fullmatch(s):
        return s
    parts = _x_path(s)
    first = parts[0] if parts else ""
    return first if _NAME.fullmatch(first) and first.lower() not in _RESERVED else None


def intent_url(text: str = "", url: str = "", via: str = "", hashtags: Union[str, Iterable[str]] = ()) -> str:
    """Link that opens the X composer with the text filled in. The reader still has to press Post."""
    tags = hashtags.split(",") if isinstance(hashtags, str) else hashtags
    joined = ",".join(t for t in (str(t).strip().lstrip("#") for t in tags) if t)
    fields = [("text", text), ("url", url), ("via", via.lstrip("@")), ("hashtags", joined)]
    query = "&".join(f"{k}={quote(v, safe=chr(33) + chr(39) + '()*~')}" for k, v in fields if v)
    return "https://x.com/intent/tweet" + (f"?{query}" if query else "")


# ---------- Text ----------

_PIC = "[" + "".join(chr(a) if a == b else f"{chr(a)}-{chr(b)}" for a, b in PICTOGRAPHIC) + "]"
_MOD = "(?:\ufe0f|[\U0001f3fb-\U0001f3ff])?"
_EMOJI_SRC = (
    "[#*0-9]\ufe0f?\u20e3|[\U0001f1e6-\U0001f1ff]{2}|"
    f"(?![\u00a9\u00ae](?!\ufe0f)){_PIC}{_MOD}(?:[\U000e0020-\U000e007f]+|(?:\u200d{_PIC}{_MOD})*)"
)
_EMOJI = re.compile(_EMOJI_SRC)
_UNIT = re.compile(f"{_EMOJI_SRC}|.", re.S)

_L = "a-z0-9\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
_PC = _L + "\u0400-\u04ff" + r"!*';:=+,.$/%#\[\]\-" + "\u2013" + r"_~@|&"
_PATH = rf"(?:[{_PC}]*(?:\([^\s()]*\)[{_PC}]*)*(?:[{_L}" + "\u0400-\u04ff" + r"=_#/+\-]|\([^\s()]*\)))"
_URL = re.compile(
    "(?<![A-Za-z0-9@\uff20$#\uff03])"
    rf"(?:(https?://)(?:[{_L}](?:[{_L}_-]*[{_L}])?\.)+|(?:[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?\.)+)(?:{TLDS})(?![a-z0-9@+-])"
    rf"(?::[0-9]+)?(?:/{_PATH}?)?(?:\?[a-z0-9!?*'@();:&=+$/%#\[\]\-_.,~|]*[a-z0-9\-_&=#/])?",
    re.I | re.A,
)


def _urls(text: str) -> List["re.Match[str]"]:
    return [m for m in _URL.finditer(text) if m.group(1) or not (m.start() and text[m.start() - 1] in "-_./")]


def _light(c: int) -> bool:
    return c <= 0x10FF or 0x2000 <= c <= 0x200D or 0x2010 <= c <= 0x201F or 0x2032 <= c <= 0x2037


def _plain_length(text: str) -> int:
    rest, emoji = _EMOJI.subn("", text)
    return emoji * 2 + sum(1 if _light(ord(ch)) else 2 for ch in rest)


def weighted_length(text: str) -> int:
    """Length the way X counts it: links are 23, emoji and CJK characters are 2, most other characters are 1."""
    t = unicodedata.normalize("NFC", text)
    total = last = 0
    for m in _urls(t):
        total += _plain_length(t[last:m.start()]) + URL_LENGTH
        last = m.end()
    return total + _plain_length(t[last:])


def remaining(text: str, limit: int = MAX_POST_LENGTH) -> int:
    return limit - weighted_length(text)


def is_valid_length(text: str, limit: int = MAX_POST_LENGTH) -> bool:
    return bool(text.strip()) and weighted_length(text) <= limit


def _hard_split(word: str, limit: int) -> List[str]:
    out, cur = [], ""
    for unit in _UNIT.findall(word):
        if cur and weighted_length(cur + unit) > limit:
            out.append(cur)
            cur = unit
        else:
            cur += unit
    return out + [cur] if cur else out


def _pack(text: str, limit: int) -> List[str]:
    out: List[str] = []
    cur = ""

    def join(piece: str, glue: str) -> bool:
        nonlocal cur
        joined = cur + glue + piece if cur else piece
        if weighted_length(joined) > limit:
            return False
        cur = joined
        return True

    def flush() -> None:
        nonlocal cur
        if cur:
            out.append(cur)
        cur = ""

    for para in filter(None, (p.strip() for p in re.split(r"\n\s*\n", text))):
        if join(para, "\n\n"):
            continue
        flush()
        if join(para, ""):
            continue
        for line in filter(None, (ln.strip() for ln in para.split("\n"))):
            glue = "\n"
            for sentence in re.sub("([.!?\u2026\u3002][)\"'\u201d\u2019]*)\\s+", "\\1\n", line).split("\n"):
                if join(sentence, glue):
                    glue = " "
                    continue
                flush()
                glue = " "
                if join(sentence, ""):
                    continue
                for word in sentence.split():
                    if join(word, " "):
                        continue
                    flush()
                    if join(word, ""):
                        continue
                    *full, cur = _hard_split(word, limit)
                    out.extend(full)
    flush()
    return out


_LABELS = {"slash": "{i}/{n}", "paren": "({i}/{n})", "open": "{i}/"}


def split_thread(text: str, limit: int = MAX_POST_LENGTH, numbering: str = "slash", position: str = "end") -> List[str]:
    """Split long text into posts. Breaks between paragraphs, then sentences, then words.

    numbering: "slash" (1/5), "paren" ((1/5)), "open" (1/) or "none". position: "end" or "start".
    """
    if numbering != "none" and numbering not in _LABELS:
        raise ValueError(f"Unknown numbering: {numbering}")
    if limit < 30:
        raise ValueError("limit must be 30 or more.")
    t = unicodedata.normalize("NFC", re.sub(r"\r\n?", "\n", text)).strip()
    if not t:
        return []
    if weighted_length(t) <= limit:
        return [t]
    if numbering == "none":
        return _pack(t, limit)
    label = _LABELS[numbering]
    digits = 1
    while True:
        biggest = 10 ** digits - 1
        parts = _pack(t, limit - len(label.format(i=biggest, n=biggest)) - 1)
        if len(parts) <= biggest:
            tags = [label.format(i=i, n=len(parts)) for i in range(1, len(parts) + 1)]
            return [f"{g} {p}" if position == "start" else f"{p} {g}" for g, p in zip(tags, parts)]
        digits += 1


def extract_urls(text: str) -> List[str]:
    return [m.group(0) for m in _urls(text)]


def _without_urls(text: str) -> str:
    out, last = "", 0
    for m in _urls(text):
        out += text[last:m.start()] + " "
        last = m.end()
    return out + text[last:]


_MENTION = re.compile(
    "(?<![A-Za-z0-9_!#$%&*@\uff20])[@\uff20]([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_@\uff20\u00c0-\u024f]|://)"
)


def extract_mentions(text: str) -> List[str]:
    """Usernames without the @, in order, repeats kept."""
    return _MENTION.findall(_without_urls(text))


def _tag_char(ch: str) -> bool:
    cat = unicodedata.category(ch)
    return ch == "_" or cat[0] in "LM" or cat == "Nd"


def extract_hashtags(text: str) -> List[str]:
    """Hashtags without the #, in order, repeats kept. A tag needs at least one letter."""
    t = _without_urls(text)
    out = []
    for m in re.finditer("[#\uff03](?![\ufe0f\u20e3])", t):
        if m.start() and (_tag_char(t[m.start() - 1]) or t[m.start() - 1] == "&"):
            continue
        end = m.end()
        while end < len(t) and _tag_char(t[end]):
            end += 1
        tag = t[m.end():end]
        if any(unicodedata.category(c)[0] in "LM" for c in tag) and t[end:end + 1] not in ("#", "\uff03") and t[end:end + 3] != "://":
            out.append(tag)
    return out


# ---------- Metrics ----------


def engagement_rate(
    likes: float = 0, reposts: float = 0, replies: float = 0, quotes: float = 0, bookmarks: float = 0,
    impressions: Optional[float] = None, followers: Optional[float] = None,
) -> Optional[float]:
    """Engagements as a percentage of impressions (or followers). None when there is nothing to divide by."""
    base = impressions if impressions is not None else followers
    return (likes + reposts + replies + quotes + bookmarks) / base * 100 if base and base > 0 else None
