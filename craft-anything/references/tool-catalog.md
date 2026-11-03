# Tool catalogue

298 engine tools in 17 toolsets (plus `rebuild_*`, `assets_key_*`, `setup_*` from the AI and setup
layers). Each id is an MCP tool as written and a CLI command with underscores turned into dashes:
`core_target_open` → `craft-anything-cli core-target-open`.

Run `craft-anything-cli commands` for the live list (titles, summaries, `needs_target`) and
`craft-anything-cli capabilities` for what is available on this host. `craft-anything-cli <tool>
--help` prints the real parameters: that is the authority when an argument is unclear.

## Choosing the first tool

| Target | Start with |
|---|---|
| Unknown file, app bundle, folder | `core_target_triage`, or `triage <path>` |
| Installed app folder | `app_folder_explain` |
| Native executable/library | `core_target_open`, then `core_overview_show`, `native_functions_list` |
| .NET assembly | `managed_assembly_show` |
| Java jar/class | `java_archive_show` |
| Android APK | `android_package_show` |
| Electron app / web bundle | `js_app_map` |
| Live website | `web_site_open` then `web_site_capture` (one session) |
| Unity/Unreal/Godot game | `game_archives_list`, `game_unity_list`, `game_pak_list` |
| Firmware image | `firmware_regions_list` |
| Packet capture | `packets_capture_show` |
| SQLite file | `db_sqlite_show` |

## core: essentials (34)

`core_target_open` Open · `core_target_close` Close · `core_session_show` Session status ·
`core_targets_list` List open targets · `core_target_select` Switch target · `core_evidence_show`
Evidence so far · `core_evidence_export` / `core_evidence_import` · `core_evidence_browse` page a
big result · `core_unknowns_show` open questions · `core_unknown_add` / `core_unknown_edit` /
`core_unknown_verify` · `core_archive_show` inventory an archive/app bundle · `core_archive_extract` ·
`core_archives_compare` · `core_person_ask` ask the person (30-min wait, then best judgement) ·
`core_action_approve` permission check for an agent · `assets_image_generate` /
`assets_model_generate` · `core_investigation_show` · `core_brief_write` · `core_plan_update` ·
`core_hypothesis_record` / `core_hypothesis_update` · `core_finding_record` · `core_handoff_write` ·
`core_journal_read` · `core_report_save` / `core_report_write` · `core_overview_show` ·
`native_function_study` · `core_feature_find` · `core_target_triage`.

Rule: brief before the first analysis call, findings only with evidence ids, unknowns for what is
not settled. Every conclusion is observed, derived or inferred.

## native: programs (55)

Orient: `native_cursor_show`, `native_sections_list`, `native_named_addresses_list`,
`native_open_documents_list`, `native_bookmarks_show`, `native_function_address_show`.
Search: `native_functions_list`, `native_functions_search`, `native_strings_browse`,
`native_strings_find`, `native_bytes_find`, `native_xrefs_list`, `native_name_xrefs_list`,
`native_name_show`.
Read: `native_function_show`, `native_function_disassemble`, `native_function_pseudocode`,
`native_functions_decompile`, `native_function_instructions_list`, `native_instruction_show`,
`native_function_callees_list`, `native_function_callers_list`, `native_function_references_list`,
`native_bytes_show`, `native_address_offset_show`, `native_data_show`, `native_value_flow_show`,
`native_api_show`, `native_dos_image_show`, `native_function_find`, `native_call_site_resolve`,
`native_call_graph_show`, `native_call_path_find`.
Annotate: `native_name_set`, `native_names_set`, `native_comment_read/write`,
`native_inline_comment_read/write`, `native_bookmark_add/remove`, `native_function_label`.
Compare/move: `app_builds_line_up` (two builds), `native_source_folder_write` (pseudo-C to files,
resumable), `native_objdump_run`, `native_rizin_command_run` (read-only allow-list),
`native_cutter_sessions_list`, `native_cutter_command_run`.

## browser: websites (22)

`web_browser_connect`, `web_pages_list`, `web_page_show`, `web_page_js_analyze`,
`web_page_watch`, `web_page_screenshot_take`, `web_page_states_capture`,
`web_snapshots_compare`, `web_pixels_compare`, `web_walkthrough_record`,
`web_walkthrough_check`, `web_site_open`, `web_site_capture`, `web_site_close`,
`web_mcp_tools_list`, `web_coverage_measure`, `web_listeners_list`, `web_modules_trace`,
`web_standin_build` / `web_standin_start` / `web_standin_stop` / `web_standin_show`
(replay a recorded HAR as a stand-in backend for a rebuilt front end).

Capture defaults: widths 1440/768/390 in settings; `--widths` accepts 1–4 widths of 320–3840;
`--max-height` 600–20000 (default 12000); `--noise-pass` saves self-changing regions as
`noise-<width>.png` so comparisons can ignore them; output folder must not exist.

## javascript: Electron and bundles (11)

`js_app_map` (package/entry points, IPC map, imports, routes, endpoints, storage, native modules,
source maps), `js_runtime_code_match`, `web_scripts_save`, `js_source_locate`, `js_sources_restore`,
`js_electron_pages_list`, `js_electron_page_show`, `js_electron_walkthrough_record`,
`js_runtimes_list`, `js_runtime_watch`, `js_electron_fuses_show` (check
`EnableNodeCliInspectArguments` before trying `--inspect`).

## formats: file formats (36)

`web_recording_show` (HAR, credentials dropped) · `native_pe_resources_list` · `native_layout_show`
(ELF layout, symbols, relocations, hardening) · `native_crash_show` (core dumps) ·
`native_go_binary_show` · `formats_wasm_module_show` / `formats_wasm_compare` ·
`formats_evm_interface_show` · `formats_sbpf_show` / `formats_sbpf_disassemble` ·
`firmware_regions_list` / `firmware_image_extract` · `core_packed_files_list` /
`core_packed_files_unpack` (Bun, Node single-file, .NET single-file, PyInstaller, Godot packs) ·
`formats_bytecode_show` (Python) · `game_archives_list` · `game_pak_list` / `game_pak_extract` /
`game_iostore_list` · `game_unity_list` / `game_unity_bundle_list` / `game_unity_asset_export` /
`game_unity_code_names_show` (IL2CPP) · `game_unreal_texture_export` · `app_folder_explain` ·
`native_rust_binary_show` · `native_library_calls_list` · `native_offered_symbols_list` ·
`native_publisher_show` (Authenticode, no trust check) · `formats_ai_weights_show` (GGUF,
safetensors) · `packets_capture_show` / `packets_fields_show` / `packets_inventory_show` ·
`engines_tshark_check` · `radio_recording_decode` / `radio_decoders_list`.

## managed (.NET), java, android, apple

`managed` (8): `managed_assembly_show`, `managed_members_list`, `managed_native_calls_list`,
`managed_assemblies_compare`, `managed_native_calls_verify`, `managed_reconstruction_check`,
`managed_app_graph_build`, `managed_ilspy_decompile`.
`java` (6): `java_archive_show`, `java_classes_find`, `java_class_show`, `java_method_show`,
`java_class_users_find`, `java_vineflower_decompile`.
`android` (14): `android_package_show`, `android_classes_find`, `android_class_show`,
`android_method_show`, `android_class_users_find`, `android_resources_read`,
`android_components_list`, `engines_apktool_check`, `android_flutter_identify`,
`android_dart_snapshot_show`, `engines_jeb_check`, `android_jeb_open`, `android_jeb_units_browse`,
`android_jeb_decompile`.
`apple` (14): `apple_objc_classes_list`, `apple_objc_protocols_list`, `apple_swift_types_list`,
`apple_dispatch_show`, `apple_ui_action_trace`, `apple_macho_show`, `apple_signature_show`,
`apple_plist_show`, `apple_slices_list`, `apple_swift_symbols_demangle`, `apple_nib_decode`,
`apple_archive_decode`, `apple_assets_list`, `apple_dylibs_resolve`.
`adb` (24, connected phone): `adb_devices_find`, `adb_apps_list`, `adb_app_download`,
`adb_log_read`, `adb_screenshot_take`, `adb_app_launch`, `adb_file_download/upload`, plus checks.

## runtime: running programs (14)

`native_window_capture`, `runtime_walkthrough_record`, `runtime_captures_compare`,
`runtime_ui_read`, `runtime_ui_walkthrough_record`, `apple_calls_observe`,
`native_gdb_session_begin/command_run/session_show/session_end`,
`native_rizin_session_begin/command_run/session_show/session_end`.
UI tree reads/drives work on Windows and macOS; other hosts return `wrong_os`.

## frida (9)

`frida_devices_find`, `frida_targets_list`, `frida_session_begin`, `frida_script_run`,
`frida_session_continue`, `frida_script_forget`, `frida_session_show`, `frida_session_end`,
`frida_instrument_run`. Upstream notes session tools are partly simulated; treat as indicative.

## application, database, projects, setup, build

`application` (17): `app_feature_follow`, `js_function_explain`, `app_graphs_compare`,
`js_exports_compare`, `app_source_import`, `js_source_bundle_compare`, `app_ledger_build`,
`app_coverage_evaluate`, `android_app_graph_build`, `apple_app_graph_build`,
`harmony_app_graph_build`, `app_function_versions_compare`, `core_evidence_exports_compare`,
`app_changes_summarize`, `app_call_path_find`, `app_runtime_correlate`, `app_rebuild_claim_check`.
`database` (1): `db_sqlite_show`.
`projects` (18): `project_list`, `project_show`, `project_inbox_answer`, `project_play`,
`project_preview`, `project_open_folder`, `project_rename/duplicate/delete`,
`project_questions_set`, `project_assets_budget`, `project_assets_allow`,
`project_pin_create/list/open/stop/rename/delete`, `rebuild_start`, `rebuild_status`,
`rebuild_activity_show`, `rebuild_note`, `rebuild_note_withdraw`, `rebuild_stop`,
`rebuild_question_ask`, `rebuild_questions_list`, `rebuild_check`.
`setup` (9): `engines_list`, `engines_install`, `settings_show`, `settings_set`, `plugins_list`,
`plugins_refresh`, `plugins_add`, `plugins_remove`, `engines_app_open`.
`build` (6): `build_files_list`, `build_file_read/write/edit`, `build_checklist`,
`build_command_run`: the builder's own file and command access inside a project.
