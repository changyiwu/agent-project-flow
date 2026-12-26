"""五支檢查器測試的共用工具：載入檔名帶連字號的工具、在暫存資料夾建 git repo。

跑法（repo 根目錄）：
    python -m unittest discover -s tests

只用標準函式庫。每個測試都在系統暫存資料夾建自己的假 repo，不讀也不寫真的專案。
"""

import contextlib
import importlib.util
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"


def load(name):
    """載入 tools/<name>.py。檔名有連字號，不能用 import。"""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(root, *args):
    """在測試 repo 跑 git。身分與換行設定寫死，不受這台電腦的全域設定影響。"""
    r = subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid",
         "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args],
        capture_output=True)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}：{r.stderr.decode('utf-8', 'replace')}")
    return r.stdout.decode("utf-8", "replace").strip()


def write(root, files):
    """files：相對路徑 → 內容（str 以 UTF-8 無 BOM、LF 原樣寫出；bytes 原樣寫出）。"""
    for rel, content in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


class RepoCase(unittest.TestCase):
    """self.parent 是一個暫存的「同層共用資料夾」，底下用 self.repo() 建假專案。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()

    def repo(self, name, files=None, *, track=True, commit=False):
        root = self.parent / name
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "core.autocrlf", "false")
        write(root, files or {})
        if track or commit:
            git(root, "add", "-A")
        if commit:
            self.commit(root, "init")
        return root

    def commit(self, root, message, files=None):
        """寫入 files（可省略）後全部 add 並 commit。"""
        write(root, files or {})
        git(root, "add", "-A")
        git(root, "commit", "-q", "--allow-empty", "-m", message)

    def as_tool_in(self, mod, repo_name="self"):
        """讓工具以為自己住在 self.parent/<repo_name>/tools/，於是「掃所有同層專案」掃的是假專案。"""
        mod.__file__ = str(self.parent / repo_name / "tools" / "tool.py")

    @staticmethod
    def run_main(mod, argv):
        """回傳 (結束代碼, 印出的文字)。"""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.main([str(a) for a in argv])
        return code, buf.getvalue()
