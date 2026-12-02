"""Strict local BookSmith adapter. Only invoke an explicitly trusted checkout."""
import json
from pathlib import Path
import re
from provider_contract import invoke, Result

def compile_draft(engine, slug, timeout=1800, runner=None):
    engine = Path(engine)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug):
        raise ValueError("invalid publication slug")
    if engine.is_symlink() or not engine.is_dir():
        return Result("unavailable", "trusted engine checkout missing")
    manifest = engine / "package.json"
    book = engine / "books" / slug
    if manifest.is_symlink() or book.is_symlink() or (engine / "books").is_symlink():
        return Result("failed", "symlink input refused")
    try:
        package = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Result("unavailable", "engine manifest unavailable")
    if package.get("scripts", {}).get("booksmith:publish") != "bash scripts/booksmith-publish-v1.sh":
        return Result("unavailable", "unsupported engine contract")
    if not book.is_dir():
        return Result("unavailable", "engine book input missing")
    kwargs = {} if runner is None else {"runner": runner}
    return invoke(["npm", "run", "booksmith:publish", "--", slug, "--publication-ready"], engine, timeout, **kwargs)
