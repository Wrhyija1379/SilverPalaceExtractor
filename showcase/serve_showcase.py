#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local static server for the character showcase.

Serves the extractor root (so showcase/ can reach ../output/*.glb) at
http://127.0.0.1:8090/showcase/ and opens it in the default browser.
"""
from __future__ import annotations

import argparse
import mimetypes
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # SilverPalaceExtractor


class ShowcaseHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".webp": "image/webp",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".html": "text/html; charset=utf-8",
        ".md": "text/plain; charset=utf-8",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        # keep the console quiet; uncomment when debugging.
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="Silver Palace character showcase — local server")
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    handler = partial(ShowcaseHandler, directory=str(ROOT))
    port = args.port
    httpd = None
    for _ in range(50):
        try:
            httpd = ThreadingHTTPServer((args.host, port), handler)
            break
        except OSError:
            port += 1
    if httpd is None:
        print("无法找到可用端口")
        return 1
    httpd.daemon_threads = True
    url = f"http://{args.host}:{port}/showcase/"
    print("=" * 60)
    print("  白银之城 · 角色模型展示")
    print("=" * 60)
    print("  打开地址: " + url)
    print("  网页目录: " + str(HERE))
    print("  模型目录: " + str(ROOT / 'output'))
    print("  按 Ctrl+C 退出（关闭本窗口即停止服务）")
    print("-" * 60)
    print("  全部 16 位角色 / 81 个 GLB 部件 / 829 张贴图。")
    print("  需要本地服务才能加载 GLB（不能直接双击 index.html）。")
    print()

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        print("\n正在关闭…")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
