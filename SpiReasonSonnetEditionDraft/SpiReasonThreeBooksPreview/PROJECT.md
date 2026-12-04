# SpiReason project: living plan (three books, one task)

Last updated: 4 December 2026. **Rule: every working session touches all three books** (or states why not), and ends by updating this file.

## 0. The three books
| # | Title | Source | Colour | Status |
|---|---|---|---|---|
| 1 | **SpiReason** (First Edition) | Author's PDF collection (`SpiReason.pdf`, 381 pp) | Blue `#1D3B73` | **470 pp, complete structure.** Ch. 1 and 2 fully edited; ch. 3-33 machine-cleaned. Cover, index, glossary (draft), bookmarks done. Licence CC BY-NC-SA 4.0. |
| 2 | **SpiReason Studies** (working subtitle) | Notion root "Laegna" (64k words, 160 headings, 33 lamp blocks, 20 child pages) | Red `#9E2B25` | **Preview (21 pp):** cover, map of root document, lamp anthology of root page. Child pages not yet read. |
| 3 | **SpiReason Edition of Kybalion** (alias LaeKybalion) | 1908 text (repo OCR in `Kybalion/AiLysis/`, Gutenberg #14209) + author's notes + connector files | Parchment/lapis `#1F4E5F`, bronze `#8B5E34` | **Preview (10 pp):** cover, edition note, Ch. IV "The All" in full from OCR, 4 axioms, all block types. |

Shared spine: infinity and zero, ponegation (I O A E, U, V), octaves, imperfection, karma. Book 1 = story, Book 2 = theorem, Book 3 = tradition.

## 1. Design system (see `SpiReason_Three_Books_Design_Sampler.pdf`)
- Fonts: Crimson Text (body), Fira Sans (headings), Latin Modern Math, DejaVu Sans Mono (code).
- Blocks: **Lamp** (drawn lamp icon, author's central statements only, one colour per book; Notion's lamp callout = the only special Notion block), Definition, Theorem, In standard terms, First mention, Source 1908 (bronze rules, italics), Skeptic's Corner (sepia, Twain-style, Book 3), Open-source block (dark terminal window; technical look, "outside the book"), Evidence tag (text / interpretation / analogy / hypothesis / measured), Summary.
- Cover: author's illustration `mew_design_*.jpg`; tinted blue (Book 1), red (Book 2), original (Book 3).
- Credits everywhere: Tambet Väli (author); Claude Sonnet (AI editorial and illustration collaborator); version line only in colophon.

## 2. Cross-book rules
1. One canonical definition per term, in Book 2; Books 1 and 3 point to it. Use the connector scheme (`topics.json` IDs) for links across books.
2. Lamp blocks: pulled from Notion verbatim (typography/spelling only), never invented.
3. Kybalion: every original maxim word for word; keep commentary that still works as an approximate model; omit dated science (ether, radium, elementals, root-races, etc.); respect old language. Open decision: mark omissions with "[...]" (my suggestion) or leave silent.
4. Social wording: apply the Holy War method (frame as outlook/metaphor, not about groups of people), with a change log per book.
5. Everything claimed about physics/maths gets an "In standard terms" or evidence tag.

## 3. Backlog (prioritised; do roughly one item per book per session, parallel where compatible)
**Book 1**
1. Edit Part I essays by social risk: Power of Negative Thinking (6), Comparison of Buddhism and Christianity (10), Star Children (8), Healthy Conflict (13), then 3-5, 7, 9, 11-12.
2. Notation chapter + figure of the four logec values (2x2); choose one name list (Negotion/Negation/Position/Posetion).
3. bizpon cheat sheet -> PDF chapter next to the other cheat sheet (**needs `bizpon.html` upload**; GitHub fetch is blocked).
4. Typeset math in Parts II-IV; headings for Part IV long text; merge redundant essays (ch. 4/5).
5. Expand introduction and conclusion; index for ch. 1-2; refresh `.md`/`.epub` (stale).
6. Logos/images (**needs upload of logo/image folders**).
**Book 2**
1. Read 20 child pages (Base Alphabet + second part first); add their lamps to the anthology.
2. Check total length (target 300-400 pp); if short, add other Laegna sources.
3. Division-by-zero chapter from `DbZ-Laegna-Division-By-Zero.md` (add projective-line box).
4. Notation/definitions chapter; typeset maths; rework AI-written sections; social review of "Imperfection of ..." sections.
**Book 3**
1. Check chapter IV against scan (`Kybalion.pdf`); OCR residue remains ("Tlie", stray quotes).
2. Same pipeline for all 15 chapters; collect all axioms (OCR extraction found ~12 of 28; needs better rules).
3. Laegna readings per principle (from Notion pages `Kybalion`, `Chapter 4 and 7 The All`, repo `topics.json`).
4. First-mention, science and open-source blocks; one-page history/authorship note.
5. Licence decision (CC0?).

## 4. Open decisions (author)
CC0 for Book 3 (and Book 2 licence); "[...]" markers; Book 2 subtitle; chakra/imperfection wording preferences; `bizpon.html`; logos/images zip.

## 5. How to resume (technical)
- `SpiReason_build_sources.zip`: `book/` (Book 1 LaTeX: `main_full.tex`, `preamble.tex`, `chapters/` hand-edited ch. 1-2, `auto/` generated ch. 3-33), `previews/` (`common.tex`, `gen.py`, Books 2-3 previews), `work/` (extraction scripts, `notion_structure.json`, `kyb_clean.py`).
- Build Book 1: `xelatex main_full.tex` x2, `makeindex main_full.idx`, `xelatex` again. Previews: `python3 gen.py`, then `xelatex` twice per file.
- Pipeline for Book 1 ch. 3-33: `extract.py` -> `blocks.py` -> `emit.py` (drops invisible off-page duplicate lines; typo list in `emit.py`).
- Notion: connector available (read pages with `notion-fetch`). GitHub: blocked for automated access; use zips or pasted files.
- Source status: sandbox files reset between tasks, so always re-export the zip at the end of a session.

## 6. Known issues
Book 1 ch. 3-33 are not proofread (plain-text math, some lists/tables flat, Part IV paragraph breaks uncertain); Book 3 OCR residue; Book 2 map lamp icons slightly large; GitHub access blocked; `.md`/`.epub` of Book 1 are out of date.
