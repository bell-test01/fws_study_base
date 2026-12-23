# fws_lib (Fugashi WorkShop 共通ライブラリ)

## 概要
`fws_lib` は、Fugashi WorkShop ツール群（`fws_apps`）の各アプリケーションから共通して利用される汎用機能や定数を提供するライブラリパッケージです。
コードの重複（車輪の再発明）を防ぎ、アプリ全体の品質と開発効率を向上させることを目的としています。

## 構成
本ライブラリは以下の層（ディレクトリ）から構成されます：

* **`constant/`**: アプリケーション間で共通利用する定数（ライブラリバージョン、デフォルトエンコーディング、標準ディレクトリ名・共通DBファイル名等）。
* **`general/`**: 特定のGUIに依存しない汎用ロジック（例外クラス、ログ出力・未捕捉例外ハンドリング、ファイル/プロセス/CSV・TSV/JSON/文字列操作、SQLite操作、アプリパス解決、共通マスタDB参照および `sql/init_master_common.sql`）。
* **`gui/`**: Tkinterを用いたGUIアプリに特化した内部ヘルパー・ユーティリティ・共通ウィジェット群。
    * **`gui/_internal/`**: 外枠コンテナ破棄保護、ジオメトリバインド、スクロールバー付与等の内部共通ヘルパー。
    * **`gui/utils/`**: ダイアログ（アイコン画像含む）、イベント例外ハンドリング、スタイル/テーマ（ライト・ダークモード）、ツールチップ、ウィンドウ・ウィジェット汎用操作ユーティリティ。
    * **`gui/widgets/`**: アコーディオン、スクロールフレーム、スクロール付きテキスト、リサイズ可能スクロール付きテキスト、テキスト差分比較、編集可能Treeview、階層編集可能Treeview、ハイパーリンク、フォルダ内ファイル一覧、リサイズグリップ、ステータスバー、ウィンドウ制御バー等の再利用可能ウィジェット。

## 開発規約
* `fws_lib` 内のモジュールは、外部アプリからインポートして利用されることを前提としているため、**他アプリへの依存を持たせない**ようにしてください。
* FWSの基本コーディング規約（`python3_13_general.md`）に準拠し、引数・戻り値の型ヒント付与、Docstringの記述を徹底しています。

## バージョン別更新ファイル履歴

バージョンごとに新規作成・更新したファイル一覧を記録します（今後のバージョンアップ時は新しいバージョン見出しを追記してください）。

### 5.5.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/utils/fws_gui_util_dialog_demo.py`
- `demos/gui/utils/fws_gui_util_tkinter_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/utils/fws_gui_util_dialog.py`
- `gui/utils/fws_gui_util_tkinter.py`

### 5.4.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/utils/fws_gui_util_dialog_demo.py`
- `demos/gui/widgets/fws_gui_wgt_treeview_hierarchy_editable_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/utils/fws_gui_util_dialog.py`
- `gui/widgets/fws_gui_wgt_text_diff.py`
- `gui/widgets/fws_gui_wgt_treeview_hierarchy_editable.py`

### 5.3.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/widgets/fws_gui_wgt_treeview_hierarchy_editable_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/widgets/fws_gui_wgt_treeview_hierarchy_editable.py`

### 5.2.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/utils/fws_gui_util_window_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/utils/fws_gui_util_window.py`

### 5.1.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/widgets/fws_gui_wgt_text_diff_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/widgets/fws_gui_wgt_text_diff.py`

### 4.2.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/widgets/fws_gui_wgt_status_bar_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/widgets/fws_gui_wgt_status_bar.py`

### 4.1.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/gui/widgets/fws_gui_wgt_window_control_bar_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/widgets/fws_gui_wgt_window_control_bar.py`

### 4.0.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/constant/fws_const_lib_demo.py`
- `demos/general/fws_app_paths_demo.py`
- `demos/general/fws_common_master_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_app_paths.py`
- `general/fws_common_master.py`
- `general/sql/init_master_common.sql`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`

### 3.0.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/general/fws_common_master_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_common_master.py`
- `general/sql/init_mst_common.sql`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`

### 2.7.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/general/fws_csv_demo.py`
- `demos/general/fws_string_demo.py`
- `demos/gui/utils/fws_gui_util_window_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_csv.py`
- `general/fws_string.py`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/utils/fws_gui_util_window.py`

### 2.6.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/general/fws_json_demo.py`
- `demos/gui/utils/fws_gui_util_tooltip_demo.py`
- `demos/gui/widgets/fws_gui_wgt_folder_file_list_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_json.py`
- `gui/utils/fws_gui_util_tooltip.py`
- `gui/widgets/fws_gui_wgt_folder_file_list.py`

### 2.5.0.1

- `README.md`
- `constant/fws_const_lib.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_app_paths.py`
- `general/fws_common_master.py`
- `general/fws_exception.py`
- `general/fws_file.py`
- `general/fws_json.py`
- `general/fws_log.py`
- `general/fws_process.py`
- `general/fws_sqlite.py`
- `general/fws_string.py`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `gui/utils/fws_gui_util_dialog.py`
- `gui/utils/fws_gui_util_event_exception.py`
- `gui/utils/fws_gui_util_style.py`
- `gui/utils/fws_gui_util_tkinter.py`
- `gui/utils/fws_gui_util_tooltip.py`
- `gui/utils/fws_gui_util_widget.py`
- `gui/utils/fws_gui_util_window.py`
- `gui/widgets/fws_gui_wgt_folder_file_list.py`
- `gui/widgets/fws_gui_wgt_frame_accordion.py`
- `gui/widgets/fws_gui_wgt_frame_scrolled.py`
- `gui/widgets/fws_gui_wgt_hyperlink.py`
- `gui/widgets/fws_gui_wgt_resize_grip.py`
- `gui/widgets/fws_gui_wgt_text_resizable_scrolled.py`
- `gui/widgets/fws_gui_wgt_text_scrolled.py`
- `gui/widgets/fws_gui_wgt_treeview_editable.py`

### 2.5.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/general/fws_process_demo.py`
- `demos/gui/utils/fws_gui_util_tkinter_demo.py`
- `demos/gui/widgets/fws_gui_wgt_treeview_editable_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_process.py`
- `gui/utils/fws_gui_util_tkinter.py`
- `gui/widgets/fws_gui_wgt_treeview_editable.py`

### 2.4.0.0

- `README.md`
- `constant/fws_const_lib.py`
- `demos/general/fws_file_demo.py`
- `demos/general/fws_log_demo.py`
- `demos/gui/utils/fws_gui_util_dialog_demo.py`
- `demos/gui/utils/fws_gui_util_widget_demo.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_file.py`
- `general/fws_log.py`
- `gui/utils/fws_gui_util_dialog.py`
- `gui/utils/fws_gui_util_widget.py`

### 2.3.0.1

- `README.md`
- `constant/fws_const_lib.py`
- `docs_fws_lib/01_architecture_and_spec.md`
- `docs_fws_lib/02_active_tasks_and_handover.md`
- `docs_fws_lib/03_resolved_archive.md`
- `general/fws_app_paths.py`
- `general/fws_common_master.py`
- `general/fws_exception.py`
- `general/fws_file.py`
- `general/fws_json.py`
- `general/fws_log.py`
- `general/fws_sqlite.py`
- `general/fws_string.py`
- `git_structure.txt`
- `gui/_internal/fws_gui_internal_geometry.py`
- `gui/_internal/fws_gui_internal_scroll.py`
- `gui/utils/fws_gui_util_dialog.py`
- `gui/utils/fws_gui_util_event_exception.py`
- `gui/utils/fws_gui_util_style.py`
- `gui/utils/fws_gui_util_tooltip.py`
- `gui/utils/fws_gui_util_widget.py`
- `gui/utils/fws_gui_util_window.py`
- `gui/widgets/fws_gui_wgt_folder_file_list.py`
- `gui/widgets/fws_gui_wgt_frame_accordion.py`
- `gui/widgets/fws_gui_wgt_frame_scrolled.py`
- `gui/widgets/fws_gui_wgt_hyperlink.py`
- `gui/widgets/fws_gui_wgt_resize_grip.py`
- `gui/widgets/fws_gui_wgt_text_resizable_scrolled.py`
- `gui/widgets/fws_gui_wgt_text_scrolled.py`
- `gui/widgets/fws_gui_wgt_treeview_editable.py`

### 2.3.0.0

- `constant/fws_const_lib.py`
- `demos/constant/fws_const_lib_demo.py`
- `demos/general/fws_app_paths_demo.py`
- `demos/general/fws_common_master_demo.py`
- `demos/general/fws_exception_demo.py`
- `demos/general/fws_file_demo.py`
- `demos/general/fws_json_demo.py`
- `demos/general/fws_log_demo.py`
- `demos/general/fws_process_demo.py`
- `demos/general/fws_sqlite_demo.py`
- `demos/general/fws_string_demo.py`
- `demos/gui/utils/fws_gui_util_dialog_demo.py`
- `demos/gui/utils/fws_gui_util_event_exception_demo.py`
- `demos/gui/utils/fws_gui_util_style_demo.py`
- `demos/gui/utils/fws_gui_util_tkinter_demo.py`
- `demos/gui/utils/fws_gui_util_tooltip_demo.py`
- `demos/gui/utils/fws_gui_util_widget_demo.py`
- `demos/gui/utils/fws_gui_util_window_demo.py`
- `demos/gui/widgets/fws_gui_wgt_folder_file_list_demo.py`
- `demos/gui/widgets/fws_gui_wgt_frame_accordion_demo.py`
- `demos/gui/widgets/fws_gui_wgt_frame_scrolled_demo.py`
- `demos/gui/widgets/fws_gui_wgt_hyperlink_demo.py`
- `demos/gui/widgets/fws_gui_wgt_resize_grip_demo.py`
- `demos/gui/widgets/fws_gui_wgt_text_resizable_scrolled_demo.py`
- `demos/gui/widgets/fws_gui_wgt_text_scrolled_demo.py`
- `demos/gui/widgets/fws_gui_wgt_treeview_editable_demo.py`
