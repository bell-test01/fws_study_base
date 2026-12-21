# fws_dev_preview (fws_lib 部品カタログ・仕様ビューア)

## 概要

`fws_dev_preview` は、`fws_lib` をはじめとする Python ソースディレクトリを AST（抽象構文木）で解析し、モジュール・クラス・関数・Docstring の API 仕様と、対応するライブデモ（`*_demo.py`）の実行・抽出コードを「1部品1表示」で同時に確認できる Tkinter デスクトップアプリケーションです。

## 構成

本アプリケーションは以下の MVC + Business / Entity 分離構造で構成されます：

* **`fws_dev_preview.pyw`**: アプリケーション起動エントリポイント。
* **`constant/`**: バージョン、アプリ名、AST 除外ディレクトリ（`demos` 含む）、セッション既定値、初期化処理。
* **`businesses/`**: GUI 非依存の AST 解析エンジン（`FwsBusinessAstParser`）、デモ解決・コード自動抽出（`FwsBusinessDemoLoader`）、セッション永続化（`FwsBusinessSession`）、および各種イミュータブル `Entity`。
* **`views/`**: ViewModel（`model/`）、Entity 変換・API 仕様フォーマット（`logic/`）、メイン画面・動的デモステージ（`view/`）、イベントハンドラ（`event/`）。
* **`data/`**: `session.json`（ウィンドウ幅高さ・前回対象ソースパス）格納ディレクトリ。
* **`docs_fws_dev_preview/`**: 仕様書、セッション引継ぎ書、解決済みアーカイブ、実装計画書。

## 起動方法

```powershell
python fws_python3_13/fws_apps/tkinter/fws_dev_preview/fws_dev_preview.pyw
```

## バージョン別更新ファイル履歴

バージョンごとに新規作成・更新したファイル一覧を記録します（今後のバージョンアップ時は新しいバージョン見出しを追記してください）。

### 1.1.1.0

- `README.md`
- `constant/fws_const_dev_preview.py`
- `docs_fws_dev_preview/01_architecture_and_spec.md`
- `docs_fws_dev_preview/02_active_tasks_and_handover.md`
- `docs_fws_dev_preview/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_dev_preview.py`

### 1.1.0.0

- `README.md`
- `businesses/business/fws_business_ast_parser.py`
- `businesses/entity/fws_entity_ast_class.py`
- `businesses/entity/fws_entity_ast_function.py`
- `constant/fws_const_dev_preview.py`
- `docs_fws_dev_preview/01_architecture_and_spec.md`
- `docs_fws_dev_preview/02_active_tasks_and_handover.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_dev_preview.py`
- `views/logic/fws_logic_dev_preview.py`
- `views/model/fws_model_catalog_tree_node.py`
- `views/model/fws_model_component_detail.py`
- `views/view/fws_view_dev_preview.py`

### 1.0.0.1

- `README.md`
- `businesses/business/fws_business_ast_parser.py`
- `businesses/business/fws_business_demo_loader.py`
- `businesses/business/fws_business_session.py`
- `constant/fws_const_dev_preview.py`
- `docs_fws_dev_preview/01_architecture_and_spec.md`
- `docs_fws_dev_preview/02_active_tasks_and_handover.md`
- `git_structure.txt`
- `views/event/fws_event_dev_preview.py`
- `views/logic/fws_logic_dev_preview.py`
- `views/view/fws_view_dev_preview.py`

### 1.0.0.0

- `README.md`
- `__init__.py`
- `businesses/__init__.py`
- `businesses/business/__init__.py`
- `businesses/business/fws_business_ast_parser.py`
- `businesses/business/fws_business_demo_loader.py`
- `businesses/business/fws_business_session.py`
- `businesses/entity/fws_entity_ast_attribute.py`
- `businesses/entity/fws_entity_ast_class.py`
- `businesses/entity/fws_entity_ast_function.py`
- `businesses/entity/fws_entity_ast_module.py`
- `businesses/entity/fws_entity_ast_parameter.py`
- `businesses/entity/fws_entity_ast_user_action.py`
- `businesses/entity/fws_entity_demo_spec.py`
- `constant/__init__.py`
- `constant/fws_const_dev_preview.py`
- `data/.gitkeep`
- `docs_fws_dev_preview/01_architecture_and_spec.md`
- `docs_fws_dev_preview/02_active_tasks_and_handover.md`
- `docs_fws_dev_preview/03_resolved_archive.md`
- `docs_fws_dev_preview/implementation_plan.md`
- `fws_dev_preview.pyw`
- `git_structure.txt`
- `log/.gitkeep`
- `views/__init__.py`
- `views/event/__init__.py`
- `views/event/fws_event_dev_preview.py`
- `views/logic/__init__.py`
- `views/logic/fws_logic_dev_preview.py`
- `views/model/fws_model_catalog_tree_node.py`
- `views/model/fws_model_component_detail.py`
- `views/view/__init__.py`
- `views/view/fws_view_dev_preview.py`
