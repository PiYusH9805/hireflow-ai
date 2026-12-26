
"""
HireFlow AI - Release Security Audit

Checks whether secrets, credentials and private data
are accidentally tracked by Git.

Run:
    python scripts/audit_release.py
"""

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_GITIGNORE = [
    ".env",
    ".env.*",
    "!.env.example",
    "data/",
    ".backups/",
    ".venv/",
]

FORBIDDEN_FILES = [
    ".env",
    ".env.local",
    ".env.production",
    "credentials.json",
    "token.json",
    "service-account.json",
]

FORBIDDEN_SUFFIXES = [
    ".db",
    ".sqlite",
    ".sqlite3",
]

SECRET_PATTERNS = {
    "OpenAI-style API key": r"sk-[A-Za-z0-9_-]{20,}",
    "Google API key": r"AIza[0-9A-Za-z_-]{35}",
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{20,}",
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "Private key": r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
}

def run_git(*args):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode != 0:
            return None

        return result.stdout

    except FileNotFoundError:
        return None


def get_tracked_files():
    output = run_git("ls-files")

    if output is None:
        return None

    return [
        line.strip()
        for line in output.splitlines()
        if line.strip()
    ]


def check_gitignore():
    print("\n[1] Checking .gitignore")

    path = ROOT / ".gitignore"

    if not path.exists():
        print("FAIL: .gitignore is missing")
        return False

    content = path.read_text(
        encoding="utf-8"
    ).splitlines()

    missing = [
        rule for rule in REQUIRED_GITIGNORE
        if rule not in content
    ]

    if missing:
        print("FAIL: Missing rules:")
        for rule in missing:
            print("  -", rule)
        return False

    print("PASS: Required ignore rules exist")
    return True


def _working_tree_files():
    """List project files while excluding local/cache/build directories."""

    excluded = {
        ".git", ".venv", "venv", "env", "__pycache__",
        ".pytest_cache", ".mypy_cache", ".ruff_cache", ".backups",
    }
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in excluded for part in relative.parts):
            continue
        files.append(relative.as_posix())
    return files


def check_tracked_files():
    print("\n[2] Checking sensitive project files")

    tracked = get_tracked_files()
    using_working_tree = tracked is None or not tracked
    candidates = _working_tree_files() if using_working_tree else tracked

    problems = []

    for filename in candidates:
        path = Path(filename)
        name = path.name.lower()

        if name in FORBIDDEN_FILES:
            problems.append(filename)

        if name.startswith(".env.") and name != ".env.example":
            problems.append(filename)

        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            problems.append(filename)

        if any(
            part.lower() in {
                "data", ".backups", ".venv", "venv", "env"
            }
            for part in path.parts
        ):
            problems.append(filename)

    problems = sorted(set(problems))

    if problems:
        print("FAIL: Sensitive files were found:")
        for item in problems:
            print("  -", item)
        return False

    if using_working_tree:
        print("PASS: No Git index found; scanned the project working tree")
    else:
        print("PASS: No known sensitive files are tracked")
    return True


def check_local_env():
    print("\n[3] Checking local environment file")

    env_file = ROOT / ".env"
    if not env_file.exists():
        print("INFO: No local .env file found")
        return True

    result = run_git("check-ignore", "--no-index", "-q", ".env")
    if result is not None:
        print("PASS: Local .env is ignored by Git")
        return True

    ignore_file = ROOT / ".gitignore"
    rules = ignore_file.read_text(encoding="utf-8").splitlines() if ignore_file.exists() else []
    if ".env" in rules:
        print("PASS: Local .env is covered by .gitignore (Git is unavailable)")
        return True

    print("FAIL: .env exists but .gitignore does not exclude it")
    return False


def check_source_secrets():
    print("\n[4] Scanning project source files")

    tracked = get_tracked_files()
    candidates = tracked if tracked else _working_tree_files()

    extensions = {
        ".py", ".js", ".ts", ".tsx",
        ".json", ".yaml", ".yml", ".toml"
    }

    problems = []
    for filename in candidates:
        path = ROOT / filename
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        if path.name in {"secrets.example.toml"}:
            # The shipped example contains only replacement placeholders.
            pass

        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for label, pattern in SECRET_PATTERNS.items():
            if re.search(pattern, content):
                problems.append((filename, label))

    if problems:
        print("FAIL: Possible secrets detected:")
        for filename, label in problems:
            print(f"  - {filename}: {label}")
        return False

    print("PASS: No recognized hardcoded secret patterns")
    return True


def main():
    print("=" * 55)
    print("       HIREFLOW AI - RELEASE SECURITY AUDIT")
    print("=" * 55)

    results = [
        check_gitignore(),
        check_tracked_files(),
        check_local_env(),
        check_source_secrets(),
    ]

    print("\n" + "=" * 55)

    if all(results):
        print("RESULT: ALL SECURITY CHECKS PASSED")
        print("Review your Azure credentials separately.")
        return 0

    print("RESULT: SECURITY ISSUES NEED ATTENTION")
    print("Fix the reported issues before releasing.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
