"""
Summary:
    FWS 3ペインファイルワークフローの業務ロジックモジュール。
Description:
    セッション読み書き、プリセット管理、対象ディレクトリ解決、参照元ルート保護判定、
    コピー計画の検証・実行、参照元読み取り専用一時コピー作成、
    およびバッチ起動計画の検証・コマンド構築・起動処理を提供します。
    tkinter に依存せず、GUI 層から独立して動作します。
Attachment:
    なし
Version:
    1.5.0.0
"""

#region imports
from collections.abc import Sequence
from pathlib import Path
import shutil
import subprocess
from typing import Any

from fws_lib.general import fws_file
from fws_lib.general import fws_json

from fws_apps.tkinter.fws_file_workflow_filer.businesses.database_access import (
    fws_database_access_file_workflow_filer_preset,
)
from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_const_file_workflow_filer
from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_types_file_workflow_filer
#endregion


#region classes
class FwsBusinessFileWorkflowFiler:
    """
    Summary:
        ファイルワークフロー操作およびセッション永続化を担う業務ロジッククラス。
    Description:
        参照元（左ペイン）ルート保護を徹底しつつ、コピー計画検証・実行、
        一時コピー閲覧ファイル生成、バッチ検証・起動、および session.json 操作を行います。
    Example:
        fws_business_file_workflow_filer_obj = FwsBusinessFileWorkflowFiler()
        # -> <FwsBusinessFileWorkflowFiler object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジックインスタンスを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_file_workflow_filer_obj = FwsBusinessFileWorkflowFiler()
            # -> <FwsBusinessFileWorkflowFiler object>
        """
        self._fws_database_access_file_workflow_filer_preset_obj: (
            fws_database_access_file_workflow_filer_preset.FwsDatabaseAccessFileWorkflowFilerPreset
        ) = fws_database_access_file_workflow_filer_preset.FwsDatabaseAccessFileWorkflowFilerPreset(
            fws_const_file_workflow_filer.FWS_APP_PATHS.path_app_db_file
        )
        """fws_database_access_file_workflow_filer_preset.FwsDatabaseAccessFileWorkflowFilerPreset - プリセットDAO"""
    #endregion

    #region Public Methods
    def load_session(self) -> dict[str, Any]:
        """
        Summary:
            セッション JSON の main セクション辞書を読み込みます。
        Args:
            なし
        Returns:
            dict[str, Any] - 読み込んだ main セクション辞書。未存在・破損時は空辞書。
        Example:
            session_data = fws_business_file_workflow_filer_obj.load_session()
            # -> {'window_width': 1350, 'window_height': 760}
        """
        return fws_json.load_json_section(
            fws_const_file_workflow_filer.FWS_APP_PATHS.path_app_session_file,
            fws_const_file_workflow_filer.SESSION_SECTION_MAIN,
        )

    def save_session(self, session_data: dict[str, Any]) -> None:
        """
        Summary:
            セッション JSON の main セクションをアトミックに保存します。
        Args:
            session_data: dict[str, Any] - 保存する main セクション辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_file_workflow_filer_obj.save_session({"window_width": 1350})
            # -> None
        """
        fws_json.save_json_section(
            fws_const_file_workflow_filer.FWS_APP_PATHS.path_app_session_file,
            fws_const_file_workflow_filer.SESSION_SECTION_MAIN,
            session_data,
        )

    def list_preset_names(self) -> list[str]:
        """
        Summary:
            登録済みの全ワークフロープリセット名を昇順リストで取得します。
        Args:
            なし
        Returns:
            list[str] - 登録済みプリセット名リスト。
        Example:
            names = fws_business_file_workflow_filer_obj.list_preset_names()
            # -> ['日次集計', '月次締め']
        """
        return (
            self._fws_database_access_file_workflow_filer_preset_obj.select_all_preset_names()
        )

    def normalize_source_blocks(
        self,
        raw_blocks: Any,
    ) -> list[fws_types_file_workflow_filer.FwsSourceBlock]:
        """
        Summary:
            任意の参照元ブロック配列を検証・正規化して FwsSourceBlock リストへ変換します。
        Description:
            list 以外や不正要素（dict 以外・未知の block_type）を除外し、
            title は前後空白トリム、DIRTREE の target_value は意図的な末尾空白保持のため未トリム、
            HYPERLINK の target_value は前後空白トリムで正規化します。
            height_lines は整数変換後に最小〜最大範囲へクランプします。
        Args:
            raw_blocks: Any - セッション JSON や UI から渡される生のブロック配列。
        Returns:
            list[fws_types_file_workflow_filer.FwsSourceBlock] - 正規化済みブロック定義リスト。
        Example:
            blocks = fws_business_file_workflow_filer_obj.normalize_source_blocks(
                [{"block_type": "DIRTREE", "title": " A ", "target_value": "C:/src", "height_lines": 100, "is_collapsed": 0}]
            )
            # -> [{'block_type': 'DIRTREE', 'title': 'A', 'target_value': 'C:/src', 'height_lines': 40, 'is_collapsed': False}]
        """
        if not isinstance(raw_blocks, list):
            return []

        dirtree_type: str = (
            fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.DIRTREE.value
        )
        hyperlink_type: str = (
            fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.HYPERLINK.value
        )
        valid_types: frozenset[str] = frozenset({dirtree_type, hyperlink_type})

        normalized: list[fws_types_file_workflow_filer.FwsSourceBlock] = []
        for item in raw_blocks:
            if not isinstance(item, dict):
                continue
            raw_type: Any = item.get("block_type")
            if not isinstance(raw_type, str) or raw_type not in valid_types:
                continue

            raw_title: Any = item.get("title", "")
            title: str = raw_title.strip() if isinstance(raw_title, str) else ""

            raw_target: Any = item.get("target_value", "")
            if raw_type == dirtree_type:
                # ディレクトリパスの意図的な末尾空白等を破壊しないため自動トリムしない
                target_value: str = raw_target if isinstance(raw_target, str) else ""
            else:
                target_value = raw_target.strip() if isinstance(raw_target, str) else ""

            raw_height: Any = item.get(
                "height_lines",
                fws_const_file_workflow_filer.SOURCE_TREE_DEFAULT_HEIGHT_LINES,
            )
            if isinstance(raw_height, bool):
                height_lines: int = (
                    fws_const_file_workflow_filer.SOURCE_TREE_DEFAULT_HEIGHT_LINES
                )
            else:
                try:
                    height_lines = int(raw_height)
                except (TypeError, ValueError):
                    height_lines = (
                        fws_const_file_workflow_filer.SOURCE_TREE_DEFAULT_HEIGHT_LINES
                    )
            height_lines = max(
                fws_const_file_workflow_filer.SOURCE_TREE_MIN_HEIGHT_LINES,
                min(
                    fws_const_file_workflow_filer.SOURCE_TREE_MAX_HEIGHT_LINES,
                    height_lines,
                ),
            )

            normalized.append(
                {
                    "block_type": raw_type,
                    "title": title,
                    "target_value": target_value,
                    "height_lines": height_lines,
                    "is_collapsed": bool(item.get("is_collapsed", False)),
                }
            )
        return normalized

    def get_preset(
        self,
        preset_name: str,
    ) -> fws_types_file_workflow_filer.FwsWorkflowPreset | None:
        """
        Summary:
            指定名のワークフロープリセットを取得します。
        Description:
            前後空白をトリムした名称が空文字の場合は DB 検索を行わず None を返します。
        Args:
            preset_name: str - 取得対象のプリセット名。
        Returns:
            fws_types_file_workflow_filer.FwsWorkflowPreset | None - 該当プリセット辞書。未存在または空名時は None。
        Example:
            preset = fws_business_file_workflow_filer_obj.get_preset("日次集計")
            # -> {'preset_name': '日次集計', ...}
        """
        cleaned_name: str = preset_name.strip()
        if not cleaned_name:
            return None
        return (
            self._fws_database_access_file_workflow_filer_preset_obj.select_preset_by_name(
                cleaned_name
            )
        )

    def save_preset(
        self,
        preset_name: str,
        source_blocks: Sequence[fws_types_file_workflow_filer.FwsSourceBlock],
        work_root_dir: str,
        dest_root_dir: str,
        batch_file_path: str,
    ) -> str:
        """
        Summary:
            現在の参照元ブロック一覧・作業領域・出力先ルートおよびバッチファイルパスをプリセットとして保存します。
        Description:
            プリセット名の前後空白のみトリムして空名チェックを行い、source_blocks は正規化して保存します。
            作業領域・出力先ルートパスは意図的な末尾空白等の破壊を避けるため自動トリムせず永続化し、
            バッチファイルパスは前後空白をトリムして保存します。
        Args:
            preset_name: str - 保存するプリセット名。
            source_blocks: Sequence[fws_types_file_workflow_filer.FwsSourceBlock] - 参照元（左ペイン）ブロック定義列。
            work_root_dir: str - 作業領域（中央ペイン）ルートディレクトリパス。
            dest_root_dir: str - 出力先（右ペイン）ルートディレクトリパス。
            batch_file_path: str - 実行バッチ／VBSファイルパス。
        Returns:
            str - 保存に使用した正規化済みプリセット名。
        Raises:
            ValueError - プリセット名が空または空白のみの場合。
        Example:
            saved_name = fws_business_file_workflow_filer_obj.save_preset(
                "日次集計",
                [{"block_type": "DIRTREE", "title": "", "target_value": "C:/src", "height_lines": 8, "is_collapsed": False}],
                "C:/work",
                "C:/dest",
                "C:/tools/run.bat",
            )
            # -> '日次集計'
        """
        cleaned_name: str = preset_name.strip()
        if not cleaned_name:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_PRESET_NAME_EMPTY
                )
            )
        normalized_blocks: list[fws_types_file_workflow_filer.FwsSourceBlock] = (
            self.normalize_source_blocks(list(source_blocks))
        )
        self._fws_database_access_file_workflow_filer_preset_obj.upsert_preset(
            cleaned_name,
            normalized_blocks,
            work_root_dir,
            dest_root_dir,
            batch_file_path.strip(),
        )
        return cleaned_name

    def delete_preset(self, preset_name: str) -> bool:
        """
        Summary:
            指定名のワークフロープリセットを削除します。
        Args:
            preset_name: str - 削除対象のプリセット名。
        Returns:
            bool - 1件以上削除された場合は True、未存在時は False。
        Raises:
            ValueError - プリセット名が空または空白のみの場合。
        Example:
            deleted = fws_business_file_workflow_filer_obj.delete_preset("日次集計")
            # -> True
        """
        cleaned_name: str = preset_name.strip()
        if not cleaned_name:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_PRESET_NAME_EMPTY
                )
            )
        return (
            self._fws_database_access_file_workflow_filer_preset_obj.delete_preset(
                cleaned_name
            )
            > 0
        )

    def resolve_target_dir(self, selected_path: str, root_dir: str) -> str:
        """
        Summary:
            選択中パスとルートディレクトリから操作先ディレクトリパスを解決します。
        Description:
            選択中パスが指定されている場合、実在ディレクトリならその解決済みパス、
            実在ファイルならその親ディレクトリの解決済みパスを返し、無効なら空文字を返します。
            未選択の場合のみ root_dir が実在ディレクトリであればその解決済みパスを返します。
        Args:
            selected_path: str - ツリーで選択中のファイルまたはディレクトリパス。
            root_dir: str - ペインのルートディレクトリパス。
        Returns:
            str - 解決済みのディレクトリパス文字列。解決不可時は空文字。
        Example:
            target_dir = fws_business_file_workflow_filer_obj.resolve_target_dir(
                "C:/work/sub/file.txt",
                "C:/work",
            )
            # -> 'C:\\work\\sub'
        """
        cleaned_selected: str = selected_path.strip()
        if cleaned_selected:
            selected: Path = Path(cleaned_selected)
            if selected.is_dir():
                return str(selected.resolve())
            if selected.is_file():
                return str(selected.parent.resolve())
            return ""

        cleaned_root: str = root_dir.strip()
        if cleaned_root:
            root: Path = Path(cleaned_root)
            if root.is_dir():
                return str(root.resolve())
        return ""

    def is_same_protected_dir(
        self,
        target_path: str | Path,
        protected_root_dirs: Sequence[str | Path],
    ) -> bool:
        """
        Summary:
            対象パスがいずれかの保護ルートディレクトリと同一ディレクトリであるかを判定します。
        Description:
            双方を resolve() で正規化した上で完全一致（==）判定を行います。
            同一ディレクトリの場合のみ True を返却し、親子包含関係（対象が保護ルートの親または子）は
            False を返却します。
        Args:
            target_path: str | Path - 判定対象のパス。
            protected_root_dirs: Sequence[str | Path] - 保護対象（左ペイン）ルートディレクトリパス列。
        Returns:
            bool - いずれかの保護ルートと同一ディレクトリの場合は True、対象未指定または別ディレクトリの場合は False。
        Example:
            is_same = fws_business_file_workflow_filer_obj.is_same_protected_dir(
                "C:/source",
                ["C:/source", "C:/other"],
            )
            # -> True
        """
        return bool(
            self._find_matching_protected_dir(target_path, protected_root_dirs)
        )

    def build_copy_plan(
        self,
        source_path: str,
        dest_selected_path: str,
        dest_root_dir: str,
        source_root_dirs: Sequence[str],
    ) -> fws_types_file_workflow_filer.FwsCopyPlan:
        """
        Summary:
            コピー元・コピー先の安全性を検証してコピー計画を構築します。
        Description:
            コピー元存在、コピー先ディレクトリ解決、参照元（左ペイン）複数ルート保護、
            自己コピー・配下再帰コピー防止、および同名異種別衝突の5項目を検証し、
            違反時は該当メッセージ付きの ValueError を送出します。
        Args:
            source_path: str - コピー元ファイルまたはディレクトリパス。
            dest_selected_path: str - コピー先ペインで選択中のパス。
            dest_root_dir: str - コピー先ペインのルートディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            fws_types_file_workflow_filer.FwsCopyPlan - 検証済みのコピー計画辞書。
        Raises:
            ValueError - 5項目の安全検証のいずれかに違反した場合。
        Example:
            plan = fws_business_file_workflow_filer_obj.build_copy_plan(
                "C:/src/a.txt",
                "",
                "C:/work",
                ["C:/src"],
            )
            # -> {'source_path': 'C:\\src\\a.txt', 'dest_dir': 'C:\\work', ...}
        """
        cleaned_source: str = source_path.strip()
        if not cleaned_source:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
                )
            )
        src_path: Path = Path(cleaned_source).resolve()
        is_dir: bool = src_path.is_dir()
        if not is_dir and not src_path.is_file():
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
                )
            )

        dest_dir_str: str = self.resolve_target_dir(dest_selected_path, dest_root_dir)
        if not dest_dir_str:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_DEST_DIR_INVALID
                )
            )
        dest_dir_path: Path = Path(dest_dir_str)
        # コピー先ペインのルート自体がいずれかの左ペインルートと完全一致する場合はサブフォルダ選択時も含めて拒否する
        matched_dest_root: str = self._find_matching_protected_dir(
            dest_root_dir,
            source_root_dirs,
        )
        if matched_dest_root:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_COPY_DEST_PROTECTED,
                    [matched_dest_root],
                )
            )
        dest_path, exists = self._validate_copy_target(
            src_path,
            is_dir,
            dest_dir_path,
            source_root_dirs,
        )

        return {
            "source_path": str(src_path),
            "dest_dir": str(dest_dir_path),
            "dest_path": str(dest_path),
            "is_dir": is_dir,
            "exists": exists,
        }

    def execute_copy(
        self,
        plan: fws_types_file_workflow_filer.FwsCopyPlan,
        source_root_dirs: Sequence[str],
        dest_root_dir: str,
    ) -> fws_types_file_workflow_filer.FwsCopyResult:
        """
        Summary:
            検証済みコピー計画に従ってファイルまたはディレクトリをコピーします。
        Description:
            確認ダイアログ表示中の状態変化・シンボリックリンク差し替え（TOCTOU）に備え、
            実行直前にコピー元・コピー先ディレクトリ・コピー先ペインルートおよび参照元複数ルート一致・
            自己/配下再帰・種別整合を再検証した上で、ディレクトリは shutil.copytree(dirs_exist_ok=True)、
            ファイルは fws_file.copy_file() で複製します。
        Args:
            plan: fws_types_file_workflow_filer.FwsCopyPlan - build_copy_plan() が返したコピー計画。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
            dest_root_dir: str - コピー先ペインのルートディレクトリパス。
        Returns:
            fws_types_file_workflow_filer.FwsCopyResult - コピー実行結果辞書。
        Raises:
            ValueError - 実行直前の再検証でコピー元消失・コピー先無効・保護違反・再帰・種別不一致を検出した場合。
        Example:
            result = fws_business_file_workflow_filer_obj.execute_copy(
                plan,
                ["C:/src"],
                "C:/work",
            )
            # -> {'source_path': '...', 'dest_path': '...', 'is_dir': False, 'overwritten': False}
        """
        src_path: Path = Path(plan["source_path"]).resolve()
        is_dir: bool = src_path.is_dir()
        if (not is_dir and not src_path.is_file()) or is_dir != plan["is_dir"]:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
                )
            )

        dest_dir_path: Path = Path(plan["dest_dir"]).resolve()
        if not dest_dir_path.is_dir():
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_DEST_DIR_INVALID
                )
            )

        # 確認ダイアログ表示中のリンク差し替え等によるルート一致も再検証して拒否する
        matched_dest_root: str = self._find_matching_protected_dir(
            dest_root_dir,
            source_root_dirs,
        )
        if matched_dest_root:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_COPY_DEST_PROTECTED,
                    [matched_dest_root],
                )
            )

        dest_path, _ = self._validate_copy_target(
            src_path,
            is_dir,
            dest_dir_path,
            source_root_dirs,
        )

        overwritten: bool = dest_path.exists()
        if is_dir:
            shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
        else:
            fws_file.copy_file(src_path, dest_path)

        return {
            "source_path": str(src_path),
            "dest_path": str(dest_path),
            "is_dir": is_dir,
            "overwritten": overwritten,
        }

    def create_readonly_preview_copy(
        self,
        source_file_path: str,
        tmp_dir: Path,
    ) -> Path:
        """
        Summary:
            参照元ファイルを原本無変更のまま一時ディレクトリへタイムスタンプ付きコピーします。
        Args:
            source_file_path: str - 閲覧対象の参照元ファイルパス。
            tmp_dir: Path - 一時コピー出力先ディレクトリ（dir_app_tmp）。
        Returns:
            Path - 作成された一時コピーファイルのパス。
        Example:
            preview_path = fws_business_file_workflow_filer_obj.create_readonly_preview_copy(
                "C:/src/report.xlsx",
                Path("output/tmp"),
            )
            # -> Path('output/tmp/report_20261228_120000_123.xlsx')
        """
        return fws_file.copy_file_with_timestamp(source_file_path, tmp_dir)

    def build_batch_launch_plan(
        self,
        batch_file_path: str,
        work_selected_path: str,
        work_root_dir: str,
        source_root_dirs: Sequence[str],
    ) -> fws_types_file_workflow_filer.FwsBatchLaunchPlan:
        """
        Summary:
            バッチ／VBSファイルおよび作業ディレクトリを検証し、起動計画を構築します。
        Description:
            ファイル存在・拡張子（.bat / .cmd / .vbs、大文字小文字無視）・作業ディレクトリ解決・
            左ペイン同一ルート保護を検証した上で、拡張子に応じた起動設定を返します。
            .vbs はダブルクリック相当の再現として引数なし・スクリプト親フォルダを cwd とし、
            wscript.exe //nologo による同期実行計画を構築します。
            .bat / .cmd は Windows cmd.exe /c のクォート剥がし不具合を回避する
            call 経由の引数配列・作業ディレクトリ cwd による非同期実行計画を構築します。
        Args:
            batch_file_path: str - 実行するバッチまたは VBS ファイルパス。
            work_selected_path: str - 作業領域ペインで選択中のパス。
            work_root_dir: str - 作業領域ペインのルートディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            fws_types_file_workflow_filer.FwsBatchLaunchPlan - 検証済みのバッチ／VBS起動計画辞書。
        Raises:
            ValueError - ファイル不正・作業ディレクトリ無効・参照元同一ルート実行に該当する場合。
        Example:
            plan = fws_business_file_workflow_filer_obj.build_batch_launch_plan(
                "C:/tools/run.bat",
                "",
                "C:/work",
                ["C:/src"],
            )
            # -> {'batch_path': 'C:\\tools\\run.bat', 'work_dir': 'C:\\work', 'cwd': 'C:\\work', ...}
        """
        cleaned_batch: str = batch_file_path.strip()
        if not cleaned_batch:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_FILE_INVALID,
                    [cleaned_batch],
                )
            )
        # シンボリックリンク偽装（run.bat -> target.exe 等）を遮断するため解決後の実体で種別・拡張子を検証する
        batch_path: Path = Path(cleaned_batch).resolve()
        if (
            not batch_path.is_file()
            or batch_path.suffix.lower()
            not in fws_const_file_workflow_filer.SUPPORTED_BATCH_EXTENSIONS
        ):
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_FILE_INVALID,
                    [cleaned_batch],
                )
            )

        resolved_batch: str = str(batch_path)
        work_dir: str = self.resolve_target_dir(work_selected_path, work_root_dir)
        if not work_dir:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_WORK_DIR_INVALID
                )
            )
        # 作業領域ルート自体または選択先作業ディレクトリがいずれかの左ペインルートと完全一致する場合は拒否する
        matched_work_root: str = self._find_matching_protected_dir(
            work_root_dir,
            source_root_dirs,
        )
        if matched_work_root:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_WORK_DIR_PROTECTED,
                    [matched_work_root],
                )
            )
        matched_work_dir: str = self._find_matching_protected_dir(
            work_dir,
            source_root_dirs,
        )
        if matched_work_dir:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_WORK_DIR_PROTECTED,
                    [matched_work_dir],
                )
            )

        is_vbs: bool = batch_path.suffix.lower() == ".vbs"
        if is_vbs:
            # .vbs はダブルクリック相当を再現するため引数なし・スクリプト親フォルダを cwd とし、wscript で同期実行する
            command_args: list[str] = ["wscript.exe", "//nologo", resolved_batch]
            cwd: str = str(batch_path.parent)
            wait_for_exit: bool = True
            create_new_console: bool = False
        else:
            # Windows cmd.exe /c は先頭・末尾のクォートを剥がすため call を挟んでスペース含みパスを安全に渡す
            command_args = [
                "cmd.exe",
                "/c",
                "call",
                resolved_batch,
                work_dir,
            ]
            cwd = work_dir
            wait_for_exit = False
            create_new_console = True

        return {
            "batch_path": resolved_batch,
            "work_dir": work_dir,
            "cwd": cwd,
            "command_args": command_args,
            "wait_for_exit": wait_for_exit,
            "create_new_console": create_new_console,
        }

    def launch_batch(
        self,
        plan: fws_types_file_workflow_filer.FwsBatchLaunchPlan,
    ) -> subprocess.Popen[bytes]:
        """
        Summary:
            検証済み起動計画に従ってバッチプロセスを非同期起動します。
        Description:
            plan["create_new_console"] が True の場合のみ Windows で CREATE_NEW_CONSOLE フラグを付与し、
            カレントディレクトリ（cwd）を plan["cwd"] に設定して実行します。
        Args:
            plan: fws_types_file_workflow_filer.FwsBatchLaunchPlan - build_batch_launch_plan() が返した起動計画。
        Returns:
            subprocess.Popen[bytes] - 起動したプロセスの Popen オブジェクト。
        Example:
            proc = fws_business_file_workflow_filer_obj.launch_batch(plan)
            # -> <Popen: returncode: None ...>
        """
        creationflags: int = (
            getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            if plan["create_new_console"]
            else 0
        )
        return subprocess.Popen(
            plan["command_args"],
            cwd=plan["cwd"],
            creationflags=creationflags,
        )

    def run_batch_sync(
        self,
        plan: fws_types_file_workflow_filer.FwsBatchLaunchPlan,
    ) -> int:
        """
        Summary:
            検証済み起動計画に従ってスクリプトを同期実行し、終了コードを返します。
        Description:
            plan["create_new_console"] が True の場合のみ Windows で CREATE_NEW_CONSOLE フラグを付与し、
            カレントディレクトリ（cwd）を plan["cwd"] に設定して完了まで待機します。
        Args:
            plan: fws_types_file_workflow_filer.FwsBatchLaunchPlan - build_batch_launch_plan() が返した起動計画。
        Returns:
            int - プロセスの終了コード。
        Example:
            returncode = fws_business_file_workflow_filer_obj.run_batch_sync(plan)
            # -> 0
        """
        creationflags: int = (
            getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            if plan["create_new_console"]
            else 0
        )
        completed: subprocess.CompletedProcess[bytes] = subprocess.run(
            plan["command_args"],
            cwd=plan["cwd"],
            creationflags=creationflags,
            check=False,
        )
        return completed.returncode
    #endregion

    #region Private Methods
    def _find_matching_protected_dir(
        self,
        target_path: str | Path,
        protected_root_dirs: Sequence[str | Path],
    ) -> str:
        """
        Summary:
            対象パスと完全一致する保護ルートディレクトリを探索して解決済みパスを返します。
        Args:
            target_path: str | Path - 判定対象のパス。
            protected_root_dirs: Sequence[str | Path] - 保護対象（左ペイン）ルートディレクトリパス列。
        Returns:
            str - 一致した保護ルートの解決済みパス文字列。未一致・未指定時は空文字。
        """
        target_str: str = str(target_path).strip()
        if not target_str:
            return ""
        resolved_target: Path = Path(target_str).resolve()
        for protected_root_dir in protected_root_dirs:
            protected_str: str = str(protected_root_dir).strip()
            if not protected_str:
                continue
            if resolved_target == Path(protected_str).resolve():
                return str(resolved_target)
        return ""

    def _validate_copy_target(
        self,
        src_path: Path,
        is_dir: bool,
        dest_dir_path: Path,
        source_root_dirs: Sequence[str],
    ) -> tuple[Path, bool]:
        """
        Summary:
            コピー先フルパスを解決し、保護・再帰・種別整合を検証します。
        Description:
            build_copy_plan() と execute_copy() の双方から共通利用し、
            左ペイン保護違反、自己・配下再帰コピー（シンボリックリンク解決後を含む）、
            および壊れたシンボリックリンクを含む同名異種別衝突を検出します。
        Args:
            src_path: Path - 解決済みのコピー元パス。
            is_dir: bool - コピー元がディレクトリの場合は True。
            dest_dir_path: Path - 解決済みのコピー先ディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            tuple[Path, bool] - (解決済みコピー後フルパス, 同名エントリまたはリンクの既存有無)。
        Raises:
            ValueError - 保護違反・自己/配下再帰コピー・同名異種別衝突のいずれかを検出した場合。
        """
        raw_dest_path: Path = dest_dir_path / src_path.name
        dest_path: Path = raw_dest_path.resolve()

        # いずれかの左ペインルートと完全一致するコピー先ディレクトリ・解決後フルパス（リンク先含む）への書き込みを拒否する
        matched_protected_dir: str = self._find_matching_protected_dir(
            dest_dir_path, source_root_dirs
        ) or self._find_matching_protected_dir(dest_path, source_root_dirs)
        if matched_protected_dir:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_COPY_DEST_PROTECTED,
                    [matched_protected_dir],
                )
            )

        # 自己上書きおよびディレクトリ自身の配下（リンク解決後含む）への無限再帰コピーを防止する
        if dest_path == src_path or (
            is_dir
            and (
                dest_dir_path.is_relative_to(src_path)
                or dest_path.is_relative_to(src_path)
            )
        ):
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_COPY_SELF_OR_DESCENDANT,
                    [str(dest_path)],
                )
            )

        exists: bool = raw_dest_path.exists() or raw_dest_path.is_symlink()
        if exists and dest_path.is_dir() != is_dir:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_COPY_TYPE_MISMATCH,
                    [str(raw_dest_path)],
                )
            )
        return (dest_path, exists)
    #endregion
#endregion
