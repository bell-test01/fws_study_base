"""
Summary:
    SQLite Viewer 実行履歴ダイアログ用ロジックモジュール。
Description:
    複数クエリ実行履歴データをTreeview表示用に整形するロジックを提供します。
Attachment:
    なし
"""
#region imports
#endregion

#region classes
class FwsLogicSqliteViewerHistory:
    """
    Summary:
        実行履歴ダイアログ用ロジッククラス。
    Description:
        クエリ履歴リストを1行表示文字列およびストライプタグ付きのタプルリストへ整形します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ロジッククラスを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
    #endregion

    #region Public Methods
    def format_history_for_display(
        self,
        history: list[tuple[str, int]],
    ) -> list[tuple[str, int, str]]:
        """
        Summary:
            履歴データをTreeview表示用に整形します。
        Description:
            各クエリの改行をスペースに置換して1行化し、偶数・奇数行に応じたストライプタグを付与します。
        Args:
            history: list[tuple[str, int]] - (クエリ文字列, 処理件数) のタプルリスト。
        Returns:
            list[tuple[str, int, str]] - (整形済みクエリ, 処理件数, タグ名) のタプルリスト。
        """
        formatted_list: list[tuple[str, int, str]] = []
        for index, (query, rows) in enumerate(history):
            query_single_line: str = query.replace("\n", " ").replace("\r", "")
            tag: str = "even" if index % 2 == 0 else "odd"
            formatted_list.append((query_single_line, rows, tag))
        return formatted_list
    #endregion
#endregion
