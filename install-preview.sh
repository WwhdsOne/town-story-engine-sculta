#!/bin/sh
# 引导安装项目专用的解释器，无需系统包管理器。
set -eu

fail() {
    echo "Town Studio setup failed: $*" >&2
    exit 1
}

fetch() {
    echo "Downloading $1"
    curl -fsSL --proto '=https' --retry 3 --connect-timeout 25 -o "$tmp/archive" "$1"
}

install_town() {
    export PATH=/usr/bin:/bin:/usr/sbin:/sbin
    unset PYTHONHOME PYTHONPATH VIRTUAL_ENV IMAGEIO_FFMPEG_EXE CDPATH
    umask 077
    case "$(uname -sm)" in
        'Darwin arm64')
            arch=aarch64
            checksum=301f72afaf54060f92da7016cb0115bd077f43a9c8e39c1d8170a0bac80fd398 ;;
        'Darwin x86_64')
            arch=x86_64
            checksum=e1ca175824f1056589ce9908f7631879ebc3c36535b5e63dc06510beb370b4c1 ;;
        *) fail "Use macOS on Apple Silicon or Intel, or run install.ps1 on Windows." ;;
    esac
    root="$HOME/Town-Blender"
    check=
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --local) root=$(dirname "$0") ;;
            --target) shift; root=${1:?"Missing target directory"} ;;
            --check-only) check=--check-only ;;
            *) fail "Usage: sh install-preview.sh [--local | --target DIR] [--check-only]" ;;
        esac
        shift
    done

    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    setup=skills/town-studio/scripts/install.py
    if [ ! -e "$root" ] || { [ -d "$root" ] && [ -z "$(ls -A "$root")" ]; }; then
        fetch https://codeload.github.com/WwhdsOne/town-story-engine-blender/tar.gz/refs/heads/main
        mkdir "$tmp/source"
        tar -xzf "$tmp/archive" -C "$tmp/source" --strip-components 1
        [ -f "$tmp/source/$setup" ] || fail "The downloaded project is incomplete."
        mkdir -p "$(dirname "$root")"
        if [ -d "$root" ]; then rmdir "$root"; fi
        mv "$tmp/source" "$root"
    fi
    cd "$root"
    [ -f town ] && [ -f "$setup" ] || fail "Please choose a new target. Existing files were left intact."
    tools="$PWD/.cache/studio"
    venv="$tools/venv"
    mkdir -p "$tools"
    if [ ! -x "$tools/uv" ]; then
        name=uv-$arch-apple-darwin
        fetch "https://github.com/astral-sh/uv/releases/download/0.12.9/$name.tar.gz"
        echo "$checksum  $tmp/archive" | shasum -a 256 -c -s - || fail "uv SHA-256 mismatch."
        tar -xzf "$tmp/archive" -C "$tmp" "$name/uv"
        mv "$tmp/$name/uv" "$tools/uv"
    fi
    export UV_PYTHON_INSTALL_DIR="$tools/python"
    "$tools/uv" --no-config venv --no-project --allow-existing --managed-python --python 3.12 "$venv"
    chmod +x town
    "$venv/bin/python" -I -u "$setup" --configure $check
}

install_town "$@"
