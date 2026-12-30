# fws_chat_template

## 概要

ネットワーク保守チケットの Description 情報を取り込み、基本情報・対象機器・交換予定パーツ・保守員・時系列タスクカードを一元管理してチャット報告テンプレートを生成する Tkinter デスクトップアプリケーションです。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. 依存共通ライブラリ: `fws_lib`（ツール ID: `T0004`）

## アーキテクチャと構成

`Logic` 層を持たない 3 層構成（`Event → Business → DAO`）で設計しています。データ受け渡しは `dict` と `constant/fws_types_chat_template.py` の `TypedDict` で統一しています。

```text
fws_chat_template/
    fws_chat_template.pyw
    README.md
    constant/
        fws_const_chat_template.py
        fws_types_chat_template.py
    data/
        init_db.sql
        session.json
    businesses/
        business/
            fws_business_chat_template_description_import.py
            fws_business_chat_template_ticket.py
            fws_business_chat_template_timeline.py
        database_access/
            fws_database_access_chat_template_common_reference.py
            fws_database_access_chat_template_ticket.py
            fws_database_access_chat_template_timeline.py
    views/
        event/
            fws_event_chat_template.py
            fws_event_chat_template_description_import.py
            fws_event_chat_template_folder_select.py
        view/
            fws_view_chat_template.py
            fws_view_chat_template_description_import.py
            fws_view_chat_template_folder_select.py
            component/
                fws_view_component_chat_template_*.py
                timeline_card/
                    fws_view_timeline_card_chat_template_*.py
    log/
        fws_chat_template.log
```

## 主な画面構成と機能

1. 左ペイン
    1. 基本情報ヘッダ（チケット番号・緊急度・県域・ビル名・Description取込／保存／削除・ロック解除・チケットURL／作業フォルダリンク）
    1. Description・解析タブ（取込子画面での解析・メイン画面での差分比較と編集切替）
    1. 機器・予備品タブ（対象機器・交換予定パーツ・指定予備品の 3 階層管理、手順書フォルダリンク、オンサイト報告予備品）
    1. 保守員タブ（到着予定日時・事前出発日時・連絡先電話番号・所属／保守員 2 階層）
1. 右ペイン
    1. 時系列タブ（時系列タスク一覧・時系列タスクカードワークスペース［カード追加・並び替え・完了／スキップ制御・注意事項画像表示・報告文生成］）
    1. 設定タブ（フォントサイズ変更・マスタ／設定再読込（F5）・共通マスタ参照設定確認ツリー）

## データベース構成

データベースファイルはモノレポ共通の `db/` 配下に格納します。

1. ローカル DB: `db/fws_chat_template.db`（12 テーブル）
    1. `tickets`
    1. `ticket_devices`
    1. `ticket_planned_parts`
    1. `ticket_r_spares`
    1. `ticket_onsite_spares`
    1. `ticket_onsite_dates`
    1. `ticket_onsite_contacts`
    1. `ticket_onsite_affiliations`
    1. `ticket_onsite_affiliation_members`
    1. `ticket_timeline_tasks`
    1. `ticket_timeline_task_memos`
    1. `ticket_timeline_task_items`
1. マスタ DB
    1. `db/fws_master_r.db`（機器機種・タスクテンプレート・交換パーツ・R 指定予備品マスタ）
    1. `db/fws_master_common.db`（共通マスタ、`T0004` のメッセージ・設定値・画面定数）

## 起動方法

1. リポジトリの `fws_python3_13/fws_apps/tkinter/fws_chat_template/fws_chat_template.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_apps/tkinter/fws_chat_template/fws_chat_template.pyw
```
