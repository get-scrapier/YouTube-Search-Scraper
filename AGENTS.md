# Notes for AI coding agents

Python client for the Scrapier `youtube-search-full` endpoint.

- Import: `from scrapier_youtube_search_full import YoutubeSearchFull, AsyncYoutubeSearchFull`.
- Auth: `SCRAPIER_API_KEY` env var or `api_key=`. Never hard-code or commit a key.
- Read "Quirks worth knowing" in `README.md` before relying on a field.
- Every live call spends API credits. Tests mock HTTP with `respx`; keep it that way.
- Tests: `pip install -e . pytest pytest-asyncio respx && pytest -q`.
