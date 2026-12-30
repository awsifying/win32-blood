param(
    [switch]$SkipBlood
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path "build" | Out-Null

function Initialize-BloodEnv {
    if (-not (Get-Command blood -ErrorAction SilentlyContinue)) {
        $bloodCandidates = @(
            (Join-Path $env:LOCALAPPDATA "Programs\Blood\bin"),
            (Join-Path $env:USERPROFILE ".blood\bin")
        )
        foreach ($dir in $bloodCandidates) {
            if (Test-Path (Join-Path $dir "blood.exe")) {
                $env:PATH = "$dir;$env:PATH"
                break
            }
        }
    }
    if (-not (Get-Command blood -ErrorAction SilentlyContinue)) {
        Write-Error "Could not locate blood.exe on PATH or in standard Blood install locations."
    }

    if ((-not (Get-Command clang -ErrorAction SilentlyContinue)) -or
        (-not (Get-Command lld-link -ErrorAction SilentlyContinue))) {
        $llvmBin = "C:\Program Files\LLVM\bin"
        if (Test-Path (Join-Path $llvmBin "clang.exe")) {
            $env:PATH = "$llvmBin;$env:PATH"
        }
    }
    if ((-not (Get-Command clang -ErrorAction SilentlyContinue)) -or
        (-not (Get-Command lld-link -ErrorAction SilentlyContinue))) {
        Write-Error "Could not locate LLVM tools (clang.exe, lld-link.exe) on PATH or in 'C:\Program Files\LLVM\bin'."
    }
}

Write-Host "`n==> [1/5] Verify pinned win32json submodule" -ForegroundColor Cyan
if (-not (Test-Path "vendor\win32json\api")) {
    Write-Error "vendor\win32json\api missing. Run: git submodule update --init --recursive"
}

Write-Host "`n==> [2/5] Bindgen consistency & unit tests" -ForegroundColor Cyan
python packages\tools\bindgen\gen_win32.py check
if ($LASTEXITCODE -ne 0) { exit 1 }
python -m unittest discover -s packages\tools\bindgen -p "test_*.py" -v
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n==> [3/5] Static check: forbid accidental *A (ANSI) bindings in packages/libs/sys/src/" -ForegroundColor Cyan
$sysFiles = Get-ChildItem -Path "packages\libs\sys\src" -File -Recurse -ErrorAction SilentlyContinue
if ($sysFiles) {
    $ansiHits = $sysFiles | Select-String -Pattern '\b(CreateWindowExA|CreateFileA|MessageBoxA|RegisterClassExA|GetModuleHandleA|LoadLibraryA)\b'
    if ($ansiHits) {
        Write-Error "ANSI (*A) Win32 functions detected in packages\libs\sys\src\. Use *W variants:`n$ansiHits"
    }
}

Write-Host "`n==> [4/5] Verify generated ABI layout, constants, and DLL exports against Windows SDK (MSVC x64)" -ForegroundColor Cyan
python packages\tools\bindgen\verify_sdk_abi.py
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n==> [5/5] Check, lint, test, and build Blood workspace" -ForegroundColor Cyan
if ($SkipBlood) {
    Write-Warning "Running in -SkipBlood mode (metadata + Windows SDK baseline only)."
}
else {
    Initialize-BloodEnv

    blood check
    if ($LASTEXITCODE -ne 0) { exit 1 }

    blood lint
    if ($LASTEXITCODE -ne 0) { exit 1 }

    blood test --engine vm --skip-tag ffi
    if ($LASTEXITCODE -ne 0) { exit 1 }

    blood test --engine native
    if ($LASTEXITCODE -ne 0) { exit 1 }

    blood build win32_sample_basic.main -o build\win32_sample_basic.exe
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Write-Host "`nALL CHECKS PASSED." -ForegroundColor Green
