#!/usr/bin/env python3
"""跨 repo 依賴檢查器：每個 repo 都可能被單獨公開、單獨下載，不該因為少裝別的 repo 而壞掉。

用法：
    python tools/check-deps.py                # 掃本 repo 的所有同層專案
    python tools/check-deps.py <路徑> [路徑…]  # 只掃指定的專案

規則（政策見 AGENTS.md〈工作約定〉的跨 repo 依賴一條）：
  1. 用路徑直接指到別的 repo（`../media-short-film/…`、`agents/<repo>/…`）——別人的電腦上沒有那個資料夾  # deps-ok: 說明文字裡的範例，不是依賴
  2. 程式碼在家目錄找全域技能時只找 Claude Code 一家（`~/.claude/skills/<技能>`），其他三家 Agent 裝了也找不到
  3. 用到別的 repo 的全域技能，README 卻沒附那個 repo 的安裝網址
  4. 用到的技能不在基本必裝 repo（BASE_REPOS）裡，README 卻沒標成選用

跟 check-platform.py 一樣：不會遇到第一個命中就停、只掃 git 追蹤中的檔案、豁免要看得見。
豁免兩種：repo 根目錄的 `.deps-ok`（一行一個檔案路徑，或 `skill:<技能名>`），以及行內 `deps-ok` 註解。
"""

import json
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 基本必裝 repo：依賴它們是正常的，只要求 README 附安裝網址。改這裡要同步改 AGENTS.md 那條規則。
BASE_REPOS = {"agent-setup-guide", "teach-file-toolkit"}
# 維護用 repo：只服務「維護這一大群 repo」的工作流程（開工收工、同步技能、共用工具正本），
# 不是任何 repo 的執行期功能。引用它們不算依賴，但略過幾處要印出來。
# 反過來，它們本身的工作就是列出、同步別的 repo 的東西，所以規則 3、4 不套用在它們身上（規則 1、2 照套）。
MAINTAINER_REPOS = {"agent-project-flow", "agent-skill-sync", "media-toolkit"}
GITHUB = "github.com/changyiwu/"

TEXT_SUFFIXES = {".md", ".py", ".ps1", ".psm1", ".sh", ".js", ".mjs", ".cjs", ".ts",
                 ".json", ".yaml", ".yml", ".toml", ".cmd", ".bat", ".txt", ".html"}
CODE_SUFFIXES = {".py", ".ps1", ".psm1", ".sh", ".js", ".mjs", ".cjs", ".ts", ".cmd", ".bat"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "site-packages", "__pycache__",
             "dist", "build", "generated", "output", "outputs", "tmp", "scratch",
             ".skill-install", ".netlify", "待刪除"}
# 專案技能（隨 repo 走、不另外安裝）放在這兩種資料夾；其餘的 SKILL.md 才是全域技能的正本
PROJECT_SKILL_DIRS = {".agents", ".claude"}

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_OK = re.compile(r"deps-ok")
OPTIONAL = re.compile(r"選用|選配|選裝|可選|optional", re.I)
SEP = r"""['"]?\s*[\\/,]+\s*['"]?"""
# 規則 2：家目錄底下的 .claude/skills/<名>。專案內的 `.claude/skills/` 入口不算（沒有家目錄錨點）
HOME_CLAUDE = re.compile(
    r"(~|\$HOME|USERPROFIL[E]|home\(\)|expanduser)[^\n]{0,40}?"   # [E] 拆字：免得 check-platform 把這行當成用了 Windows 環境變數
    r"\.claude" + SEP + "skills" + SEP + r"([A-Za-z0-9._-]+)")
OTHER_AGENT_DIRS = re.compile(r"\.agents" + SEP + r"skills|opencode|\.gemini|\.codex")


def tracked_files(root: Path):
    """git 追蹤中的檔案；不是 repo 或 git 不可用時回傳 None（＝全掃）。"""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                             capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return {q for q in out.stdout.decode("utf-8", errors="replace").split("\0") if q}


def repo_files(root: Path, tracked):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if SKIP_DIRS.intersection(rel.parts):
            continue
        if tracked is not None and rel.as_posix() not in tracked:
            continue
        yield path, rel


def skill_name(path: Path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[:12]:
        m = re.match(r"\s*name:\s*['\"]?([A-Za-z0-9._-]+)", line)
        if m:
            return m.group(1)
    return None


def build_registry(repos):
    """全域技能名稱 → 正本所在的 repo。只看 git 追蹤中、不在專案技能資料夾裡的 SKILL.md。"""
    reg = {}
    for root in repos:
        for path, rel in repo_files(root, tracked_files(root)):
            if path.name != "SKILL.md" or PROJECT_SKILL_DIRS.intersection(rel.parts):
                continue
            if len(rel.parts) == 1:      # 根目錄的 SKILL.md 多半是整包標記，不是技能
                continue
            name = skill_name(path)
            if name:
                reg.setdefault(name, set()).add(root.name)
    return reg


def shared_copies(root: Path):
    """media-toolkit 同步過來的副本：內容歸正本管，在下游報出來也改不了。"""
    f = root / "shared-tools.lock.json"
    if not f.is_file():
        return set()
    try:
        files = json.loads(f.read_text(encoding="utf-8")).get("files", {})
    except ValueError:
        return set()
    return {k.replace("\\", "/") for k in files}


def code_line_flags(path: Path, lines):
    """每行是不是程式碼：程式檔整份都是；Markdown 只算圍籬內。說明文字裡舉的路徑例子不算「找技能」。"""
    suffix = path.suffix.lower()
    if suffix in CODE_SUFFIXES:
        return [True] * len(lines)
    if suffix != ".md":
        return [False] * len(lines)
    flags, inside = [], False
    for line in lines:
        if FENCE.match(line):
            inside = not inside
            flags.append(False)
        else:
            flags.append(inside)
    return flags


def read_allowlist(root: Path):
    f = root / ".deps-ok"
    files, skills = set(), set()
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line.startswith("skill:"):
                skills.add(line[6:].strip())
            elif line:
                files.add(line.replace("\\", "/"))
    return files, skills


def mention_pattern(name):
    n = re.escape(name)
    # 只認「明確當成技能在講」的寫法，避免 draw／speak 這種常見字把程式碼裡的 canvas.draw 算進來
    return re.compile(
        rf"`{n}`\s*(?:技能|skill|的)"            # `draw` 技能、`draw` 的封面功能
        rf"|(?:技能|skill)\s*`{n}`"              # 全域技能 `draw`
        rf"|(?<![\w.-]){n}\s*技能"               # draw 技能
        rf"|skills[\\/]+{n}(?![\w-])"           # skills/draw
        rf"|(?<![\w.-]){n}\s*skill\b", re.I)


def repo_path_rule(names):
    names = sorted(names, key=len, reverse=True)
    if not names:
        return None
    return re.compile(r"(?:\.\.[\\/]+|agents[\\/]+)(" + "|".join(map(re.escape, names))
                      + r")(?=[\\/'\"`\s)]|$)")


def readme_text(root: Path, tracked):
    """安裝網址要寫在使用者第一眼會看的地方：根目錄 README.md；沒有的話退而求其次收全部 README。"""
    top = root / "README.md"
    if top.is_file():
        return top.read_text(encoding="utf-8", errors="replace")
    return "\n".join(p.read_text(encoding="utf-8", errors="replace")
                     for p, rel in repo_files(root, tracked) if p.name.lower() == "readme.md")


def scan_repo(root: Path, siblings, registry):
    """回傳 (findings, stats)。findings 是 (相對路徑, 行號, 類別, 說明)。"""
    findings = []
    tracked = tracked_files(root)
    allow_files, allow_skills = read_allowlist(root)
    copies = shared_copies(root)
    stats = {"files": 0, "inline": 0, "skills": 0, "copies": 0, "maint": 0}
    used = {}                                   # 技能名 → 第一次出現的 (rel, lineno)

    others = {s for s in siblings if s != root.name}
    path_rule = repo_path_rule(others - MAINTAINER_REPOS)
    maint_rule = repo_path_rule(others & MAINTAINER_REPOS)
    external = {} if root.name in MAINTAINER_REPOS else {
        n: r for n, r in registry.items() if root.name not in r and not r <= MAINTAINER_REPOS}
    patterns = {n: mention_pattern(n) for n in external}

    for path, rel in repo_files(root, tracked):
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if rel.as_posix() in allow_files:
            stats["files"] += 1
            continue
        if rel.as_posix() in copies:
            stats["copies"] += 1
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        multi_dir = bool(OTHER_AGENT_DIRS.search(text))
        is_code = code_line_flags(path, lines)
        for i, line in enumerate(lines, 1):
            silent = bool(INLINE_OK.search(line))
            hits = []
            if maint_rule and maint_rule.search(line):
                stats["maint"] += 1
            m = path_rule.search(line) if path_rule else None
            if m:
                hits.append(("用路徑指到別的 repo", m.group(1)))
            m = HOME_CLAUDE.search(line) if is_code[i - 1] else None
            if m and not multi_dir:
                hits.append(("只在 ~/.claude 找全域技能", f"{m.group(2)}（其他三家 Agent 裝了也找不到）"))
            for kind, detail in hits:
                if silent:
                    stats["inline"] += 1
                else:
                    findings.append((rel, i, kind, detail))
            if silent:
                continue
            for name, pat in patterns.items():
                if name not in used and pat.search(line):
                    used[name] = (rel, i)

    readme = readme_text(root, tracked)
    for name, (rel, lineno) in sorted(used.items()):
        if name in allow_skills:
            stats["skills"] += 1
            continue
        owners = sorted(registry[name])
        where = f"`{name}`（{'／'.join(owners)}）"
        linked = [o for o in owners if GITHUB + o in readme]
        if not linked:
            findings.append((rel, lineno, "用到別的 repo 的技能，README 沒附安裝網址", where))
        elif not BASE_REPOS.intersection(owners):
            near = [ln for ln in readme.splitlines() if any(GITHUB + o in ln for o in linked)]
            if not any(OPTIONAL.search(ln) for ln in near):
                findings.append((rel, lineno, "用到非基本 repo 的技能，README 沒標選用", where))
    return findings, stats


def main(argv):
    parent = Path(__file__).resolve().parent.parent.parent
    everyone = sorted(p for p in parent.iterdir() if p.is_dir() and (p / ".git").exists())
    targets = [Path(a).resolve() for a in argv] if argv else everyone
    registry = build_registry(everyone)
    siblings = {p.name for p in everyone}

    total, by_kind, clean = 0, {}, []
    sums = {"files": 0, "inline": 0, "skills": 0, "copies": 0, "maint": 0}
    for root in targets:
        if not root.is_dir():
            print(f"⚠️ 找不到：{root}")
            continue
        findings, stats = scan_repo(root, siblings, registry)
        for k in sums:
            sums[k] += stats[k]
        if not findings:
            clean.append(root.name)
            continue
        print(f"\n=== {root.name} ===")
        for rel, lineno, kind, detail in findings:
            print(f"  {rel}:{lineno}  {kind}：{detail}")
            by_kind[kind] = by_kind.get(kind, 0) + 1
        total += len(findings)

    print("\n" + "=" * 60)
    print(f"掃描 {len(targets)} 個專案（全域技能 {len(registry)} 個），命中 {total} 處")
    for kind, count in sorted(by_kind.items(), key=lambda kv: -kv[1]):
        print(f"  {count:4}  {kind}")
    # 各種豁免的單位不同，混成一個數字就看不出被蓋掉的是什麼，分開報
    if sums["files"]:
        print(f"\n🔇 整檔豁免 {sums['files']} 個檔案（.deps-ok）")
    if sums["skills"]:
        print(f"🔇 技能豁免 {sums['skills']} 個（.deps-ok 的 skill:）")
    if sums["inline"]:
        print(f"🔇 行內豁免 {sums['inline']} 處（deps-ok 註解）")
    if sums["copies"]:
        print(f"🔇 略過 {sums['copies']} 個 media-toolkit 同步副本（要改就改正本）")
    if sums["maint"]:
        print(f"🔇 略過 {sums['maint']} 處指向維護用 repo 的路徑（{'、'.join(sorted(MAINTAINER_REPOS))}）")
    if clean:
        print(f"\n✅ 乾淨（{len(clean)}）：{'、'.join(clean)}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
