"""
Summary:
    チャットテンプレートアプリの定数定義モジュール。
Description:
    アプリケーションバージョン、ツールID、パス解決、アプリ表示名、
    メインウィンドウの初期サイズ・最小サイズ、メッセージID、および
    共通マスタ・自アプリローカルDB初期化関数を定義します。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from pathlib import Path

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_app_paths
from fws_lib.general import fws_common_master
from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite
#endregion

#region constants
APP_VERSION: str = "0.9.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0004"
"""str - 共通マスタ上の自アプリツールID"""

APP_NAME_ENGLISH: str = ""
"""str - アプリケーション英語名（initialize_application でアプリフォルダ名から設定）"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーション共通パス解決オブジェクト"""

DEFAULT_WINDOW_WIDTH: int = 800
"""int - メインウィンドウの初期幅（px）"""

DEFAULT_WINDOW_HEIGHT: int = 600
"""int - メインウィンドウの初期高さ（px）"""

MIN_WINDOW_WIDTH: int = 400
"""int - メインウィンドウの最小幅（px）"""

MIN_WINDOW_HEIGHT: int = 300
"""int - メインウィンドウの最小高さ（px）"""

DEFAULT_DESC_IMPORT_WIDTH: int = 640
"""int - Description取込子画面の初期幅（px）"""

DEFAULT_DESC_IMPORT_HEIGHT: int = 560
"""int - Description取込子画面の初期高さ（px）"""

MIN_DESC_IMPORT_WIDTH: int = 420
"""int - Description取込子画面の最小幅（px）"""

MIN_DESC_IMPORT_HEIGHT: int = 320
"""int - Description取込子画面の最小高さ（px）"""

MSG_INFO_READY: str = "I001"
"""str - 待機中ステータスメッセージID"""

CODE_GROUP_DESCRIPTION_IMPORT: str = "GC0001"
"""str - Description取込設定の固定値グループID"""

CODE_ID_TICKET_PREFIX: str = "C0001"
"""str - チケット番号プレフィックスの固定値コードID"""

CODE_ID_TICKET_LENGTH: str = "C0002"
"""str - チケット番号文字数の固定値コードID"""

CODE_ID_START_MARKER: str = "C0003"
"""str - 取込開始文字列の固定値コードID"""

CODE_ID_EOF_MARKER: str = "C0004"
"""str - 取込終了文字列の固定値コードID"""

URGENCY_LEVELS: tuple[str, ...] = ("Low", "high1", "high2", "critical")
"""tuple[str, ...] - 緊急度判定対象の正規表記一覧"""
#endregion

#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションのパス情報、共通マスタキャッシュ、および自アプリ用ローカルDBを初期化します。
    Description:
        エントリポイントから受け取ったプロジェクトルート・アプリルートを基に
        アプリ英語名と共通パス解決オブジェクトを構築し、共通マスタDBのスキーマ・
        自アプリ初期データを冪等投入して fws_common_master キャッシュを初期化した後、
        自アプリ用ローカルDBスキーマ（data/init_db.sql）を初期化します。
    Args:
        project_dir: Path - プロジェクトルートディレクトリパス（fws_python3_13）。
        app_dir: Path - アプリケーションルートディレクトリパス。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(Path("fws_python3_13"), Path("fws_python3_13/fws_apps/tkinter/fws_chat_template_v2"))
        # -> None（アプリ英語名・パス情報・共通マスタDB初期投入・キャッシュを初期化）
    """
    global APP_NAME_ENGLISH, FWS_APP_PATHS
    # _v2 などのディレクトリ名リネーム時にアプリ表示名・各パスへ自動追従させる
    APP_NAME_ENGLISH = app_dir.name
    FWS_APP_PATHS = fws_app_paths.create_app_paths(
        project_dir,
        app_dir,
        APP_NAME_ENGLISH,
    )
    fws_file.create_dir(FWS_APP_PATHS.dir_db)
    init_schema_sql: str = fws_file.read_text_all(
        project_dir / "fws_lib" / "general" / "sql" / "init_master_common.sql",
        fws_const_lib.ENCODING_TYPE_UTF_8,
    )
    init_data_sql: str = fws_file.read_text_all(
        FWS_APP_PATHS.dir_app_data / "init_db_data.sql",
        fws_const_lib.ENCODING_TYPE_UTF_8,
    )
    # 初期投入SQLは INSERT OR IGNORE のため、既存ユーザーが変更したマスタ値を上書きしない
    with fws_sqlite.FwsSqlite(FWS_APP_PATHS.path_master_common_db) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_schema_sql)
        fws_sqlite_obj.execute_script(init_data_sql)
    fws_common_master.initialize(FWS_APP_PATHS.path_master_common_db, APP_TOOL_ID)
    init_app_schema_sql: str = fws_file.read_text_all(
        FWS_APP_PATHS.dir_app_data / "init_db.sql",
        fws_const_lib.ENCODING_TYPE_UTF_8,
    )
    with fws_sqlite.FwsSqlite(FWS_APP_PATHS.path_app_db_file) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_app_schema_sql)
#endregion
