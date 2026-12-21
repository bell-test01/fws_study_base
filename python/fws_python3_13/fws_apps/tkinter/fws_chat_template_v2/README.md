# fws_chat_template_v2

## 概要

既存アプリケーション `fws_chat_template` と並存・比較しながら機能およびUIを段階的に再構築するためのデスクトップGUIアプリケーションです。
`fws_master_common.db`（`APP_TOOL_ID = "T0004"`・`GC0001`）接続とベースディレクトリ一元解決を土台に、メインウィンドウ（`FwsWindowControlBar`、`FwsStatusBar`、左右2ペイン骨格、左ペインの `[Description取込]` ボタン・基本情報4項目 `ttk.Combobox` 相互絞り込み＆チケット番号選択時のみ確定/ロック、`Description:` アコーディオン内 `[解析・比較]` ＆ `FwsTextDiff` 切替表示、下段 `解析結果:` アコーディオン内読み取り専用 `FwsViewComponentChatTemplateParsedTree`、`[ロック解除]` / `[保存]` フッター）、ローカル SQLite DB（`fws_chat_template_v2.db` の `tickets` 単一テーブル）、および1ペイン化モーダル子画面 `FwsViewChatTemplateDescriptionImport`（生テキスト入力欄＋下部 `[取込]` ボタン、DB未書込のまま解析結果をメイン画面へ連携）を組み込んでいます。

## 前提環境

1. Python 3.13 以上
1. 外部ライブラリの `pip install` は不要（Python 標準ライブラリおよび同リポジトリ内の共通ライブラリ `fws_lib` のみで動作）

## 起動方法

`fws_python3_13/fws_apps/tkinter/fws_chat_template_v2` 配下の `fws_chat_template_v2.pyw` をダブルクリックで起動するか、以下のコマンドを実行します。

```powershell
pythonw fws_chat_template_v2.pyw
```

## `_v2` リネーム手順要点

比較再構築の完了後に `_v2` を除去する際は、内部ファイル名・クラス名・変数名への変更を不要とし、`initialize_application` 内の `APP_NAME_ENGLISH = app_dir.name` 動的解決により以下の3箇所のみを置換します。

1. アプリルートフォルダ名（`fws_chat_template_v2`）の改名
1. エントリーポイントファイル名（`fws_chat_template_v2.pyw`）の改名
1. 絶対インポート接頭辞（`fws_apps.tkinter.fws_chat_template_v2`）の置換（`fws_chat_template_v2.pyw`, `views/event/*.py`, `views/view/*.py`, `views/logic/*.py`, `businesses/business/*.py`）

## 関連ドキュメント

1. `docs_fws_chat_template_v2/01_architecture_and_spec.md`
1. `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
1. `docs_fws_chat_template_v2/03_resolved_archive.md`

## バージョン別更新ファイル履歴

バージョンごとに新規作成・更新したファイル一覧を記録します（今後のバージョンアップ時は新しいバージョン見出しを追記してください）。

### 0.9.0.0

- `README.md`
- `businesses/business/fws_business_chat_template_ticket.py`
- `businesses/database_access/fws_database_access_chat_template_ticket.py`
- `constant/fws_const_chat_template.py`
- `constant/fws_types_chat_template.py`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `docs_fws_chat_template_v2/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/event/fws_event_chat_template_description_import.py`
- `views/event/fws_event_chat_template_ticket_diff.py` (削除)
- `views/logic/fws_logic_chat_template.py`
- `views/logic/fws_logic_chat_template_description_import.py`
- `views/view/component/fws_view_component_chat_template_parsed_tree.py` (新規)
- `views/view/fws_view_chat_template.py`
- `views/view/fws_view_chat_template_description_import.py`
- `views/view/fws_view_chat_template_ticket_diff.py` (削除)

### 0.8.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `constant/fws_types_chat_template.py`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `docs_fws_chat_template_v2/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template_description_import.py`
- `views/logic/fws_logic_chat_template.py`
- `views/logic/fws_logic_chat_template_description_import.py`
- `views/view/fws_view_chat_template.py`
- `views/view/fws_view_chat_template_description_import.py`

### 0.7.0.0

- `README.md`
- `businesses/business/fws_business_chat_template_ticket.py`
- `businesses/database_access/fws_database_access_chat_template_ticket.py`
- `constant/fws_const_chat_template.py`
- `constant/fws_types_chat_template.py`
- `data/init_db.sql`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `docs_fws_chat_template_v2/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/event/fws_event_chat_template_description_import.py`
- `views/event/fws_event_chat_template_ticket_diff.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/fws_view_chat_template.py`
- `views/view/fws_view_chat_template_ticket_diff.py`

### 0.6.0.0

- `README.md`
- `businesses/business/fws_business_chat_template_description_import.py`
- `constant/fws_const_chat_template.py`
- `constant/fws_types_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `docs_fws_chat_template_v2/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template_description_import.py`
- `views/logic/fws_logic_chat_template_description_import.py`
- `views/view/fws_view_chat_template_description_import.py`

### 0.5.0.0

- `constant/fws_const_chat_template.py`
- `views/event/fws_event_chat_template.py`
- `views/event/fws_event_chat_template_description_import.py`
- `views/view/fws_view_chat_template.py`
- `views/view/fws_view_chat_template_description_import.py`

### 0.4.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `fws_chat_template_v2.pyw`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/fws_view_chat_template.py`

### 0.2.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template_v2/01_architecture_and_spec.md`
- `docs_fws_chat_template_v2/02_active_tasks_and_handover.md`
- `docs_fws_chat_template_v2/03_resolved_archive.md`
- `fws_chat_template_v2.pyw`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/fws_view_chat_template.py`
