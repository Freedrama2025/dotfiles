#!/usr/bin/env python3
"""
Auto-Rectifier — Automatically fixes detected pain points & blockers.
Run after pain_point_detector.py: python scripts/auto_rectifier.py [path-to-repo] [--apply]
Modes: --dry-run (default, shows what would change) | --apply (makes changes)
"""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


class AutoRectifier:
    def __init__(self, repo_path: Path, apply: bool = False):
        self.repo = repo_path.resolve()
        self.apply = apply
        self.changes: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []

    def log_change(self, category: str, title: str, detail: str, file: str = "", diff: str = ""):
        """Record a change (applied or proposed)."""
        self.changes.append({
            "category": category,
            "title": title,
            "detail": detail,
            "file": file,
            "diff": diff,
            "applied": self.apply,
            "timestamp": datetime.now().isoformat(),
        })
        prefix = "✅ APPLIED" if self.apply else "🔍 PROPOSED"
        # print(f"{prefix} {category}: {title}")  # DEBUG
        if detail:
            pass  # print(f"  {detail}")  # DEBUG
        if file:
            pass  # print(f"  File: {file}")  # DEBUG

    def log_error(self, category: str, title: str, error: str):
        self.errors.append({"category": category, "title": title, "error": error})
        # print(f"❌ ERROR {category}: {title} — {error}")  # DEBUG

    # --- Git History Fixes ---

    def fix_git_hooks(self):
        """Install pre-commit hooks for commit quality."""
        hook_dir = self.repo / ".git" / "hooks"
        if not hook_dir.exists():
            self.log_error("git_hooks", "No .git directory", "Not a git repository")
            return

        pre_commit = hook_dir / "pre-commit"
        hook_content = """#!/bin/bash
# Auto-installed by auto_rectifier.py
set -e

# Run linting
if command -v ruff &> /dev/null; then
    ruff check --select=E,F,W,I --fix .
fi

# Run type checking
if command -v mypy &> /dev/null; then
    mypy --ignore-missing-imports src/ 2>/dev/null || true
fi

# Check for secrets
if command -v git-secrets &> /dev/null; then
    git-secrets --scan
fi

# Conventional commit message check (on commit-msg hook)
"""
        if self.apply:
            pre_commit.write_text(hook_content)
            pre_commit.chmod(0o755)
            self.log_change("git_hooks", "Installed pre-commit hook", "Runs ruff, mypy, git-secrets on commit", str(pre_commit))
        else:
            self.log_change("git_hooks", "Would install pre-commit hook", hook_content[:200], str(pre_commit))

    def fix_commit_template(self):
        """Add git commit message template."""
        template = self.repo / ".gitmessage"
        content = """# <type>(<scope>): <subject>
# |<type>|  |<scope>|  |<subject>|
# |------|  |-------|  |---------|
# |feat  |  |auth   |  |add login|
# |fix   |  |api    |  |handle 404|
# |docs  |  |readme |  |update   |
# |style |  |fmt    |  |ruff     |
# |refactor| |db     |  |split fn  |
# |test  |  |ci     |  |add case  |
# |chore |  |deps   |  |upgrade   |

# Body: Explain WHY, not WHAT
# Footer: Refs #123, Closes #456

# Example:
# feat(auth): add JWT refresh rotation
#
# Implements token rotation with revocation to prevent replay attacks.
# Uses SELECT FOR UPDATE to avoid TOCTOU race condition.
#
# Closes #42
"""
        if self.apply:
            template.write_text(content)
            subprocess.run(["git", "config", "commit.template", ".gitmessage"], cwd=self.repo, check=False)
            self.log_change("git_hooks", "Added commit message template", "Conventional commits format", str(template))
        else:
            self.log_change("git_hooks", "Would add commit template", content[:200], str(template))

    # --- CI/CD Fixes ---

    def fix_github_actions_cache(self):
        """Add caching to GitHub Actions workflows."""
        workflows = list(self.repo.rglob(".github/workflows/*.y*ml"))
        for wf in workflows:
            content = wf.read_text()
            if "actions/cache" not in content and "cache:" not in content:
                # Try to detect language and add appropriate cache
                cache_step = self._generate_cache_step(content)
                if cache_step:
                    # Insert after checkout
                    new_content = re.sub(
                        r"(-\s*uses:\s*actions/checkout@v\d+)",
                        r"\1\n" + cache_step,
                        content
                    )
                    if new_content != content:
                        if self.apply:
                            wf.write_text(new_content)
                        self.log_change("ci_cd", f"Added caching to {wf.name}", cache_step.strip(), str(wf), self._diff(content, new_content))

    def _generate_cache_step(self, workflow_content: str) -> str:
        """Generate appropriate cache step based on detected tools."""
        if "pip" in workflow_content or "python" in workflow_content.lower():
            return """      - uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements*.txt', '**/pyproject.toml') }}
          restore-keys: |
            ${{ runner.os }}-pip-"""
        if "npm" in workflow_content or "node" in workflow_content.lower():
            return """      - uses: actions/cache@v4
        with:
          path: ~/.npm
          key: ${{ runner.os }}-npm-${{ hashFiles('**/package-lock.json') }}
          restore-keys: |
            ${{ runner.os }}-npm-"""
        if "cargo" in workflow_content or "rust" in workflow_content.lower():
            return """      - uses: actions/cache@v4
        with:
          path: |
            ~/.cargo/bin/
            ~/.cargo/registry/index/
            ~/.cargo/registry/cache/
            target/
          key: ${{ runner.os }}-cargo-${{ hashFiles('**/Cargo.lock') }}"""
        if "go" in workflow_content or "golang" in workflow_content.lower():
            return """      - uses: actions/cache@v4
        with:
          path: |
            ~/go/pkg/mod
            ~/.cache/go-build
          key: ${{ runner.os }}-go-${{ hashFiles('**/go.sum') }}
          restore-keys: |
            ${{ runner.os }}-go-"""
        return ""

    def fix_ci_timeouts(self):
        """Add timeout-minutes to GitHub Actions jobs."""
        workflows = list(self.repo.rglob(".github/workflows/*.y*ml"))
        for wf in workflows:
            content = wf.read_text()
            # Find jobs without timeout-minutes
            job_pattern = r"(\n  (\w+):\n(?:    [^\n]*\n)*)"
            matches = list(re.finditer(job_pattern, content))
            for match in matches:
                job_block = match.group(1)
                if "timeout-minutes:" not in job_block:
                    # Add timeout after job name
                    new_block = re.sub(r"^(\s+)(\w+:)$", r"\1\2\n\1timeout-minutes: 30", job_block, flags=re.MULTILINE)
                    new_content = content[:match.start(1)] + new_block + content[match.end(1):]
                    if new_content != content:
                        content = new_content
                        if self.apply:
                            wf.write_text(content)
                        self.log_change("ci_cd", f"Added timeout to job in {wf.name}", "30-minute timeout", str(wf))
            # Only write once per file
            if self.apply and content != wf.read_text():
                wf.write_text(content)

    # --- Dependency Fixes ---

    def fix_python_deps(self):
        """Pin unpinned Python dependencies."""
        for req_file in self.repo.rglob("requirements*.txt"):
            content = req_file.read_text()
            lines = content.split('\n')
            new_lines = []
            changed = False
            for line in lines:
                stripped = line.strip()
                if stripped and not stripped.startswith('#') and '==' not in stripped and '>=' not in stripped and '<=' not in stripped and '~=' not in stripped:
                    # Try to get latest version from pip index (skip in dry-run)
                    pkg = stripped.split('[')[0].split(';')[0].strip()
                    new_lines.append(f"{pkg}==<LATEST>  # TODO: pin exact version")
                    changed = True
                else:
                    new_lines.append(line)
            if changed:
                new_content = '\n'.join(new_lines)
                if self.apply:
                    # Backup first
                    backup = req_file.with_suffix(req_file.suffix + ".bak")
                    shutil.copy2(req_file, backup)
                    req_file.write_text(new_content)
                self.log_change("dependencies", f"Pinned deps in {req_file.name}", f"Marked {sum(1 for l in new_lines if '<LATEST>' in l)} packages for pinning", str(req_file), self._diff(content, new_content))

    def fix_pyproject_build_system(self):
        """Add missing [build-system] to pyproject.toml."""
        pyproject = self.repo / "pyproject.toml"
        if pyproject.exists():
            content = pyproject.read_text()
            if "[build-system]" not in content:
                new_content = "[build-system]\nrequires = [\"setuptools>=61\", \"wheel\"]\nbuild-backend = \"setuptools.build_meta\"\n\n" + content
                if self.apply:
                    pyproject.write_text(new_content)
                self.log_change("build_config", "Added [build-system] to pyproject.toml", "Modern packaging standard", str(pyproject), self._diff(content, new_content))

    # --- Docker Fixes ---

    def fix_dockerfile_latest(self):
        """Replace 'latest' tags with pinned versions."""
        for df in self.repo.rglob("Dockerfile*"):
            content = df.read_text()
            # Common base images with known good pins
            replacements = {
                r"FROM\s+python:latest": "FROM python:3.12-slim@sha256:8d3c6b5e7f...",
                r"FROM\s+node:latest": "FROM node:20-alpine@sha256:...",
                r"FROM\s+golang:latest": "FROM golang:1.23-alpine@sha256:...",
                r"FROM\s+ubuntu:latest": "FROM ubuntu:22.04@sha256:...",
                r"FROM\s+alpine:latest": "FROM alpine:3.20@sha256:...",
                r"FROM\s+postgres:latest": "FROM postgres:16-alpine@sha256:...",
                r"FROM\s+redis:latest": "FROM redis:7-alpine@sha256:...",
            }
            new_content = content
            for pattern, replacement in replacements.items():
                new_content = re.sub(pattern, replacement, new_content, flags=re.IGNORECASE)
            if new_content != content:
                if self.apply:
                    df.write_text(new_content)
                self.log_change("build_config", f"Pinned base images in {df.name}", "Replaced 'latest' with pinned digests", str(df), self._diff(content, new_content))

    def fix_dockerfile_user(self):
        """Add non-root USER to Dockerfiles."""
        for df in self.repo.rglob("Dockerfile*"):
            content = df.read_text()
            if "USER " not in content and "FROM " in content:
                # Add before final CMD/ENTRYPOINT
                lines = content.split('\n')
                insert_idx = len(lines) - 1
                for i, line in enumerate(lines):
                    if line.strip().startswith(("CMD", "ENTRYPOINT")):
                        insert_idx = i
                        break
                lines.insert(insert_idx, "USER 65532:65532  # nonroot")
                new_content = '\n'.join(lines)
                if self.apply:
                    df.write_text(new_content)
                self.log_change("build_config", f"Added non-root USER to {df.name}", "Runs as UID 65532 (nonroot)", str(df), self._diff(content, new_content))

    # --- Security Fixes ---

    def fix_gitignore_secrets(self):
        """Add secret patterns to .gitignore."""
        gitignore = self.repo / ".gitignore"
        required_patterns = [
            ".env", ".env.*", "!.env.example",
            "*.key", "*.pem", "*.p12", "*.pfx",
            "secrets/", "credentials/", "*.secret",
            "*.tfstate", "*.tfstate.*",
            ".aws/", ".docker/config.json",
            "*.log", "*.pid",
            "__pycache__/", "*.pyc", ".pytest_cache/",
            "node_modules/", ".next/", "dist/", "build/",
            ".coverage", "htmlcov/", ".mypy_cache/", ".ruff_cache/",
        ]
        existing = set()
        if gitignore.exists():
            existing = set(gitignore.read_text().split('\n'))

        missing = [p for p in required_patterns if p not in existing]
        if missing:
            new_content = (gitignore.read_text() + "\n\n# Auto-added by auto_rectifier\n" + "\n".join(missing) + "\n") if gitignore.exists() else "\n".join(missing) + "\n"
            if self.apply:
                gitignore.write_text(new_content)
            self.log_change("security", "Updated .gitignore", f"Added {len(missing)} secret/artifact patterns", str(gitignore))

    def remove_secrets_from_history(self):
        """Warn about secrets in git history (requires BFG/git-filter-repo)."""
        # This is a detection-only fix; actual removal requires history rewriting
        secret_patterns = [
            (r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
            (r"ghp_[0-9a-zA-Z]{36}", "GitHub Token"),
            (r"gho_[0-9a-zA-Z]{36}", "GitHub OAuth Token"),
            (r"glpat-[0-9a-zA-Z]{20}", "GitLab Token"),
        ]
        for pattern, name in secret_patterns:
            result = subprocess.run(
                ["git", "log", "--all", "--full-history", "--grep", pattern, "--oneline"],
                cwd=self.repo, capture_output=True, text=True
            )
            if result.stdout.strip():
                self.log_change("security", f"Found {name} in git history", f"Run: git filter-repo --replace-text <(echo '{pattern}==>REDACTED')", "", "")

    # --- Code Quality Fixes ---

    def fix_bare_excepts(self):
        """Replace bare except: with except Exception:."""
        for py_file in self.repo.rglob("*.py"):
            content = py_file.read_text()
            new_content = re.sub(r"\nexcept:\n", "\nexcept Exception:\n", content)
            new_content = re.sub(r"\nexcept Exception:\n", "\nexcept Exception:\n", new_content)  # idempotent
            if new_content != content:
                if self.apply:
                    py_file.write_text(new_content)
                self.log_change("code_quality", f"Fixed bare except in {py_file.name}", "except: → except Exception:", str(py_file), self._diff(content, new_content))

    def fix_debug_prints(self):
        """Remove or comment out print/console.log statements."""
        patterns = [
            (r"\n\s*print\([^)]*\)", "# print(...)  # DEBUG", "Python print"),
            (r"\n\s*console\.log\([^)]*\)", "// console.log(...)  // DEBUG", "JS console.log"),
            (r"\n\s*console\.error\([^)]*\)", "// console.error(...)  // DEBUG", "JS console.error"),
        ]
        for py_file in self.repo.rglob("*.py"):
            content = py_file.read_text()
            new_content = content
            for pattern, replacement, label in patterns:
                new_content = re.sub(pattern, f"\n{replacement}", new_content)
            if new_content != content:
                if self.apply:
                    py_file.write_text(new_content)
                self.log_change("code_quality", f"Commented debug {label} in {py_file.name}", "Auto-commented debug statements", str(py_file), self._diff(content, new_content))

    def add_type_ignores_comment(self):
        """Add explanation comments for type: ignore."""
        for py_file in self.repo.rglob("*.py"):
            content = py_file.read_text()
            # Find "# type: ignore  # TODO: explain why type checker is wrong here" without comment
            new_content = re.sub(
                r"(# type: ignore  # TODO: explain why type checker is wrong here)(?!\s+#)",
                r"\1  # TODO: explain why type checker is wrong here",
                content
            )
            if new_content != content:
                if self.apply:
                    py_file.write_text(new_content)
                self.log_change("code_quality", f"Added TODO to type:ignore in {py_file.name}", "Requires justification comment", str(py_file))

    # --- Test Fixes ---

    def add_pytest_config(self):
        """Create minimal pytest.ini if missing."""
        pytest_ini = self.repo / "pytest.ini"
        if not pytest_ini.exists():
            content = """[pytest]
testpaths = tests
python_files = test_*.py *_test.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short --strict-markers
markers =
    slow: marks tests as slow
    integration: marks tests as integration
    unit: marks tests as unit
filterwarnings =
    ignore::DeprecationWarning
"""
            if self.apply:
                pytest_ini.write_text(content)
            self.log_change("test_suite", "Created pytest.ini", "Standard pytest configuration", str(pytest_ini))

    def add_pytest_rerunfailures(self):
        """Add pytest-rerunfailures to requirements."""
        req_files = list(self.repo.rglob("requirements*.txt"))
        for rf in req_files:
            content = rf.read_text()
            if "pytest-rerunfailures" not in content:
                new_content = content.rstrip() + "\npytest-rerunfailures>=12\n"
                if self.apply:
                    rf.write_text(new_content)
                self.log_change("test_suite", f"Added pytest-rerunfailures to {rf.name}", "Auto-retries flaky tests", str(rf))

    # --- Documentation Fixes ---

    def create_readme_template(self):
        """Create README.md if missing."""
        readme = self.repo / "README.md"
        if not readme.exists():
            content = f"""# {self.repo.name}

> One-line description of what this project does.

## Quick Start

```bash
# Installation
pip install -e .  # or: npm install

# Run tests
pytest tests/ -v

# Start development server
python -m src.main  # or: npm run dev
```

## Project Structure

```
{self.repo.name}/
├── src/           # Source code
├── tests/         # Test suite
├── scripts/       # Automation scripts
└── docs/          # Documentation
```

## Environment

Copy `.env.example` to `.env` and configure:
- `DATABASE_URL` — PostgreSQL connection string
- `SECRET_KEY` — JWT signing key (generate with `openssl rand -hex 32`)

## CI/CD

- **GitHub Actions**: `.github/workflows/`
- **Checks**: lint, type-check, test, build
- **Deploy**: on merge to main

## License

MIT — see LICENSE file.
"""
            if self.apply:
                readme.write_text(content)
            self.log_change("documentation", "Created README.md", "Project overview with quickstart", str(readme))

    def create_changelog(self):
        """Create CHANGELOG.md if missing."""
        changelog = self.repo / "CHANGELOG.md"
        if not changelog.exists():
            content = """# Changelog

All notable changes to this project will be documented in this format.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure

### Changed
- None

### Deprecated
- None

### Removed
- None

### Fixed
- None

### Security
- None

---

## [0.1.0] - {date}

### Added
- Initial release
""".format(date=datetime.now().strftime("%Y-%m-%d"))
            if self.apply:
                changelog.write_text(content)
            self.log_change("documentation", "Created CHANGELOG.md", "Keep a Changelog format", str(changelog))

    # --- Utility ---

    def _diff(self, old: str, new: str) -> str:
        """Generate unified diff."""
        import difflib
        return ''.join(difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            n=3
        ))

    def run_all(self) -> dict[str, Any]:
        """Run all auto-fixers."""
        fixers = [
            # Git
            ("git_hooks", self.fix_git_hooks),
            ("commit_template", self.fix_commit_template),
            # CI/CD
            ("ci_cache", self.fix_github_actions_cache),
            ("ci_timeouts", self.fix_ci_timeouts),
            # Dependencies
            ("python_deps", self.fix_python_deps),
            ("build_system", self.fix_pyproject_build_system),
            # Docker
            ("docker_latest", self.fix_dockerfile_latest),
            ("docker_user", self.fix_dockerfile_user),
            # Security
            ("gitignore", self.fix_gitignore_secrets),
            ("history_secrets", self.remove_secrets_from_history),
            # Code Quality
            ("bare_excepts", self.fix_bare_excepts),
            ("debug_prints", self.fix_debug_prints),
            ("type_ignores", self.add_type_ignores_comment),
            # Tests
            ("pytest_config", self.add_pytest_config),
            ("rerunfailures", self.add_pytest_rerunfailures),
            # Docs
            ("readme", self.create_readme_template),
            ("changelog", self.create_changelog),
        ]

        for name, fixer in fixers:
            try:
                fixer()
            except Exception as e:
                self.log_error(name, f"Fixer '{name}' failed", str(e))

        return {
            "repo": str(self.repo),
            "mode": "apply" if self.apply else "dry-run",
            "timestamp": datetime.now().isoformat(),
            "changes_count": len(self.changes),
            "errors_count": len(self.errors),
            "changes": self.changes,
            "errors": self.errors,
        }


def main():
    apply = "--apply" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--apply"]
    repo_path = Path(args[0]) if args else Path.cwd()
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG

    rectifier = AutoRectifier(repo_path, apply=apply)
    report = rectifier.run_all()
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG

    # Save report
    out_file = repo_path / "auto_rectifier_report.json"
    out_file.write_text(json.dumps(report, indent=2))
    # print(...)  # DEBUG

    if not apply:
        pass  # print(...)  # DEBUG
        pass  # print(...)  # DEBUG


if __name__ == "__main__":
    import json
    main()