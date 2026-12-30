"""
Summary:
    FWS 3ペインファイルワークフローの業務ロジックモジュール。
Description:
    セッション読み書き、プリセット管理、対象ディレクトリ解決、参照元ルート保護判定、
    コピー計画の検証・実行、移動計画の検証・移動元削除、参照元読み取り専用一時コピー作成、
    およびバッチ起動計画の検証・コマンド構築・起動処理を提供します。
    tkinter に依存せず、GUI 層から独立して動作します。
Attachment:
    なし
Version:
    1.6.0.0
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


#region constants
_VALID_SORT_COLUMNS: frozenset[str] = frozenset({"NAME", "MTIME", "SIZE"})
"""frozenset[str] - 有効なツリーソート列識別子集合"""

_VALID_SEARCH_TARGETS: frozenset[str] = frozenset({"BOTH", "FOLDER", "FILE"})
"""frozenset[str] - 有効なツリー検索対象区分集合"""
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

    def normalize_sort_column(self, raw_value: Any) -> str:
        """
        Summary:
            任意のソート列値を正規化し、有効値以外の場合は既定値 "NAME" を返します。
        Args:
            raw_value: Any - セッション JSON や DB、UI から渡されるソート列値。
        Returns:
            str - 正規化済みソート列識別子（"NAME" / "MTIME" / "SIZE"）。
        Example:
            col = fws_business_file_workflow_filer_obj.normalize_sort_column(" mtime ")
            # -> 'MTIME'
        """
        if isinstance(raw_value, str):
            normalized: str = raw_value.strip().upper()
            if normalized in _VALID_SORT_COLUMNS:
                return normalized
        return "NAME"

    def normalize_search_target(self, raw_value: Any) -> str:
        """
        Summary:
            任意の検索対象区分を正規化し、有効値以外の場合は既定値 "BOTH" を返します。
        Args:
            raw_value: Any - セッション JSON や DB、UI から渡される検索対象区分。
        Returns:
            str - 正規化済み検索対象区分（"BOTH" / "FOLDER" / "FILE"）。
        Example:
            target = fws_business_file_workflow_filer_obj.normalize_search_target("file")
            # -> 'FILE'
        """
        if isinstance(raw_value, str):
            normalized: str = raw_value.strip().upper()
            if normalized in _VALID_SEARCH_TARGETS:
                return normalized
        return "BOTH"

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
            height_lines は整数変換後に最小〜最大範囲へクランプし、
            sort_column・sort_descending・search_query（未トリム）・search_target を補完・正規化します。
        Args:
            raw_blocks: Any - セッション JSON や UI から渡される生のブロック配列。
        Returns:
            list[fws_types_file_workflow_filer.FwsSourceBlock] - 正規化済みブロック定義リスト。
        Example:
            blocks = fws_business_file_workflow_filer_obj.normalize_source_blocks(
                [{"block_type": "DIRTREE", "title": " A ", "target_value": "C:/src", "height_lines": 100, "is_collapsed": 0}]
            )
            # -> [{'block_type': 'DIRTREE', 'title': 'A', 'target_value': 'C:/src', 'height_lines': 40, 'is_collapsed': False, 'sort_column': 'NAME', 'sort_descending': False, 'search_query': '', 'search_target': 'BOTH'}]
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

            raw_search_query: Any = item.get("search_query", "")
            search_query: str = (
                raw_search_query if isinstance(raw_search_query, str) else ""
            )

            normalized.append(
                {
                    "block_type": raw_type,
                    "title": title,
                    "target_value": target_value,
                    "height_lines": height_lines,
                    "is_collapsed": bool(item.get("is_collapsed", False)),
                    "sort_column": self.normalize_sort_column(
                        item.get("sort_column", "NAME")
                    ),
                    "sort_descending": bool(item.get("sort_descending", False)),
                    "search_query": search_query,
                    "search_target": self.normalize_search_target(
                        item.get("search_target", "BOTH")
                    ),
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
        work_sort_column: str,
        work_sort_descending: bool,
        work_search_query: str,
        work_search_target: str,
        dest_sort_column: str,
        dest_sort_descending: bool,
        dest_search_query: str,
        dest_search_target: str,
    ) -> str:
        """
        Summary:
            現在の参照元ブロック一覧・作業領域・出力先ルートおよび表示状態・バッチファイルパスをプリセットとして保存します。
        Description:
            プリセット名の前後空白のみトリムして空名チェックを行い、source_blocks および
            中央・右ペインのソート列・検索対象区分を正規化して保存します。
            作業領域・出力先ルートパスおよび検索クエリは自動トリムせず永続化し、
            バッチファイルパスは前後空白をトリムして保存します。
        Args:
            preset_name: str - 保存するプリセット名。
            source_blocks: Sequence[fws_types_file_workflow_filer.FwsSourceBlock] - 参照元（左ペイン）ブロック定義列。
            work_root_dir: str - 作業領域（中央ペイン）ルートディレクトリパス。
            dest_root_dir: str - 出力先（右ペイン）ルートディレクトリパス。
            batch_file_path: str - 実行バッチ／VBSファイルパス。
            work_sort_column: str - 作業領域のソート列。
            work_sort_descending: bool - 作業領域の降順ソートフラグ。
            work_search_query: str - 作業領域の検索クエリ。
            work_search_target: str - 作業領域の検索対象区分。
            dest_sort_column: str - 出力先のソート列。
            dest_sort_descending: bool - 出力先の降順ソートフラグ。
            dest_search_query: str - 出力先の検索クエリ。
            dest_search_target: str - 出力先の検索対象区分。
        Returns:
            str - 保存に使用した正規化済みプリセット名。
        Raises:
            ValueError - プリセット名が空または空白のみの場合。
        Example:
            saved_name = fws_business_file_workflow_filer_obj.save_preset(
                "日次集計",
                [
                    {
                        "block_type": "DIRTREE",
                        "title": "",
                        "target_value": "C:/src",
                        "height_lines": 8,
                        "is_collapsed": False,
                        "sort_column": "NAME",
                        "sort_descending": False,
                        "search_query": "",
                        "search_target": "BOTH",
                    }
                ],
                "C:/work",
                "C:/dest",
                "C:/tools/run.bat",
                "NAME",
                False,
                "",
                "BOTH",
                "NAME",
                False,
                "",
                "BOTH",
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
            self.normalize_sort_column(work_sort_column),
            bool(work_sort_descending),
            work_search_query if isinstance(work_search_query, str) else "",
            self.normalize_search_target(work_search_target),
            self.normalize_sort_column(dest_sort_column),
            bool(dest_sort_descending),
            dest_search_query if isinstance(dest_search_query, str) else "",
            self.normalize_search_target(dest_search_target),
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

    def build_copy_plans(
        self,
        source_paths: Sequence[str],
        dest_selected_path: str,
        dest_root_dir: str,
        source_root_dirs: Sequence[str],
    ) -> list[fws_types_file_workflow_filer.FwsCopyPlan]:
        """
        Summary:
            複数選択されたコピー元・コピー先の安全性を一括検証してコピー計画リストを構築します。
        Description:
            コピー元存在確認・親子包含重複除外、コピー先ディレクトリ解決、
            参照元（左ペイン）複数ルート保護、コピー先内での同名衝突（大文字小文字無視）、
            自己コピー・配下再帰コピー防止、および同名異種別衝突を事前一括検証し、
            1件でも違反があれば ValueError を送出します。
        Args:
            source_paths: Sequence[str] - コピー元ファイルまたはディレクトリパス列。
            dest_selected_path: str - コピー先ペインで選択中の基準パス。
            dest_root_dir: str - コピー先ペインのルートディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            list[fws_types_file_workflow_filer.FwsCopyPlan] - 検証済みのコピー計画辞書リスト。
        Raises:
            ValueError - 安全検証またはコピー先内同名衝突のいずれかに違反した場合。
        Example:
            plans = fws_business_file_workflow_filer_obj.build_copy_plans(
                ["C:/src/a.txt", "C:/src/b.txt"],
                "",
                "C:/work",
                ["C:/src"],
            )
            # -> [{'source_path': 'C:\\src\\a.txt', 'dest_dir': 'C:\\work', ...}, ...]
        """
        deduped_sources: list[Path] = self._deduplicate_selected_paths(source_paths)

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

        # 異なる親フォルダから同名エントリを同時コピーする際の衝突を事前一括検知する
        seen_dest_names: set[str] = set()
        plans: list[fws_types_file_workflow_filer.FwsCopyPlan] = []
        for src_path in deduped_sources:
            name_key: str = src_path.name.lower()
            if name_key in seen_dest_names:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_COPY_DEST_NAME_CONFLICT,
                        [src_path.name],
                    )
                )
            seen_dest_names.add(name_key)

            is_dir: bool = src_path.is_dir()
            dest_path, exists = self._validate_copy_target(
                src_path,
                is_dir,
                dest_dir_path,
                source_root_dirs,
            )
            plans.append(
                {
                    "source_path": str(src_path),
                    "dest_dir": str(dest_dir_path),
                    "dest_path": str(dest_path),
                    "is_dir": is_dir,
                    "exists": exists,
                }
            )
        return plans

    def execute_copy_plans(
        self,
        plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan],
        source_root_dirs: Sequence[str],
        dest_root_dir: str,
    ) -> list[fws_types_file_workflow_filer.FwsCopyResult]:
        """
        Summary:
            検証済みコピー計画リストを全件再検証した上で順次コピー実行します。
        Description:
            確認ダイアログ表示中の状態変化・シンボリックリンク差し替え（TOCTOU）に備え、
            コピー実行前に全件の存在・種別・コピー先ディレクトリ・参照元複数ルート保護・
            コピー先内同名衝突・自己/配下再帰・種別整合を再検証します。
            全件通過後にディレクトリは shutil.copytree(dirs_exist_ok=True)、
            ファイルは fws_file.copy_file() で順次複製します。
        Args:
            plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan] - build_copy_plans() が返したコピー計画列。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
            dest_root_dir: str - コピー先ペインのルートディレクトリパス。
        Returns:
            list[fws_types_file_workflow_filer.FwsCopyResult] - コピー実行結果辞書リスト。
        Raises:
            ValueError - 実行直前の全件再検証で違反・衝突を検出した場合。
        Example:
            results = fws_business_file_workflow_filer_obj.execute_copy_plans(
                plans,
                ["C:/src"],
                "C:/work",
            )
            # -> [{'source_path': '...', 'dest_path': '...', 'is_dir': False, 'overwritten': False}]
        """
        if not plans:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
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

        # フェーズ1: 1件も実行する前に全件の整合性と衝突を一括再検証する
        seen_dest_names: set[str] = set()
        validated_targets: list[tuple[Path, bool, Path]] = []
        for plan in plans:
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

            name_key: str = src_path.name.lower()
            if name_key in seen_dest_names:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_COPY_DEST_NAME_CONFLICT,
                        [src_path.name],
                    )
                )
            seen_dest_names.add(name_key)

            dest_path, _ = self._validate_copy_target(
                src_path,
                is_dir,
                dest_dir_path,
                source_root_dirs,
            )
            validated_targets.append((src_path, is_dir, dest_path))

        # フェーズ2: 再検証を通過した計画を順次コピー実行する
        results: list[fws_types_file_workflow_filer.FwsCopyResult] = []
        for src_path, is_dir, dest_path in validated_targets:
            overwritten: bool = dest_path.exists()
            if is_dir:
                shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
            else:
                fws_file.copy_file(src_path, dest_path)
            results.append(
                {
                    "source_path": str(src_path),
                    "dest_path": str(dest_path),
                    "is_dir": is_dir,
                    "overwritten": overwritten,
                }
            )
        return results

    def build_move_plans(
        self,
        source_paths: Sequence[str],
        work_root_dir: str,
        dest_selected_path: str,
        dest_root_dir: str,
        source_root_dirs: Sequence[str],
    ) -> list[fws_types_file_workflow_filer.FwsCopyPlan]:
        """
        Summary:
            作業領域から出力先への移動対象と移動先の安全性を一括検証して計画リストを構築します。
        Description:
            まず作業領域ルート自体が参照元（左ペイン）保護ルートと完全一致していないか検証し、
            次に build_copy_plans() でコピー計画全件を事前検証します。
            最後に各移動元が作業領域ルート自身または参照元保護ルートと一致しないことを検証し、
            1件でも違反があれば ValueError を送出します。
        Args:
            source_paths: Sequence[str] - 移動元ファイルまたはディレクトリパス列。
            work_root_dir: str - 作業領域（中央ペイン）のルートディレクトリパス。
            dest_selected_path: str - 出力先（右ペイン）で選択中の基準パス。
            dest_root_dir: str - 出力先（右ペイン）のルートディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            list[fws_types_file_workflow_filer.FwsCopyPlan] - 検証済みの移動計画辞書リスト。
        Raises:
            ValueError - コピー計画検証違反、移動元の参照元ルート一致、または作業領域ルート自体の移動に該当する場合。
        Example:
            plans = fws_business_file_workflow_filer_obj.build_move_plans(
                ["C:/work/a.txt"],
                "C:/work",
                "",
                "C:/dest",
                ["C:/src"],
            )
            # -> [{'source_path': 'C:\\work\\a.txt', 'dest_dir': 'C:\\dest', ...}]
        """
        matched_work_root: str = self._find_matching_protected_dir(
            work_root_dir,
            source_root_dirs,
        )
        if matched_work_root:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_PROTECTED,
                    [matched_work_root],
                )
            )

        plans: list[fws_types_file_workflow_filer.FwsCopyPlan] = self.build_copy_plans(
            source_paths,
            dest_selected_path,
            dest_root_dir,
            source_root_dirs,
        )

        # 全件のコピー計画が通った後で、移動元固有の削除禁止条件（ルート自身・保護ルート一致）を検証する
        resolved_work_root: Path | None = (
            Path(work_root_dir).resolve() if work_root_dir.strip() else None
        )
        for plan in plans:
            src_path: Path = Path(plan["source_path"]).resolve()
            if resolved_work_root is not None and src_path == resolved_work_root:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_ROOT_INVALID,
                        [str(src_path)],
                    )
                )
            matched_source_root: str = self._find_matching_protected_dir(
                src_path,
                source_root_dirs,
            )
            if matched_source_root:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_PROTECTED,
                        [matched_source_root],
                    )
                )
        return plans

    def delete_moved_sources(
        self,
        plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan],
        work_root_dir: str,
        source_root_dirs: Sequence[str],
    ) -> None:
        """
        Summary:
            コピー完了後の移動元ファイル・フォルダを安全再検証した上で順次削除します。
        Description:
            削除直前に作業領域ルートおよび全移動元の参照元保護ルート一致・作業領域ルート自身一致を
            再検証（TOCTOU対策）し、安全確認通過後に削除を実行します。
            複数件中に削除エラー（OSError）が発生した場合は他件の削除も継続し、
            最後にエラー内容を集約して OSError を送出します。
        Args:
            plans: Sequence[fws_types_file_workflow_filer.FwsCopyPlan] - コピー完了済みの移動計画列。
            work_root_dir: str - 作業領域（中央ペイン）のルートディレクトリパス。
            source_root_dirs: Sequence[str] - 保護対象の参照元（左ペイン）ルートディレクトリパス列。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError - 削除直前の再検証で保護ルート一致または作業領域ルート自身一致を検出した場合。
            OSError - 1件以上の移動元削除に失敗した場合。
        Example:
            fws_business_file_workflow_filer_obj.delete_moved_sources(
                plans,
                "C:/work",
                ["C:/src"],
            )
            # -> None
        """
        matched_work_root: str = self._find_matching_protected_dir(
            work_root_dir,
            source_root_dirs,
        )
        if matched_work_root:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_PROTECTED,
                    [matched_work_root],
                )
            )

        # フェーズ1: 削除直前に全件の TOCTOU 再検証を実施する
        resolved_work_root: Path | None = (
            Path(work_root_dir).resolve() if work_root_dir.strip() else None
        )
        for plan in plans:
            resolved_src: Path = Path(plan["source_path"]).resolve()
            if resolved_work_root is not None and resolved_src == resolved_work_root:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_ROOT_INVALID,
                        [str(resolved_src)],
                    )
                )
            matched_source_root: str = self._find_matching_protected_dir(
                resolved_src,
                source_root_dirs,
            )
            if matched_source_root:
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_MOVE_SOURCE_PROTECTED,
                        [matched_source_root],
                    )
                )

        # フェーズ2: 全件検証通過後に削除を実行し、個別エラーは集約して送出する
        errors: list[str] = []
        for plan in plans:
            src_path: Path = Path(plan["source_path"])
            try:
                if src_path.is_dir() and not src_path.is_symlink():
                    shutil.rmtree(src_path)
                elif src_path.exists() or src_path.is_symlink():
                    src_path.unlink()
            except OSError as err:
                errors.append(f"{src_path}: {err}")
        if errors:
            raise OSError("\n".join(errors))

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
            ファイル存在・拡張子（共通マスタ GC0002 / GC0003、既定 .bat / .cmd / .vbs / .vbe、大文字小文字無視）・
            作業ディレクトリ解決・左ペイン同一ルート保護を検証した上で、拡張子に応じた起動設定を返します。
            GC0003（既定 .vbs / .vbe）はダブルクリック相当の再現として引数なし・スクリプト親フォルダを cwd とし、
            wscript.exe //nologo による同期実行計画を構築します。
            GC0002（既定 .bat / .cmd）は Windows cmd.exe /c のクォート剥がし不具合を回避する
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
        supported_label: str = " / ".join(
            fws_const_file_workflow_filer.SUPPORTED_BATCH_EXTENSIONS
        )
        if not cleaned_batch:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_FILE_EXT_INVALID,
                    [cleaned_batch, supported_label],
                )
            )
        # シンボリックリンク偽装（run.bat -> target.exe 等）を遮断するため解決後の実体で種別・拡張子を検証する
        batch_path: Path = Path(cleaned_batch).resolve()
        suffix_lower: str = batch_path.suffix.lower()
        if (
            not batch_path.is_file()
            or suffix_lower
            not in fws_const_file_workflow_filer.SUPPORTED_BATCH_EXTENSIONS
        ):
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_BATCH_FILE_EXT_INVALID,
                    [cleaned_batch, supported_label],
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

        if suffix_lower in fws_const_file_workflow_filer.WSCRIPT_BATCH_EXTENSIONS:
            # WScript 対象拡張子はダブルクリック相当を再現するため引数なし・スクリプト親フォルダを cwd として同期実行する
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
    def _deduplicate_selected_paths(
        self,
        source_paths: Sequence[str],
    ) -> list[Path]:
        """
        Summary:
            複数選択パスの存在検証および親子包含・完全重複の除外を行います。
        Description:
            空文字除外後に1件でも不存在パスがあれば ValueError を送出します。
            階層が浅い順に評価し、既に採用済みディレクトリの配下（is_relative_to）にあたる子パスと
            同一パスを除外した上で、元の選択順を保って返却します。
        Args:
            source_paths: Sequence[str] - 選択されたコピー元パス列。
        Returns:
            list[Path] - 存在確認・重複除外済みの解決済み Path リスト。
        Raises:
            ValueError - 選択件数が0件または不存在パスが含まれる場合。
        """
        resolved_paths: list[Path] = []
        for raw_path in source_paths:
            cleaned: str = raw_path.strip()
            if not cleaned:
                continue
            resolved: Path = Path(cleaned).resolve()
            if not resolved.is_dir() and not resolved.is_file():
                raise ValueError(
                    fws_const_file_workflow_filer.get_message(
                        fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
                    )
                )
            resolved_paths.append(resolved)

        if not resolved_paths:
            raise ValueError(
                fws_const_file_workflow_filer.get_message(
                    fws_const_file_workflow_filer.MSG_WARN_SOURCE_NOT_SELECTED
                )
            )

        # 浅い階層から採用することで親フォルダ選択時にその配下の子選択を確実に除外する
        kept_entries: list[tuple[Path, bool]] = []
        kept_paths_set: set[Path] = set()
        for path in sorted(resolved_paths, key=self._get_path_depth):
            if any(
                path == kept_path or (kept_is_dir and path.is_relative_to(kept_path))
                for kept_path, kept_is_dir in kept_entries
            ):
                continue
            kept_entries.append((path, path.is_dir()))
            kept_paths_set.add(path)

        ordered_unique: list[Path] = []
        emitted: set[Path] = set()
        for path in resolved_paths:
            if path in kept_paths_set and path not in emitted:
                ordered_unique.append(path)
                emitted.add(path)
        return ordered_unique

    @staticmethod
    def _get_path_depth(path: Path) -> int:
        """
        Summary:
            パスの階層深さ（parts 長）を返します。
        Args:
            path: Path - 判定対象のパス。
        Returns:
            int - パスの構成要素数。
        """
        return len(path.parts)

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
            build_copy_plans() と execute_copy_plans() の双方から共通利用し、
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
