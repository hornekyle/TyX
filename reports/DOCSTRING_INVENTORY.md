# Function docstring inventory

Baseline commit: `fc6d4590e90f7080b2d03dafb349f83bf73622cd`.

Progress: **2774 / 2774 functions completed**.

Validation: all 3,208 current named functions and methods pass the documentation audit. The 539 Python files pass style/signature checks, strict mypy checks and package-boundary checks. Backend tests: 990 passed, one native Windows test skipped. GUI tests: 96 passed. Application executable ASTs are unchanged; executable changes are limited to documentation enforcement and its regression tests.

The baseline contains 3204 named Python functions and methods. This list includes constructors, nested callbacks, fixtures and tests. Lambdas and embedded non-Python source strings are excluded. Each entry records its original line number; qualified names remain stable as docstrings shift lines.

| Area | Needs work | Completed |
| --- | ---: | ---: |
| build_zipapp.py | 1 | 1 |
| tests | 1333 | 1333 |
| tools | 7 | 7 |
| tyx/application | 24 | 24 |
| tyx/core | 152 | 152 |
| tyx/platform | 102 | 102 |
| tyx/services | 46 | 46 |
| tyx/settings | 40 | 40 |
| tyx/ui | 1069 | 1069 |

## [build_zipapp.py](../build_zipapp.py)

- [x] `build` — original line 34; missing docstring.

## [tests/application/test_architecture.py](../tests/application/test_architecture.py)

- [x] `test_runtime_dependencies_respect_package_boundaries` — original line 21; missing docstring.
- [x] `test_boundary_checker_sees_nested_imports_and_type_checking_else` — original line 28; missing docstring.
- [x] `test_action_catalog_aliases_share_one_settings_owned_definition` — original line 48; missing docstring.
- [x] `test_component_widgets_delegate_image_resources_to_preview_owner` — original line 57; missing docstring.
- [x] `test_settings_and_models_work_without_loading_gui` — original line 65; missing docstring.
- [x] `test_settings_write_failure_preserves_memory` — original line 81; missing docstring.
- [x] `test_settings_write_failure_preserves_memory.fail` — original line 84; missing docstring.
- [x] `test_settings_group_updates_preserve_other_groups` — original line 91; missing docstring.
- [x] `test_settings_migration_is_idempotent_and_keeps_user_choices` — original line 100; missing docstring.
- [x] `test_document_registry_and_view_membership` — original line 109; missing docstring.
- [x] `test_legacy_imports_resolve_to_canonical_modules` — original line 122; missing docstring.
- [x] `test_model_view_registration_uses_no_concrete_gui_types` — original line 128; missing docstring.
- [x] `test_component_implementations_do_not_import_the_compatibility_facade` — original line 137; missing docstring.
- [x] `test_minimal_registered_view_preserves_membership_and_rejects_wrong_owner` — original line 147; missing docstring.

## [tests/application/test_file_types.py](../tests/application/test_file_types.py)

- [x] `test_only_existing_file_types_are_registered` — original line 10; missing docstring.
- [x] `test_viewer_session_contract_is_not_specific_to_pdf` — original line 20; missing docstring.
- [x] `test_viewer_session_contract_is_not_specific_to_pdf.Backend.reload` — original line 22; missing docstring.
- [x] `test_viewer_session_contract_is_not_specific_to_pdf.Backend.close` — original line 23; missing docstring.

## [tests/application/test_lyx_import_cli.py](../tests/application/test_lyx_import_cli.py)

- [x] `test_cli_writes_the_same_conversion_as_gui_import` — original line 16; missing docstring.
- [x] `test_cli_import_runs_without_tk_typst_or_renderer_imports` — original line 28; missing docstring.
- [x] `test_cli_gzip_input_and_existing_output_replacement` — original line 41; missing docstring.
- [x] `test_cli_refuses_output_aliases_of_the_original` — original line 51; missing docstring.
- [x] `test_failed_import_preserves_existing_output_and_reports_errors` — original line 61; missing docstring.
- [x] `test_conversion_warnings_are_reported_without_failing_import` — original line 74; missing docstring.
- [x] `test_cli_rejects_incomplete_or_conflicting_import_options` — original line 91; missing docstring.

## [tests/application/test_lyx_inspection.py](../tests/application/test_lyx_inspection.py)

- [x] `invoke` — original line 11; missing docstring.
- [x] `test_cli_json_tree_and_read_only_loading` — original line 15; missing docstring.
- [x] `test_inspector_does_not_import_gui_renderer_or_evaluate_preamble` — original line 32; missing docstring.
- [x] `test_cli_failure_status_and_machine_readable_invalid_bytes` — original line 46; missing docstring.
- [x] `test_cli_rejects_ambiguous_actions` — original line 60; missing docstring.

## [tests/application/test_zipapp.py](../tests/application/test_zipapp.py)

- [x] `archive` — original line 17; missing docstring.
- [x] `test_archive_root_and_cli` — original line 21; missing docstring.
- [x] `test_archive_headless_lyx_inspection` — original line 34; missing docstring.
- [x] `test_archive_resources_and_spawned_renderer` — original line 43; missing docstring.
- [x] `test_archive_headless_lyx_import` — original line 77; missing docstring.
- [x] `test_archive_renamed_to_tyx_accepts_requested_import_command` — original line 86; missing docstring.

## [tests/core/test_audit_failures.py](../tests/core/test_audit_failures.py)

- [x] `Pool.__init__` — original line 25; missing docstring.
- [x] `Pool.submit` — original line 26; missing docstring.
- [x] `Pool.shutdown` — original line 29; missing docstring.
- [x] `renderer` — original line 32; missing docstring.
- [x] `renderer.factory` — original line 34; missing docstring.
- [x] `test_failed_worker_restarts_and_later_equations_complete` — original line 41; missing docstring.
- [x] `test_submit_failure_is_retried_without_escaping_poll` — original line 53; missing docstring.
- [x] `test_refresh_discards_late_old_render_and_queues_same_key_again` — original line 60; missing docstring.
- [x] `test_render_cache_bounds_bytes_but_delivers_one_oversized_completion` — original line 71; missing docstring.
- [x] `test_build_reader_failure_resets_state_and_preserves_error_output` — original line 81; missing docstring.
- [x] `test_project_cache_keeps_only_recent_documents` — original line 90; missing docstring.
- [x] `test_invalid_unicode_escapes_cannot_reach_tk` — original line 100; missing docstring.
- [x] `test_worker_recreation_failure_becomes_equation_error` — original line 104; missing docstring.
- [x] `test_build_streaming_mode_does_not_keep_a_second_complete_log` — original line 112; missing docstring.

## [tests/core/test_build.py](../tests/core/test_build.py)

- [x] `test_build_directories_and_quoted_placeholders` — original line 17; missing docstring.
- [x] `test_build_runs_without_blocking_and_collects_output` — original line 29; missing docstring.
- [x] `test_build_streams_partial_lines_before_process_exits` — original line 41; missing docstring.

## [tests/core/test_changed_words.py](../tests/core/test_changed_words.py)

- [x] `test_only_changed_words_are_selected` — original line 33; missing docstring.

## [tests/core/test_code_editing.py](../tests/core/test_code_editing.py)

- [x] `test_whole_expression_is_code_and_following_markup_is_not` — original line 25; missing docstring.
- [x] `test_expression_boundaries_inside_content` — original line 36; missing docstring.
- [x] `test_local_code_edits_match_fresh_parse_for_all_fields` — original line 60; missing docstring.
- [x] `test_editing_inline_command_name_does_not_leave_a_stale_code_boundary` — original line 77; missing docstring.
- [x] `test_include_and_import_edits_keep_project_recollection` — original line 86; missing docstring.

## [tests/core/test_commands.py](../tests/core/test_commands.py)

- [x] `test_configured_names_and_persistent_settings` — original line 17; missing docstring.
- [x] `test_arbitrary_argument_lists` — original line 38; missing docstring.
- [x] `test_multiline_nested_commands_and_arguments_references` — original line 50; missing docstring.
- [x] `test_no_arguments_and_empty_groups` — original line 67; missing docstring.
- [x] `test_malformed_or_opaque_calls_stay_source` — original line 82; missing docstring.
- [x] `test_raw_argument_edits_preserve_source_and_undo` — original line 86; missing docstring.
- [x] `test_add_and_clear_arguments_preserves_surrounding_trivia` — original line 103; missing docstring.
- [x] `test_recursive_renames_update_argument_labels_but_not_strings` — original line 116; missing docstring.
- [x] `test_invalid_arguments_do_not_apply` — original line 132; missing docstring.
- [x] `test_arguments_round_trip_compile_with_native_typst` — original line 140; missing docstring.

## [tests/core/test_comments.py](../tests/core/test_comments.py)

- [x] `test_comment_ranges` — original line 34; missing docstring.
- [x] `test_code_fields_and_prose_edits_shift_comments` — original line 39; missing docstring.
- [x] `test_comment_color_default_and_round_trip` — original line 49; missing docstring.

## [tests/core/test_content_layout.py](../tests/core/test_content_layout.py)

- [x] `test_clean_display_and_exact_unchanged_round_trip` — original line 17; missing docstring.
- [x] `test_restore_indentation_on_changed_and_inserted_lines` — original line 23; missing docstring.
- [x] `test_inline_first_line_keeps_inline_layout` — original line 29; missing docstring.

## [tests/core/test_document.py](../tests/core/test_document.py)

- [x] `test_unedited_round_trip_exact_bytes` — original line 10; missing docstring.
- [x] `test_equation_edit_preserves_surrounding_bytes` — original line 19; missing docstring.
- [x] `test_undo_redo_transaction` — original line 30; missing docstring.
- [x] `test_rename_does_not_touch_comments_strings_math_or_raw` — original line 40; missing docstring.
- [x] `test_duplicate_rename_rejected` — original line 46; missing docstring.
- [x] `test_index_nested_literals_and_unclosed_equation` — original line 52; missing docstring.
- [x] `test_context_multiline_and_layout_filter` — original line 60; missing docstring.
- [x] `test_targets_and_issues` — original line 69; missing docstring.
- [x] `test_nested_reference_rename` — original line 75; missing docstring.
- [x] `test_save_failure_keeps_dirty_state` — original line 81; missing docstring.
- [x] `test_external_changes_are_not_overwritten` — original line 89; missing docstring.
- [x] `test_explicit_equation_function_remains_source` — original line 101; missing docstring.
- [x] `test_explicit_reference_rename_and_function_body` — original line 107; missing docstring.
- [x] `test_command_spans_code_math_and_excluded_literals` — original line 113; missing docstring.
- [x] `test_reference_sentence_period_is_not_part_of_label` — original line 123; missing docstring.

## [tests/core/test_emphasis.py](../tests/core/test_emphasis.py)

- [x] `test_markup_ranges` — original line 22; missing docstring.
- [x] `test_incremental_ranges_and_nested_italic_toggle` — original line 26; missing docstring.

## [tests/core/test_external_files.py](../tests/core/test_external_files.py)

- [x] `test_observer_reads_only_changed_files_and_handles_atomic_replace` — original line 17; missing docstring.
- [x] `test_observer_reads_only_changed_files_and_handles_atomic_replace.unexpected` — original line 21; missing docstring.
- [x] `test_merge_independent_edits` — original line 42; missing docstring.
- [x] `test_conflicts_retain_both_versions_and_the_baseline` — original line 46; missing docstring.
- [x] `test_reload_and_merge_are_undoable_preserve_disk_encoding_and_guard_save` — original line 53; missing docstring.
- [x] `test_deleted_original_cannot_be_silently_recreated` — original line 64; missing docstring.
- [x] `test_save_checks_disk_again_before_atomic_replacement` — original line 72; missing docstring.
- [x] `test_save_checks_disk_again_before_atomic_replacement.raced` — original line 76; missing docstring.

## [tests/core/test_figures.py](../tests/core/test_figures.py)

- [x] `test_caption_first_figure_multiline_and_recursive_index` — original line 12; missing docstring.
- [x] `test_preserve_figure_wrapper_and_update_references_in_one_undo` — original line 24; missing docstring.
- [x] `test_fragment_context_and_nested_rename_propagation` — original line 37; missing docstring.
- [x] `test_fragment_undo_restores_staged_rename_map` — original line 53; missing docstring.
- [x] `test_incomplete_and_other_figure_forms_stay_source` — original line 63; missing docstring.
- [x] `test_invalid_structure_or_duplicate_label_is_atomic` — original line 69; missing docstring.
- [x] `test_folding_components_inside_generic_command_content` — original line 79; missing docstring.
- [x] `test_other_figure_arguments_and_noop_source_preservation` — original line 95; missing docstring.
- [x] `test_change_and_clear_other_arguments_atomically` — original line 107; missing docstring.
- [x] `test_argument_references_are_indexed_renamed_and_mapped` — original line 123; missing docstring.
- [x] `test_invalid_other_argument_changes_do_not_mutate_source` — original line 137; missing docstring.
- [x] `test_other_argument_line_comments_and_empty_fields_compile` — original line 145; missing docstring.
- [x] `test_figure_recognition_uses_absolute_offsets_without_suffix_copies` — original line 153; missing docstring.
- [x] `test_figure_recognition_uses_absolute_offsets_without_suffix_copies.Source.__getitem__` — original line 157; missing docstring.

## [tests/core/test_for_loops.py](../tests/core/test_for_loops.py)

- [x] `test_entire_loop_is_command_without_following_prose` — original line 28; missing docstring.
- [x] `test_loops_in_code_argument_fields` — original line 41; missing docstring.
- [x] `test_loops_inside_captions_and_commands` — original line 45; missing docstring.
- [x] `test_loops_keep_raw_labels_references_and_equations_indexed` — original line 53; missing docstring.
- [x] `test_non_code_loops_do_not_become_commands` — original line 68; missing docstring.
- [x] `test_incomplete_header_does_not_consume_next_paragraph` — original line 72; missing docstring.
- [x] `test_incomplete_body_is_styled_while_typing` — original line 77; missing docstring.

## [tests/core/test_incremental_editing.py](../tests/core/test_incremental_editing.py)

- [x] `test_plain_edits_match_fresh_index_including_all_nested_offsets` — original line 21; missing docstring.
- [x] `test_deletions_that_create_new_syntax_take_the_full_parser_path` — original line 39; missing docstring.
- [x] `test_dirty_regions_shift_and_include_changed_syntax_context` — original line 48; missing docstring.
- [x] `test_safe_newlines_match_full_parse_at_every_source_position` — original line 72; missing docstring.
- [x] `test_repeated_blank_lines_and_list_splits_stay_incremental` — original line 87; missing docstring.

## [tests/core/test_lists.py](../tests/core/test_lists.py)

- [x] `markers` — original line 9; missing docstring.
- [x] `test_nested_and_explicit_markers_keep_original_characters` — original line 13; missing docstring.
- [x] `test_raw_comments_code_math_and_escaped_markers_are_not_lists` — original line 18; missing docstring.
- [x] `test_definitions_and_content_scopes` — original line 23; missing docstring.

## [tests/core/test_literal_editing.py](../tests/core/test_literal_editing.py)

- [x] `test_literal_typing_does_not_reparse_and_matches_complete_metadata` — original line 16; missing docstring.
- [x] `test_literal_typing_does_not_reparse_and_matches_complete_metadata.unexpected` — original line 20; missing docstring.
- [x] `test_content_block_quotes_keep_the_conservative_parser_path` — original line 29; missing docstring.

## [tests/core/test_lyx.py](../tests/core/test_lyx.py)

- [x] `native` — original line 13; missing docstring.
- [x] `assert_spans` — original line 19; missing docstring.
- [x] `test_native_envelope_and_exact_paragraph_source` — original line 32; missing docstring.
- [x] `test_header_and_formula_payloads_cannot_close_outer_structure` — original line 44; missing docstring.
- [x] `test_lists_unknown_blocks_and_nested_insets_are_preserved` — original line 64; missing docstring.
- [x] `test_hybrid_table_cells_and_literal_angle_brackets` — original line 77; missing docstring.
- [x] `test_bom_crlf_gzip_and_legacy_bytes_are_retained` — original line 91; missing docstring.
- [x] `test_malformed_sources_are_diagnosed_without_losing_source` — original line 120; missing docstring.
- [x] `test_missing_closer_recovery_and_document_order` — original line 127; missing docstring.
- [x] `test_bounded_plain_and_gzip_loading` — original line 137; missing docstring.
- [x] `test_deep_tree_is_safe_to_parse_walk_and_report` — original line 150; missing docstring.
- [x] `test_seeded_malformed_marker_streams_keep_consistent_ranges` — original line 160; missing docstring.

## [tests/core/test_lyx_floats.py](../tests/core/test_lyx_floats.py)

- [x] `label` — original line 15; missing docstring.
- [x] `caption` — original line 19; missing docstring.
- [x] `test_float_caption_body_label_and_figure_editing` — original line 23; missing docstring.
- [x] `test_every_float_has_an_editable_caption_field` — original line 40; missing docstring.
- [x] `test_nested_float_captions_and_following_labels_have_correct_owners` — original line 48; missing docstring.
- [x] `test_captionless_outer_float_does_not_steal_child_caption` — original line 60; missing docstring.
- [x] `test_table_float_remains_a_labeled_table_with_editable_declarations` — original line 71; missing docstring.
- [x] `test_multiple_captions_and_invalid_labels_preserve_content` — original line 82; missing docstring.
- [x] `test_unowned_caption_and_label_text_are_not_removed` — original line 91; missing docstring.
- [x] `test_equation_settings_are_ignored_without_changing_math_or_labels` — original line 104; missing docstring.
- [x] `test_unlabeled_alignments_stay_one_native_equation` — original line 111; missing docstring.

## [tests/core/test_lyx_import.py](../tests/core/test_lyx_import.py)

- [x] `paragraph` — original line 13; missing docstring.
- [x] `inset` — original line 17; missing docstring.
- [x] `convert` — original line 21; missing docstring.
- [x] `test_paragraphs_headings_and_font_state_use_native_markup` — original line 25; missing docstring.
- [x] `test_native_wrapping_is_not_a_paragraph_or_inserted_space` — original line 33; missing docstring.
- [x] `test_nested_lists_and_definitions_use_markup` — original line 40; missing docstring.
- [x] `test_custom_layouts_and_flex_keep_arguments_and_body` — original line 48; missing docstring.
- [x] `test_definition_terms_can_contain_custom_insets_and_font_changes` — original line 62; missing docstring.
- [x] `test_math_translates_while_front_matter_is_discarded` — original line 70; missing docstring.
- [x] `test_comment_delimiters_cannot_activate_deferred_source` — original line 80; missing docstring.
- [x] `test_graphics_use_image_with_quoted_paths_and_native_sizes` — original line 86; missing docstring.
- [x] `test_latex_image_command_uses_image_and_other_latex_stays_commented` — original line 95; missing docstring.
- [x] `test_special_characters_can_appear_inside_native_text` — original line 104; missing docstring.
- [x] `test_figure_caption_and_table_cells_are_not_duplicated` — original line 110; missing docstring.
- [x] `test_deep_import_and_invalid_input` — original line 120; missing docstring.
- [x] `test_import_file_never_writes_or_loads_assets` — original line 126; missing docstring.

## [tests/core/test_lyx_inset_settings.py](../tests/core/test_lyx_inset_settings.py)

- [x] `test_deferred_inset_settings_are_filtered_by_structural_context` — original line 10; missing docstring.
- [x] `test_math_and_latex_payload_lines_resembling_settings_remain_exact` — original line 23; missing docstring.
- [x] `test_graphics_drop_display_settings_and_defaults_without_warnings` — original line 33; missing docstring.
- [x] `test_graphics_comments_only_unmapped_options_and_keep_unknown_values` — original line 43; missing docstring.
- [x] `test_table_comments_keep_unknown_properties_without_repeating_cells` — original line 53; missing docstring.
- [x] `test_plain_table_needs_no_formatting_comment_or_warning` — original line 65; missing docstring.

## [tests/core/test_lyx_labels.py](../tests/core/test_lyx_labels.py)

- [x] `raw` — original line 13; missing docstring.
- [x] `reference` — original line 17; missing docstring.
- [x] `test_header_and_front_matter_are_omitted_without_conversion_side_effects` — original line 21; missing docstring.
- [x] `test_raw_front_matter_is_discarded_but_other_latex_remains` — original line 35; missing docstring.
- [x] `test_native_heading_equation_and_figure_targets_resolve` — original line 44; missing docstring.
- [x] `test_reference_variants_use_native_calls` — original line 58; missing docstring.
- [x] `test_raw_labels_and_references_share_float_ownership_and_indexing` — original line 65; missing docstring.
- [x] `test_invalid_label_and_reference_are_diagnosed_and_retained` — original line 76; missing docstring.
- [x] `test_reference_boundaries_preserve_the_target_and_adjacent_text` — original line 85; missing docstring.
- [x] `test_math_references_use_native_at_syntax` — original line 94; missing docstring.
- [x] `test_raw_latex_references_use_native_at_syntax` — original line 104; missing docstring.
- [x] `test_math_reference_index_skips_strings_comments_and_escapes` — original line 109; missing docstring.

## [tests/core/test_lyx_math.py](../tests/core/test_lyx_math.py)

- [x] `test_structures_compile_to_native_typst` — original line 68; missing docstring.
- [x] `test_accent_commands_compile` — original line 77; missing docstring.
- [x] `test_operator_commands_compile` — original line 84; missing docstring.
- [x] `test_font_commands_compile` — original line 91; missing docstring.
- [x] `test_symbols_are_unicode_and_scripts_bind_to_correct_groups` — original line 97; missing docstring.
- [x] `test_inline_and_display_delimiters` — original line 106; missing docstring.
- [x] `test_equation_settings_are_discarded_but_labels_and_rows_survive` — original line 112; missing docstring.
- [x] `test_macros_expand_by_tokens_with_optional_and_nested_arguments` — original line 125; missing docstring.
- [x] `test_unsupported_or_malformed_math_never_emits_partial_code` — original line 141; missing docstring.
- [x] `test_limits_and_percent_comments_do_not_hang_or_execute` — original line 148; missing docstring.
- [x] `test_symbol_corpus_compiles_in_native_math` — original line 156; missing docstring.
- [x] `test_definition_scopes_and_conditional_preambles_are_explicit` — original line 163; missing docstring.
- [x] `test_native_math_diagnostics_point_to_the_command_line` — original line 173; missing docstring.
- [x] `test_math_inside_raw_latex_translates_without_running_other_latex` — original line 181; missing docstring.
- [x] `test_note_math_macros_do_not_escape_their_environment` — original line 188; missing docstring.
- [x] `test_injected_math_content_stays_in_one_argument_and_content_group` — original line 196; missing docstring.
- [x] `test_body_math_macros_expand_while_preamble_definitions_are_ignored` — original line 204; missing docstring.

## [tests/core/test_lyx_note_floats.py](../tests/core/test_lyx_note_floats.py)

- [x] `external` — original line 13; missing docstring.
- [x] `floating` — original line 17; missing docstring.
- [x] `note` — original line 21; missing docstring.
- [x] `test_four_note_wrappers_preserve_four_outer_and_two_inner_floats` — original line 25; missing docstring.
- [x] `test_external_tikz_image_records_companion_assumption` — original line 44; missing docstring.
- [x] `test_float_caption_math_and_references_inside_notes_are_live` — original line 52; missing docstring.
- [x] `test_note_contents_stay_nested_and_do_not_duplicate_floats` — original line 63; missing docstring.
- [x] `test_regular_note_becomes_an_environment_and_external_native_images_convert` — original line 75; missing docstring.
- [x] `test_native_reference_commands_become_typst_references` — original line 82; missing docstring.
- [x] `test_nested_notes_preserve_order_and_scope_math_macros` — original line 92; missing docstring.
- [x] `test_empty_and_alternate_note_types_use_the_same_environment` — original line 105; missing docstring.

## [tests/core/test_lyx_pythontex.py](../tests/core/test_lyx_pythontex.py)

- [x] `python_inset` — original line 15; missing docstring.
- [x] `test_module_block_insets_preserve_python_and_session` — original line 22; missing docstring.
- [x] `test_module_inline_insets_keep_literal_expressions` — original line 32; missing docstring.
- [x] `test_print_pythontex_preserves_the_output_request_as_a_custom_environment` — original line 39; missing docstring.
- [x] `test_code_preserves_native_newlines_backslashes_tabs_and_blank_lines` — original line 45; missing docstring.
- [x] `test_python_backticks_cannot_close_raw_content` — original line 53; missing docstring.
- [x] `test_physical_wrapping_does_not_become_a_python_newline` — original line 60; missing docstring.
- [x] `test_nested_unknown_wrappers_keep_arguments_math_figures_labels_and_order` — original line 65; missing docstring.
- [x] `test_python_insets_and_unknown_wrappers_can_nest_in_both_directions` — original line 83; missing docstring.
- [x] `test_python_raw_ert_is_literal_and_does_not_define_math_macros` — original line 95; missing docstring.
- [x] `test_empty_code_and_deep_unknown_environments_are_preserved` — original line 102; missing docstring.
- [x] `test_native_raw_fences_preserve_text_and_inline_or_block_behavior` — original line 114; missing docstring.
- [x] `test_pythontex_flex_names_match_without_case_sensitivity` — original line 128; missing docstring.
- [x] `test_pythontex_raw_latex_inline_commands_match_module_insets` — original line 138; missing docstring.
- [x] `test_raw_pythontex_environments_keep_literal_indentation_and_sessions` — original line 150; missing docstring.
- [x] `test_raw_pythontex_argument_balancing_and_unsupported_source_fallback` — original line 165; missing docstring.
- [x] `test_unrelated_custom_name_case_is_preserved` — original line 174; missing docstring.

## [tests/core/test_lyx_tables.py](../tests/core/test_lyx_tables.py)

- [x] `lyx_table` — original line 14; missing docstring.
- [x] `test_five_column_table_uses_requested_declarations_and_rows` — original line 27; missing docstring.
- [x] `test_single_column_empty_and_ragged_cells_keep_their_positions` — original line 54; missing docstring.
- [x] `test_multiple_nested_tables_and_captions_have_independent_declarations` — original line 62; missing docstring.
- [x] `test_multiple_paragraphs_and_deferred_comments_cannot_swallow_cell_closers` — original line 77; missing docstring.
- [x] `test_table_without_rows_is_retained_as_a_comment` — original line 86; missing docstring.

## [tests/core/test_markdown.py](../tests/core/test_markdown.py)

- [x] `test_headings_code_and_typst_like_text_keep_markdown_meaning` — original line 10; missing docstring.
- [x] `test_links_comments_nested_lists_and_spelling_ranges` — original line 23; missing docstring.
- [x] `test_markdown_bytes_round_trip_and_edits_are_undoable` — original line 32; missing docstring.
- [x] `test_underscore_emphasis_remains_eligible_for_spelling` — original line 43; missing docstring.
- [x] `test_list_continuations_are_prose_and_unclosed_links_are_literal` — original line 48; missing docstring.
- [x] `test_inline_code_and_comments_are_opaque_to_each_other` — original line 56; missing docstring.
- [x] `test_task_checkbox_is_decorated_but_not_spellchecked` — original line 63; missing docstring.
- [x] `test_markdown_images_ignore_code_comments_and_resolve_reference_forms` — original line 70; missing docstring.

## [tests/core/test_navigation.py](../tests/core/test_navigation.py)

- [x] `test_reference_targets_require_labels_and_structural_elements` — original line 6; missing docstring.
- [x] `test_outline_includes_unlabeled_headings_and_handles_skipped_levels` — original line 11; missing docstring.
- [x] `test_heading_recognition_does_not_copy_the_remaining_document` — original line 19; missing docstring.
- [x] `test_heading_recognition_does_not_copy_the_remaining_document.Source.__getitem__` — original line 21; missing docstring.

## [tests/core/test_pdf_layout.py](../tests/core/test_pdf_layout.py)

- [x] `test_adaptive_rows_fit_as_many_pages_as_the_width_allows` — original line 7; missing docstring.
- [x] `test_fit_respects_mixed_page_sizes` — original line 18; missing docstring.

## [tests/core/test_project.py](../tests/core/test_project.py)

- [x] `test_recursive_includes_live_buffers_and_cycles` — original line 13; missing docstring.
- [x] `test_comments_strings_dynamic_and_missing_includes` — original line 27; missing docstring.
- [x] `test_included_disk_file_refreshes_and_duplicate_is_indexed_once` — original line 36; missing docstring.
- [x] `test_include_discovery_does_not_copy_unrelated_command_bodies` — original line 45; missing docstring.
- [x] `test_include_discovery_does_not_copy_unrelated_command_bodies.Source.__getitem__` — original line 49; missing docstring.

## [tests/core/test_quality_228.py](../tests/core/test_quality_228.py)

- [x] `test_import_prefix_reused_without_rescanning_declarations` — original line 13; missing docstring.
- [x] `test_import_prefix_reused_without_rescanning_declarations.Once.__iter__` — original line 17; missing docstring.
- [x] `test_import_cache_invalidates_for_inplace_index_edits_and_releases_old_index` — original line 25; missing docstring.
- [x] `test_large_cached_preview_diagnostics_are_bounded` — original line 37; missing docstring.

## [tests/core/test_raw_fonts.py](../tests/core/test_raw_fonts.py)

- [x] `test_raw_kinds_and_literal_syntax` — original line 19; missing docstring.
- [x] `test_raw_ranges_ignore_comments_strings_escapes_and_recurse_into_content` — original line 27; missing docstring.
- [x] `test_fonts_and_raw_colors_persist_without_resetting_other_preferences` — original line 34; missing docstring.

## [tests/core/test_readability.py](../tests/core/test_readability.py)

- [x] `test_published_formulas_on_known_counts` — original line 8; missing docstring.
- [x] `test_literal_prose_excludes_code_equations_comments_and_raw` — original line 14; missing docstring.
- [x] `test_paragraph_heading_list_and_caption_boundaries` — original line 26; missing docstring.
- [x] `test_sentence_segmentation` — original line 40; missing docstring.
- [x] `test_syllable_estimates` — original line 49; missing docstring.
- [x] `test_no_prose_is_na_and_formula_values_are_not_clipped` — original line 53; missing docstring.
- [x] `test_punctuation_is_not_counted_as_letters_or_digits` — original line 60; missing docstring.

## [tests/core/test_search.py](../tests/core/test_search.py)

- [x] `test_escapes_preserve_unicode_and_support_c_codes` — original line 8; missing docstring.
- [x] `test_literal_and_regex_search_replacements_and_selection` — original line 14; missing docstring.
- [x] `test_zero_width_invalid_patterns_and_atomic_replace_all` — original line 29; missing docstring.

## [tests/core/test_shared_analysis.py](../tests/core/test_shared_analysis.py)

- [x] `test_fragments_share_layout_index_and_runs_but_keep_edits_separate` — original line 12; missing docstring.
- [x] `test_fragments_share_layout_index_and_runs_but_keep_edits_separate.compose` — original line 19; missing docstring.
- [x] `test_nested_fragments_share_syntax_and_root_edits_invalidate` — original line 31; missing docstring.
- [x] `test_incremental_edits_never_reuse_old_emphasis_ranges` — original line 45; missing docstring.
- [x] `test_contexts_share_by_declaration_boundary_and_change_with_source` — original line 55; missing docstring.
- [x] `test_contexts_share_by_declaration_boundary_and_change_with_source.context` — original line 58; missing docstring.
- [x] `test_analysis_cache_bounds_and_explicit_command_keys` — original line 68; missing docstring.

## [tests/core/test_spelling_shortcuts.py](../tests/core/test_spelling_shortcuts.py)

- [x] `test_prose_excludes_code_math_directives_and_identifiers` — original line 22; missing docstring.
- [x] `test_native_dictionary_suggestions_and_ignore` — original line 37; missing docstring.
- [x] `test_preferences_preserve_spelling_and_shortcuts` — original line 49; missing docstring.
- [x] `test_indent_partial_lines_and_selection_ending_at_next_line` — original line 61; missing docstring.
- [x] `test_spelling_cache_evicts_old_words_without_losing_recent_results` — original line 68; missing docstring.
- [x] `test_spelling_cache_evicts_old_words_without_losing_recent_results.Engine.select` — original line 72; missing docstring.
- [x] `test_spelling_cache_evicts_old_words_without_losing_recent_results.Engine.check` — original line 73; missing docstring.
- [x] `test_spelling_cache_evicts_old_words_without_losing_recent_results.Engine.close` — original line 76; missing docstring.

## [tests/core/test_statistics.py](../tests/core/test_statistics.py)

- [x] `test_table_anywhere_in_figure_body` — original line 19; missing docstring.
- [x] `test_nested_table_figure_and_standalone_table_count_separately` — original line 26; missing docstring.
- [x] `test_table_examples_and_member_commands_are_not_table_objects` — original line 42; missing docstring.
- [x] `test_counts_nested_elements_and_distinguishes_wrapped_tables` — original line 47; missing docstring.
- [x] `test_counts_occurrences_and_each_present_command_name` — original line 62; missing docstring.
- [x] `test_word_count_clips_to_selection_and_reuses_existing_index` — original line 71; missing docstring.

## [tests/core/test_undo_history.py](../tests/core/test_undo_history.py)

- [x] `test_compound_edits_restore_adjacent_deletions_and_insertions` — original line 7; missing docstring.
- [x] `test_randomized_transactions_round_trip` — original line 15; missing docstring.
- [x] `test_typing_and_deletion_coalesce_without_losing_original_text` — original line 34; missing docstring.
- [x] `test_randomized_single_range_groups_round_trip` — original line 44; missing docstring.
- [x] `test_history_keeps_changed_text_instead_of_document_snapshots` — original line 58; missing docstring.
- [x] `test_history_limits_and_redo_branch` — original line 68; missing docstring.
- [x] `test_byte_limit_splits_continuous_group_and_keeps_latest_large_edit` — original line 78; missing docstring.
- [x] `test_cursor_and_rename_metadata_restore_independently` — original line 88; missing docstring.
- [x] `test_long_typing_group_and_invalid_compound_edit` — original line 97; missing docstring.

## [tests/core/test_word_navigation.py](../tests/core/test_word_navigation.py)

- [x] `test_word_offsets` — original line 16; missing docstring.

## [tests/platform/test_file_associations.py](../tests/platform/test_file_associations.py)

- [x] `test_project_default_preserves_other_types_comments_and_fallbacks` — original line 10; missing docstring.
- [x] `test_missing_project_default_is_inserted_in_the_default_group` — original line 20; missing docstring.
- [x] `test_desktop_override_and_symlink_are_updated_without_changing_other_defaults` — original line 27; missing docstring.

## [tests/platform/test_global_menu.py](../tests/platform/test_global_menu.py)

- [x] `test_protocol_property_values_and_shortcut_labels` — original line 10; missing docstring.
- [x] `test_dbus_interface_signatures_layout_and_events` — original line 24; missing docstring.
- [x] `test_bus_loop_shutdown_race_is_harmless` — original line 40; missing docstring.
- [x] `test_property_updates_keep_desktop_layout_and_action_identities` — original line 47; missing docstring.

## [tests/platform/test_install_python.py](../tests/platform/test_install_python.py)

- [x] `test_python_selection_defaults_validation_and_no_silent_fallback` — original line 20; missing docstring.
- [x] `test_missing_custom_python_leaves_installation_untouched` — original line 37; missing docstring.
- [x] `test_missing_custom_python_leaves_installation_untouched.forbidden` — original line 39; missing docstring.
- [x] `test_real_virtual_environment_packages_and_symlink_used_by_desktop_launcher` — original line 45; missing docstring.
- [x] `test_real_virtual_environment_packages_and_symlink_used_by_desktop_launcher.forbidden` — original line 63; missing docstring.

## [tests/platform/test_installation.py](../tests/platform/test_installation.py)

- [x] `user_environment` — original line 18; missing docstring.
- [x] `spy_archive` — original line 27; missing docstring.
- [x] `test_install_paths_honor_xdg_metadata_but_keep_archive_in_local` — original line 35; missing docstring.
- [x] `test_installation_copies_archive_exactly_and_preserves_default_associations` — original line 48; missing docstring.
- [x] `test_dependency_warnings_do_not_block_installation` — original line 70; missing docstring.
- [x] `test_failed_staging_preserves_existing_archive_and_removes_temporaries` — original line 83; missing docstring.
- [x] `test_packaging_extracted_application_retains_code_docs_and_icons` — original line 91; missing docstring.
- [x] `test_real_desktop_validator_and_mime_database` — original line 99; missing docstring.
- [x] `test_real_gio_launcher_preserves_spaces_unicode_quotes_percent_and_multiple_files` — original line 128; missing docstring.
- [x] `test_cache_refresh_notices_and_commands_do_not_use_a_shell` — original line 150; missing docstring.
- [x] `test_cache_refresh_notices_and_commands_do_not_use_a_shell.run` — original line 153; missing docstring.
- [x] `test_dependency_probe_allows_missing_package_metadata` — original line 163; missing docstring.
- [x] `test_dependency_probe_allows_missing_package_metadata.run` — original line 167; missing docstring.
- [x] `test_dependency_probe_allows_missing_package_metadata.missing` — original line 171; missing docstring.

## [tests/platform/test_kde_places.py](../tests/platform/test_kde_places.py)

- [x] `bookmark` — original line 14; missing docstring.
- [x] `test_data_home_names_order_hidden_and_local_uri_decoding` — original line 18; missing docstring.
- [x] `test_unsupported_urls_devices_and_namespaced_xbel` — original line 26; missing docstring.
- [x] `test_fallback_missing_malformed_and_bounded_input` — original line 34; missing docstring.
- [x] `test_loading_never_stats_favorite_targets` — original line 45; missing docstring.
- [x] `test_loading_never_stats_favorite_targets.forbidden` — original line 48; missing docstring.

## [tests/platform/test_maintenance.py](../tests/platform/test_maintenance.py)

- [x] `inventory` — original line 12; missing docstring.
- [x] `test_review_has_no_writes_and_install_accepts_warnings` — original line 16; missing docstring.
- [x] `test_uninstall_keeps_packages_documents_and_other_associations` — original line 27; missing docstring.
- [x] `test_changed_target_requires_a_new_review` — original line 49; missing docstring.
- [x] `test_version_warnings_are_advisory_and_probe_uses_chosen_python` — original line 59; missing docstring.
- [x] `test_version_warnings_are_advisory_and_probe_uses_chosen_python.run` — original line 63; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice` — original line 72; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.put` — original line 76; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.Key.__init__` — original line 86; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.Key.__enter__` — original line 87; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.Key.__exit__` — original line 88; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.open_key` — original line 89; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.query` — original line 93; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.children` — original line 96; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.enum_value` — original line 98; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.enum_key` — original line 101; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.delete_value` — original line 104; missing docstring.
- [x] `test_windows_uninstall_preserves_other_handlers_and_user_choice.delete_key` — original line 105; missing docstring.

## [tests/platform/test_stable_results.py](../tests/platform/test_stable_results.py)

- [x] `test_raster_output_always_has_a_page_tuple` — original line 15; missing docstring.
- [x] `test_raster_output_always_has_a_page_tuple.compile_native` — original line 17; missing docstring.
- [x] `test_pdf_and_undo_recording_have_separate_result_contracts` — original line 25; missing docstring.
- [x] `test_pdf_and_undo_recording_have_separate_result_contracts.compile_native` — original line 26; missing docstring.
- [x] `test_wire_metadata_does_not_replace_python_annotations` — original line 39; missing docstring.
- [x] `test_wire_metadata_does_not_replace_python_annotations.native_decorator` — original line 41; missing docstring.
- [x] `test_wire_metadata_does_not_replace_python_annotations.echo` — original line 44; missing docstring.
- [x] `test_wire_decoration_failure_restores_python_annotations` — original line 53; missing docstring.
- [x] `test_wire_decoration_failure_restores_python_annotations.native_decorator` — original line 54; missing docstring.
- [x] `test_wire_decoration_failure_restores_python_annotations.echo` — original line 56; missing docstring.

## [tests/platform/test_tyx_identity.py](../tests/platform/test_tyx_identity.py)

- [x] `test_settings_namespace` — original line 19; missing docstring.
- [x] `test_desktop_and_windows_identities` — original line 28; missing docstring.

## [tests/platform/test_window_buttons_repair.py](../tests/platform/test_window_buttons_repair.py)

- [x] `installed` — original line 33; missing docstring.
- [x] `test_patch_preserves_handler_and_is_idempotent` — original line 44; missing docstring.
- [x] `test_dry_run_and_backed_up_user_override` — original line 53; missing docstring.
- [x] `test_user_local_repair_stale_plan_and_backup` — original line 64; missing docstring.
- [x] `test_refuse_symlink_escape` — original line 72; missing docstring.
- [x] `test_actual_tracking_functions_recover_recreated_active_tasks` — original line 79; missing docstring.

## [tests/platform/test_windows_installation.py](../tests/platform/test_windows_installation.py)

- [x] `environment` — original line 23; missing docstring.
- [x] `test_paths_and_current_python_fallback` — original line 36; missing docstring.
- [x] `test_console_and_gui_interpreters_keep_the_same_environment` — original line 46; missing docstring.
- [x] `test_pythonw_dependency_check_uses_console_sibling_before_writing` — original line 57; missing docstring.
- [x] `test_pythonw_dependency_check_uses_console_sibling_before_writing.run` — original line 60; missing docstring.
- [x] `test_ico_includes_small_and_large_windows_sizes` — original line 70; missing docstring.
- [x] `test_shortcut_script_quotes_paths_and_uses_windowed_interpreter` — original line 76; missing docstring.
- [x] `test_shortcut_script_quotes_paths_and_uses_windowed_interpreter.run` — original line 80; missing docstring.
- [x] `test_registration_never_takes_over_defaults_and_quotes_launch_arguments` — original line 100; missing docstring.
- [x] `test_registration_only_writes_hkcu_and_notifies_shell` — original line 115; missing docstring.
- [x] `test_registration_only_writes_hkcu_and_notifies_shell.Key.__init__` — original line 119; missing docstring.
- [x] `test_registration_only_writes_hkcu_and_notifies_shell.Key.__enter__` — original line 120; missing docstring.
- [x] `test_registration_only_writes_hkcu_and_notifies_shell.Key.__exit__` — original line 121; missing docstring.
- [x] `test_registration_only_writes_hkcu_and_notifies_shell.create` — original line 122; missing docstring.
- [x] `test_install_copies_same_archive_and_skips_linux_tools` — original line 133; missing docstring.
- [x] `test_preflight_failure_leaves_existing_installation_untouched` — original line 158; missing docstring.
- [x] `test_preflight_failure_leaves_existing_installation_untouched.fail` — original line 162; missing docstring.
- [x] `test_registry_failure_reports_usable_installed_files` — original line 171; missing docstring.
- [x] `test_shortcut_errors_are_readable_and_do_not_publish` — original line 185; missing docstring.
- [x] `test_shortcut_errors_are_readable_and_do_not_publish.run` — original line 188; missing docstring.
- [x] `test_published_shortcut_is_verified_before_install_reports_success` — original line 197; missing docstring.
- [x] `test_published_shortcut_is_verified_before_install_reports_success.verify` — original line 200; missing docstring.
- [x] `test_published_shortcut_is_verified_before_install_reports_success.fail` — original line 209; missing docstring.
- [x] `test_final_shortcut_validation_uses_destination_and_reports_failure` — original line 215; missing docstring.
- [x] `test_final_shortcut_validation_uses_destination_and_reports_failure.run` — original line 218; missing docstring.
- [x] `test_start_menu_notification_includes_link_and_programs_folder` — original line 231; missing docstring.
- [x] `test_start_menu_notification_includes_link_and_programs_folder.Function.__call__` — original line 235; missing docstring.
- [x] `test_native_shortcut_identity_and_target_roundtrip` — original line 247; missing docstring.
- [x] `test_process_identity_matches_shortcut_and_failure_is_detected` — original line 255; missing docstring.
- [x] `test_process_identity_matches_shortcut_and_failure_is_detected.Function.__call__` — original line 260; missing docstring.
- [x] `test_process_identity_matches_shortcut_and_failure_is_detected.Failure.__call__` — original line 265; missing docstring.

## [tests/services/test_archive_windows_flush.py](../tests/services/test_archive_windows_flush.py)

- [x] `test_archive_save_rejects_read_only_flush_like_windows` — original line 13; missing docstring.
- [x] `test_archive_save_rejects_read_only_flush_like_windows.tracked_open` — original line 16; missing docstring.
- [x] `test_archive_save_rejects_read_only_flush_like_windows.windows_fsync` — original line 18; missing docstring.
- [x] `test_flush_failure_preserves_archive_and_unsaved_member_edits` — original line 38; missing docstring.
- [x] `test_flush_failure_preserves_archive_and_unsaved_member_edits.failed_fsync` — original line 43; missing docstring.

## [tests/services/test_figure_render.py](../tests/services/test_figure_render.py)

- [x] `test_real_figure_and_table_png_bytes` — original line 17; missing docstring.
- [x] `test_all_prior_imports_and_build_root_for_local_and_absolute_assets` — original line 26; missing docstring.
- [x] `test_imports_in_fragments_keep_parent_order_and_skip_comments` — original line 45; missing docstring.
- [x] `test_figure_errors_returned_without_exceptions_and_root_stays_fixed` — original line 54; missing docstring.
- [x] `test_figure_zoom_is_native_and_kind_is_part_of_cache_key` — original line 64; missing docstring.
- [x] `test_document_relative_parent_paths_inside_explicit_root` — original line 75; missing docstring.
- [x] `test_configured_root_does_not_allow_dependencies_outside_it` — original line 91; missing docstring.
- [x] `test_same_relative_body_in_distinct_document_folders` — original line 101; missing docstring.

## [tests/services/test_images.py](../tests/services/test_images.py)

- [x] `make_image` — original line 11; missing docstring.
- [x] `test_raster_formats_have_pixel_dimensions_and_bounded_tiles` — original line 18; missing docstring.
- [x] `test_svg_vector_tiles_are_crisp_at_high_zoom_and_keep_transparency` — original line 27; missing docstring.
- [x] `test_transparency_is_composited_on_reusable_checkerboard` — original line 36; missing docstring.
- [x] `test_exif_orientation_and_first_animation_frame` — original line 44; missing docstring.
- [x] `test_failed_reload_retains_previous_image_and_success_updates_size` — original line 57; missing docstring.
- [x] `test_image_service_process_updates_external_replacement` — original line 66; missing docstring.
- [x] `test_image_rejects_excessive_decode_sizes` — original line 82; missing docstring.
- [x] `test_fractional_raster_tiles_match_full_resize_within_rounding` — original line 88; missing docstring.
- [x] `test_svg_is_compiled_with_typst_and_never_opened_as_svg_in_mupdf` — original line 105; missing docstring.
- [x] `test_svg_is_compiled_with_typst_and_never_opened_as_svg_in_mupdf.compile_svg` — original line 111; missing docstring.
- [x] `test_svg_is_compiled_with_typst_and_never_opened_as_svg_in_mupdf.open_pdf` — original line 113; missing docstring.
- [x] `test_typst_svg_dimensions_use_css_pixel_units` — original line 128; missing docstring.
- [x] `test_bad_svg_reload_retains_previous_typst_snapshot` — original line 133; missing docstring.

## [tests/services/test_math_fonts.py](../tests/services/test_math_fonts.py)

- [x] `test_math_preferences_migrate_persist_and_validate` — original line 17; missing docstring.
- [x] `test_math_size_and_zoom_render_natively` — original line 29; missing docstring.
- [x] `test_math_family_is_escaped_and_passed_to_typst` — original line 42; missing docstring.

## [tests/services/test_native_build.py](../tests/services/test_native_build.py)

- [x] `finish` — original line 10; missing docstring.
- [x] `test_native_archive_build_compiles_nested_entrypoint_and_root_includes` — original line 17; missing docstring.
- [x] `test_failed_native_compile_retains_previous_output` — original line 27; missing docstring.
- [x] `test_native_stop_terminates_compiler_and_releases_workspace` — original line 36; missing docstring.
- [x] `test_archive_changed_after_build_request_is_rejected` — original line 44; missing docstring.
- [x] `test_native_source_build_uses_configured_root` — original line 52; missing docstring.
- [x] `test_archive_failure_reports_member_locations_and_include_trace` — original line 63; missing docstring.

## [tests/services/test_pdf.py](../tests/services/test_pdf.py)

- [x] `make_pdf` — original line 12; missing docstring.
- [x] `test_stable_snapshot_and_tiled_rendering_survive_replacement` — original line 21; missing docstring.
- [x] `test_pdf_service_process_watch_and_cache` — original line 36; missing docstring.
- [x] `test_tiles_match_rotated_page_pixels_at_fractional_zoom` — original line 54; missing docstring.
- [x] `make_bookmarked_pdf` — original line 71; missing docstring.
- [x] `test_pdf_snapshot_contains_nested_bookmarks_and_reload_updates_them` — original line 78; missing docstring.
- [x] `make_linked_pdf` — original line 87; missing docstring.
- [x] `test_pdf_links_are_internal_only_and_match_rotated_render_coordinates` — original line 101; missing docstring.
- [x] `test_pdf_named_page_actions_resolve_within_current_document` — original line 111; missing docstring.

## [tests/services/test_preview_context.py](../tests/services/test_preview_context.py)

- [x] `test_transitive_local_bindings_retain_required_import_only` — original line 5; missing docstring.
- [x] `test_aliases_modules_and_packages` — original line 15; missing docstring.
- [x] `test_wildcard_and_dynamic_eval_are_conservative` — original line 22; missing docstring.
- [x] `test_explicit_builtin_shadowing_is_preserved` — original line 28; missing docstring.
- [x] `test_context_analysis_is_reused_without_retaining_mutable_indexes` — original line 32; missing docstring.
- [x] `test_context_cache_limits_entries_and_bypasses_large_contexts` — original line 44; missing docstring.

## [tests/services/test_quality_230.py](../tests/services/test_quality_230.py)

- [x] `test_help_rejects_nonportable_or_control_paths` — original line 20; missing docstring.
- [x] `test_stop_or_close_finishes_build_that_ignores_termination` — original line 26; missing docstring.
- [x] `test_failed_build_worker_submission_cleans_process_and_pipe` — original line 45; missing docstring.
- [x] `test_failed_build_worker_submission_cleans_process_and_pipe.record` — original line 49; missing docstring.

## [tests/services/test_render.py](../tests/services/test_render.py)

- [x] `test_real_typst_equation_png` — original line 17; missing docstring.
- [x] `test_render_error_returned` — original line 24; missing docstring.
- [x] `test_relative_import_in_context` — original line 30; missing docstring.
- [x] `test_complete_document_compilation` — original line 36; missing docstring.
- [x] `test_unused_layout_imports_do_not_break_equation` — original line 43; missing docstring.
- [x] `test_parent_import_and_local_data_keep_original_source_base` — original line 52; missing docstring.
- [x] `test_transitive_parent_import_expands_root` — original line 67; missing docstring.
- [x] `test_required_missing_import_remains_an_error` — original line 81; missing docstring.
- [x] `test_compilation_keeps_document_base_for_parent_assets` — original line 88; missing docstring.
- [x] `test_equation_render_uses_native_zoomed_ppi_without_pixel_resizing` — original line 99; missing docstring.
- [x] `test_equation_render_uses_native_zoomed_ppi_without_pixel_resizing.compile` — original line 102; missing docstring.

## [tests/services/test_render_threads.py](../tests/services/test_render_threads.py)

- [x] `test_batch_uses_distinct_threads_and_preserves_order` — original line 18; missing docstring.
- [x] `test_batch_uses_distinct_threads_and_preserves_order.fake` — original line 20; missing docstring.
- [x] `test_bounded_batches_deduplicate_and_replace_waiting_work` — original line 32; missing docstring.
- [x] `test_bounded_batches_deduplicate_and_replace_waiting_work.Pool.__init__` — original line 34; missing docstring.
- [x] `test_bounded_batches_deduplicate_and_replace_waiting_work.Pool.submit` — original line 35; missing docstring.
- [x] `test_bounded_batches_deduplicate_and_replace_waiting_work.Pool.shutdown` — original line 37; missing docstring.
- [x] `test_real_threaded_worker_keeps_parent_responsive` — original line 49; missing docstring.
- [x] `test_font_collection_is_reused_and_changed_imports_are_fresh` — original line 61; missing docstring.
- [x] `test_invalid_thread_count` — original line 71; missing docstring.
- [x] `test_clear_discards_all_old_batch_results` — original line 75; missing docstring.
- [x] `test_clear_discards_all_old_batch_results.Pool.__init__` — original line 77; missing docstring.
- [x] `test_clear_discards_all_old_batch_results.Pool.submit` — original line 78; missing docstring.
- [x] `test_clear_discards_all_old_batch_results.Pool.shutdown` — original line 81; missing docstring.

## [tests/services/test_startup.py](../tests/services/test_startup.py)

- [x] `test_independent_discovery_runs_concurrently_off_main_thread` — original line 18; missing docstring.
- [x] `test_independent_discovery_runs_concurrently_off_main_thread.spelling` — original line 21; missing docstring.
- [x] `test_independent_discovery_runs_concurrently_off_main_thread.palette` — original line 22; missing docstring.
- [x] `test_failed_startup_releases_unclaimed_spelling_service` — original line 32; missing docstring.
- [x] `test_blank_document_does_not_construct_render_pool` — original line 41; missing docstring.
- [x] `test_blank_document_does_not_construct_render_pool.unexpected` — original line 42; missing docstring.
- [x] `test_cli_help_does_not_import_gui_or_rendering` — original line 48; missing docstring.
- [x] `test_first_equation_constructs_worker_and_close_releases_it` — original line 62; missing docstring.
- [x] `test_first_equation_constructs_worker_and_close_releases_it.Pool.submit` — original line 67; missing docstring.
- [x] `test_first_equation_constructs_worker_and_close_releases_it.Pool.shutdown` — original line 69; missing docstring.
- [x] `test_first_equation_constructs_worker_and_close_releases_it.factory` — original line 70; missing docstring.
- [x] `test_optional_modules_are_not_loaded_with_the_application` — original line 78; missing docstring.

## [tests/services/test_typz.py](../tests/services/test_typz.py)

- [x] `make_archive` — original line 11; missing docstring.
- [x] `test_archive_open_render_and_save_preserve_other_members` — original line 21; missing docstring.
- [x] `test_archive_rejects_unsafe_members` — original line 39; missing docstring.
- [x] `test_archive_requires_valid_manifest_and_entrypoint` — original line 45; missing docstring.
- [x] `test_archive_conflict_does_not_overwrite_or_stage_edits` — original line 52; missing docstring.
- [x] `test_archive_invalid_manifest_edit_retains_original` — original line 63; missing docstring.
- [x] `test_archive_rejects_links_duplicates_and_expansion_limits` — original line 71; missing docstring.
- [x] `test_archive_include_index_cannot_escape_project` — original line 83; missing docstring.
- [x] `test_archive_rejects_case_conflicting_directories` — original line 92; missing docstring.

## [tests/services/test_typz_members.py](../tests/services/test_typz_members.py)

- [x] `test_create_project_and_stage_files_and_empty_folders` — original line 9; missing docstring.
- [x] `test_move_entrypoint_folder_preserves_manifest_settings` — original line 28; missing docstring.
- [x] `test_move_and_recursive_delete_retain_empty_parent_folders` — original line 43; missing docstring.
- [x] `test_invalid_move_retains_layout_and_original_archive` — original line 56; missing docstring.
- [x] `test_required_files_and_entrypoint_subtree_cannot_be_deleted` — original line 67; missing docstring.
- [x] `test_batch_add_rejects_collisions_and_over_limit_before_writing` — original line 75; missing docstring.
- [x] `test_move_uses_unsaved_manifest_bytes_and_preserves_comments` — original line 86; missing docstring.
- [x] `test_structure_conflict_preserves_pending_changes_for_save_as` — original line 97; missing docstring.
- [x] `test_implicit_parent_of_an_empty_directory_can_be_modified` — original line 109; missing docstring.
- [x] `test_manifest_write_failure_rolls_back_entrypoint_move` — original line 120; missing docstring.
- [x] `test_manifest_write_failure_rolls_back_entrypoint_move.fail` — original line 125; missing docstring.
- [x] `test_import_copy_failure_leaves_no_partial_members` — original line 133; missing docstring.
- [x] `test_import_copy_failure_leaves_no_partial_members.copy_or_fail` — original line 138; missing docstring.

## [tests/settings/test_brackets.py](../tests/settings/test_brackets.py)

- [x] `test_bracket_defaults_and_round_trip` — original line 10; missing docstring.
- [x] `test_invalid_bracket_preferences` — original line 19; missing docstring.

## [tests/settings/test_build_configurations.py](../tests/settings/test_build_configurations.py)

- [x] `test_legacy_build_settings_become_default_profile` — original line 11; missing docstring.
- [x] `test_switch_profiles_updates_every_legacy_field_and_preserves_other_profiles` — original line 20; missing docstring.
- [x] `test_invalid_profile_updates_do_not_write_preferences` — original line 33; missing docstring.
- [x] `test_invalid_stored_profiles_fall_back_to_existing_build_settings` — original line 39; missing docstring.
- [x] `test_empty_configurations_stay_empty_through_edits_and_reload` — original line 44; missing docstring.

## [tests/settings/test_configuration_files.py](../tests/settings/test_configuration_files.py)

- [x] `files` — original line 12; missing docstring.
- [x] `test_legacy_migrates_every_field_without_writing_on_open` — original line 16; missing docstring.
- [x] `test_only_changed_categories_are_replaced_and_suspension_covers_all` — original line 33; missing docstring.
- [x] `test_categories_override_legacy_only_with_their_own_keys` — original line 45; missing docstring.
- [x] `test_save_failure_restores_all_files_and_memory` — original line 55; missing docstring.
- [x] `test_save_failure_restores_all_files_and_memory.fail` — original line 60; missing docstring.
- [x] `test_complete_export_import_roundtrips_split_files` — original line 73; missing docstring.
- [x] `test_defaults_need_no_file_access_and_reset_every_category` — original line 80; missing docstring.

## [tests/settings/test_default_palette.py](../tests/settings/test_default_palette.py)

- [x] `test_all_defaults_are_available_as_chooser_swatches` — original line 9; missing docstring.
- [x] `test_fresh_preferences_use_the_same_background_and_preserve_custom_choices` — original line 19; missing docstring.

## [tests/settings/test_dock_dimensions.py](../tests/settings/test_dock_dimensions.py)

- [x] `test_dock_sizes_and_floating_geometry_persist` — original line 15; missing docstring.
- [x] `test_invalid_layout_never_overwrites_preferences` — original line 26; missing docstring.
- [x] `test_invalid_saved_layout_uses_safe_defaults` — original line 33; missing docstring.
- [x] `test_hidden_panel_edges_migrate_and_survive_unrelated_saves` — original line 39; missing docstring.

## [tests/settings/test_equation_colors.py](../tests/settings/test_equation_colors.py)

- [x] `test_old_background_and_border_are_carried_forward` — original line 10; missing docstring.
- [x] `test_migration_preserves_explicit_distinct_colors_and_is_idempotent` — original line 20; missing docstring.

## [tests/settings/test_merge_choices.py](../tests/settings/test_merge_choices.py)

- [x] `test_merge_parts_reconstruct_versions_and_preserve_automatic_results` — original line 21; missing docstring.
- [x] `test_merge_parts_reconstruct_versions_and_preserve_automatic_results.text` — original line 24; missing docstring.
- [x] `test_adjacent_changes_are_one_region_and_separate_changes_have_common_source` — original line 32; missing docstring.
- [x] `test_strengthened_colors_upgrade_old_defaults_once_and_preserve_custom_values` — original line 39; missing docstring.

## [tests/settings/test_preferences.py](../tests/settings/test_preferences.py)

- [x] `test_missing_corrupt_and_unknown_preferences` — original line 11; missing docstring.
- [x] `test_preferences_round_trip` — original line 19; missing docstring.
- [x] `test_background_default_validation_and_legacy_settings` — original line 26; missing docstring.
- [x] `test_background_and_toolbar_preferences_preserve_each_other` — original line 39; missing docstring.
- [x] `test_workspace_settings_persist_together` — original line 53; missing docstring.
- [x] `test_build_output_dock_migrates_legacy_settings` — original line 64; missing docstring.

## [tests/settings/test_preview_options.py](../tests/settings/test_preview_options.py)

- [x] `test_rendering_defaults_and_independent_persistence` — original line 14; missing docstring.
- [x] `test_invalid_rendering_settings_do_not_overwrite_preferences` — original line 28; missing docstring.

## [tests/settings/test_preview_root.py](../tests/settings/test_preview_root.py)

- [x] `test_default_and_independent_persistent_directories` — original line 14; missing docstring.
- [x] `test_old_preview_location_is_migrated_once` — original line 29; missing docstring.
- [x] `test_invalid_preview_root_type_does_not_replace_preferences` — original line 38; missing docstring.

## [tests/settings/test_quality_229.py](../tests/settings/test_quality_229.py)

- [x] `test_excessive_regex_reports_validation_error` — original line 18; missing docstring.
- [x] `test_path_and_timestamp_validation` — original line 22; missing docstring.
- [x] `test_huge_stored_zoom_uses_safe_default` — original line 28; missing docstring.

## [tests/settings/test_recent_files.py](../tests/settings/test_recent_files.py)

- [x] `test_recent_files_persist_deduplicate_trim_and_preserve_other_settings` — original line 14; missing docstring.
- [x] `test_invalid_stored_recent_limit_falls_back_and_invalid_saves_refuse` — original line 30; missing docstring.

## [tests/settings/test_settings_archive.py](../tests/settings/test_settings_archive.py)

- [x] `test_zip_contains_selected_configuration_files_and_all_by_default` — original line 12; missing docstring.
- [x] `test_partial_import_preserves_every_other_category` — original line 23; missing docstring.
- [x] `test_unsupported_or_empty_selection_never_overwrites_archive` — original line 34; missing docstring.
- [x] `test_bad_archive_rejected_without_extracting` — original line 50; missing docstring.
- [x] `test_unselected_invalid_category_is_not_applied` — original line 58; missing docstring.

## [tests/settings/test_toolbars.py](../tests/settings/test_toolbars.py)

- [x] `test_roundtrip_and_unrelated_saves` — original line 11; missing docstring.
- [x] `test_invalid_layout_cannot_overwrite_saved_preferences` — original line 21; missing docstring.

## [tests/settings/test_transfer.py](../tests/settings/test_transfer.py)

- [x] `test_full_settings_roundtrip_includes_workspace_and_profiles` — original line 12; missing docstring.
- [x] `test_color_scheme_roundtrip_and_invalid_data` — original line 21; missing docstring.
- [x] `test_bad_settings_never_mutate_current_preferences` — original line 30; missing docstring.

## [tests/settings/test_zoom.py](../tests/settings/test_zoom.py)

- [x] `test_zoom_steps` — original line 16; missing docstring.
- [x] `test_legacy_default_zoom_migrates_and_new_settings_are_validated` — original line 20; missing docstring.

## [tests/ui/test_about_gui.py](../tests/ui/test_about_gui.py)

- [x] `test_about_shares_logo_and_shows_brief_history` — original line 17; missing docstring.
- [x] `test_help_about_opens_modal_and_closes_normally` — original line 33; missing docstring.
- [x] `test_help_about_opens_modal_and_closes_normally.close_when_open` — original line 35; missing docstring.
- [x] `test_splash_has_no_extra_frame_behind_logo` — original line 46; missing docstring.

## [tests/ui/test_audit_gui.py](../tests/ui/test_audit_gui.py)

- [x] `test_equation_can_apply_after_background_cache_evicts_preview` — original line 13; missing docstring.
- [x] `test_bad_equation_png_does_not_interrupt_polling` — original line 23; missing docstring.
- [x] `test_idle_poll_walks_render_sessions_once` — original line 33; missing docstring.
- [x] `test_idle_poll_walks_render_sessions_once.sessions` — original line 37; missing docstring.
- [x] `test_closed_spell_overlay_rejects_late_callbacks` — original line 44; missing docstring.

## [tests/ui/test_beos_theme.py](../tests/ui/test_beos_theme.py)

- [x] `test_embedded_theme_registers_without_selecting_or_removing_other_themes` — original line 22; missing docstring.
- [x] `test_preferences_select_beos_and_can_switch_back` — original line 32; missing docstring.
- [x] `test_beos_scroll_arrows_spinbox_and_checkbutton_still_work` — original line 48; missing docstring.
- [x] `test_tall_combobox_keeps_one_centered_arrow_and_opens_from_button` — original line 90; missing docstring.

## [tests/ui/test_build_configurations_gui.py](../tests/ui/test_build_configurations_gui.py)

- [x] `test_toolbar_and_menu_share_persistent_configuration_selection` — original line 16; missing docstring.
- [x] `test_preferences_copy_rename_apply_and_cancel_keep_all_settings` — original line 30; missing docstring.
- [x] `native_profile` — original line 49; missing docstring.
- [x] `test_native_archive_build_saves_changes_opens_pdf_and_reuses_tab` — original line 54; missing docstring.
- [x] `test_archive_rebuild_refreshes_visible_pdf_without_switching_panes` — original line 74; missing docstring.
- [x] `test_native_build_is_independent_of_archive_tab_lifetime` — original line 92; missing docstring.
- [x] `test_native_failure_keeps_previous_pdf_and_reports_error` — original line 101; missing docstring.

## [tests/ui/test_buttons_docks_gui.py](../tests/ui/test_buttons_docks_gui.py)

- [x] `test_icon_button_sizes_follow_their_icon_and_text_after_font_changes` — original line 17; missing docstring.
- [x] `test_edge_resize_and_float_geometry_are_saved` — original line 34; missing docstring.
- [x] `test_layout_dimensions_are_restored_by_a_new_application` — original line 53; missing docstring.
- [x] `test_preferences_footer_buttons_are_visible_at_large_interface_font` — original line 70; missing docstring.

## [tests/ui/test_changed_words_gui.py](../tests/ui/test_changed_words_gui.py)

- [x] `setup_spelling` — original line 13; missing docstring.
- [x] `setup_spelling.check` — original line 16; missing docstring.
- [x] `finish` — original line 26; missing docstring.
- [x] `test_new_word_keeps_same_line_mistakes_and_never_rechecks_neighbors` — original line 30; missing docstring.
- [x] `test_delete_whole_word_keeps_adjacent_squiggle_and_cleans_deleted_marks` — original line 43; missing docstring.
- [x] `test_splitting_joining_and_accumulated_keystrokes_check_only_changed_words` — original line 52; missing docstring.
- [x] `test_new_url_removes_old_squiggle_and_prefix_removal_checks_newly_eligible_words` — original line 62; missing docstring.
- [x] `test_whole_word_replacement_releases_old_marks` — original line 72; missing docstring.
- [x] `test_random_edits_match_fresh_spelling_without_orphaned_records` — original line 84; missing docstring.

## [tests/ui/test_classic_themes_gui.py](../tests/ui/test_classic_themes_gui.py)

- [x] `test_classic_theme_registration_and_states` — original line 17; missing docstring.
- [x] `test_classic_themes_fit_large_controls_and_preserve_editor_colors` — original line 36; missing docstring.

## [tests/ui/test_code_editing_gui.py](../tests/ui/test_code_editing_gui.py)

- [x] `test_code_typing_reparses_only_local_expression` — original line 12; missing docstring.
- [x] `test_code_typing_reparses_only_local_expression.unexpected` — original line 17; missing docstring.
- [x] `test_control_flow_and_chains_have_complete_code_style` — original line 36; missing docstring.
- [x] `test_delimiter_edits_take_full_parse_and_recover` — original line 45; missing docstring.
- [x] `test_declaration_edits_refresh_dependent_equations_after_typing` — original line 59; missing docstring.
- [x] `test_argument_field_shares_one_index_after_typing_pause` — original line 74; missing docstring.
- [x] `test_argument_field_shares_one_index_after_typing_pause.parse` — original line 80; missing docstring.

## [tests/ui/test_color_categories_gui.py](../tests/ui/test_color_categories_gui.py)

- [x] `test_color_tree_groups_each_role_and_category_rows_are_not_editable` — original line 13; missing docstring.
- [x] `test_larger_example_contains_all_colors_equations_and_an_inline_element` — original line 26; missing docstring.
- [x] `test_unsaved_colors_update_every_sample_without_changing_document` — original line 39; missing docstring.

## [tests/ui/test_color_chooser_gui.py](../tests/ui/test_color_chooser_gui.py)

- [x] `test_palette_has_three_selectable_bordered_variants_per_color` — original line 13; missing docstring.
- [x] `test_hex_input_and_hsv_sliders_stay_in_sync` — original line 30; missing docstring.
- [x] `test_hue_and_saturation_survive_slider_changes_through_black` — original line 47; missing docstring.
- [x] `test_cancel_after_hsv_edit_preserves_cancel_result` — original line 62; missing docstring.

## [tests/ui/test_command_icons_gui.py](../tests/ui/test_command_icons_gui.py)

- [x] `buttons` — original line 17; missing docstring.
- [x] `assert_icons` — original line 23; missing docstring.
- [x] `test_commands_use_configured_monospace_font_after_fonts_and_zoom` — original line 29; missing docstring.
- [x] `test_commands_use_configured_monospace_font_after_fonts_and_zoom.check` — original line 31; missing docstring.
- [x] `test_preferences_help_and_file_buttons_have_icons` — original line 44; missing docstring.
- [x] `test_prompt_buttons_results_and_nested_grab_restore` — original line 52; missing docstring.
- [x] `test_color_dialog_icons_hex_rgb_and_cancel` — original line 69; missing docstring.
- [x] `test_compatibility_prompt_apis_return_existing_types` — original line 80; missing docstring.
- [x] `test_compatibility_prompt_apis_return_existing_types.finish` — original line 81; missing docstring.

## [tests/ui/test_command_preview_gui.py](../tests/ui/test_command_preview_gui.py)

- [x] `command` — original line 21; missing docstring.
- [x] `test_body_png_preserves_arguments_label_and_click_editor` — original line 29; missing docstring.
- [x] `test_command_imports_and_assets_use_document_folder_inside_preview_root` — original line 53; missing docstring.
- [x] `test_command_image_survives_prose_edits_and_import_changes_refresh_it` — original line 73; missing docstring.
- [x] `test_command_failure_keeps_recursive_source_and_gray_error` — original line 93; missing docstring.
- [x] `test_command_preview_tracks_native_zoom_palette_and_root_and_recovers` — original line 107; missing docstring.
- [x] `test_visible_command_resizes_when_delayed_image_arrives` — original line 127; missing docstring.

## [tests/ui/test_comments_gui.py](../tests/ui/test_comments_gui.py)

- [x] `assert_comment` — original line 16; missing docstring.
- [x] `test_comments_override_commands_and_follow_live_edits` — original line 23; missing docstring.
- [x] `test_comment_color_preferences_preview_persistence_and_source_view` — original line 32; missing docstring.
- [x] `test_comments_in_folded_and_open_fields` — original line 42; missing docstring.
- [x] `test_strings_raw_and_urls_are_not_comments` — original line 55; missing docstring.

## [tests/ui/test_compare_view.py](../tests/ui/test_compare_view.py)

- [x] `test_gap_positions_for_insert_delete_replace_and_final_newline` — original line 20; missing docstring.
- [x] `test_anchor_uses_nearest_visible_common_line_in_either_direction` — original line 29; missing docstring.
- [x] `test_new_default_accents_and_custom_colors_persist` — original line 43; missing docstring.
- [x] `test_ctrl_m_upgrade_preserves_custom_bindings_and_explicit_new_unbinding` — original line 56; missing docstring.

## [tests/ui/test_compare_view_gui.py](../tests/ui/test_compare_view_gui.py)

- [x] `test_comparison_backgrounds_and_gaps_do_not_change_source` — original line 20; missing docstring.
- [x] `test_scrolling_tracks_common_center_both_ways_and_scrollbar` — original line 42; missing docstring.
- [x] `test_refresh_replaces_stale_decorations_and_handles_empty_file` — original line 62; missing docstring.
- [x] `test_ctrl_m_inserts_empty_inline_math_and_can_be_remapped` — original line 76; missing docstring.

## [tests/ui/test_completion.py](../tests/ui/test_completion.py)

- [x] `test_command_prefix_and_escaping` — original line 7; missing docstring.
- [x] `test_broad_symbol_data_and_progressive_filter` — original line 16; missing docstring.

## [tests/ui/test_component_autosize_gui.py](../tests/ui/test_component_autosize_gui.py)

- [x] `fits_text` — original line 16; missing docstring.
- [x] `test_open_fields_grow_shrink_and_fit_wrapping` — original line 23; missing docstring.
- [x] `test_open_body_reflows_after_width_and_zoom_changes` — original line 40; missing docstring.
- [x] `test_nested_equation_editor_height_is_included` — original line 50; missing docstring.

## [tests/ui/test_component_cleanup_gui.py](../tests/ui/test_component_cleanup_gui.py)

- [x] `fake_spelling` — original line 15; missing docstring.
- [x] `fake_spelling.request` — original line 18; missing docstring.
- [x] `test_spelling_correction_then_figure_apply` — original line 27; missing docstring.
- [x] `test_dispose_editor_after_native_parent_already_destroyed` — original line 59; missing docstring.
- [x] `test_discard_figure_with_spelling_marks_and_pending_work` — original line 75; missing docstring.

## [tests/ui/test_controller_boundaries.py](../tests/ui/test_controller_boundaries.py)

- [x] `test_preview_queue_uses_registrations_without_editor_internals` — original line 12; missing docstring.
- [x] `test_split_views_share_model_and_own_editing_controllers` — original line 26; missing docstring.
- [x] `test_component_facade_preserves_class_identity` — original line 36; missing docstring.
- [x] `test_preview_owner_requires_only_zoom` — original line 48; missing docstring.
- [x] `test_argument_editor_cancels_its_own_highlight_callback` — original line 67; missing docstring.

## [tests/ui/test_copy_reference_gui.py](../tests/ui/test_copy_reference_gui.py)

- [x] `test_copy_clicked_reference_preserves_selection_and_document` — original line 18; missing docstring.
- [x] `test_labeled_equation_and_readonly_caption_offer_reference_copy` — original line 31; missing docstring.
- [x] `test_code_label_reference_copies_markup_reference` — original line 42; missing docstring.
- [x] `test_prose_and_raw_text_do_not_offer_reference_copy` — original line 52; missing docstring.

## [tests/ui/test_display_equation_layout_gui.py](../tests/ui/test_display_equation_layout_gui.py)

- [x] `test_folded_display_equation_fills_editor_and_wraps_following_text` — original line 14; missing docstring.
- [x] `test_open_display_equation_wraps_instead_of_shrinking_after_prose` — original line 28; missing docstring.
- [x] `test_inline_equation_stays_with_surrounding_prose` — original line 38; missing docstring.
- [x] `test_nested_body_display_equation_uses_local_editor_width` — original line 46; missing docstring.
- [x] `test_folded_caption_display_equation_wraps_and_keeps_its_image` — original line 56; missing docstring.
- [x] `test_surrounding_typing_preserves_display_equation_widget_and_image` — original line 68; missing docstring.
- [x] `test_display_equation_is_left_aligned_and_uses_its_background_preference` — original line 79; missing docstring.
- [x] `test_nested_display_background_ignores_palette_background_changes` — original line 90; missing docstring.
- [x] `test_display_draft_preview_uses_its_background_and_is_left_aligned` — original line 105; missing docstring.
- [x] `test_display_equation_has_a_gray_border_around_its_full_box` — original line 113; missing docstring.

## [tests/ui/test_edge_bars_gui.py](../tests/ui/test_edge_bars_gui.py)

- [x] `test_edge_tabs_collapse_and_restore_panel_and_reclaim_width` — original line 17; missing docstring.
- [x] `test_moved_hidden_panel_restores_its_edge_and_persists` — original line 32; missing docstring.
- [x] `test_float_removes_tab_and_close_restores_it_without_losing_content` — original line 45; missing docstring.
- [x] `test_find_border_tab_and_keyboard_and_typing_do_not_rebuild_tabs` — original line 58; missing docstring.
- [x] `test_edge_tab_theme_font_updates_and_focus_survives_hiding` — original line 73; missing docstring.

## [tests/ui/test_editing_features_gui.py](../tests/ui/test_editing_features_gui.py)

- [x] `focus` — original line 14; missing docstring.
- [x] `tab_point` — original line 18; missing docstring.
- [x] `test_dragging_tabs_updates_model_and_keeps_document_state` — original line 28; missing docstring.
- [x] `test_small_tab_motion_does_not_reorder_and_close_area_is_not_dragged` — original line 46; missing docstring.
- [x] `_tab_at` — original line 59; missing docstring.
- [x] `test_control_arrows_move_and_select_words_in_document` — original line 65; missing docstring.
- [x] `test_control_arrows_in_equation_drafts` — original line 79; missing docstring.
- [x] `test_word_movement_treats_folded_components_atomically` — original line 88; missing docstring.
- [x] `test_latex_completion_in_main_editor_is_one_undo_step` — original line 97; missing docstring.
- [x] `test_latex_completion_in_nested_caption_and_body` — original line 107; missing docstring.
- [x] `test_label_completion_keeps_priority_with_both_completers_installed` — original line 118; missing docstring.
- [x] `test_latex_completion_opens_while_typing_in_document` — original line 126; missing docstring.
- [x] `test_completion_and_word_movement_in_argument_fields` — original line 135; missing docstring.
- [x] `test_dragging_a_tab_preserves_split_views_and_staged_draft` — original line 149; missing docstring.

## [tests/ui/test_editor_colors.py](../tests/ui/test_editor_colors.py)

- [x] `test_legacy_background_migrates_and_palette_persists` — original line 19; missing docstring.
- [x] `test_invalid_palette_is_rejected_without_writing` — original line 35; missing docstring.
- [x] `test_every_color_is_in_exactly_one_category` — original line 45; missing docstring.

## [tests/ui/test_editor_colors_gui.py](../tests/ui/test_editor_colors_gui.py)

- [x] `test_reference_tokens_share_the_label_tag_in_main_and_nested_editors` — original line 23; missing docstring.
- [x] `test_reference_tokens_share_the_label_tag_in_main_and_nested_editors.tokens` — original line 25; missing docstring.
- [x] `test_colors_apply_to_existing_nested_widgets_and_reload` — original line 36; missing docstring.
- [x] `test_equation_palette_changes_rendering_and_cache_identity` — original line 67; missing docstring.
- [x] `test_invalid_colors_keep_dialog_open_and_current_colors_unchanged` — original line 77; missing docstring.
- [x] `test_restoring_defaults_applies_the_shared_parchment_palette` — original line 87; missing docstring.

## [tests/ui/test_editor_menu_gui.py](../tests/ui/test_editor_menu_gui.py)

- [x] `popup` — original line 20; missing docstring.
- [x] `labels` — original line 30; missing docstring.
- [x] `test_cut_copy_paste_selection_and_undo_use_canonical_typst` — original line 33; missing docstring.
- [x] `test_spelling_suggestions_and_dictionary_actions_are_flat_partition` — original line 47; missing docstring.
- [x] `test_reference_jump_and_folded_component_actions` — original line 62; missing docstring.
- [x] `test_plain_context_and_loading_state_disable_unavailable_actions` — original line 78; missing docstring.
- [x] `test_raw_equation_and_figure_body_fields_have_appropriate_context_menus` — original line 94; missing docstring.
- [x] `test_clicking_rendered_figure_image_opens_context_without_unfolding` — original line 113; missing docstring.
- [x] `test_copy_and_cut_preserve_a_folded_object_at_end_of_document` — original line 126; missing docstring.
- [x] `test_definition_in_include_opens_its_document` — original line 135; missing docstring.
- [x] `test_keyboard_menu_shortcut_can_be_reconfigured` — original line 147; missing docstring.
- [x] `test_read_only_caption_context_prevents_mutation_and_opens_editor` — original line 162; missing docstring.

## [tests/ui/test_emphasis_gui.py](../tests/ui/test_emphasis_gui.py)

- [x] `face` — original line 14; missing docstring.
- [x] `test_bold_italic_combined_and_functions` — original line 22; missing docstring.
- [x] `test_heading_term_and_raw_overrides` — original line 34; missing docstring.
- [x] `test_fast_typing_and_font_zoom_changes` — original line 45; missing docstring.
- [x] `test_caption_and_recursive_body_editors` — original line 55; missing docstring.

## [tests/ui/test_equation_colors_gui.py](../tests/ui/test_equation_colors_gui.py)

- [x] `test_independent_equation_backgrounds_and_borders_apply_live` — original line 15; missing docstring.
- [x] `test_nested_equations_use_their_distinct_palette_roles` — original line 35; missing docstring.
- [x] `test_draft_background_and_border_follow_equation_mode` — original line 48; missing docstring.
- [x] `test_colors_preferences_expose_all_equation_roles` — original line 60; missing docstring.

## [tests/ui/test_equation_line_gui.py](../tests/ui/test_equation_line_gui.py)

- [x] `test_typing_on_equation_line_keeps_view_and_image` — original line 15; missing docstring.
- [x] `test_typing_on_equation_line_keeps_view_and_image.queue` — original line 25; missing docstring.
- [x] `test_typing_on_equation_line_keeps_view_and_image.configure` — original line 28; missing docstring.
- [x] `test_same_line_structural_edits_keep_equation_but_math_change_updates_it` — original line 44; missing docstring.
- [x] `test_nested_editors_keep_same_line_equations_mapped` — original line 64; missing docstring.

## [tests/ui/test_equation_stability_gui.py](../tests/ui/test_equation_stability_gui.py)

- [x] `ready` — original line 19; missing docstring.
- [x] `test_displayed_equations_survive_cache_cleanup_and_real_keypresses` — original line 24; missing docstring.
- [x] `test_displayed_equations_survive_cache_cleanup_and_real_keypresses.configure` — original line 33; missing docstring.
- [x] `test_equation_draft_keeps_previous_preview_until_new_render_completes` — original line 51; missing docstring.
- [x] `test_image_owner_is_released_when_equation_widget_is_destroyed` — original line 66; missing docstring.
- [x] `test_equation_editor_immediately_adopts_displayed_photo_without_rendering` — original line 77; missing docstring.
- [x] `test_nested_equation_editor_adopts_its_fragment_image` — original line 93; missing docstring.
- [x] `test_cached_image_is_not_reused_for_changed_render_settings` — original line 102; missing docstring.
- [x] `test_equation_edits_share_analysis_and_cancel_preview_timer` — original line 113; missing docstring.
- [x] `test_equation_edits_share_analysis_and_cancel_preview_timer.analyze` — original line 117; missing docstring.
- [x] `test_unchanged_result_does_not_emit_preview_changed` — original line 131; missing docstring.

## [tests/ui/test_external_files_gui.py](../tests/ui/test_external_files_gui.py)

- [x] `loaded` — original line 17; missing docstring.
- [x] `changed` — original line 22; missing docstring.
- [x] `test_background_notice_keep_editing_and_reload_undo` — original line 27; missing docstring.
- [x] `test_dirty_reload_decline_and_inline_draft_are_preserved` — original line 40; missing docstring.
- [x] `test_review_merge_preserves_enter_and_requires_save` — original line 55; missing docstring.
- [x] `test_review_rechecks_disk_and_refresh_preserves_manual_merge` — original line 70; missing docstring.
- [x] `test_overlapping_merge_cannot_be_applied_with_markers` — original line 86; missing docstring.
- [x] `test_unopened_include_index_updates_and_self_save_is_not_reported` — original line 96; missing docstring.
- [x] `test_removed_file_requires_explicit_recreate` — original line 108; missing docstring.
- [x] `test_inactive_tab_notice_does_not_change_active_document` — original line 118; missing docstring.
- [x] `test_invalid_utf8_notice_recovers_without_replacing_buffer` — original line 128; missing docstring.
- [x] `test_slow_disk_read_runs_off_ui_thread_and_stale_tab_callbacks_are_dropped` — original line 137; missing docstring.
- [x] `test_slow_disk_read_runs_off_ui_thread_and_stale_tab_callbacks_are_dropped.slow` — original line 141; missing docstring.
- [x] `test_action_read_does_not_apply_old_path_after_save_as` — original line 156; missing docstring.
- [x] `test_review_cannot_apply_to_document_renamed_after_review_started` — original line 165; missing docstring.
- [x] `test_file_menu_review_is_single_modal_and_monitor_callbacks_keep_running` — original line 177; missing docstring.
- [x] `test_file_menu_review_is_single_modal_and_monitor_callbacks_keep_running.show` — original line 180; missing docstring.

## [tests/ui/test_figure_copy_reference_gui.py](../tests/ui/test_figure_copy_reference_gui.py)

- [x] `test_folded_figure_copy_reference_and_unlabeled_figure` — original line 13; missing docstring.
- [x] `test_figure_indicator_context_menu_routes_to_reference_copy` — original line 28; missing docstring.

## [tests/ui/test_figure_geometry_gui.py](../tests/ui/test_figure_geometry_gui.py)

- [x] `png` — original line 16; missing docstring.
- [x] `visible_pending_figure` — original line 21; missing docstring.
- [x] `assert_body_fits` — original line 31; missing docstring.
- [x] `test_visible_figure_expands_after_delayed_image_delivery` — original line 40; missing docstring.
- [x] `test_replacement_images_and_error_rows_resize_without_window_resizing` — original line 50; missing docstring.

## [tests/ui/test_figure_preview_gui.py](../tests/ui/test_figure_preview_gui.py)

- [x] `ready` — original line 15; missing docstring.
- [x] `test_background_body_image_clicks_into_existing_editor` — original line 20; missing docstring.
- [x] `test_body_errors_show_short_gray_message_under_source` — original line 37; missing docstring.
- [x] `test_prose_typing_preserves_native_image_and_request` — original line 49; missing docstring.
- [x] `test_preview_root_change_keeps_previous_image_until_error_then_recovers` — original line 59; missing docstring.
- [x] `test_preceding_import_edit_invalidates_figure_only` — original line 76; missing docstring.
- [x] `test_zoom_requests_native_figure_size_and_bad_png_is_contained` — original line 93; missing docstring.

## [tests/ui/test_file_dialogs.py](../tests/ui/test_file_dialogs.py)

- [x] `test_scan_filters_files_keeps_folders_and_handles_uppercase` — original line 12; missing docstring.
- [x] `test_file_sizes` — original line 23; missing docstring.

## [tests/ui/test_file_drop_gui.py](../tests/ui/test_file_drop_gui.py)

- [x] `row_position` — original line 41; missing docstring.
- [x] `test_native_drops_open_multiple_files_in_the_pointed_pane` — original line 46; missing docstring.
- [x] `test_archive_drop_uses_pointed_folder_and_preserves_disk_until_save` — original line 65; missing docstring.
- [x] `test_archive_drop_collision_is_atomic_and_does_not_open_tabs` — original line 86; missing docstring.
- [x] `test_invalid_drop_and_closed_destination_are_rejected` — original line 99; missing docstring.
- [x] `test_archive_icons_identify_folders_and_file_types_and_are_reused` — original line 113; missing docstring.
- [x] `test_native_extension_failure_preserves_normal_editing_and_cleanup` — original line 123; missing docstring.
- [x] `test_native_extension_failure_preserves_normal_editing_and_cleanup.unavailable` — original line 126; missing docstring.

## [tests/ui/test_file_opening_gui.py](../tests/ui/test_file_opening_gui.py)

- [x] `test_open_builds_only_final_document_and_navigation_once` — original line 16; missing docstring.
- [x] `test_open_builds_only_final_document_and_navigation_once.no_blank` — original line 20; missing docstring.
- [x] `test_open_builds_only_final_document_and_navigation_once.projection` — original line 23; missing docstring.
- [x] `test_open_builds_only_final_document_and_navigation_once.navigation` — original line 27; missing docstring.
- [x] `test_open_builds_only_final_document_and_navigation_once.configure_style` — original line 30; missing docstring.
- [x] `test_open_builds_only_final_document_and_navigation_once.map_style` — original line 33; missing docstring.
- [x] `test_pdf_open_does_not_run_typst_project_indexing` — original line 43; missing docstring.
- [x] `test_pdf_open_does_not_run_typst_project_indexing.no_source_index` — original line 47; missing docstring.

## [tests/ui/test_for_loops_gui.py](../tests/ui/test_for_loops_gui.py)

- [x] `test_whole_loop_and_only_loop_has_command_style` — original line 19; missing docstring.
- [x] `test_loop_styling_updates_after_body_edits` — original line 27; missing docstring.
- [x] `test_for_in_inline_argument_editor` — original line 37; missing docstring.

## [tests/ui/test_formatting_debounce_gui.py](../tests/ui/test_formatting_debounce_gui.py)

- [x] `pump` — original line 12; missing docstring.
- [x] `test_formatting_restarts_on_each_edit_and_retains_selection` — original line 17; missing docstring.
- [x] `test_formatting_restarts_on_each_edit_and_retains_selection.record` — original line 20; missing docstring.
- [x] `test_pending_formatting_uses_latest_source_in_both_views_and_cancels_on_close` — original line 34; missing docstring.
- [x] `test_argument_field_waits_through_idle_turns_before_parsing` — original line 46; missing docstring.
- [x] `test_argument_field_waits_through_idle_turns_before_parsing.parse` — original line 50; missing docstring.
- [x] `test_typing_updates_titles_only_when_the_visible_dirty_state_changes` — original line 57; missing docstring.
- [x] `test_typing_updates_titles_only_when_the_visible_dirty_state_changes.record` — original line 60; missing docstring.

## [tests/ui/test_global_menu_gui.py](../tests/ui/test_global_menu_gui.py)

- [x] `collect_tk_on_owner_thread` — original line 26; missing docstring.
- [x] `desktop` — original line 35; missing docstring.
- [x] `desktop.TestBus.__init__` — original line 46; missing docstring.
- [x] `desktop.Registrar.__init__` — original line 55; missing docstring.
- [x] `desktop.Registrar.RegisterWindow` — original line 57; missing docstring.
- [x] `desktop.Registrar.UnregisterWindow` — original line 60; missing docstring.
- [x] `desktop.run` — original line 61; missing docstring.
- [x] `desktop.run.setup` — original line 63; missing docstring.
- [x] `desktop.run.setup.capture` — original line 65; missing docstring.
- [x] `desktop.call` — original line 78; missing docstring.
- [x] `result` — original line 87; missing docstring.
- [x] `locate` — original line 94; missing docstring.
- [x] `test_real_registrar_layout_actions_state_and_service_restart` — original line 101; missing docstring.
- [x] `test_dynamic_prepare_and_modal_action_guard` — original line 151; missing docstring.
- [x] `test_without_bus_or_bindings_local_menus_remain_available` — original line 180; missing docstring.
- [x] `test_repeated_global_actions_keep_focus_registration_and_topology` — original line 197; missing docstring.
- [x] `test_repeated_global_actions_keep_focus_registration_and_topology.listen` — original line 214; missing docstring.
- [x] `test_repeated_global_actions_keep_focus_registration_and_topology.listen.receive` — original line 215; missing docstring.
- [x] `test_workaround_recovers_stale_consumer_after_action_and_open` — original line 239; missing docstring.
- [x] `test_workaround_recovers_stale_consumer_after_action_and_open.old_call` — original line 259; missing docstring.
- [x] `test_workaround_recovers_stale_consumer_after_action_and_open.old_close` — original line 264; missing docstring.
- [x] `test_recovery_waits_for_modal_close_and_coalesces` — original line 293; missing docstring.
- [x] `test_recovery_does_not_interrupt_an_open_desktop_menu` — original line 312; missing docstring.

## [tests/ui/test_gui.py](../tests/ui/test_gui.py)

- [x] `app` — original line 23; missing docstring.
- [x] `wait_for` — original line 35; missing docstring.
- [x] `set_document` — original line 43; missing docstring.
- [x] `test_projection_mapping_unicode_and_atomic_deletion` — original line 49; missing docstring.
- [x] `test_clipboard_uses_source_and_paste_replaces_selection` — original line 63; missing docstring.
- [x] `test_source_mode_preserves_entire_document` — original line 77; missing docstring.
- [x] `test_inline_apply_cancel_and_error` — original line 90; missing docstring.
- [x] `test_render_cards_and_save_source` — original line 114; missing docstring.
- [x] `test_real_keyboard_typing_backspace_and_selection` — original line 124; missing docstring.
- [x] `test_rename_labeled_target_ui_command` — original line 144; missing docstring.
- [x] `test_arrow_keys_and_forward_delete_around_equation` — original line 154; missing docstring.
- [x] `test_reference_picker_inserts_existing_label` — original line 169; missing docstring.
- [x] `test_prose_edits_retain_widgets_images_and_requests` — original line 180; missing docstring.
- [x] `test_prose_edits_retain_widgets_images_and_requests.unexpected` — original line 186; missing docstring.
- [x] `test_edit_one_equation_preserves_the_other_and_click_offsets` — original line 206; missing docstring.
- [x] `test_reference_children_navigation_expansion_and_rename` — original line 230; missing docstring.
- [x] `test_toolbar_modes_and_persistence` — original line 255; missing docstring.
- [x] `test_explicit_refresh_updates_imported_equation` — original line 267; missing docstring.
- [x] `gutter_numbers` — original line 285; missing docstring.
- [x] `test_source_line_numbers_wrapping_and_collapsed_equation` — original line 291; missing docstring.
- [x] `test_gutter_updates_after_scroll_and_newline_edit` — original line 307; missing docstring.
- [x] `test_commands_bold_red_and_source_is_unchanged` — original line 320; missing docstring.
- [x] `test_inline_command_highlighting_and_window_icon` — original line 340; missing docstring.
- [x] `test_figure_fields_fold_equations_and_apply_cancel` — original line 349; missing docstring.
- [x] `test_recursive_nested_figure_edits_and_reference_renames` — original line 377; missing docstring.
- [x] `test_recursive_equation_edit_in_caption_uses_parent_context` — original line 400; missing docstring.
- [x] `test_recursive_cancel_discards_whole_subtree` — original line 416; missing docstring.
- [x] `test_nested_reference_navigation_unfolds_fields` — original line 430; missing docstring.
- [x] `test_nested_editor_undo_and_source_toggle_preserve_staged_source` — original line 446; missing docstring.
- [x] `test_caption_can_contain_nested_figure_and_body_errors_do_not_block_editing` — original line 468; missing docstring.
- [x] `test_nested_toolbar_preferences_and_equation_retention` — original line 482; missing docstring.
- [x] `test_folded_figure_clipboard_and_byte_preserving_save` — original line 501; missing docstring.
- [x] `test_opening_nested_editor_reveals_its_caret` — original line 518; missing docstring.
- [x] `test_opening_nested_editor_reveals_its_caret.caret_visible` — original line 525; missing docstring.
- [x] `test_full_figure_caption_wraps_and_reflows_without_recreating_widgets` — original line 536; missing docstring.
- [x] `test_figure_editor_fills_available_width_and_tracks_resize` — original line 558; missing docstring.
- [x] `test_figure_indentation_is_hidden_and_restored_recursively` — original line 576; missing docstring.
- [x] `test_wheel_over_equation_image_and_figure_placeholder_scrolls_document` — original line 596; missing docstring.
- [x] `test_autosized_body_wheel_bubbles_to_document` — original line 613; missing docstring.
- [x] `test_gutter_realigns_when_inline_figure_grows` — original line 635; missing docstring.
- [x] `test_gutter_realigns_when_inline_figure_grows.aligned` — original line 640; missing docstring.
- [x] `test_display_equation_full_width_and_inline_equation_unchanged` — original line 655; missing docstring.
- [x] `test_nested_display_equation_width_and_live_mode_change` — original line 682; missing docstring.
- [x] `test_dock_panels_separate_labeled_references_and_heading_outline` — original line 702; missing docstring.
- [x] `test_dock_trees_keep_independent_expansion_and_selection` — original line 718; missing docstring.
- [x] `test_unlabeled_equations_are_not_offered_or_automatically_labeled` — original line 731; missing docstring.
- [x] `completion_draft` — original line 745; missing docstring.
- [x] `type_completion` — original line 757; missing docstring.
- [x] `test_equation_completion_filters_accepts_and_undoes` — original line 764; missing docstring.
- [x] `test_completion_escape_unknown_prefix_navigation_and_mouse` — original line 790; missing docstring.
- [x] `test_completion_destroy_and_combining_supplementary_unicode` — original line 818; missing docstring.
- [x] `test_loading_and_refresh_have_no_progress_dialog` — original line 838; missing docstring.
- [x] `test_cached_equation_updates_yield_between_batches` — original line 856; missing docstring.
- [x] `test_switching_documents_skips_cross_document_diff` — original line 874; missing docstring.
- [x] `test_switching_documents_skips_cross_document_diff.track` — original line 879; missing docstring.
- [x] `test_editor_background_updates_recursive_fields_and_persists` — original line 893; missing docstring.
- [x] `test_background_chooser_cancel_preserves_settings` — original line 923; missing docstring.
- [x] `custom_dialog` — original line 931; missing docstring.
- [x] `test_custom_file_dialog_navigation_filter_and_sort` — original line 938; missing docstring.
- [x] `test_custom_file_dialog_open_validation_and_folder_activation` — original line 981; missing docstring.
- [x] `test_custom_save_extension_overwrite_and_new_folder` — original line 1002; missing docstring.
- [x] `test_custom_dialog_background_listing_and_cancel` — original line 1026; missing docstring.
- [x] `test_custom_dialog_background_listing_and_cancel.submit` — original line 1030; missing docstring.
- [x] `test_app_uses_custom_dialog_for_open_save` — original line 1046; missing docstring.
- [x] `test_app_uses_custom_dialog_for_open_save.open_path` — original line 1052; missing docstring.
- [x] `test_custom_dialog_show_centers_on_screen_and_cancels` — original line 1068; missing docstring.
- [x] `test_custom_dialog_show_centers_on_screen_and_cancels.check_and_cancel` — original line 1073; missing docstring.
- [x] `test_configured_command_folding_settings_and_source_preservation` — original line 1084; missing docstring.
- [x] `test_inline_command_apply_cancel_arguments_and_undo` — original line 1105; missing docstring.
- [x] `test_recursive_commands_figures_and_equations_share_staged_apply` — original line 1130; missing docstring.
- [x] `test_command_arguments_menu_undo_and_current_background` — original line 1159; missing docstring.
- [x] `test_command_configuration_does_not_discard_drafts_and_ui_validation` — original line 1178; missing docstring.
- [x] `test_command_configuration_does_not_discard_drafts_and_ui_validation.descendants` — original line 1189; missing docstring.
- [x] `test_command_body_indentation_width_and_nested_navigation` — original line 1207; missing docstring.
- [x] `test_folded_blocks_have_palette_readonly_partitions_and_no_editor_chrome` — original line 1223; missing docstring.
- [x] `test_folded_blocks_have_palette_readonly_partitions_and_no_editor_chrome.descendants` — original line 1240; missing docstring.
- [x] `test_folded_equation_images_survive_surrounding_typing` — original line 1266; missing docstring.
- [x] `test_folded_content_fits_full_height_and_click_opens_normal_editor` — original line 1284; missing docstring.
- [x] `test_wheel_over_folded_body_scrolls_containing_document` — original line 1305; missing docstring.
- [x] `test_references_blocked_until_load_rendering_and_layout_finish` — original line 1316; missing docstring.
- [x] `test_reference_access_recovers_for_empty_failed_and_replaced_loads` — original line 1351; missing docstring.
- [x] `test_projection_readiness_blocks_references_during_editor_rebuild` — original line 1372; missing docstring.
- [x] `test_native_text_selection_anchor_exists_after_projection_and_reference_jump` — original line 1383; missing docstring.
- [x] `test_refresh_images_disables_references_until_new_previews_are_ready` — original line 1405; missing docstring.
- [x] `test_offscreen_folded_text_has_real_width_and_stable_scroll_geometry` — original line 1418; missing docstring.
- [x] `test_scroll_repaint_coalesces_and_clips_to_visible_viewport` — original line 1440; missing docstring.
- [x] `test_scroll_repaint_coalesces_and_clips_to_visible_viewport.record` — original line 1455; missing docstring.
- [x] `test_custom_arguments_editor_clear_add_multiline_and_undo` — original line 1480; missing docstring.
- [x] `test_invalid_argument_draft_remains_open_and_cancel_is_lossless` — original line 1507; missing docstring.
- [x] `test_argument_code_highlighting_respects_quoted_strings` — original line 1521; missing docstring.
- [x] `test_reference_navigation_selects_code_inside_indented_arguments` — original line 1531; missing docstring.
- [x] `test_reference_navigation_uses_dedented_body_offsets` — original line 1544; missing docstring.

## [tests/ui/test_help_book.py](../tests/ui/test_help_book.py)

- [x] `test_every_bundled_internal_link_resolves_to_a_page_and_heading` — original line 15; missing docstring.
- [x] `test_every_bundled_internal_link_resolves_to_a_page_and_heading.walk` — original line 19; missing docstring.
- [x] `test_relative_links_fragments_and_path_boundaries` — original line 34; missing docstring.
- [x] `test_heading_anchors_ignore_fenced_code_and_disambiguate_duplicates` — original line 42; missing docstring.
- [x] `test_linked_page_cycles_do_not_recurse_forever` — original line 47; missing docstring.

## [tests/ui/test_help_tabs_gui.py](../tests/ui/test_help_tabs_gui.py)

- [x] `test_help_tree_links_anchors_and_history` — original line 12; missing docstring.
- [x] `test_single_document_tab_strip_restores_and_survives_themes` — original line 37; missing docstring.

## [tests/ui/test_image_gui.py](../tests/ui/test_image_gui.py)

- [x] `test_image_tabs_are_read_only_and_use_native_pixel_zoom` — original line 16; missing docstring.
- [x] `test_image_split_zoom_is_local_and_ctrl_wheel_debounces` — original line 33; missing docstring.
- [x] `test_image_external_update_and_invalid_replacement_preserve_last_view` — original line 46; missing docstring.
- [x] `test_archive_image_opens_as_normal_viewer_tab` — original line 57; missing docstring.

## [tests/ui/test_incremental_editing_gui.py](../tests/ui/test_incremental_editing_gui.py)

- [x] `test_plain_typing_skips_full_parser_projection_and_tree_rebuild` — original line 18; missing docstring.
- [x] `test_plain_typing_skips_full_parser_projection_and_tree_rebuild.unexpected` — original line 22; missing docstring.
- [x] `test_spelling_extracts_only_changed_words_and_keeps_other_underlines` — original line 37; missing docstring.
- [x] `test_spelling_extracts_only_changed_words_and_keeps_other_underlines.check` — original line 40; missing docstring.
- [x] `test_syntax_change_expands_spell_region_and_removes_stale_results` — original line 60; missing docstring.
- [x] `test_syntax_change_expands_spell_region_and_removes_stale_results.check` — original line 62; missing docstring.
- [x] `test_mapping_stays_correct_after_unicode_and_structure_changes` — original line 74; missing docstring.
- [x] `test_newlines_keep_projection_and_navigation_incremental` — original line 90; missing docstring.
- [x] `test_newlines_keep_projection_and_navigation_incremental.unexpected` — original line 95; missing docstring.
- [x] `test_fast_line_and_column_mapping_with_multiline_folded_components` — original line 118; missing docstring.
- [x] `test_newline_updates_folded_and_source_split_views_without_rebuilding` — original line 137; missing docstring.
- [x] `test_newline_updates_folded_and_source_split_views_without_rebuilding.unexpected` — original line 146; missing docstring.
- [x] `test_enter_at_list_line_end_preserves_spacers_and_wrapping` — original line 158; missing docstring.
- [x] `test_enter_at_list_line_end_preserves_spacers_and_wrapping.unexpected` — original line 161; missing docstring.

## [tests/ui/test_inline_command_toolbar_gui.py](../tests/ui/test_inline_command_toolbar_gui.py)

- [x] `test_toolbar_menu_inserts_at_cursor_and_undoes_once` — original line 12; missing docstring.
- [x] `test_menu_uses_current_preferences_and_handles_an_empty_list` — original line 26; missing docstring.
- [x] `test_toolbar_inserts_in_a_staged_body_without_applying_the_parent` — original line 38; missing docstring.
- [x] `test_toolbar_preserves_source_view_and_selection_replacement` — original line 48; missing docstring.
- [x] `test_inline_command_button_respects_toolbar_display_mode` — original line 58; missing docstring.
- [x] `test_mouse_toolbar_click_inserts_into_focused_argument_field` — original line 65; missing docstring.

## [tests/ui/test_inline_width.py](../tests/ui/test_inline_width.py)

- [x] `fits` — original line 18; missing docstring.
- [x] `test_indented_open_component_stops_at_right_boundary` — original line 24; missing docstring.
- [x] `test_folded_blocks_refit_after_indentation_changes_without_replacing_them` — original line 43; missing docstring.
- [x] `test_nested_editors_fit_their_own_right_boundaries` — original line 56; missing docstring.

## [tests/ui/test_install_dialog_gui.py](../tests/ui/test_install_dialog_gui.py)

- [x] `fake_plan` — original line 19; missing docstring.
- [x] `test_review_warns_and_requires_explicit_install` — original line 25; missing docstring.
- [x] `test_review_warns_and_requires_explicit_install.install` — original line 28; missing docstring.
- [x] `test_cancel_during_scan_never_installs` — original line 40; missing docstring.
- [x] `test_cancel_during_scan_never_installs.scan` — original line 42; missing docstring.
- [x] `test_changed_interpreter_is_rescanned_before_install` — original line 52; missing docstring.
- [x] `test_changed_interpreter_is_rescanned_before_install.install` — original line 56; missing docstring.
- [x] `test_uninstall_review_and_optional_settings_removal` — original line 66; missing docstring.
- [x] `test_uninstall_review_and_optional_settings_removal.uninstall` — original line 69; missing docstring.
- [x] `test_windows_success_shows_shortcut_and_can_open_start_menu_folder` — original line 85; missing docstring.

## [tests/ui/test_installed_archive_gui.py](../tests/ui/test_installed_archive_gui.py)

- [x] `test_real_installed_archive_runs_under_system_python` — original line 27; missing docstring.

## [tests/ui/test_irixium_theme_gui.py](../tests/ui/test_irixium_theme_gui.py)

- [x] `test_irixium_registration_states_and_persistence` — original line 20; missing docstring.
- [x] `test_irixium_controls_fit_larger_font_and_theme_switching_preserves_source` — original line 34; missing docstring.

## [tests/ui/test_kde_places_gui.py](../tests/ui/test_kde_places_gui.py)

- [x] `test_favorites_load_navigate_and_refresh_without_resetting_selection` — original line 17; missing docstring.
- [x] `test_cancel_while_places_are_loading_is_safe` — original line 39; missing docstring.

## [tests/ui/test_kde_theme.py](../tests/ui/test_kde_theme.py)

- [x] `test_palette_uses_xdg_layers_and_preserves_config_files` — original line 13; missing docstring.
- [x] `test_invalid_colors_fall_back` — original line 33; missing docstring.
- [x] `test_removed_theme_preference_migrates_to_plasma` — original line 36; missing docstring.

## [tests/ui/test_kde_theme_gui.py](../tests/ui/test_kde_theme_gui.py)

- [x] `test_live_plasma_colors_persist_and_preserve_document` — original line 14; missing docstring.
- [x] `test_plasma_backgrounds_persist_through_widget_states_and_font_updates` — original line 35; missing docstring.
- [x] `test_preferences_tabs_fit_large_desktop_font_and_resize_live` — original line 57; missing docstring.
- [x] `test_preferences_tabs_fit_large_desktop_font_and_resize_live.assert_captions_fit` — original line 66; missing docstring.
- [x] `test_plasma_palette_and_editor_background_survive_restart` — original line 102; missing docstring.

## [tests/ui/test_keypad_enter.py](../tests/ui/test_keypad_enter.py)

- [x] `test_keypad_alias_normalization_and_old_completion_settings` — original line 8; missing docstring.

## [tests/ui/test_keypad_enter_gui.py](../tests/ui/test_keypad_enter_gui.py)

- [x] `press` — original line 21; missing docstring.
- [x] `test_keypad_enter_inserts_one_newline_in_document` — original line 27; missing docstring.
- [x] `test_keypad_press_release_preserve_shift_and_lock_state` — original line 34; missing docstring.
- [x] `test_control_keypad_enter_applies_equation` — original line 43; missing docstring.
- [x] `test_keypad_enter_accepts_prompt_once` — original line 51; missing docstring.
- [x] `test_remapped_return_also_disables_old_keypad_binding` — original line 58; missing docstring.
- [x] `test_keypad_enter_accepts_file_dialog` — original line 67; missing docstring.
- [x] `test_keypad_enter_selects_native_combobox_popup_item` — original line 76; missing docstring.

## [tests/ui/test_label_completion_gui.py](../tests/ui/test_label_completion_gui.py)

- [x] `prepare` — original line 15; missing docstring.
- [x] `test_label_completion_filters_accepts_one_undo_and_keeps_popup` — original line 23; missing docstring.
- [x] `test_label_completion_excludes_nonprose` — original line 35; missing docstring.
- [x] `test_label_literals_in_code_and_include_names` — original line 43; missing docstring.
- [x] `test_markup_new_label_does_not_offer_existing_labels` — original line 53; missing docstring.
- [x] `test_nested_caption_completes_parent_labels` — original line 58; missing docstring.
- [x] `test_insert_empty_equation_and_cursor_inside` — original line 70; missing docstring.
- [x] `test_label_completion_respects_remapped_accept_shortcut` — original line 87; missing docstring.
- [x] `test_label_completion_in_figure_code_arguments` — original line 98; missing docstring.

## [tests/ui/test_lyx_import_gui.py](../tests/ui/test_lyx_import_gui.py)

- [x] `test_open_lyx_is_unsaved_typst_and_first_save_uses_source_folder` — original line 19; missing docstring.
- [x] `test_open_lyx_is_unsaved_typst_and_first_save_uses_source_folder.save_dialog` — original line 31; missing docstring.
- [x] `test_import_chooser_preserves_existing_document_and_cancel_is_inert` — original line 40; missing docstring.
- [x] `test_malformed_import_leaves_workspace_intact` — original line 52; missing docstring.
- [x] `test_save_as_cannot_overwrite_lyx_original` — original line 62; missing docstring.
- [x] `test_open_chooser_includes_lyx_filter` — original line 72; missing docstring.
- [x] `test_open_chooser_includes_lyx_filter.choose` — original line 75; missing docstring.
- [x] `test_imported_math_has_native_previews_and_unsupported_math_stays_commented` — original line 84; missing docstring.
- [x] `test_numbered_and_embedded_math_imports_keep_complete_preview_spans` — original line 97; missing docstring.
- [x] `test_gui_import_saves_requested_table_declarations` — original line 108; missing docstring.
- [x] `test_imported_float_opens_standard_figure_fields_and_saves` — original line 125; missing docstring.
- [x] `test_note_wrapped_external_plot_is_an_editable_live_figure` — original line 149; missing docstring.
- [x] `test_import_discards_front_matter_and_indexes_heading_references` — original line 167; missing docstring.
- [x] `test_pythontex_and_nested_unknown_wrappers_import_and_save` — original line 182; missing docstring.
- [x] `test_raw_ert_pythontex_calls_import_inside_nested_custom_wrappers` — original line 197; missing docstring.

## [tests/ui/test_markdown_gui.py](../tests/ui/test_markdown_gui.py)

- [x] `test_markdown_opens_with_styles_outline_and_no_typst_objects` — original line 19; missing docstring.
- [x] `test_markdown_edit_split_paste_undo_and_save_preserve_source` — original line 34; missing docstring.
- [x] `test_markdown_view_controls_and_save_as_use_markdown` — original line 51; missing docstring.
- [x] `test_markdown_view_controls_and_save_as_use_markdown.choose` — original line 60; missing docstring.
- [x] `test_markdown_external_reload_and_debounced_outline` — original line 66; missing docstring.
- [x] `test_markdown_typing_coalesces_analysis` — original line 78; missing docstring.
- [x] `test_markdown_typing_coalesces_analysis.analyze` — original line 82; missing docstring.
- [x] `test_markdown_image_previews_preserve_source_mapping_and_edits` — original line 91; missing docstring.
- [x] `test_markdown_source_view_is_local_and_preserves_source` — original line 118; missing docstring.
- [x] `test_new_is_typst_and_source_controls_are_in_typst_panes` — original line 139; missing docstring.

## [tests/ui/test_math_fonts_gui.py](../tests/ui/test_math_fonts_gui.py)

- [x] `test_math_preference_refreshes_existing_and_draft_previews` — original line 12; missing docstring.

## [tests/ui/test_menu_actions_gui.py](../tests/ui/test_menu_actions_gui.py)

- [x] `test_file_menu_sections_and_shortcuts` — original line 13; missing docstring.
- [x] `test_insert_submenu_uses_current_commands_and_original_cursor` — original line 23; missing docstring.
- [x] `test_insert_submenu_preserves_component_editor_target` — original line 33; missing docstring.
- [x] `test_main_menu_actions_have_distinct_icons_and_global_export` — original line 41; missing docstring.
- [x] `test_main_menu_actions_have_distinct_icons_and_global_export.visit` — original line 43; missing docstring.
- [x] `test_checked_items_keep_icons_and_popup_pins_evicted_images` — original line 56; missing docstring.

## [tests/ui/test_menus_gui.py](../tests/ui/test_menus_gui.py)

- [x] `key` — original line 16; missing docstring.
- [x] `test_switching_bar_reuses_mapped_surface_and_hover_retains_canvas` — original line 20; missing docstring.
- [x] `test_navigation_submenus_checks_radio_and_keepopen` — original line 41; missing docstring.
- [x] `test_theme_and_actual_named_font_changes_remeasure_once` — original line 59; missing docstring.
- [x] `test_tall_menu_keyboard_scrolls_and_batch_edits_paint_once` — original line 77; missing docstring.
- [x] `test_modal_grab_and_focus_restored_before_callback` — original line 94; missing docstring.
- [x] `test_dynamic_menu_and_destroy_cancel_pending_work` — original line 103; missing docstring.
- [x] `test_deleting_visible_items_preserves_valid_selection_and_cleans_traces` — original line 111; missing docstring.
- [x] `test_alt_mnemonic_switches_open_bar_and_f10_closes` — original line 120; missing docstring.

## [tests/ui/test_merge_choices_gui.py](../tests/ui/test_merge_choices_gui.py)

- [x] `review` — original line 21; missing docstring.
- [x] `test_selected_change_buttons_mix_versions_without_changing_document_or_disk` — original line 28; missing docstring.
- [x] `test_choices_handle_unicode_deletion_manual_edits_and_undo` — original line 42; missing docstring.
- [x] `test_choice_cannot_bypass_disk_recheck_and_refresh_retains_decisions` — original line 57; missing docstring.

## [tests/ui/test_multiview_gui.py](../tests/ui/test_multiview_gui.py)

- [x] `test_split_synchronizes_typing_undo_and_identity` — original line 19; missing docstring.
- [x] `test_tabs_assign_documents_to_focused_pane_and_nested_splits_close` — original line 40; missing docstring.
- [x] `test_inline_draft_protection_and_source_mode_are_per_view` — original line 59; missing docstring.
- [x] `test_shared_equation_images_survive_typing_swap_close_and_zoom` — original line 72; missing docstring.
- [x] `test_external_reload_updates_all_views_and_independent_source_modes` — original line 88; missing docstring.
- [x] `test_closing_primary_pane_keeps_editable_document_and_root_tab` — original line 103; missing docstring.
- [x] `test_nested_pair_swap_moves_subtree_and_preserves_buffers` — original line 114; missing docstring.
- [x] `test_click_and_ctrl_wheel_target_correct_document` — original line 123; missing docstring.
- [x] `test_save_all_preserves_visible_views_and_positions` — original line 136; missing docstring.
- [x] `test_switching_views_breaks_shared_typing_undo_group` — original line 151; missing docstring.
- [x] `test_splitting_keeps_existing_sash_sizes` — original line 161; missing docstring.
- [x] `test_quick_repeated_splits_keep_sizes_pending_geometry` — original line 178; missing docstring.
- [x] `test_splits_restore_when_hidden_workspace_becomes_visible` — original line 192; missing docstring.
- [x] `test_only_active_toolbar_uses_light_document_color_across_themes` — original line 202; missing docstring.

## [tests/ui/test_native_window_gui.py](../tests/ui/test_native_window_gui.py)

- [x] `test_main_window_and_leader_have_stable_native_identity` — original line 17; missing docstring.
- [x] `test_maximized_focus_mismatch_repairs_once_without_faking_wm_state` — original line 38; missing docstring.
- [x] `test_modal_and_unfocused_windows_do_not_request_activation` — original line 62; missing docstring.
- [x] `test_maximized_repair_leaves_an_open_global_menu_alone` — original line 76; missing docstring.

## [tests/ui/test_new_editor_gui.py](../tests/ui/test_new_editor_gui.py)

- [x] `test_live_squiggles_correct_and_undo` — original line 14; missing docstring.
- [x] `test_tab_preserves_selection_and_undo` — original line 31; missing docstring.
- [x] `test_nested_field_tab_and_raw_equation_undo` — original line 43; missing docstring.
- [x] `test_remap_disables_previous_keys_and_preserves_entry_typing` — original line 61; missing docstring.
- [x] `test_markdown_help_readonly_and_bundled` — original line 77; missing docstring.
- [x] `test_component_and_completion_shortcuts_can_be_remapped` — original line 88; missing docstring.
- [x] `test_find_field_space_backspace_and_raw_arguments_indent` — original line 108; missing docstring.

## [tests/ui/test_panel_controls.py](../tests/ui/test_panel_controls.py)

- [x] `test_thread_count_default_save_and_invalid_values` — original line 19; missing docstring.
- [x] `test_reconfigure_waits_for_active_batch_and_keeps_results` — original line 33; missing docstring.
- [x] `test_reconfigure_waits_for_active_batch_and_keeps_results.Pool.__init__` — original line 36; missing docstring.
- [x] `test_reconfigure_waits_for_active_batch_and_keeps_results.Pool.submit` — original line 37; missing docstring.
- [x] `test_reconfigure_waits_for_active_batch_and_keeps_results.Pool.shutdown` — original line 39; missing docstring.
- [x] `test_reconfigure_waits_for_active_batch_and_keeps_results.make` — original line 40; missing docstring.
- [x] `test_old_shortcut_defaults_upgrade_without_losing_customizations` — original line 57; missing docstring.
- [x] `test_collapse_all_closes_nested_nodes` — original line 71; missing docstring.

## [tests/ui/test_panel_controls_gui.py](../tests/ui/test_panel_controls_gui.py)

- [x] `test_build_thread_setting_applies_and_persists` — original line 13; missing docstring.
- [x] `test_collapse_buttons_close_nested_trees_and_survive_refresh` — original line 23; missing docstring.
- [x] `test_default_panel_shortcuts_toggle_and_can_be_remapped` — original line 34; missing docstring.

## [tests/ui/test_pdf_gui.py](../tests/ui/test_pdf_gui.py)

- [x] `test_pdf_tab_is_read_only_and_preserves_source_bytes` — original line 13; missing docstring.
- [x] `test_pdf_split_modes_zoom_and_automatic_reload` — original line 30; missing docstring.
- [x] `test_pdf_fit_modes_custom_zoom_and_single_page_scroll_region` — original line 54; missing docstring.
- [x] `test_pdf_invalid_and_missing_rebuilds_keep_last_valid_view` — original line 73; missing docstring.
- [x] `test_pdf_close_cancels_pending_view_callbacks` — original line 89; missing docstring.
- [x] `test_pdf_can_be_the_initial_startup_document` — original line 106; missing docstring.
- [x] `test_pdf_controls_share_one_row_and_zoom_is_discrete` — original line 119; missing docstring.
- [x] `test_ctrl_wheel_uses_placeholders_and_only_requests_final_zoom` — original line 132; missing docstring.
- [x] `test_ctrl_wheel_uses_placeholders_and_only_requests_final_zoom.record` — original line 139; missing docstring.
- [x] `test_pdf_controls_use_shared_split_header_and_scroll_when_narrow` — original line 164; missing docstring.
- [x] `test_pdf_wheel_changes_single_pages_and_rows` — original line 190; missing docstring.
- [x] `test_pdf_bookmarks_populate_outline_and_navigate_active_split` — original line 210; missing docstring.
- [x] `test_pdf_without_bookmarks_has_empty_outline_and_later_loads_bookmarks` — original line 237; missing docstring.
- [x] `test_pdf_bookmark_position_is_respected_in_continuous_and_single_page` — original line 249; missing docstring.
- [x] `test_pdf_internal_links_follow_in_active_split_with_external_links_ignored` — original line 263; missing docstring.

## [tests/ui/test_preferences_open_gui.py](../tests/ui/test_preferences_open_gui.py)

- [x] `test_open_does_not_load_theme_packages_or_restyle_app` — original line 13; missing docstring.
- [x] `test_font_probes_wait_for_fonts_page_and_preview_initializes_once` — original line 32; missing docstring.
- [x] `test_font_probes_wait_for_fonts_page_and_preview_initializes_once.update` — original line 36; missing docstring.
- [x] `test_description_spans_both_archive_control_columns` — original line 49; missing docstring.
- [x] `test_failed_theme_loader_leaves_current_theme_and_settings_intact` — original line 57; missing docstring.

## [tests/ui/test_preview_options_gui.py](../tests/ui/test_preview_options_gui.py)

- [x] `loaded` — original line 20; missing docstring.
- [x] `test_independent_options_on_document_load` — original line 25; missing docstring.
- [x] `test_preferences_apply_restore_each_kind_without_touching_equations` — original line 42; missing docstring.
- [x] `test_disable_cancels_pending_timer_and_ignores_late_result` — original line 67; missing docstring.
- [x] `test_hidden_nested_previews_follow_preferences_before_becoming_visible` — original line 83; missing docstring.

## [tests/ui/test_preview_root_gui.py](../tests/ui/test_preview_root_gui.py)

- [x] `test_open_document_resolves_sibling_assets_within_selected_project_root` — original line 17; missing docstring.
- [x] `test_preview_root_browse_persistence_and_rerender` — original line 37; missing docstring.
- [x] `test_build_only_changes_do_not_invalidate_figure_preview` — original line 67; missing docstring.

## [tests/ui/test_quality_228_gui.py](../tests/ui/test_quality_228_gui.py)

- [x] `test_preview_timer_burst_scans_render_queue_once` — original line 19; missing docstring.
- [x] `test_unchanged_preview_layout_avoids_path_resolution_and_request_hashing` — original line 35; missing docstring.
- [x] `test_unchanged_preview_layout_avoids_path_resolution_and_request_hashing.unexpected` — original line 39; missing docstring.
- [x] `test_edge_hover_reuses_metrics_and_unchanged_paints` — original line 48; missing docstring.
- [x] `test_edge_hover_reuses_metrics_and_unchanged_paints.unexpected` — original line 52; missing docstring.
- [x] `test_delayed_cascade_survives_menu_closure_or_stale_index` — original line 57; missing docstring.
- [x] `test_cascade_postcommand_destroying_submenu_does_not_use_deleted_widgets` — original line 72; missing docstring.

## [tests/ui/test_quality_229_gui.py](../tests/ui/test_quality_229_gui.py)

- [x] `test_replace_all_respects_component_edit_in_another_view` — original line 20; missing docstring.
- [x] `test_command_preferences_protect_secondary_view_draft` — original line 40; missing docstring.
- [x] `test_bad_file_dialog_paths_leave_dialog_usable` — original line 54; missing docstring.
- [x] `test_unrepresentable_file_dates_do_not_break_listing` — original line 76; missing docstring.
- [x] `test_new_navigation_cancels_queued_directory_scan` — original line 86; missing docstring.
- [x] `test_open_save_resolution_errors_preserve_document` — original line 99; missing docstring.
- [x] `test_install_browse_handles_unknown_home` — original line 110; missing docstring.

## [tests/ui/test_quality_230_gui.py](../tests/ui/test_quality_230_gui.py)

- [x] `review` — original line 21; missing docstring.
- [x] `test_merge_keeps_edits_entered_during_disk_verification` — original line 26; missing docstring.
- [x] `test_new_conflict_markers_during_verification_are_not_applied` — original line 35; missing docstring.
- [x] `test_closing_document_closes_its_review_and_cancels_pending_reads` — original line 45; missing docstring.
- [x] `test_help_bad_url_and_browser_failure_report_without_crashing` — original line 54; missing docstring.
- [x] `test_missing_help_history_page_keeps_current_page_and_index` — original line 65; missing docstring.
- [x] `test_build_unknown_home_error_does_not_disable_build_button` — original line 77; missing docstring.

## [tests/ui/test_quality_pass.py](../tests/ui/test_quality_pass.py)

- [x] `test_incremental_line_index_matches_complete_scan` — original line 21; missing docstring.
- [x] `test_duplicates_do_not_repeatedly_count_names` — original line 31; missing docstring.
- [x] `test_duplicates_do_not_repeatedly_count_names.Names.count` — original line 33; missing docstring.
- [x] `test_pin_only_used_results_without_cache_copy_or_pin_dictionary_rebuild` — original line 39; missing docstring.
- [x] `test_pin_only_used_results_without_cache_copy_or_pin_dictionary_rebuild.Cache.keys` — original line 41; missing docstring.
- [x] `test_pin_only_used_results_without_cache_copy_or_pin_dictionary_rebuild.Cache.items` — original line 42; missing docstring.
- [x] `test_pin_only_used_results_without_cache_copy_or_pin_dictionary_rebuild.Cache.__iter__` — original line 43; missing docstring.
- [x] `test_renderer_close_releases_completed_future_and_cache` — original line 55; missing docstring.
- [x] `test_renderer_close_releases_completed_future_and_cache.Pool.shutdown` — original line 57; missing docstring.

## [tests/ui/test_quality_pass_gui.py](../tests/ui/test_quality_pass_gui.py)

- [x] `test_plain_typing_does_not_recreate_gutter_items_or_rescan_source` — original line 15; missing docstring.
- [x] `test_plain_typing_does_not_recreate_gutter_items_or_rescan_source.scan` — original line 21; missing docstring.
- [x] `test_idle_polls_keep_equation_images_and_cache_containers` — original line 32; missing docstring.
- [x] `test_plain_typing_does_not_rebuild_global_render_queue` — original line 47; missing docstring.
- [x] `test_plain_typing_does_not_rebuild_global_render_queue.request` — original line 50; missing docstring.
- [x] `test_final_build_chunk_and_exit_status_update_panel_once` — original line 61; missing docstring.
- [x] `test_streamed_build_output_appends_without_materializing_old_log` — original line 69; missing docstring.
- [x] `test_streamed_build_output_appends_without_materializing_old_log.no_replace` — original line 72; missing docstring.
- [x] `test_opening_components_does_not_restyle_or_rescan_window` — original line 87; missing docstring.
- [x] `test_opening_components_does_not_restyle_or_rescan_window.geometry` — original line 94; missing docstring.
- [x] `test_opening_components_does_not_restyle_or_rescan_window.colors` — original line 95; missing docstring.
- [x] `test_opening_components_does_not_restyle_or_rescan_window.configure_style` — original line 97; missing docstring.
- [x] `test_opening_components_does_not_restyle_or_rescan_window.map_style` — original line 100; missing docstring.

## [tests/ui/test_raw_fonts_gui.py](../tests/ui/test_raw_fonts_gui.py)

- [x] `effective` — original line 15; missing docstring.
- [x] `test_inline_raw_overrides_definition_term_font_and_color` — original line 23; missing docstring.
- [x] `test_block_raw_colors_and_font_preferences_apply_to_existing_nested_fields` — original line 36; missing docstring.
- [x] `test_font_defaults_and_new_tabs` — original line 66; missing docstring.

## [tests/ui/test_readability_gui.py](../tests/ui/test_readability_gui.py)

- [x] `test_menu_scores_formulas_and_document_state` — original line 14; missing docstring.
- [x] `test_empty_document_and_active_tab_scope` — original line 32; missing docstring.
- [x] `test_pending_component_edit_is_explained` — original line 43; missing docstring.

## [tests/ui/test_recent_files_gui.py](../tests/ui/test_recent_files_gui.py)

- [x] `make_files` — original line 16; missing docstring.
- [x] `test_history_mru_menu_open_and_save_as` — original line 22; missing docstring.
- [x] `test_zero_preference_clears_disables_and_never_records` — original line 39; missing docstring.
- [x] `test_failed_open_does_not_add_or_reorder_history` — original line 52; missing docstring.
- [x] `test_settings_failure_does_not_break_successful_open` — original line 63; missing docstring.
- [x] `test_settings_failure_does_not_break_successful_open.failed` — original line 65; missing docstring.

## [tests/ui/test_responsive_spelling_gui.py](../tests/ui/test_responsive_spelling_gui.py)

- [x] `pump` — original line 17; missing docstring.
- [x] `test_typing_restarts_timer_and_stale_results_are_discarded` — original line 24; missing docstring.
- [x] `test_typing_restarts_timer_and_stale_results_are_discarded.request` — original line 30; missing docstring.
- [x] `test_squiggles_survive_typing_expose_and_rechecking` — original line 53; missing docstring.
- [x] `test_squiggles_survive_typing_expose_and_rechecking.request` — original line 58; missing docstring.
- [x] `test_only_the_changed_word_loses_its_underline` — original line 85; missing docstring.
- [x] `test_only_the_changed_word_loses_its_underline.request` — original line 89; missing docstring.
- [x] `test_word_extraction_runs_in_worker` — original line 103; missing docstring.
- [x] `test_word_extraction_runs_in_worker.extract` — original line 110; missing docstring.

## [tests/ui/test_scrolling.py](../tests/ui/test_scrolling.py)

- [x] `offset` — original line 20; missing docstring.
- [x] `test_wheel_moves_fixed_pixels_inside_tall_inline_editor` — original line 26; missing docstring.
- [x] `test_small_wheel_deltas_and_direction_changes_are_pixel_based` — original line 51; missing docstring.
- [x] `test_partial_nested_scroll_bubbles_only_remaining_pixels` — original line 63; missing docstring.

## [tests/ui/test_selection_editing_gui.py](../tests/ui/test_selection_editing_gui.py)

- [x] `focus` — original line 15; missing docstring.
- [x] `test_keyboard_paste_replaces_selected_text` — original line 20; missing docstring.
- [x] `test_typing_an_opening_character_surrounds_selection` — original line 38; missing docstring.
- [x] `test_custom_pairs_and_disabled_wrapping_are_persistent` — original line 46; missing docstring.
- [x] `test_wrapping_preserves_folded_source_and_plain_equation_drafts` — original line 58; missing docstring.
- [x] `test_entry_paste_and_wrapping_replace_the_selection` — original line 68; missing docstring.
- [x] `test_editing_preferences_save_custom_bracket_pairs` — original line 76; missing docstring.

## [tests/ui/test_session_growth_gui.py](../tests/ui/test_session_growth_gui.py)

- [x] `test_repeated_equation_errors_reuse_one_callback` — original line 15; missing docstring.
- [x] `test_unchanged_preferences_do_not_restart_services` — original line 28; missing docstring.
- [x] `test_many_edits_keep_equation_widgets_marks_and_bindings_stable` — original line 40; missing docstring.

## [tests/ui/test_settings_categories_gui.py](../tests/ui/test_settings_categories_gui.py)

- [x] `test_all_selected_by_default_and_toggle_all` — original line 12; missing docstring.
- [x] `test_modal_cancel_returns_no_selection_and_restores_grab` — original line 24; missing docstring.

## [tests/ui/test_settings_reset_gui.py](../tests/ui/test_settings_reset_gui.py)

- [x] `customize` — original line 15; missing docstring.
- [x] `test_declining_reset_changes_no_saved_or_pending_settings` — original line 24; missing docstring.
- [x] `test_declining_reset_changes_no_saved_or_pending_settings.decline` — original line 29; missing docstring.
- [x] `test_confirmed_reset_persists_defaults_and_keeps_documents` — original line 38; missing docstring.
- [x] `test_create_and_delete_first_build_configuration_after_reset` — original line 59; missing docstring.

## [tests/ui/test_settings_transfer_gui.py](../tests/ui/test_settings_transfer_gui.py)

- [x] `test_import_color_preview_cancel_and_apply` — original line 19; missing docstring.
- [x] `test_all_settings_staged_then_apply_workspace_and_profiles` — original line 30; missing docstring.
- [x] `test_invalid_import_changes_nothing` — original line 53; missing docstring.
- [x] `test_configuration_inventory_and_read_only_saved_file_view` — original line 62; missing docstring.
- [x] `test_export_cannot_overwrite_any_active_configuration_file` — original line 83; missing docstring.
- [x] `test_export_category_review_precedes_zip_destination_and_cancel_aborts` — original line 94; missing docstring.
- [x] `test_export_category_review_precedes_zip_destination_and_cancel_aborts.select` — original line 97; missing docstring.
- [x] `test_export_category_review_precedes_zip_destination_and_cancel_aborts.save` — original line 99; missing docstring.
- [x] `test_import_category_cancel_preserves_saved_and_pending_settings` — original line 110; missing docstring.
- [x] `test_import_category_cancel_preserves_saved_and_pending_settings.open_file` — original line 116; missing docstring.
- [x] `test_import_category_cancel_preserves_saved_and_pending_settings.cancel_categories` — original line 118; missing docstring.
- [x] `test_partial_import_leaves_unselected_dialog_edits_untouched` — original line 129; missing docstring.

## [tests/ui/test_shared_work_gui.py](../tests/ui/test_shared_work_gui.py)

- [x] `test_split_viewers_share_decoded_tiles_and_invalidate_reload` — original line 19; missing docstring.
- [x] `test_markdown_split_reuses_thumbnail_and_index` — original line 44; missing docstring.
- [x] `test_equations_and_block_previews_share_images_and_fragment_indexes` — original line 55; missing docstring.
- [x] `test_shared_images_bounds_owner_cleanup_and_generation` — original line 69; missing docstring.
- [x] `test_shared_images_bounds_owner_cleanup_and_generation.load` — original line 73; missing docstring.

## [tests/ui/test_shortcut_search_gui.py](../tests/ui/test_shortcut_search_gui.py)

- [x] `test_search_names_keys_and_no_results` — original line 14; missing docstring.
- [x] `test_filter_keeps_unsaved_edits_and_removes_hidden_selection` — original line 31; missing docstring.
- [x] `test_reset_defaults_refilters_assigned_keys` — original line 45; missing docstring.

## [tests/ui/test_source_toggle_gui.py](../tests/ui/test_source_toggle_gui.py)

- [x] `test_toggle_skips_character_diff_parser_and_navigation_rebuild` — original line 17; missing docstring.
- [x] `test_toggle_skips_character_diff_parser_and_navigation_rebuild.unexpected` — original line 25; missing docstring.
- [x] `test_toggle_does_not_project_other_split_view` — original line 39; missing docstring.
- [x] `test_toggle_does_not_project_other_split_view.unexpected` — original line 45; missing docstring.
- [x] `test_source_edit_undo_and_nested_folded_components_still_work` — original line 53; missing docstring.

## [tests/ui/test_spelling_menu_gui.py](../tests/ui/test_spelling_menu_gui.py)

- [x] `popup` — original line 18; missing docstring.
- [x] `test_clicking_outside_spelling_menu_dismisses_it` — original line 60; missing docstring.
- [x] `test_escape_dismisses_spelling_menu_and_releases_grab` — original line 70; missing docstring.
- [x] `test_selecting_correction_dismisses_menu_and_edits_word` — original line 76; missing docstring.

## [tests/ui/test_splash.py](../tests/ui/test_splash.py)

- [x] `test_transport_uses_current_python_and_bounded_messages` — original line 19; missing docstring.
- [x] `test_unavailable_splash_does_not_block_startup` — original line 32; missing docstring.
- [x] `test_unavailable_splash_does_not_block_startup.fail` — original line 33; missing docstring.
- [x] `test_parent_reads_one_placement_before_mapping_its_window` — original line 39; missing docstring.
- [x] `test_bad_placement_is_optional_and_old_movement_messages_are_ignored` — original line 50; missing docstring.
- [x] `test_reader_accepts_progress_ignores_bad_input_and_signals_eof` — original line 61; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop` — original line 68; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.Screen.__enter__` — original line 72; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.Screen.progress` — original line 73; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.Screen.__exit__` — original line 74; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.Resources.__enter__` — original line 76; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.Resources.__exit__` — original line 77; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.App.__init__` — original line 79; missing docstring.
- [x] `test_launcher_shows_and_closes_splash_before_editor_mainloop.App.mainloop` — original line 80; missing docstring.

## [tests/ui/test_splash_gui.py](../tests/ui/test_splash_gui.py)

- [x] `test_logo_progress_and_animation_keep_canvas_items_stable` — original line 20; missing docstring.
- [x] `test_real_splash_process_stays_alive_and_closes_on_parent_eof` — original line 37; missing docstring.
- [x] `test_splash_never_repositions_after_it_is_shown` — original line 47; missing docstring.
- [x] `test_scaled_splash_fits_its_chosen_monitor_without_moving` — original line 64; missing docstring.
- [x] `test_application_uses_the_preselected_center_from_its_first_map` — original line 85; missing docstring.
- [x] `test_application_uses_the_preselected_center_from_its_first_map.Screen.placement` — original line 89; missing docstring.
- [x] `test_application_uses_the_preselected_center_from_its_first_map.Screen.progress` — original line 90; missing docstring.
- [x] `test_real_splash_stays_fixed_while_the_editor_initializes` — original line 101; missing docstring.
- [x] `test_real_splash_stays_fixed_while_the_editor_initializes.samples_ready` — original line 135; missing docstring.

## [tests/ui/test_squiggle_geometry_gui.py](../tests/ui/test_squiggle_geometry_gui.py)

- [x] `assert_aligned` — original line 14; missing docstring.
- [x] `test_squiggles_align_with_text_and_headings_at_each_zoom` — original line 37; missing docstring.
- [x] `test_nested_fields_and_scrolling_keep_squiggles_aligned` — original line 48; missing docstring.
- [x] `test_existing_squiggles_follow_zoom_changes` — original line 63; missing docstring.

## [tests/ui/test_startup_gui.py](../tests/ui/test_startup_gui.py)

- [x] `test_initial_blank_editor_projects_once_and_can_type` — original line 18; missing docstring.
- [x] `test_initial_blank_editor_projects_once_and_can_type.record` — original line 21; missing docstring.
- [x] `test_font_family_discovery_reuses_one_interpreter_cache` — original line 32; missing docstring.
- [x] `test_font_family_discovery_reuses_one_interpreter_cache.enumerate_fonts` — original line 35; missing docstring.
- [x] `test_failed_command_line_open_leaves_a_ready_blank_editor` — original line 44; missing docstring.

## [tests/ui/test_startup_position.py](../tests/ui/test_startup_position.py)

- [x] `test_monitor_selection_includes_negative_coordinates` — original line 14; missing docstring.
- [x] `test_missing_or_slow_monitor_discovery_uses_tk_fallback` — original line 21; missing docstring.
- [x] `test_missing_or_slow_monitor_discovery_uses_tk_fallback.timeout` — original line 27; missing docstring.

## [tests/ui/test_statistics_gui.py](../tests/ui/test_statistics_gui.py)

- [x] `select` — original line 16; missing docstring.
- [x] `test_report_menu_and_counts` — original line 23; missing docstring.
- [x] `test_report_recognizes_table_after_figure_body_setup` — original line 39; missing docstring.
- [x] `test_selection_counts_folded_source_and_preserves_status` — original line 52; missing docstring.
- [x] `test_selection_reuses_count_and_checks_only_selected_range` — original line 70; missing docstring.
- [x] `test_selection_reuses_count_and_checks_only_selected_range.count` — original line 75; missing docstring.
- [x] `test_selection_in_nested_body_and_destroyed_editor` — original line 85; missing docstring.
- [x] `test_selection_clears_on_switching_document` — original line 96; missing docstring.

## [tests/ui/test_tabulation.py](../tests/ui/test_tabulation.py)

- [x] `test_tab_width_default_validation_and_persistence` — original line 16; missing docstring.
- [x] `test_outdent_removes_one_configured_unit_including_mixed_whitespace` — original line 30; missing docstring.
- [x] `test_legacy_space_count_migrates_once` — original line 39; missing docstring.
- [x] `test_fractional_em_outdent_uses_measured_space_width` — original line 49; missing docstring.

## [tests/ui/test_tabulation_gui.py](../tests/ui/test_tabulation_gui.py)

- [x] `pixels` — original line 17; missing docstring.
- [x] `assert_stop` — original line 24; missing docstring.
- [x] `test_tabs_follow_em_not_space_width` — original line 35; missing docstring.
- [x] `test_wrapped_lists_and_definition_margins_use_configured_width` — original line 51; missing docstring.
- [x] `test_existing_nested_fields_raw_and_commands_update_with_zoom` — original line 61; missing docstring.
- [x] `test_inserted_table_uses_one_tab_unit` — original line 85; missing docstring.
- [x] `test_list_separator_and_real_wrapped_line_positions` — original line 96; missing docstring.
- [x] `test_list_spacing_survives_plain_edits_structural_edits_and_zoom` — original line 137; missing docstring.
- [x] `test_continuation_lines_and_extra_separator_spaces` — original line 155; missing docstring.
- [x] `test_existing_separator_tabs_keep_source_and_exact_stop` — original line 176; missing docstring.

## [tests/ui/test_theme_surfaces_gui.py](../tests/ui/test_theme_surfaces_gui.py)

- [x] `test_irixium_panels_dialogs_and_build_fields_follow_theme` — original line 19; missing docstring.
- [x] `test_build_output_tracks_theme_changes_but_ignores_document_palette` — original line 35; missing docstring.
- [x] `test_tall_irixium_tabs_have_fixed_cap_and_uniform_vertical_tiling_band` — original line 52; missing docstring.

## [tests/ui/test_toolbar_docking_gui.py](../tests/ui/test_toolbar_docking_gui.py)

- [x] `test_bands_share_row_and_tabs_expand_with_window` — original line 16; missing docstring.
- [x] `test_drag_grip_float_redock_lock_and_visibility` — original line 35; missing docstring.
- [x] `test_saved_locations_restore_and_menu_lock` — original line 57; missing docstring.
- [x] `test_panels_help_does_not_share_a_control_row` — original line 72; missing docstring.
- [x] `test_reading_report_has_markdown_tags` — original line 81; missing docstring.
- [x] `test_menu_switching_reuses_fonts_and_does_not_flush_idle_work` — original line 91; missing docstring.
- [x] `test_restart_restores_floating_and_docked_bands` — original line 102; missing docstring.

## [tests/ui/test_typz_gui.py](../tests/ui/test_typz_gui.py)

- [x] `test_archive_open_browser_tabs_save_and_reopen` — original line 14; missing docstring.
- [x] `test_archive_manifest_plain_tab_and_failed_save_preserve_edits` — original line 40; missing docstring.
- [x] `test_archive_conflict_save_as_and_split_lifetime` — original line 53; missing docstring.
- [x] `test_archive_pdf_uses_existing_viewer_and_rooted_navigation` — original line 67; missing docstring.
- [x] `test_archive_close_project_releases_members_after_normal_checks` — original line 79; missing docstring.

## [tests/ui/test_typz_members_gui.py](../tests/ui/test_typz_members_gui.py)

- [x] `test_create_add_and_delete_through_archive_buttons` — original line 14; missing docstring.
- [x] `test_real_drag_preserves_unsaved_shared_tab_and_split_views` — original line 40; missing docstring.
- [x] `test_entrypoint_move_preserves_dirty_manifest_and_project_navigation` — original line 64; missing docstring.
- [x] `test_structure_only_save_all_and_close_prompts` — original line 77; missing docstring.
- [x] `test_delete_cancel_and_invalid_cross_project_drop_keep_files` — original line 91; missing docstring.
- [x] `test_multiple_file_picker_returns_selected_files` — original line 102; missing docstring.
- [x] `test_moving_open_image_updates_viewer_source_and_preserves_archive_bytes` — original line 112; missing docstring.
- [x] `test_folder_drop_moves_subtree_and_manifest_entrypoint` — original line 126; missing docstring.
- [x] `test_application_close_cannot_discard_structure_changes_silently` — original line 136; missing docstring.

## [tests/ui/test_tyx_identity_gui.py](../tests/ui/test_tyx_identity_gui.py)

- [x] `test_default_identity_theme_and_icons` — original line 20; missing docstring.
- [x] `test_theme_can_be_selected_persistently_and_large_controls_fit` — original line 36; missing docstring.

## [tests/ui/test_view_split_buttons_gui.py](../tests/ui/test_view_split_buttons_gui.py)

- [x] `test_split_buttons_work_on_single_pane_and_keep_controls_small` — original line 18; missing docstring.
- [x] `test_split_button_targets_inactive_pane_and_supports_nested_splits` — original line 33; missing docstring.

## [tests/ui/test_workspace_gui.py](../tests/ui/test_workspace_gui.py)

- [x] `test_tabs_preserve_drafts_undo_zoom_and_existing_buffers` — original line 24; missing docstring.
- [x] `test_panels_move_all_edges_float_and_preserve_tree_state` — original line 49; missing docstring.
- [x] `test_include_trees_cross_file_jumps_and_unsaved_index` — original line 67; missing docstring.
- [x] `test_zoom_renders_equations_at_target_size_without_source_edits` — original line 93; missing docstring.
- [x] `test_zoom_renders_equations_at_target_size_without_source_edits.capture` — original line 104; missing docstring.
- [x] `test_preferences_consolidate_theme_build_commands_and_panels` — original line 123; missing docstring.
- [x] `test_build_saves_dirty_tabs_and_runs_in_active_document_directory` — original line 140; missing docstring.
- [x] `test_build_output_dock_moves_and_retains_log_and_preferences` — original line 160; missing docstring.
- [x] `test_custom_directory_dialog_selects_current_and_child` — original line 194; missing docstring.
- [x] `test_cross_file_rename_keeps_code_label_reference_syntax` — original line 208; missing docstring.
- [x] `test_close_tab_cancel_and_discard_keep_other_documents` — original line 227; missing docstring.
- [x] `test_inactive_tab_render_uses_its_fonts_and_document_root` — original line 240; missing docstring.
- [x] `test_figure_other_arguments_apply_cancel_and_local_undo` — original line 257; missing docstring.
- [x] `test_figure_argument_reference_navigation_and_nested_edits` — original line 288; missing docstring.
- [x] `test_list_decoration_source_mapping_clipboard_edit_and_undo` — original line 306; missing docstring.
- [x] `test_list_decoration_nested_previews_and_zoom` — original line 337; missing docstring.
- [x] `test_slider_and_wheel_zoom_use_ten_percent_steps` — original line 359; missing docstring.
- [x] `test_find_panel_checked_matches_escapes_replacement_and_undo` — original line 374; missing docstring.
- [x] `test_find_selection_only_stale_results_and_navigation` — original line 395; missing docstring.
- [x] `test_purple_labels_definition_delimiters_and_wrap_indentation` — original line 415; missing docstring.
- [x] `test_build_panel_displays_live_output_before_completion` — original line 432; missing docstring.
- [x] `test_find_panel_targets_active_document_and_rejects_stale_tab_matches` — original line 446; missing docstring.
- [x] `test_find_shortcut_precedes_native_control_h_delete` — original line 456; missing docstring.

## [tests/ui/test_x11_activation_gui.py](../tests/ui/test_x11_activation_gui.py)

- [x] `test_activation_notifies_window_manager_with_timestamp_and_real_client` — original line 22; missing docstring.

## [tools/check_boundaries.py](../tools/check_boundaries.py)

- [x] `runtime_imports.Visitor.visit_If` — original line 33; missing docstring.
- [x] `runtime_imports.Visitor.visit_Import` — original line 38; missing docstring.
- [x] `runtime_imports.Visitor.visit_ImportFrom` — original line 41; missing docstring.
- [x] `main` — original line 76; missing docstring.

## [tools/check_types.py](../tools/check_types.py)

- [x] `python_files` — original line 13; missing docstring.
- [x] `signature_errors` — original line 19; missing docstring.
- [x] `main` — original line 32; missing docstring.

## [tyx/application/cli.py](../tyx/application/cli.py)

- [x] `main` — original line 8; missing docstring.

## [tyx/application/documents.py](../tyx/application/documents.py)

- [x] `DocumentSession.default_suffix` — original line 52; missing docstring.
- [x] `DocumentSession.suggested_name` — original line 56; missing docstring.
- [x] `DocumentSession.display_name` — original line 60; missing docstring.
- [x] `DocumentSession.pdf` — original line 65; missing docstring.
- [x] `DocumentSession.primary_view` — original line 70; missing docstring.
- [x] `DocumentSession.add_view` — original line 74; missing docstring.
- [x] `DocumentSession.remove_view` — original line 78; missing docstring.

## [tyx/application/file_types.py](../tyx/application/file_types.py)

- [x] `ViewerBackend.reload` — original line 10; missing docstring.
- [x] `ViewerBackend.close` — original line 11; missing docstring.
- [x] `file_type` — original line 32; missing docstring.
- [x] `open_file_filters` — original line 37; missing docstring.

## [tyx/application/startup.py](../tyx/application/startup.py)

- [x] `load_spelling` — original line 14; missing docstring.
- [x] `load_palette` — original line 19; missing docstring.
- [x] `StartupResources.__init__` — original line 26; missing docstring.
- [x] `StartupResources.__enter__` — original line 32; missing docstring.
- [x] `StartupResources.spell_service` — original line 34; missing docstring.
- [x] `StartupResources.__exit__` — original line 38; missing docstring.
- [x] `StartupResources.__exit__.dispose` — original line 40; missing docstring.

## [tyx/application/view_contracts.py](../tyx/application/view_contracts.py)

- [x] `RegisteredView.session` — original line 9; missing docstring.

## [tyx/application/workspace.py](../tyx/application/workspace.py)

- [x] `DocumentWorkspace.__init__` — original line 11; missing docstring.
- [x] `DocumentWorkspace.add` — original line 17; missing docstring.
- [x] `DocumentWorkspace.remove` — original line 21; missing docstring.
- [x] `DocumentWorkspace.find` — original line 37; missing docstring.

## [tyx/core/analysis_cache.py](../tyx/core/analysis_cache.py)

- [x] `AnalysisCache.__init__` — original line 14; missing docstring.
- [x] `AnalysisCache.get` — original line 18; missing docstring.
- [x] `AnalysisCache.clear` — original line 29; missing docstring.

## [tyx/core/code_editing.py](../tyx/core/code_editing.py)

- [x] `code_index.inside` — original line 84; missing docstring.
- [x] `code_index.splice` — original line 85; missing docstring.

## [tyx/core/content_layout.py](../tyx/core/content_layout.py)

- [x] `ContentLayout.__init__` — original line 19; missing docstring.

## [tyx/core/document.py](../tyx/core/document.py)

- [x] `Document.__init__` — original line 63; missing docstring.
- [x] `Document.dirty` — original line 89; missing docstring.
- [x] `Document.index` — original line 93; missing docstring.
- [x] `Document.analysis_cache` — original line 107; missing docstring.
- [x] `Document.shared_index` — original line 113; missing docstring.
- [x] `Document.build_index` — original line 118; missing docstring.
- [x] `Document.load` — original line 122; missing docstring.
- [x] `Document.from_bytes` — original line 126; missing docstring.
- [x] `Document.save.check_disk` — original line 150; missing docstring.
- [x] `Document.replace` — original line 188; missing docstring.
- [x] `Document.history_bytes` — original line 246; missing docstring.
- [x] `Document.undo` — original line 248; missing docstring.
- [x] `Document.redo` — original line 251; missing docstring.
- [x] `Document._restore` — original line 254; missing docstring.
- [x] `Document.context_before` — original line 304; missing docstring.
- [x] `Document.context_before.declarations` — original line 308; missing docstring.
- [x] `Document.fragment` — original line 343; missing docstring.
- [x] `Document._validate_content` — original line 407; missing docstring.
- [x] `Document._edit_fields` — original line 412; missing docstring.
- [x] `rewrite_references` — original line 471; missing docstring.
- [x] `SourceFragment.__init__` — original line 497; missing docstring.
- [x] `SourceFragment.__init__.snapshot` — original line 499; missing docstring.
- [x] `SourceFragment.analysis_cache` — original line 507; missing docstring.
- [x] `SourceFragment.build_index` — original line 510; missing docstring.
- [x] `SourceFragment.serialized_text` — original line 514; missing docstring.
- [x] `SourceFragment.context_before` — original line 517; missing docstring.
- [x] `SourceFragment.imports_before` — original line 520; missing docstring.
- [x] `SourceFragment.save` — original line 529; missing docstring.

## [tyx/core/formatting.py](../tyx/core/formatting.py)

- [x] `compose_runs.add` — original line 23; missing docstring.
- [x] `styled_runs` — original line 42; missing docstring.

## [tyx/core/incremental.py](../tyx/core/incremental.py)

- [x] `shift_index.position` — original line 112; missing docstring.
- [x] `shift_index.shift_span` — original line 114; missing docstring.
- [x] `shift_index.shift_optional` — original line 121; missing docstring.
- [x] `shift_index.shift_target` — original line 124; missing docstring.
- [x] `shift_index.shift_figure` — original line 127; missing docstring.
- [x] `shift_index.shift_command` — original line 133; missing docstring.
- [x] `shift_index.shift_list` — original line 138; missing docstring.

## [tyx/core/lexing.py](../tyx/core/lexing.py)

- [x] `trivia_end` — original line 290; missing docstring.

## [tyx/core/lyx/importer.py](../tyx/core/lyx/importer.py)

- [x] `_escape` — original line 50; missing docstring.
- [x] `_comment` — original line 54; missing docstring.
- [x] `_name` — original line 62; missing docstring.
- [x] `_properties` — original line 67; missing docstring.
- [x] `_latex_source` — original line 82; missing docstring.
- [x] `_latex_front_matter` — original line 90; missing docstring.
- [x] `_semantic_command` — original line 117; missing docstring.
- [x] `_discard_inset_setting` — original line 129; missing docstring.
- [x] `_comment_source` — original line 135; missing docstring.
- [x] `_table_notes` — original line 156; missing docstring.
- [x] `_content_block` — original line 180; missing docstring.
- [x] `_definition_parts` — original line 184; missing docstring.
- [x] `_Converter.__init__` — original line 203; missing docstring.
- [x] `_Converter.prepare_floats` — original line 225; missing docstring.
- [x] `_Converter.float_label` — original line 254; missing docstring.
- [x] `_Converter.floating_figure` — original line 266; missing docstring.
- [x] `_Converter.prepare_math` — original line 280; missing docstring.
- [x] `_Converter.deferred` — original line 315; missing docstring.
- [x] `_Converter.text` — original line 319; missing docstring.
- [x] `_Converter.latex_image` — original line 332; missing docstring.
- [x] `_Converter.sequence` — original line 351; missing docstring.
- [x] `_Converter.inline` — original line 367; missing docstring.
- [x] `_Converter.inline.flush` — original line 371; missing docstring.
- [x] `_Converter.structured_inset` — original line 394; missing docstring.
- [x] `_Converter.custom` — original line 397; missing docstring.
- [x] `_Converter.layout` — original line 406; missing docstring.
- [x] `_Converter.inset` — original line 426; missing docstring.
- [x] `_Converter.table` — original line 514; missing docstring.
- [x] `_Converter.convert` — original line 539; missing docstring.

## [tyx/core/lyx/math_translation/macros.py](../tyx/core/lyx/math_translation/macros.py)

- [x] `literal` — original line 41; missing docstring.
- [x] `definition` — original line 45; missing docstring.
- [x] `expand` — original line 113; missing docstring.

## [tyx/core/lyx/math_translation/symbols.py](../tyx/core/lyx/math_translation/symbols.py)

- [x] `symbols` — original line 23; missing docstring.
- [x] `unicode_font` — original line 31; missing docstring.

## [tyx/core/lyx/math_translation/tokens.py](../tyx/core/lyx/math_translation/tokens.py)

- [x] `MathError.__init__` — original line 17; missing docstring.
- [x] `tokenize` — original line 23; missing docstring.
- [x] `Cursor.__init__` — original line 41; missing docstring.
- [x] `Cursor.skip` — original line 45; missing docstring.
- [x] `Cursor.peek` — original line 48; missing docstring.
- [x] `Cursor.take` — original line 52; missing docstring.
- [x] `Cursor.expect` — original line 58; missing docstring.
- [x] `Cursor.group` — original line 62; missing docstring.

## [tyx/core/lyx/math_translation/translator.py](../tyx/core/lyx/math_translation/translator.py)

- [x] `MathTranslation.complete` — original line 42; missing docstring.
- [x] `_quote` — original line 58; missing docstring.
- [x] `_text` — original line 62; missing docstring.
- [x] `_script` — original line 79; missing docstring.
- [x] `_delimiter_code` — original line 83; missing docstring.
- [x] `_Parser.__init__` — original line 88; missing docstring.
- [x] `_Parser.error` — original line 101; missing docstring.
- [x] `_Parser.math_text` — original line 106; missing docstring.
- [x] `_Parser.math_text.markup` — original line 109; missing docstring.
- [x] `_Parser.math_text.nested_math` — original line 111; missing docstring.
- [x] `_Parser.math_text.contents` — original line 116; missing docstring.
- [x] `_Parser.argument` — original line 135; missing docstring.
- [x] `_Parser.scoped_group` — original line 140; missing docstring.
- [x] `_Parser.optional` — original line 147; missing docstring.
- [x] `_Parser.sequence` — original line 151; missing docstring.
- [x] `_Parser.postfix` — original line 179; missing docstring.
- [x] `_Parser.delimiter` — original line 211; missing docstring.
- [x] `_Parser.atom` — original line 220; missing docstring.
- [x] `_Parser.atom.delim` — original line 285; missing docstring.
- [x] `_Parser.environment` — original line 411; missing docstring.

## [tyx/core/lyx/model.py](../tyx/core/lyx/model.py)

- [x] `LyXDocument.valid` — original line 174; missing docstring.

## [tyx/core/lyx/parser.py](../tyx/core/lyx/parser.py)

- [x] `parse_lyx.diagnostic` — original line 91; missing docstring.
- [x] `parse_lyx.append` — original line 94; missing docstring.
- [x] `parse_lyx.close` — original line 100; missing docstring.
- [x] `parse_lyx.block_content` — original line 209; missing docstring.

## [tyx/core/lyx/pythontex.py](../tyx/core/lyx/pythontex.py)

- [x] `_group` — original line 50; missing docstring.

## [tyx/core/markdown/document.py](../tyx/core/markdown/document.py)

- [x] `MarkdownDocument.build_index` — original line 11; missing docstring.

## [tyx/core/markdown/index.py](../tyx/core/markdown/index.py)

- [x] `MarkdownIndex.__init__` — original line 34; missing docstring.
- [x] `MarkdownIndex.__init__.protected_at` — original line 134; missing docstring.
- [x] `MarkdownIndex.add_heading` — original line 152; missing docstring.
- [x] `MarkdownIndex.escaped` — original line 157; missing docstring.
- [x] `MarkdownIndex.mask` — original line 163; missing docstring.

## [tyx/core/merge.py](../tyx/core/merge.py)

- [x] `has_conflicts` — original line 8; missing docstring.
- [x] `merge_parts.block` — original line 76; missing docstring.

## [tyx/core/parse_cache.py](../tyx/core/parse_cache.py)

- [x] `cached_boundary` — original line 19; missing docstring.
- [x] `cached_boundary.cached` — original line 21; missing docstring.

## [tyx/core/pdf_layout.py](../tyx/core/pdf_layout.py)

- [x] `PdfLayout.visible` — original line 26; missing docstring.

## [tyx/core/project.py](../tyx/core/project.py)

- [x] `ProjectIndex.__init__` — original line 97; missing docstring.
- [x] `ProjectIndex.read` — original line 102; missing docstring.
- [x] `ProjectIndex.collect` — original line 119; missing docstring.
- [x] `ProjectIndex.collect.visit` — original line 125; missing docstring.

## [tyx/core/search.py](../tyx/core/search.py)

- [x] `find_matches` — original line 64; missing docstring.
- [x] `replacement_edits` — original line 86; missing docstring.

## [tyx/core/source_types.py](../tyx/core/source_types.py)

- [x] `Target.kind` — original line 46; missing docstring.

## [tyx/core/spell_regions.py](../tyx/core/spell_regions.py)

- [x] `merge_ranges` — original line 13; missing docstring.
- [x] `move_ranges` — original line 22; missing docstring.
- [x] `move_ranges.left` — original line 24; missing docstring.
- [x] `move_ranges.right` — original line 25; missing docstring.
- [x] `lines_covering` — original line 29; missing docstring.
- [x] `words_covering.letter` — original line 55; missing docstring.
- [x] `edited_words.urls` — original line 98; missing docstring.
- [x] `intersect_prose` — original line 136; missing docstring.

## [tyx/core/syntax.py](../tyx/core/syntax.py)

- [x] `Index.__init__` — original line 66; missing docstring.
- [x] `Index._raw_span` — original line 107; missing docstring.
- [x] `Index._scan` — original line 113; missing docstring.
- [x] `Index._scan_code` — original line 250; missing docstring.
- [x] `Index._target` — original line 312; missing docstring.
- [x] `Index.problems` — original line 350; missing docstring.

## [tyx/core/undo_history.py](../tyx/core/undo_history.py)

- [x] `Change.nbytes` — original line 31; missing docstring.
- [x] `EditBatch.nbytes` — original line 40; missing docstring.
- [x] `EditBatch.apply` — original line 42; missing docstring.
- [x] `UndoStep.__post_init__` — original line 146; missing docstring.
- [x] `UndoStep.metadata_bytes` — original line 149; missing docstring.
- [x] `UndoStep.append` — original line 152; missing docstring.
- [x] `UndoStep.apply` — original line 160; missing docstring.

## [tyx/core/word_navigation.py](../tyx/core/word_navigation.py)

- [x] `_word` — original line 6; missing docstring.

## [tyx/platform/application_identity.py](../tyx/platform/application_identity.py)

- [x] `set_windows_app_id` — original line 7; missing docstring.

## [tyx/platform/dbus_signature.py](../tyx/platform/dbus_signature.py)

- [x] `wire_signature.decorate` — original line 30; missing docstring.

## [tyx/platform/dependencies.py](../tyx/platform/dependencies.py)

- [x] `scan_python` — original line 34; missing docstring.
- [x] `scan_python.numeric` — original line 61; missing docstring.

## [tyx/platform/desktop_settings.py](../tyx/platform/desktop_settings.py)

- [x] `locations` — original line 15; missing docstring.
- [x] `parser` — original line 22; missing docstring.
- [x] `color` — original line 31; missing docstring.
- [x] `palette_snapshot` — original line 39; missing docstring.

## [tyx/platform/file_associations.py](../tyx/platform/file_associations.py)

- [x] `remove_desktop` — original line 77; missing docstring.

## [tyx/platform/global_menu.py](../tyx/platform/global_menu.py)

- [x] `properties` — original line 95; missing docstring.
- [x] `GlobalMenu.__init__` — original line 125; missing docstring.
- [x] `GlobalMenu.mapped` — original line 137; missing docstring.
- [x] `GlobalMenu.start` — original line 140; missing docstring.
- [x] `GlobalMenu.request_recovery` — original line 150; missing docstring.
- [x] `GlobalMenu.recover` — original line 156; missing docstring.
- [x] `GlobalMenu.set_available` — original line 166; missing docstring.
- [x] `GlobalMenu.arrange_bar` — original line 172; missing docstring.
- [x] `GlobalMenu.set_menu` — original line 181; missing docstring.
- [x] `GlobalMenu.changed` — original line 186; missing docstring.
- [x] `GlobalMenu.flush` — original line 194; missing docstring.
- [x] `GlobalMenu.flush.walk` — original line 198; missing docstring.
- [x] `GlobalMenu.dispatch` — original line 213; missing docstring.
- [x] `GlobalMenu.close` — original line 254; missing docstring.
- [x] `make_interface.DBusMenu.__init__` — original line 284; missing docstring.
- [x] `make_interface.DBusMenu.replace` — original line 287; missing docstring.
- [x] `make_interface.DBusMenu.replace.structure` — original line 293; missing docstring.
- [x] `make_interface.DBusMenu.require` — original line 305; missing docstring.
- [x] `make_interface.DBusMenu.props` — original line 309; missing docstring.
- [x] `make_interface.DBusMenu.layout` — original line 313; missing docstring.
- [x] `make_interface.DBusMenu.Version` — original line 318; missing docstring.
- [x] `make_interface.DBusMenu.TextDirection` — original line 320; missing docstring.
- [x] `make_interface.DBusMenu.Status` — original line 322; missing docstring.
- [x] `make_interface.DBusMenu.IconThemePath` — original line 324; missing docstring.
- [x] `make_interface.DBusMenu.GetLayout` — original line 326; missing docstring.
- [x] `make_interface.DBusMenu.GetGroupProperties` — original line 329; missing docstring.
- [x] `make_interface.DBusMenu.GetProperty` — original line 332; missing docstring.
- [x] `make_interface.DBusMenu.Event` — original line 338; missing docstring.
- [x] `make_interface.DBusMenu.EventGroup` — original line 342; missing docstring.
- [x] `make_interface.DBusMenu.AboutToShow` — original line 349; missing docstring.
- [x] `make_interface.DBusMenu.AboutToShowGroup` — original line 352; missing docstring.
- [x] `make_interface.DBusMenu.LayoutUpdated` — original line 359; missing docstring.
- [x] `make_interface.DBusMenu.ItemsPropertiesUpdated` — original line 361; missing docstring.
- [x] `make_interface.DBusMenu.ItemActivationRequested` — original line 363; missing docstring.
- [x] `BusTransport.__init__` — original line 379; missing docstring.
- [x] `BusTransport.menu_event` — original line 385; missing docstring.
- [x] `BusTransport.recover_registration` — original line 395; missing docstring.
- [x] `BusTransport.recover_registration.request` — original line 396; missing docstring.
- [x] `BusTransport.start` — original line 401; missing docstring.
- [x] `BusTransport.schedule` — original line 402; missing docstring.
- [x] `BusTransport.publish` — original line 407; missing docstring.
- [x] `BusTransport.sync` — original line 410; missing docstring.
- [x] `BusTransport.answer` — original line 412; missing docstring.
- [x] `BusTransport.answer.done` — original line 413; missing docstring.
- [x] `BusTransport.prepare` — original line 416; missing docstring.
- [x] `BusTransport.stop` — original line 422; missing docstring.
- [x] `BusTransport.run` — original line 425; missing docstring.
- [x] `BusTransport.serve` — original line 432; missing docstring.
- [x] `BusTransport.serve.call` — original line 443; missing docstring.
- [x] `BusTransport.serve.register` — original line 445; missing docstring.
- [x] `BusTransport.serve.repair_menu` — original line 455; missing docstring.
- [x] `BusTransport.serve.owner_changed` — original line 472; missing docstring.

## [tyx/platform/installation.py](../tyx/platform/installation.py)

- [x] `check_python` — original line 129; missing docstring.
- [x] `desktop_entry` — original line 153; missing docstring.
- [x] `icon_bytes` — original line 210; missing docstring.

## [tyx/platform/kde_places.py](../tyx/platform/kde_places.py)

- [x] `local_name` — original line 13; missing docstring.
- [x] `metadata` — original line 16; missing docstring.

## [tyx/platform/maintenance.py](../tyx/platform/maintenance.py)

- [x] `signature` — original line 41; missing docstring.
- [x] `review_install` — original line 48; missing docstring.
- [x] `review_uninstall` — original line 62; missing docstring.
- [x] `validate_plan` — original line 83; missing docstring.
- [x] `uninstall_application` — original line 88; missing docstring.

## [tyx/platform/native_window.py](../tyx/platform/native_window.py)

- [x] `Connection.__init__` — original line 45; missing docstring.
- [x] `Connection.__enter__` — original line 66; missing docstring.
- [x] `Connection.__exit__` — original line 67; missing docstring.
- [x] `Connection.reply` — original line 68; missing docstring.
- [x] `Connection.atom` — original line 75; missing docstring.
- [x] `Connection.client` — original line 82; missing docstring.
- [x] `Connection.get` — original line 89; missing docstring.
- [x] `Connection.set` — original line 97; missing docstring.
- [x] `Connection.numbers` — original line 105; missing docstring.
- [x] `NativeWindow.__init__` — original line 118; missing docstring.
- [x] `NativeWindow.event` — original line 130; missing docstring.
- [x] `NativeWindow.schedule` — original line 133; missing docstring.
- [x] `NativeWindow.take_focus` — original line 135; missing docstring.
- [x] `NativeWindow.refresh` — original line 140; missing docstring.
- [x] `NativeWindow.close` — original line 178; missing docstring.

## [tyx/platform/window_buttons_repair.py](../tyx/platform/window_buttons_repair.py)

- [x] `data_home` — original line 82; missing docstring.
- [x] `run_repair` — original line 166; missing docstring.

## [tyx/platform/windows_installation.py](../tyx/platform/windows_installation.py)

- [x] `install_paths` — original line 52; missing docstring.
- [x] `powershell_literal` — original line 123; missing docstring.
- [x] `powershell` — original line 160; missing docstring.
- [x] `shortcut_check_script` — original line 176; missing docstring.
- [x] `verify_shortcut` — original line 189; missing docstring.
- [x] `notify_shortcut` — original line 195; missing docstring.
- [x] `icon_bytes` — original line 206; missing docstring.
- [x] `register_application` — original line 260; missing docstring.
- [x] `notify_shell` — original line 267; missing docstring.
- [x] `install` — original line 276; missing docstring.
- [x] `registration_work` — original line 295; missing docstring.
- [x] `removal_registry` — original line 307; missing docstring.
- [x] `removal_registry.collect` — original line 310; missing docstring.
- [x] `unregister_application` — original line 333; missing docstring.

## [tyx/services/build.py](../tyx/services/build.py)

- [x] `build_spec` — original line 54; missing docstring.
- [x] `BuildRunner.__init__` — original line 67; missing docstring.
- [x] `BuildRunner.start` — original line 75; missing docstring.
- [x] `BuildRunner.read_output` — original line 94; missing docstring.
- [x] `BuildRunner.drain` — original line 116; missing docstring.
- [x] `BuildRunner.poll` — original line 123; missing docstring.
- [x] `BuildRunner.stop` — original line 138; missing docstring.
- [x] `BuildRunner.stop.force` — original line 147; missing docstring.
- [x] `BuildRunner.close` — original line 156; missing docstring.

## [tyx/services/compilation.py](../tyx/services/compilation.py)

- [x] `_compile` — original line 107; missing docstring.

## [tyx/services/file_observer.py](../tyx/services/file_observer.py)

- [x] `DiskSnapshot.text` — original line 16; missing docstring.
- [x] `signature` — original line 18; missing docstring.
- [x] `read_snapshot` — original line 22; missing docstring.
- [x] `FileObserver.__init__` — original line 34; missing docstring.
- [x] `FileObserver.scan` — original line 36; missing docstring.

## [tyx/services/native_build.py](../tyx/services/native_build.py)

- [x] `NativeBuildRunner.__init__` — original line 99; missing docstring.

## [tyx/services/pdf.py](../tyx/services/pdf.py)

- [x] `file_stamp` — original line 46; missing docstring.
- [x] `render_tile` — original line 105; missing docstring.
- [x] `PdfService.__init__` — original line 128; missing docstring.
- [x] `PdfService.reload` — original line 138; missing docstring.
- [x] `PdfService.request` — original line 141; missing docstring.
- [x] `PdfService.poll` — original line 148; missing docstring.
- [x] `PdfService.close` — original line 183; missing docstring.

## [tyx/services/rendering.py](../tyx/services/rendering.py)

- [x] `Request.key` — original line 42; missing docstring.
- [x] `Result.__post_init__` — original line 52; missing docstring.
- [x] `Renderer.__init__` — original line 164; missing docstring.
- [x] `Renderer.remember` — original line 208; missing docstring.

## [tyx/services/spelling.py](../tyx/services/spelling.py)

- [x] `Enchant.__init__` — original line 25; missing docstring.
- [x] `Enchant.languages` — original line 48; missing docstring.
- [x] `Enchant.select` — original line 54; missing docstring.
- [x] `Enchant.check` — original line 61; missing docstring.
- [x] `Enchant.add` — original line 70; missing docstring.
- [x] `Enchant.close` — original line 73; missing docstring.
- [x] `detect_languages` — original line 78; missing docstring.
- [x] `SpellService.__init__` — original line 88; missing docstring.
- [x] `SpellService.default_language` — original line 93; missing docstring.
- [x] `SpellService.check` — original line 97; missing docstring.
- [x] `SpellService.request` — original line 111; missing docstring.
- [x] `SpellService.request_document.task` — original line 137; missing docstring.
- [x] `SpellService.ignore` — original line 149; missing docstring.
- [x] `SpellService.add` — original line 151; missing docstring.
- [x] `SpellService.add.task` — original line 152; missing docstring.
- [x] `SpellService.close` — original line 157; missing docstring.
- [x] `SpellService.close.cleanup` — original line 160; missing docstring.

## [tyx/services/typz.py](../tyx/services/typz.py)

- [x] `ArchiveProject.__init__` — original line 121; missing docstring.

## [tyx/services/typz_members.py](../tyx/services/typz_members.py)

- [x] `ArchiveChanges.__init__` — original line 50; missing docstring.

## [tyx/settings/colors.py](../tyx/settings/colors.py)

- [x] `valid_color` — original line 46; missing docstring.
- [x] `validate_colors` — original line 49; missing docstring.

## [tyx/settings/configuration_files.py](../tyx/settings/configuration_files.py)

- [x] `configuration_files` — original line 19; missing docstring.
- [x] `stage_file` — original line 34; missing docstring.
- [x] `ConfigurationStore.read` — original line 45; missing docstring.
- [x] `ConfigurationStore.write` — original line 54; missing docstring.

## [tyx/settings/docks.py](../tyx/settings/docks.py)

- [x] `validate_sizes` — original line 10; missing docstring.
- [x] `validate_geometries` — original line 19; missing docstring.

## [tyx/settings/fonts.py](../tyx/settings/fonts.py)

- [x] `validate_fonts` — original line 24; missing docstring.

## [tyx/settings/keybindings.py](../tyx/settings/keybindings.py)

- [x] `key_spec` — original line 6; missing docstring.
- [x] `validate_shortcuts` — original line 21; missing docstring.

## [tyx/settings/migrations.py](../tyx/settings/migrations.py)

- [x] `migrate_settings` — original line 10; missing docstring.

## [tyx/settings/preferences.py](../tyx/settings/preferences.py)

- [x] `Preferences.__init__` — original line 51; missing docstring.
- [x] `Preferences._load` — original line 66; missing docstring.
- [x] `Preferences.configuration_files` — original line 155; missing docstring.
- [x] `Preferences.valid_background` — original line 159; missing docstring.
- [x] `Preferences.save` — original line 162; missing docstring.
- [x] `Preferences.snapshot` — original line 166; missing docstring.
- [x] `Preferences.apply` — original line 200; missing docstring.
- [x] `Preferences.update` — original line 205; missing docstring.
- [x] `Preferences._write_updates` — original line 212; missing docstring.

## [tyx/settings/recent.py](../tyx/settings/recent.py)

- [x] `validate_recent_file_limit` — original line 10; missing docstring.

## [tyx/settings/schema.py](../tyx/settings/schema.py)

- [x] `SettingsSnapshot.to_flat` — original line 63; missing docstring.
- [x] `SettingsSnapshot.from_flat` — original line 67; missing docstring.

## [tyx/settings/store.py](../tyx/settings/store.py)

- [x] `SettingsStore.__init__` — original line 13; missing docstring.
- [x] `SettingsStore.read` — original line 17; missing docstring.
- [x] `SettingsStore.write` — original line 22; missing docstring.

## [tyx/settings/tabs.py](../tyx/settings/tabs.py)

- [x] `validate_tab_width` — original line 11; missing docstring.

## [tyx/settings/toolbars.py](../tyx/settings/toolbars.py)

- [x] `toolbar_layout` — original line 6; missing docstring.

## [tyx/settings/transfer.py](../tyx/settings/transfer.py)

- [x] `read_payload` — original line 20; missing docstring.
- [x] `write_payload` — original line 30; missing docstring.
- [x] `export_colors` — original line 35; missing docstring.
- [x] `import_colors` — original line 39; missing docstring.
- [x] `category_names` — original line 47; missing docstring.
- [x] `selected_categories` — original line 51; missing docstring.
- [x] `export_settings` — original line 58; missing docstring.
- [x] `read_settings_archive` — original line 73; missing docstring.
- [x] `import_settings` — original line 96; missing docstring.
- [x] `import_categories` — original line 100; missing docstring.

## [tyx/settings/validation.py](../tyx/settings/validation.py)

- [x] `validate_update` — original line 32; missing docstring.

## [tyx/ui/app.py](../tyx/ui/app.py)

- [x] `__getattr__` — original line 50; missing docstring.
- [x] `Application.__init__` — original line 74; missing docstring.
- [x] `Application._initialize` — original line 82; missing docstring.
- [x] `Application.startup_progress` — original line 187; missing docstring.
- [x] `Application.set_startup_geometry` — original line 191; missing docstring.
- [x] `Application.open_component` — original line 203; missing docstring.
- [x] `Application.cancel_equation` — original line 206; missing docstring.
- [x] `Application.finish_draft` — original line 209; missing docstring.
- [x] `Application.toggle_source` — original line 212; missing docstring.
- [x] `Application.navigate_source` — original line 216; missing docstring.
- [x] `Application.sessions` — original line 219; missing docstring.
- [x] `Application.render_sessions` — original line 222; missing docstring.
- [x] `Application.all_sessions` — original line 226; missing docstring.
- [x] `Application.document_break_group` — original line 231; missing docstring.
- [x] `Application.changed` — original line 234; missing docstring.
- [x] `Application.release_equation_photo` — original line 239; missing docstring.
- [x] `Application.poll` — original line 245; missing docstring.
- [x] `Application.command_focus` — original line 254; missing docstring.
- [x] `Application.clipboard_command` — original line 258; missing docstring.
- [x] `Application.queue_reveal` — original line 266; missing docstring.
- [x] `Application.queue_reveal.reveal` — original line 267; missing docstring.
- [x] `Application.undo` — original line 300; missing docstring.
- [x] `Application.redo` — original line 303; missing docstring.
- [x] `Application.insert_text` — original line 306; missing docstring.
- [x] `Application.insert_equation` — original line 311; missing docstring.
- [x] `Application.show_panel` — original line 317; missing docstring.
- [x] `Application.show_find` — original line 326; missing docstring.
- [x] `Application.show_build_output` — original line 331; missing docstring.
- [x] `Application.show_preferences` — original line 336; missing docstring.
- [x] `Application.save_docks` — original line 340; missing docstring.
- [x] `Application.show_about` — original line 347; missing docstring.
- [x] `Application.help` — original line 351; missing docstring.
- [x] `Application.install_application` — original line 355; missing docstring.
- [x] `Application.uninstall_application` — original line 362; missing docstring.
- [x] `Application.show_statistics` — original line 380; missing docstring.
- [x] `Application.close` — original line 384; missing docstring.
- [x] `Application.destroy` — original line 391; missing docstring.
- [x] `main` — original line 438; missing docstring.

## [tyx/ui/application_api.py](../tyx/ui/application_api.py)

- [x] `ApplicationAPI.renderer` — original line 53; missing docstring.
- [x] `ApplicationAPI.renderer` — original line 57; missing docstring.
- [x] `ApplicationAPI.photos` — original line 61; missing docstring.
- [x] `ApplicationAPI.photos` — original line 65; missing docstring.
- [x] `ApplicationAPI.rendered_results` — original line 69; missing docstring.
- [x] `ApplicationAPI.rendered_results` — original line 73; missing docstring.
- [x] `ApplicationAPI.render_queue_timer` — original line 77; missing docstring.
- [x] `ApplicationAPI.render_queue_timer` — original line 81; missing docstring.
- [x] `ApplicationAPI.builder` — original line 85; missing docstring.
- [x] `ApplicationAPI.builder` — original line 89; missing docstring.
- [x] `ApplicationAPI.build_output` — original line 93; missing docstring.
- [x] `ApplicationAPI.build_output` — original line 97; missing docstring.
- [x] `ApplicationAPI.project` — original line 101; missing docstring.
- [x] `ApplicationAPI.project` — original line 105; missing docstring.
- [x] `ApplicationAPI.project_documents` — original line 109; missing docstring.
- [x] `ApplicationAPI.project_documents` — original line 113; missing docstring.
- [x] `ApplicationAPI.project_issues` — original line 117; missing docstring.
- [x] `ApplicationAPI.project_issues` — original line 121; missing docstring.
- [x] `ApplicationAPI.navigation_token` — original line 125; missing docstring.
- [x] `ApplicationAPI.navigation_token` — original line 129; missing docstring.
- [x] `ApplicationAPI.navigation_timers` — original line 133; missing docstring.
- [x] `ApplicationAPI.navigation_timers` — original line 137; missing docstring.
- [x] `ApplicationAPI.next_document_identity` — original line 141; missing docstring.
- [x] `ApplicationAPI.next_document_identity` — original line 145; missing docstring.
- [x] `ApplicationAPI.zoom_timer` — original line 149; missing docstring.
- [x] `ApplicationAPI.zoom_timer` — original line 153; missing docstring.
- [x] `ApplicationAPI.zoom_wheel_remainder` — original line 157; missing docstring.
- [x] `ApplicationAPI.zoom_wheel_remainder` — original line 161; missing docstring.
- [x] `ApplicationAPI.tabs` — original line 165; missing docstring.
- [x] `ApplicationAPI.active_tab` — original line 169; missing docstring.
- [x] `ApplicationAPI.active_tab` — original line 175; missing docstring.
- [x] `ApplicationAPI.active_view` — original line 179; missing docstring.
- [x] `ApplicationAPI.active_view` — original line 185; missing docstring.
- [x] `ApplicationAPI.external_files` — original line 189; missing docstring.
- [x] `ApplicationAPI.document` — original line 194; missing docstring.
- [x] `ApplicationAPI.document` — original line 198; missing docstring.
- [x] `ApplicationAPI.editor` — original line 202; missing docstring.
- [x] `ApplicationAPI.editor` — original line 206; missing docstring.
- [x] `ApplicationAPI.gutter` — original line 210; missing docstring.
- [x] `ApplicationAPI.gutter` — original line 214; missing docstring.
- [x] `ApplicationAPI.draft` — original line 218; missing docstring.
- [x] `ApplicationAPI.draft` — original line 222; missing docstring.
- [x] `ApplicationAPI.editing_span` — original line 226; missing docstring.
- [x] `ApplicationAPI.editing_span` — original line 230; missing docstring.
- [x] `ApplicationAPI.preview_bindings` — original line 234; missing docstring.
- [x] `ApplicationAPI.preview_bindings` — original line 238; missing docstring.
- [x] `ApplicationAPI.requests` — original line 242; missing docstring.
- [x] `ApplicationAPI.requests` — original line 246; missing docstring.
- [x] `ApplicationAPI.source_mode` — original line 250; missing docstring.
- [x] `ApplicationAPI.source_mode` — original line 254; missing docstring.
- [x] `ApplicationAPI.loading_document` — original line 258; missing docstring.
- [x] `ApplicationAPI.loading_document` — original line 262; missing docstring.
- [x] `ApplicationAPI.references_ready` — original line 266; missing docstring.
- [x] `ApplicationAPI.references_ready` — original line 270; missing docstring.
- [x] `ApplicationAPI.reference_ready_timer` — original line 274; missing docstring.
- [x] `ApplicationAPI.reference_ready_timer` — original line 278; missing docstring.
- [x] `ApplicationAPI.editing` — original line 282; missing docstring.
- [x] `ApplicationAPI.document_tab` — original line 286; missing docstring.
- [x] `ApplicationAPI.root_path` — original line 290; missing docstring.
- [x] `ApplicationAPI.detect_themes` — original line 293; missing docstring.
- [x] `ApplicationAPI.setup_menu` — original line 296; missing docstring.
- [x] `ApplicationAPI.refresh_recent_menu` — original line 299; missing docstring.
- [x] `ApplicationAPI.store_recent_files` — original line 302; missing docstring.
- [x] `ApplicationAPI.remember_file` — original line 305; missing docstring.
- [x] `ApplicationAPI.clear_recent_files` — original line 308; missing docstring.
- [x] `ApplicationAPI.setup_widgets` — original line 311; missing docstring.
- [x] `ApplicationAPI.document_changed` — original line 314; missing docstring.
- [x] `ApplicationAPI.update_tab_bar` — original line 317; missing docstring.
- [x] `ApplicationAPI.update_tab_titles` — original line 320; missing docstring.
- [x] `ApplicationAPI.references_available` — original line 323; missing docstring.
- [x] `ApplicationAPI.guard_reference_event` — original line 326; missing docstring.
- [x] `ApplicationAPI.set_reference_controls` — original line 329; missing docstring.
- [x] `ApplicationAPI.begin_reference_loading` — original line 332; missing docstring.
- [x] `ApplicationAPI.update_reference_access` — original line 335; missing docstring.
- [x] `ApplicationAPI.finish_reference_loading` — original line 338; missing docstring.
- [x] `ApplicationAPI.shift_navigation` — original line 341; missing docstring.
- [x] `ApplicationAPI.refresh_index` — original line 344; missing docstring.
- [x] `ApplicationAPI.navigate_location` — original line 347; missing docstring.
- [x] `ApplicationAPI.schedule_navigation` — original line 350; missing docstring.
- [x] `ApplicationAPI.goto_selected` — original line 353; missing docstring.
- [x] `ApplicationAPI.schedule_rendering` — original line 356; missing docstring.
- [x] `ApplicationAPI.queue_rendering` — original line 359; missing docstring.
- [x] `ApplicationAPI.render_result` — original line 362; missing docstring.
- [x] `ApplicationAPI.photo` — original line 365; missing docstring.
- [x] `ApplicationAPI.clear_equation_preview` — original line 368; missing docstring.
- [x] `ApplicationAPI.adopt_equation_preview` — original line 371; missing docstring.
- [x] `ApplicationAPI.show_equation_result` — original line 374; missing docstring.
- [x] `ApplicationAPI.retain_render_results` — original line 377; missing docstring.
- [x] `ApplicationAPI.refresh_images` — original line 380; missing docstring.
- [x] `ApplicationAPI.refresh_figure_previews` — original line 384; missing docstring.
- [x] `ApplicationAPI.toggle_toolbar` — original line 387; missing docstring.
- [x] `ApplicationAPI.configure_toolbar` — original line 390; missing docstring.
- [x] `ApplicationAPI.style_toolbar_buttons` — original line 393; missing docstring.
- [x] `ApplicationAPI.choose_editor_background` — original line 396; missing docstring.
- [x] `ApplicationAPI.configure_inline_commands` — original line 399; missing docstring.
- [x] `ApplicationAPI.set_inline_commands` — original line 402; missing docstring.
- [x] `ApplicationAPI.apply_editor_indentation` — original line 405; missing docstring.
- [x] `ApplicationAPI.apply_editor_fonts` — original line 408; missing docstring.
- [x] `ApplicationAPI.refresh_session_fonts` — original line 411; missing docstring.
- [x] `ApplicationAPI.apply_editor_colors` — original line 414; missing docstring.
- [x] `ApplicationAPI.refresh_equation_previews` — original line 417; missing docstring.
- [x] `ApplicationAPI.configure_editor_background` — original line 420; missing docstring.
- [x] `ApplicationAPI.ensure_label` — original line 423; missing docstring.
- [x] `ApplicationAPI.label_selected` — original line 426; missing docstring.
- [x] `ApplicationAPI.pick_reference` — original line 429; missing docstring.
- [x] `ApplicationAPI.active_session` — original line 433; missing docstring.
- [x] `ApplicationAPI.confirm_discard` — original line 436; missing docstring.
- [x] `ApplicationAPI.confirm_document` — original line 439; missing docstring.
- [x] `ApplicationAPI.activate_tab` — original line 442; missing docstring.
- [x] `ApplicationAPI.select_tab` — original line 445; missing docstring.
- [x] `ApplicationAPI.click_tab_close` — original line 448; missing docstring.
- [x] `ApplicationAPI.middle_close_tab` — original line 451; missing docstring.
- [x] `ApplicationAPI.new` — original line 454; missing docstring.
- [x] `ApplicationAPI.open` — original line 457; missing docstring.
- [x] `ApplicationAPI.open_path` — original line 460; missing docstring.
- [x] `ApplicationAPI.set_external_change` — original line 463; missing docstring.
- [x] `ApplicationAPI.external_file_changed` — original line 466; missing docstring.
- [x] `ApplicationAPI.can_review_disk` — original line 469; missing docstring.
- [x] `ApplicationAPI.apply_disk_version` — original line 472; missing docstring.
- [x] `ApplicationAPI.review_disk` — original line 475; missing docstring.
- [x] `ApplicationAPI.reload_disk` — original line 478; missing docstring.
- [x] `ApplicationAPI.recreate_disk` — original line 481; missing docstring.
- [x] `ApplicationAPI.load_path` — original line 484; missing docstring.
- [x] `ApplicationAPI.close_tab` — original line 487; missing docstring.
- [x] `ApplicationAPI.save_all` — original line 490; missing docstring.
- [x] `ApplicationAPI.save_document` — original line 493; missing docstring.
- [x] `ApplicationAPI.save` — original line 496; missing docstring.
- [x] `ApplicationAPI.save_as` — original line 499; missing docstring.
- [x] `ApplicationAPI.save_to` — original line 502; missing docstring.
- [x] `ApplicationAPI.save_tab_to` — original line 505; missing docstring.
- [x] `ApplicationAPI.build_document` — original line 508; missing docstring.
- [x] `ApplicationAPI.navigation_panels` — original line 512; missing docstring.
- [x] `ApplicationAPI.update_build_output` — original line 515; missing docstring.
- [x] `ApplicationAPI.queue_zoom` — original line 518; missing docstring.
- [x] `ApplicationAPI.set_zoom` — original line 521; missing docstring.
- [x] `ApplicationAPI.poll_zoom_images` — original line 524; missing docstring.
- [x] `ApplicationAPI.adjust_zoom_from_wheel` — original line 527; missing docstring.
- [x] `ApplicationAPI.toggle_spelling` — original line 530; missing docstring.
- [x] `ApplicationAPI.refresh_spelling` — original line 533; missing docstring.

## [tyx/ui/components/arguments.py](../tyx/ui/components/arguments.py)

- [x] `ArgumentField.setup_arguments` — original line 20; missing docstring.
- [x] `ArgumentField.arguments_modified` — original line 48; missing docstring.
- [x] `ArgumentField.highlight_arguments.position` — original line 61; missing docstring.
- [x] `ArgumentField.undo_arguments` — original line 68; missing docstring.
- [x] `ArgumentField.navigate_arguments` — original line 75; missing docstring.
- [x] `ArgumentField.navigate_arguments.index` — original line 78; missing docstring.
- [x] `ArgumentField.destroy` — original line 92; missing docstring.

## [tyx/ui/components/blocks.py](../tyx/ui/components/blocks.py)

- [x] `InlineBlock.__init__` — original line 35; missing docstring.
- [x] `InlineBlock.schedule_layout` — original line 77; missing docstring.
- [x] `InlineBlock.fit_to_editor` — original line 81; missing docstring.
- [x] `InlineBlock.toggle_source` — original line 90; missing docstring.
- [x] `InlineBlock.focus_editor` — original line 104; missing docstring.
- [x] `InlineBlock.apply` — original line 110; missing docstring.
- [x] `InlineBlock.cancel` — original line 130; missing docstring.
- [x] `InlineBlock.destroy` — original line 133; missing docstring.
- [x] `InlineFigure.find_block` — original line 168; missing docstring.
- [x] `InlineFigure.setup_first_field` — original line 172; missing docstring.
- [x] `InlineFigure.commit` — original line 179; missing docstring.
- [x] `InlineCommand.find_block` — original line 197; missing docstring.
- [x] `InlineCommand.setup_first_field` — original line 202; missing docstring.
- [x] `InlineCommand.commit` — original line 206; missing docstring.

## [tyx/ui/components/body_preview.py](../tyx/ui/components/body_preview.py)

- [x] `BlockBodyPreview.__init__` — original line 22; missing docstring.
- [x] `BlockBodyPreview.__getattr__` — original line 50; missing docstring.
- [x] `BlockBodyPreview.refresh` — original line 54; missing docstring.
- [x] `BlockBodyPreview.update_request` — original line 62; missing docstring.
- [x] `BlockBodyPreview.enqueue` — original line 110; missing docstring.
- [x] `BlockBodyPreview.set_width` — original line 114; missing docstring.
- [x] `BlockBodyPreview.render_sessions` — original line 119; missing docstring.
- [x] `BlockBodyPreview.show_result` — original line 132; missing docstring.
- [x] `BlockBodyPreview.release` — original line 161; missing docstring.

## [tyx/ui/components/equation.py](../tyx/ui/components/equation.py)

- [x] `InlineEquation.__init__` — original line 36; missing docstring.
- [x] `InlineEquation.schedule_layout` — original line 88; missing docstring.
- [x] `InlineEquation.fit_to_editor` — original line 92; missing docstring.
- [x] `InlineEquation.update_width_mode` — original line 136; missing docstring.
- [x] `InlineEquation.modified` — original line 148; missing docstring.
- [x] `InlineEquation.value` — original line 158; missing docstring.
- [x] `InlineEquation.request_preview` — original line 179; missing docstring.
- [x] `InlineEquation.apply` — original line 200; missing docstring.
- [x] `InlineEquation.focus_editor` — original line 217; missing docstring.
- [x] `InlineEquation.destroy` — original line 224; missing docstring.

## [tyx/ui/components/folded.py](../tyx/ui/components/folded.py)

- [x] `ReadOnlyMode.get` — original line 33; missing docstring.
- [x] `ReadOnlyText.__init__` — original line 53; missing docstring.
- [x] `ReadOnlyText._proxy` — original line 59; missing docstring.
- [x] `ReadOnlyText.project` — original line 64; missing docstring.
- [x] `ReadOnlyText.paste` — original line 71; missing docstring.
- [x] `ReadOnlyText.cut` — original line 74; missing docstring.
- [x] `ReadOnlyText.edit_at_cursor` — original line 77; missing docstring.
- [x] `ReadOnlyPreview.__init__` — original line 101; missing docstring.
- [x] `ReadOnlyPreview.refresh_gutter_font` — original line 146; missing docstring.
- [x] `ReadOnlyPreview.layout_pending` — original line 149; missing docstring.
- [x] `ReadOnlyPreview.invalidate_layout` — original line 152; missing docstring.
- [x] `ReadOnlyPreview.root_path` — original line 156; missing docstring.
- [x] `ReadOnlyPreview.schedule` — original line 159; missing docstring.
- [x] `ReadOnlyPreview.configured` — original line 163; missing docstring.
- [x] `ReadOnlyPreview.set_width` — original line 168; missing docstring.
- [x] `ReadOnlyPreview.fit` — original line 175; missing docstring.
- [x] `ReadOnlyPreview.open_component` — original line 197; missing docstring.
- [x] `ReadOnlyPreview.document_break_group` — original line 200; missing docstring.
- [x] `ReadOnlyPreview.undo` — original line 203; missing docstring.
- [x] `ReadOnlyPreview.redo` — original line 206; missing docstring.
- [x] `ReadOnlyPreview.make_equation` — original line 209; missing docstring.
- [x] `ReadOnlyPreview.release` — original line 229; missing docstring.
- [x] `BlockPlaceholder.__init__` — original line 256; missing docstring.
- [x] `BlockPlaceholder.render_request` — original line 309; missing docstring.
- [x] `BlockPlaceholder.update_label` — original line 312; missing docstring.
- [x] `BlockPlaceholder.refresh_preview` — original line 320; missing docstring.
- [x] `BlockPlaceholder.configured` — original line 324; missing docstring.
- [x] `BlockPlaceholder.master_configured` — original line 333; missing docstring.
- [x] `BlockPlaceholder.draw_divider` — original line 338; missing docstring.
- [x] `BlockPlaceholder.edit` — original line 341; missing docstring.
- [x] `BlockPlaceholder.schedule_resize` — original line 345; missing docstring.
- [x] `BlockPlaceholder.fit_to_editor` — original line 349; missing docstring.
- [x] `BlockPlaceholder.destroy` — original line 362; missing docstring.

## [tyx/ui/components/fragments.py](../tyx/ui/components/fragments.py)

- [x] `FragmentSession.__init__` — original line 33; missing docstring.
- [x] `FragmentSession.__init__.scroll` — original line 56; missing docstring.
- [x] `FragmentSession.toggle_source` — original line 65; missing docstring.
- [x] `FragmentSession.root_path` — original line 69; missing docstring.
- [x] `FragmentSession.renderer` — original line 73; missing docstring.
- [x] `FragmentSession.changed` — original line 76; missing docstring.
- [x] `FragmentSession.queue_rendering` — original line 86; missing docstring.
- [x] `FragmentSession.document_break_group` — original line 89; missing docstring.
- [x] `FragmentSession.undo` — original line 92; missing docstring.
- [x] `FragmentSession.redo` — original line 95; missing docstring.
- [x] `FragmentSession.escape` — original line 98; missing docstring.
- [x] `FragmentSession.pick_reference` — original line 103; missing docstring.

## [tyx/ui/components/layout.py](../tyx/ui/components/layout.py)

- [x] `editor_content_width` — original line 9; missing docstring.
- [x] `track_component_position.configured` — original line 91; missing docstring.
- [x] `fit_display_equation.fit` — original line 140; missing docstring.
- [x] `fit_display_equation.schedule` — original line 146; missing docstring.
- [x] `fit_display_equation.destroy` — original line 152; missing docstring.

## [tyx/ui/controllers/appearance.py](../tyx/ui/controllers/appearance.py)

- [x] `AppearanceController.__init__` — original line 43; missing docstring.
- [x] `AppearanceController.close` — original line 48; missing docstring.
- [x] `AppearanceController.detect_themes` — original line 52; missing docstring.
- [x] `AppearanceController.prepare_theme` — original line 58; missing docstring.
- [x] `AppearanceController.toggle_toolbar` — original line 68; missing docstring.
- [x] `AppearanceController.configure_toolbar` — original line 75; missing docstring.
- [x] `AppearanceController.style_toolbar_buttons` — original line 86; missing docstring.
- [x] `AppearanceController.choose_editor_background` — original line 91; missing docstring.
- [x] `AppearanceController.configure_inline_commands` — original line 96; missing docstring.
- [x] `AppearanceController.set_inline_commands` — original line 99; missing docstring.
- [x] `AppearanceController.apply_editor_indentation.visit` — original line 115; missing docstring.
- [x] `AppearanceController.apply_editor_colors` — original line 156; missing docstring.
- [x] `AppearanceController.configure_editor_background` — original line 168; missing docstring.
- [x] `AppearanceController.queue_zoom` — original line 177; missing docstring.
- [x] `AppearanceController.set_zoom` — original line 184; missing docstring.
- [x] `AppearanceController.poll_zoom_images` — original line 211; missing docstring.
- [x] `AppearanceController.adjust_zoom_from_wheel` — original line 215; missing docstring.
- [x] `AppearanceController.toggle_spelling` — original line 227; missing docstring.
- [x] `AppearanceController.refresh_spelling` — original line 232; missing docstring.

## [tyx/ui/controllers/archive_members.py](../tyx/ui/controllers/archive_members.py)

- [x] `ArchiveMembers.__init__` — original line 21; missing docstring.

## [tyx/ui/controllers/archives.py](../tyx/ui/controllers/archives.py)

- [x] `ArchiveController.__init__` — original line 22; missing docstring.

## [tyx/ui/controllers/build.py](../tyx/ui/controllers/build.py)

- [x] `BuildController.__init__` — original line 29; missing docstring.
- [x] `BuildController.output` — original line 38; missing docstring.
- [x] `BuildController.output` — original line 42; missing docstring.
- [x] `BuildController.update_build_output` — original line 210; missing docstring.
- [x] `BuildController.poll` — original line 216; missing docstring.

## [tyx/ui/controllers/external_files.py](../tyx/ui/controllers/external_files.py)

- [x] `ExternalFiles.__init__` — original line 34; missing docstring.
- [x] `ExternalFiles.paths` — original line 39; missing docstring.
- [x] `ExternalFiles.check_now` — original line 55; missing docstring.
- [x] `ExternalFiles.read` — original line 59; missing docstring.
- [x] `ExternalFiles.poll` — original line 66; missing docstring.
- [x] `ExternalFiles.poll.deliver` — original line 76; missing docstring.
- [x] `ExternalFiles.close` — original line 110; missing docstring.

## [tyx/ui/controllers/file_drop.py](../tyx/ui/controllers/file_drop.py)

- [x] `FileDropController.__init__` — original line 22; missing docstring.
- [x] `FileDropController.defer.execute` — original line 96; missing docstring.

## [tyx/ui/controllers/files.py](../tyx/ui/controllers/files.py)

- [x] `FileController.__init__` — original line 37; missing docstring.
- [x] `FileController.start_watching` — original line 44; missing docstring.
- [x] `FileController.close` — original line 48; missing docstring.
- [x] `FileController.store_recent_files` — original line 65; missing docstring.
- [x] `FileController.remember_file` — original line 73; missing docstring.
- [x] `FileController.clear_recent_files` — original line 83; missing docstring.
- [x] `FileController.confirm_discard` — original line 86; missing docstring.
- [x] `FileController.confirm_document` — original line 89; missing docstring.
- [x] `FileController.open` — original line 96; missing docstring.
- [x] `FileController.import_lyx` — original line 102; NumPy returns.
- [x] `FileController.open_path` — original line 136; missing docstring.
- [x] `FileController.open_pdf` — original line 189; missing docstring.
- [x] `FileController.attach_document` — original line 199; missing docstring.
- [x] `FileController.open_markdown` — original line 255; missing docstring.
- [x] `FileController.set_external_change` — original line 264; missing docstring.
- [x] `FileController.external_file_changed` — original line 279; missing docstring.
- [x] `FileController.can_review_disk` — original line 295; missing docstring.
- [x] `FileController.apply_disk_version` — original line 305; missing docstring.
- [x] `FileController.review_disk` — original line 315; missing docstring.
- [x] `FileController.review_disk.ready` — original line 322; missing docstring.
- [x] `FileController.reload_disk` — original line 333; missing docstring.
- [x] `FileController.reload_disk.ready` — original line 336; missing docstring.
- [x] `FileController.reload_disk.ready.verified` — original line 344; missing docstring.
- [x] `FileController.recreate_disk` — original line 352; missing docstring.
- [x] `FileController.recreate_disk.ready` — original line 354; missing docstring.
- [x] `FileController.load_path` — original line 364; missing docstring.
- [x] `FileController.save_all` — original line 367; missing docstring.
- [x] `FileController.save_document` — original line 377; missing docstring.
- [x] `FileController.save` — original line 388; missing docstring.
- [x] `FileController.save_as` — original line 391; missing docstring.
- [x] `FileController.save_to` — original line 402; missing docstring.
- [x] `FileController.save_tab_to` — original line 405; missing docstring.

## [tyx/ui/controllers/layout.py](../tyx/ui/controllers/layout.py)

- [x] `MainWindowLayout.__init__` — original line 26; missing docstring.
- [x] `MainWindowLayout.setup_menu` — original line 31; missing docstring.
- [x] `MainWindowLayout.remember_inline_command_editor` — original line 120; missing docstring.
- [x] `MainWindowLayout.setup_widgets` — original line 189; missing docstring.

## [tyx/ui/controllers/references.py](../tyx/ui/controllers/references.py)

- [x] `ReferenceController.__init__` — original line 43; missing docstring.
- [x] `ReferenceController.close` — original line 51; missing docstring.
- [x] `ReferenceController.references_available` — original line 56; missing docstring.
- [x] `ReferenceController.guard_reference_event` — original line 59; missing docstring.
- [x] `ReferenceController.set_reference_controls` — original line 65; missing docstring.
- [x] `ReferenceController.begin_reference_loading` — original line 80; missing docstring.
- [x] `ReferenceController.update_reference_access` — original line 87; missing docstring.
- [x] `ReferenceController.finish_reference_loading` — original line 95; missing docstring.
- [x] `ReferenceController.shift_navigation.shift` — original line 130; missing docstring.
- [x] `ReferenceController.refresh_index` — original line 155; missing docstring.
- [x] `ReferenceController.navigate_location` — original line 188; missing docstring.
- [x] `ReferenceController.navigate_location.jump` — original line 196; missing docstring.
- [x] `ReferenceController.schedule_navigation` — original line 208; missing docstring.
- [x] `ReferenceController.schedule_navigation.run` — original line 209; missing docstring.
- [x] `ReferenceController.goto_selected` — original line 215; missing docstring.
- [x] `ReferenceController.ensure_label` — original line 218; missing docstring.
- [x] `ReferenceController.label_selected` — original line 237; missing docstring.
- [x] `ReferenceController.pick_reference` — original line 269; missing docstring.
- [x] `ReferenceController.pick_reference.choose` — original line 298; missing docstring.
- [x] `ReferenceController.navigation_panels` — original line 325; missing docstring.

## [tyx/ui/controllers/workspace.py](../tyx/ui/controllers/workspace.py)

- [x] `WorkspaceController.__init__` — original line 35; missing docstring.
- [x] `WorkspaceController.document_changed` — original line 44; missing docstring.
- [x] `WorkspaceController.schedule_code_previews.refresh_code_previews` — original line 65; missing docstring.
- [x] `WorkspaceController.update_tab_titles` — original line 111; missing docstring.
- [x] `WorkspaceController.active_session` — original line 125; missing docstring.
- [x] `WorkspaceController.activate_tab` — original line 137; missing docstring.
- [x] `WorkspaceController.select_tab` — original line 175; missing docstring.
- [x] `WorkspaceController.click_tab_close` — original line 183; missing docstring.
- [x] `WorkspaceController.tab_press` — original line 198; missing docstring.
- [x] `WorkspaceController.tab_motion` — original line 206; missing docstring.
- [x] `WorkspaceController.tab_release` — original line 218; missing docstring.
- [x] `WorkspaceController.middle_close_tab` — original line 221; missing docstring.
- [x] `WorkspaceController.new` — original line 226; missing docstring.
- [x] `WorkspaceController.close_tab` — original line 233; missing docstring.

## [tyx/ui/dialogs/about.py](../tyx/ui/dialogs/about.py)

- [x] `AboutDialog.__init__` — original line 34; missing docstring.
- [x] `AboutDialog.accept` — original line 56; missing docstring.

## [tyx/ui/dialogs/build_profiles.py](../tyx/ui/dialogs/build_profiles.py)

- [x] `BuildProfiles.__init__` — original line 32; missing docstring.

## [tyx/ui/dialogs/color_example.py](../tyx/ui/dialogs/color_example.py)

- [x] `ColorExample.__init__` — original line 26; missing docstring.
- [x] `ColorExample.add` — original line 94; missing docstring.
- [x] `ColorExample.shown` — original line 129; missing docstring.
- [x] `ColorExample.poll` — original line 132; missing docstring.
- [x] `ColorExample.resize` — original line 147; missing docstring.
- [x] `ColorExample.scrolled` — original line 153; missing docstring.
- [x] `ColorExample.draw_gutter` — original line 156; missing docstring.
- [x] `ColorExample.destroy` — original line 164; missing docstring.

## [tyx/ui/dialogs/comparison.py](../tyx/ui/dialogs/comparison.py)

- [x] `LineComparison.__init__` — original line 28; missing docstring.
- [x] `LinkedComparison.__init__` — original line 92; missing docstring.
- [x] `LinkedComparison.set_sources` — original line 103; missing docstring.
- [x] `LinkedComparison.scrolled` — original line 119; missing docstring.
- [x] `LinkedComparison.schedule` — original line 128; missing docstring.
- [x] `LinkedComparison.update` — original line 133; missing docstring.
- [x] `LinkedComparison.paint_gaps` — original line 161; missing docstring.
- [x] `LinkedComparison.close` — original line 183; missing docstring.

## [tyx/ui/dialogs/configuration_files.py](../tyx/ui/dialogs/configuration_files.py)

- [x] `ConfigurationFiles.__init__` — original line 12; missing docstring.
- [x] `ConfigurationFiles.refresh` — original line 37; missing docstring.
- [x] `ConfigurationFiles.show` — original line 47; missing docstring.

## [tyx/ui/dialogs/external.py](../tyx/ui/dialogs/external.py)

- [x] `ExternalReview.__init__` — original line 24; missing docstring.
- [x] `ExternalReview.source_box` — original line 48; missing docstring.
- [x] `ExternalReview.replace` — original line 67; missing docstring.
- [x] `ExternalReview.present` — original line 71; missing docstring.
- [x] `ExternalReview.set_busy` — original line 80; missing docstring.
- [x] `ExternalReview.refresh_disk` — original line 85; missing docstring.
- [x] `ExternalReview.refresh_disk.ready` — original line 88; missing docstring.
- [x] `ExternalReview.destroy` — original line 99; missing docstring.
- [x] `ExternalReview.accept` — original line 104; missing docstring.
- [x] `ExternalReview.accept.ready` — original line 110; missing docstring.

## [tyx/ui/dialogs/files.py](../tyx/ui/dialogs/files.py)

- [x] `format_modified` — original line 49; missing docstring.
- [x] `format_size` — original line 94; missing docstring.
- [x] `FileDialog.__init__` — original line 133; missing docstring.
- [x] `FileDialog.make_icons` — original line 180; missing docstring.
- [x] `FileDialog.navigation_image` — original line 197; missing docstring.
- [x] `FileDialog.setup_widgets` — original line 200; missing docstring.
- [x] `FileDialog.refresh_places` — original line 280; missing docstring.
- [x] `FileDialog.poll_places` — original line 286; missing docstring.
- [x] `FileDialog.populate_places` — original line 295; missing docstring.
- [x] `FileDialog.patterns` — original line 316; missing docstring.
- [x] `FileDialog.navigate` — original line 320; missing docstring.
- [x] `FileDialog.poll` — original line 335; missing docstring.
- [x] `FileDialog.populate` — original line 362; missing docstring.
- [x] `FileDialog.populate.key` — original line 366; missing docstring.
- [x] `FileDialog.sort` — original line 380; missing docstring.
- [x] `FileDialog.selected` — original line 385; missing docstring.
- [x] `FileDialog.select_file` — original line 389; missing docstring.
- [x] `FileDialog.activate` — original line 394; missing docstring.
- [x] `FileDialog.choose_place` — original line 405; missing docstring.
- [x] `FileDialog.enter_path` — original line 411; missing docstring.
- [x] `FileDialog.focus_path` — original line 414; missing docstring.
- [x] `FileDialog.back` — original line 419; missing docstring.
- [x] `FileDialog.forward` — original line 424; missing docstring.
- [x] `FileDialog.up` — original line 429; missing docstring.
- [x] `FileDialog.refresh` — original line 434; missing docstring.
- [x] `FileDialog.new_folder` — original line 440; missing docstring.
- [x] `FileDialog.accept` — original line 455; missing docstring.
- [x] `FileDialog.accept_path` — original line 460; missing docstring.
- [x] `FileDialog.cancel` — original line 508; missing docstring.
- [x] `FileDialog.show` — original line 513; missing docstring.
- [x] `FileDialog.destroy` — original line 536; missing docstring.
- [x] `askopenfilename` — original line 549; missing docstring.
- [x] `asksaveasfilename` — original line 553; missing docstring.
- [x] `askdirectory` — original line 557; missing docstring.

## [tyx/ui/dialogs/help.py](../tyx/ui/dialogs/help.py)

- [x] `HelpBook.__init__` — original line 40; missing docstring.
- [x] `HelpBook.resolve` — original line 43; missing docstring.
- [x] `HelpBook.read` — original line 54; missing docstring.
- [x] `MarkdownWindow.__init__` — original line 103; missing docstring.
- [x] `MarkdownWindow.add_navigation` — original line 156; missing docstring.
- [x] `MarkdownWindow.select_section` — original line 175; missing docstring.
- [x] `MarkdownWindow.open_page` — original line 184; missing docstring.
- [x] `MarkdownWindow.back` — original line 217; missing docstring.
- [x] `MarkdownWindow.forward` — original line 220; missing docstring.
- [x] `MarkdownWindow.move_history` — original line 223; missing docstring.
- [x] `MarkdownWindow.follow` — original line 236; missing docstring.
- [x] `MarkdownWindow.render` — original line 247; missing docstring.
- [x] `MarkdownWindow.destroy` — original line 252; missing docstring.

## [tyx/ui/dialogs/install.py](../tyx/ui/dialogs/install.py)

- [x] `report_table` — original line 19; missing docstring.
- [x] `InstallDialog.__init__` — original line 35; missing docstring.
- [x] `InstallDialog.open_start_menu_folder` — original line 73; missing docstring.
- [x] `InstallDialog.choose_python` — original line 78; missing docstring.
- [x] `InstallDialog.schedule_scan` — original line 84; missing docstring.
- [x] `InstallDialog.scan` — original line 90; missing docstring.
- [x] `InstallDialog.install` — original line 104; missing docstring.
- [x] `InstallDialog.accept` — original line 116; missing docstring.
- [x] `InstallDialog.poll` — original line 121; missing docstring.
- [x] `InstallDialog.cancel` — original line 166; missing docstring.
- [x] `InstallDialog.destroy` — original line 169; missing docstring.

## [tyx/ui/dialogs/merge_choices.py](../tyx/ui/dialogs/merge_choices.py)

- [x] `MergeChoices.__init__` — original line 17; missing docstring.
- [x] `MergeChoices.present` — original line 33; missing docstring.
- [x] `MergeChoices.present.lines` — original line 46; missing docstring.
- [x] `MergeChoices.bounds` — original line 57; missing docstring.
- [x] `MergeChoices.choose_selected` — original line 60; missing docstring.
- [x] `MergeChoices.choose` — original line 64; missing docstring.
- [x] `MergeChoices.reveal` — original line 85; missing docstring.
- [x] `MergeChoices.modified` — original line 92; missing docstring.
- [x] `MergeChoices.update_status` — original line 98; missing docstring.
- [x] `MergeChoices.set_busy` — original line 106; missing docstring.
- [x] `MergeChoices.close` — original line 109; missing docstring.

## [tyx/ui/dialogs/preferences.py](../tyx/ui/dialogs/preferences.py)

- [x] `PreferencesDialog.__init__` — original line 29; missing docstring.
- [x] `PreferencesDialog.page_changed` — original line 187; missing docstring.
- [x] `PreferencesDialog.scan_fonts` — original line 193; missing docstring.
- [x] `PreferencesDialog.set_shortcut` — original line 231; missing docstring.
- [x] `PreferencesDialog.reset_shortcuts` — original line 239; missing docstring.
- [x] `PreferencesDialog._fit_interface` — original line 253; missing docstring.
- [x] `PreferencesDialog.default_fonts` — original line 283; missing docstring.
- [x] `PreferencesDialog.select_color` — original line 289; missing docstring.
- [x] `PreferencesDialog.preview_colors` — original line 295; missing docstring.
- [x] `PreferencesDialog.default_color` — original line 308; missing docstring.
- [x] `PreferencesDialog.default_colors` — original line 312; missing docstring.
- [x] `PreferencesDialog.choose_color` — original line 315; missing docstring.
- [x] `PreferencesDialog.choose_directory` — original line 323; missing docstring.
- [x] `PreferencesDialog.apply` — original line 332; missing docstring.
- [x] `PreferencesDialog.destroy` — original line 410; missing docstring.

## [tyx/ui/dialogs/prompts.py](../tyx/ui/dialogs/prompts.py)

- [x] `ModalDialog.__init__` — original line 18; missing docstring.
- [x] `ModalDialog.show` — original line 31; missing docstring.
- [x] `ModalDialog.finish` — original line 41; missing docstring.
- [x] `ModalDialog.cancel` — original line 44; missing docstring.
- [x] `ModalDialog.destroy` — original line 46; missing docstring.
- [x] `MessageDialog.__init__` — original line 56; missing docstring.
- [x] `MessageDialog.accept` — original line 67; missing docstring.
- [x] `MessageDialog.choose` — original line 72; missing docstring.
- [x] `StringDialog.__init__` — original line 78; missing docstring.
- [x] `StringDialog.accept` — original line 88; missing docstring.
- [x] `ColorDialog.__init__` — original line 92; missing docstring.
- [x] `ColorDialog.rgb` — original line 129; missing docstring.
- [x] `ColorDialog.preview` — original line 133; missing docstring.
- [x] `ColorDialog.update_sample` — original line 147; missing docstring.
- [x] `ColorDialog.sliders` — original line 153; missing docstring.
- [x] `ColorDialog.accept` — original line 163; missing docstring.
- [x] `ColorDialog.destroy` — original line 169; missing docstring.
- [x] `parent_or_default` — original line 174; missing docstring.
- [x] `message` — original line 178; missing docstring.
- [x] `message_dialog` — original line 185; missing docstring.
- [x] `askyesno` — original line 190; missing docstring.
- [x] `askyesnocancel` — original line 194; missing docstring.
- [x] `askstring` — original line 199; missing docstring.
- [x] `askcolor` — original line 205; missing docstring.

## [tyx/ui/dialogs/readability.py](../tyx/ui/dialogs/readability.py)

- [x] `ReadingLevelDialog.__init__` — original line 28; missing docstring.

## [tyx/ui/dialogs/settings_categories.py](../tyx/ui/dialogs/settings_categories.py)

- [x] `SettingsCategories.__init__` — original line 13; missing docstring.
- [x] `SettingsCategories.toggle_all` — original line 33; missing docstring.
- [x] `SettingsCategories.changed` — original line 37; missing docstring.
- [x] `SettingsCategories.accept` — original line 42; missing docstring.
- [x] `SettingsCategories.destroy` — original line 47; missing docstring.
- [x] `choose_categories` — original line 51; missing docstring.

## [tyx/ui/dialogs/settings_transfer.py](../tyx/ui/dialogs/settings_transfer.py)

- [x] `SettingsTransfer.__init__` — original line 19; missing docstring.
- [x] `SettingsTransfer.reset_settings` — original line 31; missing docstring.
- [x] `SettingsTransfer.choose` — original line 45; missing docstring.
- [x] `SettingsTransfer.export_colors` — original line 56; missing docstring.
- [x] `SettingsTransfer.import_colors` — original line 63; missing docstring.
- [x] `SettingsTransfer.set_colors` — original line 71; missing docstring.
- [x] `SettingsTransfer.export_settings` — original line 78; missing docstring.
- [x] `SettingsTransfer.import_settings` — original line 87; missing docstring.
- [x] `SettingsTransfer.stage` — original line 99; missing docstring.
- [x] `SettingsTransfer.activate_workspace` — original line 127; missing docstring.

## [tyx/ui/dialogs/statistics.py](../tyx/ui/dialogs/statistics.py)

- [x] `StatisticsDialog.__init__` — original line 16; missing docstring.
- [x] `StatisticsDialog.accept` — original line 45; missing docstring.

## [tyx/ui/editor/autosize.py](../tyx/ui/editor/autosize.py)

- [x] `AutoFitText.__init__` — original line 50; missing docstring.

## [tyx/ui/editor/colors.py](../tyx/ui/editor/colors.py)

- [x] `palette` — original line 18; missing docstring.
- [x] `text_options` — original line 22; missing docstring.
- [x] `recolor_widget` — original line 106; missing docstring.

## [tyx/ui/editor/completion.py](../tyx/ui/editor/completion.py)

- [x] `matching_symbols` — original line 51; missing docstring.
- [x] `LatexCompletion.__init__` — original line 64; missing docstring.
- [x] `LatexCompletion.current_command` — original line 79; missing docstring.
- [x] `LatexCompletion.keyrelease` — original line 87; missing docstring.
- [x] `LatexCompletion.keypress` — original line 92; missing docstring.
- [x] `LatexCompletion.candidates` — original line 107; missing docstring.
- [x] `LatexCompletion.headings` — original line 108; missing docstring.
- [x] `LatexCompletion.row_values` — original line 109; missing docstring.
- [x] `LatexCompletion.replacement` — original line 111; missing docstring.
- [x] `LatexCompletion.update` — original line 113; missing docstring.
- [x] `LatexCompletion.click` — original line 161; missing docstring.
- [x] `LatexCompletion.accept` — original line 168; missing docstring.
- [x] `LatexCompletion.hide` — original line 186; missing docstring.
- [x] `LatexCompletion.destroy` — original line 194; missing docstring.
- [x] `LabelCompletion.__init__` — original line 213; missing docstring.
- [x] `LabelCompletion.current_command` — original line 217; missing docstring.
- [x] `LabelCompletion.candidates` — original line 242; missing docstring.
- [x] `LabelCompletion.headings` — original line 262; missing docstring.
- [x] `LabelCompletion.row_values` — original line 263; missing docstring.
- [x] `LabelCompletion.replacement` — original line 264; missing docstring.
- [x] `LabelCompletion.accept` — original line 268; missing docstring.

## [tyx/ui/editor/contracts.py](../tyx/ui/editor/contracts.py)

- [x] `DraftPeer.draft` — original line 23; missing docstring.
- [x] `DraftGroup.views` — original line 29; missing docstring.
- [x] `EditorView.fonts` — original line 35; missing docstring.
- [x] `EditorView.root_path` — original line 38; missing docstring.
- [x] `EditorView.project_root` — original line 41; missing docstring.
- [x] `EditorView.owner_doc` — original line 44; missing docstring.
- [x] `ReadFlag.get` — original line 48; missing docstring.
- [x] `ReadFlag.set` — original line 49; missing docstring.
- [x] `EditorContext.root_path` — original line 64; missing docstring.
- [x] `EditorContext.changed` — original line 66; missing docstring.
- [x] `EditorContext.queue_rendering` — original line 67; missing docstring.
- [x] `EditorContext.document_break_group` — original line 68; missing docstring.
- [x] `EditorContext.invalidate_layout` — original line 69; missing docstring.
- [x] `EditorContext.layout_pending` — original line 70; missing docstring.
- [x] `EditorContext.refresh_gutter_font` — original line 71; missing docstring.
- [x] `EditorContext.preview_sources` — original line 72; missing docstring.
- [x] `EditorContext.other_view_draft` — original line 73; missing docstring.
- [x] `EditorContext.make_component` — original line 74; missing docstring.
- [x] `EditorContext.prepare_component` — original line 75; missing docstring.
- [x] `EditorContext.open_component` — original line 76; missing docstring.
- [x] `EditorContext.open_equation` — original line 77; missing docstring.
- [x] `EditorContext.cancel_equation` — original line 78; missing docstring.
- [x] `EditorContext.sessions` — original line 79; missing docstring.
- [x] `EditorContext.render_sessions` — original line 80; missing docstring.
- [x] `EditorContext.focus_widget` — original line 81; missing docstring.
- [x] `EditorContext.undo_local` — original line 82; missing docstring.
- [x] `EditorContext.insert_blank_figure` — original line 83; missing docstring.
- [x] `EditorContext.navigate_source` — original line 84; missing docstring.
- [x] `EditorContext.equation_request` — original line 85; missing docstring.
- [x] `EditorContext.make_equation` — original line 86; missing docstring.
- [x] `EditorContext.finish_draft` — original line 87; missing docstring.
- [x] `EditorContext.toggle_source` — original line 88; missing docstring.
- [x] `EditorContext.insert_text` — original line 89; missing docstring.
- [x] `EditorContext.insert_equation` — original line 90; missing docstring.

## [tyx/ui/editor/editing.py](../tyx/ui/editor/editing.py)

- [x] `EditorController.__init__` — original line 26; missing docstring.
- [x] `EditorController.other_view_draft` — original line 29; missing docstring.
- [x] `EditorController.make_component` — original line 33; missing docstring.
- [x] `EditorController.prepare_component` — original line 46; missing docstring.
- [x] `EditorController.open_component` — original line 53; missing docstring.
- [x] `EditorController.open_equation` — original line 68; missing docstring.
- [x] `EditorController.cancel_equation` — original line 71; missing docstring.
- [x] `EditorController.sessions` — original line 80; missing docstring.
- [x] `EditorController.focus_widget` — original line 104; missing docstring.
- [x] `EditorController.undo_local` — original line 107; missing docstring.
- [x] `EditorController.insert_blank_figure` — original line 126; missing docstring.
- [x] `EditorController.equation_request` — original line 179; missing docstring.
- [x] `EditorController.make_equation` — original line 185; missing docstring.
- [x] `EditorController.finish_draft` — original line 209; missing docstring.
- [x] `EditorController.toggle_source` — original line 221; missing docstring.
- [x] `EditorController.insert_text` — original line 235; missing docstring.
- [x] `EditorController.insert_equation` — original line 246; missing docstring.
- [x] `EditorHost.preview_sources` — original line 267; missing docstring.
- [x] `EditorHost.refresh_gutter_font` — original line 270; missing docstring.
- [x] `EditorHost.layout_pending` — original line 273; missing docstring.
- [x] `EditorHost.invalidate_layout` — original line 276; missing docstring.
- [x] `EditorHost.other_view_draft` — original line 279; missing docstring.
- [x] `EditorHost.make_component` — original line 282; missing docstring.
- [x] `EditorHost.prepare_component` — original line 285; missing docstring.
- [x] `EditorHost.open_component` — original line 288; missing docstring.
- [x] `EditorHost.open_equation` — original line 291; missing docstring.
- [x] `EditorHost.cancel_equation` — original line 294; missing docstring.
- [x] `EditorHost.sessions` — original line 297; missing docstring.
- [x] `EditorHost.render_sessions` — original line 300; missing docstring.
- [x] `EditorHost.focus_widget` — original line 303; missing docstring.
- [x] `EditorHost.undo_local` — original line 306; missing docstring.
- [x] `EditorHost.insert_blank_figure` — original line 309; missing docstring.
- [x] `EditorHost.navigate_source` — original line 312; missing docstring.
- [x] `EditorHost.equation_request` — original line 315; missing docstring.
- [x] `EditorHost.make_equation` — original line 318; missing docstring.
- [x] `EditorHost.finish_draft` — original line 321; missing docstring.
- [x] `EditorHost.toggle_source` — original line 324; missing docstring.
- [x] `EditorHost.insert_text` — original line 327; missing docstring.
- [x] `EditorHost.insert_equation` — original line 330; missing docstring.

## [tyx/ui/editor/fonts.py](../tyx/ui/editor/fonts.py)

- [x] `resolve_family` — original line 37; missing docstring.
- [x] `font_spec` — original line 45; missing docstring.
- [x] `monospaced` — original line 52; missing docstring.

## [tyx/ui/editor/formatting.py](../tyx/ui/editor/formatting.py)

- [x] `DocumentFormatting.__init__` — original line 23; missing docstring.

## [tyx/ui/editor/gutter.py](../tyx/ui/editor/gutter.py)

- [x] `LineNumbers.__init__` — original line 53; missing docstring.
- [x] `LineNumbers.schedule` — original line 66; missing docstring.
- [x] `LineNumbers.redraw` — original line 70; missing docstring.
- [x] `LineNumbers.destroy` — original line 109; missing docstring.

## [tyx/ui/editor/highlighting.py](../tyx/ui/editor/highlighting.py)

- [x] `highlight_commands.position` — original line 78; missing docstring.

## [tyx/ui/editor/indentation.py](../tyx/ui/editor/indentation.py)

- [x] `indented_edits` — original line 16; missing docstring.
- [x] `indent_widget` — original line 35; missing docstring.

## [tyx/ui/editor/menu.py](../tyx/ui/editor/menu.py)

- [x] `EditorMenu.__init__` — original line 24; missing docstring.
- [x] `EditorMenu.projected` — original line 38; missing docstring.
- [x] `EditorMenu.run` — original line 41; missing docstring.
- [x] `EditorMenu.keyboard_popup` — original line 51; missing docstring.
- [x] `EditorMenu.popup` — original line 58; missing docstring.
- [x] `EditorMenu.popup.add` — original line 74; missing docstring.
- [x] `EditorMenu.context_actions` — original line 120; missing docstring.
- [x] `EditorMenu.context_actions.copy_reference` — original line 135; missing docstring.
- [x] `EditorMenu.context_actions.edit` — original line 159; missing docstring.
- [x] `EditorMenu.context_actions.copy_source` — original line 164; missing docstring.
- [x] `EditorMenu.context_actions.copy_figure_reference` — original line 173; missing docstring.
- [x] `EditorMenu.destroyed` — original line 180; missing docstring.
- [x] `EditorMenu.projection_changed` — original line 183; missing docstring.
- [x] `EditorMenu.close` — original line 186; missing docstring.

## [tyx/ui/editor/navigation.py](../tyx/ui/editor/navigation.py)

- [x] `move_text_word.index` — original line 24; missing docstring.

## [tyx/ui/editor/painting.py](../tyx/ui/editor/painting.py)

- [x] `intersect` — original line 14; missing docstring.
- [x] `bounds` — original line 19; missing docstring.
- [x] `ViewportPaint.__init__` — original line 75; missing docstring.
- [x] `ViewportPaint.request` — original line 79; missing docstring.
- [x] `ViewportPaint.paint` — original line 91; missing docstring.
- [x] `ViewportPaint.paint_children` — original line 99; missing docstring.
- [x] `ViewportPaint.close` — original line 108; missing docstring.

## [tyx/ui/editor/scrolling.py](../tyx/ui/editor/scrolling.py)

- [x] `scroll_targets` — original line 39; missing docstring.

## [tyx/ui/editor/selection_editing.py](../tyx/ui/editor/selection_editing.py)

- [x] `_editable` — original line 10; missing docstring.

## [tyx/ui/editor/selection_status.py](../tyx/ui/editor/selection_status.py)

- [x] `SelectionStatus.__init__` — original line 16; missing docstring.
- [x] `SelectionStatus.schedule` — original line 25; missing docstring.
- [x] `SelectionStatus.reset` — original line 35; missing docstring.
- [x] `SelectionStatus.destroyed` — original line 39; missing docstring.
- [x] `SelectionStatus.update` — original line 43; missing docstring.
- [x] `SelectionStatus.close` — original line 72; missing docstring.

## [tyx/ui/editor/spell_overlay.py](../tyx/ui/editor/spell_overlay.py)

- [x] `SpellOverlay.__init__` — original line 44; missing docstring.
- [x] `SpellOverlay.canvases` — original line 67; missing docstring.
- [x] `SpellOverlay.mistakes` — original line 71; missing docstring.
- [x] `SpellOverlay.enabled` — original line 74; missing docstring.
- [x] `SpellOverlay.stop_request` — original line 77; missing docstring.
- [x] `SpellOverlay.restore_source_anchors` — original line 111; missing docstring.
- [x] `SpellOverlay.restore_source_anchors.first` — original line 113; missing docstring.
- [x] `SpellOverlay.restore_source_anchors.last` — original line 114; missing docstring.
- [x] `SpellOverlay.poll` — original line 189; missing docstring.
- [x] `SpellOverlay.current_item` — original line 244; missing docstring.
- [x] `SpellOverlay.schedule_paint` — original line 264; missing docstring.
- [x] `SpellOverlay.paint` — original line 268; missing docstring.
- [x] `SpellOverlay.forward_click` — original line 332; missing docstring.
- [x] `SpellOverlay.popup_record` — original line 340; missing docstring.
- [x] `SpellOverlay.popup` — original line 346; missing docstring.
- [x] `SpellOverlay.item_at` — original line 349; missing docstring.
- [x] `SpellOverlay.correct` — original line 361; missing docstring.
- [x] `SpellOverlay.ignore` — original line 373; missing docstring.
- [x] `SpellOverlay.add` — original line 378; missing docstring.
- [x] `SpellOverlay.add.finish` — original line 381; missing docstring.
- [x] `SpellOverlay.clear` — original line 393; missing docstring.
- [x] `SpellOverlay.close` — original line 406; missing docstring.

## [tyx/ui/editor/tabulation.py](../tyx/ui/editor/tabulation.py)

- [x] `tab_width` — original line 15; missing docstring.
- [x] `tab_options` — original line 44; missing docstring.
- [x] `apply_tabs` — original line 49; missing docstring.

## [tyx/ui/editor/text.py](../tyx/ui/editor/text.py)

- [x] `WritingText.__init__` — original line 100; missing docstring.
- [x] `WritingText.projection_ready` — original line 160; missing docstring.
- [x] `WritingText.delete_key` — original line 178; missing docstring.
- [x] `WritingText.move_key` — original line 189; missing docstring.
- [x] `WritingText._native_call` — original line 210; missing docstring.
- [x] `WritingText.raw` — original line 214; missing docstring.
- [x] `WritingText.raw_indices` — original line 217; missing docstring.
- [x] `WritingText.raw_line` — original line 220; missing docstring.
- [x] `WritingText.component_views` — original line 226; missing docstring.
- [x] `WritingText.preview_sources` — original line 229; missing docstring.
- [x] `WritingText.destroy` — original line 233; missing docstring.
- [x] `WritingText._refresh_segment_lookup` — original line 251; missing docstring.
- [x] `WritingText.source_offset` — original line 264; missing docstring.
- [x] `WritingText.widget_index` — original line 276; missing docstring.
- [x] `WritingText.selection` — original line 291; missing docstring.
- [x] `WritingText._proxy` — original line 309; missing docstring.
- [x] `WritingText._project_prose.widget_position` — original line 424; missing docstring.
- [x] `WritingText._token_offsets` — original line 666; missing docstring.
- [x] `WritingText._insert_tokens` — original line 673; missing docstring.
- [x] `WritingText._map_segments` — original line 690; missing docstring.
- [x] `WritingText.select_all` — original line 708; missing docstring.
- [x] `WritingText.copy` — original line 712; missing docstring.
- [x] `WritingText.cut` — original line 719; missing docstring.
- [x] `WritingText.paste` — original line 727; missing docstring.
- [x] `WritingText.edit_at_cursor` — original line 740; missing docstring.

## [tyx/ui/icons.py](../tyx/ui/icons.py)

- [x] `action_for` — original line 14; missing docstring.
- [x] `button_image` — original line 32; missing docstring.
- [x] `button_image.clear` — original line 36; missing docstring.
- [x] `IconButton.__init__` — original line 106; missing docstring.
- [x] `IconButton.destroy` — original line 116; missing docstring.

## [tyx/ui/markdown/basic.py](../tyx/ui/markdown/basic.py)

- [x] `sections` — original line 40; missing docstring.
- [x] `MarkdownRenderer.__init__` — original line 56; missing docstring.
- [x] `MarkdownRenderer.inline` — original line 71; missing docstring.
- [x] `MarkdownRenderer.render` — original line 88; missing docstring.

## [tyx/ui/markdown/editor.py](../tyx/ui/markdown/editor.py)

- [x] `MarkdownText.project` — original line 19; missing docstring.
- [x] `MarkdownText.style_source` — original line 48; missing docstring.
- [x] `MarkdownText.decorate_lists` — original line 84; missing docstring.
- [x] `MarkdownText.destroy` — original line 87; missing docstring.
- [x] `MarkdownText.show_image_previews.load` — original line 134; missing docstring.

## [tyx/ui/markdown/view.py](../tyx/ui/markdown/view.py)

- [x] `MarkdownView.insert_heading` — original line 13; missing docstring.
- [x] `MarkdownView.insert_table` — original line 16; missing docstring.

## [tyx/ui/menus.py](../tyx/ui/menus.py)

- [x] `appearance` — original line 44; missing docstring.
- [x] `menu_font` — original line 61; missing docstring.
- [x] `session` — original line 65; missing docstring.
- [x] `Menu.__init__` — original line 82; missing docstring.
- [x] `Menu.index` — original line 87; missing docstring.
- [x] `Menu.type` — original line 97; missing docstring.
- [x] `Menu.entrycget` — original line 98; missing docstring.
- [x] `Menu.entryconfigure` — original line 102; missing docstring.
- [x] `Menu.add` — original line 110; missing docstring.
- [x] `Menu.delete` — original line 143; missing docstring.
- [x] `Menu.add_command` — original line 151; missing docstring.
- [x] `Menu.add_cascade` — original line 152; missing docstring.
- [x] `Menu.add_checkbutton` — original line 153; missing docstring.
- [x] `Menu.add_radiobutton` — original line 154; missing docstring.
- [x] `Menu.add_separator` — original line 155; missing docstring.
- [x] `Menu.watch` — original line 157; missing docstring.
- [x] `Menu.batch_update` — original line 166; missing docstring.
- [x] `Menu.changed` — original line 174; missing docstring.
- [x] `Menu.invoke` — original line 179; missing docstring.
- [x] `Menu.surface` — original line 190; missing docstring.
- [x] `Menu.tk_popup` — original line 191; missing docstring.
- [x] `Menu.unpost` — original line 196; missing docstring.
- [x] `Menu.grab_release` — original line 197; missing docstring.
- [x] `Menu.winfo_ismapped` — original line 198; missing docstring.
- [x] `Menu.winfo_rootx` — original line 199; missing docstring.
- [x] `Menu.winfo_rooty` — original line 200; missing docstring.
- [x] `Menu.winfo_width` — original line 201; missing docstring.
- [x] `Menu.winfo_height` — original line 202; missing docstring.
- [x] `Menu.yposition` — original line 203; missing docstring.
- [x] `Menu.event_generate` — original line 204; missing docstring.
- [x] `Menu.destroy` — original line 208; missing docstring.
- [x] `Popup.__init__` — original line 219; missing docstring.
- [x] `Popup.render` — original line 236; missing docstring.
- [x] `Popup.measure` — original line 283; missing docstring.
- [x] `Popup.elide` — original line 293; missing docstring.
- [x] `Popup.description` — original line 302; missing docstring.
- [x] `Popup.show` — original line 313; missing docstring.
- [x] `Popup.hide` — original line 320; missing docstring.
- [x] `Popup.row_at` — original line 323; missing docstring.
- [x] `Popup.activate` — original line 328; missing docstring.
- [x] `Popup.scroll` — original line 348; missing docstring.
- [x] `Popup.destroy` — original line 350; missing docstring.
- [x] `MenuSession.__init__` — original line 356; missing docstring.
- [x] `MenuSession.window` — original line 362; missing docstring.
- [x] `MenuSession.open` — original line 366; missing docstring.
- [x] `MenuSession.hide_after` — original line 384; missing docstring.
- [x] `MenuSession.close` — original line 388; missing docstring.
- [x] `MenuSession.cancel_hover` — original line 409; missing docstring.
- [x] `MenuSession.hit` — original line 413; missing docstring.
- [x] `MenuSession.motion` — original line 419; missing docstring.
- [x] `MenuSession.cascade` — original line 439; missing docstring.
- [x] `MenuSession.press` — original line 458; missing docstring.
- [x] `MenuSession.release` — original line 470; missing docstring.
- [x] `MenuSession.perform` — original line 481; missing docstring.
- [x] `MenuSession.key` — original line 486; missing docstring.
- [x] `MenuSession.focus_out` — original line 527; missing docstring.
- [x] `MenuSession.check_focus` — original line 531; missing docstring.
- [x] `MenuSession.refresh` — original line 535; missing docstring.
- [x] `MenuSession.theme_changed` — original line 543; missing docstring.
- [x] `MenuSession.repaint` — original line 546; missing docstring.
- [x] `MenuSession.forget` — original line 556; missing docstring.
- [x] `MenuSession.destroy` — original line 561; missing docstring.
- [x] `MenuBar.__init__` — original line 571; missing docstring.
- [x] `MenuBar.changed` — original line 581; missing docstring.
- [x] `MenuBar.add_cascade` — original line 588; missing docstring.
- [x] `MenuBar.render` — original line 597; missing docstring.
- [x] `MenuBar.activate` — original line 611; missing docstring.
- [x] `MenuBar.at_root` — original line 621; missing docstring.
- [x] `MenuBar.popup_position` — original line 626; missing docstring.
- [x] `MenuBar.open` — original line 630; missing docstring.
- [x] `MenuBar.motion_bar` — original line 638; missing docstring.
- [x] `MenuBar.leave_bar` — original line 644; missing docstring.
- [x] `MenuBar.click_bar` — original line 647; missing docstring.
- [x] `MenuBar.winfo_ismapped` — original line 652; missing docstring.
- [x] `MenuBar.focus_first` — original line 654; missing docstring.
- [x] `MenuBar.key_bar` — original line 658; missing docstring.
- [x] `MenuBar.destroy` — original line 660; missing docstring.
- [x] `MenuButton.__init__` — original line 679; missing docstring.
- [x] `MenuButton.open` — original line 683; missing docstring.

## [tyx/ui/panels/archive.py](../tyx/ui/panels/archive.py)

- [x] `ArchivePanel.__init__` — original line 28; missing docstring.
- [x] `ArchivePanel.add_buttons` — original line 58; missing docstring.
- [x] `ArchivePanel.wrap_description` — original line 65; missing docstring.

## [tyx/ui/panels/archive_drag.py](../tyx/ui/panels/archive_drag.py)

- [x] `ArchiveDrag.__init__` — original line 21; missing docstring.

## [tyx/ui/panels/docking.py](../tyx/ui/panels/docking.py)

- [x] `EdgeButton.__init__` — original line 27; missing docstring.
- [x] `EdgeButton.activate` — original line 44; missing docstring.
- [x] `EdgeButton.highlight` — original line 48; missing docstring.
- [x] `EdgeButton.draw` — original line 51; missing docstring.
- [x] `EdgeButton.fit_interface` — original line 77; missing docstring.
- [x] `DockHost.__init__` — original line 84; missing docstring.
- [x] `DockHost.start_resize` — original line 110; missing docstring.
- [x] `DockHost.resize` — original line 114; missing docstring.
- [x] `DockHost.queue_save` — original line 125; missing docstring.
- [x] `DockHost.finish_save` — original line 130; missing docstring.
- [x] `DockHost.snapshot` — original line 134; missing docstring.
- [x] `DockHost.destroy` — original line 141; missing docstring.
- [x] `DockHost.nearest_edge` — original line 145; missing docstring.
- [x] `DockHost.refresh_edges` — original line 153; missing docstring.
- [x] `DockPanel.__init__` — original line 171; missing docstring.
- [x] `DockPanel.refresh_title_font` — original line 204; missing docstring.
- [x] `DockPanel.dock` — original line 211; missing docstring.
- [x] `DockPanel.toggle` — original line 233; missing docstring.
- [x] `DockPanel.remember_geometry` — original line 241; missing docstring.
- [x] `DockPanel.geometry_changed` — original line 250; missing docstring.
- [x] `DockPanel.drag_start` — original line 254; missing docstring.
- [x] `DockPanel.drag_move` — original line 258; missing docstring.
- [x] `DockPanel.drag_end` — original line 269; missing docstring.

## [tyx/ui/panels/find.py](../tyx/ui/panels/find.py)

- [x] `FindPanel.__init__` — original line 22; missing docstring.
- [x] `FindPanel.layout_controls` — original line 76; missing docstring.
- [x] `FindPanel.focus_find` — original line 101; missing docstring.
- [x] `FindPanel.open` — original line 105; missing docstring.
- [x] `FindPanel.hide` — original line 113; missing docstring.
- [x] `FindPanel.options` — original line 118; missing docstring.
- [x] `FindPanel.valid_target` — original line 121; missing docstring.
- [x] `FindPanel.find_all` — original line 127; missing docstring.
- [x] `FindPanel.find_all.insert` — original line 144; missing docstring.
- [x] `FindPanel.update_message` — original line 154; missing docstring.
- [x] `FindPanel.click` — original line 157; missing docstring.
- [x] `FindPanel.toggle_selected` — original line 163; missing docstring.
- [x] `FindPanel.check_all` — original line 169; missing docstring.
- [x] `FindPanel.fresh` — original line 175; missing docstring.
- [x] `FindPanel.go` — original line 181; missing docstring.
- [x] `FindPanel.step` — original line 191; missing docstring.
- [x] `FindPanel.replace_one` — original line 197; missing docstring.
- [x] `FindPanel.replace_all` — original line 201; missing docstring.
- [x] `FindPanel.replace_indices` — original line 204; missing docstring.
- [x] `FindPanel.destroy` — original line 223; missing docstring.

## [tyx/ui/panels/navigation.py](../tyx/ui/panels/navigation.py)

- [x] `BuildOutputPanel.__init__` — original line 40; missing docstring.
- [x] `BuildOutputPanel.output` — original line 61; missing docstring.
- [x] `BuildOutputPanel.set_output` — original line 80; missing docstring.
- [x] `NavigationPanel.__init__` — original line 94; missing docstring.
- [x] `NavigationPanel.guard_navigation` — original line 125; missing docstring.
- [x] `NavigationPanel.populate` — original line 173; missing docstring.
- [x] `NavigationPanel.add` — original line 217; missing docstring.
- [x] `NavigationPanel.go` — original line 222; missing docstring.

## [tyx/ui/pdf/pane.py](../tyx/ui/pdf/pane.py)

- [x] `PdfPane.__init__` — original line 24; missing docstring.
- [x] `PdfPane.follow_link` — original line 85; missing docstring.
- [x] `PdfPane.hover_link` — original line 92; missing docstring.
- [x] `PdfPane.create_controls` — original line 96; missing docstring.
- [x] `PdfPane.zoom_changed` — original line 110; missing docstring.
- [x] `PdfPane.set_zoom` — original line 124; missing docstring.
- [x] `PdfPane.schedule_layout` — original line 127; missing docstring.
- [x] `PdfPane.relayout` — original line 132; missing docstring.
- [x] `PdfPane.go_entry` — original line 157; missing docstring.
- [x] `PdfPane.go` — original line 162; missing docstring.
- [x] `PdfPane.turn` — original line 179; missing docstring.
- [x] `PdfPane.scroll` — original line 186; missing docstring.
- [x] `PdfPane.scroll_x` — original line 189; missing docstring.
- [x] `PdfPane.wheel` — original line 192; missing docstring.
- [x] `PdfPane.finish_zoom` — original line 217; missing docstring.
- [x] `PdfPane.schedule_paint` — original line 224; missing docstring.
- [x] `PdfPane.paint` — original line 227; missing docstring.
- [x] `PdfPane.tile_state` — original line 263; missing docstring.
- [x] `PdfPane.poll` — original line 266; missing docstring.
- [x] `PdfPane.destroy` — original line 285; missing docstring.

## [tyx/ui/pdf/view.py](../tyx/ui/pdf/view.py)

- [x] `PdfView.populate_outline` — original line 34; missing docstring.
- [x] `PdfView.navigate_bookmark` — original line 40; missing docstring.

## [tyx/ui/preview/binding.py](../tyx/ui/preview/binding.py)

- [x] `PreviewBinding.reset` — original line 36; missing docstring.
- [x] `PreviewBinding.__iter__` — original line 41; missing docstring.

## [tyx/ui/preview/contracts.py](../tyx/ui/preview/contracts.py)

- [x] `PreviewView.zoom` — original line 9; missing docstring.

## [tyx/ui/preview/controller.py](../tyx/ui/preview/controller.py)

- [x] `PreviewController.__init__` — original line 41; missing docstring.
- [x] `PreviewController.intern_request` — original line 51; missing docstring.
- [x] `PreviewController.schedule_rendering.enqueue` — original line 57; missing docstring.
- [x] `PreviewController.queue_rendering` — original line 62; missing docstring.
- [x] `PreviewController.photo` — original line 93; missing docstring.
- [x] `PreviewController.refresh_images` — original line 220; missing docstring.
- [x] `PreviewController.refresh_figure_previews.refresh` — original line 232; missing docstring.
- [x] `PreviewController.poll` — original line 252; missing docstring.
- [x] `PreviewController.close` — original line 291; missing docstring.

## [tyx/ui/shared_images.py](../tyx/ui/shared_images.py)

- [x] `SharedImages.__init__` — original line 21; missing docstring.
- [x] `SharedImages.prune` — original line 29; missing docstring.
- [x] `SharedImages.advance` — original line 37; missing docstring.
- [x] `SharedImages.get` — original line 45; missing docstring.
- [x] `SharedImages.image` — original line 52; missing docstring.
- [x] `SharedImages.clear` — original line 67; missing docstring.

## [tyx/ui/shortcuts.py](../tyx/ui/shortcuts.py)

- [x] `event_spec` — original line 24; missing docstring.
- [x] `ShortcutManager.__init__` — original line 32; missing docstring.
- [x] `ShortcutManager.install` — original line 39; missing docstring.
- [x] `ShortcutManager.matching` — original line 76; missing docstring.
- [x] `ShortcutManager.contexts` — original line 85; missing docstring.
- [x] `ShortcutManager.keypress` — original line 116; missing docstring.
- [x] `ShortcutManager.execute` — original line 134; missing docstring.
- [x] `ShortcutManager.configure` — original line 238; missing docstring.
- [x] `ShortcutManager.label` — original line 240; missing docstring.

## [tyx/ui/splash/position.py](../tyx/ui/splash/position.py)

- [x] `windows_work_area` — original line 38; missing docstring.

## [tyx/ui/splash/process.py](../tyx/ui/splash/process.py)

- [x] `SplashProcess.__init__` — original line 26; missing docstring.
- [x] `SplashProcess.__enter__` — original line 30; missing docstring.
- [x] `SplashProcess.progress` — original line 44; missing docstring.
- [x] `SplashProcess.placement` — original line 62; missing docstring.
- [x] `SplashProcess.send` — original line 70; missing docstring.
- [x] `SplashProcess.close` — original line 77; missing docstring.
- [x] `SplashProcess.reap` — original line 87; missing docstring.
- [x] `SplashProcess.__exit__` — original line 98; missing docstring.

## [tyx/ui/splash/window.py](../tyx/ui/splash/window.py)

- [x] `SplashScreen.__init__` — original line 30; missing docstring.
- [x] `SplashScreen.__init__.rectangle` — original line 46; missing docstring.
- [x] `SplashScreen.progress` — original line 67; missing docstring.
- [x] `SplashScreen.tick` — original line 76; missing docstring.
- [x] `SplashScreen.close` — original line 95; missing docstring.
- [x] `main` — original line 122; missing docstring.

## [tyx/ui/themes/beos.py](../tyx/ui/themes/beos.py)

- [x] `_gradient` — original line 29; missing docstring.
- [x] `_bevel` — original line 40; missing docstring.
- [x] `_field` — original line 65; missing docstring.
- [x] `_indicator` — original line 74; missing docstring.
- [x] `_arrow` — original line 91; missing docstring.
- [x] `_grip` — original line 124; missing docstring.
- [x] `_track` — original line 137; missing docstring.
- [x] `register_beos_theme.photo` — original line 165; missing docstring.
- [x] `register_beos_theme.element` — original line 169; missing docstring.
- [x] `register_beos_theme.button_element` — original line 176; missing docstring.

## [tyx/ui/themes/classic.py](../tyx/ui/themes/classic.py)

- [x] `register_classic_theme.element` — original line 242; missing docstring.
- [x] `register_classic_theme.element.photo` — original line 243; missing docstring.
- [x] `register_classic_theme.buttons` — original line 248; missing docstring.

## [tyx/ui/themes/irixium.py](../tyx/ui/themes/irixium.py)

- [x] `bevel` — original line 24; missing docstring.
- [x] `field` — original line 35; missing docstring.
- [x] `indicator` — original line 43; missing docstring.
- [x] `arrow` — original line 57; missing docstring.
- [x] `tab` — original line 65; missing docstring.
- [x] `register_irixium_theme.rename` — original line 94; missing docstring.
- [x] `register_irixium_theme.element` — original line 100; missing docstring.
- [x] `register_irixium_theme.element.photo` — original line 101; missing docstring.
- [x] `register_irixium_theme.buttons` — original line 105; missing docstring.

## [tyx/ui/themes/kde.py](../tyx/ui/themes/kde.py)

- [x] `theme_settings` — original line 23; missing docstring.
- [x] `KDETheme.__init__` — original line 54; missing docstring.
- [x] `KDETheme.configure_font` — original line 73; missing docstring.
- [x] `KDETheme.set_status` — original line 77; missing docstring.
- [x] `KDETheme.refresh` — original line 80; missing docstring.
- [x] `KDETheme.theme_changed` — original line 86; missing docstring.
- [x] `KDETheme.schedule_layout` — original line 92; missing docstring.
- [x] `KDETheme.mapped` — original line 95; missing docstring.
- [x] `KDETheme.refresh_geometry` — original line 118; missing docstring.
- [x] `KDETheme.poll` — original line 137; missing docstring.
- [x] `KDETheme.close` — original line 156; missing docstring.

## [tyx/ui/themes/surfaces.py](../tyx/ui/themes/surfaces.py)

- [x] `surface_options` — original line 20; missing docstring.
- [x] `ThemeSurfaces.__init__` — original line 59; missing docstring.
- [x] `ThemeSurfaces.register` — original line 64; missing docstring.
- [x] `ThemeSurfaces.apply` — original line 68; missing docstring.
- [x] `ThemeSurfaces.schedule` — original line 74; missing docstring.
- [x] `ThemeSurfaces.refresh` — original line 78; missing docstring.
- [x] `ThemeSurfaces.close` — original line 86; missing docstring.

## [tyx/ui/toolbar.py](../tyx/ui/toolbar.py)

- [x] `Tooltip.__init__` — original line 125; missing docstring.
- [x] `Tooltip.schedule` — original line 135; missing docstring.
- [x] `Tooltip.show` — original line 139; missing docstring.
- [x] `Tooltip.hide` — original line 146; missing docstring.

## [tyx/ui/workspace/canvas_view.py](../tyx/ui/workspace/canvas_view.py)

- [x] `CanvasPane.pack` — original line 11; missing docstring.
- [x] `CanvasPane.create_controls` — original line 12; missing docstring.
- [x] `CanvasPane.set_zoom` — original line 13; missing docstring.

## [tyx/ui/workspace/layout.py](../tyx/ui/workspace/layout.py)

- [x] `identity_image` — original line 24; missing docstring.
- [x] `ViewWorkspace.__init__` — original line 54; missing docstring.
- [x] `ViewWorkspace.leaves` — original line 73; missing docstring.
- [x] `ViewWorkspace.start` — original line 79; missing docstring.
- [x] `ViewWorkspace.decorate` — original line 82; missing docstring.
- [x] `ViewWorkspace.focus_event` — original line 105; missing docstring.
- [x] `ViewWorkspace.click_event` — original line 115; missing docstring.
- [x] `ViewWorkspace.focus` — original line 128; missing docstring.
- [x] `ViewWorkspace.acquire` — original line 133; missing docstring.
- [x] `ViewWorkspace.release` — original line 145; missing docstring.
- [x] `ViewWorkspace.show_document` — original line 150; missing docstring.
- [x] `ViewWorkspace.split` — original line 170; missing docstring.
- [x] `ViewWorkspace.swap` — original line 185; missing docstring.
- [x] `ViewWorkspace.remove_leaf` — original line 191; missing docstring.
- [x] `ViewWorkspace.close_view` — original line 200; missing docstring.
- [x] `ViewWorkspace.remove_document` — original line 207; missing docstring.
- [x] `ViewWorkspace.capture_sizes` — original line 216; missing docstring.
- [x] `ViewWorkspace.rebuild` — original line 224; missing docstring.
- [x] `ViewWorkspace.rebuild.build` — original line 230; missing docstring.
- [x] `ViewWorkspace.position_views` — original line 281; missing docstring.
- [x] `ViewWorkspace.destroy` — original line 289; missing docstring.

## [tyx/ui/workspace/toolbar.py](../tyx/ui/workspace/toolbar.py)

- [x] `ViewControlSlot.__init__` — original line 19; missing docstring.
- [x] `ViewControlSlot.schedule` — original line 34; missing docstring.
- [x] `ViewControlSlot.refresh` — original line 37; missing docstring.
- [x] `ViewControlSlot.wheel` — original line 56; missing docstring.
- [x] `ViewControlSlot.destroy` — original line 59; missing docstring.

## [tyx/ui/workspace/toolbars.py](../tyx/ui/workspace/toolbars.py)

- [x] `ToolbarBand.__init__` — original line 17; missing docstring.
- [x] `ToolbarBand.popup` — original line 40; missing docstring.
- [x] `ToolbarBand.press` — original line 44; missing docstring.
- [x] `ToolbarBand.motion` — original line 48; missing docstring.
- [x] `ToolbarBand.release` — original line 54; missing docstring.
- [x] `ToolbarBand.configured` — original line 61; missing docstring.
- [x] `ToolbarDock.__init__` — original line 68; missing docstring.
- [x] `ToolbarDock.start` — original line 80; missing docstring.
- [x] `ToolbarDock.layout` — original line 84; missing docstring.
- [x] `ToolbarDock.move` — original line 114; missing docstring.
- [x] `ToolbarDock.set_visible` — original line 125; missing docstring.
- [x] `ToolbarDock.target` — original line 129; missing docstring.
- [x] `ToolbarDock.preview` — original line 144; missing docstring.
- [x] `ToolbarDock.hide_preview` — original line 152; missing docstring.
- [x] `ToolbarDock.update_lock` — original line 155; missing docstring.
- [x] `ToolbarDock.lock_changed` — original line 162; missing docstring.
- [x] `ToolbarDock.queue_save` — original line 165; missing docstring.
- [x] `ToolbarDock.save` — original line 169; missing docstring.
- [x] `ToolbarDock.close` — original line 177; missing docstring.

## [tyx/ui/workspace/view.py](../tyx/ui/workspace/view.py)

- [x] `DocumentView.__init__` — original line 39; missing docstring.
- [x] `DocumentView.owner_doc` — original line 67; missing docstring.
- [x] `DocumentView.views` — original line 71; missing docstring.
- [x] `DocumentView.identity_number` — original line 75; missing docstring.
- [x] `DocumentView.identity_color` — original line 79; missing docstring.
- [x] `DocumentView.identity_photo` — original line 83; missing docstring.
- [x] `DocumentView.identity_photo` — original line 87; missing docstring.
- [x] `DocumentView.fonts` — original line 91; missing docstring.
- [x] `DocumentView.frame` — original line 95; missing docstring.
- [x] `DocumentView.frame` — original line 100; missing docstring.
- [x] `DocumentView.external_change` — original line 104; missing docstring.
- [x] `DocumentView.external_change` — original line 108; missing docstring.
- [x] `DocumentView.external_review_pending` — original line 112; missing docstring.
- [x] `DocumentView.external_review_pending` — original line 116; missing docstring.
- [x] `DocumentView.external_review_window` — original line 120; missing docstring.
- [x] `DocumentView.external_review_window` — original line 124; missing docstring.
- [x] `DocumentView.document` — original line 128; missing docstring.
- [x] `DocumentView.document` — original line 130; missing docstring.
- [x] `DocumentView.project_entry` — original line 132; missing docstring.
- [x] `DocumentView.project_entry` — original line 134; missing docstring.
- [x] `DocumentView.zoom` — original line 136; missing docstring.
- [x] `DocumentView.zoom` — original line 138; missing docstring.
- [x] `DocumentView.refresh_fonts` — original line 140; missing docstring.
- [x] `DocumentView.root_path` — original line 175; missing docstring.
- [x] `DocumentView.renderer` — original line 180; missing docstring.
- [x] `DocumentView.attach` — original line 183; missing docstring.
- [x] `DocumentView.attach_view` — original line 189; missing docstring.
- [x] `DocumentView.create_view_content` — original line 198; missing docstring.
- [x] `DocumentView.create_view_content.scroll` — original line 214; missing docstring.
- [x] `DocumentView.insert_heading` — original line 248; missing docstring.
- [x] `DocumentView.insert_table` — original line 251; missing docstring.
- [x] `DocumentView.set_view_zoom` — original line 254; missing docstring.
- [x] `DocumentView.refresh_view` — original line 257; missing docstring.
- [x] `DocumentView.changed` — original line 261; missing docstring.
- [x] `DocumentView.focus_editor` — original line 264; missing docstring.
- [x] `DocumentView.finish_draft` — original line 267; missing docstring.
- [x] `DocumentView.document_break_group` — original line 270; missing docstring.
- [x] `DocumentView.queue_rendering` — original line 273; missing docstring.
- [x] `DocumentView.undo` — original line 276; missing docstring.
- [x] `DocumentView.redo` — original line 279; missing docstring.
- [x] `DocumentView.pick_reference` — original line 282; missing docstring.
- [x] `DocumentView.dispose_view` — original line 286; missing docstring.
- [x] `DocumentView.destroy` — original line 293; missing docstring.
