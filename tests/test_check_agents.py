"""check-agents.py 的測試。"""

import unittest

from _helpers import RepoCase, load, write

ca = load("check-agents")


class Base(RepoCase):
    def scan(self, root):
        errs, warns, exempted = ca.scan_repo(root)
        return [(c, p) for c, p, _ in errs], [(c, p) for c, p, _ in warns], exempted


class References(Base):
    def test_clean_repo_with_code_span_and_link(self):
        root = self.repo("a", {"AGENTS.md": "| 改 A | `docs/rules/a.md` |\n先讀 [乙](docs/rules/%E4%B9%99.md#節)\n",
                               "docs/rules/a.md": "x\n", "docs/rules/乙.md": "x\n"})
        self.assertEqual(self.scan(root), ([], [], 0))

    def test_c1_missing_file(self):
        root = self.repo("a", {"AGENTS.md": "`docs/rules/gone.md`、`docs/gone.md`\n"})
        self.assertEqual(self.scan(root)[0], [("C1", "docs/gone.md"), ("C1", "docs/rules/gone.md")])

    def test_c1_file_not_tracked(self):
        root = self.repo("a", {"AGENTS.md": "`docs/new.md`\n"})
        write(root, {"docs/new.md": "x\n"})
        self.assertEqual(self.scan(root)[0], [("C1", "docs/new.md")])

    def test_placeholders_folders_and_other_paths_ignored(self):
        root = self.repo("a", {"AGENTS.md": "`docs/rules/<主題>.md`、`docs/*.md`、`docs/06`、`docs/`、`../b/docs/x.md`\n"})
        self.assertEqual(self.scan(root), ([], [], 0))


class RulesFolder(Base):
    def test_c2_unlisted_rule_file(self):
        root = self.repo("a", {"AGENTS.md": "`docs/rules/a.md`\n", "docs/rules/a.md": "x\n",
                               "docs/rules/b.md": "x\n", "docs/other.md": "x\n"})   # docs/ 其他檔不強制列
        self.assertEqual(self.scan(root)[0], [("C2", "docs/rules/b.md")])

    def test_index_readme_counts_only_when_agents_points_to_it(self):
        files = {"docs/rules/README.md": "[甲](a.md)、`b.md`\n", "docs/rules/a.md": "x\n",
                 "docs/rules/b.md": "x\n", "docs/rules/c.md": "x\n"}
        yes = self.repo("yes", {"AGENTS.md": "先看 `docs/rules/`\n", **files})
        no = self.repo("no", {"AGENTS.md": "沒有指\n", **files})
        self.assertEqual(self.scan(yes)[0], [("C2", "docs/rules/c.md")])
        self.assertEqual(len(self.scan(no)[0]), 4)


class Length(Base):
    def test_c3_boundaries(self):
        cases = {"lines_ok": ("x\n" * 120, []), "lines_over": ("x\n" * 121, [("C3", "AGENTS.md")]),
                 "chars_ok": ("字" * 5000, []), "chars_over": ("字" * 5001, [("C3", "AGENTS.md")])}
        for name, (text, want) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.scan(self.repo(name, {"AGENTS.md": text})), ([], want, 0))


class AllowlistAndMain(Base):
    def test_exemption_needs_reason(self):
        files = {"AGENTS.md": "`docs/gone.md`\n" + "x\n" * 130}
        ok = self.repo("ok", {**files, ".agents-ok": "docs/gone.md  # 本機才有\nAGENTS.md  # 都是安全規則\n"})
        bad = self.repo("bad", {**files, ".agents-ok": "docs/gone.md\n"})
        self.assertEqual(self.scan(ok), ([], [], 2))
        self.assertEqual(self.scan(bad)[0], [("豁免", ".agents-ok"), ("C1", "docs/gone.md")])

    def test_main_scans_siblings_and_exit_codes(self):
        self.as_tool_in(ca)
        self.repo("long", {"AGENTS.md": "x\n" * 121})
        self.repo("none", {"README.md": "x\n"})
        code, out = self.run_main(ca, [])
        self.assertEqual(code, 0)                       # 只有警告不算失敗
        self.assertIn("C3", out)
        self.assertIn("跳過（1）：none", out)
        broken = self.repo("broken", {"AGENTS.md": "`docs/gone.md`\n"})
        self.assertEqual(self.run_main(ca, [broken])[0], 1)


if __name__ == "__main__":
    unittest.main()
