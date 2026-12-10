"""Resolve Markdown links that intentionally refer to files outside docs/."""

import re
from pathlib import Path


def on_page_markdown(markdown, page, config, **kwargs):
    docs = Path(config.docs_dir)
    source = Path(page.file.abs_src_path)

    def replace(match):
        target = match.group(1)
        path = (source.parent / target).resolve()
        if path.is_relative_to(docs):
            return match.group()
        relative = path.relative_to(docs.parent)
        if not path.exists():
            raise ValueError(f"Broken link in {source.name}: {target}")
        view = "tree" if path.is_dir() else "blob"
        return f"]({config.repo_url}/{view}/main/{relative})"

    return re.sub(r"\]\((\.\./[^)#\s]+)\)", replace, markdown)
