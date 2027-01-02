# Windows PowerShell 5.1 and PowerShell 7, Windows x64.
param([switch]$Local, [string]$Target, [switch]$CheckOnly)

& {
    $ErrorActionPreference = 'Stop'
    if (-not [Environment]::Is64BitOperatingSystem -or $env:OS -ne 'Windows_NT') {
        throw 'This installer requires Windows x64.'
    }
    if ($Local) { $Target = $PSScriptRoot }
    if (-not $Target) { $Target = Join-Path $HOME 'Town-Blender' }
    $root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Target)
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N'))
    $archive = Join-Path $tmp 'download'
    $setup = 'skills\town-studio\scripts\install.py'
    function Get-TownArchive([string]$Url) {
        Write-Host "Downloading $Url"
        & curl.exe -fsSL --proto '=https' --retry 3 --connect-timeout 25 -o $archive $Url
        if ($LASTEXITCODE) { throw "Download failed: $Url" }
    }

    $oldPythonDir = $env:UV_PYTHON_INSTALL_DIR
    [IO.Directory]::CreateDirectory($tmp) | Out-Null
    try {
        if (-not (Test-Path -LiteralPath $root) -or
            -not (Get-ChildItem -LiteralPath $root -Force | Select-Object -First 1)) {
            Get-TownArchive 'https://codeload.github.com/WwhdsOne/town-story-engine-blender/tar.gz/refs/heads/main'
            $source = Join-Path $tmp 'source'
            [IO.Directory]::CreateDirectory($source) | Out-Null
            & tar.exe -xzf $archive -C $source --strip-components 1
            if ($LASTEXITCODE -or -not (Test-Path -LiteralPath (Join-Path $source $setup))) {
                throw 'The downloaded project is incomplete.'
            }
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($root)) | Out-Null
            if ([IO.Directory]::Exists($root)) { [IO.Directory]::Delete($root) }
            Move-Item -LiteralPath $source -Destination $root
        }
        if (-not (Test-Path -LiteralPath (Join-Path $root 'town.cmd')) -or
            -not (Test-Path -LiteralPath (Join-Path $root $setup))) {
            throw 'Please choose a new target. Existing files were left intact.'
        }

        $tools = Join-Path $root '.cache\studio'
        $uv = Join-Path $tools 'uv.exe'
        $venv = Join-Path $tools 'venv'
        [IO.Directory]::CreateDirectory($tools) | Out-Null
        if (-not (Test-Path -LiteralPath $uv)) {
            Get-TownArchive 'https://github.com/astral-sh/uv/releases/download/0.12.9/uv-x86_64-pc-windows-msvc.zip'
            $sum = 'ddbfcee1ac615a0499f6aa97b5ec8ebdf3ee4a7714a48055ec2ba0030e3cf810'
            if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $sum) {
                throw 'uv SHA-256 mismatch.'
            }
            & tar.exe -xf $archive -C $tmp uv.exe
            if ($LASTEXITCODE) { throw 'uv extraction failed.' }
            Move-Item -LiteralPath (Join-Path $tmp 'uv.exe') -Destination $uv
        }
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $tools 'python'
        Push-Location -LiteralPath $root
        try {
            & $uv --no-config venv --no-project --allow-existing --managed-python --python 3.12 $venv
            if ($LASTEXITCODE) { throw 'Could not install Python 3.12.' }
            $options = @('--configure')
            if ($CheckOnly) { $options += '--check-only' }
            & (Join-Path $venv 'Scripts\python.exe') -I -X utf8 -u $setup @options
            if ($LASTEXITCODE) { throw 'Town Studio setup failed.' }
        } finally {
            Pop-Location
        }
    } finally {
        $env:UV_PYTHON_INSTALL_DIR = $oldPythonDir
        Remove-Item -Recurse -Force -LiteralPath $tmp
    }
}
