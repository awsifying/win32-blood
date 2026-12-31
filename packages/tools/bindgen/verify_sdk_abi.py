"""Compile and run packages/tools/bindgen/generated/abi_check.c with MSVC against the installed Windows SDK."""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

BINDGEN_DIR = pathlib.Path(__file__).resolve().parent
ABI_CHECK_C = BINDGEN_DIR / "generated" / "abi_check.c"
ABI_CHECK_EXE = BINDGEN_DIR / "generated" / "abi_check.exe"
ABI_CHECK_OBJ = BINDGEN_DIR / "generated" / "abi_check.obj"

WINDOWS_KITS_ROOT = pathlib.Path(r"C:\Program Files (x86)\Windows Kits\10")


def _newest_subdir(parent: pathlib.Path, required_rel: str) -> pathlib.Path | None:
    if not parent.is_dir():
        return None
    candidates = sorted(
        (p for p in parent.iterdir() if p.is_dir() and (p / required_rel).exists()),
        key=lambda p: p.name,
        reverse=True,
    )
    return candidates[0] if candidates else None


def _candidate_msvc_roots() -> list[pathlib.Path]:
    roots: list[pathlib.Path] = []
    vswhere = pathlib.Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / (
        r"Microsoft Visual Studio\Installer\vswhere.exe"
    )
    if vswhere.exists():
        proc = subprocess.run(
            [
                str(vswhere),
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                "-property",
                "installationPath",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        install_path = proc.stdout.strip().splitlines()
        if install_path:
            cand = pathlib.Path(install_path[0]) / "VC" / "Tools" / "MSVC"
            if cand.is_dir():
                roots.append(cand)
    for base in (pathlib.Path(r"C:\Program Files"), pathlib.Path(r"C:\Program Files (x86)")):
        for ver in ("18", "2022", "2019"):
            for edition in ("BuildTools", "Community", "Professional", "Enterprise"):
                cand = base / "Microsoft Visual Studio" / ver / edition / "VC" / "Tools" / "MSVC"
                if cand.is_dir() and cand not in roots:
                    roots.append(cand)
    return roots


def find_msvc_and_sdk() -> tuple[pathlib.Path, pathlib.Path, str]:
    msvc_dir = None
    for root in _candidate_msvc_roots():
        msvc_dir = _newest_subdir(root, r"bin\Hostx64\x64\cl.exe")
        if msvc_dir is not None:
            break
    if msvc_dir is None:
        raise FileNotFoundError("Could not find MSVC x64 cl.exe in Visual Studio installation paths")

    sdk_include = _newest_subdir(WINDOWS_KITS_ROOT / "Include", r"um\windows.h")
    if sdk_include is None:
        raise FileNotFoundError("Could not find Windows SDK headers under Windows Kits\\10\\Include")
    return msvc_dir, WINDOWS_KITS_ROOT, sdk_include.name


def build_msvc_env(msvc_dir: pathlib.Path, sdk_root: pathlib.Path, sdk_ver: str) -> dict[str, str]:
    env = os.environ.copy()
    includes = [
        msvc_dir / "include",
        sdk_root / "Include" / sdk_ver / "ucrt",
        sdk_root / "Include" / sdk_ver / "um",
        sdk_root / "Include" / sdk_ver / "shared",
        sdk_root / "Include" / sdk_ver / "winrt",
    ]
    libs = [
        msvc_dir / "lib" / "x64",
        sdk_root / "Lib" / sdk_ver / "ucrt" / "x64",
        sdk_root / "Lib" / sdk_ver / "um" / "x64",
    ]
    env["INCLUDE"] = ";".join(str(p) for p in includes)
    env["LIB"] = ";".join(str(p) for p in libs)
    return env


def run_abi_check() -> int:
    if not ABI_CHECK_C.exists():
        print(f"Missing {ABI_CHECK_C}; run 'python packages/tools/bindgen/gen_win32.py generate'", file=sys.stderr)
        return 1

    ABI_CHECK_EXE.unlink(missing_ok=True)
    ABI_CHECK_OBJ.unlink(missing_ok=True)
    msvc_dir, sdk_root, sdk_ver = find_msvc_and_sdk()
    env = build_msvc_env(msvc_dir, sdk_root, sdk_ver)
    cl_exe = msvc_dir / "bin" / "Hostx64" / "x64" / "cl.exe"

    compile_cmd = [
        str(cl_exe),
        "/nologo",
        "/std:c11",
        "/W4",
        "/WX",
        f"/Fo{ABI_CHECK_OBJ}",
        f"/Fe{ABI_CHECK_EXE}",
        str(ABI_CHECK_C),
        "/link",
        "kernel32.lib",
        "user32.lib",
        "advapi32.lib",
        "comdlg32.lib",
        "ole32.lib",
        "gdi32.lib",
        "ws2_32.lib",
        "d2d1.lib",
        "dwrite.lib",
        "dxgi.lib",
        "shell32.lib",
        "shcore.lib",
        "dwmapi.lib",
        "windowscodecs.lib",
        "d3d11.lib",
        "d3dcompiler.lib",
        "d3d12.lib",
        "opengl32.lib",
        "bcrypt.lib",
        "winhttp.lib",
        "xinput.lib",
        "dcomp.lib",
        "avrt.lib",
        "crypt32.lib",
        "iphlpapi.lib",
        "imm32.lib",
        "shlwapi.lib",
        "comctl32.lib",
        "oleaut32.lib",
        "winmm.lib",
        "mmdevapi.lib",
        "mfplat.lib",
        "mfreadwrite.lib",
        "runtimeobject.lib",
        "uuid.lib",
    ]
    compile_proc = subprocess.run(compile_cmd, env=env, capture_output=True, text=True)
    if compile_proc.stdout:
        print(compile_proc.stdout.rstrip())
    if compile_proc.stderr:
        print(compile_proc.stderr.rstrip(), file=sys.stderr)
    if compile_proc.returncode != 0:
        return compile_proc.returncode

    run_proc = subprocess.run([str(ABI_CHECK_EXE)], capture_output=True, text=True)
    if run_proc.stdout:
        print(run_proc.stdout.rstrip())
    if run_proc.stderr:
        print(run_proc.stderr.rstrip(), file=sys.stderr)
    if run_proc.returncode != 0 or "ok: verified " not in run_proc.stdout:
        return 1
    print(f"sdk: {sdk_ver}, msvc: {msvc_dir.name}")
    # Verify C++-only DirectWrite struct layout & enums against <dwrite.h>.
    cpp_check = BINDGEN_DIR / "generated" / "dwrite_abi_check.cpp"
    cpp_obj = BINDGEN_DIR / "generated" / "dwrite_abi_check.obj"
    cpp_check.write_text(
        "\n".join([
            "#include <stddef.h>",
            "#include <dwrite.h>",
            'static_assert(sizeof(DWRITE_TEXT_METRICS) == 36, "sizeof(DWRITE_TEXT_METRICS)");',
            'static_assert(alignof(DWRITE_TEXT_METRICS) == 4, "alignof(DWRITE_TEXT_METRICS)");',
            'static_assert(offsetof(DWRITE_TEXT_METRICS, left) == 0, "left");',
            'static_assert(offsetof(DWRITE_TEXT_METRICS, width) == 8, "width");',
            'static_assert(offsetof(DWRITE_TEXT_METRICS, height) == 16, "height");',
            'static_assert(offsetof(DWRITE_TEXT_METRICS, lineCount) == 32, "lineCount");',
            'static_assert(DWRITE_WORD_WRAPPING_WRAP == 0 && DWRITE_WORD_WRAPPING_NO_WRAP == 1, "DWRITE_WORD_WRAPPING");',
            "",
        ]),
        encoding="utf-8",
    )
    cpp_proc = subprocess.run(
        [str(cl_exe), "/nologo", "/c", f"/Fo{cpp_obj}", str(cpp_check)],
        env=env,
        capture_output=True,
        text=True,
    )
    cpp_check.unlink(missing_ok=True)
    cpp_obj.unlink(missing_ok=True)
    if cpp_proc.returncode != 0:
        if cpp_proc.stdout:
            print(cpp_proc.stdout.rstrip())
        if cpp_proc.stderr:
            print(cpp_proc.stderr.rstrip(), file=sys.stderr)
        return cpp_proc.returncode
    # Verify C++-only DirectComposition header compiles and matches IID/function declarations.
    dcomp_check = BINDGEN_DIR / "generated" / "dcomp_abi_check.cpp"
    dcomp_obj = BINDGEN_DIR / "generated" / "dcomp_abi_check.obj"
    dcomp_check.write_text(
        "\n".join([
            "#include <dcomp.h>",
            "typedef HRESULT(STDAPICALLTYPE *PFN_DCompositionCreateDevice)(IDXGIDevice *, REFIID, void **);",
            "static PFN_DCompositionCreateDevice g_dcomp_fn = &DCompositionCreateDevice;",
            "static const IID *g_dcomp_iid = &__uuidof(IDCompositionDevice);",
            "static const IID *g_dcomp_visual_iid = &__uuidof(IDCompositionVisual);",
            "static_assert(sizeof(PFN_DCompositionCreateDevice) == 8, \"fn ptr\");",
            "",
        ]),
        encoding="utf-8",
    )
    dcomp_proc = subprocess.run(
        [str(cl_exe), "/nologo", "/c", f"/Fo{dcomp_obj}", str(dcomp_check)],
        env=env,
        capture_output=True,
        text=True,
    )
    dcomp_check.unlink(missing_ok=True)
    dcomp_obj.unlink(missing_ok=True)
    if dcomp_proc.returncode != 0:
        if dcomp_proc.stdout:
            print(dcomp_proc.stdout.rstrip())
        if dcomp_proc.stderr:
            print(dcomp_proc.stderr.rstrip(), file=sys.stderr)
        return dcomp_proc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(run_abi_check())
