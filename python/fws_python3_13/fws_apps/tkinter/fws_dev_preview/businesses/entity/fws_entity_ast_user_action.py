"""
Summary:
    AST解析による UserAction 定義 Entity モジュール。
Description:
    FWSイベントハンドラ用 Docstring の UserAction セクションから抽出した
    操作トリガーと期待動作を保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FwsEntityAstUserAction:
    """
    Summary:
        イベントハンドラの1操作トリガー仕様を表す Entity クラス。
    Description:
        ユーザー操作トリガーと期待される動作の組み合わせを不変で保持します。
    """

    trigger: str
    """str - 操作トリガー"""
    expected_behavior: str
    """str - 期待される動作"""
