"""
Summary:
    fws_const_chat_template 定数定義および初期設定モジュール。
Description:
    fws_chat_template アプリ全体で使用する定数、パス管理変数、およびロガー・セッション・メッセージ・画面定数の初期設定関数を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
todo:
    initDBの機能は別ツールとして単独起動できるようにしたい。
Version:
    0.66.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.common import (
    fws_file_util,
    fws_json_util,
    fws_logger_util,
    fws_string_util,
)
from fws_lib.database import fws_sqlite_util
from fws_lib.tkinter.views.logic import fws_logic_lib_event_exception_util
#endregion


#------------------------------------------------------------------------------
# アプリケーション管理値
#------------------------------------------------------------------------------
APP_VERSION: str = "0.66.0.0"
"""str - アプリケーションバージョン"""
APP_NAME_ENGLISH: str = "fws_chat_template"
"""str - アプリケーション英語名称"""
APP_FONT_NAME: str = "Meiryo UI"
"""str - アプリケーション標準フォント名"""
TICKET_URL_TEMPLATE: str = "https://example.com/tickets/{ticket_number}"
"""str - チケット番号埋め込み用URLテンプレート"""
ONSITE_BEHAVIOR_NOTICE_URL: str = "https://example.com/onsite_behavior_notice"
"""str - 現地対応行動注意事項参照URL"""
WORK_FOLDER_ROOT_PATH: str = r"C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\work_folders"
"""str - 作業フォルダ検索起点パス"""
MANUAL_FOLDER_ROOT_PATH: str = r"C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\manuals"
"""str - 手順書フォルダ検索起点パス"""
CHECKSHEET_FOLDER_ROOT_PATH: str = r"C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\checksheets"
"""str - チェックシートフォルダ検索起点パス"""
DEVICE_NOTES_FOLDER_ROOT_PATH: str = r"C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\device_notes"
"""str - 機種注意事項画像フォルダ検索起点パス"""
DEVICE_NOTE_IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".gif", ".ppm", ".pgm")
"""tuple[str, ...] - 機種注意事項画像として読み込む対応拡張子"""
CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE: str = (
    rf"{CHECKSHEET_FOLDER_ROOT_PATH}\{{model_name}}_チェックシート"
)
"""str - 機種名を検索条件に埋め込んだチェックシートフォルダパス固定テンプレート"""


def resolve_checksheet_folder_path(model_name: str) -> str:
    """
    Summary:
        機種名を埋め込んだチェックシートフォルダパス固定文字列を解決します。
    Description:
        model_name の前後空白を除去し、非空の場合は CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE へ
        機種名を埋め込んだフォルダパス文字列を返却します。空文字の場合は空文字列を返却します。
    Args:
        model_name: str - 検索対象の機種名。
    Returns:
        str - 解決されたチェックシートフォルダパス文字列。
    """
    trimmed_model: str = model_name.strip()
    if not trimmed_model:
        return ""
    return CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE.format(model_name=trimmed_model)


def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションの全体初期化を実行します。
    Description:
        ルートディレクトリ設定、ロギング設定、イベント例外ハンドラ設定、セッションファイル読み込み、
        データベース初期化、共通メッセージマスタ読み込み、および画面定数・表示文言マスタ読み込みを順次実行します。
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
    _setup_code_consts()

#region PathSetting
#region Setting
#------------------------------------------------------------------------------
# パス管理変数
#------------------------------------------------------------------------------
#--------------------------------------
#プロジェクト関連パス
#--------------------------------------
DIR_PROJECT: Path = Path()
"""Path - プロジェクトルートディレクトリ"""

#--------------------------------------
#アプリルート関連パス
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
#DB関連パス
#--------------------------------------
DIR_DB: Path = Path()
"""Path - データベース共通ディレクトリ"""
PATH_APP_DB_FILE: Path = Path()
"""Path - アプリケーション専用DBファイルパス"""
PATH_MST_R_DB_FILE: Path = Path()
"""Path - マスタDBファイルパス"""
DB_NAME_MST_R: str = "fws_mst_r"
"""str - マスタデータベース名称（兼ATTACHスキーマエイリアス名）"""
PATH_MST_COMMON_DB_FILE: Path = Path()
"""Path - 共通マスタDBファイルパス"""
DB_NAME_MST_COMMON: str = "fws_mst_common"
"""str - 共通マスタデータベース名称（兼ATTACHスキーマエイリアス名）"""
ATTACHE_DB_PATHS: dict[str, str | Path] = {}
"""dict[str, str | Path] - アタッチデータベースパス辞書"""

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
        ,DIR_APP \
        ,DIR_DB \
        ,PATH_APP_DB_FILE \
        ,PATH_MST_R_DB_FILE \
        ,PATH_MST_COMMON_DB_FILE \
        ,ATTACHE_DB_PATHS \
        ,DIR_APP_DATA \
        ,PATH_APP_SESSION_FILE \
        ,DIR_APP_OUTPUT,DIR_APP_TMP,DIR_APP_LOG \
        ,PATH_APP_LOG_FILE
    #--------------------------------------------------------------------------
    #パス設定
    #--------------------------------------------------------------------------
    #----------------------------------
    #プロジェクト関連パス
    #----------------------------------
    #プロジェクトルート
    DIR_PROJECT = project_dir

    #----------------------------------
    #アプリルート関連パス
    #----------------------------------
    #アプリルート
    DIR_APP = app_dir
    DIR_APP_DATA = DIR_APP / "data"
    PATH_APP_SESSION_FILE = DIR_APP_DATA / "session.json"
    DIR_APP_OUTPUT = DIR_APP / "output"
    DIR_APP_TMP = DIR_APP_OUTPUT / "tmp"
    DIR_APP_LOG = DIR_APP / "log"
    PATH_APP_LOG_FILE = DIR_APP_LOG / f"{APP_NAME_ENGLISH}.log"

    #----------------------------------
    #DB関連パス
    #----------------------------------
    #DBルート
    DIR_DB = DIR_APP.parent.parent / "DB"
    #DBファイルパス
    PATH_APP_DB_FILE = DIR_DB / f"{APP_NAME_ENGLISH}.db"
    PATH_MST_R_DB_FILE = DIR_DB / f"{DB_NAME_MST_R}.db"
    PATH_MST_COMMON_DB_FILE = DIR_DB / f"{DB_NAME_MST_COMMON}.db"
    ATTACHE_DB_PATHS = {
        DB_NAME_MST_R: PATH_MST_R_DB_FILE,
        DB_NAME_MST_COMMON: PATH_MST_COMMON_DB_FILE,
    }
#endregion
#endregion

#region LoggerSetting
#region Setting
APP_LOGGER: fws_logger_util.FwsLoggerUtil
"""fws_logger_util.FwsLoggerUtil - アプリケーション共通ロガーインスタンス"""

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
    APP_LOGGER = fws_logger_util.FwsLoggerUtil(
        logger_name=APP_NAME_ENGLISH,
        log_file_path=PATH_APP_LOG_FILE,
        log_level=fws_logger_util.FwsLogLevelEnum.INFO,
        is_enable_console=True,
    )

#endregion
#endregion

#region EventExceptionSetting
#region Setting
APP_EVENT_EXCEPTION: fws_logic_lib_event_exception_util.FwsLogicLibEventExceptionUtil
"""fws_logic_lib_event_exception_util.FwsLogicLibEventExceptionUtil - イベント例外ハンドリングデコレータインスタンス"""

def _setup_event_exception() -> None:
    """
    Summary:
        イベント例外ハンドラの初期設定を実行します。
    Description:
        ロガーとアプリケーション名をイベント例外ハンドラに紐付けます。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global APP_EVENT_EXCEPTION
    APP_EVENT_EXCEPTION = fws_logic_lib_event_exception_util.FwsLogicLibEventExceptionUtil(
        fws_logger_util_obj=APP_LOGGER,
    )

#endregion
#endregion

#region SessionDataSetting
#region Setting
SESSION_DATA: dict[str, Any] = {}
"""dict[str, Any] - セッションデータメモリ保持用辞書"""
SESSION_KEY_GEOMETRY: str = "geometry"
"""str - ウィンドウジオメトリのキー"""
DEFAULT_MAIN_GEOMETRY: str = "780x480"
"""str - メイン画面デフォルトジオメトリ"""
SESSION_KEY_FONT_SIZE: str = "font_size"
"""str - 画面フォントサイズのセッションキー"""
SESSION_KEY_DARK_MODE: str = "dark_mode"
"""str - ダークモード有効状態のセッションキー"""
SESSION_KEY_WINMERGE_PATH: str = "winmerge_path"
"""str - WinMerge実行ファイルパスのセッションキー"""
DEFAULT_WINMERGE_PATH: str = "C:\\Program Files\\WinMerge\\WinMergeU.exe"
"""str - 64bit WinMergeデフォルトパス"""
DEFAULT_WINMERGE_PATH_X86: str = "C:\\Program Files (x86)\\WinMerge\\WinMergeU.exe"
"""str - 32bit WinMergeデフォルトパス"""
DEFAULT_APP_FONT_SIZE: int = 9
"""int - アプリケーション標準フォントサイズ（デフォルト値）"""
MIN_APP_FONT_SIZE: int = 6
"""int - アプリケーション標準フォントサイズ（最小値）"""
MAX_APP_FONT_SIZE: int = 32
"""int - アプリケーション標準フォントサイズ（最大値）"""
VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE: str = "fws_view_chat_template"
"""str - メイン画面ビュー識別名"""
VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE_WORK_FOLDER_SELECT: str = "fws_view_chat_template_work_folder_select"
"""str - 作業フォルダ選択ダイアログビュー識別名"""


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
    if not fws_file_util.is_file(PATH_APP_SESSION_FILE):
        fws_json_util.save_json(PATH_APP_SESSION_FILE, {})
    SESSION_DATA = fws_json_util.load_json(PATH_APP_SESSION_FILE)
#endregion
#region PublicMethod
def load_window_geometry(window_key: str, default_geometry: str = DEFAULT_MAIN_GEOMETRY) -> str:
    """
    Summary:
        ウィンドウサイズをセッションデータから取得します。
    Description:
        指定された画面キーのサイズを取得し、未設定の場合はデフォルト値（default_geometry）を返却します。
    Args:
        window_key: str - 画面識別キー。
        default_geometry: str - 未設定時のデフォルトジオメトリ文字列。デフォルトは DEFAULT_MAIN_GEOMETRY。
    Returns:
        str - 復元対象のジオメトリ文字列。
    """
    geometry_dict: dict[str, Any] = SESSION_DATA.get(SESSION_KEY_GEOMETRY, {})
    return str(geometry_dict.get(window_key, default_geometry))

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

def save_winmerge_path(winmerge_path: str) -> None:
    """
    Summary:
        WinMergeの実行ファイルパスをセッションファイルへ保存します。
    Description:
        指定されたWinMergeパス文字列をセッションデータに記録し、session.json を更新します。
    Args:
        winmerge_path: str - 保存するWinMerge実行ファイルパス。
    Returns:
        None - 戻り値なし。
    """
    SESSION_DATA[SESSION_KEY_WINMERGE_PATH] = winmerge_path.strip()
    _save_session_file_data()

def load_winmerge_path() -> str:
    """
    Summary:
        セッションデータからWinMerge実行ファイルパスを取得します。
    Description:
        session.json に保存されている winmerge_path を取得します。
        未設定または空文字の場合はデフォルトパス（DEFAULT_WINMERGE_PATH）を返却します。
    Args:
        なし
    Returns:
        str - WinMerge実行ファイルパス。
    """
    saved_path: str = str(SESSION_DATA.get(SESSION_KEY_WINMERGE_PATH, "")).strip()
    return saved_path if saved_path else DEFAULT_WINMERGE_PATH

def get_winmerge_path() -> Path:
    """
    Summary:
        WinMergeの実行ファイルパスを取得します。
    Description:
        session.json に保存されている winmerge_path を最優先で取得します。
        未設定または存在しない場合は、標準の64bitインストール先、次いで32bitインストール先を確認し、
        実在するパスを返却します。いずれも見つからない場合はデフォルトパスを返却します。
    Args:
        なし
    Returns:
        Path - WinMerge実行ファイルのパス。
    """
    saved_path_str: str = str(SESSION_DATA.get(SESSION_KEY_WINMERGE_PATH, "")).strip()
    if saved_path_str:
        saved_path: Path = Path(saved_path_str)
        if fws_file_util.is_file(saved_path):
            return saved_path

    path_64: Path = Path(DEFAULT_WINMERGE_PATH)
    if fws_file_util.is_file(path_64):
        return path_64

    path_x86: Path = Path(DEFAULT_WINMERGE_PATH_X86)
    if fws_file_util.is_file(path_x86):
        return path_x86

    return path_64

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
    fws_json_util.save_json(PATH_APP_SESSION_FILE, SESSION_DATA)
#endregion
#endregion

#region MsgSetting
#region Setting
MESSAGES_DATA: dict[str, str] = {}
"""dict[str, str] - メッセージデータメモリ保持用辞書"""
#------------------------------------------------------------------------------
# メッセージID・語句ID定数
#------------------------------------------------------------------------------
MSG_INFO_READY: str = "I001"
"""str - 待機中ステータスメッセージID"""
MSG_INFO_LAUNCHED: str = "I002"
"""str - 外部ツール起動完了メッセージID"""
MSG_INFO_ACTION_TARGET_DONE: str = "I003"
"""str - 対象付き操作完了メッセージID"""
MSG_INFO_TASK_UNCOMPLETED: str = "I004"
"""str - タスク作業完了解除メッセージID"""
MSG_INFO_UNLOCKED_AND_CLEARED: str = "I005"
"""str - ロック解除・クリア完了メッセージID"""
MSG_INFO_COLOR_MODE_SWITCHED: str = "I007"
"""str - 設定切替完了メッセージID"""
MSG_INFO_CANDIDATES_FILTERED: str = "I008"
"""str - チケット候補絞り込み完了メッセージID"""
MSG_INFO_UPDATED: str = "I009"
"""str - 更新完了メッセージID"""
MSG_INFO_TARGET_LOADED: str = "I010"
"""str - 対象読み込み完了メッセージID"""

MSG_WARN_REQUIRED: str = "W001"
"""str - 必須入力チェック警告メッセージID"""
MSG_WARN_REQUIRED_NOT_IDENTIFIED: str = "W002"
"""str - 必須入力（未特定）警告メッセージID"""
MSG_WARN_NOT_LOCKED: str = "W003"
"""str - 未確定・未ロック警告メッセージID"""
MSG_WARN_NOT_LOCKED_SAVE_FIRST: str = "W004"
"""str - 未確定・未ロック（事前保存促し）警告メッセージID"""
MSG_WARN_NO_MATCHING_TICKET: str = "W005"
"""str - 検索条件不一致メッセージID"""
MSG_WARN_TARGET_NOT_EXISTS: str = "W006"
"""str - 対象未存在メッセージID"""
MSG_WARN_CONFIRM_DELETE_TICKET: str = "W007"
"""str - チケット削除確認ダイアログ本文メッセージID"""

MSG_ERR_WINMERGE_NOT_FOUND: str = "E001"
"""str - WinMerge未検出エラーメッセージID"""
MSG_ERR_COMPARE_NO_DB_RECORD: str = "E002"
"""str - 比較対象DBレコード未存在エラーメッセージID"""
MSG_ERR_INVALID_FONT_SIZE: str = "E003"
"""str - 不正フォントサイズ入力エラーメッセージID"""

MSG_PARAM_TICKET: str = "P001"
"""str - 埋め込み語句ID（チケット）"""
MSG_PARAM_TASK: str = "P002"
"""str - 埋め込み語句ID（タスク）"""
MSG_PARAM_TICKET_KEYS: str = "P003"
"""str - 埋め込み語句ID（チケット番号・県域・ビル名）"""
MSG_PARAM_SAVE: str = "P004"
"""str - 埋め込み語句ID（保存）"""
MSG_PARAM_UPDATE: str = "P005"
"""str - 埋め込み語句ID（更新）"""
MSG_PARAM_DELETE: str = "P006"
"""str - 埋め込み語句ID（削除）"""
MSG_PARAM_ADD_TO_TIMELINE: str = "P007"
"""str - 埋め込み語句ID（時系列に追加）"""
MSG_PARAM_COMPLETE_WORK: str = "P008"
"""str - 埋め込み語句ID（作業完了に）"""
MSG_PARAM_CONFIRM_DELETE_TITLE: str = "P009"
"""str - 埋め込み語句ID（削除確認）"""
MSG_PARAM_WINMERGE: str = "P010"
"""str - 埋め込み語句ID（WinMerge）"""
MSG_PARAM_COLOR_MODE: str = "P011"
"""str - 埋め込み語句ID（カラーモード）"""
MSG_PARAM_DARK_MODE: str = "P012"
"""str - 埋め込み語句ID（ダークモード）"""
MSG_PARAM_LIGHT_MODE: str = "P013"
"""str - 埋め込み語句ID（ライトモード）"""
MSG_PARAM_TIMELINE_CARD_ORDER: str = "P014"
"""str - 埋め込み語句ID（時系列カードの並び順）"""

def _setup_messages() -> None:
    """
    Summary:
        共通メッセージ・語句マスタをデータベースから読み込みます。
    Description:
        fws_mst_common.mst_messages テーブルからメッセージIDおよびメッセージ文字列を全件取得し、
        メモリ上の MESSAGES_DATA に展開します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global MESSAGES_DATA
    sql_text: str = "SELECT message_id, message_text FROM fws_mst_common.mst_messages;"
    with fws_sqlite_util.FwsSqliteUtil(PATH_APP_DB_FILE, ATTACHE_DB_PATHS) as fws_sqlite_util_obj:
        rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(sql_text)
    MESSAGES_DATA = {str(row["message_id"]): str(row["message_text"]) for row in rows}
#endregion
#region PublicMethod
def get_message(message_id: str, params: list[Any] | tuple[Any, ...] | None = None) -> str:
    """
    Summary:
        メッセージIDに対応する文言を取得し、プレースホルダーを置換します。
    Description:
        MESSAGES_DATA からメッセージIDに対応する文言を取得し、未定義時は message_id をそのまま使用します。
        params が指定された場合は {0}, {1}... のプレースホルダーを順次置換して返却します。
        params 内の要素が MESSAGES_DATA に登録済みのコードである場合はDB定義文言へ解決し、
        未登録の場合は str(param) をそのまま埋め込みます。
    Args:
        message_id: str - メッセージIDまたは語句ID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換用パラメータ（省略時はNone）。
    Returns:
        str - 整形済みメッセージ文言。
    """
    message_text: str = MESSAGES_DATA.get(message_id, message_id)
    if params is not None:
        for idx, param in enumerate(params):
            resolved_param: str = MESSAGES_DATA.get(str(param), str(param))
            message_text = message_text.replace(f"{{{idx}}}", resolved_param)
    return message_text
#endregion
#endregion

#region CodeConstSetting
#region Setting
CODE_CONSTS_DATA: dict[str, str] = {}
"""dict[str, str] - 画面定数・表示文言データメモリ保持用辞書"""
#------------------------------------------------------------------------------
# 画面定数・表示文言コード定数
#------------------------------------------------------------------------------
CODE_CONST_C0000_SKIP_CHECK_LABEL: str = "C0000_001"
"""str - 共通 セクションスキップチェックラベルコード"""
CODE_CONST_C0000_FALLBACK_TITLE: str = "C0000_002"
"""str - 共通 未定義テンプレート案内ラベルコード"""
CODE_CONST_C0000_FALLBACK_TITLE_WITH_ID: str = "C0000_003"
"""str - 共通 ID付き未定義テンプレート案内ラベルコード"""

CODE_CONST_T0006_REPORT_TITLE: str = "T0006_001"
"""str - T0006 手配開始報告セクション見出しコード"""
CODE_CONST_T0006_REPORT_DONE_LABEL: str = "T0006_002"
"""str - T0006 手配開始報告完了チェックラベルコード"""
CODE_CONST_T0006_REPORT_DONE_MEMO: str = "T0006_003"
"""str - T0006 手配開始報告完了メモテンプレートコード"""
CODE_CONST_T0006_REPORT_ITEM_NAME: str = "T0006_004"
"""str - T0006 手配開始報告テーブル 項目名コード"""
CODE_CONST_T0006_REPORT_CONTENT_TEXT: str = "T0006_005"
"""str - T0006 手配開始報告テーブル 内容定型文コード"""
CODE_CONST_T0006_NEXT_ACTION_TITLE: str = "T0006_006"
"""str - T0006 次のアクション指示セクション見出しコード"""
CODE_CONST_T0006_NEXT_ACTION_DONE_LABEL: str = "T0006_007"
"""str - T0006 次のアクション指示完了チェックラベルコード"""
CODE_CONST_T0006_NEXT_ACTION_DEFAULT_NOTE: str = "T0006_008"
"""str - T0006 次のアクション指示 初期テンプレートコード"""
CODE_CONST_T0006_MANUAL_CHECK_TITLE: str = "T0006_009"
"""str - T0006 手順書確認セクション見出しコード"""
CODE_CONST_T0006_MANUAL_CHECK_DONE_LABEL: str = "T0006_010"
"""str - T0006 手順書確認完了チェックラベルコード"""
CODE_CONST_T0006_MANUAL_CHECK_DONE_MEMO: str = "T0006_011"
"""str - T0006 手順書確認完了メモテンプレートコード"""
CODE_CONST_T0006_MANUAL_CHECK_ITEM_NAME: str = "T0006_012"
"""str - T0006 手順書確認テーブル 項目名コード"""
CODE_CONST_T0006_MANUAL_CHECK_TEMPLATE: str = "T0006_013"
"""str - T0006 手順書確認 初期テンプレートコード"""
CODE_CONST_T0006_NEXT_ACTION_ITEM_NAME: str = "T0006_014"
"""str - T0006 次のアクション指示テーブル 項目名コード"""

CODE_CONST_T0007_REPORT_TITLE: str = "T0007_001"
"""str - T0007 保守員報告セクション見出しコード"""
CODE_CONST_T0007_REPORT_DONE_LABEL: str = "T0007_002"
"""str - T0007 保守員報告完了チェックラベルコード"""
CODE_CONST_T0007_REPORT_DONE_MEMO: str = "T0007_003"
"""str - T0007 保守員報告完了メモテンプレートコード"""
CODE_CONST_T0007_FIELD_CHECK: str = "T0007_004"
"""str - T0007 保守員報告テーブル 確認事項項目名コード"""
CODE_CONST_T0007_CHK_DC_BUILDING: str = "T0007_005"
"""str - T0007 作業ビルはDC？チェックラベルコード"""
CODE_CONST_T0007_FIELD_REPORT: str = "T0007_006"
"""str - T0007 保守員報告テーブル 報告内容項目名コード"""
CODE_CONST_T0007_REPORT_HEADER: str = "T0007_007"
"""str - T0007 保守員報告文 冒頭見出しコード"""
CODE_CONST_T0007_REPORT_DC_NOTICE: str = "T0007_008"
"""str - T0007 保守員報告文 DCビル時案内文言コード"""
CODE_CONST_T0007_REPORT_AFFILIATION_LINE: str = "T0007_009"
"""str - T0007 保守員報告文 所属行テンプレートコード"""
CODE_CONST_T0007_REPORT_MEMBER_LINE: str = "T0007_010"
"""str - T0007 保守員報告文 氏名行テンプレートコード"""
CODE_CONST_T0007_REPORT_PHONE_LINE: str = "T0007_011"
"""str - T0007 保守員報告文 電話行テンプレートコード"""
CODE_CONST_T0007_REPORT_ARRIVAL_LINE: str = "T0007_012"
"""str - T0007 保守員報告文 到着予定日時行テンプレートコード"""

CODE_CONST_T0014_TITLE: str = "T0014_001"
"""str - T0014 事前ブリーフィングセクション見出しコード"""
CODE_CONST_T0014_DONE_LABEL: str = "T0014_002"
"""str - T0014 事前ブリーフィング完了チェックラベルコード"""
CODE_CONST_T0014_DONE_MEMO: str = "T0014_003"
"""str - T0014 事前ブリーフィング完了メモテンプレートコード"""
CODE_CONST_T0014_CONFIRMER_LABEL: str = "T0014_004"
"""str - T0014 確認者項目名コード"""
CODE_CONST_T0014_CONFIRM_HEADING: str = "T0014_005"
"""str - T0014 ブリーフィング内容確認見出しコード"""
CODE_CONST_T0014_CONFIRMER_HEADING: str = "T0014_007"
"""str - T0014 確認者グリッド見出しコード"""
CODE_CONST_T0014_DETAIL_HEADING: str = "T0014_008"
"""str - T0014 ブリーフィング明細グリッド見出しコード"""
CODE_CONST_T0014_CONFIRM_ITEM_LABEL: str = "T0014_009"
"""str - T0014 確認内容項目名コード"""

CODE_CONST_T0013_ENTRY_TITLE: str = "T0013_001"
"""str - T0013 入局連絡セクション見出しコード"""
CODE_CONST_T0013_ENTRY_DONE_LABEL: str = "T0013_002"
"""str - T0013 入局連絡完了チェックラベルコード"""
CODE_CONST_T0013_ENTRY_DONE_MEMO: str = "T0013_003"
"""str - T0013 入局連絡完了メモテンプレートコード"""
CODE_CONST_T0013_ENTRY_CHK_ARRIVED: str = "T0013_004"
"""str - T0013 宿舎前到着チェックラベルコード"""
CODE_CONST_T0013_ENTRY_CHK_ENTERED: str = "T0013_005"
"""str - T0013 入局完了チェックラベルコード"""
CODE_CONST_T0013_ENTRY_REPORT_BOTH: str = "T0013_007"
"""str - T0013 入局連絡報告文（宿舎前到着かつ入局完了）コード"""
CODE_CONST_T0013_ENTRY_REPORT_ARRIVED: str = "T0013_008"
"""str - T0013 入局連絡報告文（宿舎前到着のみ）コード"""
CODE_CONST_T0013_ENTRY_REPORT_ENTERED: str = "T0013_009"
"""str - T0013 入局連絡報告文（入局完了のみ）コード"""
CODE_CONST_T0013_ENTRY_FIELD_ARRIVED: str = "T0013_049"
"""str - T0013 宿舎前到着項目名コード"""
CODE_CONST_T0013_ENTRY_FIELD_ENTERED: str = "T0013_050"
"""str - T0013 入局項目名コード"""
CODE_CONST_T0013_ENTRY_FIELD_REPORT: str = "T0013_051"
"""str - T0013 報告内容項目名コード"""
CODE_CONST_T0013_ENTRY_FORM_TITLE: str = "T0013_064"
"""str - T0013 入局連絡フォーム見出しコード"""

CODE_CONST_T0013_PRE_MEETING_TITLE: str = "T0013_010"
"""str - T0013 事前打ち合わせセクション見出しコード"""
CODE_CONST_T0013_PRE_MEETING_DONE_LABEL: str = "T0013_011"
"""str - T0013 事前打ち合わせ完了チェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_CHK_NO_CHANGE: str = "T0013_012"
"""str - T0013 入局者変更無しチェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_CHK_SCHEDULE: str = "T0013_013"
"""str - T0013 当日工程確認チェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_CHK_MARKING: str = "T0013_014"
"""str - T0013 マーキング・マスキング完了チェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_HEADING: str = "T0013_015"
"""str - T0013 行動注意事項確認見出しコード"""
CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_N_LABEL: str = "T0013_016"
"""str - T0013 行動注意事項 N欄ラベルコード"""
CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_O_LABEL: str = "T0013_017"
"""str - T0013 行動注意事項 O欄ラベルコード"""
CODE_CONST_T0013_PRE_MEETING_CHK_BEHAVIOR_SHARED: str = "T0013_018"
"""str - T0013 行動注意事項共有完了チェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_HEADING: str = "T0013_019"
"""str - T0013 機種注意事項見出しコード"""
CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_NONE: str = "T0013_020"
"""str - T0013 機種注意事項なし案内ラベルコード"""
CODE_CONST_T0013_PRE_MEETING_CHK_DEVICE_NOTES: str = "T0013_021"
"""str - T0013 機種注意事項確認完了チェックラベルコード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_NO_CHANGE: str = "T0013_052"
"""str - T0013 事前打ち合わせ 入局者変更項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_SCHEDULE: str = "T0013_053"
"""str - T0013 事前打ち合わせ 工程確認項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_MARKING: str = "T0013_054"
"""str - T0013 事前打ち合わせ マーキング項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_REF_URL: str = "T0013_055"
"""str - T0013 事前打ち合わせ 参照URL項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_BEHAVIOR_SHARED: str = "T0013_056"
"""str - T0013 事前打ち合わせ 共有完了項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_DEVICE_NOTES: str = "T0013_057"
"""str - T0013 事前打ち合わせ 機種注意事項画像項目名コード"""
CODE_CONST_T0013_PRE_MEETING_FIELD_NOTES_CONFIRMED: str = "T0013_058"
"""str - T0013 事前打ち合わせ 機種注意事項確認完了項目名コード"""
CODE_CONST_T0013_PRE_MEETING_BASIC_TITLE: str = "T0013_065"
"""str - T0013 事前打ち合わせ 基本確認フォーム見出しコード"""

CODE_CONST_T0013_PREP_TITLE: str = "T0013_022"
"""str - T0013 事前準備セクション見出しコード"""
CODE_CONST_T0013_PREP_DONE_LABEL: str = "T0013_023"
"""str - T0013 事前準備報告完了チェックラベルコード"""
CODE_CONST_T0013_PREP_DONE_MEMO: str = "T0013_024"
"""str - T0013 事前準備完了メモテンプレートコード"""
CODE_CONST_T0013_PREP_CHK_NEED_LED: str = "T0013_025"
"""str - T0013 事前LED確認要否チェックラベルコード"""
CODE_CONST_T0013_PREP_CURRENT_HEADING: str = "T0013_026"
"""str - T0013 現行機確認見出しコード"""
CODE_CONST_T0013_PREP_BTN_GENERATE: str = "T0013_027"
"""str - T0013 現行機確認内容生成ボタンラベルコード"""
CODE_CONST_T0013_PREP_LED_HEADING: str = "T0013_029"
"""str - T0013 LED確認見出しコード"""
CODE_CONST_T0013_PREP_BTN_LED_GENERATE: str = "T0013_030"
"""str - T0013 LED確認箇所生成ボタンラベルコード"""
CODE_CONST_T0013_PREP_REPORT_INTRO_LED: str = "T0013_032"
"""str - T0013 事前準備報告冒頭文（LED確認あり）コード"""
CODE_CONST_T0013_PREP_REPORT_INTRO_NO_LED: str = "T0013_033"
"""str - T0013 事前準備報告冒頭文（LED確認なし）コード"""
CODE_CONST_T0013_PREP_REPORT_CURRENT_HEADER: str = "T0013_034"
"""str - T0013 事前準備報告 現行機確認結果見出しコード"""
CODE_CONST_T0013_PREP_REPORT_RACK_LABEL: str = "T0013_035"
"""str - T0013 事前準備報告 ラック見出しコード"""
CODE_CONST_T0013_PREP_REPORT_HOSTNAME_LABEL: str = "T0013_036"
"""str - T0013 事前準備報告 ホスト名見出しコード"""
CODE_CONST_T0013_PREP_REPORT_SERIAL_LABEL: str = "T0013_037"
"""str - T0013 事前準備報告 筐体シリアル見出しコード"""
CODE_CONST_T0013_PREP_REPORT_PARTS_SERIAL_LABEL: str = "T0013_038"
"""str - T0013 事前準備報告 パーツシリアル見出しコード"""
CODE_CONST_T0013_PREP_REPORT_PART_FALLBACK: str = "T0013_039"
"""str - T0013 事前準備報告 パーツ名未設定時フォールバックコード"""
CODE_CONST_T0013_PREP_REPORT_SPARE_HEADER: str = "T0013_040"
"""str - T0013 事前準備報告 予備機確認結果見出しコード"""
CODE_CONST_T0013_PREP_REPORT_SPARE_RM_LABEL: str = "T0013_041"
"""str - T0013 事前準備報告 予備機背番号見出しコード"""
CODE_CONST_T0013_PREP_REPORT_SPARE_SERIAL_LABEL: str = "T0013_042"
"""str - T0013 事前準備報告 予備機シリアル見出しコード"""
CODE_CONST_T0013_PREP_LED_REPORT_HOST_LABEL: str = "T0013_043"
"""str - T0013 LED情報報告 ホスト見出しコード"""
CODE_CONST_T0013_PREP_LED_REPORT_STATUS_LABEL: str = "T0013_044"
"""str - T0013 LED情報報告 LED状態見出しコード"""

CODE_CONST_T0013_PREP_SPARE_GRID_TITLE: str = "T0013_045"
"""str - T0013 予備機確認グリッド見出しコード"""
CODE_CONST_T0013_LED_CHECKSHEET_LABEL: str = "T0013_046"
"""str - T0013 LED確認箇所 チェックシート見出しラベルコード"""
CODE_CONST_T0013_LED_CHECKSHEET_DIALOG_TITLE: str = "T0013_047"
"""str - T0013 チェックシートフォルダ複数候補ダイアログタイトルコード"""
CODE_CONST_T0013_LED_CHECKSHEET_DIALOG_MSG: str = "T0013_048"
"""str - T0013 チェックシートフォルダ複数候補ダイアログ本文コード"""
CODE_CONST_T0013_PREP_FIELD_NEED_LED: str = "T0013_059"
"""str - T0013 事前準備 事前LED確認項目名コード"""
CODE_CONST_T0013_PREP_FIELD_IMPORT_CURRENT: str = "T0013_060"
"""str - T0013 事前準備 現行機確認取込項目名コード"""
CODE_CONST_T0013_PREP_FIELD_REPORT_DEVICE: str = "T0013_061"
"""str - T0013 事前準備 対象機器報告項目名コード"""
CODE_CONST_T0013_PREP_FIELD_IMPORT_LED: str = "T0013_062"
"""str - T0013 事前準備 LED確認箇所取込項目名コード"""
CODE_CONST_T0013_PREP_FIELD_REPORT_LED: str = "T0013_063"
"""str - T0013 事前準備 LED情報報告項目名コード"""
CODE_CONST_T0013_PREP_NEED_LED_TITLE: str = "T0013_066"
"""str - T0013 事前準備 事前LED確認要否フォーム見出しコード"""
CODE_CONST_T0013_PREP_PART_GRID_TITLE: str = "T0013_067"
"""str - T0013 事前準備 交換予定パーツ子グリッド見出しコード"""
CODE_CONST_T0013_LED_ITEM_GRID_TITLE: str = "T0013_068"
"""str - T0013 事前準備 LED確認明細子グリッド見出しコード"""

CODE_CONST_T0015_WORK_TITLE: str = "T0015_001"
"""str - T0015 作業開始セクション見出しコード"""
CODE_CONST_T0015_WORK_DONE_LABEL: str = "T0015_002"
"""str - T0015 全行程完了チェックラベルコード"""
CODE_CONST_T0015_WORK_BLOCK_TITLE_PREFIX: str = "T0015_004"
"""str - T0015 作業工程ブロックタイトル接頭辞コード"""
CODE_CONST_T0015_WORK_TYPE_NORMAL: str = "T0015_005"
"""str - T0015 作業種別選択肢（通常作業）コード"""
CODE_CONST_T0015_WORK_TYPE_EXTRA: str = "T0015_006"
"""str - T0015 作業種別選択肢（工程外作業）コード"""
CODE_CONST_T0015_WORK_REMOVAL_FUSE: str = "T0015_007"
"""str - T0015 抜去対象種別名（ヒューズ）コード"""
CODE_CONST_T0015_WORK_REMOVAL_POWER_CABLE: str = "T0015_008"
"""str - T0015 抜去対象種別名（電源ケーブル）コード"""
CODE_CONST_T0015_WORK_REMOVAL_COMM_CABLE: str = "T0015_009"
"""str - T0015 抜去対象種別名（通信ケーブル）コード"""
CODE_CONST_T0015_WORK_TYPE_HEADING: str = "T0015_010"
"""str - T0015 作業種類選択見出しコード"""
CODE_CONST_T0015_WORK_CONTENT_HEADING: str = "T0015_011"
"""str - T0015 作業内容入力見出しコード"""
CODE_CONST_T0015_WORK_CHK_HAS_BRANCH: str = "T0015_012"
"""str - T0015 作業枝番有無チェックラベルコード"""
CODE_CONST_T0015_WORK_CHK_NEED_REMOVAL: str = "T0015_013"
"""str - T0015 抜去要否チェックラベルテンプレートコード"""
CODE_CONST_T0015_WORK_REMOVAL_DEFAULT_TEXT: str = "T0015_014"
"""str - T0015 抜去開始報告初期テンプレートコード"""
CODE_CONST_T0015_WORK_CHK_REMOVAL_DONE: str = "T0015_015"
"""str - T0015 抜去作業開始報告完了チェックラベルテンプレートコード"""
CODE_CONST_T0015_WORK_CHK_NEED_PARTS: str = "T0015_016"
"""str - T0015 パーツ交換要否チェックラベルコード"""
CODE_CONST_T0015_WORK_CONFIRM_HEADING: str = "T0015_017"
"""str - T0015 作業内容確認見出しコード"""
CODE_CONST_T0015_WORK_CHK_CONFIRM_DONE: str = "T0015_019"
"""str - T0015 作業内容確認完了チェックラベルコード"""
CODE_CONST_T0015_WORK_START_HEADING: str = "T0015_020"
"""str - T0015 作業開始報告見出しコード"""
CODE_CONST_T0015_WORK_CHK_START_DONE: str = "T0015_021"
"""str - T0015 作業開始報告完了チェックラベルコード"""
CODE_CONST_T0015_WORK_START_DONE_MEMO: str = "T0015_022"
"""str - T0015 作業開始報告完了メモテンプレートコード"""
CODE_CONST_T0015_WORK_END_HEADING: str = "T0015_023"
"""str - T0015 作業完了報告見出しコード"""
CODE_CONST_T0015_WORK_CHK_END_DONE: str = "T0015_024"
"""str - T0015 作業完了報告完了チェックラベルコード"""
CODE_CONST_T0015_WORK_END_DONE_MEMO: str = "T0015_025"
"""str - T0015 作業完了報告完了メモテンプレートコード"""
CODE_CONST_T0015_WORK_CONFIRM_REPORT_HEADER: str = "T0015_026"
"""str - T0015 作業内容確認報告見出しコード"""
CODE_CONST_T0015_WORK_START_REPORT_HEADER: str = "T0015_027"
"""str - T0015 作業開始報告見出しコード"""
CODE_CONST_T0015_WORK_START_SUFFIX: str = "T0015_028"
"""str - T0015 作業開始・内容確認報告末尾文言コード"""
CODE_CONST_T0015_WORK_START_BRANCH_HEADER: str = "T0015_029"
"""str - T0015 作業開始・内容確認報告 枝番案内文言コード"""
CODE_CONST_T0015_WORK_END_REPORT_HEADER: str = "T0015_030"
"""str - T0015 作業完了報告見出しコード"""
CODE_CONST_T0015_WORK_END_SUFFIX: str = "T0015_031"
"""str - T0015 作業完了報告末尾文言コード"""
CODE_CONST_T0015_WORK_END_BRANCH_HEADER: str = "T0015_032"
"""str - T0015 作業完了報告 枝番案内文言コード"""
CODE_CONST_T0015_WORK_END_PARTS_INTRO: str = "T0015_033"
"""str - T0015 作業完了報告 交換パーツ冒頭案内文言コード"""
CODE_CONST_T0015_WORK_END_PART_TEMPLATE: str = "T0015_034"
"""str - T0015 作業完了報告 交換パーツ明細テンプレートコード"""

CODE_CONST_T0015_COMPLETE_TITLE: str = "T0015_035"
"""str - T0015 作業完了セクション見出しコード"""
CODE_CONST_T0015_COMPLETE_DONE_LABEL: str = "T0015_036"
"""str - T0015 退局報告完了チェックラベルコード"""
CODE_CONST_T0015_COMPLETE_DONE_MEMO: str = "T0015_037"
"""str - T0015 退局完了メモテンプレートコード"""
CODE_CONST_T0015_COMPLETE_RESULT_HEADING: str = "T0015_038"
"""str - T0015 対応結果受領内容見出しコード"""
CODE_CONST_T0015_COMPLETE_LEAVING_HEADING: str = "T0015_039"
"""str - T0015 退局指示報告見出しコード"""
CODE_CONST_T0015_COMPLETE_LEAVING_DEFAULT: str = "T0015_040"
"""str - T0015 退局指示報告初期文言コード"""

CODE_CONST_T0015_WORK_REPLACE_REMOVED_HEADING: str = "T0015_043"
"""str - T0015 交換パーツ 抜去品情報見出しコード"""
CODE_CONST_T0015_WORK_FIELD_WORK_TYPE: str = "T0015_049"
"""str - T0015 作業種別項目名コード"""
CODE_CONST_T0015_WORK_FIELD_WORK_CONTENT: str = "T0015_050"
"""str - T0015 作業内容項目名コード"""
CODE_CONST_T0015_WORK_FIELD_HAS_BRANCH: str = "T0015_051"
"""str - T0015 作業枝番有無項目名コード"""
CODE_CONST_T0015_WORK_FIELD_BRANCH_DETAIL: str = "T0015_052"
"""str - T0015 作業枝番詳細項目名コード"""
CODE_CONST_T0015_WORK_FIELD_REPORT_TEXT: str = "T0015_054"
"""str - T0015 報告内容項目名コード"""
CODE_CONST_T0015_WORK_FIELD_CONFIRM_DONE: str = "T0015_055"
"""str - T0015 完了確認項目名コード"""
CODE_CONST_T0015_WORK_FIELD_COMPLETE_DONE: str = "T0015_056"
"""str - T0015 完了報告項目名コード"""
CODE_CONST_T0015_WORK_REMOVAL_GRID_TITLE: str = "T0015_057"
"""str - T0015 抜去作業開始報告グリッド見出しテンプレートコード"""
CODE_CONST_T0015_WORK_REPLACE_GRID_TITLE: str = "T0015_058"
"""str - T0015 交換パーツグリッド見出しコード"""
CODE_CONST_T0015_COMPLETE_FORM_TITLE: str = "T0015_059"
"""str - T0015 作業完了フォーム見出しコード"""
CODE_CONST_T0015_WORK_CHK_FINAL_STEP: str = "T0015_061"
"""str - T0015 現地最終工程完了チェックラベルコード"""
CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX: str = "T0015_062"
"""str - T0015 現地最終作業完了見出しコード"""
CODE_CONST_T0015_COMPLETE_FIELD_RESULT: str = "T0015_063"
"""str - T0015 対応結果項目名コード"""
CODE_CONST_T0015_COMPLETE_DONE_PREPEND_MEMO: str = "T0015_064"
"""str - T0015 退局完了先頭メモテンプレートコード"""
CODE_CONST_T0015_WORK_FIELD_CONFIRM_ITEM: str = "T0015_065"
"""str - T0015 確認事項項目名コード"""

def _setup_code_consts() -> None:
    """
    Summary:
        画面定数・表示文言マスタをデータベースから読み込みます。
    Description:
        code_const テーブルからコードおよび表示文言を全件取得し、
        改行エスケープを復元した上でメモリ上の CODE_CONSTS_DATA に展開します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    global CODE_CONSTS_DATA
    sql_text: str = "SELECT code, const FROM code_const;"
    with fws_sqlite_util.FwsSqliteUtil(PATH_APP_DB_FILE, ATTACHE_DB_PATHS) as fws_sqlite_util_obj:
        rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(sql_text)
    CODE_CONSTS_DATA = {
        str(row["code"]): fws_string_util.unescape_newlines(str(row["const"]))
        for row in rows
    }
#endregion
#region PublicMethod
def get_code_const(code: str) -> str:
    """
    Summary:
        画面定数コードに対応する表示文言を取得します。
    Description:
        CODE_CONSTS_DATA から画面定数コードに対応する表示文言を取得して返却します。
        未定義時は code をそのまま返却します。
    Args:
        code: str - 画面定数コード。
    Returns:
        str - 表示文言文字列。
    """
    return CODE_CONSTS_DATA.get(code, code)
#endregion
#endregion

#region GridColumnSetting
#region Setting
GRID_COL_WIDTH_HANDLE: int = 24
"""int - グリッド 並び替えハンドル列初期幅（ピクセル）"""
GRID_COL_MIN_WIDTH_HANDLE: int = 24
"""int - グリッド 並び替えハンドル列最小幅（ピクセル）"""
GRID_COL_WIDTH_NO: int = 30
"""int - グリッド No列初期幅（ピクセル）"""
GRID_COL_MIN_WIDTH_NO: int = 26
"""int - グリッド No列最小幅（ピクセル）"""
GRID_COL_WIDTH_DELETE: int = 46
"""int - グリッド 削除・操作列初期幅（ピクセル）"""
GRID_COL_MIN_WIDTH_DELETE: int = 42
"""int - グリッド 削除・操作列最小幅（ピクセル）"""
GRID_FORM_INITIAL_COL_WIDTHS: tuple[int, int] = (
    GRID_COL_WIDTH_HANDLE + GRID_COL_WIDTH_NO,
    260,
)
"""tuple[int, int] - 汎用フォームグリッド標準初期列幅 (項目名幅, 内容幅)（ピクセル）"""
GRID_FORM_MIN_COL_WIDTHS: tuple[int, int] = (
    GRID_COL_MIN_WIDTH_HANDLE + GRID_COL_MIN_WIDTH_NO,
    120,
)
"""tuple[int, int] - 汎用フォームグリッド標準最小列幅 (項目名最小幅, 内容最小幅)（ピクセル）"""
GRID_FORM_ACTION_INITIAL_COL_WIDTHS: tuple[int, int, int] = (
    GRID_COL_WIDTH_HANDLE + GRID_COL_WIDTH_NO,
    214,
    GRID_COL_WIDTH_DELETE,
)
"""tuple[int, int, int] - 操作列付き汎用フォームグリッド標準初期列幅 (項目名幅, 内容幅, 操作幅)（ピクセル）"""
GRID_FORM_ACTION_MIN_COL_WIDTHS: tuple[int, int, int] = (
    GRID_COL_MIN_WIDTH_HANDLE + GRID_COL_MIN_WIDTH_NO,
    120,
    GRID_COL_MIN_WIDTH_DELETE,
)
"""tuple[int, int, int] - 操作列付き汎用フォームグリッド標準最小列幅 (項目名最小幅, 内容最小幅, 操作最小幅)（ピクセル）"""
#endregion
#endregion

#region InitDbSetting
#region Setting
FILE_NAME_INIT_DB_SQL: str = "init_db.sql"
"""str - データベース初期化SQLファイル名"""

def _create_init_db_file() -> None:
    """
    Summary:
        初期データベースファイルを生成し初期化SQLを実行します。
    Description:
        DBディレクトリとDBファイルを生成・初期化し、data/init_db.sql を読み込んでテーブルスキーマを構築します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    sql_path: Path = DIR_APP_DATA / FILE_NAME_INIT_DB_SQL
    if not fws_file_util.is_file(sql_path):
        return

    if not fws_file_util.is_file(PATH_APP_DB_FILE):
        fws_file_util.create_empty_file(PATH_APP_DB_FILE)

    if not fws_file_util.is_file(PATH_MST_R_DB_FILE):
        fws_file_util.create_empty_file(PATH_MST_R_DB_FILE)

    if not fws_file_util.is_file(PATH_MST_COMMON_DB_FILE):
        fws_file_util.create_empty_file(PATH_MST_COMMON_DB_FILE)

    sql_text: str = fws_file_util.read_text_all(sql_path)
    with fws_sqlite_util.FwsSqliteUtil(PATH_APP_DB_FILE, ATTACHE_DB_PATHS) as fws_sqlite_util_obj:
        fws_sqlite_util_obj.execute_script(sql_text)

        # TODO: リリース時に以下の稼働確認用データ投入ブロックを削除すること。
        if fws_file_util.is_file(DIR_APP_DATA / "init_db_data.sql"):
            fws_sqlite_util_obj.execute_script(
                fws_file_util.read_text_all(DIR_APP_DATA / "init_db_data.sql")
            )



    
#endregion
#endregion


