#!/bin/sh
set -eu
# The function is read before Git can replace this script.
update_winproladder() {
    project_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
    root=$(git -C "$project_dir" rev-parse --show-toplevel) || {
        echo 'This updater requires a Git clone. For ZIP installations, see docs/installation.md.' >&2
        return 1
    }
    root=$(CDPATH='' cd -- "$root" && pwd)
    if [ "$root" != "$project_dir" ]; then
        echo 'The installation must be the Git repository root.' >&2
        return 1
    fi
    branch=$(git -C "$project_dir" branch --show-current)
    if [ "$branch" != main ]; then
        echo 'Update requires branch main. Detached tags and other branches are left unchanged.' >&2
        return 1
    fi
    changes=$(git -C "$project_dir" status --porcelain --untracked-files=no)
    if [ -n "$changes" ]; then
        echo 'Tracked files have local changes. Commit or save them before updating.' >&2
        return 1
    fi
    if [ ! -f "$project_dir/.install/mcp-config.json" ]; then
        echo 'No existing installation found. Run install.sh first.' >&2
        return 1
    fi
    echo 'Updating from origin/main. Stop your MCP server before continuing.'
    git -C "$project_dir" fetch origin refs/heads/main:refs/remotes/origin/main
    if ! git -C "$project_dir" merge-base --is-ancestor HEAD refs/remotes/origin/main; then
        echo 'Local commits diverge from or are ahead of origin/main. Resolve them before updating.' >&2
        return 1
    fi
    git -C "$project_dir" -c merge.autostash=false merge --ff-only --no-overwrite-ignore refs/remotes/origin/main
    sh "$project_dir/install.sh" --keep-config
}
update_winproladder
