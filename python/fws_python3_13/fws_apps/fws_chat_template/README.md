# fws_chat_template

## 概要

ネットワークインフラ運用や現地保守対応における障害調査・復旧対応・オンサイト手配などの各種チケット作業を支援するデスクトップGUIアプリケーションです。
チケット基本情報（チケット番号、県域、ビル名）に紐づく詳細テキスト（Description）、対象拠点の機器・予備品・保守員情報、および作業手順・時系列タスクカードを統合管理し、履歴の世代管理や定型文の展開、入力補助を提供します。

## 前提環境

- Python 3.13 以上
- 外部ライブラリの `pip install` は不要（Python標準ライブラリおよび共通ライブラリ `fws_lib` で動作）

## 起動方法

`fws_python3_13/fws_apps/tkinter/fws_chat_template` 配下の `fws_chat_template.pyw` をダブルクリックで起動するか、以下のコマンドを実行します。

```powershell
python fws_chat_template.pyw
```

## 関連ドキュメント

- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`

## バージョン別更新ファイル履歴

バージョン `0.43.0.0` 以降で新規作成・更新したファイルをバージョンごとに記録します（今後のバージョンアップ時は新しいバージョン見出しを追記してください）。

### 0.48.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_briefing.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`

### 0.47.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.46.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `businesses/database_access/fws_database_access_chat_template_ticket_operation.py`
- `businesses/entity/fws_entity_chat_template_ticket.py`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_block_list.py`
- `views/view/component/fws_view_component_chat_template_device_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_spare_table.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/fws_view_chat_template.py`

### 0.45.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.44.1.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`

### 0.44.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `views/view/component/fws_view_component_chat_template_block_list.py`
- `views/view/component/fws_view_component_chat_template_device_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_spare_table.py`

### 0.43.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/component/fws_view_component_chat_template_block_list.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_spare_table.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`
