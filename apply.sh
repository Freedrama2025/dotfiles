#!/usr/bin/env bash
# Dotfiles Apply — Restore settings from dotfiles to current workspace
# Run: ~/cc-work/dotfiles/apply.sh

set -euo pipefail

DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="/data/data/com.termux/files/home"

echo "🔧 Applying dotfiles to workspace..."

# --- Shell Config ---
echo "  → ~/.zshrc"
cp "$DOTFILES_DIR/zshrc" "$HOME_DIR/.zshrc"

# --- Mobile Dev Config ---
echo "  → ~/.config/mobile-dev/"
mkdir -p "$HOME_DIR/.config/mobile-dev"
cp -r "$DOTFILES_DIR/config/mobile-dev/"* "$HOME_DIR/.config/mobile-dev/" 2>/dev/null || true

# --- Phone Domain Modeling Skill ---
echo "  → ~/.claude/skills/phone-domain-modeling/"
mkdir -p "$HOME_DIR/.claude/skills/phone-domain-modeling"
cp -r "$DOTFILES_DIR/claude/skills/phone-domain-modeling/"* "$HOME_DIR/.claude/skills/phone-domain-modeling/" 2>/dev/null || true

# --- Custom Scripts ---
echo "  → ~/cc-work/scripts/"
mkdir -p "$HOME_DIR/cc-work/scripts"
cp "$DOTFILES_DIR/scripts/"*.py "$HOME_DIR/cc-work/scripts/" 2>/dev/null || true

# --- Key Documentation ---
echo "  → PHONE_FIRST_RECOMMENDATIONS.md"
cp "$DOTFILES_DIR/PHONE_FIRST_RECOMMENDATIONS.md" "$HOME_DIR/cc-work/" 2>/dev/null || true

echo "  → COMPREHENSIVE_PROJECT_LOG.md"
cp "$DOTFILES_DIR/COMPREHENSIVE_PROJECT_LOG.md" "$HOME_DIR/cc-work/" 2>/dev/null || true

echo "  → PROBLEMS_SOLVED.md"
cp "$DOTFILES_DIR/PROBLEMS_SOLVED.md" "$HOME_DIR/cc-work/" 2>/dev/null || true

# --- CLAUDE.md (project) ---
echo "  → CLAUDE.md"
cp "$DOTFILES_DIR/CLAUDE.md" "$HOME_DIR/cc-work/" 2>/dev/null || true

# --- Install zsh-autosuggestions if missing ---
if [[ ! -d "$HOME_DIR/.zsh/zsh-autosuggestions" ]]; then
    echo "  → Installing zsh-autosuggestions..."
    git clone https://github.com/zsh-users/zsh-autosuggestions "$HOME_DIR/.zsh/zsh-autosuggestions" 2>/dev/null || true
fi

# --- Source zshrc ---
echo ""
echo "✅ Apply complete. Reloading shell config..."
echo "Run: source ~/.zshrc"