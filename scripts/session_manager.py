#!/usr/bin/env python3
"""
Session Manager — Optimize and iterate development sessions.
Captures context, runs health checks, manages dotfiles, tracks progress.
Run: python scripts/session_manager.py <command>
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


class SessionManager:
    def __init__(self):
        self.workspace = Path.home() / "cc-work"
        self.dotfiles = self.workspace / "dotfiles"
        self.session_file = self.workspace / ".session_state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if self.session_file.exists():
            try:
                return json.loads(self.session_file.read_text())
            except:
                pass
        return {
            "created": datetime.now().isoformat(),
            "last_sync": None,
            "tasks_completed": [],
            "files_changed": [],
            "commands_run": [],
            "health_checks": [],
        }

    def _save_state(self):
        self.session_file.write_text(json.dumps(self.state, indent=2))

    def log_command(self, cmd: str, success: bool, output: str = ""):
        self.state["commands_run"].append({
            "time": datetime.now().isoformat(),
            "cmd": cmd,
            "success": success,
            "output_lines": len(output.splitlines()) if output else 0,
        })
        self._save_state()

    def log_file_change(self, path: str, action: str):
        self.state["files_changed"].append({
            "time": datetime.now().isoformat(),
            "path": path,
            "action": action,
        })
        self._save_state()

    def log_task(self, task: str):
        if task not in self.state["tasks_completed"]:
            self.state["tasks_completed"].append(task)
            self._save_state()

    # --- Commands ---

    def health_check(self) -> dict:
        """Run comprehensive workspace health check."""
        checks = []

        # Git status
        for repo in [self.workspace, self.dotfiles]:
            if (repo / ".git").exists():
                result = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True)
                checks.append({
                    "name": f"git:{repo.name}",
                    "clean": result.stdout.strip() == "",
                    "details": result.stdout.strip() or "clean",
                })

        # Dotfiles sync status
        checks.append({
            "name": "dotfiles:sync",
            "clean": self.state.get("last_sync") is not None,
            "details": f"Last sync: {self.state.get('last_sync', 'never')}",
        })

        # Key files exist (check both workspace and dotfiles)
        key_files = [
            "PROBLEMS_SOLVED.md",
            "COMPREHENSIVE_PROJECT_LOG.md",
            "PHONE_FIRST_RECOMMENDATIONS.md",
            "scripts/math_solver.py",
            "scripts/live_suggest.py",
            "scripts/pain_point_detector.py",
            "scripts/auto_rectifier.py",
            "mobile_llm_inference.py",
        ]
        missing = []
        for f in key_files:
            ws_path = self.workspace / f
            df_path = self.dotfiles / f
            home_path = Path.home() / f
            if not ws_path.exists() and not df_path.exists() and not home_path.exists():
                missing.append(f)
        # Check .zshrc separately (in home)
        if not (Path.home() / ".zshrc").exists():
            missing.append(".zshrc")
        checks.append({
            "name": "files:key",
            "clean": len(missing) == 0,
            "details": f"Missing: {missing}" if missing else "All present",
        })

        # Python syntax check on scripts
        for script in self.workspace.glob("scripts/*.py"):
            result = subprocess.run(["python", "-m", "py_compile", str(script)], capture_output=True)
            checks.append({
                "name": f"syntax:{script.name}",
                "clean": result.returncode == 0,
                "details": result.stderr.decode()[:100] if result.returncode else "OK",
            })

        # Skills installed
        skills_dir = Path.home() / ".claude" / "skills"
        installed = [d.name for d in skills_dir.iterdir() if d.is_dir()] if skills_dir.exists() else []
        checks.append({
            "name": "skills:installed",
            "clean": len(installed) > 0,
            "details": f"{len(installed)} skills: {', '.join(installed)}",
        })

        self.state["health_checks"].append({
            "time": datetime.now().isoformat(),
            "checks": checks,
        })
        self._save_state()

        return {"checks": checks, "summary": f"{sum(1 for c in checks if c['clean'])}/{len(checks)} passing"}

    def sync_dotfiles(self, direction: str = "push") -> dict:
        """Sync dotfiles: push (workspace→dotfiles) or pull (dotfiles→workspace)."""
        if direction == "push":
            result = subprocess.run([str(self.dotfiles / "sync.sh")], capture_output=True, text=True)
            self.state["last_sync"] = datetime.now().isoformat()
        else:
            result = subprocess.run([str(self.dotfiles / "apply.sh")], capture_output=True, text=True)

        self._save_state()
        return {"success": result.returncode == 0, "output": result.stdout}

    def auto_commit(self, message: str = None) -> dict:
        """Auto-commit changes in workspace and dotfiles."""
        if not message:
            message = f"chore: auto-commit {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        results = {}
        for repo, name in [(self.workspace, "workspace"), (self.dotfiles, "dotfiles")]:
            if not (repo / ".git").exists():
                continue
            # Check for changes
            status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True)
            if status.stdout.strip():
                subprocess.run(["git", "add", "-A"], cwd=repo)
                commit = subprocess.run(["git", "commit", "-m", message], cwd=repo, capture_output=True, text=True)
                results[name] = {"committed": commit.returncode == 0, "output": commit.stdout}
            else:
                results[name] = {"committed": False, "output": "No changes"}

        return results

    def session_summary(self) -> dict:
        """Generate session summary for continuation."""
        duration = (datetime.now() - datetime.fromisoformat(self.state["created"])).total_seconds() / 60
        return {
            "session_duration_minutes": round(duration, 1),
            "commands_run": len(self.state["commands_run"]),
            "files_changed": len(self.state["files_changed"]),
            "tasks_completed": self.state["tasks_completed"],
            "last_health_check": self.state["health_checks"][-1] if self.state["health_checks"] else None,
            "last_sync": self.state.get("last_sync"),
        }

    def create_continuation_prompt(self) -> str:
        """Create a prompt to continue this session in a new conversation."""
        summary = self.session_summary()
        health = self.health_check()

        prompt = f"""# Session Continuation Prompt

## Session Summary
- Duration: {summary['session_duration_minutes']} min
- Commands: {summary['commands_run']}
- Files changed: {summary['files_changed']}
- Tasks completed: {', '.join(summary['tasks_completed']) or 'none'}

## Health Status
{health['summary']}

## Key Files Created/Modified
{chr(10).join(f"- {f['path']} ({f['action']})" for f in self.state['files_changed'][-10:])}

## Next Recommended Actions
1. Run health check: `python scripts/session_manager.py health`
2. Sync dotfiles: `python scripts/session_manager.py sync push`
3. Continue with: [your next task]

## Workspace State
- Workspace: {self.workspace}
- Dotfiles: {self.dotfiles} (git: {os.path.exists(self.dotfiles / '.git')})
"""
        return prompt


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Session Manager — Optimize dev sessions")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("health", help="Run workspace health check")
    sub.add_parser("summary", help="Show session summary")
    sub.add_parser("continue-prompt", help="Generate continuation prompt for new session")

    p_sync = sub.add_parser("sync", help="Sync dotfiles")
    p_sync.add_argument("direction", choices=["push", "pull"], default="push", nargs="?")

    p_commit = sub.add_parser("commit", help="Auto-commit changes")
    p_commit.add_argument("-m", "--message", help="Commit message")

    p_log = sub.add_parser("log", help="Log a command/file change")
    p_log.add_argument("--cmd", help="Command to log")
    p_log.add_argument("--file", help="File changed")
    p_log.add_argument("--action", help="Action (create/modify/delete)")
    p_log.add_argument("--success", type=bool, default=True)

    p_task = sub.add_parser("task", help="Log completed task")
    p_task.add_argument("name", help="Task name")

    args = parser.parse_args()
    mgr = SessionManager()

    if args.cmd == "health":
        result = mgr.health_check()
        print(json.dumps(result, indent=2))

    elif args.cmd == "summary":
        print(json.dumps(mgr.session_summary(), indent=2))

    elif args.cmd == "continue-prompt":
        print(mgr.create_continuation_prompt())

    elif args.cmd == "sync":
        result = mgr.sync_dotfiles(args.direction)
        print(json.dumps(result, indent=2))

    elif args.cmd == "commit":
        result = mgr.auto_commit(args.message)
        print(json.dumps(result, indent=2))

    elif args.cmd == "log":
        if args.cmd:
            mgr.log_command(args.cmd, args.success)
        if args.file:
            mgr.log_file_change(args.file, args.action or "modify")
        print("Logged")

    elif args.cmd == "task":
        mgr.log_task(args.name)
        print(f"Logged task: {args.name}")


if __name__ == "__main__":
    main()