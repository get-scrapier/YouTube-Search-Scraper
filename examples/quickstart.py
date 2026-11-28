"""YouTube Search Scraper: quickstart.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/quickstart.py
"""
from scrapier_youtube_search_full import YoutubeSearchFull

client = YoutubeSearchFull()  # reads SCRAPIER_API_KEY

for video in client.iter_search_full(
        "fitness", max_results_video=50,
        max_results_shorts=0, upload_date="this month",
        has_subtitles=True, max_items=100):
    if not video["details_fetched"]:
        continue          # search-card data only
    print(video["view_count"], video["likes"],
          video["title"][:50])
