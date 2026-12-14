#!/usr/bin/env bash
# paper-explainer: install for any agent harness (Codex, Gemini/Antigravity, Cursor/Grok Build,
# Copilot, OpenCode, Amp, Goose, Kiro, Kilo, Zed, Warp, Junie, Auggie, Qwen, Crush, Cline, Factory…).
#
#   curl -fsSL https://raw.githubusercontent.com/kamal20122012/paper-explainer/main/scripts/install.sh | bash
#
# What it does (nothing else; no sudo, no system packages):
#   1. clones (or updates) the repo into ~/.paper-explainer      (override: PAPER_EXPLAINER_HOME)
#   2. links the CLI to ~/.local/bin/explainer                   (override: PAPER_EXPLAINER_BIN)
#   3. links each skill into ~/.agents/skills/ (the shared Agent Skills folder most harnesses read),
#      and into harness-specific skill folders that don't read it, if that harness is installed
#   4. runs `explainer doctor` to build the Python environment and report missing tools
#
# Claude Code users: install the plugin instead (/plugin marketplace add kamal20122012/paper-explainer).
# Uninstall: bash ~/.paper-explainer/scripts/install.sh --uninstall
set -euo pipefail

REPO_URL="${PAPER_EXPLAINER_REPO:-https://github.com/kamal20122012/paper-explainer.git}"
HOME_DIR="${PAPER_EXPLAINER_HOME:-$HOME/.paper-explainer}"
BIN_DIR="${PAPER_EXPLAINER_BIN:-$HOME/.local/bin}"
SKILLS=(explain-paper revise paper-storytelling manim-scene-craft visual-critique blender-shots)

# Skill folders to link into. ~/.agents/skills is always used; the others only if the harness's
# config folder already exists (so we never create clutter for tools you don't have).
EXTRA_SKILL_DIRS=(
  "$HOME/.factory/skills"            # Factory Droid (doesn't read ~/.agents/skills)
  "$HOME/.cline/skills"              # Cline
  "$HOME/.config/opencode/skills"    # OpenCode (also reads ~/.agents/skills; harmless)
)

say() { printf '%s\n' "$*"; }

link_into() {  # link_into <dir> : link every skill into <dir>, never clobbering foreign folders
  local dir="$1" s target
  mkdir -p "$dir"
  for s in "${SKILLS[@]}"; do
    target="$dir/$s"
    if [ -L "$target" ] || [ ! -e "$target" ]; then
      ln -sfn "$HOME_DIR/skills/$s" "$target"
    else
      say "  skip  $target exists and isn't ours"
    fi
  done
  say "  ok    skills -> $dir"
}

unlink_from() {
  local dir="$1" s
  for s in "${SKILLS[@]}"; do
    if [ -L "$dir/$s" ] && [[ "$(readlink "$dir/$s")" == "$HOME_DIR"* ]]; then rm "$dir/$s"; fi
  done
}

if [ "${1:-}" = "--uninstall" ]; then
  unlink_from "$HOME/.agents/skills"
  for d in "${EXTRA_SKILL_DIRS[@]}"; do unlink_from "$d"; done
  [ -L "$BIN_DIR/explainer" ] && rm "$BIN_DIR/explainer"
  say "Removed links. Delete $HOME_DIR and ~/.cache/paper-explainer to remove everything."
  exit 0
fi

say "paper-explainer installer"
command -v git >/dev/null || { say "needs git"; exit 1; }

# 1. repo
if [ -d "$HOME_DIR/.git" ]; then
  git -C "$HOME_DIR" pull --ff-only --quiet && say "  ok    updated $HOME_DIR"
else
  git clone --quiet --depth 1 "$REPO_URL" "$HOME_DIR" && say "  ok    cloned to $HOME_DIR"
fi

# 2. CLI on PATH
mkdir -p "$BIN_DIR"
ln -sfn "$HOME_DIR/scripts/explainer" "$BIN_DIR/explainer"
say "  ok    CLI -> $BIN_DIR/explainer"
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) say "  note  add $BIN_DIR to PATH (e.g. export PATH=\"$BIN_DIR:\$PATH\"), or call $HOME_DIR/scripts/explainer";; esac

# 3. skills
link_into "$HOME/.agents/skills"
for d in "${EXTRA_SKILL_DIRS[@]}"; do
  [ -d "$(dirname "$d")" ] && link_into "$d"
done

# 4. toolchain
if command -v uv >/dev/null; then
  "$HOME_DIR/scripts/explainer" doctor || true
else
  say "  MISSING uv: install it (https://docs.astral.sh/uv/), then run: explainer doctor"
fi
say ""
say "Done. Ask your agent: \"explain this paper as a video: <arXiv id or PDF path>\""
say "(the explain-paper skill takes it from there)"
