# fws_apps_template_generator

## 概要
`fws_apps_template_generator` は、fwsプロジェクトの新規アプリケーション開発用ファイル・ディレクトリ構成を自動生成するコンソールアプリです。
事前に定義された GUI / CLI の標準構成や構造定義ファイル (`git_structure.txt` 等) からの構成展開に加え、`git clone` 不可環境向けの Web コピペ配布用ソースバンドル（`git_source/git_source_*.txt`）の生成（Export）と検証付き展開・差分反映（Import）を行うことができます。

## 使い方

```powershell
# ヘルプと使い方を表示
python fws_apps_template_generator.py -h

# 対話メニュー（4択：GUIテンプレート / CLIテンプレート / 構造定義ファイル展開 / ソースバンドル操作）で実行
python fws_apps_template_generator.py

# 指定したパスにGUIアプリ用のテンプレートを展開する（デフォルト）
python fws_apps_template_generator.py -p ./my_gui_app -n my_gui_app

# 指定したパスにCLIアプリ用のテンプレートを展開する
python fws_apps_template_generator.py -p ./my_cli_app -n my_cli_app -t cli

# 既存の git_structure.txt などの構造定義ファイルを元に展開する
python fws_apps_template_generator.py -p ./custom_app -f ./path/to/git_structure.txt

# 対象アプリ（または fws_lib）から git_structure.txt と git_source/git_source_*.txt を生成する（Export）
python fws_apps_template_generator.py -e ./path/to/target_app --max-kb 400 --no-pause

# git_source フォルダ（または結合テキストファイル）を検証し、対象ディレクトリへ展開・差分反映する（Import）
python fws_apps_template_generator.py -s ./path/to/git_source -p ./target_app -f ./path/to/git_structure.txt --no-pause
```

## 除外設定（.templateignore）
`data/.templateignore` にファイルパターン（ワイルドカード対応）を記述することで、テンプレート展開時に指定したファイルやフォルダの生成を自動的にスキップできます（`git_source`, `__pycache__`, `.git`, `.agent_tmp`, `.venv`, `venv`, `docs_*` 等を除外）。除外されたファイルの親ディレクトリは空フォルダとして作成されます。

詳細は `docs_fws_apps_template_generator/01_architecture_and_spec.md` を参照してください。

## バージョン別更新ファイル履歴

### 2.1.0.0
- `constant/fws_apps_template_generator_const.py`
- `core/fws_apps_template_generator_core.py`
- `core/fws_git_source_bundle_core.py`
- `data/.templateignore`
- `fws_apps_template_generator.py`
- `docs_fws_apps_template_generator/01_architecture_and_spec.md`
- `docs_fws_apps_template_generator/02_active_tasks_and_handover.md`
- `docs_fws_apps_template_generator/03_resolved_archive.md`
- `README.md`
- `git_structure.txt`
- `git_source/git_source_01.txt`

### 2.0.0.1
- `constant/fws_apps_template_generator_const.py`
- `core/fws_apps_template_generator_core.py`
- `fws_apps_template_generator.py`
- `docs_fws_apps_template_generator/01_architecture_and_spec.md`
- `docs_fws_apps_template_generator/02_active_tasks_and_handover.md`
- `docs_fws_apps_template_generator/03_resolved_archive.md`
- `README.md`
