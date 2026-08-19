#!/usr/bin/env bash
# 把这套书库管理方案装进一个书库目录。
#   用法：  ./install.sh /path/to/your/ebook-library
# 幂等：已存在的文件不会被覆盖（除了 scripts/ 下的生成器，那个总是更新到最新版）。
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DST="${1:-}"
if [ -z "$DST" ]; then echo "用法: $0 /path/to/your/ebook-library"; exit 1; fi
mkdir -p "$DST"
cd "$DST"

echo "→ 装到: $DST"

mkdir -p _索引/{书目,分类,作者,书单,模板,_操作日志} .claude/skills/library-keeper

# 1) 生成器脚本：总是更新到最新版
cp "$SRC/scripts/build_index.py" "$SRC/scripts/build_html.py" _索引/
cp "$SRC/scripts/模板/书库总览.css" _索引/模板/
echo "  ✓ _索引/build_index.py, build_html.py, 模板/书库总览.css"

# 2) Claude Code skill
cp -R "$SRC/skills/library-keeper/." .claude/skills/library-keeper/
echo "  ✓ .claude/skills/library-keeper/"

# 3) 规则文档（已存在就不动，你可能已经改过）
keep() { # keep <src> <dst>
  if [ -e "$2" ]; then echo "  · 已存在，跳过: $2"; else cp "$1" "$2"; echo "  ✓ $2"; fi
}
keep "$SRC/skills/library-keeper/references/整理规则.md" "_索引/整理规则.md"
keep "$SRC/templates/AGENTS.md"        "AGENTS.md"
keep "$SRC/templates/书目补充.tsv"      "_索引/书目补充.tsv"
keep "$SRC/templates/卡片数据.tsv"      "_索引/卡片数据.tsv"
keep "$SRC/templates/gitignore-whitelist" ".gitignore"

# 4) 分类骨架
for d in 00-收件箱 01-思维与决策 02-写作与表达 03-理财与投资 04-职业与成长 \
         05-管理与领导 06-商业与创业 07-心理与人生 08-哲学与宗教 09-编程与技术 \
         10-健康与兴趣 11-小说与故事 12-传记与人物 99-资料与说明书; do
  mkdir -p "$d"
done
echo "  ✓ 14 个分类目录"

echo
echo "装好了。下一步："
echo "  1. 把书丢进 00-收件箱/"
echo "  2. python3 _索引/build_index.py"
echo "  3. 打开 书库总览.html"
