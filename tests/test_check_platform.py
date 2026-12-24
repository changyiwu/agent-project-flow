"""check-platform.py 的測試。本檔刻意寫了一堆被禁的寫法當測試資料，已列進 `.platform-ok`。"""

import unittest

import shutil

from _helpers import TOOLS, RepoCase, git, load, write

cp = load("check-platform")

BOM = b"\xef\xbb\xbf"


def hits(result, rel=None):
    """findings → [(相對路徑, 行號, 標籤)]，可只留某個檔。"""
    out = [(p.as_posix(), n, label) for p, n, label in result[0]]
    return [h for h in out if rel is None or h[0] == rel]


def labels(result, rel=None):
    return [label for _, _, label in hits(result, rel)]


class LineRules(RepoCase):
    def test_each_rule_hits_in_code_files(self):
        root = self.repo("p", {
            "a.py": 'A = "C:\\\\Users\\\\someone\\\\x"\n'          # 1 使用者路徑（跳脫成兩個反斜線）
                    'B = "D:/我的雲端硬碟/agents"\n'                # 2 雲端硬碟
                    'C = ".venv/bin/activate"\n'                    # 3 venv
                    'D = join(root, "Scripts/python.exe")\n',       # 4 直譯器子目錄
            "b.ps1": "$n = $env:COMPUTERNAME\n"                     # 1
                     "$d = $env:APPDATA\n"                          # 2
                     "$p = \"$HOME\\.claude\"\n",                   # 3 變數＋反斜線
        })
        r = cp.scan_repo(root)
        got = {(rel, n): label for rel, n, label in hits(r)}
        self.assertIn("使用者絕對路徑", got[("a.py", 1)])
        self.assertIn("雲端硬碟絕對路徑", got[("a.py", 2)])
        self.assertIn("venv 路徑", got[("a.py", 3)])
        self.assertIn("直譯器子目錄", got[("a.py", 4)])
        self.assertIn("COMPUTERNAME", got[("b.ps1", 1)])
        self.assertIn("Windows 專屬環境變數", got[("b.ps1", 2)])
        self.assertIn("反斜線組路徑", got[("b.ps1", 3)])
        self.assertEqual(len(got), 7)

    def test_clean_cross_platform_code_has_no_hits(self):
        root = self.repo("p", {
            "a.py": 'from pathlib import Path\np = Path.home() / ".claude" / "skills"\n',
            "b.ps1": "$p = Join-Path $HOME '.claude' 'skills'\n$n = [Environment]::MachineName\n",
        })
        self.assertEqual(hits(cp.scan_repo(root)), [])

    def test_variable_backslash_reported_once_per_line(self):
        # `$變數\檔名` 同時符合一般規則與 PowerShell 專屬規則，只該報一次
        root = self.repo("p", {"a.ps1": "$f = \"$src\\tools\\run.ps1\"\n"})
        self.assertEqual(len(hits(cp.scan_repo(root))), 1)


class MarkdownContext(RepoCase):
    def test_prose_is_ignored_fences_are_checked(self):
        root = self.repo("p", {"a.md":
            "不要寫 `C:\\Users\\someone\\x` 這種路徑。\n"           # 散文：不檢查
            "\n```python\n"
            "p = 'C:\\Users\\someone\\x'\n"                         # 第 4 行：圍籬內
            "```\n"})
        self.assertEqual([(n, "使用者絕對路徑" in label) for _, n, label in hits(cp.scan_repo(root))],
                         [(4, True)])

    def test_literal_backslash_only_counts_in_powershell(self):
        line = "$t = Join-Path $src 'skills\\foo'\n"
        root = self.repo("p", {
            "ps.md": "```powershell\n" + line + "```\n",
            "py.md": "```python\n" + line + "```\n",
            "none.md": "```\n" + line + "```\n",
            "x.ps1": line,
            "x.py": "PAT = r'skills\\foo'\n",
        })
        r = cp.scan_repo(root)
        self.assertEqual(sorted(rel for rel, _, _ in hits(r)), ["ps.md", "x.ps1"])

    def test_powershell_regex_and_comment_lines_are_skipped(self):
        root = self.repo("p", {"a.ps1":
            "if ($x -match '\\d\\d') { }\n"                         # 正則運算子
            "$skip = '[\\\\/](\\.git|node_modules)[\\\\/]'\n"       # 字元類別：正則的指紋
            "# 見 configs\\profile.cmd\n"})                         # 整行註解
        self.assertEqual(hits(cp.scan_repo(root)), [])


class Muting(RepoCase):
    def test_inline_marker(self):
        root = self.repo("p", {"a.ps1": "$d = $env:APPDATA   # platform-ok: 外層有 if ($IsWindows)\n"})
        r = cp.scan_repo(root)
        self.assertEqual(hits(r), [])
        self.assertEqual(r[3], 1)

    def test_both_platforms_on_one_line(self):
        root = self.repo("p", {"a.py":
            'py = "Scripts/python.exe" if os.name == "nt" else "bin/python"\n'})
        r = cp.scan_repo(root)
        self.assertEqual(hits(r), [])
        self.assertEqual(r[3], 1)

    WIN_BLOCK = "**Windows（PowerShell）**\n\n```powershell\n& .venv\\Scripts\\python.exe x.py\n```\n"
    MAC_BLOCK = "**macOS**\n\n```bash\n.venv/bin/python x.py\n```\n"

    def test_paired_platform_blocks_are_muted(self):
        root = self.repo("p", {"a.md": "## 安裝\n\n" + self.WIN_BLOCK + "\n" + self.MAC_BLOCK})
        r = cp.scan_repo(root)
        self.assertEqual(hits(r), [])
        self.assertGreaterEqual(r[3], 2)

    def test_windows_block_without_mac_counterpart_is_reported(self):
        root = self.repo("p", {"a.md": "## 安裝\n\n" + self.WIN_BLOCK})
        self.assertTrue(hits(cp.scan_repo(root)))

    def test_pairing_does_not_cross_headings(self):
        root = self.repo("p", {"a.md": "## 安裝\n\n" + self.WIN_BLOCK + "\n## 別的事\n\n" + self.MAC_BLOCK})
        self.assertTrue(hits(cp.scan_repo(root), "a.md"))


class FilesAndExemptions(RepoCase):
    def test_bom_is_reported_unless_allowlisted(self):
        root = self.repo("p", {"a.ps1": BOM + b"Write-Host 'hi'\n", "b.ps1": BOM + b"Write-Host 'hi'\n",
                               ".platform-ok": "b.ps1   # 給 PowerShell 5.1 的教學腳本，要 BOM\n"})
        r = cp.scan_repo(root)
        self.assertEqual([(rel, n) for rel, n, _ in hits(r)], [("a.ps1", 1)])
        self.assertIn("BOM", labels(r)[0])
        self.assertEqual(r[2], 1)

    def test_allowlist_folder_prefix(self):
        bad = "$d = $env:APPDATA\n"
        root = self.repo("p", {"vendor/up/a.ps1": bad, "vendorx.ps1": bad,
                               ".platform-ok": "vendor/   # 整包上游\n"})
        r = cp.scan_repo(root)
        self.assertEqual([rel for rel, _, _ in hits(r)], ["vendorx.ps1"])
        self.assertEqual(r[2], 1)

    def test_untracked_files_are_skipped_and_counted(self):
        root = self.repo("p", {"ok.py": "x = 1\n"})
        write(root, {"new.ps1": "$d = $env:APPDATA\n"})
        r = cp.scan_repo(root)
        self.assertEqual(hits(r), [])
        self.assertEqual(r[4], 1)
        git(root, "add", "-A")
        self.assertEqual(len(hits(cp.scan_repo(root))), 1)

    def test_skipped_folders_names_and_suffixes(self):
        bad = 'A = "C:/Users/someone/x"\n'
        root = self.repo("p", {"scratch/a.py": bad, "node_modules/m/a.js": bad,
                               "package-lock.json": bad, "run.bat": bad, "pic.svg": bad})
        git(root, "add", "-A", "-f")
        self.assertEqual(hits(cp.scan_repo(root)), [])

    def test_missing_gitattributes_is_a_note_not_a_hit(self):
        root = self.repo("p", {"a.py": "x = 1\n"})
        r = cp.scan_repo(root)
        self.assertEqual(hits(r), [])
        self.assertEqual(len(r[1]), 1)
        write(root, {".gitattributes": "* text=auto eol=lf\n"})
        self.assertEqual(cp.scan_repo(root)[1], [])


class Main(RepoCase):
    def test_exit_code_and_summary(self):
        dirty = self.repo("dirty", {"a.ps1": "$d = $env:APPDATA\n", ".gitattributes": "* text=auto\n"})
        clean = self.repo("clean", {"a.py": "x = 1\n", ".gitattributes": "* text=auto\n"})
        code, out = self.run_main(cp, [dirty, clean])
        self.assertEqual(code, 1)
        self.assertIn("命中 1 處", out)
        self.assertIn("a.ps1:1", out)
        self.assertIn("✅ 乾淨（1）：clean", out)
        self.assertEqual(self.run_main(cp, [clean])[0], 0)

    def test_no_arguments_scans_sibling_git_repos_only(self):
        self.repo("one", {"a.ps1": "$d = $env:APPDATA\n"})
        self.repo("two", {"a.py": "x = 1\n"})
        (self.parent / "not-a-repo").mkdir()
        write(self.parent / "not-a-repo", {"a.ps1": "$d = $env:APPDATA\n"})
        self.as_tool_in(cp, "one")
        code, out = self.run_main(cp, [])
        self.assertEqual(code, 1)
        self.assertIn("掃描 2 個專案，命中 1 處", out)

    def test_missing_path_is_reported(self):
        code, out = self.run_main(cp, [self.parent / "nope"])
        self.assertEqual(code, 0)
        self.assertIn("找不到", out)


class SelfCheck(RepoCase):
    def test_checkers_own_source_is_clean(self):
        # 檔頭的承諾：規則的寫法必須讓這個檔案自己不會命中。四支工具一起驗
        root = self.repo("self")
        for src in TOOLS.glob("*.py"):
            (root / "tools").mkdir(exist_ok=True)
            shutil.copyfile(src, root / "tools" / src.name)
        git(root, "add", "-A")
        self.assertEqual(hits(cp.scan_repo(root)), [])


if __name__ == "__main__":
    unittest.main()
