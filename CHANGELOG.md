# Changelog

All notable changes to `scrapier-youtube-search-full` are recorded here.
This project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `youtube-search-full` endpoint.

### Added

- `YoutubeSearchFull` and `AsyncYoutubeSearchFull`, with identical surfaces.
- `search_full`, `iter_search_full` and `search_full_page`, bounded by `max_items` and `max_pages`, with a repeated-cursor guard so a server that re-serves a cursor cannot bill an endless loop.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-youtube-search-full` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `query` for the wire's `queries`.
- `is_hd` for the wire's `isHD`.
- `is_4k` for the wire's `is4K`.
- `is_live` for the wire's `isLive`.
- `has_subtitles` for the wire's `hasSubtitles`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **``max_results_streams`` defaults to 0.** Live streams are excluded
from a default search, which is easy to miss when a query that obviously
has streams returns none.

- **``details_fetched`` is the field to check before trusting the
engagement numbers.** With ``fetch_metadata`` on the server loads each
watch page; when that fails the row still arrives from the search card,
without ``likes``, ``tags`` or ``commentsCount``.

- **Field names mix camelCase and snake_case in the same row.**
``viewCount`` and ``view_count`` are both present, as are
``channelName`` and ``channel_name``. The camelCase ones come from
YouTube's payload and the snake_case ones from the server's tidying;
they agree.

- **The four boolean filters use camelCase on the wire** (``isHD``,
``is4K``, ``isLive``, ``hasSubtitles``). This client exposes them as
``is_hd``, ``is_4k``, ``is_live`` and ``has_subtitles``; the wire names
are kept in ``_params.py``.

- **Both ``fetch_metadata`` and ``download_subtitles`` are on by
default**, which makes a search request do a lot of work per result.
Turn both off for a fast, cheap title-and-URL sweep.

[0.1.0]: https://github.com/devscraper-007/scrapier-youtube-search-full/releases/tag/v0.1.0
