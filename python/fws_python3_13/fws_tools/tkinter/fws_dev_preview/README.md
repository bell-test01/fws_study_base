# fws_dev_preview

## 概要

`fws_lib` 配下の公開モジュールを AST 解析して仕様情報（クラス・メソッド・引数・Docstring・実行例）を表示し、`fws_lib/demos/` のライブデモを実行・プレビューできる開発支援ツールです。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. 依存共通ライブラリ: `fws_lib`

## 構成

```text
fws_dev_preview/
    __init__.py
    fws_dev_preview.pyw
    README.md
    constant/
        __init__.py
        fws_const_dev_preview.py
    businesses/
        __init__.py
        business/
            __init__.py
            fws_business_ast_parser.py
            fws_business_demo_loader.py
            fws_business_session.py
        entity/
            fws_entity_ast_attribute.py
            fws_entity_ast_class.py
            fws_entity_ast_function.py
            fws_entity_ast_module.py
            fws_entity_ast_parameter.py
            fws_entity_ast_user_action.py
            fws_entity_demo_spec.py
    views/
        __init__.py
        event/
            __init__.py
            fws_event_dev_preview.py
        logic/
            __init__.py
            fws_logic_dev_preview.py
        model/
            fws_model_catalog_tree_node.py
            fws_model_component_detail.py
        view/
            __init__.py
            fws_view_dev_preview.py
    data/
        session.json
    log/
```

## 主な機能

1. `fws_lib` 配下のモジュール（`demos/` および `__init__.py` を除く）の AST 解析と階層ツリー一覧表示
1. 選択モジュールの詳細仕様（Docstring・公開メンバー・引数・戻り値・実行例）の表示
1. `fws_lib/demos/` 配下の対応デモスクリプトの動的ロードとライブプレビュー実行
1. ウィンドウサイズやペイン分割位置などの `data/session.json` 保存・復元

## 起動方法

1. リポジトリの `fws_python3_13/fws_tools/tkinter/fws_dev_preview/fws_dev_preview.pyw` をダブルクリック、または以下のコマンドで起動します。

```text
python fws_python3_13/fws_tools/tkinter/fws_dev_preview/fws_dev_preview.pyw
```
