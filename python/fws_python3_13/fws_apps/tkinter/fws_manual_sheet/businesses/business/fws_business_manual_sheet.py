"""
Summary:
    手順書シート管理アプリケーションのビジネスロジックモジュール。
Description:
    手順書の検索、取得、入力検証、リビジョン追記保存、原本からの実行用コピー生成、
    および論理削除に関する業務処理を提供します。
Attachment:
    なし
Version:
    0.1.0.0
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
            キーワードおよび種別で最新手順書一覧を検索します。
        Description:
            検索キーワードの前後空白を除去し、データアクセス層へ検索を委譲します。
        Args:
            keyword: str - 検索キーワード文字列。
            sheet_type: str - シート種別コード（ALL / TEMPLATE / EXECUTION）。
        Returns:
            list[dict[str, Any]] - 検索結果の手順書サマリ辞書リスト。
        """
        return self._fws_database_access_manual_sheet_obj.select_latest_manuals(
            keyword.strip(),
            sheet_type,
        )

    def get_manual(self, manual_id: str) -> dict[str, Any]:
        """
        Summary:
            指定された manual_id の最新手順書詳細とセル辞書を取得します。
        Description:
            データアクセス層からレコードを取得し、sheet_json をパースして
            cells 辞書を付与した状態で返却します。
        Args:
            manual_id: str - 取得対象の手順書ID。
        Returns:
            dict[str, Any] - セルデータ（cells）を含む手順書レコード辞書。
        """
        record: dict[str, Any] = self._fws_database_access_manual_sheet_obj.select_manual_by_id(
            manual_id
        )
        parsed_sheet: dict[str, Any] = json.loads(record["sheet_json"])
        record["cells"] = parsed_sheet.get("cells", {})
        return record

    def save_manual(
        self,
        manual_id: str,
        title: str,
        sheet_type: str,
        source_manual_id: str,
        cells: dict[str, str],
    ) -> str:
        """
        Summary:
            手順書を検証し、新規リビジョンとして追記保存します。
        Description:
            タイトルの必須チェックを行い、空文字セルを除外したセル辞書から検索用テキストと JSON を構築し、
            次期リビジョン番号を採番して登録します。
        Args:
            manual_id: str - 既存手順書ID（新規作成時は空文字）。
            title: str - 手順書タイトル。
            sheet_type: str - シート種別コード（TEMPLATE / EXECUTION）。
            source_manual_id: str - 複製元原本ID（該当なし時は空文字）。
            cells: dict[str, str] - セル座標キーと入力値の辞書。
        Returns:
            str - 保存された手順書の manual_id。
        """
        trimmed_title: str = title.strip()
        if not trimmed_title:
            raise ValueError("タイトルを入力してください。")

        # 改訂履歴を保持するため既存行は上書きせず、次期リビジョン番号を採番して追記する
        target_id: str = manual_id if manual_id else self._generate_manual_id()
        next_revision: int = self._fws_database_access_manual_sheet_obj.select_next_revision(
            target_id
        )
        # 空セルを除外した疎マップのみを JSON 化し、同時に全文検索用のフラット文字列を生成する
        cleaned_cells: dict[str, str] = {key: val for key, val in cells.items() if val}
        search_text: str = "\n".join(cleaned_cells.values())
        sheet_json: str = json.dumps({"cells": cleaned_cells}, ensure_ascii=False)
        now_text: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        record: dict[str, Any] = {
            "manual_id": target_id,
            "revision": next_revision,
            "title": trimmed_title,
            "sheet_type": sheet_type,
            "source_manual_id": source_manual_id,
            "search_text": search_text,
            "sheet_json": sheet_json,
            "created_at": now_text,
            "updated_at": now_text,
        }
        self._fws_database_access_manual_sheet_obj.insert_manual_revision(record)
        return target_id

    def create_execution_copy(self, template_manual_id: str) -> str:
        """
        Summary:
            原本手順書を複製して独立した実行記録シートを作成します。
        Description:
            指定された手順書が原本（TEMPLATE）であることを検証した上で、
            実行日付付きタイトルの実行記録（EXECUTION）として新規保存します。
        Args:
            template_manual_id: str - 複製元となる原本手順書ID。
        Returns:
            str - 新規作成された実行記録の manual_id。
        """
        # 原本のみを複製元として許可し、実行記録（EXECUTION）からさらに派生複製されるのを防ぐ
        source: dict[str, Any] = self.get_manual(template_manual_id)
        if source["sheet_type"] != fws_const_manual_sheet.SHEET_TYPE_TEMPLATE:
            raise ValueError("原本手順書を選択してください。")

        # manual_id="" で独立した別レコードのスナップショットとして保存し、実行時の書換が原本へ波及しないよう分離する
        copy_title: str = f"【実行_{datetime.now().strftime('%Y%m%d')}】{source['title']}"
        return self.save_manual(
            manual_id="",
            title=copy_title,
            sheet_type=fws_const_manual_sheet.SHEET_TYPE_EXECUTION,
            source_manual_id=template_manual_id,
            cells=dict(source["cells"]),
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
        """
        now_text: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_manual_sheet_obj.logical_delete_manual(manual_id, now_text)
    #endregion

    #region Private Methods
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
