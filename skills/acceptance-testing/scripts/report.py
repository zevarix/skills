# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=4,<5", "Pillow>=12,<14"]
# ///
"""Build a local HTML acceptance report beside its Markdown and original evidence."""

import argparse
import json
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import re
from string import Template
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FORMATS = {".png", ".jpg", ".jpeg", ".webp"}


def screenshot(root, href, caption, images):
    url = urlsplit(href)
    name = unquote(url.path)
    path = Path(name)
    if (url.scheme or url.netloc or url.query or url.fragment or not name
            or name.startswith("/") or "\\" in name or ":" in name
            or ".." in path.parts or path.suffix.lower() not in FORMATS):
        raise ValueError(f"Expected a relative screenshot path: {href}")
    image = (root / path).resolve(strict=True)
    if not image.is_relative_to(root) or not image.is_file():
        raise ValueError(f"Expected a screenshot inside the report folder: {href}")
    digest = sha256(image.read_bytes()).hexdigest()
    images[path.as_posix()] = image, digest
    src = quote(path.as_posix())
    return (
        f'<a class="image" href="{src}" data-sha="{digest}">'
        f'<img loading="lazy" alt="" src="{src}"><span>{escape(caption or path.name)}</span></a>'
    )


def gallery(md, root, parts, images):
    """Only transform paragraphs made of labeled links. Leave prose intact."""
    pictures, others = [], []
    i = 0
    while i < len(parts):
        token = parts[i]
        if token.type in ("softbreak", "hardbreak") or (
            token.type == "text" and not token.content.strip(" ·|\t")
        ):
            i += 1
            continue
        if (token.type != "link_open" or i + 2 >= len(parts)
                or parts[i + 1].type != "text" or parts[i + 2].type != "link_close"):
            return None
        href = token.attrGet("href")
        target = urlsplit(href)
        if not target.scheme and Path(unquote(target.path)).suffix.lower() in FORMATS:
            pictures.append((href, parts[i + 1].content))
        else:
            others.append(md.renderer.renderInline(parts[i:i + 3], md.options, {}))
        i += 3
    if not pictures:
        return None
    links = '<p>' + ' · '.join(others) + '</p>' if others else ''
    gallery_html = ''.join(screenshot(root, href, caption, images) for href, caption in pictures)
    return '<div class="images">' + gallery_html + '</div>' + links


def guide_data(source, images):
    """Bind markers only to evidence already admitted by screenshot()."""
    if source is None:
        return "[]"
    guides = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(guides, list):
        raise ValueError("Expected a JSON array of review guides.")
    seen = set()
    for guide in guides:
        if not isinstance(guide, dict) or set(guide) != {
            "screenshot", "sha256", "width", "height", "marks", "question"
        }:
            raise ValueError("Each guide needs a screenshot, SHA-256, width, height, marks and question.")
        name = guide["screenshot"]
        if not isinstance(name, str) or name not in images or name in seen:
            raise ValueError(f"Unknown or repeated guide screenshot {name!r}.")
        seen.add(name)
        path, digest = images[name]
        if guide["sha256"] != digest:
            raise ValueError(f"The guide for {name} belongs to a different capture.")
        width, height = guide["width"], guide["height"]
        if (type(width) is not int or type(height) is not int
                or (width, height) != oriented_size(path)):
            raise ValueError(f"Guide dimensions do not match {name}.")
        question, marks = guide["question"], guide["marks"]
        if not isinstance(question, str) or not question.strip() or not isinstance(marks, list) or not marks:
            raise ValueError(f"Supply a question and at least one mark for {name}.")
        for mark in marks:
            if not isinstance(mark, list) or len(mark) not in (2, 4) or any(type(v) is not int for v in mark):
                raise ValueError(f"Use integer [x, y] or [x, y, width, height] marks for {name}.")
            x, y = mark[:2]
            w, h = mark[2:] or (1, 1)
            if not (0 <= x < x + w <= width and 0 <= y < y + h <= height):
                raise ValueError(f"Mark outside {name} or empty box.")
    return escape(json.dumps(guides))


def oriented_size(path):
    # Read metadata only. Match the browser's EXIF orientation, including JPEG.
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("Install Pillow to validate review guides.") from exc
    with Image.open(path) as image:
        return image.size[::-1] if image.getexif().get(274) in (5, 6, 7, 8) else image.size


def portable_body(body, images):
    """Transform only our rendered Markdown. Raw HTML is disabled."""
    from io import BytesIO
    from PIL import Image

    def embed(match):
        name = unquote(match[2])
        path, expected = images[name]
        content = path.read_bytes()
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"Screenshot changed during packaging: {name}")
        with Image.open(BytesIO(content), formats=("PNG", "JPEG", "WEBP")) as image:
            mime = Image.MIME[image.format]
            image.verify()
        return f'{match[1]}src="data:{mime};base64,{b64encode(content).decode()}"'

    # Keep link text but omit destinations and titles, including log paths.
    # The dialog still needs the original relative name for returned notes.
    body = re.sub(r'<a href="[^"]*"[^>]*>', '<a>', body)
    body = body.replace('<a class="image" href="', '<a class="image" href="#rv-view" data-path="')
    return re.sub(r'(<img [^>]*?)src="([^"]+)"', embed, body)


def visible_label(token):
    """Use the displayed words, including nested image labels, without link metadata."""
    parts = []
    for part in token.children or ():
        if part.type in ("text", "code_inline"):
            parts.append(part.content)
        elif part.type == "image":
            parts.append(visible_label(part))
        elif part.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts)


def render(source, guides=None, *, portable_from=None):
    images = {}
    raw = source.read_bytes()
    root = source.parent
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(raw.decode("utf-8-sig"))
    title, links, anchors = source.stem, [], set()
    nav_level = "h3" if any(t.tag == "h3" for t in tokens) else "h2"

    def local_image(renderer, items, index, options, env):
        item = items[index]
        return screenshot(root, item.attrGet("src"), visible_label(item), images)

    md.add_render_rule("image", local_image)
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            name = visible_label(tokens[i + 1])
            if token.tag == "h1":
                title = name
            short = re.sub(r"^#\d+ · ", "", name)
            slug = re.sub(r"[^\w-]+", "-", short.lower()).strip("-") or "section"
            if slug.startswith("rv-"):
                slug = "section-" + slug
            anchor = slug
            while anchor in anchors:
                anchor += "-2"
            anchors.add(anchor)
            token.attrSet("id", anchor)
            if token.tag == nav_level:
                label = name.split(" · ", 1)[0] if name.startswith("#") else name
                links.append(f'<a href="#{anchor}">{escape(label)}</a>')
        elif token.type == "paragraph_open" and token.level == 0:
            html = gallery(md, root, tokens[i + 1].children, images)
            if html:
                token.hidden = tokens[i + 2].hidden = True
                tokens[i + 1].type = "html_block"
                tokens[i + 1].content = html
        elif token.type == "inline" and any(t.type == "image" for t in token.children):
            if any(t.type == "link_open" for t in token.children):
                raise ValueError("Put screenshot images in their own paragraph, outside links.")

    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
    script = (ASSETS / "review.js").read_text(encoding="utf-8")
    digest = b64encode(sha256(script.encode()).digest()).decode()
    template = Template((ASSETS / "report.html").read_text(encoding="utf-8"))
    fields = dict(
        title=escape(title), report=sha256(raw).hexdigest(), nav=" ".join(links),
        style=(ASSETS / "report.css").read_text(encoding="utf-8"),
        script=script, digest=digest, guides=guide_data(guides, images),
    )
    page = template.substitute(fields, body=body, image_sources="'self' file:")
    if portable_from is None:
        return page
    if page != portable_from.read_text(encoding="utf-8"):
        raise ValueError("The gallery differs from the approved HTML. Review a fresh report first.")
    return template.substitute(fields, body=portable_body(body, images), image_sources="data:")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path)
    parser.add_argument("-o", "--output", help="New .html filename in the same directory")
    parser.add_argument("--guides", type=Path, help="Optional JSON questions and original-pixel markers")
    parser.add_argument("--portable-from", type=Path, metavar="APPROVED.html",
                        help="Embed only the screenshots from this reviewed gallery in a new file")
    args = parser.parse_args()
    try:
        source = args.markdown.resolve(strict=True)
        if source.suffix.lower() != ".md":
            parser.error("Choose a Markdown report (.md).")
        suffix = ".portable.html" if args.portable_from else ".html"
        target = source.with_name(args.output) if args.output else source.with_suffix(suffix)
        if target.suffix.lower() != ".html" or ":" in target.name or "\\" in target.name:
            parser.error("Use an .html filename without directories.")
        page = render(source, args.guides, portable_from=args.portable_from)
        with target.open("x", encoding="utf-8", newline="\n") as output:
            output.write(page)
        print(target)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
