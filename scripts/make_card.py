#!/usr/bin/env python3
"""Build a personalized card with locally embedded photos."""
import argparse
import base64
import html
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "card.html"


def photo_data(path, scratch):
    if not path.is_file():
        raise ValueError(f"找不到照片 {path}")

    compressed = scratch / "photo.jpg"
    compressed.unlink(missing_ok=True)
    result = subprocess.run(
        ["sips", "-Z", "1600", "-s", "format", "jpeg", "-s", "formatOptions", "86",
         str(path.resolve()), "--out", str(compressed)],
        capture_output=True,
    )
    if result.returncode or not compressed.is_file():
        raise ValueError(f"无法读取照片 {path.name}。请尝试 JPEG 或 PNG。")

    encoded = base64.b64encode(compressed.read_bytes()).decode("ascii")
    return "data:image/jpeg;base64," + encoded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("photos", nargs="+", type=Path)
    args = parser.parse_args()
    name = args.name.strip()
    if not name:
        parser.error("请提供收件人名字。")
    if args.output.suffix.lower() not in {".html", ".htm"}:
        parser.error("输出文件须使用 .html 或 .htm 扩展名。")
    if args.output.exists() or args.output.is_symlink():
        parser.error("输出文件已存在，请选择一个新文件名。")
    if not shutil.which("sips"):
        parser.error("需要 macOS 的 sips 来处理照片。")
    try:
        with TemporaryDirectory() as scratch:
            photos = [photo_data(path, Path(scratch)) for path in args.photos]
        greeting = html.escape(f"{name}，圣诞快乐！")
        template = TEMPLATE.read_text(encoding="utf-8")
        page = template.replace("@@PHOTOS@@", json.dumps(photos))
        page = page.replace("@@GREETING@@", greeting)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as output:
            output.write(page)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(args.output.resolve())


if __name__ == "__main__":
    main()
