#!/usr/bin/env bash
# linux-admin-copilot installer
# curl -fsSL https://raw.githubusercontent.com/omniscry/linux-admin-copilot/main/install.sh | bash
set -euo pipefail

REPO_RAW="https://raw.githubusercontent.com/omniscry/linux-admin-copilot/main"
HF_MODEL="omniscry/linux-admin-copilot-0.5b"
APP="$HOME/.local/share/linux-copilot"
BIN="$HOME/.local/bin"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = "Linux" ] || die "Linux only."
command -v python3 >/dev/null || die "python3 is required: sudo apt install python3"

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
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$SRC_DIR" ] && [ -f "$SRC_DIR/linux-copilot.py" ]; then
  cp "$SRC_DIR/linux-copilot.py" "$APP/linux-copilot.py"
else
  curl -fsSL "$REPO_RAW/linux-copilot.py" -o "$APP/linux-copilot.py"
fi

say "Creating Python environment (CPU only, ~1 GB)"
python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q --upgrade pip
"$APP/venv/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu
"$APP/venv/bin/pip" install -q transformers huggingface_hub

say "Downloading model $HF_MODEL (~2 GB)"
"$APP/venv/bin/python" - "$HF_MODEL" "$APP/model" <<'EOF'
import sys
from huggingface_hub import snapshot_download
snapshot_download(repo_id=sys.argv[1], local_dir=sys.argv[2])
EOF

cat > "$BIN/linux-copilot" <<EOF
#!/usr/bin/env bash
exec "$APP/venv/bin/python" "$APP/linux-copilot.py" "\$@"
EOF
chmod +x "$BIN/linux-copilot"

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
     say "Added ~/.local/bin to PATH. Open a new terminal or run: source ~/.bashrc" ;;
esac

say "Done. Try:  linux-copilot show network connections"
