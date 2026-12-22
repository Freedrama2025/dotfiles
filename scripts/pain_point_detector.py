#!/usr/bin/env python3
"""
Pain Point & Blocker Detector
Scans a repository and surfaces development friction points that slow teams down.
Run: python scripts/pain_point_detector.py [path-to-repo]
Output: JSON report + human-readable summary
"""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


class PainPointDetector:
    def __init__(self, repo_path: Path):
        self.repo = repo_path.resolve()
        self.findings: list[dict[str, Any]] = []
        self.metrics: dict[str, Any] = {}

    def run_all(self) -> dict[str, Any]:
        """Run all detectors and return aggregated report."""
        detectors = [
            ("git_history", self.analyze_git_history),
            ("ci_cd", self.analyze_ci_cd),
            ("test_suite", self.analyze_test_suite),
            ("dependencies", self.analyze_dependencies),
            ("code_complexity", self.analyze_code_complexity),
            ("tech_debt", self.analyze_tech_debt),
            ("documentation", self.analyze_documentation),
            ("security", self.analyze_security),
            ("build_config", self.analyze_build_config),
            ("team_patterns", self.analyze_team_patterns),
        ]

        for name, detector in detectors:
            try:
                detector()
            except Exception as e:
                self.findings.append({
                    "category": name,
                    "severity": "error",
                    "title": f"Detector '{name}' failed",
                    "detail": str(e),
                    "action": "Check detector implementation"
                })

        return self.generate_report()

    # --- Individual Detectors ---

    def analyze_git_history(self):
        """Analyze git history for process friction."""
        try:
            # PR size (lines changed per commit)
            result = subprocess.run(
                ["git", "log", "--since=30 days ago", "--pretty=format:%H", "--shortstat"],
                cwd=self.repo, capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                self._parse_git_shortstats(result.stdout)

            # Merge vs rebase ratio
            merge_commits = subprocess.run(
                ["git", "log", "--since=30 days ago", "--merges", "--oneline"],
                cwd=self.repo, capture_output=True, text=True
            ).stdout.count('\n')
            total_commits = subprocess.run(
                ["git", "log", "--since=30 days ago", "--oneline"],
                cwd=self.repo, capture_output=True, text=True
            ).stdout.count('\n')

            if total_commits > 0 and merge_commits / total_commits > 0.3:
                self.findings.append({
                    "category": "git_history",
                    "severity": "medium",
                    "title": "High merge commit ratio",
                    "detail": f"{merge_commits}/{total_commits} commits are merges ({merge_commits/total_commits:.0%})",
                    "action": "Consider rebase workflow or squash merges to keep history linear"
                })

            # Long-running branches
            branches = subprocess.run(
                ["git", "branch", "-r", "--format=%(refname:short) %(committerdate:relative)"],
                cwd=self.repo, capture_output=True, text=True
            ).stdout.strip().split('\n')
            for b in branches:
                if not b.strip():
                    continue
                parts = b.rsplit(' ', 1)
                if len(parts) == 2 and ('week' in parts[1] or 'month' in parts[1]):
                    self.findings.append({
                        "category": "git_history",
                        "severity": "low",
                        "title": "Stale branch detected",
                        "detail": f"Branch '{parts[0]}' last updated {parts[1]}",
                        "action": "Merge, rebase, or delete stale branch"
                    })

        except subprocess.TimeoutExpired:
            pass

    def _parse_git_shortstats(self, output: str):
        """Parse git shortstat output for PR size metrics."""
        lines = output.strip().split('\n')
        commit_sizes = []
        current = 0
        for line in lines:
            if line.startswith(' '):  # shortstat line
                match = re.search(r'(\d+) insertions?.*?(\d+) deletions?', line)
                if match:
                    insertions = int(match.group(1))
                    deletions = int(match.group(2))
                    commit_sizes.append(insertions + deletions)
        if commit_sizes:
            avg_size = sum(commit_sizes) / len(commit_sizes)
            max_size = max(commit_sizes)
            self.metrics["avg_commit_size"] = round(avg_size)
            self.metrics["max_commit_size"] = max_size
            if avg_size > 500:
                self.findings.append({
                    "category": "git_history",
                    "severity": "high",
                    "title": "Large average commit size",
                    "detail": f"Average {avg_size:.0f} lines changed per commit (max {max_size})",
                    "action": "Break work into smaller, focused commits/PRs"
                })

    def analyze_ci_cd(self):
        """Analyze CI/CD configuration for bottlenecks."""
        ci_files = list(self.repo.rglob(".github/workflows/*.y*ml")) + \
                   list(self.repo.rglob(".gitlab-ci.y*ml")) + \
                   list(self.repo.rglob("azure-pipelines.y*ml")) + \
                   list(self.repo.rglob("Jenkinsfile*"))

        if not ci_files:
            self.findings.append({
                "category": "ci_cd",
                "severity": "high",
                "title": "No CI/CD configuration found",
                "detail": "No GitHub Actions, GitLab CI, Azure Pipelines, or Jenkinsfile detected",
                "action": "Add automated CI pipeline with test, lint, and build stages"
            })
            return

        for ci_file in ci_files:
            content = ci_file.read_text()

            # Check for caching
            if "cache:" not in content and "actions/cache" not in content:
                self.findings.append({
                    "category": "ci_cd",
                    "severity": "medium",
                    "title": "Missing dependency caching",
                    "detail": f"{ci_file.relative_to(self.repo)} has no cache configuration",
                    "action": "Add caching for dependencies (npm, pip, cargo, go modules, docker layers)"
                })

            # Check for parallel jobs
            if "strategy:" not in content and "matrix:" not in content and "parallel:" not in content:
                self.findings.append({
                    "category": "ci_cd",
                    "severity": "low",
                    "title": "No parallelization detected",
                    "detail": f"{ci_file.relative_to(self.repo)} runs sequentially",
                    "action": "Add matrix strategy or parallel jobs for test sharding"
                })

            # Check for timeout configs
            if "timeout-minutes:" not in content:
                self.findings.append({
                    "category": "ci_cd",
                    "severity": "low",
                    "title": "No job timeouts configured",
                    "detail": "Stuck jobs can run indefinitely, wasting resources",
                    "action": "Add timeout-minutes to each job (e.g., 30-60 min)"
                })

            # Check for artifact retention
            if "retention-days:" not in content and "artifact:" in content:
                self.findings.append({
                    "category": "ci_cd",
                    "severity": "low",
                    "title": "No artifact retention policy",
                    "detail": "Artifacts accumulate indefinitely, increasing storage costs",
                    "action": "Add retention-days to artifact uploads (e.g., 7-30 days)"
                })

    def analyze_test_suite(self):
        """Analyze test configuration and patterns."""
        # Detect test frameworks
        test_files = list(self.repo.rglob("test*.py")) + \
                     list(self.repo.rglob("*_test.py")) + \
                     list(self.repo.rglob("test_*.js")) + \
                     list(self.repo.rglob("*.test.ts")) + \
                     list(self.repo.rglob("*.spec.ts"))

        if not test_files:
            self.findings.append({
                "category": "test_suite",
                "severity": "critical",
                "title": "No test files detected",
                "detail": "No recognizable test files found in repository",
                "action": "Add unit/integration tests; start with critical paths"
            })
            return

        # Check for pytest.ini / pyproject.toml test config
        pytest_config = self.repo / "pytest.ini"
        pyproject = self.repo / "pyproject.toml"
        has_pytest_config = pytest_config.exists() or (pyproject.exists() and "[tool.pytest" in pyproject.read_text())

        if not has_pytest_config and any(f.suffix == ".py" for f in test_files):
            self.findings.append({
                "category": "test_suite",
                "severity": "medium",
                "title": "No pytest configuration",
                "detail": "Missing pytest.ini or [tool.pytest] in pyproject.toml",
                "action": "Add pytest config with testpaths, markers, and coverage settings"
            })

        # Check for slow test markers
        slow_tests = 0
        for tf in test_files[:50]:  # sample
            try:
                content = tf.read_text()
                if "slow" in content.lower() and ("@pytest.mark.slow" in content or "skip" in content):
                    slow_tests += 1
            except Exception:
                pass

        if slow_tests > 5:
            self.findings.append({
                "category": "test_suite",
                "severity": "medium",
                "title": "Many skipped/slow tests",
                "detail": f"Found {slow_tests} tests marked as slow or skipped",
                "action": "Investigate and fix slow tests; separate unit/integration test suites"
            })

        # Check for flaky test patterns (retry plugins)
        if pyproject.exists():
            content = pyproject.read_text()
            if "pytest-rerunfailures" not in content and "flaky" not in content:
                self.findings.append({
                    "category": "test_suite",
                    "severity": "low",
                    "title": "No flaky test handling",
                    "detail": "No pytest-rerunfailures or flaky plugin configured",
                    "action": "Add retry logic for known flaky tests; track flakiness metrics"
                })

    def analyze_dependencies(self):
        """Analyze dependency health."""
        # Python
        req_files = list(self.repo.rglob("requirements*.txt")) + \
                    list(self.repo.rglob("pyproject.toml")) + \
                    list(self.repo.rglob("Pipfile")) + \
                    list(self.repo.rglob("poetry.lock"))

        for rf in req_files:
            content = rf.read_text()
            # Check for unpinned dependencies
            unpinned = re.findall(r'^(\w+)[\s=<>!]+[^=\d\n]*$', content, re.MULTILINE)
            unpinned = [p for p in unpinned if p not in ['python', 'platform']]
            if unpinned and len(unpinned) > 3:
                self.findings.append({
                    "category": "dependencies",
                    "severity": "medium",
                    "title": "Unpinned dependencies",
                    "detail": f"{len(unpinned)} dependencies without version constraints in {rf.relative_to(self.repo)}",
                    "action": "Pin all dependencies to exact versions; use pip-tools or poetry lock"
                })

        # Node
        package_json = self.repo / "package.json"
        if package_json.exists():
            try:
                pkg = json.loads(package_json.read_text())
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                unpinned = [k for k, v in deps.items() if not re.match(r'^[\d^~]', v)]
                if len(unpinned) > 5:
                    self.findings.append({
                        "category": "dependencies",
                        "severity": "medium",
                        "title": "Unpinned npm dependencies",
                        "detail": f"{len(unpinned)} packages without version ranges",
                        "action": "Use exact versions or proper semver ranges; run npm audit"
                    })
            except Exception:
                pass

        # Check for vulnerable deps (basic check via known patterns)
        vuln_patterns = [
            (r"lodash@4\.17\.\d+", "lodash < 4.17.21 has prototype pollution"),
            (r"requests@2\.(2[0-4]|[0-9])\.\d+", "requests < 2.25.0 has CVE"),
            (r"django@3\.(0|1)\.\d+", "Django 3.0/3.1 EOL"),
        ]
        for pattern, msg in vuln_patterns:
            for rf in req_files:
                if re.search(pattern, rf.read_text()):
                    self.findings.append({
                        "category": "dependencies",
                        "severity": "high",
                        "title": "Potentially vulnerable dependency",
                        "detail": f"{msg} in {rf.relative_to(self.repo)}",
                        "action": "Upgrade to patched version immediately"
                    })

    def analyze_code_complexity(self):
        """Analyze code complexity hotspots."""
        # Python: use radon if available, else heuristic
        py_files = list(self.repo.rglob("*.py"))
        if py_files:
            large_files = []
            complex_functions = 0

            for pf in py_files[:100]:  # sample
                try:
                    content = pf.read_text()
                    lines = content.count('\n')
                    if lines > 500:
                        large_files.append((str(pf.relative_to(self.repo)), lines))

                    # Heuristic: count nested blocks
                    max_indent = 0
                    for line in content.split('\n'):
                        indent = len(line) - len(line.lstrip())
                        max_indent = max(max_indent, indent)
                    if max_indent > 20:
                        complex_functions += 1
                except Exception:
                    pass

            if large_files:
                self.findings.append({
                    "category": "code_complexity",
                    "severity": "medium",
                    "title": "Large Python files detected",
                    "detail": f"{len(large_files)} files > 500 lines; largest: {max(large_files, key=lambda x: x[1])}",
                    "action": "Refactor large files into smaller modules; extract classes/functions"
                })

            if complex_functions > 10:
                self.findings.append({
                    "category": "code_complexity",
                    "severity": "medium",
                    "title": "Deeply nested code",
                    "detail": f"{complex_functions} files with indentation > 20 spaces",
                    "action": "Extract nested logic into helper functions; use early returns"
                })

    def analyze_tech_debt(self):
        """Scan for technical debt markers."""
        debt_patterns = [
            (r"(TODO|FIXME|HACK|XXX|BUG)", "debt_marker"),
            (r"# type: ignore  # TODO: explain why type checker is wrong here", "type_ignore"),
            (r"@skip|@disabled|pytest\.mark\.skip", "skipped_test"),
            (r"except:|except Exception:|except BaseException:", "bare_except"),
            (r"print\(|console\.log\(|console\.error\(", "debug_logging"),
            (r"sleep\(|time\.sleep\(|Thread\.sleep\(", "hardcoded_wait"),
        ]

        counts = Counter()
        files_with_debt = set()

        for ext in ["*.py", "*.js", "*.ts", "*.go", "*.java", "*.rs"]:
            for f in self.repo.rglob(ext):
                try:
                    content = f.read_text()
                    for pattern, label in debt_patterns:
                        matches = len(re.findall(pattern, content, re.IGNORECASE))
                        if matches:
                            counts[label] += matches
                            files_with_debt.add(str(f.relative_to(self.repo)))
                except Exception:
                    pass

        if counts["debt_marker"] > 20:
            self.findings.append({
                "category": "tech_debt",
                "severity": "medium",
                "title": "High TODO/FIXME count",
                "detail": f"{counts['debt_marker']} debt markers across {len(files_with_debt)} files",
                "action": "Create tickets for high-priority TODOs; remove stale ones"
            })

        if counts["bare_except"] > 5:
            self.findings.append({
                "category": "tech_debt",
                "severity": "high",
                "title": "Bare except clauses",
                "detail": f"{counts['bare_except']} bare except: statements caught",
                "action": "Replace with specific exception types; log the exception"
            })

        if counts["hardcoded_wait"] > 3:
            self.findings.append({
                "category": "tech_debt",
                "severity": "medium",
                "title": "Hardcoded sleeps/waits",
                "detail": f"{counts['hardcoded_wait']} sleep() calls found",
                "action": "Replace with proper synchronization (events, callbacks, async/await)"
            })

    def analyze_documentation(self):
        """Check documentation coverage."""
        # README
        readme = self.repo / "README.md"
        if not readme.exists():
            self.findings.append({
                "category": "documentation",
                "severity": "medium",
                "title": "Missing README.md",
                "detail": "No README at repository root",
                "action": "Add README with project overview, setup, and usage"
            })

        # API docs
        has_docstrings = False
        for py in self.repo.rglob("*.py"):
            try:
                if '"""' in py.read_text()[:500] or "'''" in py.read_text()[:500]:
                    has_docstrings = True
                    break
            except Exception:
                pass

        if not has_docstrings:
            self.findings.append({
                "category": "documentation",
                "severity": "low",
                "title": "Missing module docstrings",
                "detail": "No docstrings found in Python modules",
                "action": "Add module-level docstrings; consider sphinx/pdoc for API docs"
            })

        # Changelog
        changelog = self.repo / "CHANGELOG.md"
        if not changelog.exists():
            changes = list(self.repo.glob("CHANGE*")) + list(self.repo.glob("RELEASE*"))
            if not changes:
                self.findings.append({
                    "category": "documentation",
                    "severity": "low",
                    "title": "No changelog",
                    "detail": "No CHANGELOG.md or RELEASES.md found",
                    "action": "Add CHANGELOG.md following Keep a Changelog format"
                })

    def analyze_security(self):
        """Basic security hygiene checks."""
        # Secrets in code
        secret_patterns = [
            (r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{20,}", "hardcoded_secret"),
            (r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", "private_key"),
            (r"AKIA[0-9A-Z]{16}", "aws_access_key"),
            (r"ghp_[0-9a-zA-Z]{36}", "github_token"),
        ]

        for ext in ["*.py", "*.js", "*.ts", "*.json", "*.yaml", "*.yml", "*.env*"]:
            for f in self.repo.rglob(ext):
                if ".git" in str(f):
                    continue
                try:
                    content = f.read_text()
                    for pattern, label in secret_patterns:
                        if re.search(pattern, content):
                            self.findings.append({
                                "category": "security",
                                "severity": "critical",
                                "title": "Potential secret in code",
                                "detail": f"Pattern '{label}' matched in {f.relative_to(self.repo)}",
                                "action": "Rotate secret immediately; add to .gitignore; use secret scanning"
                            })
                except Exception:
                    pass

        # .gitignore check
        gitignore = self.repo / ".gitignore"
        if gitignore.exists():
            content = gitignore.read_text()
            required = [".env", "*.key", "*.pem", "*.p12", "secrets/", "credentials/"]
            missing = [r for r in required if r not in content]
            if missing:
                self.findings.append({
                    "category": "security",
                    "severity": "high",
                    "title": "Incomplete .gitignore",
                    "detail": f"Missing patterns: {', '.join(missing)}",
                    "action": "Add secret/credential patterns to .gitignore"
                })

    def analyze_build_config(self):
        """Analyze build/configuration files for issues."""
        # Docker
        dockerfiles = list(self.repo.rglob("Dockerfile*"))
        for df in dockerfiles:
            content = df.read_text()
            if "latest" in content and "FROM" in content:
                self.findings.append({
                    "category": "build_config",
                    "severity": "medium",
                    "title": "Using 'latest' tag in Dockerfile",
                    "detail": f"{df.relative_to(self.repo)} pins to mutable 'latest' tag",
                    "action": "Pin to specific version digest (e.g., python:3.12-slim@sha256:...)"
                })

            if "USER" not in content:
                self.findings.append({
                    "category": "build_config",
                    "severity": "medium",
                    "title": "No USER directive in Dockerfile",
                    "detail": "Container runs as root by default",
                    "action": "Add non-root USER; use distroless or alpine base"
                })

        # Python packaging
        pyproject = self.repo / "pyproject.toml"
        if pyproject.exists():
            content = pyproject.read_text()
            if "[build-system]" not in content:
                self.findings.append({
                    "category": "build_config",
                    "severity": "medium",
                    "title": "Missing build-system in pyproject.toml",
                    "detail": "Modern packaging requires [build-system] section",
                    "action": "Add [build-system] with requires = ['setuptools>=61', 'wheel']"
                })

    def analyze_team_patterns(self):
        """Analyze team collaboration patterns from git."""
        try:
            # Author concentration
            authors = subprocess.run(
                ["git", "log", "--since=90 days ago", "--pretty=format:%an"],
                cwd=self.repo, capture_output=True, text=True
            ).stdout.strip().split('\n')

            if authors and authors[0]:
                author_counts = Counter(authors)
                total = len(authors)
                top_author_pct = author_counts.most_common(1)[0][1] / total

                if top_author_pct > 0.7 and total > 20:
                    self.findings.append({
                        "category": "team_patterns",
                        "severity": "medium",
                        "title": "Knowledge concentration",
                        "detail": f"Top author wrote {top_author_pct:.0%} of commits ({author_counts.most_common(1)[0][1]}/{total})",
                        "action": "Encourage pair programming; cross-train; distribute ownership"
                    })

            # Commit message quality
            messages = subprocess.run(
                ["git", "log", "--since=30 days ago", "--pretty=format:%s"],
                cwd=self.repo, capture_output=True, text=True
            ).stdout.strip().split('\n')

            poor_messages = sum(1 for m in messages if len(m) < 10 or m.lower() in ['fix', 'update', 'wip', 'changes'])
            if messages and poor_messages / len(messages) > 0.3:
                self.findings.append({
                    "category": "team_patterns",
                    "severity": "low",
                    "title": "Low-quality commit messages",
                    "detail": f"{poor_messages}/{len(messages)} commits have vague messages",
                    "action": "Adopt conventional commits; enforce via commitlint/husky"
                })

        except Exception:
            pass

    # --- Report Generation ---

    def generate_report(self) -> dict[str, Any]:
        """Generate final report with summary and prioritized findings."""
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "error": 4}
        sorted_findings = sorted(self.findings, key=lambda f: severity_order.get(f["severity"], 5))

        by_category = Counter(f["category"] for f in self.findings)
        by_severity = Counter(f["severity"] for f in self.findings)

        # Top 3 actionable items
        actionable = [f for f in sorted_findings if f["severity"] in ("critical", "high")]
        top_actions = actionable[:3]

        return {
            "repo": str(self.repo),
            "scan_time": datetime.now().isoformat(),
            "summary": {
                "total_findings": len(self.findings),
                "by_severity": dict(by_severity),
                "by_category": dict(by_category),
                "metrics": self.metrics,
            },
            "top_actions": [
                {"title": f["title"], "detail": f["detail"], "action": f["action"]}
                for f in top_actions
            ],
            "findings": sorted_findings,
        }


def main():
    repo_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    detector = PainPointDetector(repo_path)
    report = detector.run_all()

    # Print human-readable summary
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG
# print(...)  # DEBUG

    if report['top_actions']:
        print("\n🔴 TOP PRIORITY ACTIONS:")
        for i, a in enumerate(report['top_actions'], 1):
            print(f"  {i}. {a['title']}")
            print(f"     → {a['detail']}")
            print(f"     ✓ {a['action']}")

    print("\n📋 ALL FINDINGS:")
    for f in report['findings']:
        sev_emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢", "error": "⚪"}
        print(f"  {sev_emoji.get(f['severity'], '⚪')} [{f['category']}] {f['title']}")
        print(f"     {f['detail']}")
        print(f"     → {f['action']}")

    # Write JSON report
    out_file = repo_path / "pain_point_report.json"
    out_file.write_text(json.dumps(report, indent=2))
    print(f"\n📄 Full JSON report saved to: {out_file}")


if __name__ == "__main__":
    main()