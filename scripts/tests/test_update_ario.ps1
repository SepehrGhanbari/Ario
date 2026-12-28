[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$sourceRepo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$updaterSource = Join-Path $sourceRepo 'scripts\update_ario.ps1'
$tempRoot = Join-Path $env:TEMP ('ArioUpdaterSmoke-' + [Guid]::NewGuid().ToString('N'))
$bareRemote = Join-Path $tempRoot 'origin.git'
$clientRepo = Join-Path $tempRoot 'client checkout'
$producerRepo = Join-Path $tempRoot 'producer checkout'

function Invoke-TestGit {
    param(
        [Parameter(Mandatory = $true)] [string]$Repository,
        [Parameter(Mandatory = $true)] [string[]]$GitArguments
    )
    $output = @(& git -C $Repository @GitArguments 2>&1)
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        $detail = ($output | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine
        throw ("Test git command failed (exit {0}): git {1} {2}" -f $code, ($GitArguments -join ' '), $detail)
    }
    return (($output | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine).Trim()
}

function Invoke-Updater {
    param([string]$Repository)
    $scriptPath = Join-Path $Repository 'scripts\update_ario.ps1'
    & powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $scriptPath | Out-Host
    $exitCode = $LASTEXITCODE
    return [int]$exitCode
}

try {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw 'Git is required for the updater smoke test.'
    }
    if (-not (Test-Path -LiteralPath $updaterSource)) {
        throw ("Updater source not found: {0}" -f $updaterSource)
    }

    New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
    & git init --bare --initial-branch=main $bareRemote | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not initialize the temporary bare remote.' }

    New-Item -ItemType Directory -Force -Path $clientRepo | Out-Null
    & git -C $clientRepo init --initial-branch=main | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not initialize the temporary client repository.' }
    New-Item -ItemType Directory -Force -Path (Join-Path $clientRepo 'scripts') | Out-Null
    Copy-Item -LiteralPath $updaterSource -Destination (Join-Path $clientRepo 'scripts\update_ario.ps1')
    Set-Content -LiteralPath (Join-Path $clientRepo 'VERSION.txt') -Value 'v1' -NoNewline

    Invoke-TestGit -Repository $clientRepo -GitArguments @('config', 'user.name', 'Ario updater smoke test') | Out-Null
    Invoke-TestGit -Repository $clientRepo -GitArguments @('config', 'user.email', 'ario-updater-smoke@example.invalid') | Out-Null
    Invoke-TestGit -Repository $clientRepo -GitArguments @('add', '.') | Out-Null
    Invoke-TestGit -Repository $clientRepo -GitArguments @('commit', '-m', 'initial test snapshot') | Out-Null
    Invoke-TestGit -Repository $clientRepo -GitArguments @('remote', 'add', 'origin', $bareRemote) | Out-Null
    Invoke-TestGit -Repository $clientRepo -GitArguments @('push', '-u', 'origin', 'main') | Out-Null

    & git clone $bareRemote $producerRepo | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not clone the temporary producer repository.' }
    Invoke-TestGit -Repository $producerRepo -GitArguments @('config', 'user.name', 'Ario updater smoke test') | Out-Null
    Invoke-TestGit -Repository $producerRepo -GitArguments @('config', 'user.email', 'ario-updater-smoke@example.invalid') | Out-Null
    Set-Content -LiteralPath (Join-Path $producerRepo 'VERSION.txt') -Value 'v2' -NoNewline
    Invoke-TestGit -Repository $producerRepo -GitArguments @('commit', '-am', 'publish v2') | Out-Null
    Invoke-TestGit -Repository $producerRepo -GitArguments @('push', 'origin', 'main') | Out-Null

    $fastForwardExit = Invoke-Updater -Repository $clientRepo
    if ($fastForwardExit -ne 0) {
        throw ("Updater rejected a valid fast-forward (exit {0})." -f $fastForwardExit)
    }
    $clientSha = Invoke-TestGit -Repository $clientRepo -GitArguments @('rev-parse', 'HEAD')
    $producerSha = Invoke-TestGit -Repository $producerRepo -GitArguments @('rev-parse', 'HEAD')
    if ($clientSha -ne $producerSha) {
        throw 'The updater did not advance the client checkout to origin/main.'
    }
    if ((Get-Content -LiteralPath (Join-Path $clientRepo 'VERSION.txt') -Raw).Trim() -ne 'v2') {
        throw 'The updated tracked file does not contain the remote version.'
    }

    $untrackedFile = Join-Path $clientRepo 'local-notes.txt'
    Set-Content -LiteralPath $untrackedFile -Value 'keep this local file' -NoNewline
    $beforeDirtyRun = Invoke-TestGit -Repository $clientRepo -GitArguments @('rev-parse', 'HEAD')
    $dirtyExit = Invoke-Updater -Repository $clientRepo
    if ($dirtyExit -eq 0) { throw 'Updater should refuse a checkout with untracked local files.' }
    if (-not (Test-Path -LiteralPath $untrackedFile)) { throw 'Updater deleted the untracked local file.' }
    if ((Invoke-TestGit -Repository $clientRepo -GitArguments @('rev-parse', 'HEAD')) -ne $beforeDirtyRun) {
        throw 'Updater changed HEAD despite detecting an untracked local file.'
    }
    Remove-Item -LiteralPath $untrackedFile -Force

    Invoke-TestGit -Repository $clientRepo -GitArguments @('switch', '-c', 'feature-smoke') | Out-Null
    $beforeBranchRun = Invoke-TestGit -Repository $clientRepo -GitArguments @('rev-parse', 'HEAD')
    $branchExit = Invoke-Updater -Repository $clientRepo
    if ($branchExit -eq 0) { throw 'Updater should refuse a branch other than main.' }
    if ((Invoke-TestGit -Repository $clientRepo -GitArguments @('rev-parse', 'HEAD')) -ne $beforeBranchRun) {
        throw 'Updater changed HEAD after rejecting a non-main branch.'
    }

    Write-Host 'PASS: fast-forward update, dirty-tree preservation, and non-main branch rejection.' -ForegroundColor Green
}
finally {
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
}
