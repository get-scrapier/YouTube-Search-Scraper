"""Request payload builders, shared by the sync and async clients.

The method signatures are duplicated between the two clients on purpose
- that is the public surface, and editors need it spelled out - but the
payload each one sends is built here exactly once, so the two can never
drift apart.

Every client-argument to wire-parameter rename lives in this module and
nowhere else:

* ``query`` -> ``queries``
* ``is_hd`` -> ``isHD``
* ``is_4k`` -> ``is4K``
* ``is_live`` -> ``isLive``
* ``has_subtitles`` -> ``hasSubtitles``
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Union

from ._http import normalize_inputs as _inputs
from .errors import ScrapierError

__all__ = ["require", "build", "bulk_build"]


def require(value: Any, cursor: Optional[str], method_name: str) -> None:
    """Fail early when the input is missing and there is no cursor.

    Raising beats sending a request that is certain to come back 400: a
    rejected request still costs a round trip and reads like a server
    fault.
    """
    if not value and not cursor:
        raise ScrapierError(
            f"{method_name}() needs query (or a cursor)."
        )


def build(
    query: Any = None,
    max_results_video: Optional[int] = None,
    max_results_shorts: Optional[int] = None,
    max_results_streams: Optional[int] = None,
    sort_by: Optional[str] = None,
    upload_date: Optional[str] = None,
    duration: Optional[str] = None,
    country: Optional[str] = None,
    language: Optional[str] = None,
    fetch_metadata: Optional[bool] = None,
    download_subtitles: Optional[bool] = None,
    subtitles_language: Optional[str] = None,
    subtitles_format: Optional[str] = None,
    is_hd: Optional[bool] = None,
    is_4k: Optional[bool] = None,
    is_live: Optional[bool] = None,
    has_subtitles: Optional[bool] = None,
    cursor: Optional[str] = None,
    use_proxy: Optional[bool] = None,
    raw_data: Optional[bool] = None,
) -> Dict[str, Any]:
    """The payload for one page."""
    return {
        "queries": query,
        "max_results_video": max_results_video,
        "max_results_shorts": max_results_shorts,
        "max_results_streams": max_results_streams,
        "sort_by": sort_by,
        "upload_date": upload_date,
        "duration": duration,
        "country": country,
        "language": language,
        "fetch_metadata": fetch_metadata,
        "download_subtitles": download_subtitles,
        "subtitles_language": subtitles_language,
        "subtitles_format": subtitles_format,
        "isHD": is_hd,
        "is4K": is_4k,
        "isLive": is_live,
        "hasSubtitles": has_subtitles,
        "cursor": cursor,
        "use_proxy": use_proxy,
        "raw_data": raw_data,
    }


def bulk_build(
    queries: Union[Any, Sequence[Any]],
    max_results_video: Optional[int] = None,
    max_results_shorts: Optional[int] = None,
    max_results_streams: Optional[int] = None,
    sort_by: Optional[str] = None,
    upload_date: Optional[str] = None,
    duration: Optional[str] = None,
    country: Optional[str] = None,
    language: Optional[str] = None,
    fetch_metadata: Optional[bool] = None,
    download_subtitles: Optional[bool] = None,
    subtitles_language: Optional[str] = None,
    subtitles_format: Optional[str] = None,
    is_hd: Optional[bool] = None,
    is_4k: Optional[bool] = None,
    is_live: Optional[bool] = None,
    has_subtitles: Optional[bool] = None,
    max_items: Optional[int] = None,
    use_proxy: Optional[bool] = None,
) -> Dict[str, Any]:
    """The payload for one v1 job submission."""
    return {
        "queries": _inputs(queries),
        "max_results_video": max_results_video,
        "max_results_shorts": max_results_shorts,
        "max_results_streams": max_results_streams,
        "sort_by": sort_by,
        "upload_date": upload_date,
        "duration": duration,
        "country": country,
        "language": language,
        "fetch_metadata": fetch_metadata,
        "download_subtitles": download_subtitles,
        "subtitles_language": subtitles_language,
        "subtitles_format": subtitles_format,
        "isHD": is_hd,
        "is4K": is_4k,
        "isLive": is_live,
        "hasSubtitles": has_subtitles,
        "max_items": max_items,
        "use_proxy": use_proxy,
    }
