import argparse
import sys

import requests

from .extractor import WebInfoExtractor


def main() -> None:
    parser = argparse.ArgumentParser(description="提取网页标题和 HTTP(S) 链接")
    parser.add_argument("url", help="要访问的网页地址")
    args = parser.parse_args()

    try:
        info = WebInfoExtractor().extract(args.url)
    except requests.RequestException as exc:
        print(f"网页请求失败：{exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    print(f"Title: {info.title}")
    print(f"Links: {info.count}")
    for link in info.links:
        print(f"- {link}")
