#!/usr/bin/env python3
"""雲端硬碟回溯檢查器：找出被 Google 雲端硬碟同步「倒回舊版」或擠成 ` (1)` 的檔案。

用法：
    python tools/check-drive-revert.py                  # 掃本 repo 的所有同層專案
    python tools/check-drive-revert.py <路徑> [路徑…]    # 只掃指定的專案
    選項：
      --offline        不連 GitHub（跳過 G2／G3）
      --history N      另外檢查最近 N 天「已提交的 ABA 回溯」（C1，預設不檢查，雜訊較多）
      --vault <路徑>   Obsidian vault；不給就找同層共用資料夾旁的 `2ndbrain/`，找不到跳過 H1

雲端硬碟的回溯有五種長相，本工具各有對應：
  1. 新版被擠成 `X (1).md`，`X.md` 變舊版或消失                       → D1
  2. 檔名不變，內容被倒回某次 commit 之前（常混著幾行新改動）           → R1、R2、R3
  3. `.git` 跟著一起倒回，`git status` 看起來很乾淨                     → G1、G2
  4. `.git/objects/` 的東西被擠成 `9d (1)/`，git 找不到物件、歷史讀不完整  → G4
  5. `.git/config` 不見或被倒回舊版，遠端設定跟著掉、push 不出去        → G5
另外兩項是 git 管不到的地方，只能間接判斷，所以只當警告：
  handoff.md（已 gitignore）比 Obsidian 筆記舊                         → H1
  某次 commit 把檔案改回更早某版的內容（回溯被不知情地提交）            → C1

違規（影響結束代碼）：
  D1  檔名帶 ` (n)` 的檔案（含 `output/` 等未追蹤處），並說明它跟正常檔名版本、git HEAD 的關係
  R1  未提交的修改，內容等於這個檔案在 git 歷史裡的某個舊版
  R2  未提交的修改，少了最近某個 commit 新增的大部分行（舊版混新改動的回溯）
  G1  reflog 最後一筆與 HEAD 不同（`.git` 被倒回）
  G2  本機分支落後或分岔於 GitHub
  G4  `.git/objects/` 有 ` (n)` 副本，而且 git 需要的物件在原位找不到
      （只有出現可疑副本時才跑 git fsck）
  G5  `.git/config` 不見了，或目前分支沒有對應的遠端分支而 `config (n)` 副本裡有
  E0  `.revert-ok` 的豁免沒寫理由
警告（不影響結束代碼）：
  R3  git 追蹤中的檔案從工作區消失
  G3  本機領先 GitHub（還沒推）
  G6  `.git` 裡其他的 ` (n)` 副本：目前沒造成損壞，但要清掉
  H1  handoff.md 內文最新日期比 Obsidian 專案筆記舊（批次改筆記也會觸發，看過再判斷）
  C1  （--history）commit 把檔案改回更早的版本

豁免：repo 根目錄的 `.revert-ok`，一行一個路徑前綴（相對 repo、用 `/`），`#` 後面寫理由。
修法提示：被回溯的追蹤檔 `git checkout HEAD -- <檔>`（先確認沒有要留的新改動）；
          G4 把物件從副本複製回原位再重跑一次（補回一個，才看得到它底下還缺什麼）；
          G5 先比對兩份 config，再把對的那份複製成 `.git/config`；
          G6 照訊息刪除或改回原名，動手前先備份到雲端硬碟外；
          只剩 ` (n)` 的未追蹤檔改回原名；與正常檔名版本 hash 相同的直接刪。
只用標準函式庫。這支只讀不寫，不會動任何檔案。
"""

import datetime
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "site-packages", "__pycache__"}
# 雲端硬碟衝突檔的命名一律是「空白＋(數字)」放在副檔名前
DUP_RE = re.compile(r" \((\d{1,2})\)(?=\.[^.]*$|$)")
DATE_RE = re.compile(r"20\d\d-\d\d-\d\d")


def git(repo, *args, raw=False, timeout=120):
    try:
        r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *args],
                           capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None if raw else ""
    if raw:
        return r
    return r.stdout.decode("utf-8", errors="replace").strip()


def sha256(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_exempt(root: Path):
    """回傳 (前綴清單, 沒寫理由的行)。"""
    f = root / ".revert-ok"
    if not f.is_file():
        return [], []
    prefixes, bad = [], []
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        path, _, reason = line.partition("#")
        path = path.strip().strip("/")
        if not reason.strip():
            bad.append(path)
        prefixes.append(path)
    return prefixes, bad


def exempted(rel, prefixes):
    return any(rel == p or rel.startswith(p + "/") for p in prefixes)


def history(repo, rel):
    """該路徑歷來每個版本，新到舊：[(短碼, 日期, blob)]。"""
    out = git(repo, "log", "--format=@%h %ad", "--date=format:%Y-%m-%d %H:%M",
              "--raw", "--no-abbrev", "--no-renames", "--", rel)
    res, cur = [], None
    for line in out.splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line.startswith(":") and cur:
            new = line.split("\t")[0].split()[3]
            if set(new) != {"0"}:
                h, d = cur.split(" ", 1)
                res.append((h[:7], d, new))
    return res


def blob_of(repo, rel, file: Path):
    """依該路徑的 git 過濾規則（換行等）算出工作檔的 blob id。"""
    return git(repo, "hash-object", "--path", rel, "--", str(file))


def describe_blob(repo, rel, blob, hist):
    """這個 blob 在歷史裡是第幾版。"""
    if not hist:
        return "（路徑沒有 git 歷史）"
    for i, (h, d, b) in enumerate(hist):
        if b == blob:
            return "＝HEAD" if i == 0 else f"＝{h}（{d}）的舊版，落後 HEAD {i} 版"
    return "不在 git 歷史裡"


def diff_lines(repo, *args):
    """回傳 (+行集合, -行集合)，忽略換行差異與太短的行。"""
    out = git(repo, "diff", "--ignore-cr-at-eol", "-U0", *args) if args[0] != "show" else \
        git(repo, "show", "--format=", "--ignore-cr-at-eol", "-U0", *args[1:])
    add, rem = set(), set()
    for line in out.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith("+") and len(line[1:].strip()) > 3:
            add.add(line[1:].strip())
        elif line.startswith("-") and len(line[1:].strip()) > 3:
            rem.add(line[1:].strip())
    return add, rem


# ---------- D1：帶 (n) 的檔案 ----------

def check_dups(root, tracked, prefixes, errs):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not DUP_RE.search(name):
                continue
            dup = Path(dirpath) / name
            rel = dup.relative_to(root).as_posix()
            if exempted(rel, prefixes):
                continue
            base = dup.with_name(DUP_RE.sub("", name))
            brel = base.relative_to(root).as_posix()
            if brel in tracked:
                hist = history(root, brel)
                d = describe_blob(root, brel, blob_of(root, brel, dup), hist)
                if base.exists():
                    b = describe_blob(root, brel, blob_of(root, brel, base), hist)
                    msg = f"追蹤檔的衝突副本：(n) 版 {d}、正常檔名版 {b}"
                else:
                    msg = f"追蹤檔 `{base.name}` 不見了，只剩 (n) 版（{d}）"
                errs.append(("D1", rel, msg + " → 以 HEAD 為準：git checkout HEAD -- 原檔，再刪 (n)"))
            elif base.exists():
                if sha256(dup) == sha256(base):
                    errs.append(("D1", rel, "與正常檔名版本 hash 相同 → 可直接刪"))
                else:
                    t1 = datetime.datetime.fromtimestamp(dup.stat().st_mtime)
                    t2 = datetime.datetime.fromtimestamp(base.stat().st_mtime)
                    errs.append(("D1", rel, f"與正常檔名版本內容不同（(n) {t1:%m-%d %H:%M}、"
                                            f"原檔 {t2:%m-%d %H:%M}）→ 人工判斷，或寫進 .revert-ok"))
            else:
                errs.append(("D1", rel, "正常檔名的版本不存在，(n) 是唯一一份 → 改回原名"))


# ---------- R1／R2／R3：未提交的修改是不是舊版 ----------

def check_worktree(root, prefixes, errs, warns):
    out = git(root, "status", "--porcelain", "-z", "--untracked-files=no", raw=True)
    if out is None or out.returncode != 0:
        return
    entries = [e for e in out.stdout.decode("utf-8", errors="replace").split("\0") if e]
    for e in entries:
        code, rel = e[:2], e[3:]
        if exempted(rel, prefixes) or code[0] == "R":
            continue
        if "D" in code:
            warns.append(("R3", rel, "追蹤中的檔案從工作區消失（若旁邊有 ` (n)` 版，見 D1）"))
            continue
        if "M" not in code:
            continue
        if git(root, "diff", "--ignore-cr-at-eol", "--quiet", "HEAD", "--", rel, raw=True).returncode == 0:
            continue  # 只有換行差異
        hist = history(root, rel)
        wt = blob_of(root, rel, root / rel)
        hit = next((i for i, (_, _, b) in enumerate(hist) if b == wt), None)
        if hit:
            h, d, _ = hist[hit]
            errs.append(("R1", rel, f"內容＝{h}（{d}）的舊版，落後 HEAD {hit} 版 → git checkout HEAD -- {rel}"))
            continue
        # R2：工作區少掉的行，是不是最近某個 commit 才加的
        _, missing = diff_lines(root, "HEAD", "--", rel)
        if len(missing) < 2:
            continue
        for h, d, _ in hist[:5]:
            added, _ = diff_lines(root, "show", h, "--", rel)
            if len(added) < 2:
                continue
            undone = added & missing
            if len(undone) >= 0.8 * len(missing) or len(undone) >= 0.8 * len(added):
                subj = git(root, "log", "-1", "--format=%s", h)[:40]
                errs.append(("R2", rel, f"工作區少了 {h}（{d}「{subj}」）新增的 {len(undone)}/{len(added)} 行"
                                        f" → 舊版混新改動：先還原 HEAD，再把真正的新改動補回去"))
                break


# ---------- G1／G2／G3：.git 本身 ----------

def check_git_dir(root, offline, errs, warns):
    head = git(root, "rev-parse", "HEAD")
    if not head:
        return
    log = root / ".git" / "logs" / "HEAD"
    if log.is_file():
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        if lines:
            tip = lines[-1].split(" ")[1]
            if tip != head:
                errs.append(("G1", ".git", f"reflog 最後一筆是 {tip[:7]}，HEAD 卻是 {head[:7]} → .git 可能被倒回"))
    if offline:
        return
    branch = git(root, "symbolic-ref", "--short", "HEAD")
    if not branch or not git(root, "remote"):
        return
    r = git(root, "ls-remote", "origin", f"refs/heads/{branch}", raw=True, timeout=30)
    if r is None or r.returncode != 0:
        warns.append(("G3", ".git", "連不到 GitHub，沒比對遠端"))
        return
    remote = r.stdout.decode().split("\t")[0].strip()
    if not remote or remote == head:
        return
    known = git(root, "cat-file", "-e", remote + "^{commit}", raw=True).returncode == 0
    if known and git(root, "merge-base", "--is-ancestor", remote, head, raw=True).returncode == 0:
        n = git(root, "rev-list", "--count", f"{remote}..{head}")
        warns.append(("G3", ".git", f"本機領先 GitHub {n} 個 commit（還沒推）"))
    elif known and git(root, "merge-base", "--is-ancestor", head, remote, raw=True).returncode == 0:
        n = git(root, "rev-list", "--count", f"{head}..{remote}")
        errs.append(("G2", ".git", f"本機落後 GitHub {n} 個 commit（{head[:7]} → {remote[:7]}）"
                                   "：.git 被倒回，或另一台推了還沒同步過來"))
    else:
        errs.append(("G2", ".git", f"本機 {head[:7]} 與 GitHub {remote[:7]} 分岔或本機沒有遠端那個 commit → 先 git fetch 再看"))


# ---------- G4：.git/objects 被擠成 (n) 副本 ----------

def object_copies(objects: Path):
    """回傳 ({物件 id: 副本路徑}, [pack 副本路徑])，只收 ` (n)` 副本。"""
    loose, packs = {}, []
    for d in sorted(p for p in objects.iterdir() if p.is_dir()):
        prefix = DUP_RE.sub("", d.name)
        if prefix == "pack":
            packs += [f for f in sorted(d.iterdir()) if d.name != "pack" or DUP_RE.search(f.name)]
        elif re.fullmatch(r"[0-9a-f]{2}", prefix):
            for f in sorted(d.iterdir()):
                if d.name == prefix and not DUP_RE.search(f.name):
                    continue
                oid = prefix + DUP_RE.sub("", f.name)
                if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid):
                    loose.setdefault(oid, f)
    return loose, packs


def check_objects(root, errs, warns):
    objects = root / ".git" / "objects"
    if not objects.is_dir():
        return
    loose, packs = object_copies(objects)
    # 原位（或 pack 裡）已有同一個物件的副本無害；pack 副本看原檔在不在
    loose = {oid: f for oid, f in loose.items()
             if git(root, "cat-file", "-e", oid, raw=True).returncode != 0}
    packs = [f for f in packs if not (objects / "pack" / DUP_RE.sub("", f.name)).exists()]
    if not loose and not packs:
        return
    # 副本裡的物件可能早就沒人用，以 fsck 回報真的缺的為準
    r = git(root, "fsck", "--connectivity-only", "--no-dangling", "--no-progress", raw=True)
    if r is None:
        warns.append(("G4", ".git/objects", "有 ` (n)` 副本，但 git fsck 沒跑完，無法確認有沒有缺物件"))
        return
    missing = set()
    for line in (r.stdout + b"\n" + r.stderr).decode("utf-8", errors="replace").splitlines():
        if line.startswith("missing ") or "invalid sha1 pointer" in line:
            missing.update(re.findall(r"\b(?:[0-9a-f]{64}|[0-9a-f]{40})\b", line))
    for oid in sorted(missing):
        if oid in loose:
            errs.append(("G4", loose[oid].relative_to(root).as_posix(),
                         f"git 找不到物件 {oid[:7]}，只剩這份副本 → 複製回 .git/objects/{oid[:2]}/{oid[2:]}，再重跑一次"))
        else:
            hint = f"可能在 pack 副本裡（{packs[0].name}）" if packs else "本機沒有副本"
            errs.append(("G4", ".git/objects", f"git 找不到物件 {oid}，{hint} → 改回原名或從 GitHub 取回"))


# ---------- G5：.git/config 不見或被倒回 ----------

def check_config(root, errs):
    gitdir = root / ".git"
    if not gitdir.is_dir():
        return
    copies = sorted(f for f in gitdir.iterdir() if DUP_RE.sub("", f.name) == "config" and f.name != "config")
    if not (gitdir / "config").is_file():
        hint = f"只剩 {'、'.join(f.name for f in copies)} → 看過內容後複製回 config" if copies else \
            "也沒有 (n) 副本 → 重新設定 origin 與上游分支"
        errs.append(("G5", ".git/config", f"設定檔不見了，{hint}"))
        return
    branch = git(root, "symbolic-ref", "--short", "HEAD")
    key = f"branch.{branch}.merge"
    if not branch or git(root, "config", "--local", "--get", key):
        return
    for f in copies:
        if git(root, "config", "--file", str(f), "--get", key):
            errs.append(("G5", ".git/config", f"`{branch}` 沒有對應的遠端分支，{f.name} 裡卻有 → "
                                              "config 可能被倒回，比對後用副本還原"))
            return


# ---------- G6：.git 裡其他的 (n) 副本 ----------

def check_git_copies(root, errs, warns):
    """要在 G4、G5 之後跑：已經報過的不重複報。"""
    gitdir = root / ".git"
    if not gitdir.is_dir():
        return
    reported = [rel for code, rel, _ in errs if code == "G4"]
    config_bad = any(code == "G5" for code, _, _ in errs)
    found = []
    for dirpath, dirnames, filenames in os.walk(gitdir):
        found += [Path(dirpath) / n for n in dirnames + filenames if DUP_RE.search(n)]
        dirnames[:] = [d for d in dirnames if not DUP_RE.search(d)]
    for f in sorted(found):
        rel = f.relative_to(root).as_posix()
        base = f.with_name(DUP_RE.sub("", f.name))
        if any(r == rel or r.startswith(rel + "/") for r in reported) or (config_bad and base.name == "config"):
            continue
        files = [p for p in f.rglob("*") if p.is_file()] if f.is_dir() else [f]
        lost = differ = 0
        for p in files:
            orig = base / p.relative_to(f) if f.is_dir() else base
            oid = re.fullmatch(r"\.git/objects/([0-9a-f]{2})/([0-9a-f]{38}|[0-9a-f]{62})",
                               orig.relative_to(root).as_posix())
            if oid:  # 物件在 pack 裡也算有
                if git(root, "cat-file", "-e", oid[1] + oid[2], raw=True).returncode != 0:
                    lost += 1
            elif not orig.is_file():
                lost += 1
            elif sha256(orig) != sha256(p):
                differ += 1
        if differ:
            msg = "與原檔內容不同 → 比對後再決定留哪一份"
        elif lost:
            msg = "原檔不見了，這是唯一一份 → 改回原名" if not f.is_dir() else \
                f"裡面有 {lost} 個檔原位沒有 → 先搬回 {base.name}/ 再刪"
        else:
            msg = "內容原位都有 → 可直接刪"
        warns.append(("G6", rel, msg))


# ---------- H1：handoff.md 對照 Obsidian ----------

def max_date(text, today):
    ds = [d for d in DATE_RE.findall(text) if d <= today]
    return max(ds) if ds else None


def check_handoff(root, notes, today, warns):
    h = root / "handoff.md"
    note = notes.get(root.name)
    if not h.is_file() or not note:
        return
    hd = max_date(h.read_text(encoding="utf-8", errors="replace"), today)
    nd = max_date(note.read_text(encoding="utf-8", errors="replace"), today)
    if hd and nd and nd > hd and note.stat().st_mtime > h.stat().st_mtime:
        warns.append(("H1", "handoff.md", f"內文最新 {hd}，Obsidian 筆記內文最新 {nd} → "
                                          "若之後跑過收工卻沒反映在 handoff，可能被倒回（批次改筆記也會觸發）"))


# ---------- C1：已提交的 ABA 回溯 ----------

def check_committed(root, days, warns):
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    out = git(root, "log", "--reverse", "--format=@%h|%ad|%s", "--date=format:%Y-%m-%d %H:%M",
              "--raw", "--no-abbrev", "--no-renames")
    seen, cur = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            cur = line[1:].split("|", 2)
        elif line.startswith(":") and cur:
            meta, rel = line.split("\t", 1)
            new = meta.split()[3]
            hist = seen.setdefault(rel, [])
            if set(new) == {"0"}:
                continue
            if hist and new != hist[-1] and new in hist[:-1] and cur[1] >= since:
                back = len(hist) - 1 - max(i for i, b in enumerate(hist[:-1]) if b == new)
                warns.append(("C1", rel, f"{cur[0][:7]}（{cur[1]}「{cur[2][:30]}」）把檔案改回 {back} 版前的內容"))
            hist.append(new)


# ---------- 主程式 ----------

def find_notes(vault: Path):
    notes = {}
    if vault and vault.is_dir():
        for p in vault.rglob("專案工作流程.md"):
            if "98-archived" not in p.parts:
                notes.setdefault(p.parent.name, p)
    return notes


def main(argv):
    offline, hist_days, vault, paths = False, None, None, []
    it = iter(argv)
    for a in it:
        if a == "--offline":
            offline = True
        elif a == "--history":
            hist_days = int(next(it))
        elif a == "--vault":
            vault = Path(next(it))
        else:
            paths.append(a)

    parent = Path(__file__).resolve().parent.parent.parent
    everyone = sorted(p for p in parent.iterdir() if p.is_dir() and (p / ".git").exists())
    targets = [Path(a).resolve() for a in paths] if paths else everyone
    if vault is None:
        guess = parent.parent / "2ndbrain"
        vault = guess if guess.is_dir() else None
    notes = find_notes(vault)
    today = datetime.date.today().isoformat()

    n_err = n_warn = n_ex = 0
    by_code, clean = {}, []
    for root in targets:
        if not (root / ".git").exists():
            print(f"⚠️ 不是 git repo，略過：{root}")
            continue
        prefixes, bad = load_exempt(root)
        n_ex += len(prefixes)
        errs, warns = [], []
        for p in bad:
            errs.append(("E0", ".revert-ok", f"`{p}` 沒寫理由（# 後面）"))
        tracked = set(git(root, "ls-files", "-z").split("\0")) - {""}
        check_dups(root, tracked, prefixes, errs)
        check_worktree(root, prefixes, errs, warns)
        check_git_dir(root, offline, errs, warns)
        check_objects(root, errs, warns)
        check_config(root, errs)
        check_git_copies(root, errs, warns)
        check_handoff(root, notes, today, warns)
        if hist_days:
            check_committed(root, hist_days, warns)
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
    print(f"掃描 {len(targets)} 個專案，違規 {n_err} 處、警告 {n_warn} 處")
    for code, count in sorted(by_code.items()):
        print(f"  {count:4}  {code}")
    skipped = []
    if offline:
        skipped.append("G2／G3（--offline）")
    if not notes:
        skipped.append("H1（找不到 Obsidian vault，用 --vault 指定）")
    if hist_days is None:
        skipped.append("C1（要檢查加 --history 天數）")
    if skipped:
        print("\n沒檢查：" + "、".join(skipped))
    print("\n盲區：未追蹤檔（handoff.md 以外的 output/、.mcp.json 等）若只是內容被倒回、檔名沒變，查不出來；"
          ".git 缺物件但沒留下 ` (n)` 副本也查不出來（要另跑 git fsck）。")
    if n_ex:
        print(f"🔇 豁免 {n_ex} 條（.revert-ok）")
    if clean:
        print(f"\n✅ 乾淨（{len(clean)}）：{'、'.join(clean)}")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
