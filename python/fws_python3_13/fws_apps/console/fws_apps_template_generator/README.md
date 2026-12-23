# fws_apps_template_generator

## 概要
`fws_apps_template_generator` は、fwsプロジェクト配下のアプリケーション（`fws_apps/console/<app_name>`、`fws_apps/tkinter/<app_name>`）および共通ライブラリ（`fws_lib`）の初期ワークスペース作成と、`git_structure.txt` / `git_source/git_source_*.txt` を用いた同期・展開を行う対話型コンソールアプリです。

## 使い方

```powershell
python fws_apps_template_generator.py
```

起動すると、`0` を選択するまで以下のメインメニューを繰り返し表示します。

- `1: 初期ディレクトリ作成`
  ルートディレクトリ・対象種別（`1: console` / `2: tkinter` / `3: fws_lib`）・アプリ名（`1` / `2` のみ）を入力し、対象ディレクトリ、`git_structure.txt`、`git_source/`、`git_source/git_source_01.txt` を非上書きで作成して `[Created]` / `[Skipped]` を表示します。
- `2: アプリファイル同期・展開`
  `git_structure.txt` と `git_source/git_source_*.txt` の整合性および双方向完全一致を検証した上で、一時バックアップ（`output/tmp/`）を作成して不要ファイル・空ディレクトリ削除および差分展開を行います。失敗時はバックアップから自動ロールバックします。
- `0: 終了`
  アプリケーションを終了します。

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
