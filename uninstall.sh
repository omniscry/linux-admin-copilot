#!/usr/bin/env bash
# Removes linux-copilot and its model.
set -euo pipefail
rm -rf "$HOME/.local/share/linux-copilot"
rm -f "$HOME/.local/bin/linux-copilot"
echo "linux-copilot removed. (The PATH line in ~/.bashrc was left in place.)"
