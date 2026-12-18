"""
Summary:
    SQLite Viewer バルクインサートダイアログ用ロジックモジュール。
Description:
    バルクインサート実行前のファイルパス・テキストデータ入力値検証ロジックを提供します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsLogicSqliteViewerBulkInsert:
    """
    Summary:
        バルクインサートダイアログ用ロジッククラス。
    Description:
        取り込み対象データ（ファイルパスまたはクリップボードテキスト）の必須入力チェックを担当します。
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
    def validate_input(self, data: str, is_file: bool) -> tuple[bool, str]:
        """
        Summary:
            入力データのバリデーションを行います。
        Description:
            ファイル指定時はファイルパスの有無、テキスト指定時はテキストデータの有無を検証し、
            未入力の場合はメッセージマスタから対応する警告文言を返却します。
        Args:
            data: str - ファイルパスまたはテキストデータ文字列。
            is_file: bool - 入力ソースがファイル選択モードの場合は True。
        Returns:
            tuple[bool, str] - (検証結果フラグ, エラー時警告メッセージ)。
        """
        # 取り込みモード（ファイルパス / 直接テキスト）に応じて必須エラー時の項目名パラメータを切り替える
        if not data.strip():
            param_id: str = (
                fws_const_sqlite_viewer.MSG_PARAM_IMPORT_FILE
                if is_file
                else fws_const_sqlite_viewer.MSG_PARAM_IMPORT_TEXT
            )
            return (
                False,
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_REQUIRED,
                    [param_id],
                ),
            )
        return (True, "")
    #endregion
#endregion
