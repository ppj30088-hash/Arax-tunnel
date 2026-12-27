#!/bin/sh
set -eu
cd "$(dirname "$0")"
for tool in cargo python3 wg wg-quick openssl curl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
cargo install --locked --path . --root "$HOME/.local"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo 'Add to your shell profile and run: export PATH="$HOME/.local/bin:$PATH"' ;;
esac
echo 'Run arax to open the main menu.'
