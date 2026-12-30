# fws_master_manager

## 概要

全 FWS アプリ・ツールが共有する共通マスタ DB（`db/fws_master_common.db`）の 3 テーブルを GUI で保守・管理するツールです。自ツール自身のメッセージおよび設定値も `tool_id`（`T0001`）として共通マスタ DB から参照するドッグフーディング構成を採用しています。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. 依存共通ライブラリ: `fws_lib`（ツール ID: `T0001`）

## 管理対象テーブル

共通マスタ DB（`db/fws_master_common.db`）のスキーマは `fws_lib/general/sql/init_master_common.sql` で定義されます。起動時に `data/init_db.sql` を適用し、自ツール用の初期データを投入します。

1. `master_tools`: ツールマスタ（ツール ID・コード・名称・説明・適用期間）
1. `master_messages`: メッセージマスタ（ツール ID・メッセージ ID・本文・適用期間）
1. `master_code_value`: 固定値マスタ（ツール ID・コードグループ ID・コード ID・型・値・表示名・表示順・適用期間）

## 構成

```text
fws_master_manager/
    __init__.py
    fws_master_manager.pyw
    README.md
    constant/
        __init__.py
        fws_const_master_manager.py
    data/
        init_db.sql
        session.json
    businesses/
        __init__.py
        business/
            __init__.py
            fws_business_master_manager.py
            fws_business_master_manager_session.py
        database_access/
            __init__.py
            fws_database_access_master_manager_common.py
        entity/
            __init__.py
            fws_entity_master_manager_code_value.py
            fws_entity_master_manager_message.py
            fws_entity_master_manager_tool.py
    views/
        __init__.py
        event/
            __init__.py
            fws_event_master_manager.py
        logic/
            __init__.py
            fws_logic_master_manager.py
        model/
            __init__.py
            fws_model_master_manager_code_value.py
            fws_model_master_manager_message.py
            fws_model_master_manager_tool.py
        view/
            __init__.py
            fws_view_master_manager.py
            component/
                __init__.py
                fws_view_component_master_manager_code_value_tab.py
                fws_view_component_master_manager_message_tab.py
                fws_view_component_master_manager_tool_tab.py
    log/
        fws_master_manager.log
```

## 起動方法

1. リポジトリの `fws_python3_13/fws_tools/tkinter/fws_master_manager/fws_master_manager.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_tools/tkinter/fws_master_manager/fws_master_manager.pyw
```
