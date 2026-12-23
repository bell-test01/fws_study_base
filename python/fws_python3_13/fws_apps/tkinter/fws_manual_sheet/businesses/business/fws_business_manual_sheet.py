"""
Summary:
    手順書シート管理アプリケーションのビジネスロジックモジュール。
Description:
    手順書の検索、取得、入力検証、新規登録・上書き保存、原本からの実行用コピー生成、
    および論理削除に関する業務処理を提供します。
Attachment:
    なし
Version:
    0.10.0.0
"""
#region imports
from datetime import datetime
import json
from pathlib import Path
from typing import Any
import uuid

from fws_apps.tkinter.fws_manual_sheet.businesses.database_access import (
    fws_database_access_manual_sheet,
)
from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
#endregion


#region classes
class FwsBusinessManualSheet:
    """
    Summary:
        手順書シート管理の業務ロジッククラス。
    Description:
        DatabaseAccess 層を呼び出してデータの永続化・検索を行い、
        タイトル検証や JSON シリアライズ、実行コピー生成などの業務処理を担います。
    Example:
        fws_business_manual_sheet_obj = FwsBusinessManualSheet(db_path, init_sql_path)
        # -> <FwsBusinessManualSheet instance>
    """

    #region Constructor
    def __init__(self, db_path: Path, init_sql_path: Path) -> None:
        """
        Summary:
            データアクセス層を生成し、データベースを初期化します。
        Description:
            FwsDatabaseAccessManualSheet インスタンスを生成して保持し、
            テーブル初期化処理を実行します。
        Args:
            db_path: Path - SQLite データベースファイルパス。
            init_sql_path: Path - テーブル初期化用 SQL ファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_manual_sheet_obj = FwsBusinessManualSheet(db_path, init_sql_path)
            # -> <FwsBusinessManualSheet instance>
        """
        self._fws_database_access_manual_sheet_obj: (
            fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet
        ) = fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet(
            db_path,
            init_sql_path,
        )
        """fws_database_access_manual_sheet.FwsDatabaseAccessManualSheet - データアクセス層インスタンス"""
        self._fws_database_access_manual_sheet_obj.initialize_db()
    #endregion

    #region Public Methods
    def search_manuals(self, keyword: str, sheet_type: str) -> list[dict[str, Any]]:
        """
        Summary:
            キーワードおよび種別で手順書一覧を検索します。
        Description:
            検索キーワードの前後空白を除去し、データアクセス層へ種別別検索を委譲します。
        Args:
            keyword: str - 検索キーワード文字列。
            sheet_type: str - シート種別コード（TEMPLATE / EXECUTION）。
        Returns:
            list[dict[str, Any]] - 検索結果の手順書サマリ辞書リスト。
        Example:
            manuals = fws_business_manual_sheet_obj.search_manuals("点検", "TEMPLATE")
            # -> [{"manual_id": "M2026...", "title": "点検手順書", ...}]
        """
        return self._fws_database_access_manual_sheet_obj.select_manuals_by_type(
            keyword.strip(),
            sheet_type,
        )

    def get_manual(self, manual_id: str) -> dict[str, Any]:
        """
        Summary:
            指定された manual_id の手順書詳細とセル辞書・列幅マップ・罫線マップ・ワークフロー情報を取得します。
        Description:
            データアクセス層からレコードを取得し、sheet_json をパースして
            cells 辞書・正規化済み col_widths 辞書・正規化済み borders 辞書（未保存時は {}）および
            workflow 情報（未保存時は None）を付与した状態で返却します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            dict[str, Any] - セルデータ（cells）・列幅マップ（col_widths）・罫線マップ（borders）・ワークフロー（workflow）・メモ（memo）を含む手順書レコード辞書。
        Example:
            manual = fws_business_manual_sheet_obj.get_manual("M20260101_0001")
            # -> {"manual_id": "M20260101_0001", "cells": {"R0C0": "開始"}, "col_widths": {0: 200}, "borders": {"R0C0": "trbl"}, "memo": "", ...}
        """
        record: dict[str, Any] = self._fws_database_access_manual_sheet_obj.select_manual_by_id(
            manual_id
        )
        parsed_sheet: dict[str, Any] = json.loads(record["sheet_json"])
        record["cells"] = parsed_sheet.get("cells", {})
        record["col_widths"] = self._normalize_col_widths(parsed_sheet.get("col_widths", {}))
        record["borders"] = self._normalize_borders(parsed_sheet.get("borders", {}))
        record["workflow"] = parsed_sheet.get("workflow")
        return record

    def save_manual(
        self,
        manual_id: str,
        title: str,
        sheet_type: str,
        source_manual_id: str,
        cells: dict[str, str],
        col_widths: dict[int, int],
        borders: dict[str, str],
        memo: str,
        workflow: dict[str, Any] | None = None,
    ) -> str:
        """
        Summary:
            手順書を検証し、新規登録または上書き更新で保存します。
        Description:
            タイトルの必須チェックを行い、空文字セルを除外したセル辞書、
            正規化後に既定幅と異なる列のみを残した列幅マップ（非空時のみ文字列キー昇順で格納）、
            正規化済みの罫線マップ（非空時のみ格納）、
            およびノードを1件以上持つワークフロー情報から JSON を構築します。
            manual_id が空の場合は採番して新規登録し、非空の場合は既存レコードを上書き更新します。
        Args:
            manual_id: str - 既存手順書ID（新規作成時は空文字）。
            title: str - 手順書タイトル。
            sheet_type: str - シート種別コード（TEMPLATE / EXECUTION）。
            source_manual_id: str - 複製元原本ID（該当なし時は空文字）。
            cells: dict[str, str] - セル座標キーと入力値の辞書。
            col_widths: dict[int, int] - 既定幅から変更された列インデックスと列幅（ピクセル）の辞書。
            borders: dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の辞書。
            memo: str - 手順書に紐付くメモ本文。
            workflow: dict[str, Any] | None - ワークフロー座標・エッジ辞書（省略または0件時は未格納）。
        Returns:
            str - 保存された手順書の manual_id。
        Example:
            manual_id = fws_business_manual_sheet_obj.save_manual("", "手順書A", "TEMPLATE", "", {"R0C0": "開始"}, {0: 200}, {"R0C0": "trbl"}, "メモ")
            # -> "M20260101120000123_ab12"
        """
        trimmed_title: str = title.strip()
        if not trimmed_title:
            raise ValueError("タイトルを入力してください。")

        # 空セルを除外した疎マップのみを JSON 化し、同時に全文検索用のフラット文字列を生成する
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
        now_text: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if manual_id:
            update_record: dict[str, Any] = {
                "manual_id": manual_id,
                "title": trimmed_title,
                "search_text": search_text,
                "sheet_json": sheet_json,
                "memo": memo,
                "updated_at": now_text,
            }
            self._fws_database_access_manual_sheet_obj.update_manual(update_record)
            return manual_id

        new_manual_id: str = self._generate_manual_id()
        insert_record: dict[str, Any] = {
            "manual_id": new_manual_id,
            "title": trimmed_title,
            "sheet_type": sheet_type,
            "source_manual_id": source_manual_id,
            "search_text": search_text,
            "sheet_json": sheet_json,
            "memo": memo,
            "created_at": now_text,
            "updated_at": now_text,
        }
        self._fws_database_access_manual_sheet_obj.insert_manual(insert_record)
        return new_manual_id

    def create_execution_copy(self, template_manual_id: str) -> str:
        """
        Summary:
            原本手順書を複製して独立した実行記録シートを作成します。
        Description:
            指定された手順書が原本（TEMPLATE）であることを検証した上で、
            原本と同タイトル・セル・列幅・罫線・メモ・ワークフローを持つ実行記録（EXECUTION）として新規保存します。
        Args:
            template_manual_id: str - 複製元となる原本手順書ID。
        Returns:
            str - 新規作成された実行記録の manual_id。
        Example:
            new_id = fws_business_manual_sheet_obj.create_execution_copy("M20260101_0001")
            # -> "M20260101120500456_cd34"
        """
        # 原本のみを複製元として許可し、実行記録（EXECUTION）からさらに派生複製されるのを防ぐ
        source: dict[str, Any] = self.get_manual(template_manual_id)
        if source["sheet_type"] != fws_const_manual_sheet.SHEET_TYPE_TEMPLATE:
            raise ValueError("原本手順書を選択してください。")

        # manual_id="" で独立した別レコードとして保存し、実行時の書換が原本へ波及しないよう分離する
        return self.save_manual(
            manual_id="",
            title=str(source["title"]),
            sheet_type=fws_const_manual_sheet.SHEET_TYPE_EXECUTION,
            source_manual_id=template_manual_id,
            cells=dict(source["cells"]),
            col_widths=dict(source["col_widths"]),
            borders=dict(source["borders"]),
            memo=str(source["memo"]),
            workflow=source["workflow"],
        )

    def delete_manual(self, manual_id: str) -> None:
        """
        Summary:
            指定された手順書を論理削除します。
        Description:
            現在日時を更新日時として設定し、データアクセス層へ論理削除を委譲します。
        Args:
            manual_id: str - 削除対象の手順書ID。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_manual_sheet_obj.delete_manual("M20260101_0001")
            # -> 対象手順書が論理削除される
        """
        now_text: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_manual_sheet_obj.logical_delete_manual(manual_id, now_text)
    #endregion

    #region Private Methods
    def _normalize_col_widths(self, raw_col_widths: Any) -> dict[int, int]:
        """
        Summary:
            列幅マップを検証・正規化して既定幅と異なる非負整数列のみを返します。
        Description:
            dict 以外・非整数キーまたは値・負数インデックスを除外し、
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
            cleaned_sides: str = "".join(side for side in valid_sides if side in raw_val)
            if cleaned_sides:
                normalized[f"R{int(row_text)}C{int(col_text)}"] = cleaned_sides
        return normalized

    def _generate_manual_id(self) -> str:
        """
        Summary:
            一意な手順書IDを生成します。
        Description:
            ミリ秒精度の日時文字列と4桁のランダム16進数を組み合わせて一意IDを生成します。
        Args:
            なし
        Returns:
            str - 生成された手順書ID。
        """
        return f"{datetime.now().strftime('M%Y%m%d%H%M%S%f')[:-3]}_{uuid.uuid4().hex[:4]}"
    #endregion
#endregion
