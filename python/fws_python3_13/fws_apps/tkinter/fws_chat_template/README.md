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

### 0.69.1.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_source/git_source_03.txt`
- `git_source/git_source_04.txt`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`

### 0.69.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_source/git_source_03.txt`
- `git_source/git_source_04.txt`
- `git_structure.txt`

### 0.68.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `businesses/entity/fws_entity_chat_template_r_spare_master.py`
- `businesses/entity/fws_entity_chat_template_task_template.py`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_source/git_source_03.txt`
- `git_source/git_source_04.txt`
- `git_structure.txt`

### 0.67.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_source/git_source_03.txt`
- `git_source/git_source_04.txt`
- `git_structure.txt`

### 0.66.0.3

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `businesses/database_access/fws_database_access_chat_template_ticket_operation.py`
- `businesses/database_access/fws_database_access_chat_template_timeline_operation.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/event/fws_event_chat_template_work_folder_select.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_description_block.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_spare_table.py`
- `views/view/component/fws_view_component_chat_template_target_device_grid.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_engineer_report.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_briefing.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_prep.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`
- `views/view/fws_view_chat_template.py`
- `views/view/fws_view_chat_template_work_folder_select.py`

### 0.66.0.2

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `businesses/database_access/fws_database_access_chat_template_ticket_operation.py`
- `businesses/database_access/fws_database_access_chat_template_timeline_operation.py`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/event/fws_event_chat_template_work_folder_select.py`
- `views/view/component/fws_view_component_chat_template_description_block.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_prep.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/fws_view_chat_template.py`

### 0.66.0.1

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`

### 0.66.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_engineer_report.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`

### 0.65.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`

### 0.64.2.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.64.1.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`

### 0.64.0.0

- `../../DB/fws_chat_template.db`
- `../../DB/fws_mst_common.db`
- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_prep.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.63.0.0

- `../../DB/fws_chat_template.db`
- `../../DB/fws_mst_r.db`
- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `docs_fws_chat_template/implementation_plan.md`
- `git_structure.txt`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite.py`（削除）
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_prep.py`（新規作成）
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_work.py`（新規作成）
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`

### 0.57.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_ticket_operation.py`
- `businesses/entity/fws_entity_chat_template_ticket_onsite_engineer.py`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`

### 0.56.0.0

- `../../DB/fws_chat_template.db`
- `../../DB/fws_mst_common.db`
- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/implementation_plan.md`
- `git_structure.txt`
- `views/view/component/fws_view_component_chat_template_description_block.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_briefing.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`

### 0.55.1.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite.py`（`fws_view_timeline_card_chat_template_onsite_v2.py` からリネーム）
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`

### 0.55.0.0

- `constant/fws_const_chat_template.py`
- `data/init_db_data.sql`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_briefing.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.54.0.0

- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_registry.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`

### 0.53.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.52.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_v2.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`

### 0.51.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_onsite_briefing.py`

### 0.50.1.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`
- `views/view/component/fws_view_component_chat_template_target_device_grid.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`

### 0.50.0.0

- `README.md`
- `constant/fws_const_chat_template.py`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_timeline_block.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_base.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_parts.py`
- `views/view/component/timeline_card/fws_view_timeline_card_chat_template_tehai_start.py`

### 0.49.0.0

- `README.md`
- `businesses/business/fws_business_chat_template.py`
- `businesses/database_access/fws_database_access_chat_template_common_reference.py`
- `businesses/database_access/fws_database_access_chat_template_ticket_operation.py`
- `businesses/entity/fws_entity_chat_template_r_spare_master.py`
- `businesses/entity/fws_entity_chat_template_ticket_r_spare.py`
- `constant/fws_const_chat_template.py`
- `data/init_db.sql`
- `data/init_db_data.sql`
- `docs_fws_chat_template/01_architecture_and_spec.md`
- `docs_fws_chat_template/02_active_tasks_and_handover.md`
- `docs_fws_chat_template/03_resolved_archive.md`
- `git_structure.txt`
- `views/event/fws_event_chat_template.py`
- `views/logic/fws_logic_chat_template.py`
- `views/view/component/fws_view_component_chat_template_grid_base.py`
- `views/view/component/fws_view_component_chat_template_onsite_engineer_table.py`
- `views/view/component/fws_view_component_chat_template_onsite_spare_table.py`
- `views/view/component/fws_view_component_chat_template_target_device_grid.py`
- `views/view/fws_view_chat_template.py`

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
