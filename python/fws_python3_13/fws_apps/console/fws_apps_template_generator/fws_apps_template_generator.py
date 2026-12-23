"""
Summary:
    FWSアプリテンプレートジェネレータの対話型エントリポイントモジュール。
Description:
    完全対話型メニューから FwsGitSourceBundleCore を呼び出し、
    アプリ用初期ディレクトリ作成および git_source バンドルの同期・展開を実行します。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    3.0.0.0
"""
import sys
from pathlib import Path

from constant import fws_apps_template_generator_const as const
from core import fws_git_source_bundle_core

_APP_DIR: Path = Path(__file__).resolve().parent
"""Path - 本アプリケーションの配置ディレクトリ"""

_BACKUP_ROOT_DIR: Path = _APP_DIR.joinpath(*const.TMP_BACKUP_REL_DIR)
"""Path - 同期処理用の一時バックアップルートディレクトリ"""


def _validate_app_name(app_name: str) -> None:
    """
    Summary:
        Windows ファイルシステム上で安全なアプリ名かを検証します。
    Args:
        app_name: str - 検証対象のアプリ名。
    Returns:
        None - 戻り値なし。
    Raises:
        ValueError: 空文字・禁止文字・制御文字・末尾ピリオド/空白・予約名に該当する場合。
    """
    if not app_name:
        raise ValueError("アプリ名は必須です。")
    if app_name in (".", ".."):
        raise ValueError(f"無効なアプリ名です: {app_name}")
    if any(ch in const.WINDOWS_FORBIDDEN_NAME_CHARS for ch in app_name):
        raise ValueError(f"アプリ名に使用できない文字が含まれています: {app_name}")
    if any(ord(ch) < 32 for ch in app_name):
        raise ValueError(f"アプリ名に制御文字は使用できません: {app_name}")
    if app_name.endswith((".", " ")):
        raise ValueError(
            f"アプリ名の末尾にピリオドまたはスペースは使用できません: {app_name}"
        )
    if app_name.split(".")[0].upper() in const.WINDOWS_RESERVED_NAMES:
        raise ValueError(f"アプリ名に Windows 予約名は使用できません: {app_name}")


def _resolve_target_dir(
    root_dir_str: str,
    app_type_choice: str,
    app_name: str,
) -> Path:
    """
    Summary:
        ルートディレクトリ・アプリ種別・アプリ名から対象ディレクトリ絶対パスを解決します。
    Args:
        root_dir_str: str - ルートディレクトリパス文字列。
        app_type_choice: str - アプリ種別選択値（"1": console, "2": tkinter, "3": fws_lib）。
        app_name: str - アプリ名（"1"/"2" 選択時のみ使用）。
    Returns:
        Path - 解決済みの対象ディレクトリパス。
    Raises:
        ValueError: 入力空・無効な種別・不正なアプリ名・ルート外参照の場合。
        FileNotFoundError: 指定されたルートディレクトリが存在しない場合。
    """
    if not root_dir_str:
        raise ValueError("ルートディレクトリパスは必須です。")

    root_path: Path = Path(root_dir_str).resolve()
    if not root_path.is_dir():
        raise FileNotFoundError(
            f"指定されたルートディレクトリが存在しません: {root_path}"
        )

    if app_type_choice == "3":
        target_path: Path = root_path.joinpath(*const.APP_TYPE_LIB_DIR_PARTS).resolve()
    else:
        if app_type_choice == "1":
            dir_parts: tuple[str, ...] = const.APP_TYPE_CONSOLE_DIR_PARTS
        elif app_type_choice == "2":
            dir_parts = const.APP_TYPE_TKINTER_DIR_PARTS
        else:
            raise ValueError(f"無効な対象種別選択です: {app_type_choice}")

        _validate_app_name(app_name)
        target_path = root_path.joinpath(*dir_parts, app_name).resolve()

    if not target_path.is_relative_to(root_path):
        raise ValueError(
            f"対象ディレクトリがルートディレクトリ外を参照しています: {target_path}"
        )
    return target_path


def _prompt_target_directory() -> Path:
    """
    Summary:
        対話入力から対象アプリ（または fws_lib）のディレクトリパスを取得します。
    Args:
        None
    Returns:
        Path - 検証・解決済みの対象ディレクトリパス。
    """
    root_dir_str: str = input(
        "ルートディレクトリパスを入力してください: "
    ).strip(' "\'')
    print("対象種別を選択してください:")
    print("  1: console アプリ (fws_apps/console/<app_name>)")
    print("  2: tkinter アプリ (fws_apps/tkinter/<app_name>)")
    print("  3: fws_lib (fws_lib)")
    app_type_choice: str = input("番号を入力してください (1-3): ").strip()
    app_name: str = ""
    if app_type_choice in ("1", "2"):
        app_name = input("アプリ名を入力してください (例: fws_sample_app): ").strip()
    return _resolve_target_dir(root_dir_str, app_type_choice, app_name)


def main() -> None:
    """
    Summary:
        fws_apps_template_generator の対話型エントリポイント関数。
    Description:
        0 が選択されるまでメインメニューを繰り返し表示し、
        初期ディレクトリ作成または git_source 同期・展開をコアロジックへ委譲します。
    Args:
        None
    Returns:
        None - 戻り値なし。
    Example:
        main()
    """
    print("=========================================")
    print(f" FWS Apps Template Generator v{const.APP_VERSION}")
    print("=========================================")

    fws_git_source_bundle_core_obj: fws_git_source_bundle_core.FwsGitSourceBundleCore = (
        fws_git_source_bundle_core.FwsGitSourceBundleCore()
    )

    try:
        while True:
            print("\nメニューを選択してください:")
            print("  1: 初期ディレクトリ作成")
            print("  2: アプリファイル同期・展開")
            print("  0: 終了")
            menu_choice: str = input("番号を入力してください (0-2): ").strip()

            if menu_choice == "0":
                print("終了します。")
                break

            try:
                if menu_choice == "1":
                    target_dir: Path = _prompt_target_directory()
                    init_items: list[
                        fws_git_source_bundle_core.FwsWorkspaceInitItem
                    ] = fws_git_source_bundle_core_obj.init_app_workspace(target_dir)
                    print("\n初期ディレクトリ作成結果:")
                    for item in init_items:
                        print(f"  [{item['status']}] {item['path']}")
                elif menu_choice == "2":
                    target_dir = _prompt_target_directory()
                    sync_result: fws_git_source_bundle_core.FwsGitSourceSyncResult = (
                        fws_git_source_bundle_core_obj.sync_app_from_git_source(
                            target_dir=target_dir,
                            backup_root_dir=_BACKUP_ROOT_DIR,
                        )
                    )
                    print("\n同期・展開が完了しました:")
                    print(f"  deleted_files : {sync_result['deleted_files']}")
                    print(f"  deleted_dirs  : {sync_result['deleted_dirs']}")
                    print(f"  created       : {sync_result['created']}")
                    print(f"  updated       : {sync_result['updated']}")
                    print(f"  skipped       : {sync_result['skipped']}")
                else:
                    print(f"Error: 無効なメニュー選択です: {menu_choice}", file=sys.stderr)
            except Exception as e:
                print(f"Error: {e}", file=sys.stderr)
    except (KeyboardInterrupt, EOFError):
        print("\n入力が中断されたため終了します。")


if __name__ == "__main__":
    main()
