"""
Summary:
    マニュアルシートアプリの業務ロジックモジュール。
Description:
    手順書の検索ツリー構築、シート JSON のシリアライズ／デシリアライズ、
    入力検証、ID 採番、原本からの実行シート複製、および論理削除制御を担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from datetime import datetime
import json
from pathlib import Path
from typing import Any
import uuid

from fws_lib.general import fws_common_master

from fws_apps.tkinter.fws_manual_sheet.businesses.database_access import (
    fws_database_access_manual_sheet,
)
from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.constant import fws_types_manual_sheet
#endregion


#region classes
class FwsBusinessManualSheet:
    """
    Summary:
        手順書シート管理の業務ロジックを提供するクラス。
    Description:
        下位層の FwsDatabaseAccessManualSheet を内部で生成し、
        階層ツリー検索、詳細取得、新規・更新保存、実行シート複製、削除件数確認、論理削除を提供します。
    Example:
        fws_business_manual_sheet_obj = FwsBusinessManualSheet(Path("db/fws_manual_sheet.db"))
        # -> <FwsBusinessManualSheet object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            手順書業務ロジックを初期化し、内部 DAO を生成します。
        Description:
            指定された DB パスで FwsDatabaseAccessManualSheet インスタンスを生成して保持します。
        Args:
            db_path: Path - 自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_manual_sheet_obj = FwsBusinessManualSheet(Path("db/fws_manual_sheet.db"))
            # -> <FwsBusinessManualSheet object>
        """
        self._fws_database_access_manual_sheet_obj: fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet = (
            fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet(db_path)
        )
        """fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet - 手順書テーブル DAO"""
    #endregion

    #region Public Methods
    def search_manual_tree(self, keyword: str) -> list[fws_types_manual_sheet.FwsManualSheetTreeNode]:
        """
        Summary:
            検索キーワードに基づき原本・実行シートの階層ツリー構造を構築して返却します。
        Description:
            キーワード空文字時は全原本と全配下実行シートを自動展開なしで返します。
            キーワード指定時は、原本一致なら配下全件を表示して子があれば自動展開、
            原本不一致でも一致する実行シートがあれば一致子のみを表示して自動展開します。
        Args:
            keyword: str - 検索キーワード文字列。
        Returns:
            list[fws_types_manual_sheet.FwsManualSheetTreeNode] - 階層ツリー表示用原本ノード一覧。
        Example:
            nodes = fws_business_manual_sheet_obj.search_manual_tree("手順")
            # -> [{'manual_id': 'M...', 'title': '作業手順A', 'executions': [...], 'should_expand': True}]
        """
        trimmed_keyword: str = keyword.strip()
        rows: list[fws_types_manual_sheet.FwsManualSheetSearchRow] = (
            self._fws_database_access_manual_sheet_obj.select_active_manuals(trimmed_keyword)
        )

        # DB 側の title ASC, manual_id ASC 順を維持したまま原本リストと親別子辞書へ仕分ける
        templates: list[fws_types_manual_sheet.FwsManualSheetSearchRow] = []
        executions_by_source: dict[str, list[fws_types_manual_sheet.FwsManualSheetSearchRow]] = {}
        for row in rows:
            if row["sheet_type"] == fws_const_manual_sheet.SHEET_TYPE_TEMPLATE:
                templates.append(row)
            else:
                executions_by_source.setdefault(row["source_manual_id"], []).append(row)

        tree_nodes: list[fws_types_manual_sheet.FwsManualSheetTreeNode] = []
        for template_row in templates:
            template_id: str = template_row["manual_id"]
            children: list[fws_types_manual_sheet.FwsManualSheetSearchRow] = (
                executions_by_source.get(template_id, [])
            )

            if trimmed_keyword == "":
                selected_children: list[fws_types_manual_sheet.FwsManualSheetSearchRow] = children
                should_expand: bool = False
            elif template_row["is_matched"] == 1:
                selected_children = children
                should_expand = bool(children)
            else:
                selected_children = [child for child in children if child["is_matched"] == 1]
                if not selected_children:
                    continue
                should_expand = True

            tree_nodes.append(
                {
                    "manual_id": template_id,
                    "title": template_row["title"],
                    "executions": [self._to_summary(child) for child in selected_children],
                    "should_expand": should_expand,
                }
            )
        return tree_nodes

    def get_manual(self, manual_id: str) -> fws_types_manual_sheet.FwsManualSheetDetail:
        """
        Summary:
            指定した手順書IDの詳細データと展開済みシート情報を取得します。
        Description:
            DB からレコードを取得し、sheet_json をパースして
            正規化済みの col_widths / borders、cells、および workflow（未保存時は None）を展開します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            fws_types_manual_sheet.FwsManualSheetDetail - 展開済みシート情報を含む手順書詳細辞書。
        Raises:
            ValueError: 対象の未削除手順書が存在しない場合。
        Example:
            detail = fws_business_manual_sheet_obj.get_manual("M20261226120000123_ab12")
            # -> {'manual_id': 'M20261226120000123_ab12', 'cells': {'R0C0': '手順1'}, ...}
        """
        row: dict[str, Any] = self._fws_database_access_manual_sheet_obj.select_manual_by_id(
            manual_id
        )
        sheet_json: str = row["sheet_json"]
        parsed_payload: dict[str, Any] = json.loads(sheet_json)

        raw_cells: dict[str, Any] = parsed_payload.get("cells", {})
        cells: dict[str, str] = {
            str(key): str(val) for key, val in raw_cells.items() if val
        }
        col_widths: dict[int, int] = self._normalize_col_widths(
            parsed_payload.get("col_widths", {})
        )
        borders: dict[str, str] = self._normalize_borders(
            parsed_payload.get("borders", {})
        )
        workflow: dict[str, Any] | None = parsed_payload.get("workflow")

        return {
            "manual_id": row["manual_id"],
            "title": row["title"],
            "sheet_type": row["sheet_type"],
            "source_manual_id": row["source_manual_id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "search_text": row["search_text"],
            "sheet_json": sheet_json,
            "memo": row["memo"],
            "cells": cells,
            "col_widths": col_widths,
            "borders": borders,
            "workflow": workflow,
        }

    def save_manual(
        self,
        manual_id: str,
        title: str,
        sheet_type: str,
        source_manual_id: str,
        cells: dict[str, str],
        col_widths: dict[int, int],
        borders: dict[str, str],
        memo: str = "",
        workflow: dict[str, Any] | None = None,
    ) -> str:
        """
        Summary:
            手順書を新規登録または上書き更新し、手順書IDを返却します。
        Description:
            タイトル前後トリム後に空文字を検証し、非空セル・正規化済み列幅・正規化済み罫線・
            ノードを1件以上持つワークフロー情報を JSON 化して保存します。
            manual_id が空文字の場合は新規採番して INSERT し、非空の場合は既存レコードを UPDATE します。
        Args:
            manual_id: str - 更新対象の手順書ID（新規登録時は空文字）。
            title: str - 手順書タイトル。
            sheet_type: str - 手順書種別（TEMPLATE / EXECUTION）。
            source_manual_id: str - 複製元原本手順書ID（原本の場合は空文字）。
            cells: dict[str, str] - セル座標キーと文字列値の辞書。
            col_widths: dict[int, int] - 列インデックスと列幅（px）の辞書。
            borders: dict[str, str] - セル座標キーと罫線辺コードの辞書。
            memo: str - 手順書メモ。既定値は空文字。
            workflow: dict[str, Any] | None - ワークフロー座標・エッジ辞書（省略または0件時は未格納）。
        Returns:
            str - 保存された手順書ID。
        Raises:
            ValueError: トリム後のタイトルが空文字の場合。
        Example:
            saved_id = fws_business_manual_sheet_obj.save_manual(
                "",
                "作業手順A",
                "TEMPLATE",
                "",
                {"R0C0": "手順1"},
                {},
                {},
            )
            # -> 'M20261226120000123_ab12'
        """
        trimmed_title: str = title.strip()
        if not trimmed_title:
            raise ValueError(
                fws_common_master.get_message(fws_const_manual_sheet.MSG_WARN_TITLE_REQUIRED)
            )

        cleaned_cells: dict[str, str] = {key: val for key, val in cells.items() if val}
        search_text: str = "\n".join(cleaned_cells.values())

        sheet_payload: dict[str, Any] = {"cells": cleaned_cells}
        # 全列が既定幅の場合は col_widths キーを省略して JSON を肥大化させない
        normalized_col_widths: dict[int, int] = self._normalize_col_widths(col_widths)
        if normalized_col_widths:
            sheet_payload["col_widths"] = {
                str(col): width for col, width in sorted(normalized_col_widths.items())
            }
        # 罫線未設定時は borders キーを省略して JSON を肥大化させない
        normalized_borders: dict[str, str] = self._normalize_borders(borders)
        if normalized_borders:
            sheet_payload["borders"] = normalized_borders
        # ノードが1件以上存在する場合のみ workflow キーを保存し、空シートの JSON を肥大化させない
        if workflow is not None and workflow.get("nodes"):
            sheet_payload["workflow"] = workflow

        sheet_json: str = json.dumps(sheet_payload, ensure_ascii=False)
        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")

        if manual_id:
            self._fws_database_access_manual_sheet_obj.update_manual(
                {
                    "manual_id": manual_id,
                    "title": trimmed_title,
                    "search_text": search_text,
                    "sheet_json": sheet_json,
                    "memo": memo,
                    "updated_at": now_iso,
                }
            )
            return manual_id

        new_manual_id: str = (
            f"M{now:%Y%m%d%H%M%S}{now.microsecond // 1000:03d}_{uuid.uuid4().hex[:4]}"
        )
        self._fws_database_access_manual_sheet_obj.insert_manual(
            {
                "manual_id": new_manual_id,
                "title": trimmed_title,
                "sheet_type": sheet_type,
                "source_manual_id": source_manual_id,
                "search_text": search_text,
                "sheet_json": sheet_json,
                "memo": memo,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        )
        return new_manual_id

    def create_execution_copy(self, template_manual_id: str) -> str:
        """
        Summary:
            原本手順書を複製して新しい実行シートを作成し、手順書IDを返却します。
        Description:
            複製元が原本（TEMPLATE）でない場合は警告メッセージ付き ValueError を送出します。
            原本と同じタイトル・セル・列幅・罫線・メモ・ワークフローレイアウトを EXECUTION として新規保存します。
        Args:
            template_manual_id: str - 複製元の原本手順書ID。
        Returns:
            str - 新規作成された実行シートの手順書ID。
        Raises:
            ValueError: 複製元が存在しない、または原本手順書でない場合。
        Example:
            exec_id = fws_business_manual_sheet_obj.create_execution_copy("M20261226120000123_ab12")
            # -> 'M20261226120100456_cd34'
        """
        source: fws_types_manual_sheet.FwsManualSheetDetail = self.get_manual(template_manual_id)
        if source["sheet_type"] != fws_const_manual_sheet.SHEET_TYPE_TEMPLATE:
            raise ValueError(
                fws_common_master.get_message(fws_const_manual_sheet.MSG_WARN_TEMPLATE_ONLY_COPY)
            )
        return self.save_manual(
            manual_id="",
            title=source["title"],
            sheet_type=fws_const_manual_sheet.SHEET_TYPE_EXECUTION,
            source_manual_id=template_manual_id,
            cells=source["cells"],
            col_widths=source["col_widths"],
            borders=source["borders"],
            memo=source["memo"],
            workflow=source["workflow"],
        )

    def count_child_executions(self, manual_id: str) -> int:
        """
        Summary:
            指定された原本手順書に紐づく未削除の実行シート件数を取得します。
        Description:
            削除確認メッセージの出し分け用に DAO へ委譲して配下件数を返却します。
        Args:
            manual_id: str - 対象の手順書ID。
        Returns:
            int - 配下の未削除実行シート件数。
        Example:
            child_count = fws_business_manual_sheet_obj.count_child_executions("M20261226120000123_ab12")
            # -> 2
        """
        return self._fws_database_access_manual_sheet_obj.count_active_executions_by_source(
            manual_id
        )

    def delete_manual(self, manual_id: str) -> None:
        """
        Summary:
            指定した手順書および配下の実行シートを論理削除します。
        Description:
            現在日時を更新日時として DAO の一括論理削除処理へ委譲します。
        Args:
            manual_id: str - 削除対象の手順書ID。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_manual_sheet_obj.delete_manual("M20261226120000123_ab12")
            # -> None（対象と配下実行シートを論理削除）
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._fws_database_access_manual_sheet_obj.logical_delete_manual(manual_id, now_iso)
    #endregion

    #region Private Methods
    def _normalize_col_widths(self, raw_col_widths: Any) -> dict[int, int]:
        """
        Summary:
            列幅マップを検証・正規化して既定幅と異なる非負整数列のみを返します。
        Description:
            dict 以外・非整数キーまたは値・bool・負数インデックスを除外し、
            最小セル幅未満の値をクランプした上で既定セル幅と一致するエントリを除去します。
        Args:
            raw_col_widths: Any - JSON 復元値または外部から渡された列幅マップ。
        Returns:
            dict[int, int] - 正規化済みの {列インデックス: 列幅ピクセル} 辞書。
        """
        if not isinstance(raw_col_widths, dict):
            return {}
        normalized: dict[int, int] = {}
        default_width: int = fws_const_manual_sheet.DEFAULT_CELL_WIDTH
        min_width: int = fws_const_manual_sheet.MIN_CELL_WIDTH
        for raw_key, raw_val in raw_col_widths.items():
            # Python では bool が int のサブクラスのため、int() 変換前に明示除外する
            if isinstance(raw_key, bool) or isinstance(raw_val, bool):
                continue
            try:
                col_index: int = int(raw_key)
                width: int = int(raw_val)
            except (TypeError, ValueError):
                continue
            if col_index < 0:
                continue
            clamped_width: int = max(min_width, width)
            if clamped_width != default_width:
                normalized[col_index] = clamped_width
        return normalized

    def _normalize_borders(self, raw_borders: Any) -> dict[str, str]:
        """
        Summary:
            罫線マップを検証・正規化して有効な座標と辺コードのみを返します。
        Description:
            dict 以外・非文字列キーまたは値・不正な座標キーを除外し、
            辺コードを ("t", "r", "b", "l") 順で重複除去した上で非空エントリのみを返却します。
        Args:
            raw_borders: Any - JSON 復元値または外部から渡された罫線マップ。
        Returns:
            dict[str, str] - 正規化済みの {セル座標キー: 罫線辺コード} 辞書。
        """
        if not isinstance(raw_borders, dict):
            return {}
        valid_sides: tuple[str, ...] = ("t", "r", "b", "l")
        normalized: dict[str, str] = {}
        for raw_key, raw_val in raw_borders.items():
            if not isinstance(raw_key, str) or not isinstance(raw_val, str):
                continue
            if not raw_key.startswith("R") or "C" not in raw_key:
                continue
            row_text, col_text = raw_key[1:].split("C", 1)
            if not (row_text.isdigit() and col_text.isdigit()):
                continue
            # 辺コード順序を ("t", "r", "b", "l") に揃えて JSON 表現を決定論的に保つ
            cleaned_sides: str = "".join(side for side in valid_sides if side in raw_val)
            if cleaned_sides:
                normalized[f"R{int(row_text)}C{int(col_text)}"] = cleaned_sides
        return normalized

    def _to_summary(
        self,
        row: fws_types_manual_sheet.FwsManualSheetSearchRow,
    ) -> fws_types_manual_sheet.FwsManualSheetSummary:
        """
        Summary:
            検索行辞書から一致フラグを除いたサマリ辞書を生成します。
        Description:
            ツリーノードの実行シート配列へ渡すため、FwsManualSheetSummary 定義項目のみを抽出します。
        Args:
            row: fws_types_manual_sheet.FwsManualSheetSearchRow - 検索結果行辞書。
        Returns:
            fws_types_manual_sheet.FwsManualSheetSummary - サマリ辞書。
        """
        return {
            "manual_id": row["manual_id"],
            "title": row["title"],
            "sheet_type": row["sheet_type"],
            "source_manual_id": row["source_manual_id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
    #endregion
#endregion
