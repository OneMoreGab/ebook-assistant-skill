<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner-dark.svg"><img alt="ebook-assistant-skill: drop books in an inbox, say 'tidy the inbox', and an AI files, renames and indexes them by one fixed rulebook." src="docs/readme/banner-light.svg" width="100%"></picture>

<p align="center">
  <img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-1c1c1e">
  <img alt="Python 3, standard library only" src="https://img.shields.io/badge/python-3%20·%20stdlib%20only-1c1c1e">
  <img alt="Claude Code skill" src="https://img.shields.io/badge/Claude%20Code-skill-f5a623">
  <img alt="Also read by Codex, Cursor, Gemini CLI through AGENTS.md" src="https://img.shields.io/badge/AGENTS.md-Codex%20·%20Cursor%20·%20Gemini-f5a623">
</p>

## 1 · What it is

**For anyone with a folder full of downloaded ebooks and audiobooks: a rulebook, two small Python scripts and a Claude Code skill that turn the mess into a tidy, searchable library, and keep it tidy.**

Downloaded books arrive as a tangle: one title spread over three folders (a PDF, an EPUB, 8 audio parts), file names full of junk like `【精品汇-412】` or `@www.xxx.com`, the same author spelled two ways. You drop them in an inbox and tell your AI tool "tidy the inbox". It renames and files every book by the same written rules, logs every move so it can be undone, and always finishes by rebuilding the index, a manifest of every file, and an offline web page of your whole shelf.

<img alt="The generated library overview page: the fiction shelf with three demo books, each with a cover, an audiobook badge, three star ratings, a one-line summary and a fun fact" src="docs/readme/shot-main.png" width="100%">

<sub>Real output: `书库总览.html` written by [`scripts/build_html.py`](scripts/build_html.py). **Demo data:** a library of eight public-domain titles (Pride and Prejudice, Moby-Dick, Alice in Wonderland, Meditations …) made for this README; the summaries and star ratings are sample card data. The page itself is in Chinese, the language the rules were written for.</sub>

## 2 · Architecture

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/architecture-dark.svg"><img alt="Architecture: you drop books in 00-收件箱 and ask your AI tool to tidy it; the AI follows SKILL.md, AGENTS.md and the rulebook 整理规则.md; then it runs build_index.py and build_html.py, which write the HTML overview, one Obsidian note per book, and a file manifest" src="docs/readme/architecture-light.svg" width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/flow-dark.svg"><img alt="One tidy-up in seven steps: drop in, ask, name, file, log, rebuild, verify" src="docs/readme/flow-light.svg" width="100%"></picture>

## 3 · Screenshots

<img alt="Top of the overview: 8 books, 6 categories, average recommendation 4.6, 3 with audio; a search box, a sort menu and one chip per category" src="docs/readme/shot-a.png" width="100%">

<sub>Top of the page: counts, search, sort and one chip per category. Books without a cover get a generated gradient placeholder (the blue tile).</sub>

<p align="center"><img alt="Phone screen in dark mode: the Pride and Prejudice card with its cover, audiobook badge, ratings, summary and fun fact" src="docs/readme/shot-b.png" width="300"></p>

<p align="center"><sub>The same single HTML file on a 390 px phone. It works offline and follows the system's dark mode.</sub></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/stats-dark.svg"><img alt="install.sh creates 14 category folders; the demo run indexed 8 books (3 with audio) and fingerprinted 15 files in 0.06 seconds; it wrote 14 category notes, 15 manifest rows, 8 book notes, 8 author notes and 8 catalogue rows" src="docs/readme/stats-light.svg" width="100%"></picture>

### The three ideas

**1. The name is the identity.** A book folder is always named `中文书名 English Title - 中文作者 English Author`, Chinese first, both languages, unique in the whole library. Every book gets a stable 8-character id, `md5(title|author)[:8]`: it survives a move to another category and changes only on a rename. Two books with the same id means a duplicate, and `build_index.py` says so.

```
11-小说与故事/傲慢与偏见 Pride and Prejudice - 简·奥斯汀 Jane Austen/
├── 傲慢与偏见 Pride and Prejudice.epub
├── cover.jpg
└── audio/傲慢与偏见 Pride and Prejudice - Part 001.mp3
```

| Rule | Why |
|---|---|
| Chinese first, English second | Chinese readers scan Chinese; the English finds the original edition. |
| Several authors: first one + ` 等` | The full list goes in the TSV; a file name should not carry it. |
| Editions in full-width brackets | `（第2版）`, `（扫描版）` |
| **Cannot find it? Leave it in one language** | An invented translation is wrong metadata, which is worse than none. |

**2. One command rebuilds everything.** `python3 _索引/build_index.py` scans the disk and writes the Markdown notes with `[[links]]`, a `README.md`, `library.json` / `library.csv`, `文件清单.tsv` (every file with its md5) and `书库总览.html`. The iron rule: every merge, move, rename or delete ends with this command, or the index and the disk disagree.

**3. Facts and opinions are stored apart.**

| | Comes from | Kept by |
|---|---|---|
| Title, author, formats, size, audiobook, md5 | **scanning the disk** | nobody, automatic |
| Tags, difficulty, read or not | `_索引/书目补充.tsv` | you |
| One-line summary, fun fact, three ratings, cover URL | `_索引/卡片数据.tsv` | you (or the AI drafts it) |
| Reading notes | below "我的笔记" in `_索引/书目/*.md` | you; **the generator never overwrites it** |

The generator only rewrites the part between `<!-- AUTO:START -->` and `<!-- AUTO:END -->`.

## 4 · Install

```bash
git clone https://github.com/GabrielPower1969/ebook-assistant-skill.git
cd ebook-assistant-skill
./install.sh /path/to/your/ebook-library     # safe to re-run: existing rules and TSVs are kept
cd /path/to/your/ebook-library
# drop books into 00-收件箱/, then tell Claude Code: 整理收件箱 ("tidy the inbox")
python3 _索引/build_index.py                  # or run the rebuild yourself
open 书库总览.html
```

<img alt="Terminal: install.sh copies the skill, the rulebook and AGENTS.md and creates 14 category folders; build_index.py indexes 8 books, 8 authors and 15 files, lists 3 books still without a card, and updates the HTML; --verify reports the library matches the manifest with no duplicates" src="docs/readme/terminal.svg" width="100%">

<sub>Real output of the demo run (paths shortened to "…"). The AI tidy-up itself was not part of this run; the inbox file was left for it.</sub>

| You need | Version | Why |
|---|---|---|
| Python | 3 | The two generators; standard library only |
| Claude Code | any recent | Loads the skill from `.claude/skills/library-keeper/` |
| or another AI tool | Codex, Cursor, Gemini CLI … | They read `AGENTS.md`, the same rules without the skill mechanism |
| Obsidian | optional | Open the library folder to browse the notes and `[[links]]` |
| Git | optional | Track structure, never the books (see below) |

**Other commands:**

```bash
python3 _索引/build_index.py --verify    # lost, new, changed or duplicated files against the manifest
python3 _索引/build_index.py --restore   # recreate the empty folder skeleton from the manifest (after a clone)
```

**Structure in Git, books out of it.** `install.sh` writes a whitelist `.gitignore`: only rules, scripts, TSVs and notes are committed. On a new machine you `clone`, run `--restore` to rebuild the folders, put the books back, and `--verify` confirms not one file is missing or changed.

<details><summary><b>What install.sh puts in your library</b></summary>

```
your-library/
├── AGENTS.md                       entry point for every AI tool
├── .gitignore                      whitelist: structure in, books out
├── .claude/skills/library-keeper/  the Claude Code skill
├── _索引/
│   ├── build_index.py   build_html.py   模板/书库总览.css
│   ├── 整理规则.md       the rulebook, read by people and AI alike
│   ├── 书目补充.tsv      卡片数据.tsv
│   └── 书目/ 分类/ 作者/ 书单/ _操作日志/
└── 00-收件箱/ 01-思维与决策/ … 12-传记与人物/ 99-资料与说明书/
```

</details>

## 5 · The architecture in plain words

Think of it as **a small library with a strict librarian and a card catalogue**. Each book sits on exactly one shelf. The catalogue cards (the index) can point to the same book from many places: by author, by topic, by reading list. The librarian (your AI tool) follows a written rulebook, and after every change re-types the whole catalogue from what is actually on the shelves, so it can never drift.

| Part | In plain words | Where in the code |
|---|---|---|
| The rulebook | Naming, categories, what to do with duplicates, never delete silently. | [`skills/library-keeper/references/整理规则.md`](skills/library-keeper/references/整理规则.md) |
| The librarian's card | The short version an AI reads first; points to the rulebook. | [`skills/library-keeper/SKILL.md`](skills/library-keeper/SKILL.md), [`templates/AGENTS.md`](templates/AGENTS.md) |
| The catalogue maker | Walks the shelves, gives each book its id, writes notes, catalogue and manifest, checks for duplicates. | [`scripts/build_index.py`](scripts/build_index.py) |
| The display window | Turns the catalogue and your cards into one offline web page. | [`scripts/build_html.py`](scripts/build_html.py), [`scripts/模板/书库总览.css`](scripts/模板/书库总览.css) |
| Your own cards | Tags, ratings, summaries: the only things you type by hand. | [`templates/书目补充.tsv`](templates/书目补充.tsv), [`templates/卡片数据.tsv`](templates/卡片数据.tsv) |
| The front door | Copies all of the above into a library and builds the 14 shelves. | [`install.sh`](install.sh) |

**Follow one book** (an example of what the skill is told to do): a file called `【精品汇-412】Walden@www.xxx.com.epub` lands in `00-收件箱/`. You say "tidy the inbox". The AI reads `SKILL.md`, then the rulebook, looks up the title and author, and creates `07-心理与人生/瓦尔登湖 Walden - 亨利·戴维·梭罗 Henry David Thoreau/` with the EPUB inside, named after the folder. It writes the move to `_索引/_操作日志/`. Then it runs `build_index.py`, which gives the book its 8-character id, writes its note, adds a row to the catalogue and the manifest, and regenerates `书库总览.html`, where the book now appears with a placeholder cover and a hint to write its card.

**Why it is built this way:**

| # | Principle | Where it comes from |
|---|---|---|
| 1 | One book = one folder | Library science (FRBR): one work, many carriers (EPUB, PDF, audio). |
| 2 | Ids never change, only grow | Luhmann's slip box: renumbering breaks every old link. |
| 3 | One physical place, many links | Commonplace books: a card sits in one box, tags put it in many topics. |
| 4 | Short entry for people and AI, details on demand | Progressive disclosure, as in agent skills. |
| 5 | Structure in Git, binaries out | Rules and index can evolve and be rolled back; books do not belong in version control. |
| 6 | The name is the identity | A file system only has names to hold on to. |
| 7 | Use the library, not just tidy it | A well-organised empty system is still empty. |

<details><summary><b>Lessons from a real tidy-up (written into the rules)</b></summary>

The rules grew out of a real library of about 165 books and 844 files. One tidy-up merged 5 messy download folders (one held 7 books by the same author, another a 147-part audiobook), renamed 51 folders and 43 files to the bilingual naming, updated the two TSVs, 31 notes and every `[[link]]`, logged every `from → to`, and ended with 0 duplicate warnings and 0 broken references.

- **Look inside a folder before deleting it.** An audio folder once held two cover images; moving the MP3s and then deleting the folder lost them. "Never delete silently" now has a footnote.
- **Do not guess translations or authors.** A plausible-looking author name was invented once and later removed: wrong metadata is worse than none.
- **90% of the cost of a rename is updating references.** So the mapping comes first, the log is written to disk, and the reference check lives in the script.

</details>

---

<details><summary><b>中文速览</b></summary>

**一句话：** 用 AI 管理本地电子书库的完整方案：规则 + 生成器 + Claude Code Skill。把书丢进收件箱，对 AI 说「整理收件箱」，它每次都按同一套规则改名、归类、记日志，并且**每次都以重建索引和网页总览收尾**。

**怎么装：** `./install.sh /你的书库路径`，然后把书丢进 `00-收件箱/`，对 Claude Code 说「整理收件箱」，或自己跑 `python3 _索引/build_index.py`，打开 `书库总览.html`。其他 AI 工具（Codex、Cursor、Gemini CLI）读根目录的 `AGENTS.md`。

**架构一句话：** 文件归分类管（一本书只待一个地方），检索归索引层管（同一本书可以出现在任意多个地方）。名字即身份：`中文书名 English Title - 中文作者 English Author`，全库唯一，8 位稳定编号查重；客观事实扫盘得到，主观内容写在两个 TSV 和「我的笔记」里，生成器永不覆盖。

- 常用命令：`build_index.py`（改过任何结构后必跑）、`--verify`（校验丢失 / 新增 / 改变 / 重复）、`--restore`（新机器 clone 后复原目录骨架）。
- Git 只提交结构，不提交书：换机器 `clone` → `--restore` → 放回书 → `--verify`。
- 截图里的书库是演示数据：八本公版书，简介和评分是示例卡片。

</details>

<sub>MIT licence (see [LICENSE](LICENSE)) · Gabriel Chen · Christchurch, New Zealand</sub>
