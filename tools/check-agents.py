#!/usr/bin/env python3
"""藍圖檢查器：`AGENTS.md` 有沒有太長、指到的規則檔在不在、`docs/rules/` 有沒有沒人指到的檔。

用法：
    python tools/check-agents.py                # 掃本 repo 的所有同層專案
    python tools/check-agents.py <路徑> [路徑…]  # 只掃指定的專案

搬到 `docs/rules/` 的規則不會自動載入，全靠 `AGENTS.md` 的〈動手前先讀〉指過去。
指錯或漏列時不會報錯，那些規則就這樣靜靜失效，所以要用程式查。

違規（影響結束代碼）：
  C1  `AGENTS.md` 指到的 `docs/….md` 不存在，或還沒進版控（別人下載後會找不到）
  C2  `docs/rules/` 有檔案沒列進 `AGENTS.md`。`AGENTS.md` 指到 `docs/rules/README.md`（或 `docs/rules/`）、
      而那份 README 有列出該檔時也算有列
警告（不影響結束代碼）：
  C3  `AGENTS.md` 超過 120 行或 5,000 字（字元數）。門檻與收工技能的提醒相同，要改就兩邊一起改

只認反引號或 Markdown 連結裡、以 `docs/` 開頭而且 `.md` 結尾的路徑；含 `<主題>`、`*` 這類佔位符的略過。
只看專案根目錄的 `AGENTS.md`，沒有的專案跳過並印出來。

跟其他檢查器一樣：只掃 git 追蹤中的檔案、不會遇到第一個命中就停、豁免要看得見。
豁免：repo 根目錄的 `.agents-ok`，一行一個檔案路徑（C1、C2 寫 `docs/…` 那個路徑，C3 寫 `AGENTS.md`），
`#` 後面寫理由（沒寫理由本身算違規）。
只用標準函式庫。
"""

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAX_LINES = 120
MAX_CHARS = 5000
RULES = "docs/rules/"
INDEX = RULES + "README.md"
CODE_SPAN = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"\]\(([^)\n]+)\)")
PLACEHOLDER = re.compile(r"[<>*{}…]")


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


def refs(text):
    """文件裡提到的路徑（反引號與連結），去掉 `./` 與 `#錨點`，略過佔位符。"""
    found = CODE_SPAN.findall(text) + [unquote(x) for x in LINK.findall(text)]
    out = set()
    for ref in found:
        ref = ref.strip().split("#", 1)[0].removeprefix("./")
        if ref and not PLACEHOLDER.search(ref):
            out.add(ref)
    return out


def read_allowlist(root: Path):
    """路徑 → 理由；理由空白的一併回傳，讓呼叫端報出來。"""
    f = root / ".agents-ok"
    allow = {}
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            path, _, reason = line.partition("#")
            if path.strip():
                allow[path.strip()] = reason.strip()
    return allow


def scan_repo(root: Path):
    """回傳 (errors, warnings, exempted)，每筆是 (代號, 路徑, 說明)；沒有 AGENTS.md 或不是 repo 回傳 None。"""
    tracked = tracked_files(root)
    if tracked is None or "AGENTS.md" not in tracked or not (root / "AGENTS.md").is_file():
        return None
    text = (root / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    allow = read_allowlist(root)
    errs, warns = [], []
    exempted = 0

    def add(bucket, code, path, msg):
        nonlocal exempted
        if allow.get(path):
            exempted += 1
        else:
            bucket.append((code, path, msg))

    for path, reason in allow.items():
        if not reason:
            errs.append(("豁免", ".agents-ok", f"`{path}` 沒附理由（每行 `# 理由` 必填）"))

    listed = refs(text)
    for ref in sorted(r for r in listed if r.startswith("docs/") and r.endswith(".md")):
        if ref in tracked:
            continue
        if (root / ref).is_file():
            add(errs, "C1", ref, "AGENTS.md 指到它，但還沒進版控（先 git add）")
        else:
            add(errs, "C1", ref, "AGENTS.md 指到它，但檔案不存在")

    if INDEX in tracked and (root / INDEX).is_file() and listed & {INDEX, RULES, RULES.rstrip("/")}:
        listed.add(INDEX)
        for ref in refs((root / INDEX).read_text(encoding="utf-8", errors="replace")):
            listed.add(ref if ref.startswith("docs/") else RULES + ref)
    for path in sorted(p for p in tracked if p.startswith(RULES) and p.endswith(".md")):
        if path not in listed:
            add(errs, "C2", path, "沒列進 AGENTS.md 的〈動手前先讀〉，不會有 Agent 去讀")

    lines, chars = len(text.splitlines()), len(text)
    if lines > MAX_LINES or chars > MAX_CHARS:
        add(warns, "C3", "AGENTS.md", f"{lines} 行、{chars:,} 字（提醒線 {MAX_LINES} 行或 {MAX_CHARS:,} 字）")
    return errs, warns, exempted


def main(argv):
    parent = Path(__file__).resolve().parent.parent.parent
    targets = ([Path(a).resolve() for a in argv] if argv else
               sorted(p for p in parent.iterdir() if p.is_dir() and (p / ".git").exists()))
    n_err = n_warn = n_ok = 0
    by_code, clean, skipped = {}, [], []
    for root in targets:
        if not root.is_dir():
            print(f"⚠️ 找不到：{root}")
            continue
        result = scan_repo(root)
        if result is None:
            skipped.append(root.name)
            continue
        errs, warns, ex = result
        n_ok += ex
        if not errs and not warns:
            clean.append(root.name)
            continue
        print(f"\n=== {root.name} ===")
        for mark, bucket in (("❌", errs), ("⚠️", warns)):
            for code, path, msg in bucket:
                print(f"  {mark} {code}  {path}  {msg}")
                by_code[code] = by_code.get(code, 0) + 1
        n_err += len(errs)
        n_warn += len(warns)

    print("\n" + "=" * 60)
    print(f"掃描 {len(targets)} 個專案，違規 {n_err} 處、警告 {n_warn} 處")
    for code, count in sorted(by_code.items()):
        print(f"  {count:4}  {code}")
    if n_ok:
        print(f"🔇 豁免 {n_ok} 處（.agents-ok）")
    if skipped:
        print(f"⏭️ 沒有進版控的 AGENTS.md，跳過（{len(skipped)}）：{'、'.join(skipped)}")
    if clean:
        print(f"\n✅ 乾淨（{len(clean)}）：{'、'.join(clean)}")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
