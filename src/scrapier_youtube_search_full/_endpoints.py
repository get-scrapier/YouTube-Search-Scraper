"""The one endpoint this package wraps: ``youtube-search-full``.

It is cursor paginated: the cursor locks the input and every filter in.

``ITEMS_KEY`` is the envelope key holding the rows, taken from a live
response rather than from a schema.
"""
from __future__ import annotations

from typing import NamedTuple, Tuple

__all__ = [
    "Endpoint",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "TERMINAL_JOB_STATUSES",
    "BULK_INPUT_KEY",
]


class Endpoint(NamedTuple):
    """Where to send, what to read back, and how long the server allows."""

    slug: str
    items_key: str
    timeout_sec: int
    paginated: bool


#: ``youtube-search-full`` - YouTube Search.
ENDPOINT = Endpoint(
    slug="youtube-search-full",
    items_key="items",
    timeout_sec=45,
    paginated=True,
)

#: Convenience aliases.
SLUG = ENDPOINT.slug
ITEMS_KEY = ENDPOINT.items_key

#: Statuses a v1 job never leaves.
TERMINAL_JOB_STATUSES = frozenset({"completed", "failed", "partial"})

#: What the array of inputs is called on the v1 job form.
BULK_INPUT_KEY = "queries"
