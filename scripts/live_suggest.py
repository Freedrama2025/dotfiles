#!/usr/bin/env python3
"""
Live Suggestion Engine for Phone-First Dev
Monitors shell history and context, provides real-time suggestions via Termux notifications.
Run in background: python scripts/live_suggest.py --daemon
"""

import json
import os
import re
import sys
import time
import subprocess
from pathlib import Path
from typing import Generator
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("Install: pip install watchdog")
    sys.exit(1)


RECOMMENDATIONS_FILE = Path.home() / "cc-work" / "PHONE_FIRST_RECOMMENDATIONS.md"
CONFIG_DIR = Path.home() / ".config" / "mobile-dev"
CACHE_FILE = CONFIG_DIR / "suggestion_cache.json"
HISTORY_FILES = [
    Path.home() / ".zsh_history",
    Path.home() / ".bash_history",
    Path.home() / ".fish_history",
]


class SuggestionEngine:
    def __init__(self):
        self.recommendations = self._load_recommendations()
        self.cache = self._load_cache()
        self.last_suggestion_time = 0
        self.cooldown = 30  # seconds between notifications

    def _load_recommendations(self) -> list[dict]:
        """Parse PHONE_FIRST_RECOMMENDATIONS.md for actionable items."""
        if not RECOMMENDATIONS_FILE.exists():
            return []

        content = RECOMMENDATIONS_FILE.read_text()
        items = []

        # Extract table rows with recommendations
        for match in re.finditer(r'\|\s*(\d+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|', content):
            num, rec, status, priority, notes = match.groups()
            items.append({
                "id": int(num),
                "text": rec.strip(),
                "status": status.strip(),
                "priority": priority.strip(),
                "notes": notes.strip(),
            })
        return items

    def _load_cache(self) -> dict:
        if CACHE_FILE.exists():
            try:
                return json.loads(CACHE_FILE.read_text())
            except Exception:
                pass
        return {"shown": [], "dismissed": []}

    def _save_cache(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(self.cache))

    def get_contextual_suggestions(self, current_cmd: str = "", cwd: str = "") -> list[dict]:
        """Get suggestions relevant to current context."""
        suggestions = []
        now = time.time()

        # Cooldown check
        if now - self.last_suggestion_time < self.cooldown:
            return []

        # Match based on current command
        cmd_lower = current_cmd.lower()
        cwd_lower = cwd.lower()

        for item in self.recommendations:
            if item["id"] in self.cache["dismissed"]:
                continue

            # Skip completed
            if "✅" in item["status"] or "Done" in item["status"]:
                continue

            # Score relevance
            score = 0
            text_lower = item["text"].lower()
            notes_lower = item["notes"].lower()

            # Command matching
            if any(word in text_lower for word in cmd_lower.split() if len(word) > 3):
                score += 3
            if any(word in notes_lower for word in cmd_lower.split() if len(word) > 3):
                score += 2

            # Directory/context matching
            if "template" in cwd_lower and "template" in text_lower:
                score += 5
            if "tui" in cwd_lower and "tui" in text_lower:
                score += 5
            if "llm" in cwd_lower and ("llm" in text_lower or "model" in text_lower):
                score += 5
            if "bootstrap" in cwd_lower and "bootstrap" in text_lower:
                score += 5

            # Priority boost
            if "Critical" in item["priority"]:
                score += 3
            elif "High" in item["priority"]:
                score += 2

            if score >= 3:
                suggestions.append({**item, "score": score})

        # Sort by score, limit
        suggestions.sort(key=lambda x: -x["score"])
        return suggestions[:3]

    def send_notification(self, title: str, body: str):
        """Send Termux notification."""
        try:
            subprocess.run([
                "termux-notification",
                "--title", title,
                "--content", body,
                "--priority", "high",
                "--ongoing", "false"
            ], check=False, capture_output=True)
        except Exception:
            pass

    def suggest_for_command(self, cmd: str, cwd: str = ""):
        """Main entry: called when user runs a command."""
        suggestions = self.get_contextual_suggestions(cmd, cwd)
        if not suggestions:
            return

        # Pick top suggestion
        top = suggestions[0]
        self.last_suggestion_time = time.time()

        body = f"#{top['id']}: {top['text']}\n{top['notes'][:80]}..."
        self.send_notification("💡 Mobile-Dev Suggestion", body)

        # Track shown
        if top["id"] not in self.cache["shown"]:
            self.cache["shown"].append(top["id"])
            self._save_cache()

    def dismiss(self, rec_id: int):
        """User dismissed a suggestion."""
        self.cache["dismissed"].append(rec_id)
        self._save_cache()


class HistoryWatcher(FileSystemEventHandler):
    def __init__(self, engine: SuggestionEngine):
        self.engine = engine
        self.last_pos = {}

    def on_modified(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)
        if path.name not in [".zsh_history", ".bash_history", ".fish_history"]:
            return

        # Read new lines
        try:
            with open(path) as f:
                content = f.read()

            last_pos = self.last_pos.get(path, 0)
            new_content = content[last_pos:]
            self.last_pos[path] = len(content)

            # Parse last command
            lines = new_content.strip().split('\n')
            for line in lines:
                # zsh: `: 1234567890:0;command`
                # bash: `command`
                # fish: `- cmd: command`
                cmd = self._extract_command(line)
                if cmd:
                    cwd = os.getcwd()
                    self.engine.suggest_for_command(cmd, cwd)

        except Exception:
            pass

    def _extract_command(self, line: str) -> str:
        line = line.strip()
        if not line:
            return ""

        # zsh extended history
        if line.startswith(": "):
            parts = line.split(";", 1)
            if len(parts) == 2:
                return parts[1].strip()

        # fish history
        if line.startswith("- cmd: "):
            return line[7:].strip()

        # bash/fish simple
        return line


def run_daemon():
    """Run as background daemon watching history files."""
    engine = SuggestionEngine()
    observer = Observer()
    watcher = HistoryWatcher(engine)

    for hist_file in HISTORY_FILES:
        if hist_file.exists():
            observer.schedule(watcher, str(hist_file.parent), recursive=False)
            # Set initial position
            with open(hist_file) as f:
                watcher.last_pos[hist_file] = len(f.read())

    observer.start()
    print(f"Live suggestion daemon started. Watching {len(watcher.last_pos)} history files.")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Live suggestion engine")
    parser.add_argument("--daemon", action="store_true", help="Run as background daemon")
    parser.add_argument("--test", help="Test suggestion for command")
    parser.add_argument("--dismiss", type=int, help="Dismiss suggestion by ID")

    args = parser.parse_args()

    engine = SuggestionEngine()

    if args.daemon:
        run_daemon()
    elif args.test:
        suggestions = engine.get_contextual_suggestions(args.test, os.getcwd())
        for s in suggestions:
            print(f"#{s['id']} [{s['priority']}] {s['text']} — {s['notes']}")
    elif args.dismiss:
        engine.dismiss(args.dismiss)
        print(f"Dismissed suggestion #{args.dismiss}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()