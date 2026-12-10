"""Disposable real API for browser tests. Never open the developer's database."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn


if __name__ == "__main__":
    with TemporaryDirectory(prefix="evalforge-browser-") as tmp:
        os.environ["EVALFORGE_DATABASE_URL"] = f"sqlite:///{Path(tmp) / 'workspace.db'}"
        os.environ["EVALFORGE_ALLOW_LIVE"] = "0"
        uvicorn.run("app.api:app", host="127.0.0.1", port=8129, access_log=False)
