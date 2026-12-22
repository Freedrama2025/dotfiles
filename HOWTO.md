# Phone-First Dev Workspace — Complete Setup Guide

> **One document to rule them all.** Run this in a fresh Termux session and you're ready to code.

---

## 1. Fresh Termux Install (Run Once)

```bash
# Install Termux from F-Droid (NOT Play Store)
# Then run:
pkg update -y && pkg install -y git zsh fzf lsd bat fd ripgrep lazygit termux-api python nodejs rust gh proot-distro

# Install zsh-autosuggestions
git clone https://github.com/zsh-users/zsh-autosuggestions ~/.zsh/zsh-autosuggestions

# Install proot-distro Debian
proot-distro install debian

# Inside Debian: install dev tools
proot-distro login debian -- bash -c "
  apt update && apt install -y \
    build-essential python3 python3-pip python3-venv \
    postgresql-client redis-tools \
    docker.io docker-buildx \
    kubectl helm kustomize \
    terraform cosign syft trivy \
    cmake pkg-config libssl-dev
"

# Python packages (global)
pip install --upgrade pip
pip install textual watchdog llama-cpp-python cookiecutter

# GitHub CLI auth
gh auth login
```

---

## 2. Clone & Restore Workspace (Every New Session)

```bash
# Clone your dotfiles repo (replace with your GitHub URL)
git clone https://github.com/YOUR_USERNAME/dotfiles.git ~/cc-work/dotfiles

# Apply all settings
~/cc-work/dotfiles/apply.sh

# Start zsh and reload config
zsh
source ~/.zshrc
```

**That's it.** You now have:
- All aliases (`md`, `gco`, `tf`, `k`, `pytestv`, `lg`, etc.)
- Live suggestion engine (`live_suggest.py` daemon)
- Phone-domain-modeling skill
- Math solver, session manager, pain detector, auto rectifier
- Mobile LLM inference ready

---

## 3. Create a New Project

```bash
# Generate from template
pipx run mobile-dev-template my-api
cd my-api

# Or manually:
cookiecutter ~/cc-work/mobile-dev-template

# Bootstrap phone environment
./bootstrap_phone.sh

# Start coding
source ~/.zshrc
mobile-dev init
```

---

## 4. Daily Commands (Muscle Memory)

| Command | What It Does |
|---------|--------------|
| `md` | `mobile-dev` main TUI |
| `mdt` | Run tests (SQLite, fast) |
| `mdl` | View remote logs via kubectl |
| `mdk` | K8s dashboard (pods, rollouts) |
| `mdd` | Trigger ArgoCD deploy |
| `gco` | `git checkout` |
| `gcb` | `git checkout -b` |
| `gcm` | `git commit -m` |
| `gps` | `git push` |
| `gpl` | `git pull` |
| `tf` | `terraform` |
| `k` | `kubectl` |
| `dc` | `docker compose` |
| `pytestv` | `pytest -v --tb=short` |
| `ls` | `lsd -la` |
| `cat` | `bat` |
| `find` | `fd` |
| `grep` | `rg` |

---

## 5. On-Phone Development Loop

```bash
# 1. Edit code
nvim src/routes/auth.py

# 2. Run tests locally (SQLite, no external deps)
pytest tests/ -v

# 3. Lint & type check (fast on ARM)
ruff check src/ tests/
mypy src/

# 4. Commit with conventional messages
gcm "feat(auth): add token rotation"

# 5. Push & trigger CI (Docker, PG, K8s happen in cloud)
gps
gh workflow run ci

# 6. Watch deploy
mdk  # or: kubectl get pods -n production -w
```

---

## 6. Off-Phone (CI/CD) — What Runs in GitHub Actions

| Stage | What Happens |
|-------|--------------|
| `lint-and-test` | Ruff, MyPy, pytest (SQLite) |
| `integration-tests` | PostgreSQL + Redis containers, full test suite |
| `build-and-push` | Multi-stage Docker → GHCR, SBOM (Syft) |
| `sign-and-attest` | Cosign keyless signing |
| `deploy-staging` | ArgoCD sync to staging namespace |
| `deploy-production` | Flagger canary → progressive rollout |

---

## 7. Mobile LLM (Offline AI Pair Programmer)

```bash
# Download model (one-time, ~2.3GB)
python -m mobile_llm_inference --download phi-3-mini

# Single prompt
python -m mobile_llm_inference -p "optimize this SQL query: SELECT * FROM users WHERE..."

# Chat mode
python -m mobile_llm_inference --chat

# Interactive (Ctrl+C to exit)
python -m mobile_llm_inference --interactive
```

**Models that fit on phone (6GB RAM):**
- `phi-3-mini` (3.8B, 2.3GB) — best general
- `phi-3.5-mini` (3.8B, 2.3GB) — better reasoning
- `qwen2.5-0.5b` (0.5B, 0.4GB) — tiny, fast
- `qwen2.5-1.5b` (1.5B, 1.0GB) — balanced
- `gemma-2-2b` (2B, 1.3GB) — Google, good coding
- `smollm2-1.7b` (1.7B, 1.1GB) — HuggingFace

---

## 8. Live Suggestions (Real-time Tips)

```bash
# Start daemon (runs in background)
python ~/cc-work/scripts/live_suggest.py --daemon &

# Test manually
python ~/cc-work/scripts/live_suggest.py --test "git commit"

# Dismiss a suggestion
python ~/cc-work/scripts/live_suggest.py --dismiss 3
```

**Auto-starts via `.zshrc` precmd hook** — watches your command history and suggests relevant recommendations from `PHONE_FIRST_RECOMMENDATIONS.md`.

---

## 9. Pain Detection & Auto-Fix

```bash
# Scan repo for friction points
python ~/cc-work/scripts/pain_point_detector.py .

# Auto-fix (dry-run first)
python ~/cc-work/scripts/auto_rectifier.py . --dry-run
python ~/cc-work/scripts/auto_rectifier.py . --apply
```

**Detectors (10):** Git history, CI/CD, Tests, Dependencies, Complexity, Tech debt, Docs, Security, Build config, Team patterns
**Fixers (15):** Pre-commit hooks, commit template, CI caching, timeouts, pinned deps, pyproject, Docker latest→digest, non-root USER, .gitignore secrets, history scan, bare excepts, debug prints, type ignores, pytest config, README/CHANGELOG

---

## 10. Session Persistence (Never Lose State)

```bash
# Before logout: sync current state to dotfiles
cd ~/cc-work && ~/cc-work/dotfiles/sync.sh
cd ~/cc-work/dotfiles && git add -A && git commit -m "chore: sync $(date +%F)" && git push

# In new session: restore
cd ~/cc-work && ~/cc-work/dotfiles/apply.sh && zsh -c "source ~/.zshrc"
```

**What gets synced:**
- `~/.zshrc` (aliases, functions, hooks)
- `~/.config/mobile-dev/` (TUI config, suggestion cache)
- `~/.claude/skills/phone-domain-modeling/` (custom skill)
- `~/cc-work/scripts/` (all automation scripts)
- Key docs: `PHONE_FIRST_RECOMMENDATIONS.md`, `COMPREHENSIVE_PROJECT_LOG.md`, `PROBLEMS_SOLVED.md`, `CLAUDE.md`

---

## 11. Key Files Reference

| File | Purpose |
|------|---------|
| `~/cc-work/dotfiles/apply.sh` | Restore settings to new workspace |
| `~/cc-work/dotfiles/sync.sh` | Capture settings from current workspace |
| `~/cc-work/scripts/session_manager.py` | Health checks, auto-commit, continuation prompts |
| `~/cc-work/scripts/math_solver.py` | 7 math solvers (LP, graph, FFT, Bayes, GD, DFT, entropy) |
| `~/cc-work/scripts/live_suggest.py` | Real-time contextual suggestions |
| `~/cc/work/scripts/pain_point_detector.py` | Repo friction scanner |
| `~/cc-work/scripts/auto_rectifier.py` | Auto-fix detected issues |
| `~/cc-work/mobile_llm_inference.py` | On-phone LLM via llama.cpp |
| `~/cc-work/mobile-dev-template/` | Cookiecutter project template |
| `~/.config/mobile-dev/config.yaml` | TUI + GitHub + K8s config |
| `PHONE_FIRST_RECOMMENDATIONS.md` | 35+ recommendations, daily review template |
| `COMPREHENSIVE_PROJECT_LOG.md` | Complete project history |
| `PROBLEMS_SOLVED.md` | 22 technical problems + solutions |

---

## 12. Troubleshooting

| Problem | Fix |
|---------|-----|
| `setopt: command not found` | You're in bash. Run `zsh` first. |
| `zsh-autosuggestions` errors | Re-clone: `rm -rf ~/.zsh/zsh-autosuggestions && git clone https://github.com/zsh-users/zsh-autosuggestions ~/.zsh/zsh-autosuggestions` |
| `termux-wake-lock` fails | `pkg install termux-api` |
| `proot-distro` not found | `pkg install proot-distro` |
| Docker permission denied | Inside proot: `apt install docker.io && usermod -aG docker $USER` |
| `gh auth status` fails | `gh auth login` |
| Math solver FFT needs numpy | `pip install numpy` (optional, has pure-Python fallback) |

---

## 13. Architecture Decisions (ADRs)

| ADR | Decision |
|-----|----------|
| 0001 | Termux (F-Droid) + proot-distro Debian as baseline |
| 0002 | Cookiecutter for templates (not Copier) |
| 0003 | Textual TUI (not Blessed/Urwid) |
| 0004 | GitHub Actions for CI (free, OIDC, supply chain) |
| 0005 | ArgoCD + Flagger for progressive delivery |
| 0006 | llama.cpp + Phi-3/Qwen for on-phone LLM |
| 0007 | SQLite for local tests, PG/Redis in CI only |
| 0008 | PBKDF2-SHA256 (600k) not bcrypt (no Rust on ARM) |

---

## 14. Quick Reference Card

```
NEW SESSION CHECKLIST:
☐ git clone dotfiles
☐ ~/cc-work/dotfiles/apply.sh
☐ zsh && source ~/.zshrc
☐ gh auth status (login if needed)
☐ mobile-dev init
☐ pytest tests/ -v
☐ Start coding
```

```
BEFORE LOGOUT:
☐ ~/cc-work/dotfiles/sync.sh
☐ cd ~/cc-work/dotfiles && git add -A && git commit -m "sync" && git push
```

---

## 15. Links

- **Dotfiles Repo:** https://github.com/YOUR_USERNAME/dotfiles
- **Template Repo:** https://github.com/YOUR_USERNAME/mobile-dev-template
- **Demo Auth Repo:** https://github.com/YOUR_USERNAME/demo-feature-factory
- **Course:** "Phone-First DevOps" (8 modules, ~4hr)
- **Skills:** `npx skills add k-dense-ai/scientific-agent-skills@pymc` etc.

---

*Generated: 2026-12-22 | Keep this file in `~/cc-work/HOWTO.md` and sync to dotfiles*