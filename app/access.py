"""Local owner credential shared across API workers, read only from the operator's account."""

import os
import re
import secrets
import stat
import tempfile
from pathlib import Path


def validate_token(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", value):
        raise ValueError("Owner token must contain 32 to 256 URL-safe characters")
    return value


def state_directory() -> Path:
    folder = Path("var")
    folder.mkdir(mode=0o700, exist_ok=True)
    directory = folder.lstat()
    if (
        not stat.S_ISDIR(directory.st_mode)
        or directory.st_uid != os.getuid()
        or directory.st_mode & 0o077
    ):
        raise PermissionError("Local credential storage requires an owner-only var directory")
    return folder


def owner_token() -> str:
    configured = os.getenv("EVALFORGE_ACCESS_TOKEN")
    if configured:
        return validate_token(configured)
    folder = state_directory()
    destination = folder / "access-token"
    if not destination.exists():
        # Link a completed private file into place, so concurrent workers see one full token.
        with tempfile.NamedTemporaryFile(mode="w", dir=folder) as staged:
            staged.write(secrets.token_urlsafe(36) + "\n")
            staged.flush()
            try:
                os.link(staged.name, destination)
            except FileExistsError:
                pass
    with os.fdopen(os.open(destination, os.O_RDONLY | os.O_NOFOLLOW), "r") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("Owner token file must be private to the project owner")
        return validate_token(handle.read(258).strip())
