"""
Summary:
    FWSアプリテンプレートジェネレータのエントリポイントモジュール。
Description:
    コマンドライン引数をパースし、FwsAppsTemplateGeneratorCore および
    FwsGitSourceBundleCore を呼び出して、テンプレート生成や git_source の出力・展開を行います。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    2.1.0.0
"""
import argparse
import sys

from constant import fws_apps_template_generator_const as const
from core import fws_apps_template_generator_core
from core import fws_git_source_bundle_core


def main() -> None:
    """
    Summary:
        fws_apps_template_generator のエントリポイントメソッド。
    Description:
        コマンドライン引数をパースし、ソースバンドルの出力/展開、構造定義ファイルからの空構成生成、
        または GUI/CLI テンプレートからの新規アプリ生成を実行します。
    Args:
        None
    Returns:
        None - 戻り値なし。
    """
    description_text: str = (
        "=========================================\n"
        f" FWS Apps Template Generator v{const.APP_VERSION}\n"
        "=========================================\n"
        "fwsプロジェクトのファイル構成生成と git_source バンドルの出力・展開を行うツールです。\n"
        "GUI/CLI テンプレート展開、git_structure.txt からの空構成生成、\n"
        "および git_source 分割バンドルの生成・整合性検証付き展開をサポートします。"
    )
    epilog_text: str = (
        "【使用例】\n"
        "  # 対象フォルダから git_structure.txt と git_source/ を生成する場合\n"
        "  python fws_apps_template_generator.py -e -p ./target_app\n\n"
        "  # git_source/ からローカルフォルダへソースを一括展開する場合（git_structure.txt 突合あり）\n"
        "  python fws_apps_template_generator.py -s ./git_source -p ./target_app -f ./git_structure.txt\n\n"
        "  # GUIテンプレートを使ってアプリを生成する場合\n"
        "  python fws_apps_template_generator.py -p ./my_new_app -n my_new_app\n\n"
        "  # CLIテンプレートを使ってアプリを生成する場合\n"
        "  python fws_apps_template_generator.py -p ./my_cli_app -n my_cli_app -t cli\n\n"
        "  # git_structure.txt から空構成のみを生成する場合\n"
        "  python fws_apps_template_generator.py -p ./custom_app -f ./git_structure.txt"
    )

    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description=description_text,
        epilog=epilog_text,
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument("-p", "--path", help="出力先（または対象）ディレクトリのルートパス")
    parser.add_argument("-n", "--app-name", help="アプリケーション名（例: fws_sample_app）")
    parser.add_argument(
        "-f",
        "--file",
        help="読み込む構造定義ファイル (git_structure.txt 等。--source 併用時は突合検証に使用)",
    )
    parser.add_argument(
        "-t",
        "--type",
        choices=["gui", "cli"],
        help="生成するテンプレートの種類 (デフォルト: gui)",
    )
    parser.add_argument(
        "-e",
        "--export-source",
        action="store_true",
        help="-p の対象ディレクトリから git_structure.txt と git_source/ を生成",
    )
    parser.add_argument(
        "-s",
        "--source",
        help="展開元の git_source/ フォルダまたは git_source_*.txt ファイルパス（-p へ展開）",
    )
    parser.add_argument(
        "--max-kb",
        type=int,
        default=const.GIT_SOURCE_DEFAULT_MAX_KB,
        help=f"--export-source 時の分割上限サイズ（KB、既定: {const.GIT_SOURCE_DEFAULT_MAX_KB}）",
    )
    parser.add_argument(
        "--no-pause",
        action="store_true",
        help="終了時の Enter キー待ちをスキップ",
    )

    args: argparse.Namespace = parser.parse_args()
    no_pause: bool = args.no_pause

    # すべての入力検証およびコア処理例外を最上位で捕捉し、標準エラー出力へ通知する
    try:
        out_path_str: str | None = args.path
        app_name_str: str | None = args.app_name
        template_type: str | None = args.type
        structure_file: str | None = args.file
        export_source: bool = args.export_source
        source_path: str | None = args.source
        max_kb: int = args.max_kb

        # CLI 引数の矛盾組み合わせを検証
        if export_source and (source_path or structure_file or template_type or app_name_str):
            raise ValueError(
                "--export-source は --source, --file, --type, --app-name と併用できません。"
            )
        if source_path and (template_type or app_name_str):
            raise ValueError("--source は --type, --app-name と併用できません。")
        if structure_file and not source_path and (template_type or app_name_str):
            raise ValueError("--file 単体実行時は --type, --app-name と併用できません。")

        # 実質すべてのCLI引数が未指定のときのみ対話モードの4択メニューを表示する
        if (
            not export_source
            and not source_path
            and not structure_file
            and not template_type
            and not out_path_str
            and not app_name_str
        ):
            print("実行モードを選択してください:")
            print("  1: git_source からソース一括展開（ローカル反映）")
            print("  2: git_structure.txt + git_source を生成（Git更新用）")
            print("  3: git_structure.txt から空ファイル構成のみ生成")
            print("  4: GUI / CLI テンプレートから新規アプリ生成")
            menu_choice: str = input("番号を入力してください (1-4): ").strip()

            if menu_choice == "1":
                source_path = input(
                    "展開元の git_source フォルダまたは git_source_*.txt のパスを入力してください: "
                ).strip(' "\'')
                if not source_path:
                    raise ValueError("展開元パスは必須です。")
                out_path_str = input(
                    "展開先ディレクトリのルートパスを入力してください: "
                ).strip(' "\'')
                structure_input: str = input(
                    "突合用の git_structure.txt パスを入力してください（省略する場合は空Enter）: "
                ).strip(' "\'')
                if structure_input:
                    structure_file = structure_input
            elif menu_choice == "2":
                export_source = True
                out_path_str = input(
                    "生成対象ディレクトリのルートパスを入力してください: "
                ).strip(' "\'')
            elif menu_choice == "3":
                structure_file = input(
                    "読み込む構造定義ファイル (git_structure.txt 等) のパスを入力してください: "
                ).strip(' "\'')
                if not structure_file:
                    raise ValueError("構造定義ファイルのパスは必須です。")
                out_path_str = input(
                    "出力先ディレクトリのルートパスを入力してください: "
                ).strip(' "\'')
            elif menu_choice == "4":
                mode: str = input(
                    "テンプレート種別を選択してください (1: GUIテンプレート, 2: CLIテンプレート): "
                ).strip()
                if mode == "2":
                    template_type = "cli"
                else:
                    if mode != "1":
                        print("無効な選択です。デフォルトのGUIテンプレートを使用します。")
                    template_type = "gui"
                out_path_str = input(
                    "出力先ディレクトリのルートパスを入力してください: "
                ).strip(' "\'')
                app_name_str = input(
                    "アプリケーション名を入力してください（例: fws_sample_app）: "
                ).strip()
            else:
                raise ValueError(f"無効なメニュー選択です: {menu_choice}")

        if export_source:
            if not out_path_str:
                raise ValueError("対象ディレクトリ (-p/--path) は必須です。")

            fws_git_source_bundle_core_obj: fws_git_source_bundle_core.FwsGitSourceBundleCore = (
                fws_git_source_bundle_core.FwsGitSourceBundleCore()
            )
            fws_git_source_bundle_core_obj.export_git_source(
                target_dir=out_path_str,
                max_part_kb=max_kb,
            )
        elif source_path:
            if not out_path_str:
                raise ValueError("展開先ディレクトリ (-p/--path) は必須です。")

            fws_git_source_bundle_core_obj = (
                fws_git_source_bundle_core.FwsGitSourceBundleCore()
            )
            fws_git_source_bundle_core_obj.import_git_source(
                source_path=source_path,
                output_dir=out_path_str,
                structure_file=structure_file,
            )
        elif structure_file:
            if not out_path_str:
                raise ValueError("出力先ディレクトリ (-p/--path) は必須です。")

            fws_apps_template_generator_core_obj: fws_apps_template_generator_core.FwsAppsTemplateGeneratorCore = (
                fws_apps_template_generator_core.FwsAppsTemplateGeneratorCore(
                    output_path=out_path_str,
                )
            )
            fws_apps_template_generator_core_obj.generate_from_structure_file(
                structure_file
            )
            print("Generation completed successfully.")
        else:
            if not out_path_str or not app_name_str:
                raise ValueError(
                    "テンプレート生成には出力先ディレクトリ (-p/--path) とアプリケーション名 (-n/--app-name) が必須です。"
                )

            fws_apps_template_generator_core_obj = (
                fws_apps_template_generator_core.FwsAppsTemplateGeneratorCore(
                    output_path=out_path_str,
                    app_name=app_name_str,
                    template_type=template_type or "gui",
                )
            )
            fws_apps_template_generator_core_obj.generate_from_template()
            print("Generation completed successfully.")

        if not no_pause:
            input("\n処理が完了しました。Enterキーを押して終了してください...")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if not no_pause:
            input("\nエラーが発生しました。Enterキーを押して終了してください...")
        sys.exit(1)


if __name__ == "__main__":
    main()
