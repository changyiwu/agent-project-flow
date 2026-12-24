"""check-skills.py 的測試。"""

import contextlib
import io
import unittest

from _helpers import RepoCase, git, load, write

cs = load("check-skills")


def skill(name, desc="做某件事", extra=""):
    head = f"name: {name}\n" if name is not None else ""
    return f"---\n{head}description: {desc}\n{extra}---\n\n# 內文\n"


def entry(folder, name=None, desc="做某件事", extra="", body=None):
    body = body if body is not None else f"請讀 `.agents/skills/{folder}/SKILL.md` 並照做。\n"
    return f"---\nname: {name or folder}\ndescription: {desc}\n{extra}---\n\n{body}"


def project_skill(folder, **kw):
    """一組合格的專案級技能：正本＋Claude 入口。"""
    return {f".agents/skills/{folder}/SKILL.md": skill(folder),
            f".claude/skills/{folder}/SKILL.md": entry(folder, **kw)}


class Base(RepoCase):
    def scan(self, root, installed=None):
        """照 main() 的做法：全域技能名單看所有同層專案，再掃指定的那個。"""
        repos = sorted(p for p in self.parent.iterdir() if (p / ".git").exists())
        infos = {p: cs.collect(p) for p in repos}
        owners = {}
        for p, info in infos.items():
            for rel in info["global"].values():
                name = cs.parse_skill(p / rel)[0].get("name")
                if name:
                    owners.setdefault(name, set()).add(p.name)
        errs, warns, exempted = cs.scan_repo(root, infos[root], installed, owners)
        return [(c, rel) for c, rel, _ in errs], [(c, rel) for c, rel, _ in warns], exempted

    def codes(self, root, installed=None):
        errs, warns, _ = self.scan(root, installed)
        return sorted(c for c, _ in errs), sorted(c for c, _ in warns)


class ParseSkill(RepoCase):
    def parse(self, text):
        write(self.parent, {"SKILL.md": text})
        return cs.parse_skill(self.parent / "SKILL.md")

    def test_plain_and_quoted_values(self):
        meta, body = self.parse("---\nname: draw\ndescription: \"生圖：一張\"\n---\n\n內文\n")
        self.assertEqual(meta, {"name": "draw", "description": "生圖：一張"})
        self.assertEqual(body.strip(), "內文")

    def test_block_scalar_is_folded(self):
        meta, _ = self.parse("---\nname: draw\ndescription: >\n  第一行\n  第二行\nlicense: MIT\n---\n")
        self.assertEqual(meta, {"name": "draw", "description": "第一行 第二行", "license": "MIT"})

    def test_missing_or_unclosed_frontmatter(self):
        self.assertEqual(self.parse("# 沒有 frontmatter\n")[0], {})
        self.assertEqual(self.parse("---\nname: x\n")[0], {})


class GlobalSkills(Base):
    def test_clean_global_skill(self):
        root = self.repo("a", {"skills/draw/SKILL.md": skill("draw"),
                               "skills/draw/templates/SKILL.md": skill("tpl")})   # 更深層的歸上層管
        self.assertEqual(self.codes(root, installed={"draw"}), ([], []))

    def test_a1_skill_in_wrong_place_or_without_name(self):
        root = self.repo("a", {"stuff/draw/SKILL.md": skill("draw"),
                               "skills/noname/SKILL.md": skill(None),
                               "SKILL.md": skill("pack")})                       # 根目錄的是整包標記
        errs, _, _ = self.scan(root)
        self.assertEqual(sorted(errs), [("A1", "skills/noname/SKILL.md"), ("A1", "stuff/draw/SKILL.md")])

    def test_a2_same_global_name_in_two_repos(self):
        a = self.repo("a", {"skills/draw/SKILL.md": skill("draw")})
        b = self.repo("b", {"skills/08-draw/SKILL.md": skill("draw")})
        self.assertEqual(self.codes(a, installed={"draw"}), (["A2"], []))
        self.assertEqual(self.codes(b, installed={"draw"}), (["A2"], ["A4"]))

    def test_a3_only_when_install_list_exists(self):
        root = self.repo("a", {"skills/draw/SKILL.md": skill("draw")})
        self.assertEqual(self.codes(root, installed=set()), ([], ["A3"]))
        self.assertEqual(self.codes(root, installed=None), ([], []))

    def test_a4_folder_differs_from_name(self):
        root = self.repo("a", {"skills/08-draw/SKILL.md": skill("draw")})
        self.assertEqual(self.codes(root, installed={"draw"}), ([], ["A4"]))

    def test_a5_global_skill_with_claude_entry(self):
        root = self.repo("a", {"skills/draw/SKILL.md": skill("draw"),
                               ".claude/skills/draw/SKILL.md": entry("draw")})
        self.assertEqual(self.codes(root, installed={"draw"}), (["A5"], []))

    def test_a5_entry_for_another_repos_global_skill(self):
        self.repo("other", {"skills/draw/SKILL.md": skill("draw")})
        root = self.repo("a", {".claude/skills/draw/SKILL.md": entry("draw")})
        self.assertEqual(self.codes(root), (["A5"], []))

    def test_untracked_skill_is_invisible(self):
        root = self.repo("a", {"README.md": "x\n"})
        write(root, {"stuff/draw/SKILL.md": skill("draw")})
        self.assertEqual(self.codes(root), ([], []))
        git(root, "add", "-A")
        self.assertEqual(self.codes(root), (["A1"], []))


class ProjectSkills(Base):
    def test_clean_project_skill(self):
        root = self.repo("a", project_skill("film"))
        self.assertEqual(self.codes(root, installed=set()), ([], []))

    def test_b1_canon_without_entry(self):
        root = self.repo("a", {".agents/skills/film/SKILL.md": skill("film")})
        self.assertEqual(self.scan(root)[0], [("B1", ".agents/skills/film/SKILL.md")])

    def test_b2_entry_without_canon(self):
        root = self.repo("a", {".claude/skills/film/SKILL.md": entry("film")})
        self.assertEqual(self.scan(root)[0], [("B2", ".claude/skills/film/SKILL.md")])

    def test_b3_extra_frontmatter_key(self):
        root = self.repo("a", project_skill("film", extra="allowed-tools: Bash\n"))
        self.assertEqual(self.codes(root), (["B3"], []))

    def test_b4_description_differs_but_whitespace_does_not(self):
        canon = {".agents/skills/film/SKILL.md": skill("film", desc="生成 短片")}
        folded = "---\nname: film\ndescription: >\n  生成\n  短片\n---\n\n請讀 `.agents/skills/film/SKILL.md`。\n"
        root = self.repo("a", {**canon, ".claude/skills/film/SKILL.md": folded})
        self.assertEqual(self.codes(root), ([], []))
        root = self.repo("b", {**canon, ".claude/skills/film/SKILL.md": entry("film", desc="生成短片")})
        self.assertEqual(self.codes(root), (["B4"], []))

    def test_b5_entry_does_not_point_to_canon(self):
        root = self.repo("a", project_skill("film", body="請照專案慣例做。\n"))
        self.assertEqual(self.codes(root), (["B5"], []))

    def test_b6_entry_body_too_long(self):
        long = "請讀 `.agents/skills/film/SKILL.md`。\n" + "".join(f"第 {i} 行\n\n" for i in range(10))
        root = self.repo("a", project_skill("film", body=long))
        self.assertEqual(self.codes(root), (["B6"], []))

    def test_b7_extra_files_in_entry_folder(self):
        files = project_skill("film")
        files[".claude/skills/film/notes.md"] = "x\n"
        files[".claude/skills/orphan/notes.md"] = "x\n"       # 連 SKILL.md 都沒有的入口資料夾
        root = self.repo("a", files)
        self.assertEqual(sorted(self.scan(root)[0]),
                         [("B7", ".claude/skills/film/notes.md"), ("B7", ".claude/skills/orphan/notes.md")])

    def test_b8_project_skill_installed_globally(self):
        root = self.repo("a", project_skill("film"))
        self.assertEqual(self.codes(root, installed={"film"}), (["B8"], []))

    def test_b8_project_skill_collides_with_global_skill(self):
        self.repo("other", {"skills/film/SKILL.md": skill("film")})
        root = self.repo("a", {".agents/skills/film/SKILL.md": skill("film")})
        self.assertEqual(self.codes(root), (["B1", "B8"], []))


class Exemptions(Base):
    def test_allowlisted_skill_is_counted(self):
        root = self.repo("a", {".agents/skills/film/SKILL.md": skill("film"),
                               ".skills-ok": "# 說明行\nfilm   # 這個技能只給 Codex 用，不放 Claude 入口\n"})
        errs, warns, exempted = self.scan(root)
        self.assertEqual((errs, warns, exempted), ([], [], 1))

    def test_allowlist_without_reason_is_itself_an_error(self):
        root = self.repo("a", {".agents/skills/film/SKILL.md": skill("film"), ".skills-ok": "film\n"})
        self.assertEqual(self.scan(root)[0], [("豁免", ".skills-ok"), ("B1", ".agents/skills/film/SKILL.md")])


class InstallList(RepoCase):
    def test_union_of_all_computers_and_agents(self):
        write(self.parent / ".skill-install", {
            "PC-A.json": '{"tools": {"Claude Code": {"installed": true, "skills": ["draw", "speak"]},'
                         ' "Codex": {"installed": false, "skills": []}}}',
            "PC-B.json": '{"tools": {"OpenCode": {"installed": true, "skills": ["rdq"]}}}',
        })
        self.assertEqual(cs.installed_names(self.parent), {"draw", "speak", "rdq"})

    def test_missing_folder_and_broken_file(self):
        self.assertIsNone(cs.installed_names(self.parent))
        write(self.parent / ".skill-install", {"bad.json": "{", "ok.json": '{"tools": {"x": {"skills": ["a"]}}}'})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            names = cs.installed_names(self.parent)
        self.assertEqual(names, {"a"})
        self.assertIn("bad.json", buf.getvalue())


class Main(Base):
    def test_exit_code_warnings_and_install_list(self):
        self.repo("good", {"skills/draw/SKILL.md": skill("draw")})
        self.repo("warn", {"skills/08-speak/SKILL.md": skill("speak")})
        self.repo("bad", {".agents/skills/film/SKILL.md": skill("film")})
        write(self.parent / ".skill-install",
              {"PC.json": '{"tools": {"Claude Code": {"skills": ["draw", "speak"]}}}'})
        self.as_tool_in(cs, "good")

        code, out = self.run_main(cs, [])
        self.assertEqual(code, 1)
        self.assertIn("掃描 3 個專案（全域技能 2 個），違規 1 處、警告 1 處", out)
        self.assertIn("✅ 乾淨（1）：good", out)

        code, out = self.run_main(cs, [self.parent / "warn"])     # 只有警告不影響結束代碼
        self.assertEqual(code, 0)
        self.assertIn("A4", out)

    def test_says_so_when_install_list_is_missing(self):
        self.repo("good", {"skills/draw/SKILL.md": skill("draw")})
        self.as_tool_in(cs, "good")
        code, out = self.run_main(cs, [])
        self.assertEqual(code, 0)
        self.assertIn("A3、B8 沒有檢查", out)


if __name__ == "__main__":
    unittest.main()
