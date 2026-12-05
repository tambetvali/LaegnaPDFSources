# SpiReason project: master plan (three books, one task)

Last updated: 5 December 2026. Author: Tambet Väli. Editor/typesetter: Claude Sonnet.
**Prime directive: every session moves all three books (or says here why not), keeps this file true, and re-exports the build zip.**

## 0. Resume protocol (read first in any new session)
1. Unzip `SpiReason_build_sources.zip` (folders `book/`, `previews/`, `kyb/`, `work/`). Read this file. Do the next items in section 6 for all three books.
2. Ready-to-paste start message for the author: *"Resume the SpiReason project. Read PROJECT.md in the uploaded zip and continue with section 6 for all three books."*
3. At the end: update section 7 (session log), rebuild PDFs, re-zip, copy to outputs.
4. Sandbox files reset between tasks; the zip and this file are the only memory. Tools: bash has **no network**; web_fetch opens only URLs the author pasted or search returned (GitHub blocks it; fetch rate limits occur); Notion connector works, results above ~20k tokens come inline and cannot be saved, so ask for uploads instead; pandoc, xelatex, tesseract, pdfplumber, PIL are installed.

## 1. Honest state (5 Dec 2026)
| Book | What exists | Real completion |
|---|---|---|
| 1 SpiReason (blue) | 470-page PDF, all 33 texts in order, cover, index, glossary (draft), bookmarks. **Hand-edited: ch. 1 and 2 only = 15,007 of 202,633 words (7.4%).** Rest machine-cleaned (line joining, ligatures, ~240 safe fixes). Math still ASCII outside ch. 1. `.md/.epub` stale. | **Alpha.** Structure is right; editorial quality is mostly still to do. |
| 2 SpiReason Studies (red) | 21-page preview: cover, map of root Notion page (160 headings), anthology of its 33 lamp blocks. The three texts are **not yet converted**. | **Prototype (~5%).** |
| 3 Kybalion Edition (parchment) | 93-page beta: 15 chapters from OCR (8 dated paragraphs omitted silently, author-only log), 7 study pages (1908 quote, author's material correspondence as lamp, modern explanation, claim-and-test, exercise, figure, vignette), appendices (topic map, claims, sources, stance table). | **Beta (~35%).** Text unverified against scan; much vetted material still to import. |

## 2. Analysis and optimisation decisions
1. **Manual effort is the scarce resource.** One hand-edit unit (~5,000 words read, edited, written, checked) is the unit of work. Book 1 has ~187,600 words unedited = ~37 units: not affordable if done uniformly. **Decision: tiering** (below), so manual work goes where reader value, social risk and confusion are highest.
2. **Never auto-correct words from frequency** (it changed real words like "metal", "planets"). Only whitelisted OCR errors and rule-based fixes; grow the whitelist from hand edits.
3. **Prefer uploads to fetching.** Authors' Markdown/zip files go straight to the sandbox and can be processed by scripts.
4. **Use independent witnesses for the Kybalion text instead of proofreading by eye**: Archive OCR (have), tesseract re-OCR of `Kybalion.pdf` (232 page scan, tested OK on page 56), and Project Gutenberg #14209 (author to upload `pg14209.txt`). Align by paragraph, majority vote, and review only the disagreements. Keep variant notes for genuine differences (1908 vs later printings).
5. **Reuse vetted material.** `Consolidated.md`, `Kybalion_correspondence.md`, `Considerations.md` and the CoPilot/ChatGPT drafts are source material: import (convert with pandoc, then edit), keep voices separate, never copy repo folder trees.
6. **One change, three books.** Shared assets (theme, blocks, topic IDs, lamp library, glossary, figure library) are fixed once and rebuilt everywhere.
7. **Small, frequent sessions** (author uses credits daily): each session = up to 1 unit per book + 1 shared-asset improvement. Intermediate PDFs are by-products, not goals.

## 3. Book 1: SpiReason (target 1.0 about 450-520 pp)
**Tiers (words):** 
- **A, hand-edit, social/clarity-critical (~71k, ~14 units):** ch. 3-13 (39.0k: Short Text, Material Magic + short version [decide merge], Negative Thinking, Imperfection and Karma, Star Children, Material Laws of Truth, Buddhism vs Christianity, Tuning, Yin and Yang, Healthy Conflict) and ch. 14, 15 (SpiReason 1 and 2, 15.5k), 24 (Logecs and E factor, 9.9k), 25 (Skepticism, 6.6k). Order by social risk: 6, 10, 8, 13, 12, 9, 7, 11, 3, 4/5, then 14, 15, 24, 25.
- **B, assisted (~39k):** ch. 16-23: rule-based proofreading from the growing whitelist, math pattern typesetting, heading fixes, one skim per chapter, targeted hand fixes only.
- **C, format-only (~78k):** Part III-IV (Logex Ten, Number System for AI, Programming for AI, Ponegation, Python): headings (esp. ch. 29 and 32 have almost none), proper code blocks, lists/tables from the Laegna Numbers manual, math patterns. Reconcile with working code in repos when uploaded.
**Cross-cutting:** notation chapter + 2x2 figure of the four logec values (one name list: Negotion/Negation/Position/Posetion); ch. 4/5 merge or summary box; Holy War method for all social wording with a change log; bizpon cheat sheet chapter (needs `bizpon.html`); logos/images (needs upload); longer introduction (target 10 pp) and conclusion (10 pp); index for hand-edited chapters; refresh `.md/.epub` once per milestone.
**Gates:** page-image check, no duplicated text, links work, bookmarks, licence line (CC BY-NC-SA 4.0), PDF/EPUB/MD.

## 4. Book 2: SpiReason Studies (target 300-400 pp)
**Sources:** (1) Laegna root, ~64k words, 160 headings, 33 lamps, in sandbox as `work/notion_root.md`; (2) Laegna Base Alphabet, ~10k words, 6 tables, 11 lamps; (3) "Bridging Discrete and Continuous Systems" (only child of Base Alphabet); optional Part IV later: other child pages of root (20), zero-division README, Iota E pages.
**Blocker:** Base Alphabet and Bridging arrived inline only. **Need upload of `SpiReasonStudiesSources/Book1..3_*.md`.**
**Pipeline:** Notion Markdown -> converter (headings, paragraphs, bullets, tables -> longtable, callouts with lamp icon -> lampbox, code, links) -> manuscript with **one unique accent per text** (colour + emblem; same accent in the text and in the final anthology), lamp count under every chapter title, bookmarks for each text, final **Lamp Anthology** with back-links, notation/definitions chapter (canonical glossary), "In standard terms" boxes (e.g. division by zero on the projective line), then manual passes in order of lamp density.
**Manual units:** notation/definitions (1), root page sections reworked where AI-written (4-6), social review of "Imperfection of ..." sections (1), Base Alphabet tables and Z/X/Y reconciliation with Book 3 (1), division-by-zero chapter (1). Provenance note: state which parts were AI-assisted.
**If under 300 pp:** add child pages by lamp density, zero-division chapter, and Laegna repository material.

## 5. Book 3: SpiReason Edition of Kybalion (target 120-180 pp)
**Rules:** every original maxim and "The All" word for word; keep commentary that still works as an approximate model; omit dated science silently (log for author only); four voices never blended: **Kybalion 1908 / Material correspondence (author, lamp) / Laegna reading (labelled paraphrase) / Modern explanation + math**; reading stance per chapter from `Considerations.md` (Appendix D); no folder trees; schoolbook feel with exercises.
**Steps:**
1. Collation: re-OCR `Kybalion.pdf` in chunks of ~50 pages (300 s limit per call) + upload Gutenberg text, majority vote, review disagreements; replace chapter files.
2. Import from `Consolidated.md`: vetted modern explanations and **math blocks**, Part II/III (The All; The All in All), Chapter XV axioms read in four voices, "One example, three models", provenance; replace my own wording where theirs is better, keep my figures.
3. Add first-mention boxes, Skeptic's Corner per principle (own wording, Twain manner), glossary, index.
4. Decide on Akhenaten/Hermes/Jesus comparison (author).
5. Later phase: Estonian and Russian editions (CoPilot EST/RUS drafts exist) after the English text is verified.
**Standing corrections:** polarity = speed vs inverse speed (done); two Z/X/Y conventions, always state which (Considerations section 3).

## 6. Next steps (do in this order; each session picks one per book + one shared item)
- **Book 3:** (a) re-OCR chunk 1-4; (b) once Gutenberg text arrives, collate and rebuild; (c) import Consolidated four-voice math blocks for Mentalism and Polarity.
- **Book 1:** hand-edit ch. 6 (Negative Thinking), then ch. 10, 8, 13; extend whitelist; fix notation.
- **Book 2:** on upload, convert Book1_I (root) first and typeset; lamp counts; unique design for text one.
- **Shared:** lamp library JSON from all Notion texts; figure library folder; glossary seed from ch. 1 glossary; update zip.

## 7. Session log
- 4-5 Dec 2026: Book 1 First Edition built (467 pp), Holy War hand-edited, off-page duplicate text bug fixed, licence set; Book 2 preview; Book 3 beta 93 pp with 7 study pages; design system and three covers; this plan.

## 8. Open decisions and uploads (author)
Uploads: `SpiReasonStudiesSources/*.md` (3 files), Gutenberg `pg14209.txt`, `bizpon.html`, logo/image folders. Decisions: confirm CC0 wording for Book 3 and licence for Book 2; Akhenaten comparison in or out; Book 2 subtitle; "[...]" markers (currently silent omissions); merge of ch. 4/5; Z/X/Y convention (Book 2 vs Book 3).

## 9. Technical notes (pitfalls already met)
- XeLaTeX: overlay covers need 2 passes; `\lg` clashes with a built-in (use `\renewcommand`); `\caption*` is undefined without the caption package (use manual caption); `fancyvrb` has no `breaklines` here; `imakeidx` with `noautomatic` needs manual `makeindex`; `longtable` needs `\endhead`; TikZ nodes with `\\` need `align=center`; `amsmath` is needed for `\text`, `\dfrac`.
- Source PDF `SpiReason.pdf` has invisible off-page lines (top < 0) in pp. 328-374; filter them. Regex over Notion text: do not use DOTALL with a heading pattern.
- Fonts: Crimson Text, Fira Sans, Latin Modern Math, DejaVu Sans Mono; Crimson lacks only bullets and a few symbols (handled).
- Scripts: Book 1 `work/extract.py -> blocks.py -> emit.py`; Book 3 `kyb/kyb_book.py` (chapters), `kyb/build_kyb.py` (book), `kyb/kyb_main.tex`; previews `previews/gen.py`.
