# fws_manual_sheet

固定列・行ヘッダ付きの単一 Excel 方眼紙型の手順書管理・実行記録デスクトップアプリケーションです。
右方向へのズラし配置によって階層構造を表現し、原本（`TEMPLATE`）の作成・管理および原本を複製した実行記録（`EXECUTION`）の `UPDATE` 上書き保存および複数行メモ管理を SQLite 上で行います。

## 構成

1. `fws_manual_sheet.pyw`: エントリーポイント
1. `constant/fws_const_manual_sheet.py`: 定数・バージョン定義（`APP_VERSION: str = "0.8.2.0"`）
1. `views/view/fws_view_manual_sheet.py`: Tkinter GUI 定義（`FwsViewManualSheet`）
1. `views/view/component/fws_view_component_manual_sheet_grid.py`: 方眼紙グリッドコンポーネント（`FwsViewComponentManualSheetGrid`）
1. `views/view/component/fws_view_component_workflow_canvas.py`: ワークフローキャンバスコンポーネント（`FwsViewComponentWorkflowCanvas`）
1. `views/event/fws_event_manual_sheet.py`: UI イベント処理・セル編集制御
1. `businesses/business/fws_business_manual_sheet.py`: ビジネスロジック・セッション管理
1. `businesses/database_access/fws_database_access_manual_sheet.py`: SQLite データアクセス
1. `data/init_db.sql`: SQLite テーブル初期化 DDL
1. `docs_fws_manual_sheet/`: 仕様書・タスク引継ぎ・アーカイブドキュメント

## 起動コマンド

```powershell
python fws_python3_13/fws_apps/tkinter/fws_manual_sheet/fws_manual_sheet.pyw
```

## バージョン別更新ファイル履歴

### 0.8.2.0

1. `constant/fws_const_manual_sheet.py`
1. `views/event/fws_event_manual_sheet.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`
1. `git_source/git_source_01.txt`

### 0.8.1.0

1. `constant/fws_const_manual_sheet.py`
1. `views/view/fws_view_manual_sheet.py`
1. `views/event/fws_event_manual_sheet.py`
1. `views/view/component/fws_view_component_manual_sheet_grid.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`
1. `git_source/git_source_01.txt`

### 0.8.0.0

1. `constant/fws_const_manual_sheet.py`
1. `views/view/component/fws_view_component_workflow_canvas.py`
1. `views/view/fws_view_manual_sheet.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`
1. `git_source/git_source_01.txt`

### 0.7.0.0

1. `fws_manual_sheet.pyw`
1. `constant/fws_const_manual_sheet.py`
1. `data/init_db.sql`
1. `businesses/database_access/fws_database_access_manual_sheet.py`
1. `businesses/business/fws_business_manual_sheet.py`
1. `views/view/component/fws_view_component_manual_sheet_grid.py`
1. `views/view/fws_view_manual_sheet.py`
1. `views/event/fws_event_manual_sheet.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`
1. `git_source/git_source_01.txt`

### 0.6.0.0

1. `constant/fws_const_manual_sheet.py`
1. `views/view/component/fws_view_component_workflow_canvas.py`
1. `views/view/component/fws_view_component_manual_sheet_grid.py`
1. `views/view/fws_view_manual_sheet.py`
1. `views/event/fws_event_manual_sheet.py`
1. `businesses/business/fws_business_manual_sheet.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`
1. `git_source/git_source_01.txt`

### 0.5.0.0

1. `constant/fws_const_manual_sheet.py`
1. `views/view/component/fws_view_component_manual_sheet_grid.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`

### 0.4.0.0

1. `constant/fws_const_manual_sheet.py`
1. `views/view/component/fws_view_component_manual_sheet_grid.py`
1. `README.md`
1. `docs_fws_manual_sheet/01_architecture_and_spec.md`
1. `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
1. `docs_fws_manual_sheet/03_resolved_archive.md`
1. `git_structure.txt`

### 0.3.0.0

- `constant/fws_const_manual_sheet.py`
- `views/view/fws_view_manual_sheet.py`
- `views/view/component/fws_view_component_manual_sheet_grid.py`
- `README.md`
- `docs_fws_manual_sheet/01_architecture_and_spec.md`
- `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
- `docs_fws_manual_sheet/03_resolved_archive.md`
- `git_structure.txt`

### 0.2.1.0

- `constant/fws_const_manual_sheet.py`
- `views/view/component/fws_view_component_manual_sheet_grid.py`
- `README.md`
- `docs_fws_manual_sheet/01_architecture_and_spec.md`
- `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
- `git_structure.txt`

### 0.2.0.0

- `fws_manual_sheet.pyw`
- `constant/fws_const_manual_sheet.py`
- `views/view/fws_view_manual_sheet.py`
- `views/view/component/fws_view_component_manual_sheet_grid.py`
- `views/event/fws_event_manual_sheet.py`

### 0.1.0.0

- `fws_manual_sheet.pyw`
- `constant/fws_const_manual_sheet.py`
- `views/view/fws_view_manual_sheet.py`
- `views/event/fws_event_manual_sheet.py`
- `businesses/database_access/fws_database_access_manual_sheet.py`
- `businesses/business/fws_business_manual_sheet.py`
- `data/init_db.sql`
- `README.md`
- `docs_fws_manual_sheet/01_architecture_and_spec.md`
- `docs_fws_manual_sheet/02_active_tasks_and_handover.md`
- `docs_fws_manual_sheet/03_resolved_archive.md`
- `git_structure.txt`
