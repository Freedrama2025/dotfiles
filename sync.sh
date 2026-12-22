#!/usr/bin/env bash
# Dotfiles Sync — Capture current workspace settings to dotfiles repo
# Run: ~/cc-work/dotfiles/sync.sh

set -euo pipefail

DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="/data/data/com.termux/files/home"

echo "📦 Syncing workspace settings to dotfiles..."

# --- Shell Config ---
echo "  → ~/.zshrc"
cp "$HOME_DIR/.zshrc" "$DOTFILES_DIR/zshrc" 2>/dev/null || true

# --- Mobile Dev Config ---
echo "  → ~/.config/mobile-dev/"
mkdir -p "$DOTFILES_DIR/config/mobile-dev"
cp -r "$HOME_DIR/.config/mobile-dev/"* "$DOTFILES_DIR/config/mobile-dev/" 2>/dev/null || true

# --- Phone Domain Modeling Skill ---
echo "  → ~/.claude/skills/phone-domain-modeling/"
mkdir -p "$DOTFILES_DIR/claude/skills/phone-domain-modeling"
cp -r "$HOME_DIR/.claude/skills/phone-domain-modeling/"* "$DOTFILES_DIR/claude/skills/phone-domain-modeling/" 2>/dev/null || true

# --- Custom Scripts ---
echo "  → ~/cc-work/scripts/"
mkdir -p "$DOTFILES_DIR/scripts"
cp "$HOME_DIR/cc-work/scripts/"*.py "$DOTFILES_DIR/scripts/" 2>/dev/null || true

# --- Key Documentation ---
echo "  → PHONE_FIRST_RECOMMENDATIONS.md"
cp "$HOME_DIR/cc-work/PHONE_FIRST_RECOMMENDATIONS.md" "$DOTFILES_DIR/" 2>/dev/null || true

echo "  → COMPREHENSIVE_PROJECT_LOG.md"
cp "$HOME_DIR/cc-work/COMPREHENSIVE_PROJECT_LOG.md" "$DOTFILES_DIR/" 2>/dev/null || true

echo "  → PROBLEMS_SOLVED.md"
cp "$HOME_DIR/cc-work/PROBLEMS_SOLVED.md" "$DOTFILES_DIR/" 2>/dev/null || true

# --- CLAUDE.md (project) ---
echo "  → CLAUDE.md"
cp "$HOME_DIR/cc-work/CLAUDE.md" "$DOTFILES_DIR/CLAUDE.md" 2>/dev/null || true

# --- HOWTO.md (complete setup guide) ---
echo "  → HOWTO.md"
cp "$HOME_DIR/cc-work/HOWTO.md" "$DOTFILES_DIR/HOWTO.md" 2>/dev/null || true

# --- Demo Factory Scripts (reference) ---
echo "  → demo-feature-factory/scripts/"
mkdir -p "$DOTFILES_DIR/demo-scripts"
cp "$HOME_DIR/demo-feature-factory/scripts/"*.py "$DOTFILES_DIR/demo-scripts/" 2>/dev/null || true

echo ""
echo "✅ Sync complete. Dotfiles updated at: $DOTFILES_DIR"
echo ""
echo "To commit and push:"
echo "  cd $DOTFILES_DIR && git add -A && git commit -m 'chore: sync workspace settings' && git push"