"""Asynchronous client for ``youtube-search-full``.

A mirror of :mod:`scrapier_youtube_search_full.client`: same method
names, same arguments, same return shapes, awaited. The two send
byte-identical payloads because both build them through
:mod:`scrapier_youtube_search_full._params`, and a test asserts the two
surfaces stay in step.
"""
from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator, Dict, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import AsyncJob
from .models import Page
from .client import _UNLOCKED

__all__ = ["AsyncYoutubeSearchFull"]


class AsyncYoutubeSearchFull:
    """Search YouTube with filters, metadata and transcripts in one call.

    Searches YouTube and walks the results with every filter the site
    offers -- upload date, duration, quality, subtitles -- and,
    optionally, each result's full metadata and transcript downloaded in
    the same call.

    The quota splits across videos, shorts and streams separately, so you
    control the mix rather than taking whatever YouTube serves.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        async with AsyncYoutubeSearchFull() as client:
            for video in await client.iter_search_full(
                    "fitness", max_results_video=50,
                    max_results_shorts=0, upload_date="this month",
                    has_subtitles=True, max_items=100):
                if not video["details_fetched"]:
                    continue          # search-card data only
                print(video["view_count"], video["likes"],
                      video["title"][:50])

    Worth knowing before you parse the output:

    * **``max_results_streams`` defaults to 0.** Live streams are excluded from
      a default search, which is easy to miss when a query that obviously has
      streams returns none.

    * **``details_fetched`` is the field to check before trusting the
      engagement numbers.** With ``fetch_metadata`` on the server loads each
      watch page; when that fails the row still arrives from the search card,
      without ``likes``, ``tags`` or ``commentsCount``.

    * **Field names mix camelCase and snake_case in the same row.**
      ``viewCount`` and ``view_count`` are both present, as are ``channelName``
      and ``channel_name``. The camelCase ones come from YouTube's payload and
      the snake_case ones from the server's tidying; they agree.

    * **The four boolean filters use camelCase on the wire** (``isHD``,
      ``is4K``, ``isLive``, ``hasSubtitles``). This client exposes them as
      ``is_hd``, ``is_4k``, ``is_live`` and ``has_subtitles``; the wire names
      are kept in ``_params.py``.

    * **Both ``fetch_metadata`` and ``download_subtitles`` are on by default**,
      which makes a search request do a lot of work per result. Turn both off
      for a fast, cheap title-and-URL sweep.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 45s for this endpoint.
        max_retries: Retries for 429/503/5xx and transport failures, with
            jittered backoff that honours ``Retry-After``.
        http_client: An ``httpx.AsyncClient`` to reuse.
            When given, the caller owns closing it; otherwise this client
            manages its own.

    Raises:
        ConfigurationError: No API key was found.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 120.0,
        max_retries: int = 3,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = _http.Config.build(api_key, base_url, timeout, max_retries)
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            timeout=self._config.http_timeout()
        )

    # ── lifecycle ─────────────────────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._config.base_url

    async def aclose(self) -> None:
        """Close the underlying connection pool, if this client owns it."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncYoutubeSearchFull":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.aclose()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AsyncYoutubeSearchFull base_url={self._config.base_url!r}>"

    # ── transport ─────────────────────────────────────────────────────────
    async def _send(self, endpoint: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send one request, retrying what is worth retrying."""
        headers = dict(self._config.headers())
        headers.update(request.pop("headers", None) or {})
        attempt = 0
        while True:
            response: Optional[httpx.Response] = None
            try:
                response = await self._client.request(
                    headers=headers, timeout=self._config.http_timeout(), **request
                )
            except httpx.HTTPError as exc:
                if not _http.should_retry(None, attempt, self._config.max_retries):
                    raise _http.wrap_transport_error(exc, endpoint) from exc
            else:
                if not _http.should_retry(response, attempt, self._config.max_retries):
                    return _http.raise_for_response(response, endpoint)
            await asyncio.sleep(_http.backoff_delay(attempt, response))
            attempt += 1

    # ── account ───────────────────────────────────────────────────────────
    async def account(self) -> Dict[str, Any]:
        """Who your Scrapier key belongs to, and what it has left. Free."""
        return await self._send("me", _http.account_request(self._config))

    async def credits(self) -> Optional[int]:
        """Credit balance on this key, or ``None`` if the API did not report one."""
        return ((await self.account()).get("credits") or {}).get("balance")

    # ── generic access ────────────────────────────────────────────────────
    async def fetch(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        method: str = "POST",
    ) -> Page:
        """Call the endpoint with a raw payload and return one :class:`Page`."""
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params or {}, method)
        )
        return _http.to_page(body, ep.SLUG, ep.ITEMS_KEY)

    async def _page(
        self, params: Dict[str, Any], method: str, items_key: Optional[str] = None
    ) -> Page:
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params, method)
        )
        return _http.to_page(body, ep.SLUG, items_key or ep.ITEMS_KEY)

    async def _walk(
        self,
        params: Dict[str, Any],
        *,
        max_items: Optional[int],
        max_pages: Optional[int],
        method: str,
        items_key: Optional[str] = None,
        carry: Sequence[str] = (),
    ) -> AsyncIterator[Dict[str, Any]]:
        """Yield rows across pages until the cursor runs out."""
        if max_items is not None and max_items <= 0:
            return
        keep = tuple(_UNLOCKED) + tuple(carry)
        carried = {k: params[k] for k in keep if params.get(k) is not None}
        taken, pages, seen_cursors = 0, 0, set()
        while True:
            page = await self._page(params, method, items_key)
            pages += 1
            rows, hit_limit = _http.truncate(page.items, max_items, taken)
            for row in rows:
                yield row
            taken += len(rows)
            if hit_limit or not page.has_more:
                return
            if max_pages is not None and pages >= max_pages:
                return
            cursor = page.next_cursor
            if cursor in seen_cursors:
                return
            seen_cursors.add(cursor)
            params = dict(carried, cursor=cursor)

    @staticmethod
    async def _collect(rows: AsyncIterator[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [row async for row in rows]

    # ── bulk jobs ─────────────────────────────────────────────────────────
    async def _poll(self, job_id: str) -> Dict[str, Any]:
        return await self._send(
            f"jobs/{job_id}", _http.job_request(self._config, job_id)
        )

    async def job(self, job_id: str) -> AsyncJob:
        """Re-attach to a job submitted earlier, by id, and poll it once."""
        handle = AsyncJob({"job": {"job_id": job_id}}, self._poll)
        return await handle.refresh()

    async def search_full_page(
        self,
        query: Optional[str] = None,
        *,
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
        method: str = "POST",
    ) -> Page:
        """One page from ``youtube-search-full`` - 25 rows, envelope included.

        The envelope is on :class:`Page`, so you can hold the cursor
        yourself and resume later.

        Args:
            query: The search query. Required unless ``cursor`` is given.
            max_results_video: How many videos to gather. Defaults to 20.
            max_results_shorts: How many shorts to gather. Defaults to 10.
            max_results_streams: How many live streams to gather.
                    **Defaults to 0**, so streams are excluded unless you ask
                    for them.
            sort_by: Order the results. Defaults to ``relevance``.
            upload_date: Restrict to videos uploaded within a window.
            duration: Restrict by video length.
            country: Country for the search. Defaults to ``US``.
            language: Interface language. Defaults to ``en``.
            fetch_metadata: Load each result's watch page for the full
                    metadata -- likes, comment count, tags, category. On by
                    default, and the reason rows are this wide.
                    ``details_fetched`` on each row says whether it worked.
            download_subtitles: Fetch each result's transcript in the same
                    call. On by default.
            subtitles_language: Transcript language. Defaults to ``en``.
            subtitles_format: Transcript format. Defaults to ``srt``.
            is_hd: Only HD results.
            is_4k: Only 4K results.
            is_live: Only results that are live right now.
            has_subtitles: Only results with subtitles.
            cursor: ``next_cursor`` from the previous page.
        """
        p.require(query, cursor, "search_full_page")
        return await self._page(
            p.build(
                query,
                max_results_video,
                max_results_shorts,
                max_results_streams,
                sort_by,
                upload_date,
                duration,
                country,
                language,
                fetch_metadata,
                download_subtitles,
                subtitles_language,
                subtitles_format,
                is_hd,
                is_4k,
                is_live,
                has_subtitles,
                cursor,
                use_proxy,
                raw_data,
            ),
            method,
        )

    def iter_search_full(
        self,
        query: Any,
        *,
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
        max_pages: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        method: str = "POST",
    ) -> AsyncIterator[Dict[str, Any]]:
        """Walk ``youtube-search-full``, yielding one row at a time.

        Streaming, so you can stop early and stop paying. Bound it with
        ``max_items`` or ``max_pages``: every page is a billable
        request.

        Args:
            query: The search query.
            max_results_video: How many videos to gather. Defaults to 20.
            max_results_shorts: How many shorts to gather. Defaults to 10.
            max_results_streams: How many live streams to gather.
                    **Defaults to 0**, so streams are excluded unless you ask
                    for them.
            sort_by: Order the results. Defaults to ``relevance``.
            upload_date: Restrict to videos uploaded within a window.
            duration: Restrict by video length.
            country: Country for the search. Defaults to ``US``.
            language: Interface language. Defaults to ``en``.
            fetch_metadata: Load each result's watch page for the full
                    metadata -- likes, comment count, tags, category. On by
                    default, and the reason rows are this wide.
                    ``details_fetched`` on each row says whether it worked.
            download_subtitles: Fetch each result's transcript in the same
                    call. On by default.
            subtitles_language: Transcript language. Defaults to ``en``.
            subtitles_format: Transcript format. Defaults to ``srt``.
            is_hd: Only HD results.
            is_4k: Only 4K results.
            is_live: Only results that are live right now.
            has_subtitles: Only results with subtitles.
            max_items: Stop after this many rows. Each page is a billable
                request, so this is the main control on what a walk costs.
            max_pages: Stop after this many requests.
        """
        return self._walk(
            p.build(
                query,
                max_results_video,
                max_results_shorts,
                max_results_streams,
                sort_by,
                upload_date,
                duration,
                country,
                language,
                fetch_metadata,
                download_subtitles,
                subtitles_language,
                subtitles_format,
                is_hd,
                is_4k,
                is_live,
                has_subtitles,
                None,
                use_proxy,
            ),
            max_items=max_items,
            max_pages=max_pages,
            method=method,
        )

    async def search_full(
        self,
        query: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """:meth:`iter_search_full` collected into a list."""
        return await self._collect(self.iter_search_full(query, **kwargs))

    async def bulk(
        self,
        queries: Union[Any, Sequence[Any]],
        *,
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
        idempotency_key: Optional[str] = None,
    ) -> AsyncJob:
        """Submit many inputs as one background job.

        Where :meth:`search_full` runs one scrape inside the HTTP
        request, this queues the work and hands back a
        :class:`~scrapier_youtube_search_full.jobs.AsyncJob` to poll -
        the right shape for hundreds of inputs.

        ::

            job = await client.bulk([...], max_items=1000)
            rows = await job.wait(timeout=1800)

        Args:
            queries: One input or a sequence of them.
            max_items: Rows per input, up to 10,000.
            idempotency_key: Sent as an ``Idempotency-Key`` header for
                first-party callers that honour it. Measured against
                ``proxy.scrapier.io`` it makes no difference, because
                dedupe there is already keyed on the parameters.

        Submits are deduplicated server-side on the request's own
        parameters, so an identical request returns the job the first
        one created - **including when that job failed**. Vary a
        parameter to force a fresh attempt.
        """
        body = await self._send(
            ep.SLUG,
            _http.v1_request(
                self._config,
                ep.SLUG,
                p.bulk_build(
                    queries,
                    max_results_video,
                    max_results_shorts,
                    max_results_streams,
                    sort_by,
                    upload_date,
                    duration,
                    country,
                    language,
                    fetch_metadata,
                    download_subtitles,
                    subtitles_language,
                    subtitles_format,
                    is_hd,
                    is_4k,
                    is_live,
                    has_subtitles,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return AsyncJob(body, self._poll)
