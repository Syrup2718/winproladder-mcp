#!/bin/sh
set -eu
project_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
install_dir="$project_dir/.install"
keep_config=false
if [ "${1:-}" = '--keep-config' ]; then
    keep_config=true
    shift
fi
workspace=${1:-"$project_dir"}
client=${2:-ask}
client_config=${3:-}
if [ "$#" -gt 3 ]; then
    echo 'Usage: sh install.sh [workspace-directory] [client-name] [client-config-path]' >&2
    exit 2
fi
mkdir -p "$install_dir"
if command -v uv >/dev/null 2>&1; then
    uv_command=$(command -v uv)
elif [ -x "$install_dir/uv/uv" ]; then
    uv_command="$install_dir/uv/uv"
else
    echo 'Installing uv locally (no sudo required)...'
    installer="$install_dir/uv-installer.sh"
    if command -v curl >/dev/null 2>&1; then
        curl --fail --location --show-error --silent https://astral.sh/uv/install.sh -o "$installer"
    elif command -v wget >/dev/null 2>&1; then
        wget -q https://astral.sh/uv/install.sh -O "$installer"
    else
        echo 'Install curl or wget, then run this script again.' >&2
        exit 1
    fi
    UV_UNMANAGED_INSTALL="$install_dir/uv" sh "$installer"
    uv_command="$install_dir/uv/uv"
fi
export UV_PROJECT_ENVIRONMENT="$install_dir/venv"
"$uv_command" sync --project "$project_dir" --locked --no-dev --python 3.12
python="$UV_PROJECT_ENVIRONMENT/bin/python"
"$python" -m winproladder_mcp.setup check
if [ "$keep_config" = true ]; then
    echo 'Update complete. Existing client and workspace settings preserved. Reconnect your MCP client.'
    exit 0
fi
set -- --root "$workspace" --config-dir "$install_dir" --client "$client"
if [ -n "$client_config" ]; then
    set -- "$@" --client-config "$client_config"
fi
"$python" -m winproladder_mcp.setup prepare "$@"
