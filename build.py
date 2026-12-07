#!/usr/bin/env python3
"""Render Agensi skill packages: dist/<stack>-<skill>/{SKILL.md, references/, listing.json}.

Usage: python3 build.py [stack ...]   (default: every stack with a complete src/stacks/<stack>/)
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC, DIST = ROOT / "src", ROOT / "dist"
VERSION = "1.0"
SKILLS = ["adr-writer", "architecture-review", "feature-planner", "feature-builder"]
STACK_FILES = ["stack.json", "profile.md", "checklist.md", "examples.md"]
TEMPLATES_FOR = {
    "adr-writer": ["adr.md"],
    "architecture-review": [],
    "feature-planner": ["spec.md", "design.md", "tasks.md"],
    "feature-builder": ["spec.md", "design.md", "tasks.md", "adr.md"],
}
MAX_PACKAGE_BYTES = 5 * 1024 * 1024
LINK = re.compile(r"https?://|www\.")


def parse_examples(text):
    sections, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^## (\S+)\s*$", line)
        if m:
            current = m.group(1)
            sections[current] = []
        elif current:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def check_listing(where, listing, description, errors):
    name = listing.get("name", "")
    if not name or len(name) > 60 or re.fullmatch(r"[a-z0-9-]+", name):
        errors.append(f"{where}: listing name missing, over 60 chars, or slug-like: {name!r}")
    feats = listing.get("features", [])
    if not 3 <= len(feats) <= 6:
        errors.append(f"{where}: needs 3-6 features, has {len(feats)}")
    for f in feats:
        if len(f) >= 110:
            errors.append(f"{where}: feature over 110 chars: {f!r}")
    for key in ("summary", "known_limitations", "sample_input"):
        if not listing.get(key):
            errors.append(f"{where}: missing {key}")
    if not isinstance(listing.get("price"), (int, float)) or listing["price"] <= 0:
        errors.append(f"{where}: paid listing needs a positive price")
    if LINK.search(json.dumps(listing)):
        errors.append(f"{where}: listing text must not contain links")
    if len(description) > 1024:
        errors.append(f"{where}: SKILL.md description over 1024 chars ({len(description)})")


def build_stack(stack, errors):
    sdir = SRC / "stacks" / stack
    cfg = json.loads((sdir / "stack.json").read_text())
    examples = parse_examples((sdir / "examples.md").read_text())
    built = []
    for skill in SKILLS:
        where = f"{stack}/{skill}"
        meta = cfg["skills"][skill]
        values = {k: v for k, v in cfg.items() if isinstance(v, str)}
        # JSON string == valid YAML double-quoted scalar; descriptions contain ": " which breaks plain YAML.
        values.update(DESCRIPTION=json.dumps(meta["description"], ensure_ascii=False),
                      VERSION=VERSION, EXAMPLE=examples.get(skill, ""))
        if not values["EXAMPLE"]:
            errors.append(f"{where}: no '## {skill}' section in examples.md")

        body = (SRC / "skills" / f"{skill}.md").read_text()
        body = re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), body)
        left = sorted(set(re.findall(r"\{\{\w+\}\}", body)))
        if left:
            errors.append(f"{where}: unfilled placeholders {left}")

        out = DIST / f"{stack}-{skill}"
        if out.exists():
            shutil.rmtree(out)
        (out / "references" / "templates").mkdir(parents=True)
        (out / "SKILL.md").write_text(body)
        shutil.copy(sdir / "profile.md", out / "references" / "stack.md")
        shutil.copy(sdir / "checklist.md", out / "references" / "checklist.md")
        for t in TEMPLATES_FOR[skill]:
            shutil.copy(SRC / "templates" / t, out / "references" / "templates" / t)
        if not TEMPLATES_FOR[skill]:
            (out / "references" / "templates").rmdir()

        listing = dict(meta["listing"], version=VERSION)
        check_listing(where, listing, meta["description"], errors)
        (out / "listing.json").write_text(json.dumps(listing, indent=2, ensure_ascii=False) + "\n")

        size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
        if size > MAX_PACKAGE_BYTES:
            errors.append(f"{where}: package {size} bytes exceeds 5 MB")
        built.append((out.name, size))
    return built


def main():
    stacks = sys.argv[1:] or sorted(
        d.name for d in (SRC / "stacks").iterdir()
        if d.is_dir() and all((d / f).exists() for f in STACK_FILES)
    )
    errors, built = [], []
    for stack in stacks:
        missing = [f for f in STACK_FILES if not (SRC / "stacks" / stack / f).exists()]
        if missing:
            errors.append(f"{stack}: missing {missing}")
            continue
        built += build_stack(stack, errors)
    for name, size in built:
        print(f"built dist/{name}  ({size // 1024} KB)")
    if errors:
        print("\nERRORS:", *errors, sep="\n  ")
        sys.exit(1)
    print(f"\nOK: {len(built)} packages")


if __name__ == "__main__":
    main()
