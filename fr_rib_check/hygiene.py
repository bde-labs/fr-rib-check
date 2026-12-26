"""Scan a project tree for export hygiene.

A public checkout has a real .git directory. NUL bytes there are normal.
A symlink still fails, including a symlink named .git. A NUL byte in a
project file still fails.
"""

from pathlib import Path
from typing import Optional


def tree_problem(root: Path) -> Optional[str]:
    root = Path(root)
    for path in root.rglob("*"):
        shown = path.relative_to(root).as_posix()
        if path.is_symlink() or path.name == "__pycache__":
            return "disallowed path: " + shown
        if _inside_real_git(path, root):
            continue
        if path.is_file():
            data = path.read_bytes()
            if b"\0" in data:
                return "NUL byte: " + shown
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                return "invalid UTF-8: " + shown
    return None


def _inside_real_git(path: Path, root: Path) -> bool:
    current = path
    while current != root and current.parent != current:
        if current.name == ".git" and current.is_dir() and not current.is_symlink():
            return True
        current = current.parent
    return False
