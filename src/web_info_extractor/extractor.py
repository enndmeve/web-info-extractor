from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup


@dataclass
class PageInfo:
    title: str
    links: list[str]

    @property
    def count(self) -> int:
        return len(self.links)


def _absolute_http_url(base_url: str, href: str) -> str | None:
    href = href.strip()
    if not href or href.startswith("#"):
        return None
    try:
        raw = urlsplit(href)
        if raw.scheme and not raw.hostname:
            return None
        url = urljoin(base_url, href)
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            return None
        if any(char.isspace() for char in parts.netloc):
            return None
        # 读取 port 时 urllib 会校验端口格式和范围。
        _ = parts.port
    except ValueError:
        return None
    return url


def parse_html(html: str | bytes, base_url: str) -> PageInfo:
    """按文档顺序收集链接，先补全相对地址，再去重。"""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    links: dict[str, None] = {}
    for anchor in soup.find_all("a", href=True):
        url = _absolute_http_url(base_url, anchor["href"])
        if url:
            links[url] = None
    return PageInfo(title, list(links))


class WebInfoExtractor:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def extract(self, url: str) -> PageInfo:
        response = requests.get(url, timeout=self.timeout)
        response.raise_for_status()
        # 重定向后，相对链接应按最终页面地址解析。
        # 优先采用服务器明确声明的字符集，否则交给解析器检测。
        content_type = response.headers.get("Content-Type", "").lower()
        html = response.text if "charset=" in content_type else response.content
        return parse_html(html, response.url)
