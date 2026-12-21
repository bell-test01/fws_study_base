"""
Summary:
    fws_const_sqlite_viewer 定数定義および初期設定モジュール。
Description:
    fws_sqlite_viewer アプリ全体で使用する定数、パス管理変数、およびロガー・セッション・メッセージ・固定値（master_code_value）マスタの初期設定関数を提供します。
Attachment:
    なし
Version:
    3.0.1.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import (
    fws_common_master,
    fws_file,
    fws_json,
    fws_log,
    fws_sqlite,
)
from fws_lib.gui.utils import fws_gui_util_event_exception
#endregion

#------------------------------------------------------------------------------
# アプリケーション管理値
#------------------------------------------------------------------------------
APP_VERSION: str = "3.0.1.0"
"""str - アプリケーションバージョン"""
APP_NAME_ENGLISH: str = "fws_sqlite_viewer"
"""str - アプリケーション英語名称"""
APP_TOOL_ID: str = "T0002"
"""str - 共通マスタ上の自アプリツールID"""
APP_FONT_NAME: str = ""
"""str - アプリケーション標準フォント名"""

#------------------------------------------------------------------------------
# 固定値マスタ（master_code_value）グループ・コードID定数
#------------------------------------------------------------------------------
CODE_GROUP_APP_FONT: str = "APP_FONT"
"""str - 共通UIフォント設定コードグループID"""
CODE_ID_FONT_NAME: str = "FONT_NAME"
"""str - 標準フォント名コードID"""
CODE_ID_FONT_SIZE: str = "FONT_SIZE"
"""str - 標準フォントサイズコードID"""
CODE_ID_MIN_FONT_SIZE: str = "MIN_FONT_SIZE"
"""str - 最小フォントサイズコードID"""
CODE_ID_MAX_FONT_SIZE: str = "MAX_FONT_SIZE"
"""str - 最大フォントサイズコードID"""
CODE_GROUP_UI_SETTINGS: str = "UI_SETTINGS"
"""str - UI設定コードグループID"""
CODE_ID_WINDOW_MIN_WIDTH: str = "WINDOW_MIN_WIDTH"
"""str - ウィンドウ最小幅コードID"""
CODE_ID_WINDOW_MIN_HEIGHT: str = "WINDOW_MIN_HEIGHT"
"""str - ウィンドウ最小高さコードID"""
CODE_ID_STATUS_MESSAGE_TIMEOUT_MS: str = "STATUS_MESSAGE_TIMEOUT_MS"
"""str - ステータスバー一時メッセージ表示時間コードID"""
CODE_ID_DEFAULT_MAIN_GEOMETRY: str = "DEFAULT_MAIN_GEOMETRY"
"""str - メイン画面デフォルトジオメトリコードID"""
CODE_GROUP_SQL_DATA_TYPES: str = "SQL_DATA_TYPES"
"""str - SQLデータ型候補コードグループID"""

#------------------------------------------------------------------------------
# 画面・UI定数
#------------------------------------------------------------------------------
WINDOW_TITLE: str = f"{APP_NAME_ENGLISH} v{APP_VERSION}"
"""str - メインウィンドウのタイトル"""
WINDOW_MIN_WIDTH: int = 0
"""int - ウィンドウの最小幅"""
WINDOW_MIN_HEIGHT: int = 0
"""int - ウィンドウの最小高さ"""
STATUS_MESSAGE_TIMEOUT_MS: int = 0
"""int - ステータスバーの一時メッセージ表示時間（ミリ秒）"""

SQL_DATA_TYPES: list[str] = []
"""list[str] - SQLiteおよびSQL Serverでよく用いられるデータ型のリスト"""

VIEW_NAME_FWS_VIEW_SQLITE_VIEWER: str = "fws_view_sqlite_viewer"
"""str - メイン画面ビュー識別名"""
VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_CREATE_TABLE: str = "fws_view_sqlite_viewer_create_table"
"""str - テーブル作成ダイアログビュー識別名"""
VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_BULK_INSERT: str = "fws_view_sqlite_viewer_bulk_insert"
"""str - バルクインサートダイアログビュー識別名"""
VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_INSERT_ROW: str = "fws_view_sqlite_viewer_insert_row"
"""str - レコード挿入ダイアログビュー識別名"""
VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_HISTORY: str = "fws_view_sqlite_viewer_history"
"""str - 実行履歴ダイアログビュー識別名"""


def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションの全体初期化を実行します。
    Description:
        ルートディレクトリ設定、ロギング設定、イベント例外ハンドラ設定、セッションファイル読み込み、
        共通マスタデータベース初期化、共通メッセージマスタ読み込み、および固定値（master_code_value）マスタ読み込みを順次実行します。
    Args:
        project_dir: Path - プロジェクトのルートディレクトリパス。
        app_dir: Path - アプリケーションのルートディレクトリパス。
    Returns:
        None - 戻り値なし。
    """
    _setup_app_dir(project_dir, app_dir)
    _setup_logger()
    _setup_event_exception()
    _setup_session_file_data()
    _create_init_db_file()
    _setup_messages()
    _setup_code_values()


#region PathSetting
#region Setting
#------------------------------------------------------------------------------
# パス管理変数
#------------------------------------------------------------------------------
#--------------------------------------
# プロジェクト関連パス
#--------------------------------------
DIR_PROJECT: Path = Path()
"""Path - プロジェクトルートディレクトリ"""

#--------------------------------------
# アプリルート関連パス
#--------------------------------------
DIR_APP: Path = Path()
"""Path - アプリケーションルートディレクトリ"""
DIR_APP_DATA: Path = Path()
"""Path - アプリケーションデータディレクトリ"""
PATH_APP_SESSION_FILE: Path = Path()
"""Path - セッション設定ファイルパス"""
DIR_APP_OUTPUT: Path = Path()
"""Path - アプリケーション出力ディレクトリ"""
DIR_APP_TMP: Path = Path()
"""Path - アプリケーション一時ファイルディレクトリ"""
DIR_APP_LOG: Path = Path()
"""Path - アプリケーションログディレクトリ"""
PATH_APP_LOG_FILE: Path = Path()
"""Path - アプリケーション専用ログファイルパス"""

#--------------------------------------
# DB関連パス
#--------------------------------------
DIR_DB: Path = Path()
"""Path - データベース共通ディレクトリ"""
PATH_MASTER_COMMON_DB_FILE: Path = Path()
"""Path - 共通マスタDBファイルパス"""
PATH_INIT_MASTER_COMMON_SQL: Path = Path()
"""Path - 共通マスタDBスキーマ初期化SQLファイルパス"""


def _setup_app_dir(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションのルートディレクトリおよび関連パスを設定します。
    Description:
        エントリーポイントから渡されたパスを基に各ディレクトリやファイルのパス管理変数を設定します。
    Args:
        project_dir: Path - プロジェクトのルートディレクトリパス。
        app_dir: Path - アプリケーションのルートディレクトリパス。
    Returns:
        None - 戻り値なし。
    """
    global DIR_PROJECT \
        , DIR_APP \
        , DIR_DB \
        , PATH_MASTER_COMMON_DB_FILE \
        , PATH_INIT_MASTER_COMMON_SQL \
        , DIR_APP_DATA \
        , PATH_APP_SESSION_FILE \
        , DIR_APP_OUTPUT, DIR_APP_TMP, DIR_APP_LOG \
        , PATH_APP_LOG_FILE
    DIR_PROJECT = project_dir

    DIR_APP = app_dir
    DIR_APP_DATA = DIR_APP / "data"
    PATH_APP_SESSION_FILE = DIR_APP_DATA / "session.json"
    DIR_APP_OUTPUT = DIR_APP / "output"
    DIR_APP_TMP = DIR_APP_OUTPUT / "tmp"
    DIR_APP_LOG = DIR_APP / "log"
    PATH_APP_LOG_FILE = DIR_APP_LOG / f"{APP_NAME_ENGLISH}.log"

    DIR_DB = DIR_APP.parent.parent / "DB"
    PATH_MASTER_COMMON_DB_FILE = DIR_DB / fws_const_lib.FILE_NAME_MASTER_COMMON_DB
    PATH_INIT_MASTER_COMMON_SQL = (
        DIR_PROJECT / "fws_lib" / "general" / "sql" / "init_master_common.sql"
    )
#endregion
#endregion

#region LoggerSetting
#region Setting
APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーション共通ロガーインスタンス"""


def _setup_logger() -> None:
    """
    Summary:
        ロガーの初期設定を実行します。
    Description:
        ログディレクトリを作成し、アプリケーション用の共通ロガーを設定します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global APP_LOGGER
    APP_LOGGER = fws_log.FwsLogger(
        logger_name=APP_NAME_ENGLISH,
        log_file_path=PATH_APP_LOG_FILE,
        log_level=fws_log.FwsLogLevelEnum.INFO,
        is_enable_console=True,
    )
#endregion
#endregion

#region EventExceptionSetting
#region Setting
APP_EVENT_EXCEPTION: fws_gui_util_event_exception.FwsEventException
"""fws_gui_util_event_exception.FwsEventException - イベント例外ハンドリングデコレータインスタンス"""


def _setup_event_exception() -> None:
    """
    Summary:
        イベント例外ハンドラの初期設定を実行します。
    Description:
        ロガーをイベント例外ハンドラに紐付けます。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global APP_EVENT_EXCEPTION
    APP_EVENT_EXCEPTION = fws_gui_util_event_exception.FwsEventException(
        fws_logger_obj=APP_LOGGER,
    )
#endregion
#endregion

#region SessionDataSetting
#region Setting
SESSION_DATA: dict[str, Any] = {}
"""dict[str, Any] - セッションデータメモリ保持用辞書"""
SESSION_KEY_GEOMETRY: str = "geometry"
"""str - ウィンドウジオメトリのキー"""
DEFAULT_MAIN_GEOMETRY: str = ""
"""str - メイン画面デフォルトジオメトリ"""
SESSION_KEY_FONT_SIZE: str = "font_size"
"""str - 画面フォントサイズのセッションキー"""
SESSION_KEY_DARK_MODE: str = "dark_mode"
"""str - ダークモード有効状態のセッションキー"""
SESSION_KEY_MAIN_DB: str = "main_db"
"""str - 前回接続メインDBパスのセッションキー"""
SESSION_KEY_ATTACHED_DBS: str = "attached_dbs"
"""str - 前回アタッチDB一覧のセッションキー"""
DEFAULT_APP_FONT_SIZE: int = 0
"""int - アプリケーション標準フォントサイズ（デフォルト値）"""
MIN_APP_FONT_SIZE: int = 0
"""int - アプリケーション標準フォントサイズ（最小値）"""
MAX_APP_FONT_SIZE: int = 0
"""int - アプリケーション標準フォントサイズ（最大値）"""


def _setup_session_file_data() -> None:
    """
    Summary:
        セッション設定ファイルを読み込みます。
    Description:
        session.json を読み込み、メモリ上の SESSION_DATA に展開します。
        ファイルが存在しない場合は空のファイルを作成します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global SESSION_DATA
    if not fws_file.is_file(PATH_APP_SESSION_FILE):
        fws_json.save_json(PATH_APP_SESSION_FILE, {})
    SESSION_DATA = fws_json.load_json(PATH_APP_SESSION_FILE)
#endregion


#region PublicMethod
def load_window_geometry(window_key: str, default_geometry: str = "") -> str:
    """
    Summary:
        ウィンドウサイズをセッションデータから取得します。
    Description:
        指定された画面キーのサイズを取得し、未設定の場合は default_geometry
        （空文字の場合は初期化後の DEFAULT_MAIN_GEOMETRY）を返却します。
    Args:
        window_key: str - 画面識別キー。
        default_geometry: str - 未設定時のデフォルトジオメトリ文字列（空文字時は DEFAULT_MAIN_GEOMETRY）。
    Returns:
        str - 復元対象のジオメトリ文字列。
    """
    geometry_dict: dict[str, Any] = SESSION_DATA.get(SESSION_KEY_GEOMETRY, {})
    resolved_default: str = default_geometry or DEFAULT_MAIN_GEOMETRY
    return str(geometry_dict.get(window_key, resolved_default))


def save_window_geometry(window_key: str, window_width: int, window_height: int) -> None:
    """
    Summary:
        ウィンドウサイズをセッションファイルへ保存します。
    Description:
        指定された画面キーに対応するウィンドウサイズ（幅x高さ）をセッションデータに記録し、session.json を更新します。
    Args:
        window_key: str - 画面識別キー。
        window_width: int - ウィンドウの幅。
        window_height: int - ウィンドウの高さ。
    Returns:
        None - 戻り値なし。
    """
    if SESSION_KEY_GEOMETRY not in SESSION_DATA:
        SESSION_DATA[SESSION_KEY_GEOMETRY] = {}
    SESSION_DATA[SESSION_KEY_GEOMETRY][window_key] = f"{window_width}x{window_height}"
    _save_session_file_data()


def load_font_size() -> int:
    """
    Summary:
        セッションデータから画面フォントサイズを取得します。
    Description:
        session.json に保存されている font_size を取得します。
        未設定または正の範囲外（MIN_APP_FONT_SIZE未満またはMAX_APP_FONT_SIZE超過）の場合はデフォルト値を返却します。
    Args:
        なし
    Returns:
        int - フォントサイズ。
    """
    raw_size: Any = SESSION_DATA.get(SESSION_KEY_FONT_SIZE)
    if raw_size is not None:
        # セッション値が数値変換可能かつ許容範囲内の場合のみ採用し、不正値はデフォルトへフォールバックする
        try:
            size_int: int = int(raw_size)
            if MIN_APP_FONT_SIZE <= size_int <= MAX_APP_FONT_SIZE:
                return size_int
        except (ValueError, TypeError):
            pass
    return DEFAULT_APP_FONT_SIZE


def save_font_size(font_size: int) -> None:
    """
    Summary:
        フォントサイズをセッションファイルへ保存します。
    Description:
        指定されたフォントサイズをセッションデータに記録し、session.json を更新します。
    Args:
        font_size: int - 保存するフォントサイズ。
    Returns:
        None - 戻り値なし。
    """
    SESSION_DATA[SESSION_KEY_FONT_SIZE] = font_size
    _save_session_file_data()


def load_dark_mode() -> bool:
    """
    Summary:
        セッションデータからダークモード有効状態を取得します。
    Description:
        session.json に保存されている dark_mode を取得します。
        未設定の場合はデフォルト値（False）を返却します。
    Args:
        なし
    Returns:
        bool - ダークモード有効状態（True: 有効、False: 無効）。
    """
    return bool(SESSION_DATA.get(SESSION_KEY_DARK_MODE, False))


def save_dark_mode(is_dark: bool) -> None:
    """
    Summary:
        ダークモード有効状態をセッションファイルへ保存します。
    Description:
        指定されたダークモード有効状態をセッションデータに記録し、session.json を更新します。
    Args:
        is_dark: bool - 保存するダークモード有効状態。
    Returns:
        None - 戻り値なし。
    """
    SESSION_DATA[SESSION_KEY_DARK_MODE] = is_dark
    _save_session_file_data()


def load_main_db() -> str:
    """
    Summary:
        セッションデータから前回接続したメインDBパスを取得します。
    Description:
        session.json に保存されている main_db を取得し、未設定時は空文字を返却します。
    Args:
        なし
    Returns:
        str - メインDBファイルパス。
    """
    main_db: Any = SESSION_DATA.get(SESSION_KEY_MAIN_DB)
    return str(main_db) if main_db else ""


def load_attached_dbs() -> list[dict[str, str]]:
    """
    Summary:
        セッションデータから前回アタッチしたDB情報リストを取得します。
    Description:
        session.json に保存されている attached_dbs のリストを取得し、未設定時は空リストを返却します。
    Args:
        なし
    Returns:
        list[dict[str, str]] - alias と path を保持する辞書のリスト。
    """
    attached_dbs: Any = SESSION_DATA.get(SESSION_KEY_ATTACHED_DBS)
    if not isinstance(attached_dbs, list):
        return []
    return [dict(item) for item in attached_dbs if isinstance(item, dict)]


def save_connected_dbs(main_db: str | None, attached_dbs: list[dict[str, str]]) -> None:
    """
    Summary:
        現在接続中のメインDBおよびアタッチDB情報をセッションファイルへ保存します。
    Description:
        main_db および attached_dbs を SESSION_DATA に記録し、session.json を更新します。
    Args:
        main_db: str | None - メインDBファイルパス（未接続時は None）。
        attached_dbs: list[dict[str, str]] - アタッチDB情報の辞書リスト。
    Returns:
        None - 戻り値なし。
    """
    SESSION_DATA[SESSION_KEY_MAIN_DB] = main_db
    SESSION_DATA[SESSION_KEY_ATTACHED_DBS] = attached_dbs
    _save_session_file_data()
#endregion


#region PrivateMethod
def _save_session_file_data() -> None:
    """
    Summary:
        現在のセッションデータをファイルへ保存します。
    Description:
        メモリ上に保持されている SESSION_DATA の辞書内容を session.json ファイルへ書き出します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    fws_json.save_json(PATH_APP_SESSION_FILE, SESSION_DATA)
#endregion
#endregion

#region MsgSetting
#region Setting
#------------------------------------------------------------------------------
# メッセージID・語句ID定数
#------------------------------------------------------------------------------
MSG_INFO_READY: str = "I001"
"""str - 待機中ステータスメッセージID"""
MSG_INFO_COLOR_MODE_SWITCHED: str = "I007"
"""str - 設定切替完了メッセージID"""

MSG_INFO_DB_CONNECTED: str = "I101"
"""str - DB接続完了メッセージID"""
MSG_INFO_DB_ATTACHED: str = "I102"
"""str - DBアタッチ完了メッセージID"""
MSG_INFO_DB_DETACHED: str = "I103"
"""str - DBデタッチ完了メッセージID"""
MSG_INFO_DB_CLOSED: str = "I104"
"""str - メインDBクローズ完了メッセージID"""
MSG_INFO_QUERY_SELECT_DONE: str = "I105"
"""str - SELECTクエリ実行完了メッセージID"""
MSG_INFO_QUERY_EXEC_DONE: str = "I106"
"""str - 更新系クエリ実行完了メッセージID"""
MSG_INFO_COPIED_TEXT: str = "I107"
"""str - テキストコピー完了メッセージID"""
MSG_INFO_COPIED_ROWS: str = "I108"
"""str - 行コピー完了メッセージID"""
MSG_INFO_COPIED_ROWS_WITH_HEADER: str = "I109"
"""str - ヘッダー付き行コピー完了メッセージID"""
MSG_INFO_RECREATE_SCRIPT_GENERATED: str = "I110"
"""str - テーブル再作成スクリプト生成完了メッセージID"""
MSG_INFO_RECORDS_UPDATED: str = "I111"
"""str - レコード更新完了メッセージID"""
MSG_INFO_RECORDS_INSERTED: str = "I112"
"""str - レコード挿入完了メッセージID"""
MSG_INFO_TABLE_CREATED: str = "I113"
"""str - テーブル作成完了メッセージID"""

MSG_WARN_REQUIRED: str = "W001"
"""str - 必須入力チェック警告メッセージID"""
MSG_WARN_NO_RECORDS_UPDATED: str = "W101"
"""str - 更新レコード0件警告メッセージID"""
MSG_WARN_NO_RECORDS_INSERTED: str = "W102"
"""str - 挿入レコード0件警告メッセージID"""
MSG_WARN_CANNOT_EDIT_NO_TABLE: str = "W103"
"""str - テーブル名未特定編集不可警告メッセージID"""
MSG_WARN_CANNOT_INSERT_NO_TABLE: str = "W104"
"""str - テーブル名未特定挿入不可警告メッセージID"""
MSG_WARN_NO_TABLE_SCHEMA: str = "W105"
"""str - スキーマ未取得警告メッセージID"""
MSG_WARN_DUPLICATE_COLUMN: str = "W106"
"""str - カラム名重複警告メッセージID"""
MSG_WARN_EMPTY_SQL_PREVIEW: str = "W107"
"""str - SQLプレビュー空警告メッセージID"""

MSG_ERR_INVALID_FONT_SIZE: str = "E003"
"""str - 不正フォントサイズ入力エラーメッセージID"""
MSG_ERR_INVALID_DB_PATH: str = "E101"
"""str - 不正DBパスエラーメッセージID"""
MSG_ERR_EMPTY_QUERY: str = "E102"
"""str - SQLクエリ未入力エラーメッセージID"""
MSG_ERR_NOT_CONNECTED: str = "E103"
"""str - DB未接続エラーメッセージID"""
MSG_ERR_ALREADY_ATTACHED: str = "E104"
"""str - DB重複アタッチエラーメッセージID"""
MSG_ERR_FILE_NOT_FOUND: str = "E105"
"""str - 対象ファイル未存在エラーメッセージID"""
MSG_ERR_RECREATE_SCRIPT_FAILED: str = "E106"
"""str - 再作成スクリプト生成失敗エラーメッセージID"""
MSG_ERR_ACTION_FAILED: str = "E107"
"""str - 汎用操作失敗エラーメッセージID"""

MSG_PARAM_COLOR_MODE: str = "P011"
"""str - 埋め込み語句ID（カラーモード）"""
MSG_PARAM_DARK_MODE: str = "P012"
"""str - 埋め込み語句ID（ダークモード）"""
MSG_PARAM_LIGHT_MODE: str = "P013"
"""str - 埋め込み語句ID（ライトモード）"""

MSG_PARAM_TABLE_NAME: str = "P101"
"""str - 埋め込み語句ID（テーブル名）"""
MSG_PARAM_COLUMN_NAME: str = "P102"
"""str - 埋め込み語句ID（カラム名）"""
MSG_PARAM_AT_LEAST_ONE_COLUMN: str = "P103"
"""str - 埋め込み語句ID（1つ以上のカラム定義）"""
MSG_PARAM_IMPORT_FILE: str = "P104"
"""str - 埋め込み語句ID（取り込みファイル）"""
MSG_PARAM_IMPORT_TEXT: str = "P105"
"""str - 埋め込み語句ID（取り込みテキストデータ）"""
MSG_PARAM_DONE: str = "P106"
"""str - 埋め込み語句ID（完了）"""
MSG_PARAM_WARNING: str = "P107"
"""str - 埋め込み語句ID（警告）"""
MSG_PARAM_ERROR: str = "P108"
"""str - 埋め込み語句ID（エラー）"""
MSG_PARAM_DB_CONNECT: str = "P109"
"""str - 埋め込み語句ID（データベース接続）"""
MSG_PARAM_DB_CREATE: str = "P110"
"""str - 埋め込み語句ID（データベース作成）"""
MSG_PARAM_DB_ATTACH: str = "P111"
"""str - 埋め込み語句ID（データベースアタッチ）"""
MSG_PARAM_DB_DETACH: str = "P112"
"""str - 埋め込み語句ID（データベースデタッチ）"""
MSG_PARAM_READ_TABLE: str = "P113"
"""str - 埋め込み語句ID（テーブル読み込み）"""
MSG_PARAM_RUN_QUERY: str = "P114"
"""str - 埋め込み語句ID（クエリ実行）"""
MSG_PARAM_UPDATE_RECORD: str = "P115"
"""str - 埋め込み語句ID（レコード更新）"""
MSG_PARAM_INSERT_RECORD: str = "P116"
"""str - 埋め込み語句ID（レコード挿入）"""
MSG_PARAM_BULK_INSERT: str = "P117"
"""str - 埋め込み語句ID（バルクインサート）"""
MSG_PARAM_GENERATE_SQL: str = "P118"
"""str - 埋め込み語句ID（SQL生成）"""


def _setup_messages() -> None:
    """
    Summary:
        共通メッセージ・語句マスタをデータベースから読み込みます。
    Description:
        fws_common_master.initialize() を呼び出し、共通（T0000）および自アプリ（APP_TOOL_ID）の
        有効世代メッセージを共通マスタキャッシュへ読み込みます。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    fws_common_master.initialize(PATH_MASTER_COMMON_DB_FILE, APP_TOOL_ID)
#endregion


#region PublicMethod
def get_message(message_id: str, params: list[Any] | tuple[Any, ...] | None = None) -> str:
    """
    Summary:
        メッセージIDに対応する文言を取得し、プレースホルダーを置換します。
    Description:
        fws_common_master.get_message() へ処理を委譲し、共通マスタキャッシュから
        メッセージ文言の取得およびパラメータ置換を行います。
    Args:
        message_id: str - メッセージIDまたは語句ID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換用パラメータ（省略時はNone）。
    Returns:
        str - 整形済みメッセージ文言。
    Example:
        msg = get_message("I007", ["P011", "P012"])
        # -> "カラーモードを [ダークモード] に切り替えました。"
    """
    return fws_common_master.get_message(message_id, params)
#endregion
#endregion

#region CodeValueSetting
#region Setting
def _setup_code_values() -> None:
    """
    Summary:
        固定値マスタ（master_code_value）を共通マスタキャッシュからモジュール定数へ反映します。
    Description:
        fws_common_master.initialize() 実行後に呼び出し、共通（T0000）および自アプリ（APP_TOOL_ID）の
        固定値設定値を取得して各モジュールグローバル変数へ代入します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global APP_FONT_NAME \
        , WINDOW_MIN_WIDTH \
        , WINDOW_MIN_HEIGHT \
        , STATUS_MESSAGE_TIMEOUT_MS \
        , SQL_DATA_TYPES \
        , DEFAULT_MAIN_GEOMETRY \
        , DEFAULT_APP_FONT_SIZE \
        , MIN_APP_FONT_SIZE \
        , MAX_APP_FONT_SIZE
    APP_FONT_NAME = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_FONT_NAME)
    )
    DEFAULT_APP_FONT_SIZE = int(
        fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_FONT_SIZE)
    )
    MIN_APP_FONT_SIZE = int(
        fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_MIN_FONT_SIZE)
    )
    MAX_APP_FONT_SIZE = int(
        fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_MAX_FONT_SIZE)
    )
    WINDOW_MIN_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_WINDOW_MIN_WIDTH)
    )
    WINDOW_MIN_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_WINDOW_MIN_HEIGHT)
    )
    STATUS_MESSAGE_TIMEOUT_MS = int(
        fws_common_master.get_code_value(
            CODE_GROUP_UI_SETTINGS, CODE_ID_STATUS_MESSAGE_TIMEOUT_MS
        )
    )
    DEFAULT_MAIN_GEOMETRY = str(
        fws_common_master.get_code_value(
            CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_MAIN_GEOMETRY
        )
    )
    SQL_DATA_TYPES = [
        str(value)
        for value in fws_common_master.get_code_value(CODE_GROUP_SQL_DATA_TYPES).keys()
    ]
#endregion
#endregion

#region InitDbSetting
#region Setting
def _create_init_db_file() -> None:
    """
    Summary:
        初期データベースファイルを生成し初期化SQLを実行します。
    Description:
        DBディレクトリを作成した上で共通マスタDBへ直接接続し、
        init_master_common.sql（3テーブル構築）および data/init_db_data.sql を順次実行します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    if not fws_file.is_dir(DIR_DB):
        fws_file.create_dir(DIR_DB)

    init_schema_sql_text: str = fws_file.read_text_all(PATH_INIT_MASTER_COMMON_SQL)
    init_data_path: Path = DIR_APP_DATA / "init_db_data.sql"

    # 共通マスタDBへ直接接続し、3テーブルスキーマ構築後に自アプリ初期データを投入する
    with fws_sqlite.FwsSqlite(PATH_MASTER_COMMON_DB_FILE) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_schema_sql_text)

        if fws_file.is_file(init_data_path):
            fws_sqlite_obj.execute_script(fws_file.read_text_all(init_data_path))
#endregion
#endregion
