# Phone-First Dev Recommendations — Daily Review Log

> **Purpose:** Central list of all recommendations for the phone-first dev workspace. Review daily, update status, add suggestions.

---

## Environment & Tooling

| # | Recommendation | Status | Priority | Notes |
|---|---|---|---|---|
| 1 | Standardize on Termux (F-Droid) + proot-distro Debian | ✅ Decided | Critical | ADR 0001 created |
| 2 | Bootstrap script: `scripts/bootstrap_phone.sh` installs proot, aliases, config | 🟡 In Progress | High | Part of template |
| 3 | Use `termux-wake-lock` for long-running tasks (builds, model downloads) | 📝 Planned | Medium | Add to bootstrap |
| 4 | Configure `termux-api` for notifications, clipboard, sensors | 📝 Planned | Low | Optional enhancement |
| 5 | Set up `code-server` in proot for browser-based IDE | 📝 Planned | Medium | Access via Chrome on phone |

---

## Template & Scaffolding (Approach 2: Template + TUI)

| # | Recommendation | Status | Priority | Notes |
|---|---|---|---|---|
| 6 | Cookiecutter template: `mobile-dev-template` | 🟡 In Progress | Critical | Generates repo + bootstrap |
| 7 | TUI app: `mobile-dev` (Textual) with screens: test, logs, deploy, k8s | 📝 Planned | Critical | Core differentiator |
| 8 | `mobile_dev_core` shared backend for TUI + future Web UI | 📝 Planned | Medium | Extensibility |
| 9 | Config file: `~/.config/mobile-dev/config.yaml` (GH token, cluster, aliases) | 📝 Planned | High | Persisted across projects |
| 10 | Entry point: `pipx install mobile-dev-template` → `mobile-dev-template my-api` | 📝 Planned | High | Distribution |

---

## On-Phone Capabilities (What Runs Locally)

| # | Recommendation | Status | Priority | Notes |
|---|---|---|---|---|
| 11 | Edit code (vim/nvim) | ✅ Works | Critical | Baseline |
| 12 | Run unit tests (pytest + sqlite) | ✅ Works | Critical | Auth demo proven |
| 13 | Lint/type-check (ruff, mypy) | ✅ Works | High | Fast on mobile |
| 14 | Git + GitHub CLI (gh) | ✅ Works | Critical | Full workflow |
| 15 | kubectl / helm (client-only) | ✅ Works | High | Talks to remote cluster |
| 16 | Trigger CI (`gh workflow run`) | ✅ Works | Critical | Offload heavy lifts |
| 17 | LLM inference (llama.cpp + phi-3-mini/qwen2.5) | 🟡 Prototype | Medium | `mobile_llm_inference.py` created |
| 18 | Database migrations (SQLite only) | ✅ Works | High | PG/Redis in CI only |
| 19 | SSH tunnel to prod (for logs/debug) | 📝 Planned | Medium | `ssh -L` via Termux |

---

## Off-Phone Capabilities (CI/Cloud)

| # | Recommendation | Status | Priority | Notes |
|---|---|---|---|---|
| 20 | Docker builds → GitHub Actions (buildx) | ✅ Works | Critical | No Docker daemon on phone |
| 21 | PG/Redis integration tests in CI | ✅ Works | Critical | Auth demo proven |
| 22 | Progressive deploy (ArgoCD + Flagger) | 📝 Planned | High | Configs as code |
| 23 | SBOM + Cosign signing in CI | ✅ Works | Medium | Supply chain |
| 24 | Cost guardrails (Infracost) | 📝 Planned | Low | PR comments |

---

## Distribution & Monetization

| # | Recommendation | Status | Priority | Notes |
|---|---|---|---|---|
| 25 | Open source template (MIT) on GitHub | 📝 Planned | Critical | Funnel |
| 26 | Paid course: "Phone-First DevOps" (4hr video + template) | 📝 Planned | High | Revenue |
| 27 | Consulting: "Phone-First DevOps Audit" | 📝 Planned | Medium | High-ticket |
| 28 | Discord/Telegram community for users | 📝 Planned | Low | Retention |

---

## Skills & Automation (Installed/Created)

| # | Skill | Source | Status | Purpose |
|---|---|---|---|---|
| 29 | `phone-domain-modeling` | Custom (this repo) | ✅ Created | Domain modeling for phone-first |
| 30 | `domain-modeling` | mattpocock/skills | ✅ Installed | Base domain modeling |
| 31 | `software-factory` | mattpocock/skills | 📝 To Install | Feature factory workflow |
| 32 | `tdd` | mattpocock/skills | 📝 To Install | TDD discipline |
| 33 | `codebase-design` | mattpocock/skills | 📝 To Install | Architecture |
| 34 | `textual-tui-skill` | podo/design-agent-skills | 📝 To Install | TUI building |
| 35 | `cookiecutter` | lvtd-llc/skills | 📝 To Install | Template generation |

---

## ADRs Created

| # | ADR | File | Decision |
|---|---|---|---|
| 36 | 0001 | `termux-vs-alternatives.md` | Termux + proot-distro as baseline |

---

## Daily Review Template (Copy & Fill Each Day)

```
## DAILY REVIEW — YYYY-MM-DD

### Completed Today
- [ ] Item #X: ...

### Blockers
- [ ] Item #Y: Waiting on ...

### New Suggestions
- [ ] Suggestion: ...

### Priority Adjustments
- [ ] Move #Z from Medium → High because ...

### Metrics
- Template generation time: X min
- Bootstrap success rate: X%
- TUI launch time: X sec
- Model inference speed: X tok/s
```

---

## Live Suggestion Engine (Design)

> **Goal:** Real-time suggestions as user types in Termux/vim/editor.

### Approach Options

| Option | Mechanism | Pros | Cons |
|---|---|---|---|
| **Shell alias/function** | `PROMPT_COMMAND` / `zsh` widgets | Native, no deps | Limited to shell |
| **Vim/Neovim plugin** | LSP / nvim-cmp source | In-editor, rich | Editor-specific |
| **Textual TUI overlay** | `mobile-dev suggest` daemon | Universal, phone-native | New process |
| **Keyboard app (Gboard/FLITE)** | Custom dictionary/ML | System-wide | Complex, privacy |
| **Termux:API + notification** | Background monitor → toast | Non-intrusive | One-way |

### Recommended: Hybrid

1. **Shell-level**: `zsh`/`fish` abbreviations for common commands (`gco` → `git checkout`, `tf` → `terraform`)
2. **Editor-level**: Neovim + `nvim-cmp` + custom source reading `PHONE_FIRST_RECOMMENDATIONS.md`
3. **TUI-level**: `mobile-dev suggest "partial command"` → returns completions
4. **Background monitor**: `scripts/live_suggest.py` watches `~/.zsh_history` / `~/.bash_history`, suggests relevant recommendations via Termux notification

### Implementation Sketch

```bash
# ~/.zshrc or ~/.bashrc
source ~/.config/mobile-dev/shell_suggestions.sh

# shell_suggestions.sh
_mobile_dev_suggest() {
  local cmd="$1"
  # Query recommendations file, match context
  python3 ~/.config/mobile-dev/live_suggest.py "$cmd"
}

# Neovim: ~/.config/nvim/lua/mobile_dev_suggest.lua
-- Custom cmp source reading PHONE_FIRST_RECOMMENDATIONS.md
```

---

## Next Actions (Priority Order)

1. [ ] Finish `mobile-dev-template` cookiecutter structure
2. [ ] Build `mobile-dev` TUI with Textual (test, deploy, k8s screens)
3. [ ] Implement `bootstrap_phone.sh` with all env setup
4. [ ] Add `live_suggest.py` for real-time recommendations
5. [ ] Record course content: "Phone-First DevOps"
6. [ ] Publish template to GitHub + PyPI