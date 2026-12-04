from __future__ import annotations

import html
import re
import unicodedata
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, unquote, urlparse, urlsplit, urlunsplit

from bs4 import BeautifulSoup, NavigableString, Tag
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import inch
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch as inch_unit
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "SpiReasonStudiesSources"
PREVIEW_DIR = ROOT / "SpiReasonThreeBooksPreview"
PREVIEW_PDF = PREVIEW_DIR / "SpiReason_Studies_Preview.pdf"
OUTPUT_PDF = ROOT / "Kybalion_Studies_CoPilot_Proto.pdf"
TREE_MARKDOWN = ROOT / "Laegna_Notaku_Site_Obsidian_Tree.md"
SITE_ROOT = "https://laegna.notaku.site"
NOTION_ROOT = (
    "https://assorted-canopy-961.notion.site/"
    "Laegna-1a575bfc115480a38129e9a9787ab565"
)
SITEMAP_URL = f"{SITE_ROOT}/sitemap.xml"
PAGE_SIZE = (7 * inch_unit, 10 * inch_unit)
PREVIEW_HASH = None
FONT_CMAPS: dict[str, set[int]] = {}
MATH_ATOM = (
    r"(?:[A-Za-zΑ-Ωα-ω∞#][A-Za-z0-9_´′’#]*|\d+(?:\.\d+)?)"
)
MATH_VALUE = (
    rf"(?:{MATH_ATOM}|\(\s*{MATH_ATOM}(?:\s*[,;]\s*{MATH_ATOM})*\s*\))"
)
MATH_UNIT_EXPRESSION = (
    r"\d+(?:\.\d+)?\s*cm\s*\*\s*\d+(?:\.\d+)?\s*cm\s*=\s*"
    r"\(\s*\d+(?:\.\d+)?\s*\*\s*\d+(?:\.\d+)?\s*\)\s*cm\^2"
)
MATH_INLINE_PATTERN = re.compile(
    rf"(?<![\w])(?:{MATH_UNIT_EXPRESSION}|\d+\s*/\s*\d+|"
    rf"{MATH_ATOM}(?:\s*(?:=|→|↔|≠|≤|≥|≈|±|\+|−|×|÷|\*|\^)\s*"
    rf"{MATH_VALUE})+)"
    r"(?![\w])",
    flags=re.IGNORECASE,
)


@dataclass
class BookSource:
    number: str
    title: str
    source_name: str
    notaku_url: str
    notion_url: str
    icon: str
    accent: colors.Color
    pale: colors.Color
    body: Tag | None = None
    lamps: list[Tag] = field(default_factory=list)
    title_anchor: str = ""


@dataclass
class TopicNode:
    path: tuple[str, ...]
    url: str
    title: str
    summary: str
    order: int
    summary_available: bool = True
    children: list[TopicNode] = field(default_factory=list)


BOOKS = [
    BookSource(
        number="I",
        title="Laegna",
        source_name="Book1_I_Laegna",
        notaku_url=SITE_ROOT,
        notion_url=NOTION_ROOT,
        icon="●",
        accent=colors.HexColor("#9E2B25"),
        pale=colors.HexColor("#F8ECEA"),
        title_anchor="book-i-laegna",
    ),
    BookSource(
        number="II",
        title="Laegna Base Alphabet",
        source_name="Book2_II_Laegna_Base_Alphabet",
        notaku_url=f"{SITE_ROOT}/laegna-base-alphabet",
        notion_url=(
            "https://app.notion.com/p/"
            "Laegna-Base-Alphabet-1ad75bfc115480f99312f8a4834456f9?pvs=21"
        ),
        icon="◆",
        accent=colors.HexColor("#1D3B73"),
        pale=colors.HexColor("#EAF1FA"),
        title_anchor="book-ii-laegna-base-alphabet",
    ),
    BookSource(
        number="III",
        title="Bridging Discrete and Continuous Systems: "
        "Exploring Numbers, Geometry, and Infinity",
        source_name=(
            "Book3_III_Laegna_Base_Alphabet_slash_"
            "Bridging_Discrete_and_Continuous_Systems_"
            "Exploring_Numbers_Geometry_and_Infinity"
        ),
        notaku_url=(
            f"{SITE_ROOT}/laegna-base-alphabet/"
            "bridging-discrete-and-continuous-systems:-"
            "exploring-numbers-geometry-and-infinity"
        ),
        notion_url=(
            "https://app.notion.com/p/"
            "Bridging-Discrete-and-Continuous-Systems-"
            "Exploring-Numbers-Geometry-and-Infinity-"
            "1af75bfc1154808b8192fdc3d082e2f0?pvs=21"
        ),
        icon="✦",
        accent=colors.HexColor("#1F4E5F"),
        pale=colors.HexColor("#F3E9D2"),
        title_anchor="book-iii-bridging-discrete-continuous",
    ),
]


def register_fonts() -> None:
    global FONT_CMAPS
    font_dir = Path("/usr/share/fonts/truetype/dejavu")
    fallback_dir = Path("/tmp/laegna-pdf-fonts")
    font_files = {
        "StudySerif": "DejaVuSerif.ttf",
        "StudySerif-Bold": "DejaVuSerif-Bold.ttf",
        "StudySans": "DejaVuSans.ttf",
        "StudySans-Bold": "DejaVuSans-Bold.ttf",
        "StudyMono": "DejaVuSansMono.ttf",
    }
    for name, filename in font_files.items():
        path = font_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required PDF font is missing: {path}")
        pdfmetrics.registerFont(TTFont(name, str(path)))
    for alias, filename in (
        ("StudySerif-Italic", "DejaVuSerif.ttf"),
        ("StudySerif-BoldItalic", "DejaVuSerif-Bold.ttf"),
        ("StudySans-Italic", "DejaVuSans.ttf"),
    ):
        pdfmetrics.registerFont(TTFont(alias, str(font_dir / filename)))
    unicode_fonts = {
        "StudyDevanagari": fallback_dir / "devanagari-static.ttf",
        "StudyCJK": fallback_dir / "cjk-static.ttf",
    }
    for name, path in unicode_fonts.items():
        if not path.is_file():
            raise FileNotFoundError(f"Required Unicode fallback font is missing: {path}")
        if name == "StudyCJK":
            from fontTools.ttLib import TTFont as FontToolsFont

            source_font = FontToolsFont(path)
            name_table = source_font["name"]
            if not any(record.nameID == 6 for record in name_table.names):
                name_table.setName("StudyCJK-Regular", 6, 3, 1, 0x409)
                name_table.setName("StudyCJK", 1, 3, 1, 0x409)
                name_table.setName("Regular", 2, 3, 1, 0x409)
                named_path = fallback_dir / "cjk-named.ttf"
                source_font.save(named_path)
                path = named_path
        pdfmetrics.registerFont(TTFont(name, str(path)))

    FONT_CMAPS = {
        name: set(pdfmetrics.getFont(name).face.charToGlyph)
        for name in (
            "StudySerif",
            "StudySans",
            "StudyDevanagari",
            "StudyCJK",
        )
    }
    pdfmetrics.registerFontFamily(
        "StudySerif",
        normal="StudySerif",
        bold="StudySerif-Bold",
        italic="StudySerif-Italic",
        boldItalic="StudySerif-BoldItalic",
    )
    pdfmetrics.registerFontFamily(
        "StudySans",
        normal="StudySans",
        bold="StudySans-Bold",
        italic="StudySans-Italic",
        boldItalic="StudySans-Bold",
    )


def escaped_text(text: str) -> str:
    visible_text = []
    for character in text:
        codepoint = ord(character)
        if character == "\u23af":
            character = "\u2015"
        elif character == "\U0001f642":
            character = "\u263a"
        elif codepoint > 0xFFFF and not 0x20000 <= codepoint <= 0x2FA1F:
            character = f"[U+{codepoint:04X} {unicodedata.name(character, 'UNICODE SYMBOL')}]"
        elif (
            codepoint <= 0xFFFF
            and codepoint not in FONT_CMAPS["StudySerif"]
            and codepoint not in FONT_CMAPS["StudySans"]
            and not 0x0900 <= codepoint <= 0x097F
            and not 0x3400 <= codepoint <= 0x4DBF
            and not 0x4E00 <= codepoint <= 0x9FFF
            and not 0xF900 <= codepoint <= 0xFAFF
        ):
            if unicodedata.category(character) == "Cf":
                continue
            character = f"[U+{codepoint:04X} {unicodedata.name(character, 'UNICODE SYMBOL')}]"
        visible_text.append(character)

    def fallback_font(character: str) -> str | None:
        codepoint = ord(character)
        if 0x0900 <= codepoint <= 0x097F:
            if codepoint not in FONT_CMAPS["StudyDevanagari"]:
                raise ValueError(f"Devanagari font lacks U+{codepoint:04X}")
            return "StudyDevanagari"
        if (
            0x3400 <= codepoint <= 0x4DBF
            or 0x4E00 <= codepoint <= 0x9FFF
            or 0xF900 <= codepoint <= 0xFAFF
            or 0x20000 <= codepoint <= 0x2FA1F
        ):
            if codepoint not in FONT_CMAPS["StudyCJK"]:
                raise ValueError(f"CJK fallback font lacks U+{codepoint:04X}")
            return "StudyCJK"
        if codepoint in FONT_CMAPS["StudySerif"]:
            return None
        if codepoint in FONT_CMAPS["StudySans"]:
            return "StudySans"
        raise ValueError(f"No registered PDF font contains U+{codepoint:04X}")

    chunks: list[str] = []
    current_font: str | None = None
    current_text: list[str] = []

    def flush() -> None:
        if not current_text:
            return
        value = html.escape("".join(current_text), quote=False)
        if current_font:
            chunks.append(f'<font name="{current_font}">{value}</font>')
        else:
            chunks.append(value)
        current_text.clear()

    for character in "".join(visible_text):
        font = fallback_font(character)
        if font != current_font:
            flush()
            current_font = font
        current_text.append(character)
    flush()
    return "".join(chunks)


def image_markup(node: Tag) -> str:
    alt = normalized(node.get("alt", "") or node.get("title", ""))
    src = node.get("src", "")
    host = urlparse(src).netloc if src.startswith(("http://", "https://")) else ""
    label = alt or ("linked image" if node.find_parent("a") else f"image: {host or 'embedded'}")
    escaped_label = html.escape(f"[{label}]", quote=False)
    if src.startswith(("http://", "https://")) and not node.find_parent("a"):
        return f'<a href="{html.escape(encoded_url(src), quote=True)}">{escaped_label}</a>'
    return escaped_label


def normalized(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def heading_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def proofread_text(value: str) -> str:
    replacements = {
        "uttmost": "utmost",
        "unneccessary": "unnecessary",
        "altought": "although",
        "corresponing": "corresponding",
        "corresponsing": "corresponding",
        "correspondinly": "correspondingly",
        "varous": "various",
        "imporant": "important",
        "unkowns": "unknowns",
        "eucleidean": "euclidean",
        "tautologicall": "tautologically",
        "temporarly": "temporarily",
        "multiplicaiton": "multiplication",
        "my number are charged": "my numbers are charged",
    }
    for original, corrected in replacements.items():
        value = re.sub(
            re.escape(original),
            lambda match: (
                corrected.capitalize()
                if match.group(0)[0].isupper()
                else corrected
            ),
            value,
            flags=re.IGNORECASE,
        )
    return value


def math_markup(markup: str) -> str:
    def emphasize(match: re.Match[str]) -> str:
        return (
            '<font name="StudySerif-Bold" color="#1F4E5F" '
            f'backColor="#F3E9D2">{match.group(0)}</font>'
        )

    segments = re.split(r"((?:https?://|www\.)[^\s<>]+)", markup)
    return "".join(
        segment
        if segment.startswith(("http://", "https://", "www."))
        else MATH_INLINE_PATTERN.sub(emphasize, segment)
        for segment in segments
    )


def safe_anchor(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-") or "section"


def read_book_sources() -> None:
    for book in BOOKS:
        markdown_path = SOURCE_DIR / f"{book.source_name}.md"
        html_path = SOURCE_DIR / f"{book.source_name}.html"
        pdf_path = SOURCE_DIR / f"{book.source_name}.pdf"
        markdown = markdown_path.read_text(encoding="utf-8")
        soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "html.parser")
        article = soup.find("article")
        if article is None:
            raise ValueError(f"No article element in {html_path}")
        header = article.find("header", recursive=False)
        body = article.find("div", class_="page-body", recursive=False)
        if header is None or body is None:
            raise ValueError(f"Incomplete Notion HTML export: {html_path}")
        actual_title = normalized(header.get_text(" ", strip=True))
        if actual_title.casefold() != book.title.casefold():
            raise ValueError(
                f"Expected {book.title!r}, found {actual_title!r} in {html_path}"
            )
        markdown_lamps = sum(
            line.strip() == "💡" for line in markdown.splitlines()
        )
        book.lamps = list(body.select("aside[data-notion-callout]"))
        if len(book.lamps) != markdown_lamps:
            raise ValueError(
                f"Lamp mismatch for Book {book.number}: "
                f"Markdown has {markdown_lamps}, HTML has {len(book.lamps)}"
            )
        source_pdf = PdfReader(str(pdf_path))
        pdf_text = normalized(
            " ".join(page.extract_text() or "" for page in source_pdf.pages)
        )
        html_text = normalized(article.get_text(" ", strip=True))
        if not source_pdf.pages or len(pdf_text) < len(html_text) * 0.85:
            raise ValueError(
                f"Source PDF appears incomplete for Book {book.number}: "
                f"{len(source_pdf.pages)} pages, "
                f"{len(pdf_text)} extracted characters vs {len(html_text)} "
                "characters in the HTML export"
            )
        if book.title.casefold() not in pdf_text.casefold():
            raise ValueError(f"Source PDF title is missing: {pdf_path}")
        book.body = body


def encoded_url(url: str) -> str:
    parts = urlsplit(url)
    path = quote(parts.path, safe="/:%@!$&'()*+,;=-._~%")
    query = quote(parts.query, safe="=&?/:@!$'()*+,;%-._~")
    return urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def book_for_url(url: str) -> BookSource | None:
    path = unquote(urlsplit(url).path).rstrip("/").casefold()
    return next(
        (
            book
            for book in BOOKS
            if unquote(urlsplit(book.notaku_url).path).rstrip("/").casefold() == path
        ),
        None,
    )


def first_sentence(text: str, limit: int = 205) -> str:
    text = normalized(text)
    if len(text) <= limit:
        return text
    boundary = re.search(r"[.!?](?:\s|$)", text[: limit + 1])
    if boundary and boundary.end() > 45:
        return text[: boundary.end()].strip()
    clipped = text[: limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{clipped}…"


def fetch_topic_page(url: str) -> tuple[str, str]:
    request = urllib.request.Request(
        encoded_url(url),
        headers={
            "User-Agent": "SpiReason-Studies-Prototype/1.0",
            "Accept": "text/html",
        },
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        raw = response.read(4 * 1024 * 1024)
    soup = BeautifulSoup(raw, "html.parser")
    title = ""
    if soup.title:
        title = normalized(soup.title.get_text(" ", strip=True))
        title = re.sub(r"\s*[|–-]\s*Laegna\s*$", "", title, flags=re.I)
    main = soup.find("main")
    if main is None:
        return title, ""
    if not title:
        heading = main.find("h1")
        if heading:
            title = normalized(heading.get_text(" ", strip=True))
    for block in main.select(".notion-text"):
        if block.find_parent(class_="notion-text"):
            continue
        text = normalized(block.get_text(" ", strip=True))
        if text and heading_key(text) != heading_key(title):
            if len(text) >= 25:
                return title, first_sentence(text)
    for paragraph in main.find_all(["p", "li"]):
        text = normalized(paragraph.get_text(" ", strip=True))
        if len(text) >= 25:
            return title, first_sentence(text)
    return title, ""


def sitemap_urls() -> list[str]:
    request = urllib.request.Request(
        SITEMAP_URL,
        headers={"User-Agent": "SpiReason-Studies-Prototype/1.0"},
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        root = ET.fromstring(response.read())
    namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [
        item.text
        for item in root.findall(".//s:loc", namespace)
        if item.text
    ]
    if SITE_ROOT not in urls:
        raise ValueError(f"The public sitemap did not include {SITE_ROOT}")
    return urls


def fallback_title(slug: str) -> str:
    return re.sub(r"\s+", " ", unquote(slug).replace("-", " ")).strip().title()


def build_topic_tree() -> tuple[TopicNode, int, int]:
    urls = sitemap_urls()
    root = TopicNode(
        path=(),
        url=SITE_ROOT,
        title="Laegna",
        summary="The public site’s introduction and top-level index.",
        order=-1,
    )
    nodes: dict[tuple[str, ...], TopicNode] = {(): root}
    page_data: dict[str, tuple[str, str] | None] = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(fetch_topic_page, url): url for url in urls}
        for future in as_completed(futures):
            url = futures[future]
            try:
                page_data[url] = future.result()
            except (OSError, TimeoutError, urllib.error.URLError):
                page_data[url] = None

    unavailable = 0
    for order, url in enumerate(urls):
        path = tuple(
            unquote(part)
            for part in urlparse(url).path.strip("/").split("/")
            if part
        )
        if not path:
            title, summary = page_data[url] or ("Laegna", root.summary)
            root.title = title or "Laegna"
            root.summary = summary or root.summary
            root.summary_available = page_data[url] is not None
            if not root.summary_available:
                unavailable += 1
            continue
        node_path: tuple[str, ...] = ()
        for depth, part in enumerate(path, start=1):
            node_path = path[:depth]
            if node_path not in nodes:
                parent = nodes[node_path[:-1]]
                page_url = url if depth == len(path) else (
                    f"{SITE_ROOT}/"
                    + "/".join(quote(segment, safe=":-_'()!.") for segment in node_path)
                )
                node = TopicNode(
                    path=node_path,
                    url=page_url,
                    title=fallback_title(part),
                    summary=f"Section grouping pages about {fallback_title(part)}.",
                    order=order,
                    summary_available=False,
                )
                nodes[node_path] = node
                parent.children.append(node)
        node = nodes[path]
        node.url = url
        result = page_data[url]
        if result is None:
            unavailable += 1
            node.summary = (
                f"Sitemap entry in {fallback_title(path[-2]) if len(path) > 1 else 'Laegna'} "
                f"for the topic {fallback_title(path[-1])}."
            )
            node.summary_available = False
            continue
        title, summary = result
        node.title = title or fallback_title(path[-1])
        node.summary = summary or (
            f"An indexed Laegna page about {node.title}."
        )
        node.summary_available = bool(summary)
        if not summary:
            unavailable += 1
    return root, len(urls), unavailable


def flatten_tree(node: TopicNode, depth: int = 1):
    yield node, depth
    for child in sorted(node.children, key=lambda item: item.order):
        yield from flatten_tree(child, depth + 1)


def write_tree_markdown(root: TopicNode, total_pages: int, unavailable: int) -> None:
    lines = [
        "# Big Topics of Laegna.Notaku.Site and Laegna Notion So, an Obsidian Tree",
        "",
        (
            f"Snapshot of the public Notaku sitemap on {date.today().isoformat()}: "
            f"{total_pages} indexed pages. Titles link to the live site; `[*]` is "
            "a compact second link for navigation. Each note is a short opening "
            "description from the page where available."
        ),
        "",
    ]
    for node, depth in flatten_tree(root):
        url = encoded_url(node.url)
        title = node.title.replace("[", "\\[").replace("]", "\\]")
        book = book_for_url(node.url)
        book_note = (
            f" — Book {book.number} · {len(book.lamps)} lamps"
            if book
            else ""
        )
        lines.append(
            f'{"  " * (depth - 1)}- [{title}](<{url}>) '
            f'[*](<{url}>){book_note} — {node.summary}'
        )
    if unavailable:
        lines.extend(
            [
                "",
                (
                    f"Note: {unavailable} page summaries could not be fetched; "
                    "their sitemap positions and page titles are still listed."
                ),
            ]
        )
    TREE_MARKDOWN.write_text("\n".join(lines) + "\n", encoding="utf-8")


def register_styles() -> dict[str, ParagraphStyle]:
    sample = getSampleStyleSheet()
    styles = {
        "body": ParagraphStyle(
            "StudyBody",
            parent=sample["BodyText"],
            fontName="StudySerif",
            fontSize=9.3,
            leading=13.2,
            textColor=colors.HexColor("#242424"),
            alignment=TA_LEFT,
            spaceAfter=6,
            allowWidows=0,
            allowOrphans=0,
        ),
        "intro": ParagraphStyle(
            "StudyIntro",
            parent=sample["BodyText"],
            fontName="StudySerif",
            fontSize=10.2,
            leading=15,
            textColor=colors.HexColor("#242424"),
            spaceAfter=9,
        ),
        "quote": ParagraphStyle(
            "StudyQuote",
            parent=sample["BodyText"],
            fontName="StudySerif-Italic",
            fontSize=9,
            leading=13,
            leftIndent=16,
            rightIndent=12,
            borderColor=colors.HexColor("#A67C00"),
            borderWidth=0.5,
            borderPadding=6,
            backColor=colors.HexColor("#FBF8F1"),
            spaceBefore=4,
            spaceAfter=8,
        ),
        "code": ParagraphStyle(
            "StudyCode",
            parent=sample["Code"],
            fontName="StudyMono",
            fontSize=7.6,
            leading=10,
            backColor=colors.HexColor("#F1F1F1"),
            borderPadding=5,
            spaceBefore=4,
            spaceAfter=7,
        ),
        "small": ParagraphStyle(
            "StudySmall",
            parent=sample["BodyText"],
            fontName="StudySans",
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#555555"),
            spaceAfter=4,
        ),
        "lamp": ParagraphStyle(
            "StudyLamp",
            parent=sample["BodyText"],
            fontName="StudySerif",
            fontSize=9.1,
            leading=13.2,
            leftIndent=8,
            rightIndent=5,
            borderWidth=0.45,
            borderPadding=6,
            spaceBefore=2,
            spaceAfter=5,
            allowWidows=0,
            allowOrphans=0,
        ),
        "table_cell": ParagraphStyle(
            "StudyTableCell",
            parent=sample["BodyText"],
            fontName="StudySerif",
            fontSize=7.7,
            leading=9.8,
            spaceAfter=1,
        ),
        "table_header": ParagraphStyle(
            "StudyTableHeader",
            parent=sample["BodyText"],
            fontName="StudySans-Bold",
            fontSize=7.5,
            leading=9.2,
            spaceAfter=1,
        ),
        "list": ParagraphStyle(
            "StudyList",
            parent=sample["BodyText"],
            fontName="StudySerif",
            fontSize=9.3,
            leading=13.1,
            leftIndent=14,
            firstLineIndent=-11,
            spaceAfter=4,
        ),
    }
    return styles


class SectionHeading(Paragraph):
    def __init__(
        self,
        text: str,
        style: ParagraphStyle,
        bookmark_name: str,
        outline_level: int,
    ):
        super().__init__(text, style)
        self.bookmark_name = bookmark_name
        self.outline_level = outline_level


class LampIcon(Flowable):
    def __init__(self, accent: colors.Color):
        super().__init__()
        self.accent = accent
        self.width = 22
        self.height = 15

    def draw(self):
        canvas = self.canv
        canvas.saveState()
        canvas.setStrokeColor(self.accent)
        canvas.setFillColor(self.accent)
        canvas.setLineWidth(1.3)
        canvas.circle(8, 10, 4.4, stroke=1, fill=0)
        canvas.line(5.5, 6.8, 6.5, 4.3)
        canvas.line(10.5, 6.8, 9.5, 4.3)
        canvas.line(6.5, 4.3, 9.5, 4.3)
        canvas.line(6.9, 2.5, 9.1, 2.5)
        canvas.line(7.2, 0.9, 8.8, 0.9)
        canvas.restoreState()


class StudyDocTemplate(BaseDocTemplate):
    def __init__(self, filename: Path, cover_image: bytes):
        self.cover_image = cover_image
        self.last_outline_level = -1
        super().__init__(
            str(filename),
            pagesize=PAGE_SIZE,
            leftMargin=0.86 * inch,
            rightMargin=0.72 * inch,
            topMargin=0.82 * inch,
            bottomMargin=0.72 * inch,
            title="SpiReason Studies — three-book prototype beta",
            author="Tambet Väli; GitHub Copilot; Claude Sonnet",
            subject="Laegna source studies, original lamps, and a public-site topic tree",
        )
        cover_frame = Frame(
            0,
            0,
            PAGE_SIZE[0],
            PAGE_SIZE[1],
            id="cover",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        content_frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            PAGE_SIZE[0] - self.leftMargin - self.rightMargin,
            PAGE_SIZE[1] - self.topMargin - self.bottomMargin,
            id="content",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        self.addPageTemplates(
            [
                PageTemplate(
                    id="cover",
                    frames=[cover_frame],
                    onPage=self.draw_cover,
                ),
                PageTemplate(
                    id="content",
                    frames=[content_frame],
                    onPage=self.draw_page_chrome,
                ),
            ]
        )

    def draw_cover(self, canvas, document):
        canvas.saveState()
        canvas.drawImage(
            ImageReader(BytesIO(self.cover_image)),
            0,
            0,
            width=PAGE_SIZE[0],
            height=PAGE_SIZE[1],
            preserveAspectRatio=False,
        )
        cx = PAGE_SIZE[0] / 2
        canvas.setFillColor(colors.HexColor("#9E2B25"))
        canvas.setFont("StudySans-Bold", 9)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 1.55 * inch, "LAEGNA  •  STUDIES")
        canvas.setFont("StudySans-Bold", 31)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 2.23 * inch, "SpiReason Studies")
        canvas.setStrokeColor(colors.HexColor("#A67C00"))
        canvas.setLineWidth(1)
        canvas.line(cx - 1.1 * inch, PAGE_SIZE[1] - 2.43 * inch, cx + 1.1 * inch, PAGE_SIZE[1] - 2.43 * inch)
        canvas.setFont("StudySans", 14)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 2.82 * inch, "Laegna · three source books")
        canvas.setFont("StudySans-Bold", 11)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 3.55 * inch, "Tambet Väli")
        canvas.setFont("StudySans", 8.5)
        canvas.setFillColor(colors.HexColor("#5E3028"))
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 3.75 * inch, "Author")
        canvas.setFont("StudySans-Bold", 10)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 4.18 * inch, "GitHub Copilot")
        canvas.setFont("StudySans", 8.2)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 4.37 * inch, "Editorial compilation prototype")
        canvas.setFont("StudySans-Bold", 10)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 4.66 * inch, "Claude Sonnet")
        canvas.setFont("StudySans", 8.2)
        canvas.drawCentredString(cx, PAGE_SIZE[1] - 4.85 * inch, "Preview Layout Editor")
        note = (
            "This edition is not identical to book, and is separate project - "
            "prototype beta of GitHub CoPilot."
        )
        note_style = ParagraphStyle(
            "CoverBetaNote",
            fontName="StudySans",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#56261F"),
            alignment=TA_CENTER,
        )
        paragraph = Paragraph(escaped_text(note), note_style)
        note_width = 4.9 * inch
        note_height = paragraph.wrap(note_width, 0.65 * inch)[1]
        panel_x = 0.42 * inch
        panel_y = 0.72 * inch
        panel_width = PAGE_SIZE[0] - 0.84 * inch
        panel_height = 1.25 * inch
        canvas.setFillColor(colors.HexColor("#FFF9F2"))
        canvas.setFillAlpha(0.92)
        canvas.setStrokeColor(colors.HexColor("#A67C00"))
        canvas.setStrokeAlpha(0.9)
        canvas.roundRect(
            panel_x,
            panel_y,
            panel_width,
            panel_height,
            7,
            stroke=1,
            fill=1,
        )
        canvas.setFillAlpha(1)
        canvas.setStrokeAlpha(1)
        paragraph.drawOn(
            canvas,
            (PAGE_SIZE[0] - note_width) / 2,
            1.55 * inch - note_height / 2,
        )
        canvas.setFillColor(colors.HexColor("#56261F"))
        canvas.setFont("StudySans", 8)
        canvas.drawCentredString(
            cx,
            0.96 * inch,
            "3 books  •  47 original lamp blocks  •  public-site topic map",
        )
        canvas.restoreState()

    def draw_page_chrome(self, canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#A67C00"))
        canvas.setLineWidth(0.45)
        y = PAGE_SIZE[1] - 0.48 * inch
        canvas.line(self.leftMargin, y, PAGE_SIZE[0] - self.rightMargin, y)
        canvas.setFillColor(colors.HexColor("#9E2B25"))
        canvas.setFont("StudySans", 7.5)
        canvas.drawString(self.leftMargin, y + 0.11 * inch, "SPIREASON STUDIES")
        canvas.drawRightString(
            PAGE_SIZE[0] - self.rightMargin,
            y + 0.11 * inch,
            "Laegna · source edition",
        )
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.setFont("StudySans", 8)
        canvas.drawCentredString(PAGE_SIZE[0] / 2, 0.38 * inch, str(document.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        bookmark = getattr(flowable, "bookmark_name", None)
        if not bookmark:
            return
        title = flowable.getPlainText().strip()
        self.canv.bookmarkPage(bookmark)
        level = min(flowable.outline_level, self.last_outline_level + 1, 8)
        self.canv.addOutlineEntry(
            title[:160],
            bookmark,
            level=level,
            closed=False,
        )
        self.last_outline_level = level


def pale_tint(color: colors.Color, strength: float = 0.88) -> colors.Color:
    return colors.Color(
        color.red * (1 - strength) + strength,
        color.green * (1 - strength) + strength,
        color.blue * (1 - strength) + strength,
    )


def make_styles(palette: BookSource | None, shared: dict[str, ParagraphStyle]):
    accent = palette.accent if palette else colors.HexColor("#9E2B25")
    pale = palette.pale if palette else colors.HexColor("#F8ECEA")
    result = dict(shared)
    for level in range(1, 7):
        sizes = {1: 19, 2: 15, 3: 12.5, 4: 11, 5: 10, 6: 9.5}
        result[f"h{level}"] = ParagraphStyle(
            f"Heading{level}-{accent.hexval()}",
            fontName="StudySans-Bold",
            fontSize=sizes[level],
            leading=sizes[level] * 1.22,
            textColor=accent if level <= 2 else colors.HexColor("#333333"),
            spaceBefore=15 if level <= 2 else 9,
            spaceAfter=6,
            keepWithNext=True,
        )
    result["lamp"] = ParagraphStyle(
        f"Lamp-{accent.hexval()}",
        parent=shared["lamp"],
        borderColor=accent,
        backColor=pale,
    )
    result["list"] = ParagraphStyle(
        f"List-{accent.hexval()}",
        parent=shared["list"],
        textColor=colors.HexColor("#242424"),
    )
    return result


def inline_markup(node, styles: dict[str, ParagraphStyle]) -> str:
    if isinstance(node, NavigableString):
        text = str(node).replace("\u200b", "").replace("\ufeff", "")
        escaped = escaped_text(proofread_text(re.sub(r"\s+", " ", text)))
        return escaped if node.find_parent("a") else math_markup(escaped)
    if not isinstance(node, Tag):
        return ""
    if node.name in ("script", "style", "svg", "button"):
        return ""
    if node.name == "br":
        return "<br/>"
    children = "".join(inline_markup(child, styles) for child in node.children)
    wrappers = {
        "b": "b",
        "strong": "b",
        "i": "i",
        "em": "i",
        "u": "u",
        "del": "strike",
        "s": "strike",
        "strike": "strike",
        "sup": "super",
        "sub": "sub",
    }
    if node.name in wrappers:
        tag_name = wrappers[node.name]
        return f"<{tag_name}>{children}</{tag_name}>"
    if node.name == "code":
        return f'<font name="StudyMono">{children}</font>'
    if node.name == "a":
        href = node.get("href", "")
        if not children.strip():
            children = escaped_text("[linked resource]")
        if href.startswith(("http://", "https://", "mailto:", "#")):
            return f'<a href="{html.escape(href, quote=True)}">{children}</a>'
        return children
    if node.name == "img":
        return image_markup(node)
    if node.name in ("p", "div", "li"):
        return children + "<br/>"
    return children


def inline_text(node) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    if node.name == "br":
        return " "
    if node.name == "img":
        return node.get("alt", "") or "[linked image]"
    return "".join(inline_text(child) for child in node.children)


def add_paragraph(
    story: list,
    tag: Tag,
    styles: dict[str, ParagraphStyle],
    style_name: str = "body",
):
    markup = "".join(inline_markup(child, styles) for child in tag.children).strip()
    if markup and (normalized(tag.get_text(" ", strip=True)) or tag.find("img")):
        story.append(Paragraph(markup, styles[style_name]))


def list_items(
    tag: Tag,
    styles: dict[str, ParagraphStyle],
    accent: colors.Color,
    depth: int = 0,
):
    ordered = tag.name == "ol"
    for index, item in enumerate(tag.find_all("li", recursive=False), start=1):
        nested = [child for child in item.find_all(["ul", "ol"], recursive=False)]
        main_parts = []
        for child in item.children:
            if isinstance(child, Tag) and child.name in ("ul", "ol"):
                continue
            main_parts.append(inline_markup(child, styles))
        content = "".join(main_parts).strip()
        bullet = f"{index}." if ordered else "•"
        prefix = (
            f'<font name="StudySans-Bold" '
            f'color="#{accent.hexval()[-6:]}">'
            f"{bullet}</font> "
        )
        if content:
            style = ParagraphStyle(
                f"ListDepth{depth}-{accent.hexval()}",
                parent=styles["list"],
                leftIndent=14 + depth * 10,
                firstLineIndent=-11,
            )
            yield Paragraph(prefix + content, style)
        for sublist in nested:
            yield from list_items(sublist, styles, accent, depth + 1)


def table_flowable(
    tag: Tag,
    styles: dict[str, ParagraphStyle],
    accent: colors.Color,
    available_width: float,
):
    rows = []
    header_rows = 0
    for row in tag.find_all("tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if not cells:
            continue
        is_header = any(cell.name == "th" for cell in cells)
        if is_header and not rows:
            header_rows = 1
        cell_style = styles["table_header"] if is_header else styles["table_cell"]
        row_data = []
        for cell in cells:
            parts = []
            for child in cell.children:
                if isinstance(child, Tag) and child.name in ("ul", "ol"):
                    parts.append(
                        escaped_text(" · ".join(
                            normalized(item.get_text(" ", strip=True))
                            for item in child.find_all("li", recursive=False)
                        ))
                    )
                else:
                    parts.append(inline_markup(child, styles))
            markup = "<br/>".join(part for part in parts if part)
            row_data.append(Paragraph(markup or " ", cell_style))
        rows.append(row_data)
    if not rows:
        return None
    column_count = max(len(row) for row in rows)
    for row in rows:
        row.extend(
            [Paragraph(" ", styles["table_cell"])]
            * (column_count - len(row))
        )
    widths = [available_width / column_count] * column_count
    table = Table(
        rows,
        colWidths=widths,
        repeatRows=header_rows,
        hAlign="LEFT",
        splitByRow=1,
    )
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7B7B7")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header_rows:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), pale_tint(accent)))
    table.setStyle(TableStyle(commands))
    return table


def render_callout(
    tag: Tag,
    story: list,
    styles: dict[str, ParagraphStyle],
    accent: colors.Color,
    available_width: float,
):
    story.append(LampIcon(accent))
    direct_divs = tag.find_all("div", recursive=False)
    content = direct_divs[-1] if len(direct_divs) > 1 else tag
    render_blocks(
        content,
        story,
        styles,
        accent,
        available_width,
        in_lamp=True,
    )


def render_blocks(
    parent: Tag,
    story: list,
    styles: dict[str, ParagraphStyle],
    accent: colors.Color,
    available_width: float,
    in_lamp: bool = False,
    list_depth: int = 0,
    heading_offset: int = 0,
):
    for child in parent.children:
        if isinstance(child, NavigableString):
            if normalized(str(child)):
                story.append(
                    Paragraph(
                        math_markup(
                            escaped_text(
                                proofread_text(normalized(str(child)))
                            )
                        ),
                        styles["body"],
                    )
                )
            continue
        if not isinstance(child, Tag):
            continue
        if child.name in ("script", "style", "nav", "footer"):
            continue
        if child.name == "aside" and child.has_attr("data-notion-callout"):
            render_callout(child, story, styles, accent, available_width)
            continue
        if re.fullmatch(r"h[1-6]", child.name):
            source_level = int(child.name[1])
            style_level = min(source_level, 6)
            title = normalized(child.get_text(" ", strip=True))
            if not title:
                continue
            original_id = child.get("id")
            anchor = safe_anchor(
                f"{original_id or title}-{len(story)}"
            )
            markup = "".join(
                inline_markup(part, styles) for part in child.children
            )
            heading_flowable = SectionHeading(
                markup,
                styles[f"h{style_level}"],
                anchor,
                min(source_level - 1 + heading_offset, 8),
            )
            story.append(heading_flowable)
            source_title_anchors.setdefault(heading_key(title), anchor)
            continue
        if child.name == "p":
            if in_lamp:
                style = styles["lamp"]
                markup = "".join(inline_markup(part, styles) for part in child.children)
                if markup.strip() and normalized(child.get_text(" ", strip=True)):
                    story.append(Paragraph(markup, style))
            else:
                add_paragraph(story, child, styles)
            continue
        if child.name in ("ul", "ol"):
            story.extend(list_items(child, styles, accent, list_depth))
            continue
        if child.name == "table":
            table = table_flowable(child, styles, accent, available_width)
            if table is not None:
                story.extend([Spacer(1, 3), table, Spacer(1, 5)])
            continue
        if child.name == "blockquote":
            quote_styles = dict(styles)
            quote_style = ParagraphStyle(
                f"Quote-{accent.hexval()}-{len(story)}",
                parent=styles["quote"],
                borderColor=accent,
                backColor=pale_tint(accent, 0.94),
            )
            for block in child.find_all(["p"], recursive=False):
                markup = "".join(inline_markup(part, styles) for part in block.children)
                if markup.strip():
                    story.append(Paragraph(markup, quote_style))
            for nested in child.find_all(["ul", "ol"], recursive=False):
                story.extend(list_items(nested, styles, accent, list_depth + 1))
            continue
        if child.name == "pre":
            text = child.get_text("\n", strip=False).strip("\n")
            if text:
                story.append(Preformatted(text, styles["code"], maxLineLength=96))
            continue
        if child.name == "hr":
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.6,
                    color=accent,
                    spaceBefore=5,
                    spaceAfter=8,
                )
            )
            continue
        if child.name in ("img",):
            alt = normalized(child.get("alt", ""))
            if alt:
                story.append(Paragraph(image_markup(child), styles["small"]))
            continue
        if child.name in ("ul", "ol"):
            story.extend(list_items(child, styles, accent, list_depth))
            continue
        render_blocks(
            child,
            story,
            styles,
            accent,
            available_width,
            in_lamp=in_lamp,
            list_depth=list_depth,
            heading_offset=heading_offset,
        )


source_title_anchors: dict[str, str] = {}


def make_heading(
    title: str,
    anchor: str,
    outline_level: int,
    style: ParagraphStyle,
) -> SectionHeading:
    return SectionHeading(
        escaped_text(title),
        style,
        safe_anchor(anchor),
        outline_level,
    )


def build_story(
    tree_root: TopicNode,
    tree_count: int,
    unavailable: int,
    cover_data: bytes,
) -> tuple[StudyDocTemplate, list]:
    shared = register_styles()
    source_title_anchors.clear()
    frame_width = PAGE_SIZE[0] - 0.86 * inch - 0.72 * inch
    story = [NextPageTemplate("content"), PageBreak()]
    default_styles = make_styles(None, shared)

    story.append(make_heading("About this Edition", "about-this-edition", 0, default_styles["h1"]))
    story.append(
        Paragraph(
            "This SpiReason Studies prototype brings together the three supplied "
            "Notion-export texts as one volume: <i>Laegna</i>, <i>Laegna Base "
            "Alphabet</i>, and <i>Bridging Discrete and Continuous Systems</i>. "
            "The Markdown, HTML, and PDF versions were cross-checked; the HTML "
            "exports provide the typesetting source, while the PDFs and Markdown "
            "exports were used to check coverage and lamp counts.",
            shared["intro"],
        )
    )
    story.append(
        Paragraph(
            "The source passages are retained in their original wording and "
            "sequence, with only unmistakable typographical or grammatical "
            "errors corrected. Laegna’s coined vocabulary and letter-sensitive "
            "syntax—including <i>laegna</i>, <i>logecs</i>, <i>negotion</i>, and "
            "<i>posetion</i>—are preserved; unclear constructions remain close "
            "to the source. New editorial material is confined to this "
            "introduction, reading notes, source notes, the repeated lamp "
            "register, and the final site tree. "
            "The system’s philosophical and mathematical proposals are presented "
            "as the author’s material; this prototype does not certify them as "
            "established results in standard mathematics or science.",
            shared["body"],
        )
    )
    story.append(
        make_heading(
            "Project contributors and source history",
            "project-contributors",
            1,
            default_styles["h2"],
        )
    )
    story.append(
        Paragraph(
            "<b>Tambet Väli — source author.</b> Born 4 April 1983 in Tartu, "
            "Estonia. The Laegna work represented here reflects approximately "
            "13 years of independent research. At the time this prototype was "
            "prepared, Tambet was in Barcelona, where he had spent the "
            "preceding three years. These details are included only as context "
            "for this project.",
            shared["body"],
        )
    )
    story.append(
        Paragraph(
            "<b>GitHub Copilot — editorial compiler.</b> For this prototype, "
            "Copilot assembled the three source books, preserved the in-text "
            "lamps and counts, prepared the repeated register and site tree, "
            "and applied conservative copyedits and layout. "
            "<b>Claude Sonnet — Preview Layout Editor.</b> This credit refers "
            "to the study preview’s visual-layout role. The three cover credits "
            "distinguish the source author, editorial compilation, and "
            "preview-layout roles; they do not imply shared authorship of the "
            "original Laegna texts.",
            shared["body"],
        )
    )
    story.append(
        Paragraph(
            "Some contextual mini-articles and generated explanations in the "
            "source material were developed with AI assistance, including "
            "ChatGPT and Copilot, in response to Tambet’s questions, chosen "
            "aspects, and insights during collaborative inquiry into specialist "
            "topics. The source exports do not consistently identify every "
            "such contribution, so exact passage-by-passage attribution cannot "
            "always be established here.",
            shared["small"],
        )
    )
    story.append(make_heading("A suggested study method", "study-method", 1, default_styles["h2"]))
    for item in [
        "Read each lamp in place, including the paragraph or section immediately before and after it.",
        "Record the lamp’s source book and surrounding heading before adding it to the repeated register; the register preserves the original block rather than replacing its context.",
        "Separate definitions, proposed theorems, analogies, hypotheses, and measured claims in study notes. Check a claim against its cited source before treating it as standard science.",
        "Compare repeated terms across the three books, then keep one working definition and record meaningful differences instead of silently harmonizing them.",
        "Return to the lamp register after reading the books and use it as an index of statements to revisit, not as a substitute for the full argument.",
    ]:
        story.append(
            Paragraph(
                f'<font name="StudySans-Bold" color="#9E2B25">•</font> '
                f"{escaped_text(item)}",
                shared["list"],
            )
        )
    story.append(
        make_heading(
            "Editorial Reading Notes",
            "editorial-reading-notes",
            1,
            default_styles["h2"],
        )
    )
    for note in [
        (
            "1. The repository describes these texts as early conceptual "
            "materials in a larger system. The author’s technical terms and "
            "letter connections are part of the source language, not spelling "
            "errors; later definitions and formal work should be consulted "
            "before treating a term as standardized."
        ),
        (
            "2. The word “theorem” is retained wherever the source uses it. "
            "A reader should distinguish an author-defined claim from a "
            "theorem established by stated definitions and proof in a standard "
            "mathematical framework."
        ),
        (
            '3. The related <a href="https://spireason.neocities.org/lifeanddeath.html">'
            "How to read metaphors</a> page distinguishes literal, biological "
            "uses of life and death from metaphorical, emotional, and spiritual "
            "uses. Read such terms in their local context; this note does not "
            "resolve the source’s intended meaning for the reader."
        ),
    ]:
        story.append(Paragraph(note, shared["small"]))
    story.append(
        make_heading(
            "Notation snapshots from Book I",
            "notation-snapshots",
            1,
            default_styles["h2"],
        )
    )
    story.append(
        Paragraph(
            "These source expressions are set apart for legibility, not "
            "redefined; read them with the surrounding explanation in Book I.",
            shared["small"],
        )
    )
    formula_style = ParagraphStyle(
        "StudyMathBox",
        fontName="StudySerif-Bold",
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F4E5F"),
    )
    formula_box = Table(
        [
            [Paragraph(math_markup(escaped_text(expression)), formula_style)]
            for expression in (
                "N = (#N, #N’)",
                "I = (A, O)",
                "O = (O, O)",
                "A = (A, A)",
            )
        ],
        colWidths=[frame_width],
        hAlign="LEFT",
    )
    formula_box.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#1F4E5F")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3E9D2")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(formula_box)
    story.append(make_heading("Contents", "contents", 0, default_styles["h1"]))
    for book in BOOKS:
        story.append(
            Paragraph(
                f'<a href="#{book.title_anchor}">Book {book.number} · '
                f"{escaped_text(book.title)} ({len(book.lamps)} lamps)</a>",
                shared["body"],
            )
        )
    story.append(Paragraph('<a href="#lamp-register">Original lamp register</a>', shared["body"]))
    story.append(Paragraph('<a href="#editorial-notes">Editorial notes and next steps</a>', shared["body"]))
    story.append(Paragraph('<a href="#big-topics">Big Topics site tree</a>', shared["body"]))
    story.append(PageBreak())

    for book in BOOKS:
        book_styles = make_styles(book, shared)
        source_title_anchors[heading_key(book.title)] = book.title_anchor
        story.append(
            make_heading(
                f"Book {book.number} · {book.title} ({len(book.lamps)} lamps)",
                book.title_anchor,
                0,
                book_styles["h1"],
            )
        )
        icon = ParagraphStyle(
            f"BookIcon-{book.number}",
            fontName="StudySans",
            fontSize=18,
            leading=22,
            textColor=book.accent,
            spaceAfter=4,
        )
        story.append(Paragraph(escaped_text(book.icon), icon))
        render_blocks(
            book.body,
            story,
            book_styles,
            book.accent,
            frame_width,
            heading_offset=1,
        )
        story.append(Spacer(1, 6))
        source_note = (
            f'<b>Source and further reading:</b> '
            f'<a href="{html.escape(encoded_url(book.notaku_url), quote=True)}" '
            f'color="#{book.accent.hexval()[2:]}">Read this material on Laegna.Notaku.Site</a>. '
            f'<a href="{html.escape(encoded_url(book.notion_url), quote=True)}" '
            f'color="#555555">Original Notion source page</a>.'
        )
        story.append(
            Paragraph(
                source_note,
                ParagraphStyle(
                    f"SourceNote-{book.number}",
                    parent=shared["small"],
                    borderColor=book.accent,
                    borderWidth=0.45,
                    borderPadding=6,
                    backColor=book.pale,
                ),
            )
        )
        story.append(PageBreak())

    story.append(
        make_heading(
            f"Original Lamp Register · {sum(len(book.lamps) for book in BOOKS)} lamps",
            "lamp-register",
            0,
            default_styles["h1"],
        )
    )
    story.append(
        Paragraph(
            "The blocks below repeat the source lamps after their full-text "
            "chapters. Their in-text instances remain in place. No lamp wording "
            "was invented; Book III’s source contains no lamp callouts.",
            shared["body"],
        )
    )
    for book in BOOKS:
        book_styles = make_styles(book, shared)
        story.append(
            make_heading(
                f"Book {book.number} · {book.title} ({len(book.lamps)} lamps)",
                f"lamps-{book.number}",
                1,
                book_styles["h2"],
            )
        )
        if not book.lamps:
            story.append(
                Paragraph(
                    "No lamp callouts appear in this source export.",
                    shared["small"],
                )
            )
            continue
        for number, lamp in enumerate(book.lamps, start=1):
            preceding = lamp.find_previous(re.compile(r"^h[1-6]$"))
            context = (
                normalized(preceding.get_text(" ", strip=True))
                if preceding
                else book.title
            )
            story.append(
                Paragraph(
                    f"{number:02d} · {escaped_text(context)}",
                    ParagraphStyle(
                        f"LampContext-{book.number}",
                        parent=book_styles["small"],
                        textColor=book.accent,
                        fontName="StudySans-Bold",
                        spaceBefore=8,
                        spaceAfter=2,
                    ),
                )
            )
            render_callout(
                lamp,
                story,
                book_styles,
                book.accent,
                frame_width,
            )
    story.append(PageBreak())

    story.append(
        make_heading(
            "Editorial Notes and Next Steps",
            "editorial-notes",
            0,
            default_styles["h1"],
        )
    )
    story.append(
        Paragraph(
            "This is a research prototype, not a proofread critical edition. "
            "The three source texts are included in full, but their notation, "
            "claims, and levels of certainty have not been standardized.",
            shared["body"],
        )
    )
    for item in [
        "Build a cross-book glossary with one canonical definition per term and explicit links where a source uses the term differently.",
        "Separate standard mathematical statements from proposed Laegna operations; add worked examples and proofs only where the author’s intended definitions are available.",
        "Review the source’s scientific and historical references, preserving the original text while marking evidence, analogy, hypothesis, or measurement distinctly.",
        "Use the final site tree to locate related pages, then add precise source references and diagrams in a later edition without changing the original lamp register.",
    ]:
        story.append(
            Paragraph(
                f'<font name="StudySans-Bold" color="#9E2B25">•</font> '
                f"{escaped_text(item)}",
                shared["list"],
            )
        )
    story.append(PageBreak())

    story.append(
        make_heading(
            "Big Topics of Laegna.Notaku.Site and Laegna Notion So, an Obsidian Tree",
            "big-topics",
            0,
            default_styles["h1"],
        )
    )
    root_summary = (
        f"A linked hierarchy of {tree_count} pages from the public Notaku sitemap, "
        f"retrieved {date.today().isoformat()}. Each entry carries a short "
        "opening-page description; titles open the relevant site page and [*] "
        "is a compact repeat link."
    )
    if unavailable:
        root_summary += (
            f" {unavailable} page summaries could not be fetched and are identified "
            "by their sitemap position."
        )
    story.append(Paragraph(root_summary, shared["body"]))
    story.append(
        Paragraph(
            "The hierarchy follows the public sitemap’s URL nesting. It covers "
            "indexed public pages; private or unlisted Notion pages are outside "
            "that sitemap snapshot.",
            shared["small"],
        )
    )
    for node, depth in flatten_tree(tree_root):
        destination = encoded_url(node.url)
        local_anchor = source_title_anchors.get(heading_key(node.title))
        title_href = f"#{local_anchor}" if local_anchor else destination
        title_markup = (
            f'<a href="{html.escape(title_href, quote=True)}">'
            f"{escaped_text(node.title)}</a> "
            f'<font color="#A67C00"><a href="{html.escape(destination, quote=True)}">'
            "[*]</a></font>"
        )
        source_book = book_for_url(node.url)
        if source_book:
            title_markup += (
                f' <font color="#555555">· Book {source_book.number} · '
                f'{len(source_book.lamps)} lamps</font>'
            )
        size = max(8, 19 - (depth - 1) * 2.1)
        tree_title_style = ParagraphStyle(
            f"TreeTitle-{depth}-{node.order}",
            fontName="StudySans-Bold",
            fontSize=size,
            leading=size * 1.2,
            textColor=colors.HexColor("#9E2B25" if depth <= 2 else "#1F4E5F"),
            leftIndent=min((depth - 1) * 10, 70),
            spaceBefore=8 if depth <= 2 else 3,
            spaceAfter=1,
            keepWithNext=True,
        )
        story.append(Paragraph(title_markup, tree_title_style))
        desc_style = ParagraphStyle(
            f"TreeSummary-{depth}-{node.order}",
            parent=shared["small"],
            fontSize=7.7,
            leading=10,
            leftIndent=min((depth - 1) * 10 + 5, 75),
            spaceAfter=3,
        )
        story.append(Paragraph(math_markup(escaped_text(node.summary)), desc_style))

    doc = StudyDocTemplate(OUTPUT_PDF, cover_data)
    return doc, story


def main() -> None:
    global PREVIEW_HASH
    import hashlib

    PREVIEW_HASH = hashlib.sha256(PREVIEW_PDF.read_bytes()).hexdigest()
    register_fonts()
    read_book_sources()
    tree, page_count, unavailable = build_topic_tree()
    write_tree_markdown(tree, page_count, unavailable)
    with zipfile.ZipFile(PREVIEW_DIR / "SpiReason_build_sources.zip") as archive:
        cover_data = archive.read("previews/cover_red.jpg")
    doc, story = build_story(tree, page_count, unavailable, cover_data)
    doc.build(story)
    preview_hash_after = hashlib.sha256(PREVIEW_PDF.read_bytes()).hexdigest()
    if preview_hash_after != PREVIEW_HASH:
        raise RuntimeError("The original preview PDF changed during the build")
    result = PdfReader(str(OUTPUT_PDF))
    text = normalized(" ".join(page.extract_text() or "" for page in result.pages))
    for required in (
        "SpiReason Studies",
        "Book I",
        "Book II",
        "Book III",
        "Original Lamp Register",
        "Big Topics of Laegna.Notaku.Site",
        "prototype beta of GitHub CoPilot",
        "Claude Sonnet",
        "Preview Layout Editor",
        "4 April 1983",
        "13 years of independent research",
        "ChatGPT and Copilot",
    ):
        if required.casefold() not in text.casefold():
            raise RuntimeError(f"Generated PDF is missing required text: {required}")
    link_count = sum(
        len(page.get("/Annots", []))
        for page in result.pages
    )
    print(
        f"Built {OUTPUT_PDF.name}: {len(result.pages)} pages, "
        f"{OUTPUT_PDF.stat().st_size:,} bytes, "
        f"{page_count} public sitemap pages, "
        f"{sum(len(book.lamps) for book in BOOKS)} source lamps, "
        f"{link_count} PDF links."
    )
    print(f"Obsidian tree: {TREE_MARKDOWN.name}")
    if unavailable:
        print(
            f"Warning: {unavailable} sitemap page summaries could not be fetched; "
            "see the note in the PDF and tree."
        )


if __name__ == "__main__":
    main()
