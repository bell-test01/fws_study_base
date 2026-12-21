# FWS SQLite Viewer

FWS SQLite Viewer は、FWSアーキテクチャ（View / Event / Logic / Businessの完全分離）に基づいて構築された、軽量なSQLiteデータベース閲覧・クエリ実行ツールです。

## 特徴
- **テーブル構造の閲覧**: データベース内のテーブル一覧と、各テーブルのスキーマ（カラム名、データ型、プライマリキー等）を確認できます。
- **複数データベースの常駐・同時管理**: `ATTACH DATABASE` を用いて、複数のSQLiteファイルを1つのツリー上に階層表示し、横断的に管理・クエリ実行が可能です。
- **セッション自動復元**: アプリを終了しても、次回起動時に前回のDB接続状態（メインDBおよびアタッチ済みDBのパス）を自動的に復元します。
- **クエリの実行**: 任意のSQL（SELECT, INSERT, UPDATE, DELETE等）を入力・実行し、結果をデータグリッドで確認できます。
  - **直接データ編集**: クエリ結果のセルをダブルクリックして値を直接編集し、EnterキーでデータベースへUPDATE（保存）することができます。
  - **選択範囲の実行**: テキストをハイライト（選択）して実行することで、特定のクエリのみを素早く実行できます。
  - **複数クエリの一括実行**: セミコロン (`;`) で区切られた複数のSQL文を一度に実行し、エラー時は安全にロールバックします。複数実行時は結果の履歴一覧が別ダイアログでポップアップします。
  - **外部ファイルの一括実行 (source)**: `source <ファイルパス>;` で指定された外部SQLスクリプトを一括実行します。（通常のSQL文との混在・連続実行も可能です）
  - **CSV/TSVファイルの一括インポート**: `load <ファイルパス> into <テーブル名>;` によるインポート機能に加え、テーブル右クリックの「Bulk Insert (CSV/TSV)」から専用ダイアログを開き、高速にデータを取り込むことができます（ヘッダー有無の指定も可能）。
- **テーブル再作成スクリプトの自動生成**: 左ペインのテーブルを右クリックし「Generate Recreate Script」を選択することで、現在のスキーマ情報をもとに一時テーブルを用いた再作成およびデータ移行用スクリプトを自動生成しエディタに挿入します。
- **新規テーブルの作成 (CREATE TABLE)**: 新規テーブル作成ダイアログから、テーブル名・カラム名・データ型・制約等を指定し、CREATE TABLE文を自動生成して実行することができます。
- **オートインデント機能**: SQL入力エリアでは、前行のインデントを引き継ぐオートインデントに対応しています。
- **クリップボード連携**: 
  - テーブル名や単一セルのダブルクリックによる素早いコピー。
  - `Ctrl + C` による複数行のTSV一括コピー。
  - `Ctrl + Shift + C` によるカラム名（ヘッダー）を含めたTSV一括コピー。
- **堅牢なアーキテクチャ**: FWSアーキテクチャに則り、メイン画面だけでなく子画面（ダイアログ等）においても画面レイアウト（UI）とイベント処理、ビジネスロジックが完全に分離されており、単体テスト（自動テスト）による品質保証が行われています。

## 前提条件
- Python 3.13 以上
- 外部ライブラリ（pip install）は不要です。すべてPython標準ライブラリ（`tkinter`, `sqlite3`, `unittest`等）で動作します。

## 開発とテスト
当プロジェクトは品質保証のため単体テストを完備しています。テストは以下のスクリプトでシナリオ順（1〜32）に実行・確認できます。
```powershell
python fws_apps/tkinter/fws_sqlite_viewer/tests/run_all_tests.py
```

## 起動方法
プロジェクトルート（`fws_python3_13`）から、以下のコマンドを実行するか、直接ファイルをダブルクリックして起動します。

```powershell
python fws_apps/tkinter/fws_sqlite_viewer/fws_sqlite_viewer.pyw
```
※拡張子が `.pyw` になっているため、コマンドプロンプトの黒い窓を残さずにGUIアプリとして起動します。

## 使い方
1. **データベースを開く**
    - 画面上部の「Open DB」ボタンをクリックし、閲覧したい `.db` や `.sqlite` ファイルを選択します。
    - または、直接テキストボックスにパスを入力してEnterキーを押します。
1. **テーブルとスキーマの確認**
    - 左側のリストにテーブル一覧が表示されます。
    - テーブル名をクリックすると、右上のパネルにそのテーブルの構造（スキーマ）が表示され、同時に「全件取得（SELECT *）」のクエリがSQL入力エリアに自動セットされます。
1. **SQLの実行**
    - 画面中央のテキストボックスにSQLを記述し、「Run Query」ボタン（または `Alt + X`）を押すと、結果が下部のデータグリッドに表示されます。

## 更新履歴
- **v1.5.0.0 (2026/09/22)**: CSV/TSVファイルのバルクインサート機能を専用ダイアログから実行できるよう追加し、関連するアーキテクチャの責務分離（リファクタリング）を実施。
- **v1.4.0.0 (2026/09/22)**: CREATE TABLEの自動生成・実行ダイアログ機能を追加し、同時にアーキテクチャの責務分離（1:1:1）を担保するリファクタリングを実施。
- **v1.3.0.1 (2026/09/22)**: イベントメソッド（クエリ実行・インライン編集等）のロジック切り出しによるアーキテクチャの整理・リファクタリングを実施。
- **v1.3.0.0 (2026/09/22)**: クエリ結果グリッドからの直接データ編集機能追加およびUIレイアウトの修正。
- **v1.2.3.0 (2026/09/22)**: データベースアタッチ時、ファイルパスからの安全なエイリアス自動生成機能を実装。また、同一DBファイルの二重アタッチを防止するパスバリデーションを追加し、セッション復元時のエラー耐性を向上。
- **v1.2.2.0 (2026/09/22)**: テーブル再作成スクリプト自動生成において、`sqlite_master`から直接DDLを取得する方式に変更し、UNIQUE制約・インデックス・トリガー等の完全復元に対応。また、別名アタッチ時のスクリプトにエイリアス名が自動付与されるよう改善。
- **v1.2.1.0 (2026/09/22)**: ステータスバーの一時的なフラッシュアウト機能（メッセージ自動クリア）を追加し、UI設定値の定数化リファクタリングを実施。
- **v1.2.0.0 (2026/09/22)**: テーブルを右クリックして「テーブル再作成・データ移行スクリプト」を自動生成する機能を追加。
- **v1.1.0.0 (2026/09/22)**: 左ペインの Tables ツリーを階層化（Tables/Views）し、クエリ実行後のリフレッシュ仕様を統一。また、プロジェクト規約に「モジュール参照のカプセル化」を追加し、Event層等でのアーキテクチャ参照越権を完全に排除するリファクタリングを実施。
- **v1.0.0.2 (2026/09/21)**: スキーマ詳細ペインのタイトルへ「スキーマ名.テーブル名」を動的表示する機能を追加。また、タイトルやテーブルツリーのダブルクリックで「スキーマ名.テーブル名」をクリップボードにコピーする機能を実装。
- **v1.0.0.1 (2026/09/21)**: プロジェクトのコーディング規約違反箇所を一掃するリファクタリングを実施。
- **v1.0.0.0 (2026/09/21)**: 初回リリース、バージョン管理導入。

## バージョン別更新ファイル履歴

### 3.0.1.0
- `README.md`
- `constant/fws_const_sqlite_viewer.py`
- `docs_fws_sqlite_viewer/01_architecture_and_spec.md`
- `docs_fws_sqlite_viewer/02_active_tasks_and_handover.md`
- `docs_fws_sqlite_viewer/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`
- `views/event/fws_event_sqlite_viewer.py`

### 3.0.0.0
- `README.md`
- `constant/fws_const_sqlite_viewer.py`
- `data/init_db_data.sql`
- `docs_fws_sqlite_viewer/01_architecture_and_spec.md`
- `docs_fws_sqlite_viewer/02_active_tasks_and_handover.md`
- `docs_fws_sqlite_viewer/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`

### 2.3.0.0
- `README.md`
- `constant/fws_const_sqlite_viewer.py`
- `data/init_db_data.sql`
- `docs_fws_sqlite_viewer/01_architecture_and_spec.md`
- `docs_fws_sqlite_viewer/02_active_tasks_and_handover.md`
- `docs_fws_sqlite_viewer/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`

### 2.2.0.0
- `README.md`
- `constant/fws_const_sqlite_viewer.py`
- `data/init_db_data.sql`
- `docs_fws_sqlite_viewer/01_architecture_and_spec.md`
- `docs_fws_sqlite_viewer/02_active_tasks_and_handover.md`
- `docs_fws_sqlite_viewer/03_resolved_archive.md`
- `git_source/git_source_01.txt`
- `git_structure.txt`

### 2.1.0.2
- `constant/fws_const_sqlite_viewer.py`
- `businesses/business/fws_business_sqlite_viewer.py`
- `businesses/database_access/fws_database_access_sqlite_viewer_database.py`
- `views/logic/fws_logic_sqlite_viewer.py`
- `views/logic/fws_logic_sqlite_viewer_bulk_insert.py`
- `views/logic/fws_logic_sqlite_viewer_create_table.py`
- `views/logic/fws_logic_sqlite_viewer_insert_row.py`
- `views/view/fws_view_sqlite_viewer.py`
- `views/view/fws_view_sqlite_viewer_bulk_insert.py`
- `views/view/fws_view_sqlite_viewer_create_table.py`
- `views/view/fws_view_sqlite_viewer_history.py`
- `views/view/fws_view_sqlite_viewer_insert_row.py`
- `views/event/fws_event_sqlite_viewer.py`
- `views/event/fws_event_sqlite_viewer_bulk_insert.py`
- `views/event/fws_event_sqlite_viewer_create_table.py`
- `views/event/fws_event_sqlite_viewer_insert_row.py`
- `docs_fws_sqlite_viewer/01_architecture_and_spec.md`
- `docs_fws_sqlite_viewer/02_active_tasks_and_handover.md`
- `docs_fws_sqlite_viewer/03_resolved_archive.md`
- `README.md`
- `git_structure.txt`
