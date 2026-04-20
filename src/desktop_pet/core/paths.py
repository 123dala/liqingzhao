from __future__ import annotations

import os
import sys
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def project_path(*parts: str) -> Path:
    return project_root().joinpath(*parts)


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return project_path("assets")


def resource_path(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


def data_root() -> Path:
    if getattr(sys, "frozen", False):
        if sys.platform == "darwin":
            app_name = Path(sys.executable).stem or "main"
            root = Path.home() / "Library" / "Application Support" / app_name
        else:
            root = Path(sys.executable).resolve().parent
    else:
        root = project_path(".local")

    root.mkdir(parents=True, exist_ok=True)
    return root


def data_path(*parts: str) -> Path:
    path = data_root().joinpath(*parts)
    if parts:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def artifact_root() -> Path:
    if getattr(sys, "frozen", False):
        root = data_root() / "artifacts"
    else:
        root = project_path("artifacts")

    root.mkdir(parents=True, exist_ok=True)
    return root


def artifact_path(*parts: str) -> Path:
    path = artifact_root().joinpath(*parts)
    if parts:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def docs_root() -> Path:
    return project_path("docs")


def env_search_paths() -> list[Path]:
    paths: list[Path] = []

    def add_path(path: Path | str | None) -> None:
        if not path:
            return

        candidate = Path(path)
        if candidate not in paths:
            paths.append(candidate)

    add_path(Path.cwd())
    add_path(data_root())

    if getattr(sys, "frozen", False):
        executable_dir = Path(sys.executable).resolve().parent
        add_path(executable_dir)

        if sys.platform == "darwin":
            contents_dir = executable_dir.parent
            app_dir = contents_dir.parent
            add_path(app_dir)
            add_path(app_dir.parent)

    desktop_candidates = [
        Path.home() / "Desktop",
        Path.home() / "桌面",
        Path.home() / "OneDrive" / "Desktop",
        Path.home() / "OneDrive" / "桌面",
    ]

    try:
        if os.name == "nt":
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            )
            desktop_path, _ = winreg.QueryValueEx(key, "Desktop")
            add_path(Path(os.path.expandvars(desktop_path)))
    except Exception:
        pass

    for candidate in desktop_candidates:
        add_path(candidate)

    return paths

