# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=4,<5"]
# ///
"""Build a local HTML acceptance report beside its Markdown and original evidence."""

import argparse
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


def screenshot(root, href, caption):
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
    src = quote(path.as_posix())
    return (
        f'<a class="image" href="{src}" data-sha="{digest}">'
        f'<img loading="lazy" alt="" src="{src}"><span>{escape(caption or path.name)}</span></a>'
    )


def gallery(md, root, parts):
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
            pictures.append(screenshot(root, href, parts[i + 1].content))
        else:
            others.append(md.renderer.renderInline(parts[i:i + 3], md.options, {}))
        i += 3
    if not pictures:
        return None
    links = '<p>' + ' · '.join(others) + '</p>' if others else ''
    return '<div class="images">' + ''.join(pictures) + '</div>' + links


def render(source):
    raw = source.read_bytes()
    root = source.parent
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(raw.decode("utf-8-sig"))
    title, links, anchors = source.stem, [], set()
    nav_level = "h3" if any(t.tag == "h3" for t in tokens) else "h2"

    def local_image(renderer, items, index, options, env):
        item = items[index]
        return screenshot(root, item.attrGet("src"), item.content)

    md.add_render_rule("image", local_image)
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            name = tokens[i + 1].content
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
            html = gallery(md, root, tokens[i + 1].children)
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
    return Template((ASSETS / "report.html").read_text(encoding="utf-8")).substitute(
        title=escape(title), report=sha256(raw).hexdigest(), nav=" ".join(links),
        body=body, style=(ASSETS / "report.css").read_text(encoding="utf-8"),
        script=script, digest=digest,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path)
    parser.add_argument("-o", "--output", help="New .html filename in the same directory")
    args = parser.parse_args()
    try:
        source = args.markdown.resolve(strict=True)
        if source.suffix.lower() != ".md":
            parser.error("Choose a Markdown report (.md).")
        target = source.with_name(args.output) if args.output else source.with_suffix(".html")
        if target.suffix.lower() != ".html" or ":" in target.name or "\\" in target.name:
            parser.error("Use an .html filename without directories.")
        page = render(source)
        with target.open("x", encoding="utf-8", newline="\n") as output:
            output.write(page)
        print(target)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
