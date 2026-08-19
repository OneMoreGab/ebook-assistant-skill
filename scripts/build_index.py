#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
书库索引生成器 —— 扫描文件夹，生成 Obsidian 双链笔记 + 机器可读目录。
用法：  python3 _索引/build_index.py
规则见：_索引/整理规则.md
它只会重写「自动生成区」，你在书目笔记里手写的读书笔记不会被覆盖。
"""
import os, re, json, csv, datetime, hashlib, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX  = os.path.join(ROOT, "_索引")
SEED = os.path.join(IDX, "书目补充.tsv")

CAT_DESC = {
 "00-收件箱":      "新下载的书先扔这里，整理时再归位",
 "01-思维与决策":  "学会怎么想清楚：批判性思维、认知偏差、风险",
 "02-写作与表达":  "学会怎么说清楚：写作、文案、演讲、影响力",
 "03-理财与投资":  "学会怎么管钱：理财入门、投资心法",
 "04-职业与成长":  "学会怎么走职业路：规划、时间管理、学习方法",
 "05-管理与领导":  "学会怎么带人：管理、反馈、愿景",
 "06-商业与创业":  "看懂生意是怎么回事：商业模式、创业、行业史",
 "07-心理与人生":  "安顿好自己：心理学、意义、人生课题",
 "08-哲学与宗教":  "想根本问题：哲学入门、宗教经典导读",
 "09-编程与技术":  "吃饭的手艺：编程语言、算法、工程",
 "10-健康与兴趣":  "身体和爱好：健康饮食、绘画等",
 "11-小说与故事":  "纯粹为了读故事：小说、类型文学",
 "12-传记与人物":  "看一个人的一生：自传、他传、人物纪实",
 "99-资料与说明书":"不是书的东西：说明书、行业资料",
}
SKIP = {"_索引", ".claude"}
DOC_EXT = {".epub",".pdf",".mobi",".azw3",".txt",".zip",".rar",".doc",".docx"}
IMG_EXT = {".jpg",".jpeg",".png"}
AUD_EXT = {".mp3",".m4a",".m4b",".aac",".flac",".wav"}

AUTO_S, AUTO_E = "<!-- AUTO:START 自动生成，勿手改 -->", "<!-- AUTO:END -->"

def human(n):
    for u in ("B","KB","MB","GB"):
        if n < 1024: return "%.0f %s" % (n, u) if u != "B" else "%d B" % n
        n /= 1024.0
    return "%.1f TB" % n

# ---------------- 命名规范 v2：书名/作者拆解 + 稳定编号 ----------------
def split_folder(bk):
    """书文件夹名 = 「书名 - 作者」。书名里可以有 ' - '，所以从右边切一次。"""
    if " - " in bk:
        t, a = bk.rsplit(" - ", 1)
        return t.strip(), a.strip()
    return bk.strip(), "待确认"

CJK = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")

def split_bilingual(text):
    """「三体I：地球往事 The Three-Body Problem」→ (中文名, 英文名)。切不开就原样返回。"""
    toks = text.split(" ")
    for i in range(len(toks)):
        if i and not any(CJK.search(t) for t in toks[i:]):
            return " ".join(toks[:i]), " ".join(toks[i:])
    return (text, "") if CJK.search(text) else ("", text)

def book_id(title, author):
    """稳定编号：只由「书名+作者」决定，换分类不会变，用于跨文件引用。"""
    key = re.sub(r"\s+", "", title + "|" + author).lower()
    return hashlib.md5(key.encode("utf-8")).hexdigest()[:8]

def check_unique(books):
    """命名铁律：全库不能出现两本同名同作者的书。"""
    seen, dup = {}, []
    for b in books:
        k = b["编号"]
        if k in seen:
            dup.append((seen[k], b["路径"]))
        seen[k] = b["路径"]
    return dup

def load_seed():
    d = {}
    if not os.path.exists(SEED): return d
    with open(SEED, encoding="utf-8") as f:
        rows = [l for l in f if not l.startswith("#")]
    for r in csv.DictReader(rows, delimiter="\t"):
        if not r.get("书目文件夹"): continue
        d[(r["分类"].strip(), r["书目文件夹"].strip())] = {k: (v or "").strip() for k, v in r.items()}
    return d

def scan():
    seed, books = load_seed(), []
    for cat in sorted(os.listdir(ROOT)):
        cdir = os.path.join(ROOT, cat)
        if not os.path.isdir(cdir) or cat in SKIP or cat.startswith("."): continue
        for bk in sorted(os.listdir(cdir)):
            bdir = os.path.join(cdir, bk)
            if not os.path.isdir(bdir) or bk.startswith("."): continue
            fmts, audio, cover, size = set(), 0, None, 0
            for dp, _dn, fns in os.walk(bdir):
                for fn in fns:
                    if fn.startswith("."): continue
                    p = os.path.join(dp, fn); ext = os.path.splitext(fn)[1].lower()
                    size += os.path.getsize(p)
                    if   ext in DOC_EXT: fmts.add(ext.lstrip("."))
                    elif ext in AUD_EXT: audio += 1
                    elif ext in IMG_EXT: cover = os.path.relpath(p, ROOT)
            title, author = split_folder(bk)
            s = seed.get((cat, bk), {})
            author = s.get("作者") or author
            zh, en = split_bilingual(title)
            books.append({
              "书名": title, "中文名": zh, "英文名": en,
              "编号": book_id(title, author),
              "完整名": bk, "分类": cat, "作者": author,
              "路径": "%s/%s" % (cat, bk),
              "格式": sorted(fmts), "有声书": audio > 0, "音频文件数": audio,
              "封面": cover, "体积": size, "体积可读": human(size),
              "一句话": s.get("一句话介绍", ""), "难度": s.get("难度", ""),
              "状态": s.get("状态", "未读"),
              "标签": [t for t in (s.get("标签","").split(",")) if t.strip()],
            })
    return books

def wr(p, txt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: f.write(txt)

def merge_auto(path, auto):
    """保留用户手写内容，只替换自动生成区。"""
    if os.path.exists(path):
        old = open(path, encoding="utf-8").read()
        if AUTO_S in old and AUTO_E in old:
            head = old.split(AUTO_S)[0]; tail = old.split(AUTO_E, 1)[1]
            return head + AUTO_S + auto + AUTO_E + tail
        return old.rstrip() + "\n\n" + AUTO_S + auto + AUTO_E + "\n"
    return None

def build(books):
    today = datetime.date.today().isoformat()
    authors, tags = {}, {}
    for b in books:
        if b["作者"] not in ("待确认", "—", ""): authors.setdefault(b["作者"], []).append(b)
        for t in b["标签"]: tags.setdefault(t, []).append(b)

    # ---- 每本书一个笔记 ----
    for b in books:
        fm = ["---", "编号: %s" % b["编号"], "书名: %s" % b["书名"],
              "中文名: %s" % b["中文名"], "英文名: %s" % b["英文名"], "作者: %s" % b["作者"],
              "分类: %s" % b["分类"], "格式: [%s]" % ", ".join(b["格式"]),
              "有声书: %s" % ("是" if b["有声书"] else "否"),
              "难度: %s" % b["难度"], "状态: %s" % b["状态"],
              "体积: %s" % b["体积可读"],
              "标签: [%s]" % ", ".join(b["标签"]), "---", ""]
        auto = "\n\n# %s\n\n> %s\n\n" % (b["书名"], b["一句话"] or "（还没写简介）")
        auto += "| | |\n|---|---|\n"
        auto += "| 作者 | [[%s]] |\n" % b["作者"]
        auto += "| 分类 | [[%s]] |\n" % b["分类"]
        auto += "| 格式 | %s |\n" % (" · ".join(b["格式"]) or "—")
        if b["有声书"]: auto += "| 有声书 | 有，%d 个音频文件 |\n" % b["音频文件数"]
        auto += "| 大小 | %s |\n" % b["体积可读"]
        auto += "| 标签 | %s |\n" % (" ".join("#" + t for t in b["标签"]) or "—")
        auto += "| 文件位置 | `%s/` |\n\n" % b["路径"]
        auto += "[📂 打开文件夹](<../../%s/>)\n\n" % b["路径"]
        auto += "---\n\n"
        path = os.path.join(IDX, "书目", b["书名"].replace("/", "／") + ".md")
        merged = merge_auto(path, auto)
        wr(path, merged if merged else "".join("\n".join(fm)) + AUTO_S + auto + AUTO_E +
           "\n## 我的笔记\n\n（这一行以下随便写，重新生成索引不会覆盖）\n")

    # ---- 分类 MOC ----
    for cat, desc in CAT_DESC.items():
        bs = [b for b in books if b["分类"] == cat]
        t = "---\n类型: 分类\n---\n\n# %s\n\n> %s\n\n共 **%d** 本。\n\n" % (cat, desc, len(bs))
        if bs:
            t += "| 书 | 作者 | 一句话 | 格式 | 难度 |\n|---|---|---|---|---|\n"
            for b in sorted(bs, key=lambda x: (x["难度"] != "入门", x["书名"])):
                t += "| [[%s]]%s | %s | %s | %s | %s |\n" % (
                     b["书名"], " 🎧" if b["有声书"] else "", b["作者"],
                     b["一句话"], " ".join(b["格式"]), b["难度"])
        else:
            t += "*（暂时是空的）*\n"
        wr(os.path.join(IDX, "分类", cat + ".md"), t)

    # ---- 作者页 ----
    for a, bs in authors.items():
        t = "---\n类型: 作者\n---\n\n# %s\n\n共 **%d** 本：\n\n" % (a, len(bs))
        for b in sorted(bs, key=lambda x: x["书名"]):
            t += "- [[%s]] — %s  `%s`\n" % (b["书名"], b["一句话"], b["分类"])
        wr(os.path.join(IDX, "作者", a.replace("/", "／") + ".md"), t)

    # ---- 标签页 ----
    t = "---\n类型: 索引\n---\n\n# 按标签找书\n\n"
    for tag in sorted(tags, key=lambda x: (-len(tags[x]), x)):
        t += "\n### #%s （%d）\n" % (tag, len(tags[tag]))
        for b in sorted(tags[tag], key=lambda x: x["书名"]):
            t += "- [[%s]]\n" % b["书名"]
    wr(os.path.join(IDX, "按标签找书.md"), t)

    # ---- 机器可读 ----
    wr(os.path.join(IDX, "library.json"), json.dumps(
        {"生成时间": today, "总数": len(books), "书目": books}, ensure_ascii=False, indent=1))
    with open(os.path.join(IDX, "library.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["编号","书名","中文名","英文名","作者","分类","一句话","格式","有声书","难度","状态","标签","大小","路径"])
        for b in books:
            w.writerow([b["编号"], b["书名"], b["中文名"], b["英文名"], b["作者"], b["分类"], b["一句话"], " ".join(b["格式"]),
                        "是" if b["有声书"] else "否", b["难度"], b["状态"],
                        " ".join(b["标签"]), b["体积可读"], b["路径"]])

    # ---- 根 README ----
    t  = "# 📚 我的书库\n\n"
    t += "> 自动生成于 %s ｜ 共 **%d** 本 ｜ 重新生成：`python3 _索引/build_index.py`\n\n" % (today, len(books))
    t += "## 🚪 索引入口（从这里开始）\n\n"
    t += "| 我想…… | 去这里 |\n|---|---|\n"
    t += "| 直接找本书看 | 下面的**分类一览**，点进去就是文件夹 |\n"
    t += "| 按作者 / 标签 / 主题检索 | [`_索引/`](_索引/) — 用 **Obsidian 打开整个 `ebook` 文件夹**当仓库，双链和反向链接才活起来 |\n"
    t += "| 看某本书的笔记 | [`_索引/书目/`](_索引/书目/) — 一本书一篇 |\n"
    t += "| 看某个作者的全部书 | [`_索引/作者/`](_索引/作者/) — 自动汇总 |\n"
    t += "| 按标签横着找 | [`_索引/按标签找书.md`](_索引/按标签找书.md) |\n"
    t += "| 按主题清单读 | [`_索引/书单/`](_索引/书单/) — 跨分类的阅读路线 |\n"
    t += "| 用 Excel / 脚本处理 | [`_索引/library.csv`](_索引/library.csv) ／ [`library.json`](_索引/library.json) |\n"
    t += "| **知道这套规则为什么这么定** | [`_索引/整理规则.md`](_索引/整理规则.md) |\n"
    t += "| 让 AI 帮我管 | [`AGENTS.md`](AGENTS.md) — 任何 AI 工具的统一入口 |\n"
    t += "| 加新书 | 丢进 [`00-收件箱/`](00-收件箱/)，然后说一句「整理收件箱」 |\n\n"
    t += "## 分类一览\n\n| 分类 | 这里放什么 | 数量 |\n|---|---|---|\n"
    for cat, desc in CAT_DESC.items():
        n = len([b for b in books if b["分类"] == cat])
        t += "| [%s](%s/) | %s | %d |\n" % (cat, cat, desc, n)
    audio = [b for b in books if b["有声书"]]
    t += "\n## 🎧 有音频的书（%d）\n\n" % len(audio)
    for b in audio:
        t += "- **%s** — %s（%d 个音频 + %s）→ `%s/`\n" % (
             b["书名"], b["作者"], b["音频文件数"], " ".join(b["格式"]), b["路径"])
    t += "\n## 全部书目\n\n| 书 | 作者 | 分类 | 格式 |\n|---|---|---|---|\n"
    for b in sorted(books, key=lambda x: (x["分类"], x["书名"])):
        t += "| %s%s | %s | %s | %s |\n" % (b["书名"], " 🎧" if b["有声书"] else "",
                                            b["作者"], b["分类"], " ".join(b["格式"]) or "—")
    wr(os.path.join(ROOT, "README.md"), t)
    return len(books), len(authors), len(tags)

# ---------------- 文件清单：让「只提交结构」的 Git 仓库也能校验和复原 ----------------
MANIFEST = os.path.join(IDX, "文件清单.tsv")

def _walk_files():
    for cat in sorted(os.listdir(ROOT)):
        cdir = os.path.join(ROOT, cat)
        if not os.path.isdir(cdir) or cat in SKIP or cat.startswith("."): continue
        for dp, _dn, fns in os.walk(cdir):
            for fn in sorted(fns):
                if fn.startswith("."): continue
                p = os.path.join(dp, fn)
                yield os.path.relpath(p, ROOT), p

def _md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def write_manifest():
    rows = [(rel, os.path.getsize(p), _md5(p)) for rel, p in _walk_files()]
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("# 书库文件清单 —— 每次整理后自动生成，用于校验完整性 / 复原目录骨架 / 跨文件夹查重\n")
        f.write("# 校验: python3 _索引/build_index.py --verify   复原空目录: --restore\n")
        f.write("相对路径\t字节数\tmd5\n")
        for r in rows: f.write("%s\t%d\t%s\n" % r)
    return len(rows)

def read_manifest():
    if not os.path.exists(MANIFEST): return None
    out = {}
    for l in open(MANIFEST, encoding="utf-8"):
        if l.startswith("#") or l.startswith("相对路径"): continue
        parts = l.rstrip("\n").split("\t")
        if len(parts) == 3: out[parts[0]] = (int(parts[1]), parts[2])
    return out

def verify():
    old = read_manifest()
    if old is None: print("❌ 还没有文件清单，先跑一次 build_index.py"); return 2
    cur = {rel: (os.path.getsize(p), _md5(p)) for rel, p in _walk_files()}
    missing = sorted(set(old) - set(cur))
    added   = sorted(set(cur) - set(old))
    changed = sorted(r for r in set(old) & set(cur) if old[r][1] != cur[r][1])
    for label, items in (("丢失", missing), ("新增", added), ("内容改变", changed)):
        if items:
            print("\n%s %d 个:" % (label, len(items)))
            for i in items[:40]: print("   ", i)
            if len(items) > 40: print("    …… 还有 %d 个" % (len(items) - 40))
    # 跨文件夹重复检测
    byhash = {}
    for rel, (_s, h) in cur.items(): byhash.setdefault(h, []).append(rel)
    dups = {h: v for h, v in byhash.items() if len(v) > 1}
    if dups:
        print("\n⚠️  发现 %d 组 MD5 完全相同的重复文件:" % len(dups))
        for h, v in dups.items():
            print("    %s" % h[:8])
            for x in v: print("      -", x)
    if not (missing or added or changed or dups):
        print("✅ 与清单完全一致，%d 个文件，无重复。" % len(cur))
    return 0

def restore_skeleton():
    old = read_manifest()
    if old is None: print("❌ 没有文件清单"); return 2
    made = 0
    for rel in old:
        d = os.path.dirname(os.path.join(ROOT, rel))
        if not os.path.isdir(d): os.makedirs(d, exist_ok=True); made += 1
    print("✅ 已按清单复原 %d 个目录（文件需自行放回，对照 _索引/文件清单.tsv）" % made)
    return 0

def check_cards(books):
    """卡片数据.tsv 的「路径」是外键，书挪了位置要跟着改。这里只报告，不自动删。"""
    f = os.path.join(IDX, "卡片数据.tsv")
    if not os.path.exists(f): return
    rows = [l for l in open(f, encoding="utf-8") if not l.startswith("#")]
    paths = {r["路径"] for r in csv.DictReader(rows, delimiter="\t") if r.get("路径")}
    live = {b["路径"] for b in books}
    orphan, naked = sorted(paths - live), sorted(live - paths)
    if orphan:
        print("⚠️  卡片数据.tsv 里有 %d 行指向不存在的书（书挪走了？改这一列）：" % len(orphan))
        for x in orphan[:10]: print("     ", x)
    if naked:
        print("📝 %d 本书还没写卡片（HTML 里会显示占位图和提示）：" % len(naked))
        for x in naked[:10]: print("     ", x)

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--verify":   sys.exit(verify())
    if arg == "--restore":  sys.exit(restore_skeleton())
    bs = scan()
    dup = check_unique(bs)
    for x, y in dup:
        print("⚠️  重名（书名+作者完全相同，必须区分版本）：\n     %s\n     %s" % (x, y))
    n, a, t = build(bs)
    m = write_manifest()
    print("✅ 索引已生成：%d 本书 / %d 位作者 / %d 个标签 / 清单 %d 个文件" % (n, a, t, m))
    check_cards(bs)
    try:
        import build_html
        hn, hc = build_html.build(bs)
        print("✅ 书库总览.html 已更新：%d 本，%d 本有真实封面" % (hn, hc))
    except Exception as e:
        print("⚠️  HTML 没生成：%s" % e)
