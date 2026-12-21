# FWS マスタ管理ツール（fws_master_manager）

## 概要

1. FWS共通マスタDB（`fws_apps/DB/fws_master_common.db`）の3テーブル（`master_tools`, `master_messages`, `master_code_value`）を一元管理する Tkinter GUI アプリケーションです。
1. 適用開始日・適用終了日による世代管理、前日終了日更新による廃止（論理削除）、物理削除、絞り込み検索、ダークモード切替、ウィンドウサイズ・表示状態のセッション保存に対応しています。
1. 起動時に `init_master_common.sql` および `data/init_db_data.sql` を自動適用し、管理ツール自身も `fws_common_master.initialize(..., "T0001")` を通じて共通マスタを参照します。

---

## ディレクトリ構成

1. `fws_master_manager.pyw`: アプリケーション起動エントリポイント
1. `constant/`: 定数・パス解決・起動時DB/マスタ初期化（`fws_const_master_manager.py`）
1. `data/`: 初期マスタ投入SQL（`init_db_data.sql`）およびセッション設定（`session.json`）
1. `businesses/`: Entity / DAO（`database_access/`） / Business・セッション管理（`business/`）
1. `views/`: Model / Logic / View（`view/`, `view/component/`） / Event
1. `docs_fws_master_manager/`: 仕様書・進行管理・アーカイブ（`01_architecture_and_spec.md`, `02_active_tasks_and_handover.md`, `03_resolved_archive.md`）
1. `git_structure.txt` / `git_source/`: Git管理対象ファイル一覧およびコピペ配布用ソースバンドル

---

## 起動手順

1. `fws_python3_13` をモジュール検索パスとして解決できる環境で、`fws_python3_13/fws_apps/tkinter/fws_master_manager/fws_master_manager.pyw` を実行します。
1. 詳細は [01_architecture_and_spec.md](docs_fws_master_manager/01_architecture_and_spec.md) を参照してください。

---

## バージョン別更新ファイル履歴

### 2.0.1.0

- `README.md`
- `constant/fws_const_master_manager.py`
- `docs_fws_master_manager/01_architecture_and_spec.md`
- `docs_fws_master_manager/02_active_tasks_and_handover.md`
- `docs_fws_master_manager/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `views/event/fws_event_master_manager.py`
- `views/view/fws_view_master_manager.py`

### 2.0.0.0

- `README.md`
- `businesses/business/fws_business_master_manager.py`
- `businesses/database_access/fws_database_access_master_manager_common.py`
- `businesses/entity/fws_entity_master_manager_code_value.py`
- `constant/fws_const_master_manager.py`
- `data/init_db_data.sql`
- `docs_fws_master_manager/01_architecture_and_spec.md`
- `docs_fws_master_manager/02_active_tasks_and_handover.md`
- `docs_fws_master_manager/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `views/model/fws_model_master_manager_code_value.py`
- `views/view/component/fws_view_component_master_manager_code_value_tab.py`

### 1.2.0.0

- `README.md`
- `businesses/business/fws_business_master_manager.py`
- `businesses/database_access/fws_database_access_master_manager_common.py`
- `constant/fws_const_master_manager.py`
- `data/init_db_data.sql`
- `docs_fws_master_manager/01_architecture_and_spec.md`
- `docs_fws_master_manager/02_active_tasks_and_handover.md`
- `git_source/git_source_01.txt`
- `git_source/git_source_02.txt`
- `git_structure.txt`
- `views/event/fws_event_master_manager.py`
- `views/logic/fws_logic_master_manager.py`
- `views/view/component/fws_view_component_master_manager_code_value_tab.py`
- `views/view/component/fws_view_component_master_manager_message_tab.py`
- `views/view/component/fws_view_component_master_manager_tool_tab.py`

### 1.1.0.0

- `README.md`
- `businesses/business/fws_business_master_manager.py`
- `businesses/database_access/fws_database_access_master_manager_common.py`
- `businesses/entity/fws_entity_master_manager_message.py`
- `businesses/entity/fws_entity_master_manager_tool.py`
- `constant/fws_const_master_manager.py`
- `data/init_db_data.sql`
- `docs_fws_master_manager/01_architecture_and_spec.md`
- `docs_fws_master_manager/02_active_tasks_and_handover.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_master_manager.py`
- `views/logic/fws_logic_master_manager.py`
- `views/model/fws_model_master_manager_message.py`
- `views/model/fws_model_master_manager_tool.py`
- `views/view/component/fws_view_component_master_manager_code_value_tab.py`
- `views/view/component/fws_view_component_master_manager_message_tab.py`
- `views/view/component/fws_view_component_master_manager_tool_tab.py`
- `views/view/fws_view_master_manager.py`

### 1.0.0.0

- `README.md`
- `__init__.py`
- `businesses/__init__.py`
- `businesses/business/__init__.py`
- `businesses/business/fws_business_master_manager.py`
- `businesses/business/fws_business_master_manager_session.py`
- `businesses/database_access/__init__.py`
- `businesses/database_access/fws_database_access_master_manager_common.py`
- `businesses/entity/__init__.py`
- `businesses/entity/fws_entity_master_manager_code_value.py`
- `businesses/entity/fws_entity_master_manager_message.py`
- `businesses/entity/fws_entity_master_manager_tool.py`
- `constant/__init__.py`
- `constant/fws_const_master_manager.py`
- `data/init_db_data.sql`
- `docs_fws_master_manager/01_architecture_and_spec.md`
- `docs_fws_master_manager/02_active_tasks_and_handover.md`
- `docs_fws_master_manager/03_resolved_archive.md`
- `fws_master_manager.pyw`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/__init__.py`
- `views/event/__init__.py`
- `views/event/fws_event_master_manager.py`
- `views/logic/__init__.py`
- `views/logic/fws_logic_master_manager.py`
- `views/model/__init__.py`
- `views/model/fws_model_master_manager_code_value.py`
- `views/model/fws_model_master_manager_message.py`
- `views/model/fws_model_master_manager_tool.py`
- `views/view/__init__.py`
- `views/view/component/__init__.py`
- `views/view/component/fws_view_component_master_manager_code_value_tab.py`
- `views/view/component/fws_view_component_master_manager_message_tab.py`
- `views/view/component/fws_view_component_master_manager_tool_tab.py`
- `views/view/fws_view_master_manager.py`
