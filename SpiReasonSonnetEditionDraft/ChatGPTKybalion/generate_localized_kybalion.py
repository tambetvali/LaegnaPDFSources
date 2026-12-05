from __future__ import annotations

import base64
import gc
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pymupdf
import mistune
from bs4 import BeautifulSoup
from weasyprint import HTML


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "SpiReason-Kybalion-CoPilot.md"
SOURCE_PDF = ROOT / "SpiReason-Kybalion-CoPilot.pdf"
SOURCE_MD = SOURCE.read_text(encoding="utf-8")
APPENDIX_START = SOURCE_MD.index("# XII. The original")
FENCE_START = SOURCE_MD.index("```text", APPENDIX_START)
APPENDIX = SOURCE_MD[FENCE_START:]
EDITORIAL = SOURCE_MD[:FENCE_START]
EDITORIAL_LINES = EDITORIAL.splitlines()
if EDITORIAL_LINES and EDITORIAL_LINES[0].startswith("# The Kybalion:"):
    EDITORIAL_LINES = EDITORIAL_LINES[1:]
EDITORIAL = "\n".join(EDITORIAL_LINES).strip() + "\n"

LOCALes = [
    {
        "code": "EST",
        "html_lang": "et",
        "model": "/tmp/laegna-nllb",
        "source_lang": "eng_Latn",
        "target_lang": "est_Latn",
        "term_source": "Kybalion — 1908",
        "term_material": "Materiaalne vaste",
        "term_laegna": "Laegna tõlgendus",
        "term_modern": "Nüüdisaja selgitus",
        "term_modern_reading": "Nüüdisaja käsitlus ja matemaatika",
        "term_example": "Nüüdisaja näide ja matemaatika",
        "term_posetion": "Posetsioon",
        "formula_information": r"\text{E tingimustes M-i kaudu taastatav teave }x\text{-i kohta}.",
        "claim_tags": {
            "[TEXT]": "[TEKST]",
            "[HISTORY]": "[AJALUGU]",
            "[AUTHOR INTERPRETATION]": "[AUTORI TÕLGENDUS]",
            "[ANALOGY]": "[ANALOOGIA]",
            "[MATHEMATICAL IDENTITY]": "[MATEMAATILINE SAMASUS]",
            "[HYPOTHESIS]": "[HÜPOTEES]",
            "[EVIDENCE]": "[TÕENDUSMATERJAL]",
            "[OPEN / METAPHYSICAL]": "[AVATUD / METAFÜÜSILINE]",
            "[ENGINEERING — NOT VALIDATED]": "[INSENERTEHNILINE - VALIDEERIMATA]",
        },
        "book_label": "RAAMAT 3",
        "tag": "HERMETISM • LAEGNA",
        "display_title": "Kybalion",
        "edition": "SpiReasoni väljaanne",
        "subtitle": "Laegna tõlgenduste ja algtekstiga",
        "title_source": "1908. aasta väljaande algtekstiga",
        "author_role": "autor ja Laegna / SpiReasoni algataja",
        "editor_role": "väljaande koostamine",
        "source_credit": "Algteos omistatud kolmele initsiaadile • 1908",
        "toc": "Sisukord",
        "running": "SPIREASONI VÄLJAANNE",
        "note": "**Keelemärkus.** Järgnev Kybalioni täielik lähtetekst ja Project Gutenbergi levitamis- ning litsentsiteave on säilitatud inglise keeles, et algallikas oleks kontrollitav.",
        "title": "Kybalion — SpiReasoni väljaanne Laegna tõlgendustega",
    },
    {
        "code": "RUS",
        "html_lang": "ru",
        "model": "/tmp/laegna-nllb",
        "source_lang": "eng_Latn",
        "target_lang": "rus_Cyrl",
        "term_source": "Кибалион — 1908",
        "term_material": "Материальное соответствие",
        "term_laegna": "Интерпретация Laegna",
        "term_modern": "Современное пояснение",
        "term_modern_reading": "Современное прочтение и математика",
        "term_example": "Современный пример и математика",
        "term_posetion": "Посетион",
        "formula_information": r"\text{информация о }x\text{, восстанавливаемая через }M\text{ при }E.",
        "claim_tags": {
            "[TEXT]": "[ТЕКСТ]",
            "[HISTORY]": "[ИСТОРИЯ]",
            "[AUTHOR INTERPRETATION]": "[АВТОРСКАЯ ИНТЕРПРЕТАЦИЯ]",
            "[ANALOGY]": "[АНАЛОГИЯ]",
            "[MATHEMATICAL IDENTITY]": "[МАТЕМАТИЧЕСКОЕ ТОЖДЕСТВО]",
            "[HYPOTHESIS]": "[ГИПОТЕЗА]",
            "[EVIDENCE]": "[СВИДЕТЕЛЬСТВА]",
            "[OPEN / METAPHYSICAL]": "[ОТКРЫТЫЙ / МЕТАФИЗИЧЕСКИЙ]",
            "[ENGINEERING — NOT VALIDATED]": "[ИНЖЕНЕРНОЕ ПРЕДЛОЖЕНИЕ - НЕ ПРОВЕРЕНО]",
        },
        "book_label": "КНИГА 3",
        "tag": "ГЕРМЕТИЗМ • LAEGNA",
        "display_title": "Кибалион",
        "edition": "Издание SpiReason",
        "subtitle": "с интерпретациями Laegna и исходным текстом",
        "title_source": "с оригинальным текстом издания 1908 года",
        "author_role": "автор и создатель Laegna / SpiReason",
        "editor_role": "интеграция издания",
        "source_credit": "Оригинальное произведение приписывается Трём Посвящённым • 1908",
        "toc": "Содержание",
        "running": "ИЗДАНИЕ SPIREASON",
        "note": "**Примечание о языке.** Полный исходный текст «Кибалиона», а также сведения Project Gutenberg о распространении и лицензии сохранены на английском языке для сверки с источником.",
        "title": "Кибалион — издание SpiReason с интерпретациями Laegna",
    },
    {
        "code": "SWE",
        "html_lang": "sv",
        "model": "/tmp/laegna-nllb",
        "source_lang": "eng_Latn",
        "target_lang": "swe_Latn",
        "term_source": "Kybalion — 1908",
        "term_material": "Materiell motsvarighet",
        "term_laegna": "Laegna-tolkning",
        "term_modern": "Modern förklaring",
        "term_modern_reading": "Modern läsning och matematik",
        "term_example": "Modernt exempel och matematik",
        "term_posetion": "Posetion",
        "formula_information": r"\text{information om }x\text{ som kan återvinnas genom }M\text{ under }E.",
        "claim_tags": {
            "[TEXT]": "[TEXT]",
            "[HISTORY]": "[HISTORIA]",
            "[AUTHOR INTERPRETATION]": "[FÖRFATTARENS TOLKNING]",
            "[ANALOGY]": "[ANALOGI]",
            "[MATHEMATICAL IDENTITY]": "[MATEMATISK IDENTITET]",
            "[HYPOTHESIS]": "[HYPOTES]",
            "[EVIDENCE]": "[BELÄGG]",
            "[OPEN / METAPHYSICAL]": "[ÖPPEN / METAFYSISK]",
            "[ENGINEERING — NOT VALIDATED]": "[TEKNISKT FÖRSLAG - EJ VALIDERAT]",
        },
        "book_label": "BOK 3",
        "tag": "HERMETISK TRADITION • LAEGNA",
        "display_title": "Kybalion",
        "edition": "SpiReason-utgåva",
        "subtitle": "med Laegna-tolkningar och originaltexten",
        "title_source": "med originaltexten i 1908 års utgåva",
        "author_role": "författare och upphovsperson till Laegna / SpiReason",
        "editor_role": "redaktionell integration",
        "source_credit": "Originalverket tillskrivs Tre Invigda • 1908",
        "toc": "Innehåll",
        "running": "SPIREASON-UTGÅVA",
        "note": "**Språkanmärkning.** Den fullständiga engelska källtexten till Kybalion och Project Gutenbergs information om spridning och licens har behållits på engelska så att originalet kan kontrolleras.",
        "title": "Kybalion — SpiReason-utgåva med Laegna-tolkningar",
    },
]

PROTECTED = re.compile(
    r"(?P<inline>`[^`\n]*`|\\\(.*?\\\)|\\\[.*?\\\]|\$[^$\n]+\$|"
    r"\[[^\]\n]+\]|"
    r"https?://[^\s<>\])]+|<https?://[^>]+>)|"
    r"(?P<marker>\*\*|__|~~|(?<!\\)\*|(?<!\\)_)"
)
PUNCTUATION_TRANSLATION = str.maketrans(
    {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "..."}
)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"‘])")
HEADING = re.compile(r"^(\s*#{1,6}\s+)(.*)$")
QUOTE = re.compile(r"^(\s*>\s*)(.*)$")
LIST = re.compile(r"^(\s*(?:[-*+]\s+|\d+[.)]\s+))(.*)$")
FORMULA_INFORMATION = (
    r"\text{the information about }x\text{ recoverable through }"
    r"M\text{ under }E."
)
MATHJAX_SCRIPT = r"""
const {mathjax}=require('mathjax-full/js/mathjax.js');
const {TeX}=require('mathjax-full/js/input/tex.js');
const {SVG}=require('mathjax-full/js/output/svg.js');
const {liteAdaptor}=require('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler}=require('mathjax-full/js/handlers/html.js');
require('mathjax-full/js/input/tex/ams/AmsConfiguration.js');
const adaptor=liteAdaptor();
RegisterHTMLHandler(adaptor);
const mathDoc=mathjax.document('', {
  InputJax:new TeX({packages:['base','ams']}),
  OutputJax:new SVG({fontCache:'none'})
});
const inputs=JSON.parse(require('fs').readFileSync(0,'utf8'));
const outputs=inputs.map(({tex,display}) => {
  const rendered=adaptor.outerHTML(mathDoc.convert(tex,{display}));
  if (/data-mml-node="merror"|data-mjx-error=|merror|mjx-error/.test(rendered)) throw Error('MathJax failed to parse: '+tex);
  const match=rendered.match(/<svg\b[\s\S]*?<\/svg>/);
  if (!match) throw Error('MathJax returned no SVG for: '+tex);
  return match[0];
});
process.stdout.write(JSON.stringify(outputs));
"""


def split_text(text: str, limit: int = 550) -> list[str]:
    chunks: list[str] = []
    for sentence in SENTENCE.split(text):
        sentence = sentence.strip()
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            if cut < limit // 2:
                cut = limit
            chunks.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            chunks.append(sentence)
    packed: list[str] = []
    current = ""
    for chunk in chunks:
        if current and len(current) + len(chunk) + 1 > limit:
            packed.append(current)
            current = chunk
        else:
            current = f"{current} {chunk}".strip()
    if current:
        packed.append(current)
    return packed


def translate_markdown(text: str, locale: dict) -> str:
    import ctranslate2
    import sentencepiece as spm

    lines = text.splitlines()
    model_root = Path(locale["model"])
    tokenizer = spm.SentencePieceProcessor(
        model_file=str(model_root / "sentencepiece.bpe.model")
    )
    translator = ctranslate2.Translator(
        str(model_root), device="cpu", compute_type="int8"
    )
    tasks: list[list[tuple]] = []
    translation_chunks: list[str] = []
    operations: list[tuple] = []

    def add_text(value: str) -> int:
        task_id = len(tasks)
        terms = {
            "Kybalion — 1908": locale["term_source"],
            "Material correspondence": locale["term_material"],
            "Laegna reading": locale["term_laegna"],
            "Modern explanation and math": locale["term_modern_reading"],
            "Modern reading and mathematics": locale["term_modern_reading"],
            "Modern example and math": locale["term_example"],
            "Modern explanation": locale["term_modern"],
            "Posetion": locale["term_posetion"],
        }
        for source_term, target_term in terms.items():
            value = value.replace(source_term, target_term)
        for source_tag, target_tag in locale["claim_tags"].items():
            value = value.replace(source_tag, target_tag)
        value = value.translate(PUNCTUATION_TRANSLATION)

        def normalize_inline(match: re.Match) -> str:
            literal = match.group(0)
            if literal.startswith("$") and not literal.startswith("$$"):
                return "$" + literal[1:-1].strip() + "$"
            if literal.startswith(r"\("):
                return r"\(" + literal[2:-2].strip() + r"\)"
            if literal.startswith(r"\["):
                return r"\[" + literal[2:-2].strip() + r"\]"
            return literal

        parts: list[tuple] = []
        cursor = 0

        def append_text(segment: str) -> None:
            if not segment:
                return
            leading = segment[: len(segment) - len(segment.lstrip())]
            trailing = segment[len(segment.rstrip()) :]
            content = segment.strip()
            first_word = next(
                (index for index, character in enumerate(content) if character.isalnum()),
                None,
            )
            last_word = next(
                (
                    index
                    for index in range(len(content) - 1, -1, -1)
                    if content[index].isalnum()
                ),
                None,
            )
            if first_word is None or last_word is None:
                parts.append(("literal", segment))
                return
            prefix = content[:first_word]
            translated_content = content[first_word : last_word + 1]
            suffix = content[last_word + 1 :]
            if leading or prefix:
                parts.append(("literal", leading + prefix))
            chunks = split_text(translated_content)
            start = len(translation_chunks)
            translation_chunks.extend(chunks)
            parts.append(("translated", start, len(chunks), suffix, trailing))

        for match in PROTECTED.finditer(value):
            append_text(value[cursor : match.start()])
            literal = normalize_inline(match) if match.group("inline") else match.group(0)
            parts.append(("literal", literal))
            cursor = match.end()
        append_text(value[cursor:])
        tasks.append(parts)
        return task_id

    def structural(line: str) -> bool:
        return bool(
            HEADING.match(line)
            or QUOTE.match(line)
            or LIST.match(line)
            or "|" in line
            or line.strip() in {"---", "***", "___"}
            or line.lstrip().startswith(("```", "$$", "<!--"))
        )

    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            operations.append(("literal", line))
            i += 1
            continue
        if line.lstrip().startswith(("```", "$$")):
            delimiter = "```" if line.lstrip().startswith("```") else "$$"
            block = [line]
            i += 1
            while i < len(lines):
                block.append(lines[i])
                end = lines[i].lstrip().startswith(delimiter)
                i += 1
                if end:
                    break
            operations.append(("literal", "\n".join(block)))
            continue
        if "|" in line and not line.lstrip().startswith("<!--"):
            cells = line.strip().strip("|").split("|")
            if all(re.fullmatch(r"\s*:?-{2,}:?\s*", cell) for cell in cells):
                operations.append(("literal", line))
            else:
                parts = []
                for cell in cells:
                    value = cell.strip()
                    parts.append(("task", add_text(value)) if value else ("literal", ""))
                operations.append(("table", parts))
            i += 1
            continue
        match = HEADING.match(line)
        if match:
            operations.append(("text", match.group(1), add_text(match.group(2))))
            i += 1
            continue
        match = QUOTE.match(line)
        if match:
            if match.group(2):
                operations.append(("text", match.group(1), add_text(match.group(2))))
            else:
                operations.append(("literal", line))
            i += 1
            continue
        match = LIST.match(line)
        if match:
            parts = [match.group(2).strip()]
            i += 1
            while (
                i < len(lines)
                and lines[i].strip()
                and not structural(lines[i])
            ):
                parts.append(lines[i].strip())
                i += 1
            operations.append(("text", match.group(1), add_text(" ".join(parts))))
            continue
        if line.strip() in {"---", "***", "___"} or line.lstrip().startswith("<!--"):
            operations.append(("literal", line))
            i += 1
            continue
        parts = [line.strip()]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not structural(lines[i])
        ):
            parts.append(lines[i].strip())
            i += 1
        operations.append(("text", "", add_text(" ".join(parts))))

    flat = translation_chunks
    translated: list[str] = []
    for start in range(0, len(flat), 24):
        examples = flat[start : start + 24]
        batch = translator.translate_batch(
            [
                [locale["source_lang"]]
                + tokenizer.encode(text, out_type=str)
                + ["</s>"]
                for text in examples
            ],
            target_prefix=[[locale["target_lang"]]] * len(examples),
            beam_size=4,
        )
        for result in batch:
            tokens = result.hypotheses[0]
            if tokens and tokens[0] == locale["target_lang"]:
                tokens = tokens[1:]
            translated.append(
                tokenizer.decode_pieces(
                    [token for token in tokens if token != "</s>"]
                )
            )

    results = []
    for task in tasks:
        parts = []
        for part in task:
            if part[0] == "literal":
                parts.append(part[1])
                continue
            _, start, count, suffix, trailing = part
            value = " ".join(translated[start : start + count]).strip()
            punctuation = suffix.strip()
            while punctuation and value.endswith(punctuation * 2):
                value = value[: -len(punctuation)]
            if punctuation and not value.endswith(punctuation):
                value += suffix
            else:
                value += trailing
            parts.append(value)
        value = "".join(parts)
        if "\u2047" in value:
            raise RuntimeError("Translation emitted an unrecognized punctuation marker")
        results.append(value)

    output = []
    for operation in operations:
        if operation[0] == "literal":
            output.append(operation[1])
        elif operation[0] == "text":
            output.append(operation[1] + results[operation[2]])
        else:
            cells = [
                results[piece[1]] if piece[0] == "task" else piece[1]
                for piece in operation[1]
            ]
            output.append("| " + " | ".join(cells) + " |")
    del translator, tokenizer
    gc.collect()
    return "\n".join(output)


def typeset_math(html_body: str) -> str:
    soup = BeautifulSoup(html_body, "html.parser")
    nodes = soup.select("span.math, div.math")
    if not nodes:
        return str(soup)
    formulas = []
    for node in nodes:
        source = node.get_text().strip()
        display = node.name == "div"
        if display and source.startswith("$$") and source.endswith("$$"):
            source = source[2:-2].strip()
        elif source.startswith(r"\(") and source.endswith(r"\)"):
            source = source[2:-2]
        elif source.startswith("$") and source.endswith("$"):
            source = source[1:-1]
        formulas.append({"tex": source, "display": display})
    result = subprocess.run(
        ["node", "-e", MATHJAX_SCRIPT],
        input=json.dumps(formulas),
        text=True,
        capture_output=True,
        check=True,
        env={
            **os.environ,
            "NODE_PATH": "/tmp/laegna-mathjax/node_modules",
        },
    )
    svgs = json.loads(result.stdout)
    for node, formula, svg in zip(nodes, formulas, svgs, strict=True):
        image = soup.new_tag(
            "img",
            attrs={
                "class": "math-svg",
                "alt": formula["tex"],
                "src": "data:image/svg+xml;base64,"
                + base64.b64encode(svg.encode("utf-8")).decode("ascii"),
            },
        )
        if formula["display"]:
            node["class"] = ["math-display"]
        node.clear()
        node.append(image)
    return str(soup)


def render_pdf(markdown_text: str, locale: dict, output: Path) -> tuple[int, str]:
    html_body = mistune.create_markdown(plugins=["table", "math"])(markdown_text)
    html_body = typeset_math(html_body)
    soup = BeautifulSoup(html_body, "html.parser")
    toc = []
    for heading in soup.find_all("h1"):
        anchor = f"section-{len(toc) + 1}"
        heading["id"] = anchor
        toc.append((anchor, heading.get_text(" ", strip=True)))
    toc_items = "".join(
        f'<li><a href="#{html.escape(anchor)}">{html.escape(label)}</a></li>'
        for anchor, label in toc
    )
    source_pdf = pymupdf.open(SOURCE_PDF)
    image = base64.b64encode(
        source_pdf.extract_image(source_pdf[0].get_images(full=True)[0][0])["image"]
    ).decode("ascii")
    running = html.escape(locale["running"])
    title = html.escape(locale["title"])
    display_title = html.escape(locale["display_title"])
    book_label = html.escape(locale["book_label"])
    title_source = html.escape(locale["title_source"])
    tag = html.escape(locale["tag"])
    edition = html.escape(locale["edition"])
    subtitle = html.escape(locale["subtitle"])
    author_role = html.escape(locale["author_role"])
    editor_role = html.escape(locale["editor_role"])
    source_credit = html.escape(locale["source_credit"])
    toc_title = html.escape(locale["toc"])
    document = f"""<!doctype html><html lang="{locale['html_lang']}">
<head><meta charset="utf-8"><title>{title}</title><style>
@page {{ size:7in 10in; margin:.82in .72in .62in;
 @top-left {{content:"Tambet Väli";color:#1f4e5f;font:7pt sans-serif}}
 @top-center {{content:"";border-bottom:.6pt solid #d5c8a9}}
 @top-right {{content:"{running}";color:#1f4e5f;font:7pt sans-serif}}
 @bottom-center {{content:counter(page);color:#777;font:8pt sans-serif}}
}}
@page cover {{margin:0;@top-left{{content:none}}@top-center{{content:none}}@top-right{{content:none}}@bottom-center{{content:none}}}}
@page blank {{margin:0;@top-left{{content:none}}@top-center{{content:none}}@top-right{{content:none}}@bottom-center{{content:none}}}}
@page titlepage {{margin:0;@top-left{{content:none}}@top-center{{content:none}}@top-right{{content:none}}@bottom-center{{content:none}}}}
*{{box-sizing:border-box}}html,body{{margin:0;padding:0}}
body{{color:#282520;font:9.5pt/1.48 "DejaVu Serif",serif;text-align:justify;hyphens:auto}}
a{{color:#245c72;text-decoration:none}}
.cover{{page:cover;height:10in;width:7in;position:relative;page-break-after:always;background:url(data:image/jpeg;base64,{image}) center/100% 100% no-repeat;text-align:center;color:#1f4e5f;font-family:"DejaVu Sans",sans-serif}}
.cover-inner{{position:absolute;top:.36in;left:.55in;right:.55in;padding:.08in .1in .2in;background:rgba(250,248,239,.76)}}
.cover-kicker{{font-size:8pt;font-weight:bold;letter-spacing:2px;margin:.06in 0 .11in}}
.cover h1{{font-size:30pt;line-height:1.08;margin:0;color:#1f4e5f}}
.cover-rule{{height:1.5pt;width:76%;margin:.1in auto .16in;background:#ad7b28}}
.cover-edition{{font-size:12pt;margin:0}}.cover-subtitle{{font:10pt/1.35 "DejaVu Serif",serif;margin:.03in 0 .15in}}
.cover-byline{{font-size:8pt;font-weight:bold;margin:.08in 0 .02in}}.cover-role{{font-size:7pt;color:#666;margin:0}}
.blank{{page:blank;height:10in;page-break-after:always}}
.titlepage{{page:titlepage;height:10in;display:flex;flex-direction:column;align-items:center;text-align:center;padding-top:1.28in;page-break-after:always;color:#1f4e5f}}
.titlepage .kicker{{color:#ad7b28;font:8pt "DejaVu Sans",sans-serif;letter-spacing:2px;margin:0 0 .22in}}
.titlepage h1{{font:700 27pt/1.12 "DejaVu Sans",sans-serif;margin:0;color:#1f4e5f}}
.title-rule{{width:3.5in;border-top:1.2pt solid #ad7b28;margin:.08in 0 .11in}}
.titlepage .edition{{font:13pt "DejaVu Sans",sans-serif;margin:0}}
.titlepage .subtitle{{color:#282520;font-size:10pt;line-height:1.35;margin:.06in 0 .48in}}
.credit{{margin:.06in 0 .15in;font:bold 10pt "DejaVu Sans",sans-serif;color:#333}}
.credit small{{display:block;font:8pt "DejaVu Sans",sans-serif;color:#777;margin-top:.03in}}
.titlepage .source-credit{{font:7.5pt "DejaVu Sans",sans-serif;margin-top:.24in}}
.toc{{page-break-after:always}}.toc h1{{color:#1f4e5f;font:700 20pt "DejaVu Sans",sans-serif;border-top:.6pt solid #d5c8a9;border-bottom:1pt solid #ad7b28;padding:.08in 0 .07in;margin:0 0 .3in}}
.toc ol{{list-style:none;padding:0;margin:0}}.toc li{{margin:0;padding:.055in 0;border-bottom:.4pt solid #e8e3d6}}
.toc a{{display:block;color:#302d28;font-size:9pt}}.toc a::after{{content:leader(".") target-counter(attr(href),page);color:#777}}
.content h1{{break-before:page;page-break-before:always;color:#1f4e5f;font:700 19pt/1.2 "DejaVu Sans",sans-serif;margin:0 0 .2in;border-bottom:1pt solid #ad7b28;padding-bottom:.06in;break-after:avoid}}
.content h2{{color:#1f4e5f;font:700 13pt/1.25 "DejaVu Sans",sans-serif;margin:.24in 0 .1in;break-after:avoid}}
.content h3{{color:#1f4e5f;font:700 10.5pt/1.25 "DejaVu Sans",sans-serif;margin:.18in 0 .07in;break-after:avoid}}
.content p{{margin:0 0 .11in;orphans:3;widows:3}}.content ul,.content ol{{padding-left:.24in;margin:.06in 0 .13in}}
.content li{{margin:0 0 .035in}}.content blockquote{{margin:.11in 0 .16in;padding:.1in .14in;border-left:2.2pt solid #ad7b28;background:#f7f3e8;break-inside:auto}}
.content blockquote p:last-child{{margin-bottom:0}}.content strong{{color:#1f4e5f}}
.content table{{border-collapse:collapse;width:100%;table-layout:fixed;margin:.12in 0 .18in;font-size:8.3pt;text-align:left;hyphens:auto}}
.content tr{{break-inside:avoid;page-break-inside:avoid}}
.content th,.content td{{border-bottom:.5pt solid #d5c8a9;padding:.045in .06in;vertical-align:top;text-align:left}}
.content th{{color:#1f4e5f;font-family:"DejaVu Sans",sans-serif;text-align:left}}
.content pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:9pt/1.35 "DejaVu Serif",serif;margin:.1in 0}}
.content code{{font:8.3pt "DejaVu Sans Mono",monospace}}
.content .math-svg{{height:auto;max-width:100%;vertical-align:-.25em}}
.content .math-display{{text-align:center;margin:.12in 0;break-before:avoid;page-break-before:avoid;break-inside:avoid;page-break-inside:avoid}}
.content .math-display .math-svg{{display:block;margin:auto}}
.content hr{{border:0;border-top:.6pt solid #d5c8a9;margin:.22in 0}}
</style></head><body>
<div class="cover"><div class="cover-inner"><p class="cover-kicker">{book_label} &nbsp; • &nbsp; {tag}</p><h1>{display_title}</h1><div class="cover-rule"></div><p class="cover-edition">{edition}</p><p class="cover-subtitle">{subtitle}</p><p class="cover-byline">Tambet Väli &nbsp;•&nbsp; GitHub Copilot</p><p class="cover-role">{author_role} &nbsp; • &nbsp; {editor_role}</p></div></div>
<div class="blank"></div>
<div class="titlepage"><p class="kicker">{tag}</p><h1>{display_title}</h1><div class="title-rule"></div><p class="edition">{edition}</p><p class="subtitle">{subtitle}<br>{title_source}</p><div class="credit">Tambet Väli<small>{author_role}</small></div><div class="credit">GitHub Copilot<small>{editor_role}</small></div><p class="source-credit">{source_credit}</p></div>
<div class="toc"><h1>{toc_title}</h1><ol>{toc_items}</ol></div><main class="content">{soup}</main>
</body></html>"""
    HTML(string=document, base_url=str(ROOT)).write_pdf(
        str(output), presentational_hints=True
    )
    pdf = pymupdf.open(output)
    return len(pdf), "\n".join(page.get_text() for page in pdf)


requested = set(sys.argv[1:])
if "--render-only" in requested:
    requested.remove("--render-only")
    selected = False
    for locale in LOCALes:
        if requested and locale["code"] not in requested:
            continue
        selected = True
        stem = ROOT / f"SpiReason-Kybalion-CoPilot-{locale['code']}"
        markdown_path = stem.with_suffix(".md")
        if not markdown_path.is_file():
            raise FileNotFoundError(markdown_path)
        translated = markdown_path.read_text(encoding="utf-8")
        pages, extracted = render_pdf(
            translated, locale, stem.with_suffix(".pdf")
        )
        if pages < 50 or len(extracted) < 100_000:
            raise RuntimeError(
                f"{locale['code']} PDF appears incomplete: {pages} pages, "
                f"{len(extracted)} extracted characters"
            )
        if "THE KYBALION" not in extracted and "Kybalion" not in extracted:
            raise RuntimeError(f"{locale['code']} PDF is missing the source title")
        if "*** START OF THE PROJECT GUTENBERG EBOOK THE KYBALION ***" not in extracted:
            raise RuntimeError(f"{locale['code']} PDF is missing its English appendix")
        print(
            f"{stem.name}.pdf: {pages} pages, "
            f"{stem.with_suffix('.pdf').stat().st_size:,} bytes",
            flush=True,
        )
    if not selected:
        raise ValueError(f"No matching locale code: {', '.join(sorted(requested))}")
    raise SystemExit(0)

for locale in LOCALes:
    if requested and locale["code"] not in requested:
        continue
    print(f"Translating {locale['code']} editorial text", flush=True)
    translated = translate_markdown(EDITORIAL, locale)
    if translated.count(FORMULA_INFORMATION) != 1:
        raise RuntimeError("The English formula text is missing or unexpectedly duplicated")
    translated = translated.replace(
        FORMULA_INFORMATION, locale["formula_information"]
    )
    translated += "\n\n> " + locale["note"] + "\n\n" + APPENDIX
    if not translated.endswith(APPENDIX):
        raise RuntimeError("English source appendix changed during translation")
    stem = ROOT / f"SpiReason-Kybalion-CoPilot-{locale['code']}"
    stem.with_suffix(".md").write_text(translated, encoding="utf-8")
    pages, extracted = render_pdf(translated, locale, stem.with_suffix(".pdf"))
    if pages < 50 or len(extracted) < 100_000:
        raise RuntimeError(
            f"{locale['code']} PDF appears incomplete: {pages} pages, "
            f"{len(extracted)} extracted characters"
        )
    if "THE KYBALION" not in extracted and "Kybalion" not in extracted:
        raise RuntimeError(f"{locale['code']} PDF is missing the source title")
    if "*** START OF THE PROJECT GUTENBERG EBOOK THE KYBALION ***" not in extracted:
        raise RuntimeError(f"{locale['code']} PDF is missing its English appendix")
    print(
        f"{stem.name}.pdf: {pages} pages, {stem.with_suffix('.pdf').stat().st_size:,} bytes",
        flush=True,
    )
