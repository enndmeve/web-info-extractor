import sys
from unittest.mock import Mock

import pytest
import requests

from web_info_extractor import main
from web_info_extractor.extractor import WebInfoExtractor, parse_html

BASE = "https://example.test/"


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    monkeypatch.delattr(requests.sessions.Session, "send")


@pytest.fixture
def get(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(requests, "get", mock)
    return mock


def test_title_and_order_after_normalization():
    html = """
    <title> Example Page </title>
    <a href="/docs">Docs</a>
    <a href="https://example.test/about">About</a>
    <a href="/docs">Again</a>
    <a href="//example.test/docs">Same destination</a>
    <a href="http://example.test/docs">Other protocol</a>
    """
    page = parse_html(html, BASE)
    assert page.title == "Example Page"
    assert page.links == [BASE + "docs", BASE + "about", "http://example.test/docs"]
    assert page.count == 3


def test_missing_title():
    page = parse_html('<a href="../help">Help</a>', BASE + "docs/start")
    assert page.title == ""
    assert page.links == [BASE + "help"]


@pytest.mark.parametrize(
    "href",
    [
        " ",
        "#top",
        "mailto:user@example.test",
        "javascript:void(0)",
        "ftp://example.test/file",
        "https://bad host/",
        "https://example.test:99999/",
        "http://[broken",
    ],
)
def test_no_valid_links(href):
    page = parse_html(f'<a>Missing</a><a href="{href}">Skip</a>', BASE)
    assert page.links == []
    assert page.count == 0


def test_redirect_and_timeout(get):
    get.return_value = Mock(
        url=BASE + "new/index.html", headers={}, content=b'<a href="docs">Docs</a>'
    )
    page = WebInfoExtractor(timeout=3).extract(BASE)
    get.assert_called_once_with(BASE, timeout=3)
    assert page.links == [BASE + "new/docs"]


def test_cli_success(get, monkeypatch, capsys):
    get.return_value = Mock(
        url=BASE,
        headers={"Content-Type": "text/html; charset=utf-8"},
        text='<title>北京科技大学</title><a href="/docs">文档</a>',
    )
    monkeypatch.setattr(sys, "argv", ["web-info-extractor", BASE])
    main()
    output = capsys.readouterr()
    assert output.out == f"Title: 北京科技大学\nLinks: 1\n- {BASE}docs\n"
    assert output.err == ""


def test_http_failure(get):
    get.return_value.raise_for_status.side_effect = requests.HTTPError("404")
    with pytest.raises(requests.HTTPError, match="404"):
        WebInfoExtractor().extract(BASE)


@pytest.mark.parametrize(
    ("url", "message"), [("invalid-url", "Invalid URL"), (BASE, "timed out")]
)
def test_cli_error(url, message, monkeypatch, capsys):
    if url == BASE:
        monkeypatch.setattr(
            requests, "get", Mock(side_effect=requests.Timeout(message))
        )
    monkeypatch.setattr(sys, "argv", ["web-info-extractor", url])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "网页请求失败" in output.err
    assert message in output.err
