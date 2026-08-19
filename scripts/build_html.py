#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
书库总览.html 生成器 —— 由 build_index.py 自动调用，不用单独跑。

数据来源：
  _索引/library.json    ← 扫描磁盘得到的客观事实（书名/作者/格式/体积/有声书）
  _索引/卡片数据.tsv     ← 手工策划的主观内容（一句话/趣味观点/三项评分/封面URL）
  _索引/模板/书库总览.css ← 样式，改样式改这个文件

规则：卡片数据.tsv 的第一列「路径」是外键。书挪了位置 / 改了名，
build_index.py 会自动把这一列改好（见 _操作日志/），不需要手动同步。
没有卡片数据的新书 → 自动生成占位封面 + 提示补一句话，不会漏掉。
"""
import os, json, csv, html, base64, hashlib, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "_索引")
CARDS = os.path.join(IDX, "卡片数据.tsv")
CSS = os.path.join(IDX, "模板", "书库总览.css")
OUT = os.path.join(ROOT, "书库总览.html")

CAT_STYLE = {
    "00-收件箱":       ("📥", "#B2BEC3"),
    "01-思维与决策":   ("🧠", "#6C5CE7"),
    "02-写作与表达":   ("✍️", "#00B894"),
    "03-理财与投资":   ("💰", "#FDCB6E"),
    "04-职业与成长":   ("🚀", "#0984E3"),
    "05-管理与领导":   ("🧭", "#E17055"),
    "06-商业与创业":   ("🏢", "#D63031"),
    "07-心理与人生":   ("🌱", "#00CEC9"),
    "08-哲学与宗教":   ("🏛️", "#6C5CE7"),
    "09-编程与技术":   ("💻", "#2D3436"),
    "10-健康与兴趣":   ("🎨", "#FD79A8"),
    "11-小说与故事":   ("📖", "#A29BFE"),
    "12-传记与人物":   ("🧑‍🚀", "#E84393"),
    "99-资料与说明书": ("📎", "#B2BEC3"),
}
GRADIENTS = [("#667eea", "#764ba2"), ("#f093fb", "#f5576c"), ("#4facfe", "#00f2fe"),
             ("#43e97b", "#38f9d7"), ("#fa709a", "#fee140"), ("#30cfd0", "#330867"),
             ("#a8edea", "#fed6e3"), ("#ff9a9e", "#fecfef"), ("#5ee7df", "#b490ca")]


def esc(s):
    return html.escape(s or "", quote=True)


def placeholder_cover(title):
    """没有真封面时，用书名首字生成一张渐变占位图（内联 data URI，离线可看）。"""
    i = int(hashlib.md5(title.encode("utf-8")).hexdigest(), 16) % len(GRADIENTS)
    c1, c2 = GRADIENTS[i]
    ch = html.escape((title or "?").strip()[0])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 340">\n'
           '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">\n'
           '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>\n'
           '<rect width="240" height="340" fill="url(#g)"/>\n'
           '<text x="120" y="195" font-family="-apple-system,PingFang SC,sans-serif" font-size="120" font-weight="700"\n'
           'fill="rgba(255,255,255,0.92)" text-anchor="middle" dominant-baseline="middle">%s</text>\n'
           '</svg>' % (c1, c2, ch))
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()


def load_cards():
    if not os.path.exists(CARDS):
        return {}
    rows = [l for l in open(CARDS, encoding="utf-8") if not l.startswith("#")]
    return {r["路径"]: r for r in csv.DictReader(rows, delimiter="\t") if r.get("路径")}


def stars(kind, n):
    n = int(n or 0)
    return "".join('<span class="%s%s">★</span>' % (kind, " on" if i < n else "") for i in range(5))


def build(books):
    cards = load_cards()
    css = open(CSS, encoding="utf-8").read() if os.path.exists(CSS) else "<style></style>"
    books = [b for b in books if b["分类"] != "00-收件箱"]
    cats = [c for c in CAT_STYLE if any(b["分类"] == c for b in books)]
    audio_n = len([b for b in books if b["有声书"]])
    recs = [int(cards[b["路径"]]["推荐指数"]) for b in books
            if b["路径"] in cards and cards[b["路径"]].get("推荐指数", "").isdigit()]
    avg = round(sum(recs) / len(recs), 1) if recs else 0
    covered = len([b for b in books if cards.get(b["路径"], {}).get("封面URL")])

    o = ['<!doctype html>', '<html lang="zh-CN">', '<head>', '<meta charset="UTF-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
         '<title>我的书库总览</title>', css, '</head>', '<body>', '',
         '<div class="hero">', '  <h1>📚 我的书库总览</h1>',
         '  <p>全部 %d 本书 · 推荐指数 / 受欢迎程度 / 知名度 · 真实封面 %d 本，其余用生成占位图</p>' % (len(books), covered),
         '  <div class="stats">',
         '    <div class="stat"><div class="stat-num">%d</div><div class="stat-label">总书目</div></div>' % len(books),
         '    <div class="stat"><div class="stat-num">%d</div><div class="stat-label">分类</div></div>' % len(cats),
         '    <div class="stat"><div class="stat-num">%s</div><div class="stat-label">平均推荐指数</div></div>' % avg,
         '    <div class="stat"><div class="stat-num">%d</div><div class="stat-label">含有声书</div></div>' % audio_n,
         '  </div>', '</div>', '',
         '<div class="controls">',
         '  <input id="search" type="text" placeholder="🔍 搜书名 / 作者 / 分类…">',
         '  <select id="sort" class="sort-select">',
         '    <option value="default">默认排序（分类）</option>',
         '    <option value="rec-desc">推荐指数 ↓</option>',
         '    <option value="fame-desc">知名度 ↓</option>',
         '    <option value="pop-desc">受欢迎程度 ↓</option>',
         '    <option value="title-asc">书名 A→Z</option>',
         '  </select>', '</div>', '']

    nav = []
    for c in cats:
        emoji, color = CAT_STYLE[c]
        n = len([b for b in books if b["分类"] == c])
        nav.append('<a href="#cat-%s" class="nav-item" style="--cat-color:%s">%s %s<span class="nav-count">%d</span></a>'
                   % (esc(c), color, emoji, esc(c.split("-", 1)[1]), n))
    o.append('<div class="nav">%s</div>' % "".join(nav))
    o += ['', '<div id="content">', '']

    for c in cats:
        emoji, color = CAT_STYLE[c]
        bs = sorted([b for b in books if b["分类"] == c], key=lambda x: x["书名"])
        o += ['<section class="cat-section" id="cat-%s" data-cat="%s">' % (esc(c), esc(c)),
              '  <div class="cat-header" style="--cat-color:%s">' % color,
              '    <span class="cat-emoji">%s</span>' % emoji,
              '    <h2>%s</h2>' % esc(c),
              '    <span class="cat-count">%d 本</span>' % len(bs),
              '  </div>', '  <div class="grid">']
        for b in bs:
            d = cards.get(b["路径"], {})
            rec, pop, fame = d.get("推荐指数", "3"), d.get("受欢迎度", "3"), d.get("知名度", "3")
            cover = d.get("封面URL") or placeholder_cover(b["书名"])
            summary = d.get("一句话") or b.get("一句话") or "（还没写简介 —— 在 _索引/卡片数据.tsv 里补一行）"
            fun = d.get("趣味观点", "")
            tags = [t for t in (d.get("标签", "") or ",".join(b.get("标签", []))).split(",") if t.strip()]
            badge = '<span class="badge">🎧 有声书</span>' if b["有声书"] else ""
            o += ['<article class="card" data-cat="%s" data-title="%s" data-author="%s"' % (esc(c), esc(b["书名"]), esc(b["作者"])),
                  ' data-rec="%s" data-fame="%s" data-pop="%s" data-id="%s">' % (esc(rec), esc(fame), esc(pop), esc(b.get("编号", ""))),
                  '  <div class="cover-wrap">',
                  '    <img class="cover" src="%s" alt="%s封面" loading="lazy">' % (esc(cover), esc(b["书名"])),
                  '    %s' % badge,
                  '  </div>',
                  '  <div class="card-body">',
                  '    <h3 class="title">%s</h3>' % esc(b["书名"]),
                  '    <p class="author">%s</p>' % esc(b["作者"]),
                  '    <div class="ratings">',
                  '      <div class="rating-row"><span class="rlabel">推荐指数</span><span class="stars">%s</span></div>' % stars("rec", rec),
                  '      <div class="rating-row"><span class="rlabel">受欢迎度</span><span class="stars">%s</span></div>' % stars("pop", pop),
                  '      <div class="rating-row"><span class="rlabel">知名度　</span><span class="stars">%s</span></div>' % stars("fame", fame),
                  '    </div>',
                  '    <p class="summary">%s</p>' % esc(summary)]
            if fun:
                o.append('    <div class="fun"><span class="fun-label">💡 趣味观点</span>%s</div>' % esc(fun))
            o += ['    <div class="tags">%s</div>' % "".join('<span class="tag">#%s</span>' % esc(t.strip()) for t in tags),
                  '    <div class="path">📂 %s ｜ %s</div>' % (esc(b["路径"]), esc(" ".join(b["格式"]) or "—")),
                  '  </div>', '</article>']
        o += ['</div>', '</section>', '']

    o += ['</div>', '', '<div class="empty-state" id="empty">没有找到匹配的书 🤷</div>', '',
          '<footer>',
          '  由 <code>python3 _索引/build_index.py</code> 于 %s 自动生成 ·' % datetime.date.today().isoformat(),
          '  客观数据来自磁盘扫描，简介与评分来自 <code>_索引/卡片数据.tsv</code>',
          '</footer>', '', SCRIPT, '</body>', '</html>', '']
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(o))
    return len(books), covered


SCRIPT = """<script>
const search = document.getElementById('search');
const sortSel = document.getElementById('sort');
const content = document.getElementById('content');
const empty = document.getElementById('empty');
const allCards = Array.from(document.querySelectorAll('.card'));

function applyFilter() {
  const q = search.value.trim().toLowerCase();
  let visibleCount = 0;
  allCards.forEach(c => {
    const hay = (c.dataset.title + ' ' + c.dataset.author + ' ' + c.dataset.cat).toLowerCase();
    const match = !q || hay.includes(q);
    c.classList.toggle('hidden', !match);
    if (match) visibleCount++;
  });
  document.querySelectorAll('.cat-section').forEach(sec => {
    const anyVisible = Array.from(sec.querySelectorAll('.card')).some(c => !c.classList.contains('hidden'));
    sec.style.display = anyVisible ? '' : 'none';
  });
  empty.style.display = visibleCount === 0 ? 'block' : 'none';
  content.style.display = visibleCount === 0 ? 'none' : '';
}

function applySort() {
  const mode = sortSel.value;
  if (mode === 'default') { location.reload(); return; }
  const cards = allCards.slice();
  const keyMap = { 'rec-desc': 'rec', 'fame-desc': 'fame', 'pop-desc': 'pop' };
  if (mode === 'title-asc') {
    cards.sort((a, b) => a.dataset.title.localeCompare(b.dataset.title, 'zh'));
  } else {
    const k = keyMap[mode];
    cards.sort((a, b) => (b.dataset[k] - a.dataset[k]));
  }
  document.querySelectorAll('.cat-section').forEach(s => s.remove());
  document.querySelectorAll('.nav').forEach(n => n.style.display = 'none');
  const grid = document.createElement('div');
  grid.className = 'grid';
  grid.style.maxWidth = '1400px';
  grid.style.margin = '0 auto';
  grid.style.padding = '8px 24px';
  cards.forEach(c => grid.appendChild(c));
  content.appendChild(grid);
}

search.addEventListener('input', applyFilter);
sortSel.addEventListener('change', applySort);
</script>"""


if __name__ == "__main__":
    data = json.load(open(os.path.join(IDX, "library.json"), encoding="utf-8"))
    n, c = build(data["书目"])
    print("✅ 书库总览.html 已生成：%d 本，%d 本有真实封面" % (n, c))
