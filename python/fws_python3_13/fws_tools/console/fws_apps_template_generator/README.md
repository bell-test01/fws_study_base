# fws_apps_template_generator

## 概要

FWS アプリケーション・ツール・`fws_lib` の初期ディレクトリ作成および `git_source` バンドルからの同期・展開を行う対話型コンソールツールです。

## 前提環境

1. OS: Windows
1. Python: 3.13.x（外部ライブラリ不要、標準ライブラリのみ）
1. `fws_lib` 非依存: `fws_lib` 自体の初期展開・同期更新を安全に行うため、`fws_lib` に依存せず単独で動作します。

## 構成

```text
fws_apps_template_generator/
    fws_apps_template_generator.py
    README.md
    constant/
        fws_apps_template_generator_const.py
    core/
        fws_git_source_bundle_core.py
    output/
        tmp/
```

## 起動方法

1. 以下のコマンドで対話メニューを起動します。

```text
python fws_python3_13/fws_tools/console/fws_apps_template_generator/fws_apps_template_generator.py
```

## 使い方（対話メニュー）

起動後に以下のメニューが表示されます。

1. `1: 初期ディレクトリ作成`
    1. ルートディレクトリパスと対象種別（1〜5）を入力します。
    1. 対象種別 `1`〜`4` の場合はアプリ名またはツール名を入力します。
    1. 対象ワークスペースの標準ディレクトリ構成を作成し、作成結果を表示します。
1. `2: アプリファイル同期・展開`
    1. ルートディレクトリパスと対象種別（1〜5）、必要に応じてアプリ名またはツール名を入力します。
    1. `git_source` バンドルから対象ディレクトリへファイルを同期・展開し、削除・作成・更新・スキップ件数を表示します。
    1. 同期時のバックアップは `output/tmp/` 配下に一時退避されます。
1. `0: 終了`
    1. ツールを終了します。

## 対象種別一覧

1. `1: 業務 console アプリ (fws_apps/console/<app_name>)`
1. `2: 業務 tkinter アプリ (fws_apps/tkinter/<app_name>)`
1. `3: ツール console (fws_tools/console/<tool_name>)`
1. `4: ツール tkinter (fws_tools/tkinter/<tool_name>)`
1. `5: fws_lib (fws_lib)`
