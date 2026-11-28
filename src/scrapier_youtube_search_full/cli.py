"""Command-line front end: ``scrapier-youtube-search-full ...``.

Prints JSON on stdout and nothing else, so it composes with ``jq`` and
with shell pipelines.

The API key comes from ``$SCRAPIER_API_KEY`` or ``--api-key``.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Iterable, Optional, Sequence

from ._version import __version__
from .client import YoutubeSearchFull
from .errors import APIError, ConfigurationError, ScrapierError

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_API = 3

#: Global options, and what they are when nobody passes them. Each is
#: declared with SUPPRESS so an unset flag writes nothing.
_GLOBAL_DEFAULTS = {
    "api_key": None,
    "base_url": None,
    "timeout": 120.0,
    "jsonl": False,
    "indent": 2,
}


def _add_global_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--api-key", default=argparse.SUPPRESS,
        help="Scrapier API key (default: $SCRAPIER_API_KEY)",
    )
    parser.add_argument("--base-url", default=argparse.SUPPRESS,
                        help="Override the API root")
    parser.add_argument(
        "--timeout", type=float, default=argparse.SUPPRESS,
        help="Read timeout, seconds",
    )
    parser.add_argument(
        "--jsonl", action="store_true", default=argparse.SUPPRESS,
        help="One JSON object per line",
    )
    parser.add_argument(
        "--indent", type=int, default=argparse.SUPPRESS,
        help="JSON indent (0 for compact)",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scrapier-youtube-search-full",
        description=(
            "Search YouTube with filters, metadata and transcripts in "
            "one call."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"scrapier-youtube-search-full {__version__}",
    )
    _add_global_options(parser)
    parser.add_argument(
        "query",
        help="The search query.",
    )
    parser.add_argument(
        "--max-results-video", type=int,
        help="How many videos to gather. Defaults to 20.",
    )
    parser.add_argument(
        "--max-results-shorts", type=int,
        help="How many shorts to gather. Defaults to 10.",
    )
    parser.add_argument(
        "--max-results-streams", type=int,
        help=(
            "How many live streams to gather. Defaults to 0, so streams "
            "are excluded unless you ask for them."
        ),
    )
    parser.add_argument(
        "--sort-by",
        help="Order the results. Defaults to relevance.",
    )
    parser.add_argument(
        "--upload-date",
        help="Restrict to videos uploaded within a window.",
    )
    parser.add_argument(
        "--duration",
        help="Restrict by video length.",
    )
    parser.add_argument(
        "--country",
        help="Country for the search. Defaults to US.",
    )
    parser.add_argument(
        "--language",
        help="Interface language. Defaults to en.",
    )
    parser.add_argument(
        "--fetch-metadata", dest="fetch_metadata",
        action="store_const", const=True,
        help=(
            "Load each result's watch page for the full metadata -- "
            "likes, comment count, tags, category. On by default, and "
            "the reason rows are this wide."
        ),
    )
    parser.add_argument(
        "--no-fetch-metadata", dest="fetch_metadata",
        action="store_const", const=False,
        help="Turn fetch metadata off",
    )
    parser.add_argument(
        "--download-subtitles", dest="download_subtitles",
        action="store_const", const=True,
        help=(
            "Fetch each result's transcript in the same call. On by "
            "default."
        ),
    )
    parser.add_argument(
        "--no-download-subtitles", dest="download_subtitles",
        action="store_const", const=False,
        help="Turn download subtitles off",
    )
    parser.add_argument(
        "--subtitles-language",
        help="Transcript language. Defaults to en.",
    )
    parser.add_argument(
        "--subtitles-format",
        help="Transcript format. Defaults to srt.",
    )
    parser.add_argument(
        "--is-hd", dest="is_hd",
        action="store_const", const=True,
        help="Only HD results.",
    )
    parser.add_argument(
        "--no-is-hd", dest="is_hd",
        action="store_const", const=False,
        help="Turn is hd off",
    )
    parser.add_argument(
        "--is-4k", dest="is_4k",
        action="store_const", const=True,
        help="Only 4K results.",
    )
    parser.add_argument(
        "--no-is-4k", dest="is_4k",
        action="store_const", const=False,
        help="Turn is 4k off",
    )
    parser.add_argument(
        "--is-live", dest="is_live",
        action="store_const", const=True,
        help="Only results that are live right now.",
    )
    parser.add_argument(
        "--no-is-live", dest="is_live",
        action="store_const", const=False,
        help="Turn is live off",
    )
    parser.add_argument(
        "--has-subtitles", dest="has_subtitles",
        action="store_const", const=True,
        help="Only results with subtitles.",
    )
    parser.add_argument(
        "--no-has-subtitles", dest="has_subtitles",
        action="store_const", const=False,
        help="Turn has subtitles off",
    )
    parser.add_argument("--max-items", type=int,
                        help="Stop after this many rows")
    parser.add_argument("--max-pages", type=int,
                        help="Stop after this many requests")
    return parser


def _utf8_stdout() -> Any:
    """stdout, forced to UTF-8.

    Scraped text arrives in every script there is. On Windows a
    redirected stdout defaults to the ANSI codepage: the JSON would come
    out mojibake, or the write would fail outright. Reconfiguring is
    best-effort - a stream that does not support it is used as is.
    """
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):  # pragma: no cover - platform dependent
            pass
    return stream


def _dump(rows: Any, *, jsonl: bool, indent: int) -> None:
    out = _utf8_stdout()
    if jsonl and isinstance(rows, list):
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        return
    out.write(json.dumps(rows, ensure_ascii=False, indent=indent or None) + "\n")


def _opts(args: argparse.Namespace, names: Iterable[str]) -> Dict[str, Any]:
    """Collect the options that were actually set.

    ``False`` is meaningful on this endpoint's switches, so it is kept
    while ``None`` is dropped.
    """
    out: Dict[str, Any] = {}
    for name in names:
        value = getattr(args, name, None)
        if value is not None:
            out[name] = value
    return out


_OPTIONS = (
    "max_results_video",
    "max_results_shorts",
    "max_results_streams",
    "sort_by",
    "upload_date",
    "duration",
    "country",
    "language",
    "fetch_metadata",
    "download_subtitles",
    "subtitles_language",
    "subtitles_format",
    "is_hd",
    "is_4k",
    "is_live",
    "has_subtitles",
    "max_items",
    "max_pages",
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for the ``scrapier-youtube-search-full`` console script."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    for name, fallback in _GLOBAL_DEFAULTS.items():
        if not hasattr(args, name):
            setattr(args, name, fallback)

    try:
        with YoutubeSearchFull(
            args.api_key, base_url=args.base_url, timeout=args.timeout
        ) as client:
            rows = client.search_full(
                getattr(args, "query"),
                **_opts(args, _OPTIONS),
            )
    except ConfigurationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except APIError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_API
    except ScrapierError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_API
    except KeyboardInterrupt:  # pragma: no cover - interactive
        return 130

    _dump(rows, jsonl=args.jsonl, indent=args.indent)
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
