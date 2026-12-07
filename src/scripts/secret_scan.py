#!/usr/bin/env python3
"""Masked secret scan for a git repository: working tree + full history.

Never prints a secret value: only file, line or commit, secret type, and the last 4 characters.
Usage: python3 secret_scan.py [repo_path]        (Python 3.8+, standard library only, no network)
"""
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = [
    ("AWS access key ID", r"AKIA[0-9A-Z]{16}"),
    ("Google API key (often public-by-design: check restrictions)", r"AIza[0-9A-Za-z_\-]{35}"),
    ("Stripe live secret key", r"sk_live_[0-9A-Za-z]{16,}"),
    ("Stripe restricted key", r"rk_live_[0-9A-Za-z]{16,}"),
    ("Slack token", r"xox[baprs]-[0-9A-Za-z\-]{10,}"),
    ("GitHub token", r"gh[pousr]_[0-9A-Za-z]{36,}"),
    ("OpenAI key", r"sk-(?:proj-)?[0-9A-Za-z_\-]{32,}"),
    ("Private key block", r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
    ("Service-account private key (JSON)", r"\"private_key\"\s*:\s*\"-----BEGIN"),
    ("Firebase server key (legacy FCM)", r"AAAA[0-9A-Za-z_\-]{7}:[0-9A-Za-z_\-]{140}"),
    ("Generic assigned secret",
     r"(?i)\b[\w.]*(?:api[_-]?key|secret|password|passwd|token)[\w.]*\s*[:=]\s*[\"']?[0-9A-Za-z_\-\/+=]{16,}[\"']?"),
]
SKIP_DIRS = {".git", "build", ".gradle", "node_modules", "Pods", ".dart_tool", "DerivedData", ".idea"}
SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".jar", ".aar", ".so", ".dylib", ".zip", ".keystore", ".jks", ".ttf", ".otf", ".mp4"}
COMPILED = [(name, re.compile(rx)) for name, rx in PATTERNS]
GENERIC = "Generic assigned secret"
# Generic matches whose value is code or a placeholder, not a secret.
NOT_A_SECRET = re.compile(
    r"(?i)(propert|getenv|getProperty|BuildConfig|System\.|env\.|secrets\.|\$\{|your_|change_?me|placeholder|example|dummy|x{6,}|_here$|^[A-Z_]+$)")


def mask(value):
    value = value.strip().strip("\"'")
    tail = re.sub(r"[^0-9A-Za-z]", "", value)[-4:]
    return f"…{tail}" if len(value) > 8 else "…(short)"


def scan_text(text):
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, rx in COMPILED:
            for m in rx.finditer(line):
                value = re.split(r"[:=]", m.group(0), maxsplit=1)[-1].strip().strip("\"'")
                if name == GENERIC and NOT_A_SECRET.search(value):
                    continue
                yield lineno, name, mask(value)


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="replace").stdout


def main():
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    print(f"# Working tree: {repo}")
    tracked = set(run(["git", "ls-files"], repo).splitlines())
    hits = 0
    for path in repo.rglob("*"):
        if not path.is_file() or path.suffix.lower() in SKIP_EXT or SKIP_DIRS & set(path.relative_to(repo).parts):
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        rel = str(path.relative_to(repo))
        status = "tracked" if rel in tracked else "untracked/ignored"
        for lineno, name, masked in scan_text(text):
            hits += 1
            print(f"TREE  {rel}:{lineno}  [{status}]  {name}  {masked}")

    print("\n# Git history (added lines in every commit, all branches)")
    log = run(["git", "log", "--all", "-p", "--no-color", "--unified=0", "--format=__COMMIT__ %h %ad", "--date=short"], repo)
    commit, current_file = "?", "?"
    for line in log.splitlines():
        if line.startswith("__COMMIT__ "):
            commit = line.split(" ", 2)[1] + " " + line.split(" ", 2)[2]
        elif line.startswith("+++ b/"):
            current_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for _, name, masked in scan_text(line[1:]):
                hits += 1
                print(f"HIST  {commit}  {current_file}  {name}  {masked}")
    print(f"\n{hits} match(es). Values are masked. Verify each one by type and location, never by printing it.")


if __name__ == "__main__":
    main()
