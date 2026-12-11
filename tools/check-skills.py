#!/usr/bin/env python3
"""技能放置檢查器：全域技能放 `skills/`，專案級技能正本放 `.agents/skills/`、Claude Code 入口放 `.claude/skills/`。

用法：
    python tools/check-skills.py                # 掃本 repo 的所有同層專案
    python tools/check-skills.py <路徑> [路徑…]  # 只掃指定的專案（全域名單與重名檢查仍看全部）

「全域」怎麼判定：讀同層共用資料夾的 `.skill-install/*.json`（skill-sync 維護的跨電腦安裝清單），
所有電腦、所有 Agent 裝過的技能名取聯集。清單不存在時，靠清單的檢查（A3、B8）跳過並印出來。

違規（影響結束代碼）：
  A1  技能不在 `skills/<資料夾>/`、`.agents/skills/<資料夾>/`、`.claude/skills/<資料夾>/` 任何一處
  A2  同一個全域技能名，正本不只一份（跨 repo 也算）
  A5  全域技能另在 `.claude/skills/` 放入口檔（裝到全域後到處都能觸發，入口多餘，還會讓 skill-sync 撞名）
  B1  `.agents/skills/X/` 沒有對應的 `.claude/skills/X/` 入口
  B2  `.claude/skills/X/` 沒有對應的 `.agents/skills/X/` 正本
  B3  入口檔 frontmatter 除了 name、description 還有別的欄位
  B4  入口檔與正本的 name 或 description 不同（解析後比值，空白差異不算）
  B5  入口檔內文沒指向 `.agents/skills/<資料夾>/SKILL.md`
  B6  入口檔內文超過 10 個非空行（疑似整份複製正本）
  B7  `.claude/skills/X/` 裡除了 SKILL.md 還有別的檔案
  B8  專案級技能的名字出現在全域安裝清單（被同步到全域了），或與別的 repo 的全域技能撞名
警告（不影響結束代碼）：
  A3  放在 `skills/` 卻沒有任何一台電腦裝過（還沒同步，或其實該是專案級）
  A4  `skills/` 底下的資料夾名與 frontmatter name 不同（skill-sync 支援改名安裝，只提醒）

跟 check-platform.py、check-deps.py 一樣：只掃 git 追蹤中的檔案、不會遇到第一個命中就停、豁免要看得見。
豁免：repo 根目錄的 `.skills-ok`，一行一個技能名，`#` 後面寫理由（沒寫理由本身算違規）。
只用標準函式庫（frontmatter 自己解析），換到沒裝 PyYAML 的電腦也能跑。
"""

import json
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "site-packages", "__pycache__",
             "dist", "build", "generated", "output", "outputs", "tmp", "scratch",
             ".skill-install", ".netlify", "待刪除"}
ENTRY_MAX_LINES = 10
ENTRY_KEYS = {"name", "description"}


def tracked_files(root: Path):
    """git 追蹤中的檔案（posix 相對路徑）；不是 repo 或 git 不可用時回傳 None。"""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                             capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return {q for q in out.stdout.decode("utf-8", errors="replace").split("\0") if q}


def parse_skill(path: Path):
    """回傳 (frontmatter dict, 內文)。只處理 SKILL.md 會用到的寫法：單行值、引號、`>`／`|` 區塊。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, text
    meta, key = {}, None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m and not line[:1].isspace():
            key, val = m.group(1), m.group(2).strip()
            if val in {">", "|", ">-", "|-", ">+", "|+"}:
                val = ""
            elif len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
                val = val[1:-1]
            meta[key] = val
        elif key and line.strip():
            meta[key] = (meta[key] + " " + line.strip()).strip()
    return meta, "\n".join(lines[end + 1:])


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def installed_names(parent: Path):
    """所有電腦、所有 Agent 裝過的技能名聯集；清單資料夾不存在回傳 None。"""
    d = parent / ".skill-install"
    if not d.is_dir():
        return None
    names = set()
    for f in sorted(d.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            print(f"⚠️ 安裝清單讀不了：{f.name}")
            continue
        for tool in (data.get("tools") or {}).values():
            if isinstance(tool, dict):
                names.update(tool.get("skills") or [])
    return names


def read_allowlist(root: Path):
    """技能名 → 理由；理由空白的一併回傳，讓呼叫端報出來。"""
    f = root / ".skills-ok"
    allow = {}
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            name, _, reason = line.partition("#")
            if name.strip():
                allow[name.strip()] = reason.strip()
    return allow


def collect(root: Path):
    """把 repo 裡的 SKILL.md 依位置分類。回傳 dict：global／project／entry／stray／entry_extra。"""
    tracked = tracked_files(root)
    out = {"global": {}, "project": {}, "entry": {}, "stray": [], "entry_extra": {}}
    if tracked is None:
        return out
    for rel in sorted(tracked):
        parts = tuple(rel.split("/"))
        if SKIP_DIRS.intersection(parts):
            continue
        # .claude/skills/X/ 裡的非 SKILL.md 檔案（B7）
        if len(parts) >= 4 and parts[:2] == (".claude", "skills") and parts[-1] != "SKILL.md":
            out["entry_extra"].setdefault(parts[2], []).append(rel)
            continue
        if parts[-1] != "SKILL.md" or len(parts) == 1:   # 根目錄的 SKILL.md 是整包標記，不是技能
            continue
        if len(parts) == 3 and parts[0] == "skills":
            out["global"][parts[1]] = rel
        elif len(parts) == 4 and parts[:2] == (".agents", "skills"):
            out["project"][parts[2]] = rel
        elif len(parts) == 4 and parts[:2] == (".claude", "skills"):
            out["entry"][parts[2]] = rel
        elif any(rel.startswith(p) for p in ("skills/", ".agents/skills/", ".claude/skills/")):
            continue   # 技能資料夾裡更深層的 SKILL.md（子技能、範本），歸它的上層技能管
        else:
            out["stray"].append(rel)
    return out


def scan_repo(root: Path, info, installed, global_owners):
    """回傳 (errors, warnings, exempted)。每筆是 (代號, 相對路徑, 說明)。"""
    errs, warns = [], []
    allow = read_allowlist(root)
    exempted = 0

    def name_of(rel):
        return parse_skill(root / rel)[0].get("name") or Path(rel).parent.name

    def add(bucket, code, rel, msg, name):
        nonlocal exempted
        if name in allow and allow[name]:
            exempted += 1
        else:
            bucket.append((code, rel, msg))

    for name, reason in allow.items():
        if not reason:
            errs.append(("豁免", ".skills-ok", f"`{name}` 沒附理由（每行 `# 理由` 必填）"))

    for rel in info["stray"]:
        add(errs, "A1", rel, "技能不在 skills/、.agents/skills/、.claude/skills/ 任何一處", name_of(rel))

    for folder, rel in info["global"].items():
        meta, _ = parse_skill(root / rel)
        name = meta.get("name", "")
        if not name:
            add(errs, "A1", rel, "frontmatter 沒有 name", folder)
            continue
        if len(global_owners.get(name, ())) > 1:
            add(errs, "A2", rel, f"`{name}` 的正本不只一份：{'、'.join(sorted(global_owners[name]))}", name)
        if installed is not None and name not in installed:
            add(warns, "A3", rel, f"`{name}` 放在 skills/，但沒有任何一台電腦裝過", name)
        if folder != name:
            add(warns, "A4", rel, f"資料夾 `{folder}` ≠ name `{name}`", name)

    global_names = {parse_skill(root / r)[0].get("name") for r in info["global"].values()}

    for folder, rel in info["entry"].items():
        meta, body = parse_skill(root / rel)
        name = meta.get("name") or folder
        if name in global_names or (folder not in info["project"] and name in global_owners):
            add(errs, "A5", rel, f"`{name}` 是全域技能，不要另放 Claude 入口", name)
            continue
        canon = info["project"].get(folder)
        if not canon:
            add(errs, "B2", rel, f"找不到正本 .agents/skills/{folder}/SKILL.md", name)
            continue
        extra = sorted(set(meta) - ENTRY_KEYS)
        if extra:
            add(errs, "B3", rel, f"frontmatter 多了 {'、'.join(extra)}（入口只放 name、description）", name)
        cmeta, _ = parse_skill(root / canon)
        for key in ("name", "description"):
            if norm(meta.get(key)) != norm(cmeta.get(key)):
                add(errs, "B4", rel, f"{key} 與正本不同", name)
        if f".agents/skills/{folder}/SKILL.md" not in body:
            add(errs, "B5", rel, f"內文沒指向 .agents/skills/{folder}/SKILL.md", name)
        n = sum(1 for ln in body.splitlines() if ln.strip())
        if n > ENTRY_MAX_LINES:
            add(errs, "B6", rel, f"內文 {n} 個非空行（上限 {ENTRY_MAX_LINES}，疑似複製正本）", name)
        for x in info["entry_extra"].get(folder, []):
            add(errs, "B7", x, "入口資料夾只能有 SKILL.md", name)

    for folder, rel in info["project"].items():
        name = parse_skill(root / rel)[0].get("name") or folder
        if folder not in info["entry"]:
            add(errs, "B1", rel, f"沒有 Claude 入口 .claude/skills/{folder}/SKILL.md", name)

    # 只看正本；入口檔撞名在上面 A5 已經報過
    for folder, rel in info["project"].items():
        name = parse_skill(root / rel)[0].get("name") or folder
        if name in global_owners:
            add(errs, "B8", rel, f"專案級技能 `{name}` 與全域技能撞名（{'、'.join(sorted(global_owners[name]))}）", name)
        elif installed is not None and name in installed:
            add(errs, "B8", rel, f"專案級技能 `{name}` 出現在全域安裝清單", name)

    # 入口資料夾沒有 SKILL.md、只有雜檔
    for folder, files in info["entry_extra"].items():
        if folder not in info["entry"]:
            for x in files:
                add(errs, "B7", x, "入口資料夾沒有 SKILL.md，卻有別的檔案", folder)
    return errs, warns, exempted


def main(argv):
    parent = Path(__file__).resolve().parent.parent.parent
    everyone = sorted(p for p in parent.iterdir() if p.is_dir() and (p / ".git").exists())
    targets = [Path(a).resolve() for a in argv] if argv else everyone
    installed = installed_names(parent)

    infos = {p: collect(p) for p in everyone}
    global_owners = {}
    for p, info in infos.items():
        for rel in info["global"].values():
            name = parse_skill(p / rel)[0].get("name")
            if name:
                global_owners.setdefault(name, set()).add(p.name)

    n_err = n_warn = n_ok = 0
    by_code, clean = {}, []
    for root in targets:
        if not root.is_dir():
            print(f"⚠️ 找不到：{root}")
            continue
        info = infos.get(root) or collect(root)
        errs, warns, ex = scan_repo(root, info, installed, global_owners)
        n_ok += ex
        if not errs and not warns:
            clean.append(root.name)
            continue
        print(f"\n=== {root.name} ===")
        for code, rel, msg in errs:
            print(f"  ❌ {code}  {rel}  {msg}")
            by_code[code] = by_code.get(code, 0) + 1
        for code, rel, msg in warns:
            print(f"  ⚠️ {code}  {rel}  {msg}")
            by_code[code] = by_code.get(code, 0) + 1
        n_err += len(errs)
        n_warn += len(warns)

    print("\n" + "=" * 60)
    print(f"掃描 {len(targets)} 個專案（全域技能 {len(global_owners)} 個），違規 {n_err} 處、警告 {n_warn} 處")
    for code, count in sorted(by_code.items()):
        print(f"  {count:4}  {code}")
    if installed is None:
        print("\n⚠️ 找不到 .skill-install/ 安裝清單：A3、B8 沒有檢查")
    else:
        print(f"\n全域安裝清單：{len(installed)} 個技能名（所有電腦聯集）")
    if n_ok:
        print(f"🔇 豁免 {n_ok} 處（.skills-ok）")
    if clean:
        print(f"\n✅ 乾淨（{len(clean)}）：{'、'.join(clean)}")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
