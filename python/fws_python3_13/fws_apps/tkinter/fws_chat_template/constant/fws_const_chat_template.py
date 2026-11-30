"""
Summary:
    fws_const_chat_template 定数定義および初期設定モジュール。
Description:
    fws_chat_template アプリ全体で使用する定数、パス管理変数、およびロガー・セッション・メッセージの初期設定関数を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
todo:
    initDBの機能は別ツールとして単独起動できるようにしたい。
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.common import (
    fws_file_util,
    fws_json_util,
    fws_logger_util,
)
from fws_lib.database import fws_sqlite_util
from fws_lib.tkinter.views.logic import fws_logic_lib_event_exception_util
#endregion

#------------------------------------------------------------------------------
# アプリケーション管理値
#------------------------------------------------------------------------------
APP_VERSION: str = "0.37.0.0"
"""str - アプリケーションバージョン"""
APP_NAME_ENGLISH: str = "fws_chat_template"
"""str - アプリケーション英語名称"""
APP_FONT_NAME: str = "Meiryo UI"
"""str - アプリケーション標準フォント名"""
TICKET_URL_TEMPLATE: str = "https://example.com/tickets/{ticket_number}"
"""str - チケット番号埋め込み用URLテンプレート"""
WORK_FOLDER_ROOT_PATH: str = "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/work_folders"
"""str - 作業フォルダ検索起点パス"""
WORK_FOLDER_SEARCH_MAX_DEPTH: int = 2
"""int - 作業フォルダ探索の最大階層数"""
MANUAL_FOLDER_ROOT_PATH: str = "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/manuals"
"""str - 手順書フォルダ検索起点パス"""
MANUAL_FOLDER_SEARCH_MAX_DEPTH: int = 2
"""int - 手順書フォルダ探索の最大階層数"""
CHECKSHEET_FOLDER_ROOT_PATH: str = "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/checksheets"
"""str - チェックシートフォルダ検索起点パス"""
CHECKSHEET_FOLDER_SEARCH_MAX_DEPTH: int = 2
"""int - チェックシートフォルダ探索の最大階層数"""

#------------------------------------------------------------------------------
# 固定手順書パス・キー定数（TODO: 将来的に共通DBのKeyValueテーブルへ移行予定）
#------------------------------------------------------------------------------
FIXED_MANUAL_APPS_FAULT_PATH: str = (
    "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/fixed_manuals/Apps故障票起票手順書.txt"
)
"""str - Apps故障票起票手順書ファイルパス"""
FIXED_MANUAL_SYS_FAULT_PATH: str = (
    "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/fixed_manuals/システム故障票起票手順書.txt"
)
"""str - システム故障票起票手順書ファイルパス"""
FIXED_MANUAL_SYS_WT_PATH: str = (
    "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/fixed_manuals/システムWT起票手順書.txt"
)
"""str - システムWT起票手順書ファイルパス"""
FIXED_MANUAL_ONSITE_ARRANGE_PATH: str = (
    "C:/Users/bell/FugashiWorkShop/tools/develop/fws_develop_python/fws_python3_13/fws_apps/tkinter/fws_chat_template/BehaviorVerification/fixed_manuals/オンサイト手配手順書.txt"
)
"""str - オンサイト手配手順書ファイルパス"""

KEY_MANUAL_APPS_FAULT: str = "MANUAL_APPS_FAULT"
"""str - Apps故障票起票手順書キー"""
KEY_MANUAL_SYS_FAULT: str = "MANUAL_SYS_FAULT"
"""str - システム故障票起票手順書キー"""
KEY_MANUAL_SYS_WT: str = "MANUAL_SYS_WT"
"""str - システムWT起票手順書キー"""
KEY_MANUAL_ONSITE_ARRANGE: str = "MANUAL_ONSITE_ARRANGE"
"""str - オンサイト手配手順書キー"""

FIXED_VALUES: dict[str, str] = {
    KEY_MANUAL_APPS_FAULT: FIXED_MANUAL_APPS_FAULT_PATH,
    KEY_MANUAL_SYS_FAULT: FIXED_MANUAL_SYS_FAULT_PATH,
    KEY_MANUAL_SYS_WT: FIXED_MANUAL_SYS_WT_PATH,
    KEY_MANUAL_ONSITE_ARRANGE: FIXED_MANUAL_ONSITE_ARRANGE_PATH,
}
"""dict[str, str] - 固定値キー・設定値対応辞書"""


def get_fixed_value(fixed_key: str) -> str:
    """
    Summary:
        固定値キーに対応する設定値を取得します。
    Description:
        TODO: 将来的に共通DBのKeyValueテーブルへ移行予定。
        FIXED_VALUES から指定キーに対応する値を取得し、未登録キーの場合は fixed_key をそのまま返却します。
    Args:
        fixed_key: str - 解決対象の固定値キー。
    Returns:
        str - 対応する設定値文字列。
    """
    return FIXED_VALUES.get(fixed_key, fixed_key)

#------------------------------------------------------------------------------
# 時系列並び替え種別定数
#------------------------------------------------------------------------------
TIMELINE_SORT_ORDER_CHRONOLOGICAL: str = "時系列順"
"""str - 時系列並び替え種別（時系列順）"""
TIMELINE_SORT_ORDER_CATEGORY: str = "作業分類順"
"""str - 時系列並び替え種別（作業分類順）"""


def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションの全体初期化を実行します。
    Description:
        ルートディレクトリ設定、ロギング設定、イベント例外ハンドラ設定、セッションファイル読み込み、
        データベース初期化、および共通メッセージマスタ読み込みを順次実行します。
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
MSG_INFO_TIMELINE_REFRESHED: str = "I006"
"""str - 時系列リフレッシュ完了メッセージID"""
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

MSG_MEMO_START_REPORT: str = "M001"
"""str - メモ転記文言ID（工程開始連絡）"""
MSG_MEMO_END_REPORT: str = "M002"
"""str - メモ転記文言ID（工程完了連絡）"""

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

    _migrate_legacy_timeline_tables()

    # TODO: リリース時に以下の稼働確認用データ投入ブロックを削除すること。
    if fws_file_util.is_file(DIR_APP_DATA / "init_db_data.sql"):
        with fws_sqlite_util.FwsSqliteUtil(PATH_APP_DB_FILE, ATTACHE_DB_PATHS) as fws_sqlite_util_obj:
            fws_sqlite_util_obj.execute_script(
                fws_file_util.read_text_all(DIR_APP_DATA / "init_db_data.sql")
            )


def _migrate_legacy_timeline_tables() -> None:
    """
    Summary:
        旧スキーマの ticket_timeline_tasks（memo / state_data 同居構成）を新3テーブル構成へ移行します。
    Description:
        既存DBの ticket_timeline_tasks に memo または state_data 列が残っている場合のみ、
        既存レコードを ticket_timeline_task_memos および ticket_timeline_task_items へ分解移行し、
        ticket_timeline_tasks をヘッダ専用テーブル構造へ再構築します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    with fws_sqlite_util.FwsSqliteUtil(PATH_APP_DB_FILE, ATTACHE_DB_PATHS) as fws_sqlite_util_obj:
        table_info_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(
            "PRAGMA table_info(ticket_timeline_tasks);"
        )
        column_names: set[str] = {str(row["name"]) for row in table_info_rows}
        if "memo" not in column_names and "state_data" not in column_names:
            return

        import json
        from fws_apps.tkinter.fws_chat_template.views.logic import fws_logic_chat_template

        legacy_rows: list[Any] = fws_sqlite_util_obj.execute_fetch_all(
            "SELECT * FROM ticket_timeline_tasks;"
        )
        memo_insert_sql: str = (
            "INSERT OR IGNORE INTO ticket_timeline_task_memos ("
            "   ticket_number, prefecture, building_name, revision, task_item_number,"
            "   memo, is_deleted, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        item_insert_sql: str = (
            "INSERT OR IGNORE INTO ticket_timeline_task_items ("
            "   ticket_number, prefecture, building_name, revision, task_item_number,"
            "   section_key, block_path, part_key, value_type, item_value,"
            "   is_deleted, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )

        for row in legacy_rows:
            row_keys: set[str] = set(row.keys())
            memo_val: str = str(row["memo"]) if "memo" in row_keys else ""
            fws_sqlite_util_obj.execute_non_query(
                memo_insert_sql,
                (
                    row["ticket_number"],
                    row["prefecture"],
                    row["building_name"],
                    row["revision"],
                    row["item_number"],
                    memo_val,
                    row["is_deleted"],
                    row["created_at"],
                    row["updated_at"],
                ),
            )
            raw_state: str = str(row["state_data"]) if "state_data" in row_keys else "{}"
            try:
                parsed_state: Any = json.loads(raw_state) if raw_state.strip() else {}
            except json.JSONDecodeError:
                parsed_state = {}
            if isinstance(parsed_state, dict):
                item_tuples: list[tuple[str, str, str, str, str]] = (
                    fws_logic_chat_template.FwsLogicChatTemplate.state_dict_to_item_tuples(
                        parsed_state
                    )
                )
                for section_key, block_path, part_key, value_type, item_value in item_tuples:
                    fws_sqlite_util_obj.execute_non_query(
                        item_insert_sql,
                        (
                            row["ticket_number"],
                            row["prefecture"],
                            row["building_name"],
                            row["revision"],
                            row["item_number"],
                            section_key,
                            block_path,
                            part_key,
                            value_type,
                            item_value,
                            row["is_deleted"],
                            row["created_at"],
                            row["updated_at"],
                        ),
                    )

        fws_sqlite_util_obj.execute_non_query(
            "ALTER TABLE ticket_timeline_tasks RENAME TO ticket_timeline_tasks_legacy;"
        )
        fws_sqlite_util_obj.execute_non_query(
            "CREATE TABLE ticket_timeline_tasks ("
            "   ticket_number TEXT NOT NULL,"
            "   prefecture TEXT NOT NULL,"
            "   building_name TEXT NOT NULL,"
            "   revision INTEGER NOT NULL DEFAULT 1,"
            "   item_number INTEGER NOT NULL DEFAULT 0,"
            "   display_order INTEGER NOT NULL DEFAULT 0,"
            "   task_template_id TEXT NOT NULL DEFAULT '',"
            "   category_name TEXT NOT NULL DEFAULT '',"
            "   task_name TEXT NOT NULL DEFAULT '',"
            "   task_time TEXT NOT NULL DEFAULT '',"
            "   is_completed INTEGER NOT NULL DEFAULT 0,"
            "   is_deleted INTEGER NOT NULL DEFAULT 0,"
            "   created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),"
            "   updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),"
            "   PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)"
            ");"
        )
        fws_sqlite_util_obj.execute_non_query(
            "INSERT INTO ticket_timeline_tasks ("
            "   ticket_number, prefecture, building_name, revision, item_number,"
            "   display_order, task_template_id, category_name, task_name,"
            "   task_time, is_completed, is_deleted, created_at, updated_at"
            ") "
            "SELECT"
            "   ticket_number, prefecture, building_name, revision, item_number,"
            "   display_order, task_template_id, category_name, task_name,"
            "   task_time, is_completed, is_deleted, created_at, updated_at "
            "FROM ticket_timeline_tasks_legacy;"
        )
        fws_sqlite_util_obj.execute_non_query("DROP TABLE ticket_timeline_tasks_legacy;")
#endregion
#endregion


