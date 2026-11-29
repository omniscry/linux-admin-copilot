#!/usr/bin/env bash
# linux-admin-copilot installer
# curl -fsSL https://raw.githubusercontent.com/omniscry/linux-admin-copilot/main/install.sh | bash
set -euo pipefail

REPO_RAW="https://raw.githubusercontent.com/omniscry/linux-admin-copilot/main"
HF_MODEL="omniscry/linux-admin-copilot-1.5b"
# Pinned for reproducible installs. Bump these together after testing.
HF_REVISION="5650757f56f8b6873d0e268c7f784a75953aff2d"
TORCH_VERSION="2.15.0"
TRANSFORMERS_VERSION="5.24.1"
HF_HUB_VERSION="2.5.0"
APP="$HOME/.local/share/linux-copilot"
BIN="$HOME/.local/bin"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = "Linux" ] || die "Linux only."
command -v python3 >/dev/null || die "python3 is required: sudo apt install python3"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
  || die "Python 3.10+ is required (found $(python3 -V 2>&1))."

if ! python3 -c "import venv, ensurepip" 2>/dev/null; then
  say "Installing python3-venv (needs sudo)"
  if command -v apt-get >/dev/null; then
    sudo apt-get update -qq && sudo apt-get install -y -qq python3-venv
  else
    die "Please install the Python venv module for your distro, then re-run."
  fi
fi

mkdir -p "$APP" "$BIN"

say "Getting linux-copilot"
# Only use a local copy when this script was run from a file (not piped via curl),
# otherwise we'd pick up whatever linux-copilot.py is in the current directory.
SRC_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
if [ -n "$SRC_DIR" ] && [ -f "$SRC_DIR/linux-copilot.py" ]; then
  cp "$SRC_DIR/linux-copilot.py" "$APP/linux-copilot.py"
else
  curl -fsSL "$REPO_RAW/linux-copilot.py" -o "$APP/linux-copilot.py"
fi

say "Creating Python environment (CPU only, ~1 GB)"
python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q --upgrade pip
"$APP/venv/bin/pip" install -q "torch==$TORCH_VERSION" --index-url https://download.pytorch.org/whl/cpu
"$APP/venv/bin/pip" install -q "transformers==$TRANSFORMERS_VERSION" "huggingface_hub==$HF_HUB_VERSION"

say "Downloading model $HF_MODEL@${HF_REVISION:0:7} (~3 GB)"
# Download next to the old model and swap only on success, so an upgrade never
# mixes files from two models or leaves the user with no model at all.
rm -rf "$APP/model.new"
"$APP/venv/bin/python" - "$HF_MODEL" "$APP/model.new" "$HF_REVISION" <<'EOF'
import sys
from huggingface_hub import snapshot_download
snapshot_download(repo_id=sys.argv[1], local_dir=sys.argv[2], revision=sys.argv[3])
EOF
rm -rf "$APP/model"
mv "$APP/model.new" "$APP/model"

cat > "$BIN/linux-copilot" <<EOF
#!/usr/bin/env bash
exec "$APP/venv/bin/python" "$APP/linux-copilot.py" "\$@"
EOF
chmod +x "$BIN/linux-copilot"

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'
     for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
       # Always write .bashrc; write .zshrc only if the user has one.
       if [ "$rc" = "$HOME/.bashrc" ] || [ -f "$rc" ]; then
         grep -qxF "$PATH_LINE" "$rc" 2>/dev/null || echo "$PATH_LINE" >> "$rc"
       fi
     done
     if [ -d "$HOME/.config/fish" ]; then
       say "fish users: run  fish_add_path ~/.local/bin"
     fi
     say "Added ~/.local/bin to PATH. Open a new terminal to use it." ;;
esac

say "Done. Try:  linux-copilot show network connections"
