import asyncio
import ipaddress
import socket
from typing import Any, Dict
from urllib.parse import urljoin, urlsplit

import aiohttp
import newspaper
from aiohttp.resolver import ThreadedResolver
from bs4 import BeautifulSoup

from app.utils.validators import InputError

MAX_PAGE_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
USER_AGENT = "Mozilla/5.0 (compatible; TruthLens/1.0)"


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return ip.is_global and not ip.is_multicast


class PublicOnlyResolver(ThreadedResolver):
    """Refuses names that lead to this computer or a private network.

    It checks the address the connection then uses, so a name can't pass the check and point elsewhere a moment later.
    """

    async def resolve(self, host, port=0, family=socket.AF_INET):
        found = await super().resolve(host, port, family)
        public = [entry for entry in found if is_public(entry["host"])]
        if not public:
            raise OSError(f"{host} is not a public address")
        return public


def check_url(url: str) -> str:
    """A web address that is safe to open from the server, or an InputError"""
    url = url.strip()
    if "://" not in url:
        url = f"https://{url}"
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise InputError("That isn't a valid web address.")
    if parts.scheme not in ("http", "https") or not host or "." not in host or parts.username:
        raise InputError("That isn't a valid web address. It should look like https://example.com/article.")
    if port not in (None, 80, 443):
        raise InputError("Only ordinary web pages can be checked.")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        return url
    # aiohttp doesn't use the resolver for a plain IP address, so it is checked here
    if not is_public(str(literal)):
        raise InputError("Only public web pages can be checked.")
    return url


def domain_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


async def fetch_page(url: str) -> Dict[str, str]:
    """The page's HTML and final address. Every redirect is checked like the first address."""
    connector = aiohttp.TCPConnector(resolver=PublicOnlyResolver())
    async with aiohttp.ClientSession(
        connector=connector, timeout=aiohttp.ClientTimeout(total=20), headers={"User-Agent": USER_AGENT}
    ) as session:
        for _ in range(MAX_REDIRECTS + 1):
            url = check_url(url)
            async with session.get(url, allow_redirects=False) as response:
                if response.status in (301, 302, 303, 307, 308) and "Location" in response.headers:
                    url = urljoin(url, response.headers["Location"])
                    continue
                if response.status != 200:
                    raise InputError(f"The site answered with error {response.status}. Paste the article's text instead.")
                if "html" not in response.content_type:
                    raise InputError("That address isn't a web page. Paste the text, or upload the PDF.")
                body = b""
                async for chunk in response.content.iter_chunked(65536):
                    body += chunk
                    if len(body) > MAX_PAGE_BYTES:
                        raise InputError("That page is too large to check. Paste the article's text instead.")
                return {"url": url, "html": body.decode(response.charset or "utf-8", errors="replace")}
    raise InputError("That address redirects too many times.")


def read_article(html: str, url: str) -> Dict[str, Any]:
    # Images stay off: looking at them would open addresses that nobody has checked
    article = newspaper.Article(url, fetch_images=False)
    article.download(input_html=html)
    article.parse()
    text = article.text or _paragraphs(html)
    return {
        "title": article.title or None,
        "author": ", ".join(article.authors[:3]) or None,
        "publish_date": article.publish_date.isoformat() if hasattr(article.publish_date, "isoformat") else None,
        "content": text,
    }


def _paragraphs(html: str) -> str:
    """For pages newspaper can't read: the text of their longer paragraphs"""
    soup = BeautifulSoup(html, "html.parser")
    root = soup.find("article") or soup.find("main") or soup
    return "\n".join(t for t in (p.get_text(" ", strip=True) for p in root.find_all("p")) if len(t) > 40)


async def extract_article(url: str) -> Dict[str, Any]:
    try:
        page = await fetch_page(url)
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        raise InputError("That page couldn't be opened. Check the address, or paste the article's text instead.")
    article = await asyncio.to_thread(read_article, page["html"], page["url"])
    if len(article["content"].split()) < 30:
        raise InputError("No article text was found on that page. Paste the text instead.")
    return {**article, "url": page["url"], "domain": domain_of(page["url"])}
