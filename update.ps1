# Run from an existing Git installation after stopping its MCP server.
$ErrorActionPreference = 'Stop'
function Update-WinProLadder {
    $project = $PSScriptRoot
    $root = & git -C $project rev-parse --show-toplevel 2>$null
    if ($LASTEXITCODE -ne 0 -or !$root -or
        [IO.Path]::GetFullPath($root) -ne [IO.Path]::GetFullPath($project)) {
        throw 'This updater requires a Git clone. For ZIP installations, see docs/installation.md.'
    }
    $branch = & git -C $project branch --show-current
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') {
        throw 'Update requires branch main. Detached tags and other branches are left unchanged.'
    }
    $changes = & git -C $project status --porcelain --untracked-files=no
    if ($LASTEXITCODE -ne 0 -or $changes) {
        throw 'Tracked files have local changes. Commit or save them before updating.'
    }
    if (!(Test-Path -LiteralPath (Join-Path $project '.install/mcp-config.json'))) {
        throw 'No existing installation found. Run install.ps1 first.'
    }
    Write-Host 'Updating from origin/main. Stop your MCP server before continuing.'
    & git -C $project fetch origin refs/heads/main:refs/remotes/origin/main
    if ($LASTEXITCODE -ne 0) { throw 'Fetch failed; source was not updated.' }
    & git -C $project merge-base --is-ancestor HEAD refs/remotes/origin/main
    if ($LASTEXITCODE -ne 0) {
        throw 'Local commits diverge from or are ahead of origin/main. Resolve them before updating.'
    }
    & git -C $project -c merge.autostash=false merge --ff-only --no-overwrite-ignore refs/remotes/origin/main
    if ($LASTEXITCODE -ne 0) { throw 'Fast-forward failed; resolve the reported files and retry.' }
    & (Join-Path $project 'install.ps1') -KeepConfig
}
Update-WinProLadder
