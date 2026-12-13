"""
YouTube Recommender Module
Extracts the study topic from a user question and fetches real YouTube video
recommendations with direct redirect URLs.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

import requests

YOUTUBE_SEARCH_BASE = "https://www.youtube.com/results"
YOUTUBE_WATCH_BASE = "https://www.youtube.com/watch"
YOUTUBE_API_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

GENERIC_PHRASES = {
    "main concepts",
    "key concepts",
    "key definitions",
    "definitions",
    "formulas",
    "key definitions and formulas",
    "important points",
    "summary",
    "overview",
    "example",
    "examples",
    "this",
    "that",
    "it",
    "more",
    "details",
    "uploaded material",
    "syllabus",
    "document",
    "notes",
}

TRAILING_META_PATTERNS = [
    r"\b(?:in|from|of|based on)\s+(?:the\s+)?(?:uploaded\s+)?(?:syllabus|material|materials|document|documents|pdf|notes|context|text)\b",
    r"\b(?:in|using)\s+(?:simple|easy|short|brief|plain)\s+(?:terms|words|language)\b",
    r"\bwith\s+(?:an?\s+)?examples?\b",
    r"\bstep\s+by\s+step\b",
    r"\bfor\s+(?:beginners|exams?|students)\b",
]

LEADING_FILLER_PATTERN = re.compile(
    r"^(?:"
    r"can you(?: please)?|could you(?: please)?|would you(?: please)?|"
    r"please|hey|hi|hello|"
    r"tell me(?: about)?|explain(?: to me)?|describe|define|"
    r"summarize|summarise|outline|list|"
    r"what is(?: meant by)?|what are|what's|whats|"
    r"how does|how do|how is|how are|how to|"
    r"why is|why are|why do|why does|"
    r"give me(?: an?)?|provide(?: an?)?|show me|"
    r"compare|differentiate between|difference between"
    r")\s+",
    re.IGNORECASE,
)


def _clean_filename_to_topic(filename: str) -> str:
    """Convert a source filename like 'DBMS_Normalization.pdf' into a readable topic."""
    base = os.path.splitext(os.path.basename(filename))[0]
    cleaned = re.sub(r"[_.\-]+", " ", base)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _strip_conversational_filler(text: str) -> str:
    """Strip common question prefixes and syllabus-meta phrases from a query."""
    cleaned = re.sub(r"[?!.]+$", "", text.strip())
    # Apply up to 3 passes for chained prefixes like "Can you please explain what is ..."
    for _ in range(3):
        updated = LEADING_FILLER_PATTERN.sub("", cleaned).strip()
        if updated == cleaned:
            break
        cleaned = updated

    for pattern in TRAILING_META_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()

    cleaned = re.sub(r"^(?:the|a|an|about|on|of)\s+", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,:-")
    return cleaned


def _is_generic_topic(topic: str) -> bool:
    """Return True if the extracted phrase is too vague to search YouTube directly."""
    norm = topic.lower().strip()
    if not norm or len(norm) < 3:
        return True
    if norm in GENERIC_PHRASES:
        return True
    words = [w for w in norm.split() if len(w) > 1]
    return len(words) == 0


def extract_youtube_topic(
    question: str,
    source_filter: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
    sources: Optional[List[Dict[str, Any]]] = None,
) -> tuple[str, str]:
    """
    Derive a display topic and an optimized YouTube search query from the user's question.

    Returns:
        (display_topic, search_query)
    """
    raw_q = (question or "").strip()
    topic = _strip_conversational_filler(raw_q)

    # Check conversation history if the current prompt is a vague follow-up
    if _is_generic_topic(topic) and history:
        for turn in reversed(history):
            if turn.get("role") == "user":
                candidate = _strip_conversational_filler(str(turn.get("content", "")))
                if not _is_generic_topic(candidate):
                    topic = candidate
                    break

    # Fall back to selected scope or top retrieved source name if still generic
    if _is_generic_topic(topic):
        if source_filter and source_filter.lower() != "all":
            topic = _clean_filename_to_topic(source_filter)
        elif sources:
            first_source = str(sources[0].get("source", "")).strip()
            if first_source and first_source.lower() != "unknown":
                topic = _clean_filename_to_topic(first_source)

    if not topic:
        topic = raw_q or "computer science"

    # Keep query concise for YouTube search relevance
    words = topic.split()
    if len(words) > 8:
        topic = " ".join(words[:8])

    lower_topic = topic.lower()
    study_markers = (
        "tutorial",
        "explained",
        "explanation",
        "lecture",
        "course",
        "basics",
        "introduction",
        " vs ",
    )
    search_query = (
        topic
        if any(marker in lower_topic for marker in study_markers)
        else f"{topic} tutorial"
    )
    return topic, search_query


def _extract_runs_text(node: Optional[Dict[str, Any]]) -> str:
    """Extract plain text from YouTube renderer text objects (`simpleText` or `runs`)."""
    if not isinstance(node, dict):
        return ""
    if "simpleText" in node:
        return str(node["simpleText"]).strip()
    runs = node.get("runs")
    if isinstance(runs, list):
        return "".join(str(r.get("text", "")) for r in runs if isinstance(r, dict)).strip()
    return ""


def _parse_yt_initial_data(html: str) -> Optional[Dict[str, Any]]:
    """Extract and parse `ytInitialData` JSON from YouTube search HTML."""
    patterns = (
        r"var\s+ytInitialData\s*=\s*(\{.*?\});\s*</script>",
        r"window\[['\"]ytInitialData['\"]\]\s*=\s*(\{.*?\});\s*</script>",
        r"ytInitialData\s*=\s*(\{.*?\});\s*</script>",
    )
    for pattern in patterns:
        match = re.search(pattern, html, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                continue
    return None


def _iter_video_renderers(data: Dict[str, Any]):
    """Yield `videoRenderer` dicts from `ytInitialData` search results."""
    contents = (
        data.get("contents", {})
        .get("twoColumnSearchResultsRenderer", {})
        .get("primaryContents", {})
        .get("sectionListRenderer", {})
        .get("contents", [])
    )
    for section in contents:
        items = section.get("itemSectionRenderer", {}).get("contents", [])
        for item in items:
            if isinstance(item, dict) and "videoRenderer" in item:
                yield item["videoRenderer"]


class YouTubeRecommender:
    """Fetches real YouTube video recommendations for study topics."""

    def __init__(self, cache_ttl_seconds: int = 900, max_cache_entries: int = 128):
        self.cache_ttl_seconds = cache_ttl_seconds
        self.max_cache_entries = max_cache_entries
        self._cache: Dict[tuple[str, int], tuple[float, List[Dict[str, str]], str]] = {}
        self._lock = threading.Lock()

    def _get_cached(self, key: tuple[str, int]) -> Optional[tuple[List[Dict[str, str]], str]]:
        now = time.time()
        with self._lock:
            entry = self._cache.get(key)
            if not entry:
                return None
            ts, videos, source = entry
            if now - ts > self.cache_ttl_seconds:
                self._cache.pop(key, None)
                return None
            return list(videos), source

    def _set_cached(self, key: tuple[str, int], videos: List[Dict[str, str]], source: str) -> None:
        with self._lock:
            if len(self._cache) >= self.max_cache_entries:
                oldest_key = min(self._cache, key=lambda k: self._cache[k][0])
                self._cache.pop(oldest_key, None)
            self._cache[key] = (time.time(), list(videos), source)

    def _fetch_via_api(self, search_query: str, max_results: int, api_key: str) -> List[Dict[str, str]]:
        """Query YouTube Data API v3 when YOUTUBE_API_KEY is configured."""
        resp = requests.get(
            YOUTUBE_API_SEARCH_URL,
            params={
                "part": "snippet",
                "q": search_query,
                "type": "video",
                "maxResults": max_results,
                "relevanceLanguage": "en",
                "safeSearch": "strict",
                "key": api_key,
            },
            timeout=6,
        )
        resp.raise_for_status()
        payload = resp.json()
        videos: List[Dict[str, str]] = []
        for item in payload.get("items", []):
            vid = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            if not vid:
                continue
            thumbs = snippet.get("thumbnails", {})
            thumb_url = (
                thumbs.get("high", {}).get("url")
                or thumbs.get("medium", {}).get("url")
                or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            )
            videos.append({
                "video_id": vid,
                "title": snippet.get("title", "YouTube Video"),
                "channel": snippet.get("channelTitle", "YouTube"),
                "duration": "",
                "views": "",
                "thumbnail": thumb_url,
                "url": f"{YOUTUBE_WATCH_BASE}?v={vid}",
            })
        return videos[:max_results]

    def _fetch_via_search_page(self, search_query: str, max_results: int) -> List[Dict[str, str]]:
        """Fetch YouTube search results page and parse `ytInitialData`."""
        resp = requests.get(
            YOUTUBE_SEARCH_BASE,
            params={"search_query": search_query},
            headers=REQUEST_HEADERS,
            timeout=6,
        )
        resp.raise_for_status()
        data = _parse_yt_initial_data(resp.text)
        if not data:
            return []

        videos: List[Dict[str, str]] = []
        seen_ids = set()

        for vr in _iter_video_renderers(data):
            vid = str(vr.get("videoId", "")).strip()
            if not vid or vid in seen_ids:
                continue

            title = _extract_runs_text(vr.get("title"))
            if not title:
                continue

            channel = (
                _extract_runs_text(vr.get("ownerText"))
                or _extract_runs_text(vr.get("longBylineText"))
                or _extract_runs_text(vr.get("shortBylineText"))
                or "YouTube"
            )
            duration = _extract_runs_text(vr.get("lengthText"))
            views = (
                _extract_runs_text(vr.get("shortViewCountText"))
                or _extract_runs_text(vr.get("viewCountText"))
            )

            thumbs = vr.get("thumbnail", {}).get("thumbnails", [])
            thumb_url = (
                str(thumbs[-1].get("url"))
                if thumbs and isinstance(thumbs[-1], dict) and thumbs[-1].get("url")
                else f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            )

            seen_ids.add(vid)
            videos.append({
                "video_id": vid,
                "title": title,
                "channel": channel,
                "duration": duration,
                "views": views,
                "thumbnail": thumb_url,
                "url": f"{YOUTUBE_WATCH_BASE}?v={vid}",
            })

            if len(videos) >= max_results:
                break

        return videos

    def get_recommendations(
        self,
        question: str,
        max_results: int = 4,
        source_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        sources: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Return YouTube video recommendations and direct redirect URLs for a topic/question.
        Never raises on network errors; falls back to a direct YouTube search URL.
        """
        max_results = max(1, min(8, int(max_results)))
        topic, search_query = extract_youtube_topic(
            question=question,
            source_filter=source_filter,
            history=history,
            sources=sources,
        )
        search_url = f"{YOUTUBE_SEARCH_BASE}?search_query={quote_plus(search_query)}"

        cache_key = (search_query.lower(), max_results)
        cached = self._get_cached(cache_key)
        if cached is not None:
            videos, source_kind = cached
            return {
                "topic": topic,
                "search_query": search_query,
                "search_url": search_url,
                "videos": videos,
                "source": source_kind,
            }

        videos: List[Dict[str, str]] = []
        source_kind = "fallback"

        api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
        if api_key and api_key != "your_youtube_api_key_here":
            try:
                videos = self._fetch_via_api(search_query, max_results, api_key)
                if videos:
                    source_kind = "youtube_api"
            except Exception:
                videos = []

        if not videos:
            try:
                videos = self._fetch_via_search_page(search_query, max_results)
                if videos:
                    source_kind = "youtube_search"
            except Exception:
                videos = []

        if videos:
            self._set_cached(cache_key, videos, source_kind)

        return {
            "topic": topic,
            "search_query": search_query,
            "search_url": search_url,
            "videos": videos,
            "source": source_kind,
        }
