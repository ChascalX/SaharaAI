"""Online agricultural information retrieval prioritizing Indian wheat extension sources."""
from __future__ import annotations

import asyncio
import re
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from .config import CLASS_CATALOG

USER_AGENT = (
    "WheatAI-AgriResearch/1.0 (Educational wheat pest/disease advisory retrieval; "
    "+https://icar.org.in)"
)

TRUSTED_DOMAINS: list[tuple[str, str]] = [
    ("icar.org.in", "ICAR"),
    ("iiwbr.icar.gov.in", "ICAR-IIWBR"),
    ("kvk.icar.gov.in", "Krishi Vigyan Kendra (KVK)"),
    ("agritech.tnau.ac.in", "TNAU Agritech Portal"),
    ("pau.edu", "Punjab Agricultural University"),
    ("hau.ac.in", "CCS Haryana Agricultural University"),
    ("gbpuat.ac.in", "GBPUAT Pantnagar"),
    ("farmer.gov.in", "Dept. of Agriculture & Farmers Welfare, India"),
    ("ppqs.gov.in", "Directorate of Plant Protection (PPQ&S India)"),
    ("cibrc.nic.in", "CIB&RC India"),
    ("plantwiseplusknowledgebank.org", "CABI PlantwisePlus"),
    ("fao.org", "FAO"),
    ("eppo.int", "EPPO Global Database"),
    ("ars.usda.gov", "USDA-ARS"),
]


def _classify_domain(url: str) -> tuple[str, str]:
    host = (urlparse(url).hostname or "").lower()
    for dom, label in TRUSTED_DOMAINS:
        if dom in host:
            tier = (
                "Indian Official / Research"
                if any(k in dom for k in (".in", "pau.edu", "hau.ac.in", "gbpuat.ac.in"))
                else "International Extension"
            )
            return label, tier
    if host.endswith(".gov.in") or host.endswith(".ac.in") or host.endswith(".res.in"):
        return host, "Indian Public / University"
    if host.endswith(".edu") or host.endswith(".gov"):
        return host, "Academic / Government"
    return host or "Web Source", "Reference"


def _extract_ddg_url(href: str) -> str:
    if "uddg=" in href:
        parsed = urlparse(href)
        qs = parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    if href.startswith("//"):
        return "https:" + href
    return href


async def _search_duckduckgo_indian_agri(
    client: httpx.AsyncClient, predicted_class: str, state: str = ""
) -> list[dict[str, Any]]:
    meta = CLASS_CATALOG.get(predicted_class, {})
    sci = meta.get("scientific_name", "").split("/")[0].strip()
    site_filter = (
        "(site:icar.org.in OR site:iiwbr.icar.gov.in OR site:kvk.icar.gov.in "
        "OR site:agritech.tnau.ac.in OR site:farmer.gov.in OR site:ppqs.gov.in "
        "OR site:pau.edu OR site:plantwiseplusknowledgebank.org OR site:fao.org)"
    )
    loc = f" {state}" if state else " India"
    query = f"{site_filter} wheat {predicted_class} {sci} management{loc}".strip()

    try:
        resp = await client.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers={"User-Agent": USER_AGENT},
            timeout=8.0,
        )
        if resp.status_code != 200:
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        items: list[dict[str, Any]] = []
        for res in soup.select(".result")[:8]:
            a = res.select_one("a.result__a")
            snip_el = res.select_one(".result__snippet")
            if not a or not a.get("href"):
                continue
            url = _extract_ddg_url(str(a["href"]))
            if not url.startswith("http"):
                continue
            title = a.get_text(" ", strip=True)
            snippet = snip_el.get_text(" ", strip=True) if snip_el else ""
            source_name, trust_tier = _classify_domain(url)
            items.append(
                {
                    "title": title,
                    "source_name": source_name,
                    "trust_tier": trust_tier,
                    "url": url,
                    "published_date": None,
                    "snippet": snippet,
                    "origin": "live_web_search",
                }
            )
        return items
    except Exception:
        return []


async def _fetch_wikipedia_summary(
    client: httpx.AsyncClient, predicted_class: str
) -> list[dict[str, Any]]:
    meta = CLASS_CATALOG.get(predicted_class, {})
    wiki_title = meta.get("wiki_title")
    if not wiki_title:
        return []
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(wiki_title)}"
    try:
        resp = await client.get(url, headers={"User-Agent": USER_AGENT}, timeout=6.0)
        if resp.status_code != 200:
            return []
        data = resp.json()
        extract = (data.get("extract") or "").strip()
        page_url = (
            data.get("content_urls", {}).get("desktop", {}).get("page")
            or f"https://en.wikipedia.org/wiki/{wiki_title}"
        )
        if not extract:
            return []
        return [
            {
                "title": data.get("title") or predicted_class,
                "source_name": "Wikipedia (Pathogen / Pest Overview)",
                "trust_tier": "Encyclopedia Reference",
                "url": page_url,
                "published_date": (data.get("timestamp") or "")[:10] or None,
                "snippet": extract[:520],
                "origin": "wikipedia_rest",
            }
        ]
    except Exception:
        return []


async def _fetch_openalex_research(
    client: httpx.AsyncClient, predicted_class: str
) -> list[dict[str, Any]]:
    meta = CLASS_CATALOG.get(predicted_class, {})
    query = f"wheat {predicted_class} management India"
    if predicted_class == "Healthy":
        query = "wheat crop protection integrated pest management India ICAR"
    elif meta.get("scientific_name"):
        sci = meta["scientific_name"].split("/")[0].strip()
        query = f"wheat {predicted_class} {sci} India management"

    try:
        resp = await client.get(
            "https://api.openalex.org/works",
            params={"search": query, "per-page": 3, "sort": "relevance_score:desc"},
            headers={"User-Agent": USER_AGENT},
            timeout=7.0,
        )
        if resp.status_code != 200:
            return []
        results = resp.json().get("results") or []
        items: list[dict[str, Any]] = []
        for work in results:
            title = (work.get("title") or "").strip()
            if not title:
                continue
            doi = work.get("doi")
            landing = (
                (work.get("primary_location") or {}).get("landing_page_url")
                or doi
                or work.get("id")
            )
            if not landing:
                continue
            venue = (
                ((work.get("primary_location") or {}).get("source") or {}).get("display_name")
                or "OpenAlex Scientific Literature"
            )
            pub_date = work.get("publication_date") or (
                str(work.get("publication_year")) if work.get("publication_year") else None
            )
            items.append(
                {
                    "title": title,
                    "source_name": venue,
                    "trust_tier": "Peer-Reviewed Research",
                    "url": landing,
                    "published_date": pub_date,
                    "snippet": f"Peer-reviewed publication indexed by OpenAlex ({pub_date or 'n.d.'}) covering wheat {predicted_class.lower()}.",
                    "origin": "openalex",
                }
            )
        return items
    except Exception:
        return []


async def _enrich_top_page_excerpt(
    client: httpx.AsyncClient, source: dict[str, Any]
) -> dict[str, Any]:
    """Best-effort fetch of clean paragraph text from top Indian/extension pages."""
    if source.get("origin") != "live_web_search":
        return source
    try:
        resp = await client.get(
            source["url"],
            headers={"User-Agent": USER_AGENT},
            timeout=5.0,
            follow_redirects=True,
        )
        if resp.status_code != 200 or "text/html" not in resp.headers.get("content-type", ""):
            return source
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        paras = [
            re.sub(r"\s+", " ", p.get_text(" ", strip=True))
            for p in soup.find_all("p")
        ]
        meaningful = [p for p in paras if len(p) > 70][:2]
        if meaningful:
            source["excerpt"] = " ".join(meaningful)[:650]
    except Exception:
        pass
    return source


async def retrieve_agricultural_sources(
    predicted_class: str, state: str = ""
) -> dict[str, Any]:
    """Retrieve live online agricultural sources for a wheat pest or disease."""
    async with httpx.AsyncClient(follow_redirects=True) as client:
        ddg_task = _search_duckduckgo_indian_agri(client, predicted_class, state)
        wiki_task = _fetch_wikipedia_summary(client, predicted_class)
        openalex_task = _fetch_openalex_research(client, predicted_class)
        ddg_res, wiki_res, oa_res = await asyncio.gather(
            ddg_task, wiki_task, openalex_task, return_exceptions=True
        )

        combined: list[dict[str, Any]] = []
        seen_urls: set[str] = set()
        for group in (ddg_res, oa_res, wiki_res):
            if isinstance(group, list):
                for item in group:
                    u = item.get("url", "")
                    if u and u not in seen_urls:
                        seen_urls.add(u)
                        combined.append(item)

        # Enrich up to 2 web search pages with extracted text snippets
        web_items = [item for item in combined if item.get("origin") == "live_web_search"][:2]
        if web_items:
            await asyncio.gather(
                *(_enrich_top_page_excerpt(client, it) for it in web_items),
                return_exceptions=True,
            )

    if combined:
        return {
            "retrieval_status": "online",
            "message": f"Retrieved {len(combined)} live online reference(s).",
            "sources": combined[:8],
        }
    return {
        "retrieval_status": "unavailable",
        "message": (
            "Live online agricultural retrieval is currently unreachable (offline or network blocked). "
            "Showing verified local knowledge base only without fabricating external citations."
        ),
        "sources": [],
    }
