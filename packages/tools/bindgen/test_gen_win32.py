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
    def test_typed_buffers_preserve_raw_imports(self) -> None:
        manifest = gen_win32.load_manifest()
        types, apis = gen_win32.load_global_index(manifest)
        expected = {
            "DwmGetWindowAttribute": ["mut pv_attribute: u32"],
            "DwmSetWindowAttribute": ["mut pv_attribute: u32"],
            "QueryServiceStatusEx": ["mut lp_buffer: windows_sys.win32.system.services.ServiceStatusProcess"],
            "GetRawInputDeviceList": ["@ptr mut p_raw_input_device_list: [windows_sys.win32.ui.input.RawInputDeviceList]"],
            "GetTokenInformation": ["mut token_information: windows_sys.win32.security.TokenElevation"],
            "LookupPrivilegeNameW": ["@ptr mut lp_name: [u16]"],
            "LookupAccountSidW": ["@ptr mut name: [u16]", "@ptr mut referenced_domain_name: [u16]"],
            "GetExtendedTcpTable": ["@ptr mut p_tcp_table: [u8]"],
            "GetExtendedUdpTable": ["@ptr mut p_udp_table: [u8]"],
            "recvfrom": ["mut from: windows_sys.win32.networking.win_sock.SockAddr", "mut fromlen: i32"],
        }
        for cfg in manifest["modules"].values():
            if not cfg.get("typed_buffers"):
                continue
            api = apis[cfg["api"]]
            _, _, _, functions, _, _ = gen_win32.render_namespace_module(
                cfg, api, types, "0" * 40, "test", "X64"
            )
            for name, buffer in cfg["typed_buffers"].items():
                with self.subTest(name=name):
                    raw, typed = [fn for fn in functions if fn.c_name == name]
                    self.assertEqual(raw.method_name, gen_win32.to_snake_case(name))
                    self.assertEqual(typed.dll_import, raw.dll_import)
                    self.assertEqual(typed.ret_type, raw.ret_type)
                    self.assertEqual(typed.method_name, raw.method_name + "_" + buffer["suffix"])
                    self.assertEqual(len(raw.params), len(typed.params))
                    changed = []
                    for param, before, after in zip(api["functions"][name]["Params"], raw.params, typed.params):
                        if param["Name"] in buffer["params"]:
                            self.assertIn("Option<std.ffi.", before.raw_decl)
                            changed.append(after.raw_decl)
                        else:
                            self.assertEqual(before, after)
                    self.assertEqual(changed, expected.pop(name))
        self.assertEqual(expected, {})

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
        for lib in gen_win32.collect_linked_libs(gen_win32.load_manifest()):
            self.assertIn(f'"{lib}"', pkg_text)
        self.assertIn('"@indirect"', pkg_text)

    def test_auto_enum_and_function_pointer_resolution(self) -> None:
        fake_types = {
            "FAKE_ENUM": {"Kind": "Enum", "IntegerBase": "Int32"},
            "FAKE_CALLBACK": {"Kind": "FunctionPointer"},
        }
        enum_param = {
            "Name": "mode",
            "Attrs": ["In"],
            "Type": {"Kind": "ApiRef", "Name": "FAKE_ENUM"},
        }
        enum_array_param = {
            "Name": "modes",
            "Attrs": ["In", "Const"],
            "Type": {"Kind": "LPArray", "Child": {"Kind": "ApiRef", "Name": "FAKE_ENUM"}},
        }
        cb_param = {
            "Name": "callback",
            "Attrs": ["In", "Optional"],
            "Type": {"Kind": "ApiRef", "Name": "FAKE_CALLBACK"},
        }
        self.assertEqual(gen_win32.resolve_param(enum_param, fake_types, None, "FakeFn").fn_decl, "mode: i32")
        self.assertEqual(gen_win32.resolve_param(enum_array_param, fake_types, None, "FakeFn").fn_decl, "modes: [i32]")
        self.assertEqual(gen_win32.resolve_param(cb_param, fake_types, None, "FakeFn").fn_decl, "callback: u64")
        self.assertEqual(gen_win32.resolve_return_type({"Kind": "ApiRef", "Name": "FAKE_CALLBACK"}, fake_types), "u64")

    def test_auto_dll_service_and_link_lib(self) -> None:
        self.assertEqual(gen_win32.resolve_dll_link_lib("WTSAPI32.dll"), "wtsapi32")
        self.assertEqual(gen_win32.resolve_dll_service_name("WTSAPI32.dll"), "Wtsapi32")
        self.assertEqual(gen_win32.resolve_dll_link_lib("D3DCOMPILER_47.dll"), "d3dcompiler")
        self.assertEqual(gen_win32.resolve_dll_service_name("WS2_32.dll"), "Ws2_32")

    def test_auto_opaque_struct_pointer_and_lparray(self) -> None:
        fake_types = {
            "UNMANIFESTED_STRUCT": {"Kind": "Struct", "Name": "UNMANIFESTED_STRUCT", "Fields": []},
            "UNMANIFESTED_UNION": {"Kind": "Union", "Name": "UNMANIFESTED_UNION", "Fields": []},
        }
        p_const = {
            "Name": "cfg",
            "Attrs": ["In", "Const", "Optional"],
            "Type": {"Kind": "PointerTo", "Child": {"Kind": "ApiRef", "Name": "UNMANIFESTED_STRUCT"}},
        }
        p_mut = {
            "Name": "outVal",
            "Attrs": ["In", "Out", "Optional"],
            "Type": {"Kind": "PointerTo", "Child": {"Kind": "ApiRef", "Name": "UNMANIFESTED_UNION"}},
        }
        p_arr = {
            "Name": "items",
            "Attrs": ["Out", "Optional"],
            "Type": {"Kind": "LPArray", "Child": {"Kind": "ApiRef", "Name": "UNMANIFESTED_STRUCT"}},
        }
        self.assertEqual(gen_win32.resolve_param(p_const, fake_types, None, "FakeFn").fn_decl, "cfg: Option<std.ffi.Ptr<u8>>")
        self.assertEqual(gen_win32.resolve_param(p_mut, fake_types, None, "FakeFn").fn_decl, "out_val: Option<std.ffi.MutPtr<u8>>")
        self.assertEqual(gen_win32.resolve_param(p_arr, fake_types, None, "FakeFn").fn_decl, "items: Option<std.ffi.MutPtr<u8>>")

    def test_auto_handle_detection_and_rendering(self) -> None:
        fake_types = {
            "HHOOK": {
                "Kind": "NativeTypedef",
                "Def": {"Kind": "Native", "Name": "IntPtr"},
                "InvalidHandleValues": [0],
            }
        }
        auto_handles: dict[str, str] = {}
        self.assertEqual(gen_win32.resolve_handle_type("HHOOK", fake_types, auto_handles), "windows_core.Hhook")
        self.assertEqual(auto_handles, {"HHOOK": "windows_core.Hhook"})
        rendered = gen_win32.render_handles_gen_blood(auto_handles, "0" * 40, "test", "X64")
        self.assertIn("pub struct Hhook {", rendered)
        self.assertIn("pub fn Hhook.null() -> Hhook", rendered)

    def test_api_filename_to_namespace_matches_all_manifest_modules(self) -> None:
        manifest = gen_win32.load_manifest()
        for mod_key, cfg in manifest["modules"].items():
            ns, out = gen_win32.api_filename_to_namespace_and_output(cfg["api"])
            self.assertEqual(ns, cfg["namespace"], mod_key)
            self.assertEqual(out, cfg["output"], mod_key)

    def test_cli_add_dry_run_resolves_real_win32_symbol(self) -> None:
        before = gen_win32.MANIFEST_PATH.read_text(encoding="utf-8")
        rc = gen_win32.main(["add", "WTSQuerySessionInformationW", "--dry-run"])
        after = gen_win32.MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertEqual(rc, 0)
        self.assertEqual(before, after)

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

    def test_domain_partition_covers_all_modules_and_is_acyclic(self) -> None:
        manifest = gen_win32.load_manifest()
        assigned: dict[str, str] = {}
        for mod_key in manifest["modules"]:
            dom = gen_win32.classify_module_domain(mod_key)
            self.assertIn(dom, gen_win32.DOMAIN_NAMES)
            assigned[mod_key] = dom
        self.assertEqual(set(assigned.keys()), set(manifest["modules"].keys()))
        for dom in gen_win32.DOMAIN_NAMES:
            self.assertIn(dom, set(assigned.values()), f"empty domain: {dom}")
        # Verify star-DAG: every domain depends only on windows_core (+ optionally windows_sys_core).
        for dom, deps in gen_win32.DOMAIN_DEPS.items():
            allowed = {"windows_core"} if dom == "core" else {"windows_core", "windows_sys_core"}
            self.assertTrue(set(deps).issubset(allowed), f"{dom}: unexpected deps {deps}")
        # Cycle check via DFS on domain dependency graph.
        graph = {
            dom: [d.removeprefix("windows_sys_") for d in deps if d.startswith("windows_sys_")]
            for dom, deps in gen_win32.DOMAIN_DEPS.items()
        }
        visiting: set[str] = set()
        visited: set[str] = set()

        def _visit(node: str) -> None:
            self.assertNotIn(node, visiting, f"cycle involving {node}")
            if node in visited:
                return
            visiting.add(node)
            for nxt in graph.get(node, []):
                _visit(nxt)
            visiting.remove(node)
            visited.add(node)

        for dom in gen_win32.DOMAIN_NAMES:
            _visit(dom)

    def test_each_domain_links_strictly_fewer_libs_than_umbrella(self) -> None:
        manifest = gen_win32.load_manifest()
        umbrella_libs = set(gen_win32.collect_linked_libs(manifest))
        _, per_api = gen_win32.load_global_index(manifest)
        for dom in gen_win32.DOMAIN_NAMES:
            dom_libs: set[str] = set()
            for mod_key, cfg in manifest["modules"].items():
                if gen_win32.classify_module_domain(mod_key) != dom:
                    continue
                api_fns = per_api[cfg["api"]]["functions"]
                for fn_name in cfg.get("functions", []):
                    fn_def = api_fns.get(fn_name)
                    if fn_def:
                        dom_libs.add(gen_win32.resolve_dll_link_lib(fn_def["DllImport"]))
            self.assertTrue(dom_libs, f"domain {dom} should link at least one lib")
            self.assertLess(len(dom_libs), len(umbrella_libs), f"domain {dom} libs not smaller than umbrella")
            pkg_text = (gen_win32.ROOT / "packages" / "libs" / f"sys_{dom}" / "package.blood").read_text(encoding="utf-8")
            for lib in dom_libs:
                self.assertIn(f'"{lib}"', pkg_text)

    def test_generated_doc_comments_and_delayload_flags(self) -> None:
        threading_text = (
            gen_win32.ROOT / "packages" / "libs" / "sys_core" / "src" / "win32" / "system" / "threading.blood"
        ).read_text(encoding="utf-8")
        self.assertIn("/// Win32 `GetCurrentProcessId` (`KERNEL32.dll`)", threading_text)
        wm_text = (
            gen_win32.ROOT / "packages" / "libs" / "sys_ui" / "src" / "win32" / "ui" / "windows_and_messaging.blood"
        ).read_text(encoding="utf-8")
        self.assertIn("sets LastError on failure.", wm_text)
        self.assertIn("/// Win32 constant `", wm_text)

        gfx_pkg = (gen_win32.ROOT / "packages" / "libs" / "sys_gfx" / "package.blood").read_text(encoding="utf-8")
        for dll in gen_win32.DOMAIN_DELAYLOAD_DLLS["gfx"]:
            self.assertIn(f"-Wl,/DELAYLOAD:{dll}", gfx_pkg)
        media_pkg = (gen_win32.ROOT / "packages" / "libs" / "sys_media" / "package.blood").read_text(encoding="utf-8")
        for dll in gen_win32.DOMAIN_DELAYLOAD_DLLS["media"]:
            self.assertIn(f"-Wl,/DELAYLOAD:{dll}", media_pkg)

        # Domains with COM interfaces but without IUnknown must still emit IUnknown @indirect slots.
        for dom in ("gfx", "media"):
            dlls_text = (gen_win32.ROOT / "packages" / "libs" / f"sys_{dom}" / "src" / "dlls.blood").read_text(encoding="utf-8")
            self.assertIn("fn i_unknown_query_interface(", dlls_text)
            self.assertIn("fn i_unknown_add_ref(", dlls_text)
            self.assertIn("fn i_unknown_release(", dlls_text)

    def test_lparray_pwstr_and_optional_out_handle_array_and_overrides(self) -> None:
        p_args = {
            "Name": "lpServiceArgVectors",
            "Attrs": ["In", "Optional"],
            "Type": {"Kind": "LPArray", "Child": {"Kind": "ApiRef", "Name": "PWSTR"}},
        }
        spec_args = gen_win32.resolve_param(p_args, {}, None, "StartServiceW")
        self.assertEqual(spec_args.raw_decl, "@ptr lp_service_arg_vectors: Option<[u64]>")

        p_icons = {
            "Name": "phiconLarge",
            "Attrs": ["Out", "Optional"],
            "Type": {"Kind": "LPArray", "Child": {"Kind": "ApiRef", "Name": "HICON"}},
        }
        spec_icons = gen_win32.resolve_param(p_icons, {}, None, "ExtractIconExW")
        self.assertEqual(spec_icons.fn_decl, "phicon_large: Option<std.ffi.MutPtr<windows_core.Hicon>>")

        self.assertEqual(gen_win32.CONST_BLOOD_NAME_OVERRIDES["TokenUser"], "TOKEN_USER")
        self.assertEqual(gen_win32.CONST_BLOOD_NAME_OVERRIDES["SystemProcessInformation"], "SYSTEM_PROCESS_INFORMATION")
        self.assertEqual(gen_win32.CONSTANT_TYPE_OVERRIDES["IDC_ARROW"], "u64")

        manifest = gen_win32.load_manifest()
        global_types, _ = gen_win32.load_global_index(manifest)
        essp = gen_win32.build_struct_spec(
            "ENUM_SERVICE_STATUS_PROCESSW",
            global_types,
            "windows_sys.win32.system.services",
        )
        self.assertEqual((essp.size, essp.align), (56, 8))

    def test_cmd_generate_skips_unchanged_crlf_files(self) -> None:
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp) / "sample.blood"
            tmp_path.write_bytes(b"namespace demo\r\npub const X: u32 = 1\r\n")
            fake_outputs = {tmp_path: "namespace demo\npub const X: u32 = 1\n"}
            with mock.patch.object(gen_win32, "build_all_outputs", return_value=fake_outputs):
                rc = gen_win32.cmd_generate({})
            self.assertEqual(rc, 0)
            self.assertEqual(tmp_path.read_bytes(), b"namespace demo\r\npub const X: u32 = 1\r\n")


if __name__ == "__main__":
    unittest.main()
