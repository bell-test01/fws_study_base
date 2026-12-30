"""
Summary:
    マニュアルシートアプリの TypedDict 型定義モジュール。
Description:
    DAO・Business・View・Event 層間で受け渡す手順書データの辞書構造を
    typing.TypedDict として集約定義します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from typing import Any, TypedDict
#endregion


#region classes
class FwsManualSheetSummary(TypedDict):
    """
    Summary:
        手順書一覧ツリー表示およびサマリ受け渡し用の辞書型定義。
    Description:
        本文 JSON や検索用テキストを除いた手順書の基本メタ情報を保持します。
    Example:
        summary: FwsManualSheetSummary = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A",
            "sheet_type": "TEMPLATE",
            "source_manual_id": "",
            "created_at": "2026-12-26T12:00:00.123",
            "updated_at": "2026-12-26T12:00:00.123",
        }
        # -> {'manual_id': 'M20261226120000123_ab12', ...}
    """

    manual_id: str
    """str - 手順書ID"""
    title: str
    """str - 手順書タイトル"""
    sheet_type: str
    """str - 手順書種別（TEMPLATE / EXECUTION）"""
    source_manual_id: str
    """str - 複製元原本手順書ID（原本の場合は空文字）"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsManualSheetSearchRow(FwsManualSheetSummary):
    """
    Summary:
        検索クエリ取得結果1行分の辞書型定義。
    Description:
        FwsManualSheetSummary に検索キーワード一致フラグ（0 または 1）を拡張します。
    Example:
        row: FwsManualSheetSearchRow = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A",
            "sheet_type": "TEMPLATE",
            "source_manual_id": "",
            "created_at": "2026-12-26T12:00:00.123",
            "updated_at": "2026-12-26T12:00:00.123",
            "is_matched": 1,
        }
        # -> {'manual_id': 'M20261226120000123_ab12', ..., 'is_matched': 1}
    """

    is_matched: int
    """int - 検索キーワード一致フラグ（1: 一致、0: 不一致）"""


class FwsManualSheetTreeNode(TypedDict):
    """
    Summary:
        左ペイン階層ツリーの原本ノード1件分の辞書型定義。
    Description:
        原本手順書と配下の実行シート一覧、および検索結果に基づく自動展開フラグを保持します。
    Example:
        node: FwsManualSheetTreeNode = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A",
            "executions": [],
            "should_expand": False,
        }
        # -> {'manual_id': 'M20261226120000123_ab12', 'title': '作業手順A', 'executions': [], 'should_expand': False}
    """

    manual_id: str
    """str - 原本手順書ID"""
    title: str
    """str - 原本手順書タイトル"""
    executions: list[FwsManualSheetSummary]
    """list[FwsManualSheetSummary] - 原本配下に表示する実行シート一覧"""
    should_expand: bool
    """bool - 描画時に親ノードを自動展開するかどうか"""


class FwsManualSheetDetail(FwsManualSheetSummary):
    """
    Summary:
        編集画面へ読み込む手順書詳細の辞書型定義。
    Description:
        DB レコード全項目に加え、sheet_json から展開したセル・列幅・罫線・ワークフローデータを保持します。
    Example:
        detail: FwsManualSheetDetail = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A",
            "sheet_type": "TEMPLATE",
            "source_manual_id": "",
            "created_at": "2026-12-26T12:00:00.123",
            "updated_at": "2026-12-26T12:00:00.123",
            "search_text": "手順1",
            "sheet_json": '{"cells": {"R0C0": "手順1"}}',
            "memo": "",
            "cells": {"R0C0": "手順1"},
            "col_widths": {},
            "borders": {},
            "workflow": None,
        }
        # -> {'manual_id': 'M20261226120000123_ab12', ..., 'cells': {'R0C0': '手順1'}}
    """

    search_text: str
    """str - 検索用テキスト"""
    sheet_json: str
    """str - シート本体 JSON 文字列"""
    memo: str
    """str - 手順書メモ"""
    cells: dict[str, str]
    """dict[str, str] - セル座標キーと文字列値の辞書"""
    col_widths: dict[int, int]
    """dict[int, int] - 列インデックスと列幅（px）の辞書"""
    borders: dict[str, str]
    """dict[str, str] - セル座標キーと罫線辺コードの辞書"""
    workflow: dict[str, Any] | None
    """dict[str, Any] | None - ワークフロー座標・エッジ辞書（未保存時は None）"""


class FwsManualSheetInsertRecord(TypedDict):
    """
    Summary:
        manual_sheets テーブルへの新規登録用レコード辞書型定義。
    Description:
        INSERT 文に必要な全カラム値を保持します。
    Example:
        record: FwsManualSheetInsertRecord = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A",
            "sheet_type": "TEMPLATE",
            "source_manual_id": "",
            "search_text": "手順1",
            "sheet_json": '{"cells": {"R0C0": "手順1"}}',
            "memo": "",
            "created_at": "2026-12-26T12:00:00.123",
            "updated_at": "2026-12-26T12:00:00.123",
        }
        # -> {'manual_id': 'M20261226120000123_ab12', ...}
    """

    manual_id: str
    """str - 手順書ID"""
    title: str
    """str - 手順書タイトル"""
    sheet_type: str
    """str - 手順書種別（TEMPLATE / EXECUTION）"""
    source_manual_id: str
    """str - 複製元原本手順書ID（原本の場合は空文字）"""
    search_text: str
    """str - 検索用テキスト"""
    sheet_json: str
    """str - シート本体 JSON 文字列"""
    memo: str
    """str - 手順書メモ"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsManualSheetUpdateRecord(TypedDict):
    """
    Summary:
        manual_sheets テーブルの既存レコード更新用辞書型定義。
    Description:
        UPDATE 文で上書き対象となる項目および主キーを保持します。
    Example:
        record: FwsManualSheetUpdateRecord = {
            "manual_id": "M20261226120000123_ab12",
            "title": "作業手順A（改訂）",
            "search_text": "手順1",
            "sheet_json": '{"cells": {"R0C0": "手順1"}}',
            "memo": "",
            "updated_at": "2026-12-26T12:05:00.456",
        }
        # -> {'manual_id': 'M20261226120000123_ab12', ...}
    """

    manual_id: str
    """str - 更新対象の手順書ID"""
    title: str
    """str - 手順書タイトル"""
    search_text: str
    """str - 検索用テキスト"""
    sheet_json: str
    """str - シート本体 JSON 文字列"""
    memo: str
    """str - 手順書メモ"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""
#endregion
