"""Unit tests for packages/tools/bindgen/gen_win32.py."""

from __future__ import annotations

import pathlib
import sys
import unittest

BINDGEN_DIR = pathlib.Path(__file__).resolve().parent
if str(BINDGEN_DIR) not in sys.path:
    sys.path.insert(0, str(BINDGEN_DIR))

import gen_win32
import verify_sdk_abi


class TestNamingAndLayout(unittest.TestCase):
    def test_to_snake_case_handles_acronyms_and_suffixes(self) -> None:
        self.assertEqual(gen_win32.to_snake_case("GetLastError"), "get_last_error")
        self.assertEqual(gen_win32.to_snake_case("dwProcessId"), "dw_process_id")
        self.assertEqual(gen_win32.to_snake_case("Process32FirstW"), "process32_first_w")
        self.assertEqual(gen_win32.to_snake_case("GetWindowRect"), "get_window_rect")

    def test_to_snake_case_escapes_blood_keywords(self) -> None:
        self.assertEqual(gen_win32.to_snake_case("type"), "r#type")
        self.assertEqual(gen_win32.to_snake_case("in"), "r#in")

    def test_compute_struct_layout_with_padding(self) -> None:
        fields = [
            gen_win32.FieldSpec("a", "a", "u8", "0", 1, 1),
            gen_win32.FieldSpec("b", "b", "u32", "0", 4, 4),
            gen_win32.FieldSpec("c", "c", "u16", "0", 2, 2),
        ]
        self.assertEqual(gen_win32.compute_struct_layout(fields), (12, 4))

    def test_compute_struct_layout_with_pack2_bitmapfileheader(self) -> None:
        fields = [
            gen_win32.FieldSpec("bf_type", "bfType", "u16", "0", 2, 2),
            gen_win32.FieldSpec("bf_size", "bfSize", "[u16; 2]", "[0, 0]", 4, 2),
            gen_win32.FieldSpec("bf_reserved1", "bfReserved1", "u16", "0", 2, 2),
            gen_win32.FieldSpec("bf_reserved2", "bfReserved2", "u16", "0", 2, 2),
            gen_win32.FieldSpec("bf_off_bits", "bfOffBits", "[u16; 2]", "[0, 0]", 4, 2),
        ]
        self.assertEqual(gen_win32.compute_struct_layout(fields, packing=2), (14, 2))

    def test_format_const_value_handles_negative_sentinels(self) -> None:
        self.assertEqual(gen_win32.format_const_value(-1, "u64")[0], "0xFFFFFFFFFFFFFFFF")
        self.assertEqual(gen_win32.format_const_value(-10, "u32")[0], "0xFFFFFFF6")
        self.assertEqual(gen_win32.format_const_value(0x41, "u16")[0], "0x41")
        self.assertEqual(gen_win32.format_const_value(2, "u32")[0], "2")

    def test_format_scalar_ptr_param_modes(self) -> None:
        self.assertEqual(gen_win32.format_scalar_ptr_param("out", "u32", False, False, True).fn_decl, "mut out: u32")
        self.assertEqual(
            gen_win32.format_scalar_ptr_param("out", "u32", True, False, True).fn_decl,
            "out: Option<std.ffi.MutPtr<u32>>",
        )
        self.assertEqual(
            gen_win32.format_scalar_ptr_param("val", "i64", True, True, False).fn_decl,
            "val: Option<std.ffi.Ptr<i64>>",
        )

    def test_required_out_params_and_byte_slice_params(self) -> None:
        p = {
            "Name": "lpcbData",
            "Attrs": ["In", "Out", "Optional"],
            "Type": {"Kind": "PointerTo", "Child": {"Kind": "Native", "Name": "UInt32"}},
        }
        spec = gen_win32.resolve_param(p, {}, None, "RegQueryValueExW")
        self.assertEqual(spec.fn_decl, "mut lpcb_data: u32")

        buf_p = {
            "Name": "lpData",
            "Attrs": ["Out", "Optional"],
            "Type": {"Kind": "PointerTo", "Child": {"Kind": "Native", "Name": "Byte"}},
        }
        buf_spec = gen_win32.resolve_param(buf_p, {}, None, "RegQueryValueExW")
        self.assertEqual(buf_spec.raw_decl, "@ptr mut lp_data: [u8]")
        self.assertEqual(buf_spec.fn_decl, "mut lp_data: [u8]")

        enum_buf_spec = gen_win32.resolve_param(buf_p, {}, None, "RegEnumValueW")
        self.assertEqual(enum_buf_spec.fn_decl, "lp_data: Option<std.ffi.MutPtr<u8>>")

    def test_sys_package_includes_all_linked_dll_libs(self) -> None:
        pkg_text = gen_win32.SYS_PKG_PATH.read_text(encoding="utf-8")
        for lib in ("advapi32", "avrt", "bcrypt", "comctl32", "comdlg32", "crypt32", "d2d1", "d3d11", "d3d12", "d3dcompiler", "dcomp", "dwmapi", "dwrite", "dxgi", "gdi32", "imm32", "iphlpapi", "kernel32", "mfplat", "mfreadwrite", "mmdevapi", "ole32", "oleaut32", "opengl32", "runtimeobject", "shell32", "shlwapi", "user32", "winhttp", "winmm", "ws2_32", "xinput"):
            self.assertIn(f'"{lib}"', pkg_text)
        self.assertIn('"@indirect"', pkg_text)

    def test_auto_struct_name_and_pack1_layout(self) -> None:
        self.assertEqual(gen_win32.auto_struct_name("DXGI_SWAP_CHAIN_DESC1"), "DxgiSwapChainDesc1")
        self.assertEqual(gen_win32.auto_struct_name("XINPUT_GAMEPAD"), "XinputGamepad")
        fields = [
            gen_win32.FieldSpec("a", "a", "u16", "0", 2, 2),
            gen_win32.FieldSpec("b", "b", "[u8; 4]", "[0; 4]", 4, 1),
            gen_win32.FieldSpec("c", "c", "u16", "0", 2, 2),
        ]
        self.assertEqual(gen_win32.compute_struct_layout(fields, packing=1), (8, 1))

    def test_resolve_transitive_deps_expands_referenced_structs(self) -> None:
        ns = "windows_sys.win32.fake"
        child = {"Kind": "Struct", "Name": "FAKE_CHILD", "Fields": []}
        parent = {
            "Kind": "Struct",
            "Name": "FAKE_PARENT",
            "Fields": [{"Name": "c", "Type": {"Kind": "ApiRef", "Name": "FAKE_CHILD"}}],
        }
        api_index = {"types": {"FAKE_PARENT": parent, "FAKE_CHILD": child}, "functions": {}}
        global_types = {"FAKE_PARENT": parent, "FAKE_CHILD": child}
        cfg = {"namespace": ns, "auto_deps": True, "structs": ["FAKE_PARENT"]}
        try:
            gen_win32.resolve_transitive_deps(cfg, api_index, global_types)
            self.assertEqual(cfg["structs"], ["FAKE_PARENT", "FAKE_CHILD"])
            self.assertEqual(gen_win32.STRUCT_NAMES.get("FAKE_CHILD"), "FakeChild")
        finally:
            gen_win32.STRUCT_NAMES.pop("FAKE_CHILD", None)
            gen_win32.STRUCT_NAMESPACES.pop("FAKE_CHILD", None)

    def test_parse_guid_and_com_vtable_slots(self) -> None:
        d1, d2, d3, d4 = gen_win32.parse_guid("00000000-0000-0000-c000-000000000046")
        self.assertEqual((d1, d2, d3), (0, 0, 0))
        self.assertEqual(d4, [0xC0, 0, 0, 0, 0, 0, 0, 0x46])
        manifest = gen_win32.load_manifest()
        global_types, per_api = gen_win32.load_global_index(manifest)
        fod = gen_win32.build_com_interface_spec(
            "IFileOpenDialog", ["GetResults"], per_api["UI.Shell.json"], global_types, "windows_sys.win32.ui.shell"
        )
        self.assertEqual(fod.methods[0].slot, 27)

    def test_com_struct_by_value_return_uses_sret_rdx_param(self) -> None:
        manifest = gen_win32.load_manifest()
        global_types, per_api = gen_win32.load_global_index(manifest)
        brush = gen_win32.build_com_interface_spec(
            "ID2D1SolidColorBrush", ["GetColor"], per_api["Graphics.Direct2D.json"], global_types, "windows_sys.win32.graphics.direct2d"
        )
        self.assertEqual(brush.methods[0].ret_type, "u64")
        self.assertEqual(brush.methods[0].params[0].name, "ret_val")
        self.assertIn("D2d1ColorF", brush.methods[0].params[0].raw_decl)

    def test_render_struct_block_respects_copy_size_limit(self) -> None:
        small = gen_win32.StructSpec("POINT", "Point", "windows_sys.win32.foundation", [], 8, 4)
        large = gen_win32.StructSpec("BIG", "Big", "windows_sys.win32.system.diagnostics.tool_help", [], 568, 8)
        self.assertIn("@derive(Copy)", gen_win32.render_struct_block(small))
        self.assertNotIn("@derive(Copy)", gen_win32.render_struct_block(large))

    def test_find_msvc_and_sdk_returns_valid_paths(self) -> None:
        msvc_dir, sdk_root, sdk_ver = verify_sdk_abi.find_msvc_and_sdk()
        self.assertTrue((msvc_dir / "bin" / "Hostx64" / "x64" / "cl.exe").exists())
        self.assertTrue((sdk_root / "Include" / sdk_ver / "um" / "windows.h").exists())


class TestGenerationConsistency(unittest.TestCase):
    def test_submodule_provenance_is_available(self) -> None:
        self.assertTrue(gen_win32.WIN32JSON_API_DIR.is_dir())
        commit, version = gen_win32.read_submodule_provenance()
        self.assertEqual(len(commit), 40)
        int(commit, 16)
        self.assertTrue(version)

    def test_generated_outputs_match_manifest(self) -> None:
        manifest = gen_win32.load_manifest()
        self.assertEqual(gen_win32.cmd_check(manifest), 0)

    def test_package_symbols_match_all_manifest_functions(self) -> None:
        manifest = gen_win32.load_manifest()
        expected = sorted(
            fn
            for cfg in manifest["modules"].values()
            for fn in cfg.get("functions", [])
        )
        pkg_text = gen_win32.SYS_PKG_PATH.read_text(encoding="utf-8")
        for sym in expected:
            self.assertIn(f'"{sym}",', pkg_text)


if __name__ == "__main__":
    unittest.main()
