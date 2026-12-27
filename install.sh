#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! command -v cargo >/dev/null && [ -x "$HOME/.cargo/bin/cargo" ]; then
    export PATH="$HOME/.cargo/bin:$PATH"
fi
missing=
for tool in cargo rustc cc python3 wg wg-quick openssl curl; do
    command -v "$tool" >/dev/null || missing="$missing $tool"
done
if [ -n "$missing" ]; then
    echo "Installation stopped. Missing:$missing" >&2
    echo 'Debian/Ubuntu: sudo apt install build-essential python3 openssl curl wireguard-tools tar gzip' >&2
    echo 'Rust 1.88+ and Cargo: https://rustup.rs/' >&2
    exit 1
fi
cargo install --locked --path . --root "$HOME/.local"
bin="$HOME/.local/bin/arax"
test -x "$bin"
echo "Installed $bin"
case "${SHELL:-/bin/bash}" in
    */bash) profile="$HOME/.bashrc" ;;
    */zsh) profile="${ZDOTDIR:-$HOME}/.zshrc" ;;
    *) profile="" ;;
esac
line='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac # Arax'
if [ -n "$profile" ] && ! grep -Fxq "$line" "$profile" 2>/dev/null; then
    if printf '\n%s\n' "$line" >> "$profile"; then
        echo "Updated $profile for future shells."
    else
        echo "Could not update $profile. Add ~/.local/bin to PATH manually." >&2
    fi
fi
if [ "$(command -v arax || true)" = "$bin" ]; then
    echo 'Run arax to open the main menu.'
else
    echo 'To open the menu in this terminal, run:'
    echo 'export PATH="$HOME/.local/bin:$PATH" && arax'
fi
