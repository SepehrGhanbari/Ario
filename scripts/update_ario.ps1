[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot

function Invoke-GitCapture {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$GitArguments
    )

    # Windows PowerShell 5.1 can turn native stderr output (for example,
    # git fetch's normal "From <remote>" progress line) into a terminating
    # NativeCommandError when ErrorActionPreference is Stop. Capture Git's
    # streams with Continue, then decide success from its actual exit code.
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $output = @(& git -C $repoRoot @GitArguments 2>&1)
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    if ($exitCode -ne 0) {
        $detail = ($output | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine
        throw ("git {0} failed with exit code {1}. {2}" -f ($GitArguments -join ' '), $exitCode, $detail)
    }
    return (($output | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine).Trim()
}

try {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw 'Git was not found. Install Git for Windows and reopen this terminal.'
    }

    $topLevel = Invoke-GitCapture -GitArguments @('rev-parse', '--show-toplevel')
    $expectedRoot = [System.IO.Path]::GetFullPath($repoRoot).TrimEnd([char[]]@(92, 47))
    $actualRoot = [System.IO.Path]::GetFullPath($topLevel).TrimEnd([char[]]@(92, 47))
    if (-not [string]::Equals($expectedRoot, $actualRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'The updater script is not running from the root of its own Git checkout.'
    }

    $branch = Invoke-GitCapture -GitArguments @('branch', '--show-current')
    if ($branch -ne 'main') {
        throw ("Current branch is '{0}', not 'main'. Switch to main only after preserving your work." -f $branch)
    }

    $dirtyLines = @(& git -C $repoRoot status --porcelain=v1 --untracked-files=all 2>&1)
    $statusExitCode = $LASTEXITCODE
    if ($statusExitCode -ne 0) {
        $detail = ($dirtyLines | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine
        throw ("Unable to inspect working-tree status. {0}" -f $detail)
    }
    if ($dirtyLines.Count -gt 0) {
        Write-Host 'Local or untracked files were found. Nothing has been reset, stashed, deleted, or overwritten:' -ForegroundColor Yellow
        $dirtyLines | ForEach-Object { Write-Host $_ }
        throw 'Working tree is not clean. Preserve your changes, then run the updater again.'
    }

    $before = Invoke-GitCapture -GitArguments @('rev-parse', 'HEAD')
    Write-Host 'Ario safe updater' -ForegroundColor Cyan
    Write-Host ("Repository: {0}" -f $repoRoot)
    Write-Host ("Current revision: {0}" -f $before)
    Write-Host 'Checking origin and fetching updates...'

    $fetchOutput = Invoke-GitCapture -GitArguments @('fetch', '--prune', 'origin')
    if ($fetchOutput) { Write-Host $fetchOutput }

    $mergeOutput = Invoke-GitCapture -GitArguments @('merge', '--ff-only', 'origin/main')
    if ($mergeOutput) { Write-Host $mergeOutput }

    $after = Invoke-GitCapture -GitArguments @('rev-parse', 'HEAD')
    $finalStatus = Invoke-GitCapture -GitArguments @('status', '--short')

    Write-Host ''
    if ($before -eq $after) {
        Write-Host 'Ario is already up to date.' -ForegroundColor Green
    }
    else {
        Write-Host 'Ario was updated successfully.' -ForegroundColor Green
    }
    Write-Host ("Previous revision: {0}" -f $before)
    Write-Host ("Current revision:  {0}" -f $after)
    if ($finalStatus) {
        Write-Host 'Working-tree status after update:'
        Write-Host $finalStatus
        throw 'The working tree is not clean after the update; inspect the checkout before continuing.'
    }
    Write-Host 'Working tree: clean'
    exit 0
}
catch {
    Write-Host ''
    Write-Host ("UPDATE STOPPED: {0}" -f $_.Exception.Message) -ForegroundColor Red
    Write-Host 'No hard reset, clean, stash, or local-file deletion was performed.' -ForegroundColor Yellow
    exit 1
}
