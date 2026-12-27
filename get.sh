#!/bin/sh
# Download a clean checkout even when invoked via curl | sh.
set -eu
install_arax() {
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
    trap 'exit 1' HUP INT TERM
    curl -q -fsSL --proto '=https' --retry 2 \
        https://codeload.github.com/ppj30088-hash/Arax-tunnel/tar.gz/refs/heads/main \
        -o "$work/source.tar.gz"
    tar -xzf "$work/source.tar.gz" -C "$work"
    sh "$work/Arax-tunnel-main/install.sh"
}
install_arax
