# fws_lib

## 概要

`fws_python3_13` 配下の各業務アプリ（`fws_apps/`）および運用・開発支援ツール（`fws_tools/`）から共通利用する汎用ライブラリです。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）

## 開発方針

1. 他アプリ非依存: 個別アプリ・個別ツールの業務ロジックやパス定義を参照しません。
1. 標準ライブラリのみ: `pip install` が必要な外部パッケージを使用しません。
1. 2 アプリ目昇格原則: 新規部品は 1 アプリ目ではアプリ側に配置し、2 つ目の別アプリで再利用が必要になった時点で `fws_lib` へ昇格します。
1. デモ同期義務: 公開モジュール（非公開の `gui/_internal/` を除く）を追加・更新・削除した場合は、`demos/` 配下の対応する `*_demo.py` も同時に更新し、`fws_dev_preview` 上で実挙動を検証できる状態を維持します。

## ディレクトリ構成

```text
fws_lib/
    README.md
    constant/
        fws_const_lib.py
    general/
        fws_app_paths.py
        fws_common_master.py
        fws_csv.py
        fws_exception_core.py
        fws_file.py
        fws_json.py
        fws_log.py
        fws_process.py
        fws_sqlite.py
        fws_string.py
        sql/
            init_master_common.sql
    gui/
        _internal/
            fws_gui_internal_geometry.py
        utils/
            fws_gui_util_dialog.py
            fws_gui_util_exception_handler.py
            fws_gui_util_style.py
            fws_gui_util_tooltip.py
            fws_gui_util_widget.py
            fws_gui_util_window.py
            icons/
                error.png
                info.png
                question.png
                warning.png
        widgets/
            fws_gui_wgt_directory_explorer.py
            fws_gui_wgt_directory_viewer.py
            fws_gui_wgt_folder_file_list.py
            fws_gui_wgt_frame_accordion.py
            fws_gui_wgt_frame_scrolled.py
            fws_gui_wgt_hyperlink.py
            fws_gui_wgt_listbox_scrolled.py
            fws_gui_wgt_paned_window.py
            fws_gui_wgt_resize_grip.py
            fws_gui_wgt_sheet_grid.py
            fws_gui_wgt_status_bar.py
            fws_gui_wgt_text_diff.py
            fws_gui_wgt_text_scrolled.py
            fws_gui_wgt_treeview_editable.py
            fws_gui_wgt_treeview_hierarchy_editable.py
            fws_gui_wgt_window.py
            fws_gui_wgt_window_control_bar.py
            fws_gui_wgt_workflow_canvas.py
    demos/
        constant/
            fws_const_lib_demo.py
        general/
            *_demo.py
        gui/
            utils/
                *_demo.py
            widgets/
                *_demo.py
```

## 主なモジュール区分

1. `constant/`: 共通ディレクトリ名・ファイル名・DB 名などのライブラリ定数
1. `general/`: GUI 非依存の汎用機能（アプリパス解決、共通マスタ DB 初期化・参照、CSV／JSON／ファイル／プロセス／文字列操作、例外コア、ログ、SQLite）
    1. `general/sql/init_master_common.sql`: 共通マスタ DB（`fws_master_common.db`）の 3 テーブル定義 DDL
1. `gui/_internal/`: GUI ユーティリティ・ウィジェットから参照される内部共通ヘルパー（デモ対象外）
1. `gui/utils/`: ダイアログ、Tkinter グローバル例外ハンドラ、スタイル・テーマ適用、ツールチップ、ウィジェット補助、ウィンドウ補助
1. `gui/widgets/`: 自律的な複合 UI・状態管理・操作ロジックを持つカスタムウィジェット群
1. `demos/`: `fws_dev_preview` で読み込み可能な公開モジュール別ライブデモ（`fws_lib` 配下と階層ミラーリング）

## 動作確認方法

1. `fws_tools/tkinter/fws_dev_preview/fws_dev_preview.pyw` を起動すると、各公開モジュールの AST 仕様情報と `demos/` のライブデモをプレビューできます。
