"""Official Python client for the Scrapier ``youtube-search-full`` endpoint.

Search YouTube with filters, metadata and transcripts in one call.

Searches YouTube and walks the results with every filter the site offers
-- upload date, duration, quality, subtitles -- and, optionally, each
result's full metadata and transcript downloaded in the same call.

The quota splits across videos, shorts and streams separately, so you
control the mix rather than taking whatever YouTube serves.

::

    from scrapier_youtube_search_full import YoutubeSearchFull

    client = YoutubeSearchFull(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    for video in client.iter_search_full(
            "fitness", max_results_video=50,
            max_results_shorts=0, upload_date="this month",
            has_subtitles=True, max_items=100):
        if not video["details_fetched"]:
            continue          # search-card data only
        print(video["view_count"], video["likes"],
              video["title"][:50])

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncYoutubeSearchFull` is the same surface, awaited.

One package per endpoint: this one wraps ``youtube-search-full`` and
nothing else. See the README for the other Scrapier endpoint packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncYoutubeSearchFull
from .client import YoutubeSearchFull
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "YoutubeSearchFull",
    "AsyncYoutubeSearchFull",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
]
