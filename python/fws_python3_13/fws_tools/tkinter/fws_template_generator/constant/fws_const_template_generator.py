"""
Summary:
    FWS テンプレートジェネレータ共通の定数および初期化モジュール。
Description:
    アプリケーションバージョン、ツールID、アプリ英語名称、対象種別定数、
    session.json 識別定数、共通マスタ識別定数、メッセージID定数、
    共通マスタDB初期化・再読込、ロガー生成、Tkinter グローバル例外ハンドラ登録、
    およびメッセージ解決窓口を一元管理します。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from pathlib import Path
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_app_paths
from fws_lib.general import fws_common_master
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_exception_handler
#endregion


#region constants
APP_VERSION: str = "1.1.0.0"
"""str - アプリケーションバージョン"""

EXCLUDED_TREE_DIRNAMES: frozenset[str] = frozenset(
    {"__pycache__", ".git", ".agent_tmp", ".venv", "venv"}
)
"""frozenset[str] - ディレクトリツリー走査から除外するディレクトリ名集合"""

APP_TOOL_ID: str = "T0007"
"""str - 共通マスタDB上のアプリケーションツールID"""

APP_NAME_ENGLISH: str = "fws_template_generator"
"""str - アプリケーション英語名称"""

WINDOW_TITLE: str = "FWS テンプレートジェネレータ"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

TARGET_TYPE_APPS_TKINTER: str = "apps_tkinter"
"""str - 対象種別識別子（業務Tkinterアプリ）"""

TARGET_TYPE_APPS_CONSOLE: str = "apps_console"
"""str - 対象種別識別子（業務Consoleアプリ）"""

TARGET_TYPE_TOOLS_TKINTER: str = "tools_tkinter"
"""str - 対象種別識別子（運用・開発支援Tkinterツール）"""

TARGET_TYPE_TOOLS_CONSOLE: str = "tools_console"
"""str - 対象種別識別子（運用・開発支援Consoleツール）"""

TARGET_TYPE_LIB: str = "fws_lib"
"""str - 対象種別識別子（共通ライブラリ）"""

SESSION_SECTION_MAIN: str = "main"
"""str - セッションJSON上のメイン画面セクション名"""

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

SESSION_KEY_ROOT_DIR: str = "root_dir"
"""str - セッションJSON上のルートディレクトリキー"""

SESSION_KEY_MAIN_SASH_POSITIONS: str = "main_sash_positions"
"""str - セッションJSON上のメイン左右分割サッシュ位置キー"""

SESSION_KEY_RIGHT_SASH_POSITIONS: str = "right_sash_positions"
"""str - セッションJSON上の右ペイン上下分割サッシュ位置キー"""

CODE_GROUP_APP_FONT: str = "APP_FONT"
"""str - アプリ共通フォント設定の固定値グループID"""

CODE_ID_FONT_NAME: str = "FONT_NAME"
"""str - 標準フォント名の固定値ID"""

CODE_ID_FONT_SIZE: str = "FONT_SIZE"
"""str - 標準フォントサイズの固定値ID"""

CODE_GROUP_WINDOW_SETTINGS: str = "GC0001"
"""str - ウィンドウ設定の固定値グループID"""

CODE_ID_DEFAULT_WINDOW_WIDTH: str = "C0001"
"""str - メインウィンドウ初期幅の固定値ID"""

CODE_ID_DEFAULT_WINDOW_HEIGHT: str = "C0002"
"""str - メインウィンドウ初期高さの固定値ID"""

CODE_ID_MIN_WINDOW_WIDTH: str = "C0003"
"""str - メインウィンドウ最小幅の固定値ID"""

CODE_ID_MIN_WINDOW_HEIGHT: str = "C0004"
"""str - メインウィンドウ最小高さの固定値ID"""

CODE_ID_DEFAULT_MAIN_SASH_RATIO: str = "C0005"
"""str - 左右分割初期比率の固定値ID"""

CODE_ID_DEFAULT_RIGHT_SASH_RATIO: str = "C0006"
"""str - 右ペイン上下分割初期比率の固定値ID"""

MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

MSG_INFO_REFRESHED: str = "I101"
"""str - リフレッシュ完了通知メッセージID"""

MSG_INFO_INIT_COMPLETED: str = "I102"
"""str - 初期ディレクトリ作成完了通知メッセージID"""

MSG_INFO_SYNC_COMPLETED: str = "I103"
"""str - 同期・展開完了通知メッセージID"""

MSG_INFO_LOG_CLEARED: str = "I104"
"""str - 実行ログクリア通知メッセージID"""

MSG_WARN_ROOT_DIR_INVALID: str = "W101"
"""str - ルートディレクトリ不正警告メッセージID"""

MSG_WARN_APP_NAME_INVALID: str = "W102"
"""str - 対象設定バリデーション警告メッセージID"""

MSG_WARN_SYNC_PREREQUISITE: str = "W103"
"""str - 同期前提未充足警告メッセージID"""

MSG_WARN_OPEN_FAILED: str = "W104"
"""str - OS起動・エクスプローラ起動失敗警告メッセージID"""

MSG_WARN_SYNC_CANCELED: str = "W105"
"""str - 同期確認キャンセル通知メッセージID"""

MSG_ERR_INIT_FAILED: str = "E101"
"""str - 初期ディレクトリ作成エラーメッセージID"""

MSG_ERR_SYNC_FAILED: str = "E102"
"""str - 同期・展開エラーメッセージID"""

MSG_ERR_REFRESH_FAILED: str = "E103"
"""str - リフレッシュエラーメッセージID"""

MSG_CONFIRM_SYNC: str = "Q101"
"""str - 同期・展開実行前確認メッセージID"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーションパス集約オブジェクト（実行時設定）"""

APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーションロガー（実行時設定）"""

APP_FONT_NAME: str
"""str - 標準フォント名（共通マスタから読込）"""

APP_FONT_SIZE: int
"""int - 標準フォントサイズ（共通マスタから読込）"""

DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウ初期幅（ピクセル・共通マスタから読込）"""

DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウ初期高さ（ピクセル・共通マスタから読込）"""

MIN_WINDOW_WIDTH: int
"""int - メインウィンドウ最小幅（ピクセル・共通マスタから読込）"""

MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウ最小高さ（ピクセル・共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO: float
"""float - 左右分割ペイン初期サッシュ比率（0.0〜1.0・共通マスタから読込）"""

DEFAULT_RIGHT_SASH_RATIO: float
"""float - 右ペイン上下分割ペイン初期サッシュ比率（0.0〜1.0・共通マスタから読込）"""
#endregion


#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーション実行時定数および共通マスタDBを初期化します。
    Description:
        パス一式を解決して共通マスタDBのスキーマ作成・初期データ投入・キャッシュ読込を実行し、
        共通マスタから実行時設定を読み込みます。続けてアプリケーションロガーを生成し、
        Tkinter グローバル例外ハンドラを登録します。
    Args:
        project_dir: Path - モノレポの Python プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリのパス。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_tools/tkinter/fws_template_generator"),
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
        error_dialog_title=WINDOW_TITLE,
    )


def reload_master_values() -> None:
    """
    Summary:
        共通マスタキャッシュから実行時設定値8項目を再読み込みして反映します。
    Description:
        フォント設定およびウィンドウ・分割ペイン設定を fws_common_master.get_code_value() から取得し、
        モジュール変数へ反映します。未登録キーがある場合は KeyError をそのまま送出します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError - 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(APP_FONT_SIZE)
        # -> 9
    """
    global APP_FONT_NAME, APP_FONT_SIZE
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
    global MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO, DEFAULT_RIGHT_SASH_RATIO
    APP_FONT_NAME = fws_common_master.get_code_value(
        CODE_GROUP_APP_FONT,
        CODE_ID_FONT_NAME,
    )
    APP_FONT_SIZE = fws_common_master.get_code_value(
        CODE_GROUP_APP_FONT,
        CODE_ID_FONT_SIZE,
    )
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
    DEFAULT_MAIN_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO,
    )
    DEFAULT_RIGHT_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_RIGHT_SASH_RATIO,
    )


def get_message(
    message_id: str,
    params: list[Any] | tuple[Any, ...] | None = None,
) -> str:
    """
    Summary:
        共通マスタDBからメッセージIDに対応する表示文字列を取得します。
    Description:
        fws_common_master.get_message() へ委譲してメッセージ解決およびプレースホルダー置換を行います。
    Args:
        message_id: str - 取得対象のメッセージID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換パラメータ列。既定値は None。
    Returns:
        str - 解決済みのメッセージ文字列。
    Example:
        msg = get_message(MSG_INFO_INIT_COMPLETED, [2, 1])
        # -> '初期ディレクトリ作成が完了しました（作成: 2件 / スキップ: 1件）。'
    """
    return fws_common_master.get_message(message_id, params)
#endregion
