"""
Summary:
    クエリ実行結果のEntityモジュール。
Description:
    Business層からLogic層へ渡される純粋なSQL実行結果のデータ構造を定義します。
Attachment:
    なし
"""
#region imports
from dataclasses import dataclass, field
from typing import Any
#endregion

#region classes
@dataclass
class FwsEntitySqliteViewerQueryResult:
    """
    Summary:
        クエリ実行結果を保持するEntityクラス。
    Description:
        取得カラム名、取得データ行、影響行数、エラーメッセージ、実行時間、および複数クエリ実行履歴を保持します。
    """

    columns: list[str] = field(default_factory=list)
    """list[str] - カラム名のリスト"""
    rows: list[tuple[Any, ...]] = field(default_factory=list)
    """list[tuple[Any, ...]] - 取得されたデータ行のリスト"""
    rowcount: int = -1
    """int - 影響を受けた行数（INSERT/UPDATE時など）"""
    error_message: str | None = None
    """str | None - エラー発生時のメッセージ"""
    execution_time_ms: float = 0.0
    """float - 実行にかかった時間（ミリ秒）"""
    execution_history: list[tuple[str, int]] = field(default_factory=list)
    """list[tuple[str, int]] - 複数クエリ実行時の履歴（クエリ文字列と処理件数のタプル）"""
    executed_select_sql: str = ""
    """str - 最後に実行され結果セットを返したSELECT文"""

    #region Public Methods
    @property
    def is_success(self) -> bool:
        """
        Summary:
            クエリが成功したかどうかを返却します。
        Description:
            error_message が None である場合に True を返却します。
        Args:
            なし
        Returns:
            bool - 成功時は True、エラー時は False。
        """
        return self.error_message is None
    #endregion
#endregion
