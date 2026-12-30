# fws_work_log

## 概要

仕事中の行動記録（行動タグ・日付・時間・メモ）と、業務でよく使う用語・言葉（業務・タイミング・用語・説明/メモ）を 横 2 ペイン（各ペイン上下分割：上段 検索・一覧 / 下段 登録・編集フォーム）の 1 画面完結レイアウト で一元管理・検索できる Tkinter デスクトップアプリケーションです。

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
            fws_business_work_log_glossary.py
        database_access/
            fws_database_access_work_log.py
            fws_database_access_work_log_glossary.py
    views/
        event/
            fws_event_work_log.py
        view/
            fws_view_work_log.py
            component/
                fws_view_component_work_log_form_pane.py
                fws_view_component_work_log_glossary_form_pane.py
                fws_view_component_work_log_glossary_list_pane.py
                fws_view_component_work_log_list_pane.py
    log/
        fws_work_log.log
```

## 主な画面構成と機能

1. 上部ウィンドウ制御バー（最前面固定・透過度調整・ダークモード・文字サイズ切替）
1. 左ペイン（行動記録 上下分割：上段 検索・一覧 / 下段 登録・編集フォーム）
    1. 上段: 行動タグ・日付期間（開始日〜終了日、「今日」ボタン・「クリア」ボタン）による絞り込み、および行動タグ・日付・時間・メモの 4 列一覧テーブル（列ソート・行選択で下段フォームへ読込）
    1. 下段: 行動タグ（共通マスタ既定タグ＋過去登録タグの部分一致絞り込みコンボボックス、自由入力対応）、日付（`YYYY-MM-DD`・「今日」ボタン）と時間（`HH:MM`・「今」ボタン）の横並び入力欄、およびメモ（複数行・Undo/Redo対応、入力中に Excel 互換の `Ctrl+;` で現在日付挿入 / `Ctrl+:`（US配列は `Ctrl+Shift+;`）で現在時刻挿入に対応）
1. 右ペイン（用語集 上下分割：上段 検索・一覧 / 下段 登録・編集フォーム）
    1. 上段: 半角・全角スペース区切りの横断 AND キーワード検索（インクリメンタル検索＋Enter即時検索）・業務絞り込み・タイミング絞り込み・4 列一覧テーブル
    1. 下段: 業務・タイミング（過去登録候補補完コンボボックス）・用語・よく使う言葉（必須）・説明・メモの 4 項目登録・編集フォーム
1. 下部ステータスバー（登録・更新・削除・検索件数・警告の通知）
1. ショートカットキー
    1. `Ctrl+S`: フォーカス中のペイン（行動記録／用語集）の登録／更新
    1. `Ctrl+Alt+N`: フォーカス中のペイン（行動記録／用語集）の新規入力切替
    1. `Ctrl+Alt+F5`: 共通マスタ・テーマ・フォント・全ペインの候補および一覧の再読み込み
    1. `Ctrl+;`（左下ペイン メモ欄）: カーソル位置へ現在日付（`YYYY-MM-DD`）を挿入
    1. `Ctrl+:` / `Ctrl+Shift+;`（左下ペイン メモ欄）: カーソル位置へ現在時刻（`HH:MM`）を挿入
1. ウィンドウサイズ・制御バー状態・横 2 分割および左右ペイン上下サッシュ位置の `data/session.json` 自動保存・復元

## データベース構成

データベースファイルはモノレポ共通の `db/` 配下に格納します。

1. ローカル DB: `db/fws_work_log.db`（2 テーブル）
    1. `work_logs`
    1. `glossary_entries`
1. マスタ DB
    1. `db/fws_master_common.db`（共通マスタ、`T0009` のウィンドウ設定・既定行動タグ候補・メッセージ）

## 起動方法

1. リポジトリの `fws_python3_13/fws_apps/tkinter/fws_work_log/fws_work_log.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_apps/tkinter/fws_work_log/fws_work_log.pyw
```
