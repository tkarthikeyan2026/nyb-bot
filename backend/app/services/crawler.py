import ipaddress
import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import httpx
from bs4 import BeautifulSoup

from app.config.settings import CRAWL_MAX_PAGES, CRAWL_TIMEOUT_SECONDS, KNOWLEDGE_FILE


ALLOWED_HOST = "nybinfotech.com"
BASE_URL = "https://nybinfotech.com"
NOISE_TAGS = ("script", "style", "nav", "footer", "header", "noscript", "svg")


def is_safe_public_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.hostname not in (ALLOWED_HOST, f"www.{ALLOWED_HOST}"):
        return False

    try:
        addresses = socket.getaddrinfo(parsed.hostname, 443)
    except socket.gaierror:
        return False

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    return True


def clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag_name in NOISE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    title = " ".join(soup.title.stripped_strings) if soup.title else ""
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = " ".join(main.stripped_strings)
    text = " ".join(text.split())
    return f"{title} {text}".strip()


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end]).strip()
        if len(chunk) >= 60:
            chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap
    return chunks


def crawl_company_knowledge() -> dict:
    if not is_safe_public_url(BASE_URL):
        raise RuntimeError("The official website URL is not approved for crawling")

    robots = RobotFileParser()
    robots.set_url(f"{BASE_URL}/robots.txt")
    robots.read()

    urls = [BASE_URL]
    try:
        with httpx.Client(timeout=CRAWL_TIMEOUT_SECONDS, follow_redirects=True) as client:
            sitemap_response = client.get(f"{BASE_URL}/sitemap.xml")
            sitemap_response.raise_for_status()
            sitemap_root = ElementTree.fromstring(sitemap_response.text)
            for location in sitemap_root.iter():
                if not location.tag.endswith("loc"):
                    continue
                candidate = (location.text or "").strip()
                if candidate.startswith("https://nybinfotech.com") and candidate not in urls:
                    urls.append(candidate)
    except Exception:
        pass

    pages = []
    chunks = []
    seen_text = set()

    with httpx.Client(timeout=CRAWL_TIMEOUT_SECONDS, follow_redirects=True) as client:
        for url in urls[:CRAWL_MAX_PAGES]:
            if not is_safe_public_url(url):
                continue
            if robots.default_entry and not robots.can_fetch("*", url):
                continue

            try:
                response = client.get(url)
                response.raise_for_status()
                if "text/html" not in response.headers.get("content-type", ""):
                    continue
            except Exception:
                continue

            text = clean_text(response.text)
            if not text or text in seen_text:
                continue
            seen_text.add(text)

            soup = BeautifulSoup(response.text, "html.parser")
            title = " ".join(soup.title.stripped_strings) if soup.title else url
            page = {"url": str(response.url), "title": title, "text": text}
            pages.append(page)

            for index, chunk in enumerate(chunk_text(text)):
                chunks.append(
                    {
                        "page_url": str(response.url),
                        "page_title": title,
                        "text": chunk,
                        "index": index,
                    }
                )

    KNOWLEDGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "status": "complete" if pages else "failed",
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "pages": pages,
        "chunks": chunks,
    }
    temporary = KNOWLEDGE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(KNOWLEDGE_FILE)
    return data
