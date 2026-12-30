"""
Summary:
    FWS テンプレートジェネレータの業務ロジックモジュール。
Description:
    コンソール版 FwsGitSourceBundleCore を再利用し、アプリ名バリデーション、
    対象ディレクトリ解決、選択パスからの対象種別・アプリ名判定、存在状態検査、
    初期ディレクトリ作成、git_source 同期・展開、およびセッション読み書きを提供します。
    tkinter に依存せず、GUI 層から独立して動作します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_json

from fws_tools.console.fws_apps_template_generator.constant import (
    fws_apps_template_generator_const,
)
from fws_tools.console.fws_apps_template_generator.core import fws_git_source_bundle_core
from fws_tools.tkinter.fws_template_generator.constant import fws_const_template_generator
from fws_tools.tkinter.fws_template_generator.constant import fws_types_template_generator
#endregion


#region classes
class FwsBusinessTemplateGenerator:
    """
    Summary:
        テンプレート生成・同期展開およびセッション永続化を担う業務ロジッククラス。
    Description:
        FwsGitSourceBundleCore へ初期ワークスペース作成と同期展開を委譲しつつ、
        対象パス解決・妥当性検証・状態検査・セッション JSON 操作を統括します。
    Example:
        fws_business_template_generator_obj = FwsBusinessTemplateGenerator()
        # -> <FwsBusinessTemplateGenerator object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジックインスタンスとバンドル操作コアを初期化します。
        Description:
            コンソール版コアロジック（FwsGitSourceBundleCore）を内部インスタンスとして生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_template_generator_obj = FwsBusinessTemplateGenerator()
            # -> <FwsBusinessTemplateGenerator object>
        """
        self._fws_git_source_bundle_core_obj: fws_git_source_bundle_core.FwsGitSourceBundleCore = (
            fws_git_source_bundle_core.FwsGitSourceBundleCore()
        )
        """fws_git_source_bundle_core.FwsGitSourceBundleCore - バンドル作成・同期展開コア"""
    #endregion

    #region Public Methods
    def validate_app_name(self, app_name: str) -> None:
        """
        Summary:
            Windows ファイルシステム上で安全なアプリ名かを検証します。
        Description:
            コンソール版 _validate_app_name と同一基準で、空文字・ドット参照・禁止文字・
            制御文字・末尾ピリオド/空白・Windows 予約デバイス名を検査します。
        Args:
            app_name: str - 検証対象のアプリ名。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError - 空文字・禁止文字・制御文字・末尾ピリオド/空白・予約名に該当する場合。
        Example:
            fws_business_template_generator_obj.validate_app_name("fws_sample_app")
            # -> None
        """
        if not app_name:
            raise ValueError("アプリ名は必須です。")
        if app_name in (".", ".."):
            raise ValueError(f"無効なアプリ名です: {app_name}")
        if any(
            ch in fws_apps_template_generator_const.WINDOWS_FORBIDDEN_NAME_CHARS
            for ch in app_name
        ):
            raise ValueError(f"アプリ名に使用できない文字が含まれています: {app_name}")
        if any(ord(ch) < 32 for ch in app_name):
            raise ValueError(f"アプリ名に制御文字は使用できません: {app_name}")
        if app_name.endswith((".", " ")):
            raise ValueError(
                f"アプリ名の末尾にピリオドまたはスペースは使用できません: {app_name}"
            )
        if (
            app_name.split(".")[0].upper()
            in fws_apps_template_generator_const.WINDOWS_RESERVED_NAMES
        ):
            raise ValueError(f"アプリ名に Windows 予約名は使用できません: {app_name}")

    def resolve_target_dir(
        self,
        root_dir_str: str,
        target_type: str,
        app_name: str,
    ) -> Path:
        """
        Summary:
            ルートディレクトリ・対象種別・アプリ名から対象ディレクトリの絶対パスを解決します。
        Description:
            ルートディレクトリの存在確認、種別ごとの相対構成解決、アプリ名検証、
            およびルートディレクトリ外参照（ディレクトリトラバーサル）の遮断を行います。
        Args:
            root_dir_str: str - ルートディレクトリパス文字列。
            target_type: str - 対象種別（"apps_tkinter" / "apps_console" / "tools_tkinter" / "tools_console" / "fws_lib"）。
            app_name: str - アプリ・ツール名（"fws_lib" 以外選択時のみ使用）。
        Returns:
            Path - 解決済みの対象ディレクトリ絶対パス。
        Raises:
            ValueError - 入力空・無効な種別・不正なアプリ名・ルート外参照の場合。
            FileNotFoundError - 指定されたルートディレクトリが存在しない場合。
        Example:
            target = fws_business_template_generator_obj.resolve_target_dir(
                "C:/work/fws_python3_13",
                "apps_tkinter",
                "fws_sample",
            )
            # -> Path('C:/work/fws_python3_13/fws_apps/tkinter/fws_sample')
        """
        if not root_dir_str:
            raise ValueError("ルートディレクトリパスは必須です。")

        root_path: Path = Path(root_dir_str).resolve()
        if not root_path.is_dir():
            raise FileNotFoundError(
                f"指定されたルートディレクトリが存在しません: {root_path}"
            )

        if target_type == fws_const_template_generator.TARGET_TYPE_LIB:
            target_path: Path = root_path.joinpath(
                *fws_apps_template_generator_const.APP_TYPE_LIB_DIR_PARTS
            ).resolve()
        else:
            dir_parts_map: dict[str, tuple[str, ...]] = {
                fws_const_template_generator.TARGET_TYPE_APPS_TKINTER: (
                    fws_apps_template_generator_const.APP_TYPE_TKINTER_DIR_PARTS
                ),
                fws_const_template_generator.TARGET_TYPE_APPS_CONSOLE: (
                    fws_apps_template_generator_const.APP_TYPE_CONSOLE_DIR_PARTS
                ),
                fws_const_template_generator.TARGET_TYPE_TOOLS_TKINTER: (
                    fws_apps_template_generator_const.APP_TYPE_TOOLS_TKINTER_DIR_PARTS
                ),
                fws_const_template_generator.TARGET_TYPE_TOOLS_CONSOLE: (
                    fws_apps_template_generator_const.APP_TYPE_TOOLS_CONSOLE_DIR_PARTS
                ),
            }
            if target_type not in dir_parts_map:
                raise ValueError(f"無効な対象種別です: {target_type}")
            dir_parts: tuple[str, ...] = dir_parts_map[target_type]

            cleaned_app_name: str = app_name.strip()
            self.validate_app_name(cleaned_app_name)
            target_path = root_path.joinpath(*dir_parts, cleaned_app_name).resolve()

        # シンボリックリンク等によるルート外への参照を防止
        if not target_path.is_relative_to(root_path):
            raise ValueError(
                f"対象ディレクトリがルートディレクトリ外を参照しています: {target_path}"
            )
        return target_path

    def inspect_target(
        self,
        root_dir_str: str,
        target_type: str,
        app_name: str,
    ) -> fws_types_template_generator.FwsTargetInspection:
        """
        Summary:
            入力値の妥当性と対象ディレクトリ・同期必須ファイル群の存在状態を検査します。
        Description:
            resolve_target_dir() の検証結果をもとに、対象フォルダ・git_structure.txt・
            git_source/ の存在有無および同期・展開実行可否を返却します。
        Args:
            root_dir_str: str - ルートディレクトリパス文字列。
            target_type: str - 対象種別（"apps_tkinter" / "apps_console" / "tools_tkinter" / "tools_console" / "fws_lib"）。
            app_name: str - アプリ名。
        Returns:
            fws_types_template_generator.FwsTargetInspection - 検査結果辞書。
        Example:
            info = fws_business_template_generator_obj.inspect_target(
                "C:/work/fws_python3_13",
                "apps_tkinter",
                "fws_sample",
            )
            # -> {'target_type': 'apps_tkinter', 'is_valid': True, ...}
        """
        normalized_app_name: str = (
            ""
            if target_type == fws_const_template_generator.TARGET_TYPE_LIB
            else app_name.strip()
        )
        try:
            target_dir: Path = self.resolve_target_dir(
                root_dir_str,
                target_type,
                normalized_app_name,
            )
        except (ValueError, FileNotFoundError) as err:
            return {
                "target_type": target_type,
                "app_name": normalized_app_name,
                "is_valid": False,
                "validation_error": str(err),
                "target_dir": None,
                "exists_target_dir": False,
                "exists_git_structure": False,
                "exists_git_source_dir": False,
                "can_sync": False,
            }

        exists_target_dir: bool = target_dir.is_dir()
        exists_git_structure: bool = (
            exists_target_dir
            and (
                target_dir / fws_apps_template_generator_const.GIT_STRUCTURE_FILENAME
            ).is_file()
        )
        exists_git_source_dir: bool = (
            exists_target_dir
            and (
                target_dir / fws_apps_template_generator_const.GIT_SOURCE_DIRNAME
            ).is_dir()
        )
        return {
            "target_type": target_type,
            "app_name": normalized_app_name,
            "is_valid": True,
            "validation_error": "",
            "target_dir": target_dir,
            "exists_target_dir": exists_target_dir,
            "exists_git_structure": exists_git_structure,
            "exists_git_source_dir": exists_git_source_dir,
            "can_sync": exists_target_dir and exists_git_structure and exists_git_source_dir,
        }

    def detect_target_from_path(
        self,
        root_dir_str: str,
        selected_path_str: str,
    ) -> fws_types_template_generator.FwsTargetSelection:
        """
        Summary:
            ツリーで選択されたパスから対象種別とアプリ名を判定します。
        Description:
            ルートディレクトリからの相対パス要素を解析し、fws_lib・fws_apps/{tkinter,console}(/<app>)・
            fws_tools/{tkinter,console}(/<tool>) に該当すれば対象情報を返却します。
            カテゴリフォルダ自体（アプリ階層未満）に一致した場合は app_name を空文字で返却し、
            ファイルが指定された場合は親ディレクトリへ変換してから相対パーツ判定を行います。
        Args:
            root_dir_str: str - ルートディレクトリパス文字列。
            selected_path_str: str - ツリーで選択されたファイルまたはディレクトリパス。
        Returns:
            fws_types_template_generator.FwsTargetSelection - 判定結果辞書。
        Example:
            selection = fws_business_template_generator_obj.detect_target_from_path(
                "C:/work/fws_python3_13",
                "C:/work/fws_python3_13/fws_apps/tkinter/fws_sample/fws_sample.pyw",
            )
            # -> {'target_type': 'apps_tkinter', 'app_name': 'fws_sample', 'is_matched': True}
        """
        cleaned_selected: str = selected_path_str.strip()
        if not root_dir_str or not cleaned_selected:
            return {"target_type": "", "app_name": "", "is_matched": False}

        root_path: Path = Path(root_dir_str).resolve()
        selected_path: Path = Path(cleaned_selected).resolve()
        if not selected_path.is_relative_to(root_path):
            return {"target_type": "", "app_name": "", "is_matched": False}

        # ファイル選択時も所属ディレクトリ基準でアプリ名や fws_lib 判定を行う
        base_path: Path = selected_path.parent if selected_path.is_file() else selected_path
        rel_parts: tuple[str, ...] = base_path.relative_to(root_path).parts

        lib_parts: tuple[str, ...] = (
            fws_apps_template_generator_const.APP_TYPE_LIB_DIR_PARTS
        )
        if rel_parts[: len(lib_parts)] == lib_parts:
            return {
                "target_type": fws_const_template_generator.TARGET_TYPE_LIB,
                "app_name": "",
                "is_matched": True,
            }

        # カテゴリフォルダ自体（長さ2）は新規作成向けに app_name="" として一致扱いとする
        category_targets: tuple[tuple[tuple[str, ...], str], ...] = (
            (
                fws_apps_template_generator_const.APP_TYPE_TKINTER_DIR_PARTS,
                fws_const_template_generator.TARGET_TYPE_APPS_TKINTER,
            ),
            (
                fws_apps_template_generator_const.APP_TYPE_CONSOLE_DIR_PARTS,
                fws_const_template_generator.TARGET_TYPE_APPS_CONSOLE,
            ),
            (
                fws_apps_template_generator_const.APP_TYPE_TOOLS_TKINTER_DIR_PARTS,
                fws_const_template_generator.TARGET_TYPE_TOOLS_TKINTER,
            ),
            (
                fws_apps_template_generator_const.APP_TYPE_TOOLS_CONSOLE_DIR_PARTS,
                fws_const_template_generator.TARGET_TYPE_TOOLS_CONSOLE,
            ),
        )
        for category_parts, target_type in category_targets:
            if rel_parts[: len(category_parts)] == category_parts:
                app_name: str = (
                    rel_parts[len(category_parts)]
                    if len(rel_parts) > len(category_parts)
                    else ""
                )
                return {
                    "target_type": target_type,
                    "app_name": app_name,
                    "is_matched": True,
                }

        return {"target_type": "", "app_name": "", "is_matched": False}

    def init_app_workspace(
        self,
        root_dir_str: str,
        target_type: str,
        app_name: str,
    ) -> fws_types_template_generator.FwsInitWorkspaceSummary:
        """
        Summary:
            対象アプリの初期ディレクトリおよび空バンドルファイルを非上書き作成します。
        Description:
            対象パスを検証・解決した上で FwsGitSourceBundleCore.init_app_workspace() を呼び出し、
            作成・スキップ件数を集計して返却します。
        Args:
            root_dir_str: str - ルートディレクトリパス文字列。
            target_type: str - 対象種別（"apps_tkinter" / "apps_console" / "tools_tkinter" / "tools_console" / "fws_lib"）。
            app_name: str - アプリ名。
        Returns:
            fws_types_template_generator.FwsInitWorkspaceSummary - 作成結果サマリー。
        Raises:
            ValueError - 対象指定が不正な場合。
            FileNotFoundError - ルートディレクトリが存在しない場合。
            FileExistsError - ディレクトリ作成予定パスに同名ファイルが存在する場合。
            IsADirectoryError - ファイル作成予定パスに同名ディレクトリが存在する場合。
        Example:
            summary = fws_business_template_generator_obj.init_app_workspace(
                "C:/work/fws_python3_13",
                "apps_tkinter",
                "fws_sample",
            )
            # -> {'items': [...], 'created_count': 4, 'skipped_count': 0}
        """
        target_dir: Path = self.resolve_target_dir(root_dir_str, target_type, app_name)
        items: list[fws_git_source_bundle_core.FwsWorkspaceInitItem] = (
            self._fws_git_source_bundle_core_obj.init_app_workspace(target_dir)
        )
        created_count: int = sum(1 for item in items if item["status"] == "Created")
        skipped_count: int = sum(1 for item in items if item["status"] == "Skipped")
        return {
            "items": items,
            "created_count": created_count,
            "skipped_count": skipped_count,
        }

    def sync_app_from_git_source(
        self,
        root_dir_str: str,
        target_type: str,
        app_name: str,
    ) -> fws_types_template_generator.FwsSyncWorkspaceSummary:
        """
        Summary:
            git_structure.txt と git_source/ を検証し、対象アプリへ同期・展開します。
        Description:
            対象パスを検証・解決した上で、本アプリの一時ディレクトリ（FWS_APP_PATHS.dir_app_tmp）を
            バックアップ先として FwsGitSourceBundleCore.sync_app_from_git_source() を実行します。
        Args:
            root_dir_str: str - ルートディレクトリパス文字列。
            target_type: str - 対象種別（"apps_tkinter" / "apps_console" / "tools_tkinter" / "tools_console" / "fws_lib"）。
            app_name: str - アプリ名。
        Returns:
            fws_types_template_generator.FwsSyncWorkspaceSummary - 同期結果サマリー。
        Raises:
            ValueError - 対象指定またはバンドル検証が不正な場合。
            FileNotFoundError - 対象ディレクトリ・構造定義ファイル・バンドルが存在しない場合。
            RuntimeError - 同期処理中に失敗しロールバックを実施した、またはロールバックにも失敗した場合。
        Example:
            summary = fws_business_template_generator_obj.sync_app_from_git_source(
                "C:/work/fws_python3_13",
                "apps_tkinter",
                "fws_sample",
            )
            # -> {'result': {...}}
        """
        target_dir: Path = self.resolve_target_dir(root_dir_str, target_type, app_name)
        backup_root_dir: Path = fws_const_template_generator.FWS_APP_PATHS.dir_app_tmp
        result: fws_git_source_bundle_core.FwsGitSourceSyncResult = (
            self._fws_git_source_bundle_core_obj.sync_app_from_git_source(
                target_dir=target_dir,
                backup_root_dir=backup_root_dir,
            )
        )
        return {
            "result": result,
        }

    def load_session(self) -> dict[str, Any]:
        """
        Summary:
            セッション JSON の main セクション辞書を読み込みます。
        Description:
            fws_json.load_json_section() を使用し、未存在・破損時は空辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 読み込んだ main セクション辞書。
        Example:
            session_data = fws_business_template_generator_obj.load_session()
            # -> {'window_width': 1100, 'window_height': 720}
        """
        return fws_json.load_json_section(
            fws_const_template_generator.FWS_APP_PATHS.path_app_session_file,
            fws_const_template_generator.SESSION_SECTION_MAIN,
        )

    def save_session(self, session_data: dict[str, Any]) -> None:
        """
        Summary:
            セッション JSON の main セクション辞書をアトミックに保存します。
        Description:
            fws_json.save_json_section() を使用して他セクションを保持したまま保存します。
        Args:
            session_data: dict[str, Any] - main セクションへ保存する辞書データ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_template_generator_obj.save_session({"window_width": 1100})
            # -> None
        """
        fws_json.save_json_section(
            fws_const_template_generator.FWS_APP_PATHS.path_app_session_file,
            fws_const_template_generator.SESSION_SECTION_MAIN,
            session_data,
        )
    #endregion
#endregion
