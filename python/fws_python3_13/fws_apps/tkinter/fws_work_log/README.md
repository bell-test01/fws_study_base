# fws_work_log

## 概要

仕事中の行動記録（行動タグ・日付・時間・メモ）を素早く登録・編集・一覧表示し、行動タグおよび日付期間で検索・振り返りができる Tkinter デスクトップアプリケーションです。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. 依存共通ライブラリ: `fws_lib`（ツール ID: `T0009`）

## アーキテクチャと構成

`Logic` 層を持たない 3 層構成（`Event → Business → DAO`）で設計しています。層間のデータ受け渡しは `dict` と `constant/fws_types_work_log.py` の `TypedDict` で統一しています。

```text
fws_work_log/
    fws_work_log.pyw
    README.md
    constant/
        fws_const_work_log.py
        fws_types_work_log.py
    data/
        init_db.sql
        session.json
    businesses/
        business/
            fws_business_work_log.py
        database_access/
            fws_database_access_work_log.py
    views/
        event/
            fws_event_work_log.py
        view/
            fws_view_work_log.py
            component/
                fws_view_component_work_log_form_pane.py
                fws_view_component_work_log_list_pane.py
    log/
        fws_work_log.log
```

## 主な画面構成と機能

1. 上部ウィンドウ制御バー（最前面固定・透過度調整・ダークモード・文字サイズ切替）
1. 左ペイン（登録・編集フォーム）
    1. 行動タグ（共通マスタの既定タグ＋過去登録タグの部分一致絞り込みコンボボックス、自由入力対応）
    1. 日付（`YYYY-MM-DD`、「今日」ボタン付き）
    1. 時間（`HH:MM`、「今」ボタン付き）
    1. メモ（スクロール・Undo/Redo 対応の複数行テキスト）
    1. 新規（`Ctrl+Alt+N`）・登録／更新（`Ctrl+S`）・削除・クリア操作
1. 右ペイン（検索バー・行動記録一覧）
    1. 行動タグによる絞り込み（ドロップダウン選択または部分一致入力）
    1. 日付期間（開始日〜終了日、片側のみ指定可、「今日」ボタン・「クリア」ボタン付き）による絞り込み
    1. 行動タグ・日付・時間・メモを並べて表示する一覧テーブル（列ヘッダークリックでソート、行選択で左フォームへ編集読込）
1. 下部ステータスバー（登録・更新・削除・検索件数・警告の通知）
1. `Ctrl+Alt+F5` による共通マスタ・テーマ・フォント・行動タグ候補・一覧の再読み込み
1. ウィンドウサイズ・制御バー状態・サッシュ位置の `data/session.json` 自動保存・復元

## データベース構成

データベースファイルはモノレポ共通の `db/` 配下に格納します。

1. ローカル DB: `db/fws_work_log.db`（1 テーブル）
    1. `work_logs`
1. マスタ DB
    1. `db/fws_master_common.db`（共通マスタ、`T0009` のウィンドウ設定・既定行動タグ候補・メッセージ）

## 起動方法

1. リポジトリの `fws_python3_13/fws_apps/tkinter/fws_work_log/fws_work_log.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_apps/tkinter/fws_work_log/fws_work_log.pyw
```
