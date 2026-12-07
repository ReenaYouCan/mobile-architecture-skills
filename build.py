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
SKILLS = ["adr-writer", "architecture-review", "feature-planner", "feature-builder",
          "code-review", "test-writer", "security-check", "code-coverage"]
STACK_FILES = ["stack.json", "profile.md", "checklist.md", "examples.md",
               "patterns.md", "testing.md", "security.md", "coverage.md"]
# Extra stack reference files shipped per skill (copied as references/<file>).
EXTRA_REFS = {
    "code-review": ["patterns.md"],
    "test-writer": ["testing.md", "patterns.md"],
    "security-check": ["security.md"],
    "code-coverage": ["coverage.md", "testing.md"],
    "feature-builder": ["testing.md", "patterns.md"],
}
TEMPLATES_FOR = {
    "adr-writer": ["adr.md"],
    "architecture-review": [],
    "feature-planner": ["spec.md", "design.md", "tasks.md"],
    "feature-builder": ["spec.md", "design.md", "tasks.md", "adr.md"],
    "code-review": [],
    "test-writer": [],
    "security-check": [],
    "code-coverage": [],
}
SCRIPTS_FOR = {"security-check": ["secret_scan.py"], "code-coverage": ["coverage_summary.py"]}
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


ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def check_spec(where, out, body, errors):
    """Agent Skills standard (agentskills.io): what Codex, Claude Code, Gemini CLI and Copilot load."""
    m = re.match(r"^---\n(.*?)\n---\n", body, re.S)
    if not m:
        errors.append(f"{where}: SKILL.md has no frontmatter")
        return
    top = {}
    for line in m.group(1).splitlines():
        if line and not line.startswith(" "):
            k, _, v = line.partition(":")
            top[k.strip()] = v.strip()
    extra = set(top) - ALLOWED_KEYS
    if extra:
        errors.append(f"{where}: non-standard frontmatter keys {sorted(extra)} (put them under metadata)")
    name = top.get("name", "")
    if not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{where}: name {name!r} must be lowercase-hyphenated, at most 64 chars")
    if name != out.name:
        errors.append(f"{where}: name {name!r} must match folder {out.name!r}")
    for key, limit in (("description", 1024), ("compatibility", 500)):
        raw = top.get(key, "")
        val = json.loads(raw) if raw.startswith('"') else raw
        if not val or len(val) > limit:
            errors.append(f"{where}: {key} missing or over {limit} chars")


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
                      COMPATIBILITY=json.dumps(meta.get("compatibility", cfg.get("COMPATIBILITY", "")), ensure_ascii=False),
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
        check_spec(where, out, body, errors)
        install = (SRC / "INSTALL.md").read_text()
        install = install.replace("{{NAME}}", out.name).replace("{{SAMPLE}}", meta["listing"]["sample_input"])
        (out / "INSTALL.md").write_text(install)
        shutil.copy(sdir / "profile.md", out / "references" / "stack.md")
        shutil.copy(sdir / "checklist.md", out / "references" / "checklist.md")
        for ref in EXTRA_REFS.get(skill, []):
            shutil.copy(sdir / ref, out / "references" / ref)
        for script in SCRIPTS_FOR.get(skill, []):
            (out / "scripts").mkdir(exist_ok=True)
            shutil.copy(SRC / "scripts" / script, out / "scripts" / script)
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
