# Phone-First Dev Zsh Config
# Source this file: source ~/.zshrc

# History
HISTSIZE=10000
SAVEHIST=10000
HISTFILE=~/.zsh_history
setopt HIST_IGNORE_DUPS
setopt HIST_IGNORE_SPACE
setopt SHARE_HISTORY
setopt EXTENDED_HISTORY

# Autosuggestions (fish-like)
source ~/.zsh/zsh-autosuggestions/zsh-autosuggestions.zsh
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
ZSH_AUTOSUGGEST_BUFFER_MAX_SIZE=20
ZSH_AUTOSUGGEST_USE_ASYNC=1

# FZF integration
source <(fzf --zsh)
export FZF_DEFAULT_OPTS="--height 40% --layout=reverse --border --inline-info"
export FZF_CTRL_R_OPTS="--preview 'echo {}' --preview-window down:3:hidden:wrap"

# Aliases for phone-first dev
alias gco='git checkout'
alias gcb='git checkout -b'
alias gcm='git commit -m'
alias gps='git push'
alias gpl='git pull'
alias gst='git status'
alias glog='git log --oneline -20'
alias lg='lazygit'

alias tf='terraform'
alias k='kubectl'
alias kx='kubectx'
alias kn='kubens'

alias dc='docker compose'
alias dcb='docker compose build'
alias dcu='docker compose up -d'
alias dcd='docker compose down'
alias dcl='docker compose logs -f'

alias py='python3'
alias pytest='python -m pytest'
alias pytestv='python -m pytest -v --tb=short'

alias md='mobile-dev'
alias mdt='mobile-dev test'
alias mdd='mobile-dev deploy'
alias mdk='mobile-dev k8s'
alias mdl='mobile-dev logs'

alias ls='lsd -la'
alias cat='bat'
alias find='fd'
alias grep='rg'

# Mobile-dev specific
export MOBILE_DEV_CONFIG=~/.config/mobile-dev/config.yaml
export PHONE_FIRST_RECS=~/cc-work/PHONE_FIRST_RECOMMENDATIONS.md

# Live suggestion engine integration
if [[ -f ~/cc-work/scripts/live_suggest.py ]]; then
    _mobile_dev_precmd() {
        local last_cmd=$(history 1 | sed 's/^[ 0-9]*//')
        python3 ~/cc-work/scripts/live_suggest.py --test "$last_cmd" >/dev/null 2>&1 &
    }
    autoload -Uz add-zsh-hook
    add-zsh-hook precmd _mobile_dev_precmd
fi

# Prompt (simple, phone-friendly)
PROMPT='%F{cyan}%~%f %F{green}➜%f '

# Termux wake lock for long commands
termux-wake-lock() {
    command termux-wake-lock
    trap 'termux-wake-unlock' EXIT
}

# Quick directory navigation
setopt AUTO_CD
setopt AUTO_PUSHD
setopt PUSHD_IGNORE_DUPS

# Completion
autoload -Uz compinit
compinit -C
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'

# Mobile dev course reminder
if [[ -f ~/cc-work/PHONE_FIRST_RECOMMENDATIONS.md ]]; then
    echo "📱 Phone-First Dev: $(grep -c '^| [0-9]' ~/cc-work/PHONE_FIRST_RECOMMENDATIONS.md) recommendations tracked"
fi

# One-word workspace restore
alias restore='~/cc-work/dotfiles/apply.sh && source ~/.zshrc && echo "✅ Workspace restored"'
alias syncws='~/cc-work/dotfiles/sync.sh && cd ~/cc-work/dotfiles && git add -A && git commit -m "sync $(date +%F)" && git push && echo "✅ Workspace synced"'