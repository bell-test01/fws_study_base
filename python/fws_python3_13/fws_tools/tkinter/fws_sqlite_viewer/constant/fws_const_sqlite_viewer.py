"""
Summary:
    SQLite Viewer アプリケーション共通の定数および初期化モジュール。
Description:
    アプリケーションバージョン、ツールID、アプリ英語名称、パス情報、
    共通マスタDB初期化・固定値読み込み、ロガー生成、
    Tkinter グローバル例外ハンドラ登録、メッセージID・語句ID定数、
    およびセッション JSON 識別定数を一元管理します。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from pathlib import Path

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_app_paths
from fws_lib.general import fws_common_master
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_exception_handler
#endregion


#region constants
APP_VERSION: str = "1.1.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0006"
"""str - 共通マスタDB上のアプリケーションツールID"""

APP_NAME_ENGLISH: str = "fws_sqlite_viewer"
"""str - アプリケーション英語名称"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーションパス集約オブジェクト（実行時設定）"""

APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーションロガー（実行時設定）"""

# セッションJSONセクション名
SESSION_SECTION_MAIN: str = "main"
"""str - セッションJSON上のメイン画面セクション名"""

SESSION_SECTION_CREATE_TABLE: str = "create_table"
"""str - セッションJSON上のテーブル作成子画面セクション名"""

SESSION_SECTION_BULK_INSERT: str = "bulk_insert"
"""str - セッションJSON上のバルクインサート子画面セクション名"""

SESSION_SECTION_INSERT_ROW: str = "insert_row"
"""str - セッションJSON上のレコード挿入子画面セクション名"""

SESSION_SECTION_HISTORY: str = "history"
"""str - セッションJSON上の実行履歴子画面セクション名"""

# セッションJSONキー名（メイン画面）
SESSION_KEY_WINDOW_WIDTH: str = "window_width"
"""str - セッションJSON上のウィンドウ幅キー"""

SESSION_KEY_WINDOW_HEIGHT: str = "window_height"
"""str - セッションJSON上のウィンドウ高さキー"""

SESSION_KEY_TOPMOST: str = "topmost"
"""str - セッションJSON上の最前面固定フラグキー"""

SESSION_KEY_ALPHA: str = "alpha"
"""str - セッションJSON上の透過度キー"""

SESSION_KEY_DARK_MODE: str = "dark_mode"
"""str - セッションJSON上のダークモードフラグキー"""

SESSION_KEY_FONT_SIZE: str = "font_size"
"""str - セッションJSON上のフォントサイズキー"""

SESSION_KEY_MAIN_DB: str = "main_db"
"""str - セッションJSON上の前回接続メインDBパスキー"""

SESSION_KEY_ATTACHED_DBS: str = "attached_dbs"
"""str - セッションJSON上の前回アタッチDB一覧キー"""

SESSION_KEY_DB_HISTORY: str = "db_history"
"""str - セッションJSON上の参照DBパス履歴キー"""

SESSION_KEY_SASH_MAIN: str = "sash_main"
"""str - セッションJSON上のメイン左右サッシュ位置キー"""

SESSION_KEY_SASH_LEFT: str = "sash_left"
"""str - セッションJSON上の左ペイン上下サッシュ位置キー"""

SESSION_KEY_SASH_RIGHT: str = "sash_right"
"""str - セッションJSON上の右ペイン上下サッシュ位置キー"""

# 固定値マスタ グループID・コードID定数
CODE_GROUP_WINDOW_SETTINGS: str = "GC0001"
"""str - ウィンドウ・UI設定の固定値グループID"""

CODE_ID_DEFAULT_WINDOW_WIDTH: str = "C0001"
"""str - メインウィンドウ初期幅の固定値ID"""

CODE_ID_DEFAULT_WINDOW_HEIGHT: str = "C0002"
"""str - メインウィンドウ初期高さの固定値ID"""

CODE_ID_MIN_WINDOW_WIDTH: str = "C0003"
"""str - メインウィンドウ最小幅の固定値ID"""

CODE_ID_MIN_WINDOW_HEIGHT: str = "C0004"
"""str - メインウィンドウ最小高さの固定値ID"""

CODE_ID_STATUS_MESSAGE_TIMEOUT_MS: str = "C0005"
"""str - ステータス一時表示時間（ミリ秒）の固定値ID"""

CODE_ID_MAX_DB_HISTORY_COUNT: str = "C0006"
"""str - DB履歴最大件数の固定値ID"""

CODE_ID_DEFAULT_SASH_MAIN_RATIO: str = "C0007"
"""str - メイン左右サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_SASH_LEFT_RATIO: str = "C0008"
"""str - 左ペイン上下サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_SASH_RIGHT_RATIO: str = "C0009"
"""str - 右ペイン上下サッシュ初期比率の固定値ID"""

CODE_GROUP_FONT_SETTINGS: str = "GC0002"
"""str - フォント設定の固定値グループID"""

CODE_ID_APP_FONT_NAME: str = "C0010"
"""str - 標準フォント名の固定値ID"""

CODE_ID_DEFAULT_APP_FONT_SIZE: str = "C0011"
"""str - 標準フォントサイズの固定値ID"""

CODE_ID_MIN_APP_FONT_SIZE: str = "C0012"
"""str - 最小フォントサイズの固定値ID"""

CODE_ID_MAX_APP_FONT_SIZE: str = "C0013"
"""str - 最大フォントサイズの固定値ID"""

CODE_GROUP_SQL_DATA_TYPES: str = "GC0003"
"""str - SQLデータ型候補の固定値グループID"""

# 共通マスタDBから実行時読込する固定値変数
DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウ初期幅（ピクセル・共通マスタから読込）"""

DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウ初期高さ（ピクセル・共通マスタから読込）"""

MIN_WINDOW_WIDTH: int
"""int - メインウィンドウ最小幅（ピクセル・共通マスタから読込）"""

MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウ最小高さ（ピクセル・共通マスタから読込）"""

STATUS_MESSAGE_TIMEOUT_MS: int
"""int - ステータス一時メッセージ表示時間（ミリ秒・共通マスタから読込）"""

MAX_DB_HISTORY_COUNT: int
"""int - 参照DBパス履歴コンボボックスの最大保持件数（共通マスタから読込）"""

DEFAULT_SASH_MAIN_RATIO: float
"""float - メイン左右分割ペインの初期比率（共通マスタから読込）"""

DEFAULT_SASH_LEFT_RATIO: float
"""float - 左ペイン上下分割ペインの初期比率（共通マスタから読込）"""

DEFAULT_SASH_RIGHT_RATIO: float
"""float - 右ペイン上下分割ペインの初期比率（共通マスタから読込）"""

APP_FONT_NAME: str
"""str - UI標準フォントファミリ名（共通マスタから読込）"""

DEFAULT_APP_FONT_SIZE: int
"""int - UI標準フォントサイズ（共通マスタから読込）"""

MIN_APP_FONT_SIZE: int
"""int - UIフォントサイズ下限（共通マスタから読込）"""

MAX_APP_FONT_SIZE: int
"""int - UIフォントサイズ上限（共通マスタから読込）"""

SQL_DATA_TYPES: list[str]
"""list[str] - SQLデータ型候補リスト（共通マスタから読込）"""

# メッセージID・語句ID定数
MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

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

MSG_INFO_REFRESHED: str = "I114"
"""str - リフレッシュ完了通知メッセージID"""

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

MSG_PARAM_REFRESH: str = "P119"
"""str - 埋め込み語句ID（リフレッシュ）"""
#endregion


#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーション実行時定数および共通マスタDBを初期化します。
    Description:
        パス一式を解決して共通マスタDBのスキーマ作成・初期データ投入・キャッシュ読込を実行し、
        reload_master_values() で固定値マスタからウィンドウ・UI・フォント・SQLデータ型候補を読み込みます。
        続けてアプリケーションロガーを生成し、Tkinter グローバル例外ハンドラを登録します。
    Args:
        project_dir: Path - モノレポの Python プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリのパス。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_tools/tkinter/fws_sqlite_viewer"),
        )
        print(APP_VERSION)
        # -> 1.1.0.0
    """
    global FWS_APP_PATHS, APP_LOGGER

    FWS_APP_PATHS = fws_app_paths.create_app_paths(project_dir, app_dir, APP_NAME_ENGLISH)
    fws_common_master.setup_and_initialize(
        FWS_APP_PATHS.path_master_common_db,
        FWS_APP_PATHS.dir_app_data / fws_const_lib.FILE_NAME_INIT_DB_SQL,
        APP_TOOL_ID,
    )
    reload_master_values()
    APP_LOGGER = fws_log.FwsLogger(APP_NAME_ENGLISH, FWS_APP_PATHS.path_app_log_file)
    fws_gui_util_exception_handler.setup_tkinter_exception_handler(
        APP_LOGGER,
        error_dialog_title=APP_NAME_ENGLISH,
    )


def reload_master_values() -> None:
    """
    Summary:
        共通マスタキャッシュからウィンドウ・UI・フォント・SQLデータ型候補の実行時定数を再読み込みします。
    Description:
        fws_common_master.get_code_value() から GC0001 / GC0002 / GC0003 の各固定値を取得し、
        モジュールグローバル変数へ反映します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError - 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(DEFAULT_WINDOW_WIDTH)
        # -> 1000
    """
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT, MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global STATUS_MESSAGE_TIMEOUT_MS, MAX_DB_HISTORY_COUNT
    global DEFAULT_SASH_MAIN_RATIO, DEFAULT_SASH_LEFT_RATIO, DEFAULT_SASH_RIGHT_RATIO
    global APP_FONT_NAME, DEFAULT_APP_FONT_SIZE, MIN_APP_FONT_SIZE, MAX_APP_FONT_SIZE
    global SQL_DATA_TYPES

    # GC0001: ウィンドウ・UI設定
    DEFAULT_WINDOW_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_WINDOW_WIDTH,
    )
    DEFAULT_WINDOW_HEIGHT = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_WINDOW_HEIGHT,
    )
    MIN_WINDOW_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_MIN_WINDOW_WIDTH,
    )
    MIN_WINDOW_HEIGHT = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_MIN_WINDOW_HEIGHT,
    )
    STATUS_MESSAGE_TIMEOUT_MS = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_STATUS_MESSAGE_TIMEOUT_MS,
    )
    MAX_DB_HISTORY_COUNT = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_MAX_DB_HISTORY_COUNT,
    )
    DEFAULT_SASH_MAIN_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_SASH_MAIN_RATIO,
    )
    DEFAULT_SASH_LEFT_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_SASH_LEFT_RATIO,
    )
    DEFAULT_SASH_RIGHT_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_SASH_RIGHT_RATIO,
    )

    # GC0002: フォント設定
    APP_FONT_NAME = fws_common_master.get_code_value(
        CODE_GROUP_FONT_SETTINGS,
        CODE_ID_APP_FONT_NAME,
    )
    DEFAULT_APP_FONT_SIZE = fws_common_master.get_code_value(
        CODE_GROUP_FONT_SETTINGS,
        CODE_ID_DEFAULT_APP_FONT_SIZE,
    )
    MIN_APP_FONT_SIZE = fws_common_master.get_code_value(
        CODE_GROUP_FONT_SETTINGS,
        CODE_ID_MIN_APP_FONT_SIZE,
    )
    MAX_APP_FONT_SIZE = fws_common_master.get_code_value(
        CODE_GROUP_FONT_SETTINGS,
        CODE_ID_MAX_APP_FONT_SIZE,
    )

    # GC0003: SQLデータ型候補（display_order 順のキー列を取得）
    SQL_DATA_TYPES = list(fws_common_master.get_code_value(CODE_GROUP_SQL_DATA_TYPES).keys())
#endregion
