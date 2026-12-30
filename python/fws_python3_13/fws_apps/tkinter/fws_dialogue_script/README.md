# fws_dialogue_script

## 概要

対人会話（トークスクリプト）と手順実行・結果確認（ランブック）の両用途に対応し、`→`（実行・発話）と `←`（返答・結果）のシーケンスを **横 3 ペインの 1 画面完結レイアウト** で管理・実行記録できる Tkinter デスクトップアプリケーションです。

台本（テンプレート）と実行記録（セッション）を分離し、実行中のイレギュラー対応に伴う**流動的な行挿入**と、返答条件に応じた**2 パターンのスクリプト切替（後続ルート切替／途中差し込み）**に対応しています。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. 依存共通ライブラリ: `fws_lib`（ツール ID: `T0010`）

## アーキテクチャと構成

`fws_work_log` と同じく `Logic` 層を持たない 3 層構成（`Event → Business → DAO`）で設計しています。層間のデータ受け渡しは `dict` と `constant/fws_types_dialogue_script.py` の `TypedDict` で統一しています。

```text
fws_dialogue_script/
    fws_dialogue_script.pyw
    README.md
    constant/
        fws_const_dialogue_script.py
        fws_types_dialogue_script.py
    data/
        init_db.sql
        session.json
    businesses/
        business/
            fws_business_dialogue_script.py
            fws_business_dialogue_session.py
        database_access/
            fws_database_access_dialogue_script.py
            fws_database_access_dialogue_session.py
    views/
        event/
            fws_event_dialogue_script.py
        view/
            fws_view_dialogue_script.py
            component/
                fws_view_component_dialogue_branch_pane.py
                fws_view_component_dialogue_script_catalog_pane.py
                fws_view_component_dialogue_sequence_pane.py
                fws_view_component_dialogue_session_list_pane.py
                fws_view_component_dialogue_step_detail_pane.py
    log/
        fws_dialogue_script.log
```

## 主な画面構成と機能

1. 上部ウィンドウ制御バー（最前面固定・透過度調整・ダークモード・文字サイズ切替）
1. **左ペイン（上下分割）**
    1. 上段: 台本一覧（キーワードAND検索・カテゴリ絞り込み・新規台本・実行開始・複製・削除）
    1. 下段: 実行記録（セッション）一覧（キーワードAND検索・状態フィルタ・空で開始・削除）
1. **中央ペイン（シーケンス本体：台本編集／実行モード自動切替）**
    1. 台本編集ヘッダ（台本名・分類・用途［共通／会話／手順］・説明・保存・実行開始）
    1. 実行ヘッダ（記録名・分類・状態［進行中／完了／中断］・進捗・保存・テキストコピー）
    1. 流動的ステップ操作バー（`+ → 実行/発話` / `+ ← 返答/結果` / `+ ◆ メモ` / `上に挿入` / `↑` / `↓` / `行削除` / 実行時は `✓ 完了して次へ`・`スキップ`）
    1. 6 列シーケンス一覧テーブル（`#`, `状態/分岐`, `→ 実行・発話`, `方向`, `← 返答・結果`, `分岐 / 記録`、ドラッグ並び替え対応、ライト／ダーク両対応の色分けタグ）
1. **右ペイン（上下分割）**
    1. 上段: 選択中ステップ詳細編集（方向・見出し・本文、実行時は状態・時刻・実返答・出典/適用済み情報。本文／実返答欄で `Ctrl+;` 日付挿入・`Ctrl+:` / `Ctrl+Shift+;` 時刻挿入対応）
    1. 下段: 分岐条件管理（台本編集時：後続切替／途中差込ルールの CRUD）／スクリプト切替実行（実行時：定義済み分岐の適用・ダブルクリック即適用・任意台本のアドホック途中差込／後続切替）
1. 下部ステータスバー（保存・削除・切替・検索件数・警告の通知）
1. ショートカットキー
    1. `Ctrl+S`: フォーカス中のペインに応じて台本／セッション／ステップ詳細／分岐条件を保存
    1. `Ctrl+Alt+N`: フォーカス中のペインに応じて新規台本／新規条件／空セッション開始
    1. `Ctrl+Alt+F5`: 共通マスタ・テーマ・フォント・候補・台本一覧・実行記録一覧の再読み込み
    1. `Ctrl+;` / `Ctrl+:`（`Ctrl+Shift+;`）: 本文／実返答欄のカーソル位置へ現在日付／時刻を挿入
1. ウィンドウサイズ・制御バー状態・横 3 分割および左右ペイン上下サッシュ位置の `data/session.json` 自動保存・復元

## データベース構成

データベースファイルはモノレポ共通の `db/` 配下に格納します。

1. ローカル DB: `db/fws_dialogue_script.db`（6 テーブル）
    1. `dialogue_scripts`
    1. `dialogue_script_steps`
    1. `dialogue_script_branches`
    1. `dialogue_sessions`
    1. `dialogue_session_steps`
    1. `dialogue_session_step_branches`
1. マスタ DB
    1. `db/fws_master_common.db`（共通マスタ、`T0010` のウィンドウ設定・既定カテゴリ候補・メッセージ）

## 起動方法

1. リポジトリの `fws_python3_13/fws_apps/tkinter/fws_dialogue_script/fws_dialogue_script.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_apps/tkinter/fws_dialogue_script/fws_dialogue_script.pyw
```
