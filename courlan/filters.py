"""
Bundles functions needed to target text content and validate the input.
"""

import logging
import re
import warnings
from urllib.parse import SplitResult, parse_qsl, urlsplit

from .hosts import _canonical_ip, _unicode_host
from .hosts import _split_port as _split_hostport
from .langcodes import ISO_LANGS, langcodes_score
from .settings import ALLOWED_PARAMS
from .urlutils import _strip_trailing_dot

LOGGER = logging.getLogger(__name__)


PROTOCOLS = {"http", "https"}

# cheap char gate for IP literals, before the exact _canonical_ip() check
IP_SET = frozenset("0123456789abcdef.:")

# https://github.com/python-validators/validators/blob/master/src/validators/domain.py
VALID_DOMAIN_PORT = re.compile(
    # First character of the domain
    r"^(?:[a-zA-Z0-9]"
    # Sub domain + hostname
    + r"(?:[a-zA-Z0-9-_]{0,61}[A-Za-z0-9])?\.)"
    # First 61 characters of the gTLD
    + r"+[A-Za-z0-9][A-Za-z0-9-_]{0,61}"
    # Last character of the gTLD
    + r"[A-Za-z]"
    # Port number
    + r"(\:(6553[0-5]|655[0-2][0-9]|65[0-4][0-9]{2}|"
    + r"6[0-4][0-9]{3}|[1-5][0-9]{4}|[1-9][0-9]{0,3}))?$",
    re.IGNORECASE,
)

# content filters
# feeds + blogspot, at the end of the path and with any number of slashes
FEED_FILTER = re.compile(r"(?:/(?:feed|rss)|_archive\.html)/*$")
SITE_STRUCTURE = re.compile(
    # wordpress
    r"/(?:wp-(?:admin|content|includes|json|themes)|"
    r"paged?|seite|search|suche|gall?er[a-z]{1,2}|labels|"
    r"archives|uploads|modules|attachment|oembed)/|"
    # wordpress + short URL, a query or a fragment is not a tag name
    r"[/_-](?:tags?|schlagwort|[ck]ategor[a-z]{1,2}|[ck]at|auth?or|user)/[^/?#]+(?:[?#]|/?$)",
    re.IGNORECASE,
)
# mixed/blogspot dates
SITE_DATES = re.compile(r"[^0-9]/[0-9]+/[0-9]+/$|[^0-9]/(?:19|20)[0-9]{2}/$")
IMAGE_MARKER = re.compile(r"[/-](img|jpg|png)(\b|_)", re.IGNORECASE)
FILE_EXTENSION = re.compile(
    r"\.(atom|json|css|xml|js|jpg|jpeg|png|svg|gif|tiff|pdf|ogg|mp3|m4a|aac|"
    r"avi|mp4|mov|web[mp]|flv|ico|pls|zip|tar|gz|iso|swf|woff|eot|ttf)\b",
    re.IGNORECASE,
)
FILE_TYPE = re.compile(
    FILE_EXTENSION.pattern + "|" + IMAGE_MARKER.pattern, re.IGNORECASE
)  # (?=[&?])
ADULT_AND_VIDEOS = re.compile(
    r"[/_-](?:bild-?kontakte|fick|gangbang|incest|live-?cams?|live-?chat|"
    r"porno?|sexcam|sexyeroti[ck]|swinger|x{3})\b",
    re.IGNORECASE,
)

# language filter
PATH_LANG_START = re.compile(
    r"https?://[^/?#]*/([a-z]{2}(?:[_-][a-z]{2})?)(?:[/?#]|$)", re.IGNORECASE
)
PATH_LANG_SEGMENT = re.compile(r"[a-z]{2}(?:[_-][a-z]{2})?", re.IGNORECASE)
HOST_LANG_FILTER = re.compile(
    r"https?://([a-z]{2})\.(?:[^.]{4,})\.(?:[^.]+)(?:\.[^.]+)?(?:/|$)", re.IGNORECASE
)

# navigation/crawls
NAVIGATION_FILTER = re.compile(
    r"[/_-](archives|auth?or|[ck]at|category|kategorie|paged?|schlagwort|seite|tags?|topics?|user)/|\?p=[0-9]+",
    re.IGNORECASE,
)
NOTCRAWLABLE = re.compile(
    r"/([ck]onta[ck]t|datenschutzerkl(?:.|%[0-9a-f]{2}){1,2}rung|login|impressum|imprint)(\.[a-z]{3,4})?/?$|/login\?|"
    r"/(javascript:|mailto:|tel\.?:|whatsapp:)",
    re.IGNORECASE,
)
# |/(www\.)?(facebook\.com|google\.com|instagram\.com|twitter\.com)/
INDEX_PAGE_FILTER = re.compile(
    r".{0,5}/(default|home|index)(\.[a-z]{3,5})?/?$", re.IGNORECASE
)

# document types
EXTENSION_REGEX = re.compile(r"\.[a-z]{2,5}$")
# https://en.wikipedia.org/wiki/List_of_file_formats#Web_page
WHITELISTED_EXTENSIONS = {
    ".adp",
    ".amp",
    ".asp",
    ".aspx",
    ".cfm",
    ".cgi",
    ".do",
    ".htm",
    ".html",
    ".htx",
    ".jsp",
    ".mht",
    ".mhtml",
    ".php",
    ".php3",
    ".php4",
    ".php5",
    ".phtml",
    ".pl",
    ".shtml",
    ".stm",
    ".txt",
    ".xhtml",
    ".xml",
}
# real top-level domains among them
HOST_EXTENSIONS = WHITELISTED_EXTENSIONS - {".do", ".pl"}
HOMEPAGE_EXTENSIONS = WHITELISTED_EXTENSIONS - {".txt", ".xml"}
HOMEPAGE_EXCLUDED_PARAMS = ALLOWED_PARAMS | {
    "author",
    "cat",
    "category",
    "q",
    "query",
    "s",
    "search",
    "tag",
}
_HOMEPAGE_FILE_RE = re.compile(
    r"^(?:default|home|homepage|index)(\.[a-z0-9]{2,5})?$", re.IGNORECASE
)
_LOCALE_SEGMENT_RE = re.compile(
    r"^([a-z]{2})(?:[_-](?:[a-z]{2}|[a-z]{4}))?$", re.IGNORECASE
)


def basic_filter(url: str) -> bool:
    "Filter URLs based on basic formal characteristics."
    return bool(url[:4].lower() == "http" and 10 <= len(url) < 500)


def _valid_port(tail: str) -> bool:
    "Port 1-65535 with no leading zero (mirrors VALID_DOMAIN_PORT's [1-9]... rule)."
    return bool(tail) and tail[:1] != "0" and tail.isdigit() and int(tail) < 65536


def _split_port(value: str) -> tuple[str, str]:
    """Split a trailing valid port off a host, else return the host unchanged.
    Not hosts._split_port: the IDNA codec would fold a fullwidth port (:８０)."""
    host, sep, port = value.rpartition(":")
    return (host, port) if sep and _valid_port(port) else (value, "")


def domain_filter(domain: str) -> bool:
    "Find invalid domain/host names."
    # FQDN absolute form ("example.com.") is valid; extract_domain already strips it
    domain = _strip_trailing_dot(domain)
    # no valid FQDN exceeds the DNS length limit
    if len(domain) > 253:
        return False
    # Bracketed IPv6 netloc from urlsplit: [addr] or [addr]:port
    if domain.startswith("["):
        end = domain.find("]")
        if end == -1:
            return False
        host, rest = domain[1:end], domain[end + 1 :]
        if not _canonical_ip(host):
            return False
        return not rest or (rest.startswith(":") and _valid_port(rest[1:]))
    # IP literal, or IPv4 with a port (a port-bearing host is still all-IP_SET)
    if all(c in IP_SET for c in domain):
        if _canonical_ip(domain):
            return True
        head, port = _split_port(domain)
        if port and _canonical_ip(head):
            return True

    # malformed domains: retry against the punycode form before rejecting
    if not VALID_DOMAIN_PORT.match(domain):
        # the port is not part of the IDNA encoding
        host, port = _split_port(domain)
        # stdlib codec as validator, the raw punycode one accepts anything
        try:
            ascii_domain = host if host.isascii() else host.encode("idna").decode()
        except UnicodeError:
            return False
        if port:
            ascii_domain = f"{ascii_domain}:{port}"
        if not VALID_DOMAIN_PORT.match(ascii_domain):
            return False

    # unsuitable content: a file type as top-level label, real TLDs included (.mov, .zip),
    # or an image marker anywhere (cdn-img.example.org)
    if FILE_EXTENSION.search(domain[domain.rfind(".") :]) or IMAGE_MARKER.search(
        domain
    ):
        return False

    # page extensions as top-level label, except the real TLDs .do and .pl
    extension_match = EXTENSION_REGEX.search(domain.lower())
    return not extension_match or extension_match[0] not in HOST_EXTENSIONS


def extension_filter(urlpath: str) -> bool:
    "Filter based on file extension."
    extension_match = EXTENSION_REGEX.search(urlpath.lower())
    return not extension_match or extension_match[0] in WHITELISTED_EXTENSIONS


def lang_filter(
    url: str,
    language: str | None = None,
    strict: bool = False,
    trailing_slash: bool | None = None,
) -> bool:
    """Heuristics targeting internationalization and linguistic elements based on a score.
    trailing_slash is deprecated and has no effect."""
    if trailing_slash is not None:
        warnings.warn(
            "lang_filter: trailing_slash is deprecated and has no effect",
            DeprecationWarning,
            stacklevel=2,
        )
    if language is None:
        return True
    score = 0
    # first test: internationalization cues in the URL path, if it starts with one
    if match := PATH_LANG_START.match(url):
        path = url[match.start(1) :].partition("?")[0].partition("#")[0]
        codes = [s for s in path.split("/") if PATH_LANG_SEGMENT.fullmatch(s)]
        # skip if there are too many candidates: > 2
        if len(codes) <= 2:
            score += sum(langcodes_score(language, code) for code in codes)
    # second test: prepended language cue in the host subdomain
    if strict and (match := HOST_LANG_FILTER.match(url)):
        score += langcodes_score(language, match[1])
    return score >= 0


def path_filter(urlpath: str, query: str) -> bool:
    "Filters based on URL path: index page, imprint, etc."
    if NOTCRAWLABLE.search(urlpath):
        return False
    return bool(not INDEX_PAGE_FILTER.match(urlpath) or query)


def type_filter(url: str, strict: bool = False, with_nav: bool = False) -> bool:
    """Make sure the target URL is from a suitable type (HTML page with primarily text).
    Strict: Try to filter out other document types, spam, video and adult websites."""
    return not (
        # feeds: on the path only, query and fragment cannot hold one
        (
            ("feed" in url or "rss" in url or "_archive.html" in url)
            and FEED_FILTER.search(url.partition("?")[0].partition("#")[0])
        )
        or
        # website structure
        (
            (SITE_STRUCTURE.search(url) or (url[-1:] == "/" and SITE_DATES.search(url)))
            and (not with_nav or not is_navigation_page(url))
        )
        or
        # type (also hidden in parameters), videos, adult content
        (strict and (FILE_TYPE.search(url) or ADULT_AND_VIDEOS.search(url)))
    )


def validate_url(url: str | None) -> tuple[bool, SplitResult | None]:
    "Parse and validate the input."
    if not isinstance(url, str):
        return False, None
    try:
        parsed_url = urlsplit(url.strip())
    except ValueError:
        return False, None

    if parsed_url.scheme not in PROTOCOLS:
        return False, None

    # plausibility checks, on the host as check_url outputs it
    netloc = parsed_url.netloc
    hostport = _strip_trailing_dot(netloc.rpartition("@")[2]).lower()
    host = _unicode_host(_split_hostport(hostport)[0])
    if (
        len(host) < 4
        or (host.startswith("www.") and len(host) < 8)
        # "exa mple.org" is not "example.org", "%" leaves templates and garbage
        or " " in netloc
        or "%" in hostport
        # reject dotless/colonless hosts (e.g. "1234", "localhost")
        or ("." not in hostport and ":" not in hostport)
    ):
        return False, None

    return True, parsed_url


def is_valid_url(url: str | None) -> bool:
    "Determine if a given string is a valid URL."
    return validate_url(url)[0]


def is_navigation_page(url: str) -> bool:
    """Determine if the URL is related to navigation and overview pages
    rather than content pages, e.g. /page/1 vs. article page."""
    return bool(NAVIGATION_FILTER.search(url))


def is_not_crawlable(url: str) -> bool:
    """Run tests to check if the URL may lead to deep web or pages
    generally not usable in a crawling context."""
    return bool(NOTCRAWLABLE.search(url))


def is_homepage(url: str) -> bool:
    """Determine if a given URL is possibly the homepage of a website.

    Recognizes root paths (``/``), common root index/home filenames
    (e.g. ``/index.php``, ``/default.aspx``, ``/home/``), and single
    language/locale root prefixes (e.g. ``/en/``, ``/en-us/index.html``).
    Non-content query parameters (such as tracking or arbitrary tokens like
    ``/index.php?abc=d``) are tolerated, while content-identifying or search
    query parameters (e.g. ``id``, ``p``, ``page``, ``q``, ``s``) and
    hash-routed subpaths (e.g. ``/#/about``) return ``False``.
    """
    if not isinstance(url, str):
        return False
    stripped = url.strip()
    if not stripped:
        return False
    try:
        parsed = urlsplit(stripped)
    except ValueError:
        return False

    if parsed.scheme and parsed.scheme.lower() not in PROTOCOLS:
        return False
    if parsed.scheme == "" and not parsed.netloc and not parsed.path.startswith("/"):
        return False

    # Hash-routed SPA subpaths (e.g. /#/about or /#!/post/1) are not homepages;
    # plain document anchors (#top) and root hashes (#/, #!/) remain eligible.
    if parsed.fragment:
        frag = (
            parsed.fragment[1:] if parsed.fragment.startswith("!") else parsed.fragment
        )
        if frag.startswith("/") and frag.strip("/"):
            return False

    if parsed.query and any(
        key.lower() in HOMEPAGE_EXCLUDED_PARAMS
        for key, _ in parse_qsl(parsed.query, keep_blank_values=True)
    ):
        return False

    segments = [seg for seg in parsed.path.split("/") if seg]
    if not segments:
        return True

    if len(segments) > 2:
        return False

    if len(segments) == 2:
        locale_match = _LOCALE_SEGMENT_RE.match(segments[0])
        if not locale_match or locale_match[1].lower() not in ISO_LANGS:
            return False
        target = segments[1]
    else:
        # Single segment: either a language/locale root (/en/, /en-us) or an index filename
        locale_match = _LOCALE_SEGMENT_RE.match(segments[0])
        if locale_match and locale_match[1].lower() in ISO_LANGS:
            return True
        target = segments[0]

    file_match = _HOMEPAGE_FILE_RE.match(target)
    if not file_match:
        return False
    ext = file_match[1]
    return ext is None or ext.lower() in HOMEPAGE_EXTENSIONS
