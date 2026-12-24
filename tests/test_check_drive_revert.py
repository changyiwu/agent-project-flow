"""check-drive-revert.py 的測試。全部離線：G2／G3 用暫存資料夾裡的 bare repo 當遠端。"""

import os
import unittest

from _helpers import RepoCase, git, load, write

dr = load("check-drive-revert")

V1 = "# 標題\n\n第一段的內容\n第二段的內容\n"
V2 = V1 + "\n新增的第一行\n新增的第二行\n新增的第三行\n"


class Base(RepoCase):
    def dups(self, root):
        errs = []
        tracked = set(git(root, "ls-files", "-z").split("\0")) - {""}
        dr.check_dups(root, tracked, dr.load_exempt(root)[0], errs)
        return sorted((code, rel, msg) for code, rel, msg in errs)

    def worktree(self, root):
        errs, warns = [], []
        dr.check_worktree(root, dr.load_exempt(root)[0], errs, warns)
        return errs, warns

    def git_dir(self, root, offline=True):
        errs, warns = [], []
        dr.check_git_dir(root, offline, errs, warns)
        return [c for c, _, _ in errs], [c for c, _, _ in warns]


class Names(unittest.TestCase):
    def test_conflict_copy_names(self):
        for name in ("a (1).md", "筆記 (12).md", "handoff (3)", "x.tar (2).gz"):
            self.assertTrue(dr.DUP_RE.search(name), name)
        for name in ("a(1).md", "a (123).md", "a (b).md", "f (1) 修訂版.md", "a.md"):
            self.assertFalse(dr.DUP_RE.search(name), name)

    def test_exempt_prefix_matches_whole_path_segments(self):
        self.assertTrue(dr.exempted("demo/a (1).md", ["demo"]))
        self.assertTrue(dr.exempted("demo", ["demo"]))
        self.assertFalse(dr.exempted("demos/a (1).md", ["demo"]))


class Exemptions(RepoCase):
    def test_load_exempt(self):
        write(self.parent, {".revert-ok": "# 說明\n\nep01/DEMO/   # 示範素材\nold/x (1).md\n"})
        self.assertEqual(dr.load_exempt(self.parent), (["ep01/DEMO", "old/x (1).md"], ["old/x (1).md"]))
        self.assertEqual(dr.load_exempt(self.parent / "nope"), ([], []))


class ConflictCopies(Base):
    def test_tracked_file_with_conflict_copy(self):
        root = self.repo("p", {"a.md": V1}, commit=True)
        self.commit(root, "v2", {"a.md": V2})
        write(root, {"a (1).md": V1})
        (code, rel, msg), = self.dups(root)
        self.assertEqual((code, rel), ("D1", "a (1).md"))
        self.assertIn("落後 HEAD 1 版", msg)
        self.assertIn("正常檔名版 ＝HEAD", msg)

    def test_tracked_file_gone_only_copy_left(self):
        root = self.repo("p", {"筆記.md": V1}, commit=True)
        (root / "筆記.md").rename(root / "筆記 (1).md")
        (code, rel, msg), = self.dups(root)
        self.assertEqual((code, rel), ("D1", "筆記 (1).md"))
        self.assertIn("不見了", msg)
        self.assertIn("＝HEAD", msg)
        self.assertEqual([(c, rel) for c, rel, _ in self.worktree(root)[1]], [("R3", "筆記.md")])

    def test_untracked_copies(self):
        root = self.repo("p", {"README.md": "x\n"}, commit=True)
        write(root, {"output/same.md": "A\n", "output/same (1).md": "A\n",
                     "output/diff.md": "A\n", "output/diff (1).md": "B\n",
                     "output/only (1).md": "A\n"})
        got = {rel: msg for _, rel, msg in self.dups(root)}
        self.assertIn("hash 相同", got["output/same (1).md"])
        self.assertIn("內容不同", got["output/diff (1).md"])
        self.assertIn("唯一一份", got["output/only (1).md"])
        self.assertEqual(len(got), 3)

    def test_exempt_prefix_and_skipped_folders(self):
        root = self.repo("p", {"README.md": "x\n"}, commit=True)
        write(root, {"demo/a (1).md": "A\n", "node_modules/m/b (1).js": "A\n",
                     ".revert-ok": "demo   # 示範素材\n"})
        self.assertEqual(self.dups(root), [])


class Worktree(Base):
    def setUp(self):
        super().setUp()
        self.root = self.repo("p", {"a.md": V1, "b.md": "不相干\n"}, commit=True)
        self.commit(self.root, "加三行", {"a.md": V2})

    def test_clean_and_ordinary_edit(self):
        self.assertEqual(self.worktree(self.root), ([], []))
        write(self.root, {"a.md": V2 + "\n這次真的新寫的一行\n"})
        self.assertEqual(self.worktree(self.root), ([], []))

    def test_r1_content_equals_an_older_version(self):
        write(self.root, {"a.md": V1})
        (code, rel, msg), = self.worktree(self.root)[0]
        self.assertEqual((code, rel), ("R1", "a.md"))
        self.assertIn("落後 HEAD 1 版", msg)

    def test_r2_old_version_mixed_with_new_edits(self):
        write(self.root, {"a.md": V1 + "\n這次真的新寫的一行\n"})
        (code, rel, msg), = self.worktree(self.root)[0]
        self.assertEqual((code, rel), ("R2", "a.md"))
        self.assertIn("3/3 行", msg)

    def test_line_ending_only_change_is_ignored(self):
        write(self.root, {"a.md": V2.replace("\n", "\r\n")})
        self.assertEqual(self.worktree(self.root), ([], []))

    def test_r3_tracked_file_missing(self):
        (self.root / "b.md").unlink()
        errs, warns = self.worktree(self.root)
        self.assertEqual((errs, [(c, rel) for c, rel, _ in warns]), ([], [("R3", "b.md")]))

    def test_exempt_prefix(self):
        write(self.root, {"a.md": V1, ".revert-ok": "a.md   # 刻意退回\n"})
        self.assertEqual(self.worktree(self.root), ([], []))


class GitDir(Base):
    def setUp(self):
        super().setUp()
        self.root = self.repo("p", {"a.md": V1}, commit=True)
        self.commit(self.root, "v2", {"a.md": V2})

    def with_remote(self):
        bare = self.parent / "origin.git"
        git(self.parent, "init", "-q", "--bare", "-b", "main", str(bare))
        git(self.root, "remote", "add", "origin", str(bare))
        git(self.root, "push", "-q", "origin", "main")

    def test_healthy_repo(self):
        self.assertEqual(self.git_dir(self.root), ([], []))

    def test_g1_reflog_tip_differs_from_head(self):
        log = self.root / ".git" / "logs" / "HEAD"
        lines = log.read_text(encoding="utf-8").splitlines(keepends=True)
        log.write_text("".join(lines[:-1]), encoding="utf-8", newline="")
        self.assertEqual(self.git_dir(self.root), (["G1"], []))

    def test_in_sync_with_remote(self):
        self.with_remote()
        self.assertEqual(self.git_dir(self.root, offline=False), ([], []))

    def test_g3_ahead_of_remote(self):
        self.with_remote()
        self.commit(self.root, "v3", {"a.md": V2 + "再一行\n"})
        self.assertEqual(self.git_dir(self.root, offline=False), ([], ["G3"]))

    def test_g2_behind_remote(self):
        self.with_remote()
        git(self.root, "reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(self.git_dir(self.root, offline=False), (["G2"], []))

    def test_g2_diverged_from_remote(self):
        self.with_remote()
        git(self.root, "reset", "-q", "--hard", "HEAD~1")
        self.commit(self.root, "另一條線", {"a.md": V1 + "分岔\n"})
        self.assertEqual(self.git_dir(self.root, offline=False), (["G2"], []))

    def test_offline_skips_remote_comparison(self):
        self.with_remote()
        git(self.root, "reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(self.git_dir(self.root, offline=True), ([], []))


class GitObjects(Base):
    """G4：.git/objects/ 被雲端硬碟擠成 ` (n)` 副本。"""

    def setUp(self):
        super().setUp()
        self.root = self.repo("p", {"a.md": V1}, commit=True)
        self.commit(self.root, "v2", {"a.md": V2})
        self.objects = self.root / ".git" / "objects"
        self.oid = git(self.root, "rev-parse", "HEAD~1^{tree}")
        self.dir = self.objects / self.oid[:2]
        self.file = self.dir / self.oid[2:]

    def check(self):
        errs, warns = [], []
        dr.check_objects(self.root, errs, warns)
        self.assertEqual(warns, [])
        return errs

    def test_healthy_repo(self):
        self.assertEqual(self.check(), [])

    def test_folder_squeezed_into_copy(self):
        copy = self.objects / f"{self.oid[:2]} (1)"
        self.dir.rename(copy)
        self.dir.mkdir()
        hits = [(code, rel) for code, rel, _ in self.check()]
        self.assertIn(("G4", f".git/objects/{copy.name}/{self.oid[2:]}"), hits)
        # 照提示複製回原位就好了，副本留著不再報
        for f in copy.iterdir():
            (self.dir / f.name).write_bytes(f.read_bytes())
        self.assertEqual(self.check(), [])

    def test_file_squeezed_into_copy(self):
        self.file.rename(self.dir / f"{self.oid[2:]} (1)")
        (code, rel, msg), = self.check()
        self.assertEqual((code, rel), ("G4", f".git/objects/{self.oid[:2]}/{self.oid[2:]} (1)"))
        self.assertIn(self.oid[:7], msg)

    def test_copy_of_an_object_nobody_needs(self):
        write(self.root, {"tmp.txt": "沒有 commit 的內容\n"})
        oid = git(self.root, "hash-object", "-w", "tmp.txt")
        f = self.objects / oid[:2] / oid[2:]
        f.rename(f.with_name(f.name + " (1)"))
        self.assertEqual(self.check(), [])

    def test_pack_squeezed_into_copy(self):
        git(self.root, "repack", "-a", "-d", "-q")
        self.assertEqual(self.check(), [])
        pack, = (self.objects / "pack").glob("*.pack")
        pack.rename(pack.with_name(f"{pack.stem} (1).pack"))
        errs = self.check()
        self.assertTrue(errs)
        self.assertEqual({code for code, _, _ in errs}, {"G4"})
        self.assertIn("pack 副本", errs[0][2])

    def test_main_reports_it(self):
        self.file.rename(self.dir / f"{self.oid[2:]} (1)")
        code, out = self.run_main(dr, ["--offline", "--vault", self.parent / "no-vault", self.root])
        self.assertEqual(code, 1)
        self.assertIn("❌ G4", out)


class GitConfig(Base):
    """G5：.git/config 不見或被倒回舊版。"""

    def setUp(self):
        super().setUp()
        self.root = self.repo("p", {"a.md": V1}, commit=True)
        self.config = self.root / ".git" / "config"
        self.copy = self.root / ".git" / "config (1)"
        self.plain = self.config.read_bytes()
        self.tracking = self.plain + b'[branch "main"]\n\tremote = origin\n\tmerge = refs/heads/main\n'

    def check(self):
        errs = []
        dr.check_config(self.root, errs)
        return [(code, msg) for code, _, msg in errs]

    def test_no_copy_and_no_upstream_is_fine(self):
        self.assertEqual(self.check(), [])

    def test_config_missing(self):
        self.config.rename(self.copy)
        (code, msg), = self.check()
        self.assertEqual(code, "G5")
        self.assertIn("只剩 config (1)", msg)
        self.copy.unlink()
        (code, msg), = self.check()
        self.assertEqual(code, "G5")
        self.assertIn("也沒有 (n) 副本", msg)

    def test_upstream_only_in_copy(self):
        self.copy.write_bytes(self.tracking)
        (code, msg), = self.check()
        self.assertEqual(code, "G5")
        self.assertIn("config (1) 裡卻有", msg)

    def test_stale_copy_is_ignored(self):
        self.config.write_bytes(self.tracking)
        self.copy.write_bytes(self.tracking.replace(b"main", b"master"))
        self.assertEqual(self.check(), [])
        self.config.write_bytes(self.plain)  # 沒有上游，但副本記的是別的分支
        self.assertEqual(self.check(), [])

    def test_main_reports_it(self):
        self.config.rename(self.copy)
        code, out = self.run_main(dr, ["--offline", "--vault", self.parent / "no-vault", self.root])
        self.assertEqual(code, 1)
        self.assertIn("❌ G5", out)


class GitCopies(Base):
    """G6：.git 裡沒造成損壞的 ` (n)` 副本。"""

    def setUp(self):
        super().setUp()
        self.root = self.repo("p", {"a.md": V1}, commit=True)
        self.git_path = self.root / ".git"

    def check(self):
        errs, warns = [], []
        dr.check_objects(self.root, errs, warns)
        dr.check_config(self.root, errs)
        dr.check_git_copies(self.root, errs, warns)
        return [c for c, _, _ in errs], {rel: msg for c, rel, msg in warns if c == "G6"}

    def test_healthy_repo(self):
        self.assertEqual(self.check(), ([], {}))

    def test_identical_different_and_only_copy(self):
        config = (self.git_path / "config").read_bytes()
        write(self.git_path, {"config (1)": config, "config (2)": config + b"# old\n", "opencode (1)": "id\n"})
        errs, got = self.check()
        self.assertEqual(errs, [])
        self.assertIn("可直接刪", got[".git/config (1)"])
        self.assertIn("內容不同", got[".git/config (2)"])
        self.assertIn("改回原名", got[".git/opencode (1)"])

    def test_object_copies(self):
        oid = git(self.root, "rev-parse", "HEAD")
        data = (self.git_path / "objects" / oid[:2] / oid[2:]).read_bytes()
        folder = f"objects/{oid[:2]} (1)"
        write(self.git_path, {f"{folder}/{oid[2:]}": data})
        self.assertIn("可直接刪", self.check()[1][f".git/{folder}"])
        git(self.root, "repack", "-a", "-d", "-q")  # 原檔進了 pack，照樣算有
        self.assertIn("可直接刪", self.check()[1][f".git/{folder}"])
        write(self.git_path, {f"{folder}/{'0' * 38}": "x"})
        self.assertIn("1 個檔原位沒有", self.check()[1][f".git/{folder}"])

    def test_not_reported_twice(self):
        (self.git_path / "config").rename(self.git_path / "config (1)")
        self.assertEqual(self.check(), (["G5"], {}))
        (self.git_path / "config (1)").rename(self.git_path / "config")
        oid = git(self.root, "rev-parse", "HEAD^{tree}")
        folder = self.git_path / "objects" / oid[:2]
        folder.rename(folder.with_name(f"{oid[:2]} (1)"))
        self.assertEqual(self.check(), (["G4"], {}))


class Handoff(RepoCase):
    def test_max_date_ignores_future_dates(self):
        self.assertEqual(dr.max_date("2026-01-05 與 2026-03-01，下次 2027-01-01", "2026-06-30"), "2026-03-01")
        self.assertIsNone(dr.max_date("沒有日期", "2026-06-30"))

    def check(self, handoff_text, note_text, note_is_newer=True):
        root = self.parent / "proj"
        write(root, {"handoff.md": handoff_text})
        write(self.parent / "vault" / "proj", {"專案工作流程.md": note_text})
        note = self.parent / "vault" / "proj" / "專案工作流程.md"
        os.utime(root / "handoff.md", (1_700_000_000, 1_700_000_000))
        os.utime(note, (1_700_000_000 + (60 if note_is_newer else -60),) * 2)
        warns = []
        dr.check_handoff(root, dr.find_notes(self.parent / "vault"), "2026-12-31", warns)
        return [c for c, _, _ in warns]

    def test_h1_handoff_older_than_note(self):
        self.assertEqual(self.check("收工 2026-01-05\n", "## 2026-02-01\n"), ["H1"])

    def test_no_warning_when_dates_or_mtime_disagree(self):
        self.assertEqual(self.check("收工 2026-02-01\n", "## 2026-02-01\n"), [])
        self.assertEqual(self.check("收工 2026-01-05\n", "## 2026-02-01\n", note_is_newer=False), [])

    def test_find_notes_skips_archive(self):
        vault = self.parent / "vault"
        write(vault, {"a/專案工作流程.md": "x", "98-archived/b/專案工作流程.md": "x", "c/別的.md": "x"})
        self.assertEqual(sorted(dr.find_notes(vault)), ["a"])
        self.assertEqual(dr.find_notes(None), {})


class Committed(Base):
    def test_c1_commit_restores_an_older_version(self):
        root = self.repo("p", {"a.md": V1, "b.md": "一\n"}, commit=True)
        self.commit(root, "v2", {"a.md": V2, "b.md": "二\n"})
        self.commit(root, "不知情地提交了回溯", {"a.md": V1})
        warns = []
        dr.check_committed(root, 3650, warns)
        (code, rel, msg), = warns
        self.assertEqual((code, rel), ("C1", "a.md"))
        self.assertIn("改回 1 版前", msg)


class Main(Base):
    def run_offline(self, *paths):
        self.as_tool_in(dr, "p")
        return self.run_main(dr, ["--offline", "--vault", self.parent / "no-vault", *paths])

    def test_clean_repo(self):
        root = self.repo("p", {"a.md": V1}, commit=True)
        code, out = self.run_offline(root)
        self.assertEqual(code, 0)
        self.assertIn("✅ 乾淨（1）：p", out)
        self.assertIn("沒檢查：", out)

    def test_errors_set_exit_code_warnings_do_not(self):
        root = self.repo("p", {"a.md": V1, "b.md": "x\n"}, commit=True)
        (root / "b.md").unlink()
        code, out = self.run_offline(root)
        self.assertEqual(code, 0)
        self.assertIn("違規 0 處、警告 1 處", out)

        write(root, {"output/x (1).md": "A\n", ".revert-ok": "tmp\n"})
        code, out = self.run_offline(root)
        self.assertEqual(code, 1)
        self.assertIn("D1", out)
        self.assertIn("E0", out)

    def test_no_arguments_scans_sibling_repos_and_skips_non_repos(self):
        self.repo("p", {"a.md": V1}, commit=True)
        self.repo("q", {"a.md": V1}, commit=True)
        (self.parent / "plain").mkdir()
        code, out = self.run_offline()
        self.assertEqual(code, 0)
        self.assertIn("掃描 2 個專案", out)
        code, out = self.run_offline(self.parent / "plain")
        self.assertIn("不是 git repo", out)


if __name__ == "__main__":
    unittest.main()
