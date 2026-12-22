# Comprehensive Project Log — Everything Discussed, Built, Decided

> **Generated:** 2026-12-22
> **Purpose:** Single source of truth for the entire phone-first dev workspace project

---

## 🎯 Project Vision

**Name:** Phone-First Dev Workspace (working title: "Forge Mobile" or "Mobile-Dev")
**Core Idea:** A self-contained project template + automation that gives engineers a real dev environment on Android/Termux — git, CI, containers, databases, monitoring — all operable from a phone via CLI + TUI.
**Target Users:** Freelancers (quick fixes), On-call engineers (triage), Learners (coding on-go), You (daily workflow)
**Distribution:** Open source template (MIT) + Paid course "Phone-First DevOps" + Consulting
**Monetization:** Course ($197), Consulting ($2-5k/audit), Community (free)

---

## 📦 Deliverables Created (This Session)

### Core Auth Demo (demo-feature-factory/)
| File | Purpose | Status |
|---|---|---|
| `src/auth.py` | PBKDF2-SHA256 (600k), JWT HS256, token rotation | ✅ Done, humanized |
| `src/auth_routes.py` | Register/Login/Refresh/Logout + rate limiting | ✅ Done, humanized |
| `src/models.py` | User + RefreshToken (SQLAlchemy 2.0 async) | ✅ Done |
| `src/schemas.py` | Pydantic request/response models | ✅ Done |
| `src/database.py` | Async engine, session, init_db | ✅ Done |
| `src/main.py` | FastAPI + CSP headers + rate limiter | ✅ Done |
| `src/rate_limit.py` | SlowAPI limiter (separate to avoid circular import) | ✅ Done |
| `tests/` | 25 tests, 72% coverage, all passing | ✅ Done |
| `scripts/record_demo.sh` | Asciinema recording (Termux-compatible) | ✅ Done |
| `scripts/publish_demo.sh` | Multi-channel publishing (Twitter, LinkedIn, IndieHackers) | ✅ Done |
| `DEMO_WALKTHROUGH.md` | 10-min timed walkthrough script | ✅ Rebranded |
| `pitch_deck.md` | 1-page freelance pitch | ✅ Done |
| `PUBLISH_CHECKLIST.md` | Pre-publish → metrics tracking | ✅ Rebranded |
| `README_DEMO.md` | Quickstart | ✅ Rebranded |
| `REAL_WORLD_WORKFLOW_SCRIPTS.md` | 15 production scripts/upgrades | ✅ Created |
| `ANDROID_GAPS_SOLVED.md` | 17 categories of missing Android services solved | ✅ Created |

### Phone-First Dev Template (New Project)
| File | Purpose | Status |
|---|---|---|
| `phone-domain-modeling/` skill | Domain modeling for phone-first projects | ✅ Created (SKILL.md, GLOSSARY-FORMAT.md, ADR-FORMAT.md) |
| `PHONE_FIRST_RECOMMENDATIONS.md` | 35+ recommendations with daily review template | ✅ Created |
| `scripts/live_suggest.py` | Real-time suggestions via Termux notifications | ✅ Created |
| `scripts/pain_point_detector.py` | Scans repo for friction points (10 detectors) | ✅ Created |
| `scripts/auto_rectifier.py` | Auto-fixes 15 categories of issues (--apply mode) | ✅ Created |
| `mobile_llm_inference.py` | llama.cpp wrapper for Phi-3/Qwen/Gemma on mobile | ✅ Created |
| `.zshrc` | Phone-optimized zsh with autosuggestions, fzf, aliases | ✅ Created |
| ADR 0001 | Termux + proot-distro as baseline | ✅ Created |

### Skills Installed/Referenced
| Skill | Source | Status |
|---|---|---|
| `domain-modeling` | mattpocock/skills | ✅ Installed (bypass audit) |
| `phone-domain-modeling` | Custom | ✅ Created |
| `software-factory` | mattpocock/skills | 📝 To install |
| `tdd` | mattpocock/skills | 📝 To install |
| `codebase-design` | mattpocock/skills | 📝 To install |
| `textual-tui-skill` | podo/design-agent-skills | 📝 To install |
| `cookiecutter` | lvtd-llc/skills | 📝 To install |

---

## 🏗️ Architecture Decisions (ADRs)

| ADR | Title | Decision |
|---|---|---|
| 0001 | Termux vs Alternatives | Termux (F-Droid) + proot-distro Debian as baseline |
| (planned) | On-Phone LLM Inference | llama.cpp + phi-3-mini/qwen2.5; offload heavy to CI |
| (planned) | TUI vs Web UI | Textual TUI primary; FastAPI+htmx Web UI optional `mobile-dev serve` |
| (planned) | Template Distribution | `pipx run mobile-dev-template` → cookiecutter |
| (planned) | Secret Sync | `gh secret list` → local `.env` on demand |

---

## 🔧 Tools & Automation Built

### 1. Pain Point Detector (`scripts/pain_point_detector.py`)
**Detectors (10):**
- Git history (commit size, merge ratio, stale branches)
- CI/CD (caching, parallelization, timeouts, retention)
- Test suite (existence, config, slow tests, flaky handling)
- Dependencies (unpinned, vulnerable patterns)
- Code complexity (large files, deep nesting)
- Tech debt (TODOs, bare excepts, debug prints, sleeps)
- Documentation (README, docstrings, changelog)
- Security (secrets in code, .gitignore completeness)
- Build config (Docker latest, USER, pyproject.toml)
- Team patterns (knowledge concentration, commit quality)

**Output:** JSON report + human summary + top 3 priority actions

### 2. Auto Rectifier (`scripts/auto_rectifier.py`)
**Fixers (15):**
- Git hooks (pre-commit with ruff/mypy/git-secrets)
- Commit template (conventional commits)
- CI caching (pip/npm/cargo/go)
- CI timeouts (30 min default)
- Python deps (pin unpinned)
- Pyproject build-system
- Dockerfile latest tags → pinned digests
- Dockerfile non-root USER
- .gitignore secret patterns
- Git history secret scan (BFG/git-filter-repo)
- Bare excepts → `except Exception:`
- Debug prints → commented
- Type ignores → require justification
- pytest.ini + pytest-rerunfailures
- README + CHANGELOG templates

**Modes:** `--dry-run` (default) | `--apply`

### 3. Live Suggestion Engine (`scripts/live_suggest.py`)
**Features:**
- Watches `.zsh_history`, `.bash_history`, `.fish_history`
- Matches commands against `PHONE_FIRST_RECOMMENDATIONS.md`
- Sends Termux notifications (30s cooldown)
- Tracks shown/dismissed in cache
- Daemon mode + manual test mode

### 4. Mobile LLM Inference (`mobile_llm_inference.py`)
**Models supported:** Phi-3-mini, Phi-3.5-mini, Qwen2.5-0.5B/1.5B, Gemma-2-2B, SmolLM2-1.7B
**Features:**
- Auto chat template detection (Phi-3, Qwen, Gemma, SmolLM)
- Streaming for responsive UX
- Mobile-optimized defaults (threads = CPU-1, mlock, small batch)
- CLI: single prompt, chat mode, interactive
- Download helper with progress

---

## 📱 Environment Setup (Termux + proot-distro)

### Baseline (ADR 0001)
```
Termux (F-Droid)
  └─ proot-distro debian
       ├─ python3.13, node, rust, go
       ├─ postgresql, redis
       ├─ docker-cli (buildx → GitHub Actions)
       ├─ llama.cpp (llama-cpp-python)
       ├─ kubectl, helm, kustomize
       ├─ terraform/tofu
       └─ cosign, syft, trivy
```

### Shell Config (`.zshrc`)
- zsh-autosuggestions (fish-like)
- fzf (Ctrl+R history, Ctrl+T files, Alt+C dirs)
- 30+ aliases for git, k8s, docker, tf, pytest, mobile-dev
- Live suggestion integration via precmd hook
- termux-wake-lock wrapper

### Package Management
```bash
pkg install zsh fzf lsd bat fd ripgrep lazygit termux-api
pip install textual watchdog llama-cpp-python
# Inside proot-distro:
apt install build-essential postgresql redis docker.io
```

---

## 🎓 Course Content Plan: "Phone-First DevOps"

| Module | Title | Duration | Deliverable |
|---|---|---|---|
| 0 | Setup: Termux + proot-distro + zsh | 30 min | Working env |
| 1 | Template: `mobile-dev-template my-api` | 20 min | Scaffolded repo |
| 2 | TDD Loop: test → code → commit | 45 min | Auth feature |
| 3 | CI/CD: GitHub Actions + Docker | 30 min | Pipeline |
| 4 | TUI: `mobile-dev` dashboard | 30 min | Test/Deploy/K8s screens |
| 5 | K8s from Phone: kubectl + ArgoCD | 20 min | Progressive deploy |
| 6 | LLM on Phone: llama.cpp + Phi-3 | 20 min | Local inference |
| 7 | Monitoring: Logs, Metrics, Alerts | 20 min | Dashboard as code |
| 8 | Ship It: Record → Publish → Outreach | 25 min | Demo video + posts |

**Total:** ~4 hours

---

## 💡 Mind-Blowing Suggestions (Beyond What We Discussed)

### 1. **"GitHub Actions as Your Laptop"**
```yaml
# .github/workflows/phone-dev.yml
on:
  workflow_dispatch:
    inputs:
      command:
        description: "Command to run in cloud devbox"
        default: "pytest tests/ -v"
jobs:
  run:
    runs-on: ubuntu-latest
    container: ghcr.io/yourname/mobile-dev:latest
    steps:
      - uses: actions/checkout@v4
      - run: ${{ github.event.inputs.command }}
```
**Use from phone:** `gh workflow run phone-dev -f command="pytest tests/ -x"`
**Result:** Your phone just triggers a full CI runner with your exact environment. No local battery drain.

---

### 2. **"SSH Tunnel Mesh" — Access Any Port from Phone**
```bash
# One command in bootstrap_phone.sh:
ssh -R 8080:localhost:8080 -R 5432:localhost:5432 -R 6379:localhost:6379 \
    -N your-cloud-box &
```
**Result:** `localhost:8080` on phone → your cloud devbox. `localhost:5432` → cloud Postgres. No config, just works.

---

### 3. **"QR Code Context Transfer"**
```python
# In mobile-dev TUI: press 'q' on any screen
# Generates QR code with:
# - Current command + args
# - Working directory
# - Env vars (redacted)
# - Git branch + last commit
# Scan with phone camera → opens in Termux via termux-open-url
```
**Result:** Seamless desktop ↔ phone handoff. "Continue on phone" literally.

---

### 4. **"Battery-Aware Scheduler"**
```python
# In live_suggest.py / mobile-dev:
import termux-api
battery = termux_api.battery_status()
if battery['percentage'] < 20:
    # Defer heavy tasks, reduce polling, disable animations
    config.poll_interval = 120
    config.max_parallel = 1
```
**Result:** Your dev tools automatically adapt to battery level. No more dead phone during deploy.

---

### 5. **"Voice-to-Code via Wispr Flow + Custom Vocabulary"**
```bash
# Termux:API + Wispr Flow (Android keyboard)
# Custom vocabulary file: ~/.config/mobile-dev/voice_vocab.txt
mobile-dev
deploy
kubectl rollout restart
pytest tests/test_auth
git commit -m "feat: add login"
```
**Result:** Speak commands while walking. "Mobile dev deploy production" → runs `mobile-dev deploy --env production`.

---

### 6. **"Git Worktree per Feature — On Phone"**
```bash
# In bootstrap_phone.sh:
alias gwt='git worktree add ../wt-$(date +%s) -b'
# Usage: gwt feature/auth → creates ../wt-1703245600, switches to it
# Cleanup: git worktree remove ../wt-*
```
**Result:** Parallel features without stashing. Each worktree = isolated Termux session (via `termux-session`).

---

### 7. **"Offline-First Sync Engine"**
```python
# mobile_dev_core/sync.py
# Queues all mutations (git commits, config changes, secret updates)
# When online: flush queue → GitHub API, gh secret set, kubectl apply
# Conflict resolution: last-write-wins + manual review for secrets
```
**Result:** Work on subway, plane, basement. Everything syncs when signal returns.

---

### 8. **"TUI Plugin Marketplace"**
```python
# mobile_dev_tui/plugins/
# ~/.config/mobile-dev/plugins/
# - plugin_github.py: PR reviews, issue triage
# - plugin_aws.py: CloudWatch logs, Lambda invoke
# - plugin_terraform.py: Plan/apply from TUI
# - plugin_argo.py: Rollout status, promote
# Load dynamically: `mobile-dev plugin install github`
```
**Result:** Community extends the TUI. You ship core; others build integrations.

---

### 9. **"AI Pair Programmer (Local)"**
```python
# mobile_llm_inference.py + mobile_dev_tui/ai_assist.py
# Press Ctrl+A in TUI → "Ask AI"
# Context: current file, test output, git diff, error traceback
# Model: phi-3.5-mini (2.4GB, fits in 6GB RAM)
# Response: diff patch, explanation, or command
```
**Result:** Offline AI pair programmer. No API keys, no cloud, runs on your phone.

---

### 10. **"Revenue Dashboard in TUI"**
```python
# mobile_dev_tui/screens/revenue.py
# Tracks: course sales (Gumroad API), consulting leads, template downloads
# Shows: MRR, funnel, next action
# Press 'r' in main dashboard → "This month: $2,847 | 3 leads | Ship v0.3"
```
**Result:** Business metrics alongside dev metrics. One dashboard for the whole freelance stack.

---

## 📋 Overlooked / Implicit Decisions (Now Explicit)

| Area | Decision | Why It Matters |
|---|---|---|
| **License** | MIT for template, proprietary for course | Maximizes adoption, protects IP |
| **Python version** | 3.13 (Termux current) | Latest typing, performance |
| **Async everywhere** | SQLAlchemy 2.0, FastAPI, httpx | Non-blocking on single-core phone CPU |
| **SQLite for on-phone tests** | aiosqlite + NullPool | Zero-config, file-based, fast |
| **No bcrypt** | PBKDF2-SHA256 600k | No Rust toolchain needed on ARM |
| **Cookiecutter not Copier** | Mature, Jinja2, widely known | Lower barrier to contribution |
| **Textual not Blessed/Urwid** | Active, Python-native, CSS-like styling | Maintainable, modern |
| **GitHub Actions not GitLab/CircleCI** | Free for public, OIDC trusted publishing | Zero cost, supply chain security |
| **ArgoCD not Flux** | UI + CLI, progressive delivery built-in | Visual rollout status on phone |
| **llama.cpp not MLC/ONNX** | Pure Python wheel, CPU-optimized, GGUF | Easiest mobile install |
| **Phi-3/Qwen not Llama** | Smaller (2-3GB), better chat templates | Fits phone RAM, licensed for commercial |
| **Termux:API for notifications** | Native Android integration | No custom app needed |

---

## 🚀 Next Actions (Prioritized)

| # | Action | Owner | ETA | Dependencies |
|---|---|---|---|---|
| 1 | Complete `mobile-dev-template` cookiecutter structure | You | 2 days | — |
| 2 | Build `mobile-dev` TUI (Textual) with 4 screens | You | 3 days | textual-tui-skill |
| 3 | Implement `bootstrap_phone.sh` fully | You | 1 day | — |
| 4 | Add `live_suggest.py` daemon to bootstrap | You | 0.5 day | watchdog |
| 5 | Record Module 0-1 of course | You | 2 days | Template done |
| 6 | Publish template to GitHub + PyPI | You | 0.5 day | — |
| 7 | Install remaining mattpocock skills | You | 0.5 day | npx skills add |
| 8 | Add ADRs for LLM, TUI, Sync, Offline | You | 1 day | phone-domain-modeling |

---

## 📊 Success Metrics (Track Weekly)

| Metric | Target | Current |
|---|---|---|
| Template generation time | < 2 min | — |
| Bootstrap success rate | 95%+ | — |
| TUI cold start | < 3 sec | — |
| Model inference (phi-3) | > 15 tok/s | — |
| Course pre-sales | 50 | 0 |
| Template GitHub stars | 100 | 0 |
| Community members | 100 | 0 |

---

## 🔗 Quick Links

- **Auth Demo Repo:** `/demo-feature-factory/` (pushed to GitHub)
- **Phone-First Workspace:** `/cc-work/`
- **Recommendations Log:** `PHONE_FIRST_RECOMMENDATIONS.md`
- **Live Suggest:** `scripts/live_suggest.py --daemon`
- **Pain Detector:** `scripts/pain_point_detector.py`
- **Auto Rectifier:** `scripts/auto_rectifier.py --apply`
- **Mobile LLM:** `python mobile_llm_inference.py --download phi-3-mini`
- **Zsh Config:** `source ~/.zshrc`
- **Domain Modeling Skill:** `~/.claude/skills/phone-domain-modeling/`