"""check-deps.py 的測試。本檔的測試資料含刻意違規的寫法，已列進 `.deps-ok`。"""

import unittest

from _helpers import TOOLS, RepoCase, git, load, write

cd = load("check-deps")

URL = "https://github.com/changyiwu/"


def skill(name):
    return f"---\nname: {name}\ndescription: 測試用\n---\n\n內文\n"


class Base(RepoCase):
    """同層有 beta（全域技能 draw）、agent-setup-guide（基本必裝，技能 setup-env）、media-toolkit（維護用）。"""

    def setUp(self):
        super().setUp()
        self.beta = self.repo("beta", {"skills/draw/SKILL.md": skill("draw")})
        self.base = self.repo("agent-setup-guide", {"skills/setup-env/SKILL.md": skill("setup-env")})
        self.maint = self.repo("media-toolkit", {"sync.py": "x = 1\n"})

    def scan(self, root):
        repos = sorted(p for p in self.parent.iterdir() if (p / ".git").exists())
        findings, stats = cd.scan_repo(root, {p.name for p in repos}, cd.build_registry(repos))
        return [(rel.as_posix(), n, kind, detail) for rel, n, kind, detail in findings], stats

    def kinds(self, root):
        return [kind for _, _, kind, _ in self.scan(root)[0]]


class Registry(Base):
    def test_only_tracked_global_skills_count(self):
        write(self.beta, {".agents/skills/local/SKILL.md": skill("local"),
                          ".claude/skills/local/SKILL.md": skill("local"),
                          "SKILL.md": skill("pack")})
        git(self.beta, "add", "-A")
        write(self.beta, {"skills/draft/SKILL.md": skill("draft")})      # 沒 git add
        reg = cd.build_registry([self.beta, self.base])
        self.assertEqual(reg, {"draw": {"beta"}, "setup-env": {"agent-setup-guide"}})


class PathToOtherRepo(Base):
    def test_path_into_sibling_repo(self):
        root = self.repo("alpha", {"README.md": "腳本在 ../beta/tools/x.py\n",
                                   "run.py": 'P = "agents/beta/tools/x.py"\n'})
        got, _ = self.scan(root)
        self.assertEqual([(rel, n, kind, detail) for rel, n, kind, detail in got],
                         [("README.md", 1, "用路徑指到別的 repo", "beta"),
                          ("run.py", 1, "用路徑指到別的 repo", "beta")])

    def test_inline_marker_and_unknown_names(self):
        root = self.repo("alpha", {"a.md": "例如 ../beta/x  <!-- deps-ok: 範例 -->\n"
                                           "見 ../somewhere-else/x 與 ../betamax/x\n"})
        got, stats = self.scan(root)
        self.assertEqual(got, [])
        self.assertEqual(stats["inline"], 1)

    def test_maintainer_repo_path_is_counted_not_reported(self):
        root = self.repo("alpha", {"a.md": "正本在 ../media-toolkit/sync.py\n"})
        got, stats = self.scan(root)
        self.assertEqual(got, [])
        self.assertEqual(stats["maint"], 1)

    def test_own_name_is_not_a_dependency(self):
        root = self.repo("alpha", {"a.md": "cd ../alpha/tools\n"})
        self.assertEqual(self.scan(root)[0], [])


class HomeClaudeOnly(Base):
    # 技能名刻意用同層沒有的 foo，免得同時觸發「用到別的 repo 的技能」
    LOOKUP = 'p = Path.home() / ".claude" / "skills" / "foo"\n'

    def test_code_that_only_looks_in_claude_dir(self):
        root = self.repo("alpha", {"find.py": self.LOOKUP})
        got, _ = self.scan(root)
        self.assertEqual([(rel, n, kind) for rel, n, kind, _ in got],
                         [("find.py", 1, "只在 ~/.claude 找全域技能")])

    def test_ok_when_file_also_looks_in_other_agents(self):
        root = self.repo("alpha", {"find.py": self.LOOKUP + 'q = Path.home() / ".agents" / "skills" / "foo"\n'})
        self.assertEqual(self.scan(root)[0], [])

    def test_markdown_counts_only_inside_fences(self):
        root = self.repo("alpha", {"prose.md": "技能裝在 ~/.claude/skills/foo 底下。\n",
                                   "code.md": "```bash\nls ~/.claude/skills/foo\n```\n"})
        self.assertEqual([(rel, n) for rel, n, _, _ in self.scan(root)[0]], [("code.md", 2)])

    def test_project_level_entry_folder_is_not_home(self):
        root = self.repo("alpha", {"a.py": 'p = root / ".claude" / "skills" / "foo"\n'})
        self.assertEqual(self.scan(root)[0], [])


class SkillMentions(Base):
    def make(self, readme, body="用 `draw` 技能生圖\n"):
        return self.repo("alpha", {"docs/x.md": body, "README.md": readme})

    def test_no_install_url(self):
        got, _ = self.scan(self.make("# alpha\n"))
        self.assertEqual([(rel, n, kind) for rel, n, kind, _ in got],
                         [("docs/x.md", 1, "用到別的 repo 的技能，README 沒附安裝網址")])

    def test_url_without_optional_mark(self):
        self.assertEqual(self.kinds(self.make(f"# alpha\n\n- {URL}beta\n")),
                         ["用到非基本 repo 的技能，README 沒標選用"])

    def test_url_marked_optional(self):
        self.assertEqual(self.kinds(self.make(f"# alpha\n\n- （選用）生圖：{URL}beta\n")), [])

    BASE_BODY = "先跑 `setup-env` 技能\n"

    def test_base_repo_still_needs_url(self):
        self.assertEqual(self.kinds(self.make("# alpha\n", self.BASE_BODY)),
                         ["用到別的 repo 的技能，README 沒附安裝網址"])

    def test_base_repo_does_not_need_optional_mark(self):
        readme = f"## 前置安裝\n\n{URL}agent-setup-guide\n"
        self.assertEqual(self.kinds(self.make(readme, self.BASE_BODY)), [])

    def test_skill_allowlist(self):
        root = self.make("# alpha\n")
        write(root, {".deps-ok": "skill:draw   # 只在歷史說明裡提到\n"})
        got, stats = self.scan(root)
        self.assertEqual(got, [])
        self.assertEqual(stats["skills"], 1)

    def test_own_skill_is_not_external(self):
        root = self.repo("alpha", {"skills/mine/SKILL.md": skill("mine"), "a.md": "用 `mine` 技能\n"})
        self.assertEqual(self.scan(root)[0], [])

    def test_maintainer_repos_are_exempt_from_readme_rules(self):
        root = self.repo("agent-skill-sync", {"a.md": "例如 `draw` 技能\n", "README.md": "# x\n"})
        self.assertEqual(self.scan(root)[0], [])

    def test_mention_pattern_ignores_ordinary_words(self):
        pat = cd.mention_pattern("draw")
        for text in ("`draw` 技能", "全域技能 `draw`", "draw 技能", "skills/draw", "skills\\draw", "draw skill"):
            self.assertTrue(pat.search(text), text)
        for text in ("canvas.draw()", "withdraw 技能", "skills/drawing", "draw a line", "re-draw skill"):
            self.assertFalse(pat.search(text), text)


class WholeFileSkips(Base):
    def test_file_allowlist_and_synced_copies(self):
        bad = "見 ../beta/x\n"
        root = self.repo("alpha", {
            "a.md": bad, "tools/shared.py": "# " + bad, "b.md": bad,
            ".deps-ok": "a.md   # 歷史紀錄\n",
            "shared-tools.lock.json": '{"files": {"tools/shared.py": "abc"}}\n',
        })
        got, stats = self.scan(root)
        self.assertEqual([rel for rel, _, _, _ in got], ["b.md"])
        self.assertEqual((stats["files"], stats["copies"]), (1, 1))

    def test_untracked_and_skipped_folders(self):
        root = self.repo("alpha", {"output/a.md": "見 ../beta/x\n"})
        write(root, {"new.md": "見 ../beta/x\n"})
        self.assertEqual(self.scan(root)[0], [])


class Main(Base):
    def test_exit_code_and_summary(self):
        self.repo("alpha", {"a.md": "見 ../beta/x\n"})
        self.as_tool_in(cd, "beta")
        code, out = self.run_main(cd, [self.parent / "alpha", self.beta])
        self.assertEqual(code, 1)
        self.assertIn("命中 1 處", out)
        self.assertIn("✅ 乾淨（1）：beta", out)
        self.assertEqual(self.run_main(cd, [self.beta])[0], 0)

    def test_base_repos_match_the_policy_in_agents_md(self):
        # 名單同時寫在工具與 AGENTS.md，改一邊要一起改另一邊
        policy = (TOOLS.parent / "AGENTS.md").read_text(encoding="utf-8")
        for name in cd.BASE_REPOS | cd.MAINTAINER_REPOS:
            self.assertIn(f"`{name}`", policy)


if __name__ == "__main__":
    unittest.main()
