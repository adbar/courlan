# History / Changelog


## Unreleased

- `extract_links()` and `filter_links()`: relative links are resolved against the `<base href>` of the page, as browsers do
- Breaking: new canonical forms, so old `UrlStore` keys of these URLs stop matching: path escapes in upper case, `@`, `+` and `;` written literally (`/@user`, `/+Name`), Wayback Machine URLs keep the `//` of the archived URL, fragments made of params keep their `&` separators (`#v=onepage&q=x`)
- HTML entities are decoded in `extract_links()`, `scrub_url()`, `clean_url()`, `normalize_url()` and `UrlStore`, which fixes the 1.5.0 known issue
- Share links give the embedded URL without the outer params, percent-encoded embedded hosts are decoded
- `extract_links()`: `href` (also `xlink:href`), `rel` and `hreflang` are read as attributes and not inside other values, inner spaces are encoded, `nofollow` and `hreflang` match in any case
- `check_url()`: upper-case schemes and leading spaces pass, a tracker param no longer decides on tag pages, a one-param fragment is tested on its key only (`#tab=source` is kept), file extensions are tested on the final path with `trailing_slash=False`
- `check_url()` logs the step that rejected a URL at debug level
- `validate_url()` rejects hosts with a space or a `%`, and runs its length checks on the host `check_url()` outputs (without userinfo, port or trailing dot, punycode decoded), so that its output passes again
- `extract_domain()` and `is_external()`: `www.gov.uk` gives `gov.uk` again, as in 1.4.0
- Sampling (`sample_urls()`, CLI `--sample`) applies the filters of `check_url()`
- The `language` argument ignores case and region (`EN`, `en_US`), in all functions, `UrlStore` and the CLI `-l`
- `lang=` query values ignore case and region (`EN`, `en-US`, `de_DE`), and values naming another language are now rejected for languages without a `TARGET_LANGS` entry too
- `lang_filter()`: a last path segment counts as a cue (`/da`), the query and fragment no longer do. Its `trailing_slash` argument has no effect anymore and raises a `DeprecationWarning`
- `CITATION.cff` added
- Tests skip the bracket checks on Python patch releases whose `urlsplit` lacks them


## 1.5.0

- Breaking: `extract_links()` returns a list in document order instead of a set, wrap it in `set()` for set operations (#153)
- Breaking: `extract_domain()` follows the ICANN Public Suffix List only, `https://foo.blogspot.com` gives `blogspot.com` (#137)
- Breaking: `normalize_url()` drops the root slash, `https://example.org/` gives `https://example.org` (#147)
- Breaking: CLI `-p`, `-r` and `-d` cannot be used with `--sample`, `-l` now applies to sampling (#149)
- Breaking: `urllib3` 2.8.0 or later required (#147)
- `babel` and `tld` dependencies removed (#137, #139)
- Support for Python 3.15
- New `get_ascii_url()` and `UrlStore.is_known_domain()` (#150)
- More robust URL handling by @binggao1230, @santhreal and @scks1 (#134, #135, #140, #141, #143 to #146, #151)
- Faster and more robust `UrlStore` and CLI, code hardening (#136, #147, #149, #150, #153)
- Documentation on Read the Docs (#138, #148)
- Known issue: fully entity-encoded URLs are no longer decoded (#147)


## 1.4.0

- More robust `FIND_LINKS_REGEX` expression by @danishashko (#130)
- Maintenance: code hardening and modernization, more tests (#124, #125, #127, #131, #132)
- Breaking: `UrlStore()` parameter `trailing` renamed to `trailing_slash`
- Drop support for Python 3.8 and 3.9, 1.3.2 is the last version for them
- `filter_links()` and `load_store()` are now exported at the top level


## 1.3.2

- `UrlStore.get_download_urls()`: `timelimit` removed, fix type hints (#119, 19c580e)
- `extract_links()`: deprecate `base_url` parameter, passing it raises `ValueError`, use `url` instead (#121)
- setup: simplify workflow (#118)


## 1.3.1

- `UrlStore` compression: make bz2 and zlib optional, update pickle protocol (#113)
- `extract_links()`: review and document, add deprecation warning for `base_url` argument (#115)
- maintenance: add `__all__` to `init.py` and lint code (#116)


## 1.3.0

- parsing: validate netloc with port number by @naz-theori in #104
- cleaning: fix handling of apostrophes (#107)
- maintenance: deprecate Python 3.6 & 3.7 (1.2.0 is the last version for them), add `pyproject.toml` setup file (#59, #105)


## 1.2.0

- more compact UrlStore: use bytes instead of str for URL paths (#88)
- UrlStore maintenance: deprecate `timelimit` argument (#101)
- maintenance: simplify code (#103)
- support for Python 3.13


## 1.1.0

- replace `langcodes` by `babel` and use its information on locales (#89, #92)
- simplified and faster code: domain extraction, cleaning, filters and UrlStore (#90, #93, #94, #95)
- UrlStore: better url batches, replace `timelimit` parameter by `time_limit` (#91)
- maintenance: update readme and convert it to markdown (#97)


## 1.0.0

- license change from GPLv3+ to Apache 2.0 (#81)
- UrlStore: `write()` method and `load_store()` function added (#83)
- add parameter `trailing_slash` to keep of discard slashes at the end of URLs (#52)
- maintenance: fix whitespace in `clean_url()` (#77), simplify code (#79)


## 0.9.5

- IRI to URI normalization: encode path, query and fragments (#58, #60)
- normalization: strip common trackers (#65)
- new function `is_valid_url()` (#63)
- hardening of domain filter (#64)


## 0.9.4

- new UrlStore functions: `add_from_html()` (#42), `discard()` (#44), `get_unvisited_domains`
- CLI: removed `--samplesize`, use `--sample` with an integer instead (#54)
- added plausibility filter for domains/hosts (#48)
- speedups and more efficient processing (#47, #49, #50)
- fixed handling of relative URLs with @feltcat in #46
- fixed bugs and ensured compatibility (#41, #43, #51, #56)
- official support for Python 3.12


## 0.9.3

- more efficient URL parsing (#33)
- refined link extraction and link filters (#30, #36)
- more efficient normalization (#32)
- more efficient sampling strategy (#31, #35)
- added meta function to clear LRU caches (#34)
- added parallel option in command-line interface (#37, #39)
- added ``get_unvisited_domains()`` method to ``UrlStore`` (#40)


## 0.9.2

- add blogspot archives to type filter
- maintenance: upgrade ``urllib3`` and review code


## 0.9.1

- network tests: larger throughput
- UrlStore: optional compression of rules (#21), added `reset()` (#22) and `get_all_counts()` methods
- UrlStore fixes: `signal` in #18, `total_url_number`
- updated Readme


## 0.9.0

- hardening of filters and URL parses (#14)
- normalize punicode to unicode
- methods added to `UrlStore`: `get_crawl_delay()`, `print_unvisited_urls()`
- `UrlStore` now triggers exit code 1 when interrupted
- argument added to `extract_links()`: `no_filter`
- code refactoring: simplifications


## 0.8.3

- fixed bug in domain name extraction
- uniform logging parameters


## 0.8.2

- full type hinting
- maintenance: code linted


## 0.8.1

- add type annotations and check with `mypy`
- `url_filter()` function moved from Trafilatura
- code style: use `black`


## 0.8.0

- performance optimizations
- fast track for domain extraction (`extract_domain(url, fast=True)`), now taking subdomains into account


## 0.7.2

- UrlStore: threading lock and convenience functions added


## 0.7.1

- bug in sampling fixed
- UrlStore: validation by default


## 0.7.0

- UrlStore class added: data store containing URLs with relevant information
- code cleaning and maintenance (bugs, simplification)


## 0.6.0

- reviewed code base: simplicity and execution speed
- dropped support for Python 3.5


## 0.5.0

- more complex language heuristics, use langcodes
- extended blacklists and whitelists
- more precise filters and more efficient code
- support for Python 3.10


## 0.4.2

- enhanced cleaning
- fixed language filter


## 0.4.1

- keep trailing slashes to avoid redirection
- fixes: normalization and crawlable URLs


## 0.4.0

- URL manipulation tools added: extract parts, fix relative URLs
- filters added: language, navigation and crawls
- more robust link handling and extraction
- removed support for Python 3.4


## 0.3.1

- improve filter precision


## 0.3.0

- reduced dependencies: replace requests with bare urllib3, and tldextract with tld for Python 3.6 upwards
- better path and fragment normalization


## 0.2.3

- Python 3.9 compatibility
- Simplified imports
- Bug fixes


## 0.2.2

- English and German language filters
- Function to detect external links
- Support for domain blacklisting 


## 0.2.1

- Less aggressive strict filters
- CLI bug fixed


## 0.2.0

- Cleaner and more efficient filtering
- Helper functions to scrub, clean and normalize
- Removed two dependencies with more extensive usage of urllib.parse


## 0.1.0

- Cleaning and filtering targeting non-spam HTML pages with primarily text
- URL validation
- Sampling by domain name
- Command-line interface (CLI) and Python tool
