"""
Summary:
    マニュアルシートアプリの定数および初期化処理モジュール。
Description:
    アプリケーションバージョン、ツールID、共通マスタ識別定数、セッションJSON識別定数、
    および共通マスタDBから読み込む実行時定数の定義と、共通マスタDB・パス情報の初期化関数を提供します。
Attachment:
    なし
Version:
    1.2.0.0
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
APP_VERSION: str = "1.2.0.0"
"""str - アプリケーションバージョン"""
APP_TOOL_ID: str = "T0005"
"""str - 共通マスタ上の自アプリツールID"""
APP_NAME_ENGLISH: str = "fws_manual_sheet"
"""str - アプリケーション英語名称"""

SHEET_TYPE_TEMPLATE: str = "TEMPLATE"
"""str - 手順書種別（原本）"""
SHEET_TYPE_EXECUTION: str = "EXECUTION"
"""str - 手順書種別（実行シート）"""

MSG_WARN_TITLE_REQUIRED: str = "W001"
"""str - 保存時のタイトル未入力警告メッセージID"""
MSG_WARN_SELECT_SOURCE_TEMPLATE: str = "W002"
"""str - 実行コピー時の複製元未選択警告メッセージID"""
MSG_WARN_TEMPLATE_ONLY_COPY: str = "W003"
"""str - 実行コピー時の原本以外選択警告メッセージID"""
MSG_WARN_NO_DELETE_TARGET: str = "W004"
"""str - 削除対象未選択警告メッセージID"""
MSG_CONFIRM_DELETE_MANUAL: str = "Q001"
"""str - 単体手順書削除確認メッセージID"""
MSG_CONFIRM_DELETE_TEMPLATE_WITH_EXECUTIONS: str = "Q002"
"""str - 配下実行シート付き原本手順書削除確認メッセージID"""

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
SESSION_KEY_SASH_POSITIONS: str = "sash_positions"
"""str - セッションJSON上の左右分割サッシュ位置キー"""
SESSION_KEY_RIGHT_BODY_SASH_POSITIONS: str = "right_body_sash_positions"
"""str - セッションJSON上の右ペイン上下分割サッシュ位置キー"""
SESSION_KEY_EDITOR_SASH_POSITIONS: str = "editor_sash_positions"
"""str - セッションJSON上のシート・ワークフロー分割サッシュ位置キー"""

CODE_GROUP_WINDOW_SETTINGS: str = "GC0002"
"""str - 共通マスタのウィンドウ設定コードグループID"""
CODE_ID_DEFAULT_WINDOW_WIDTH: str = "C0002"
"""str - メインウィンドウ初期幅のコードID"""
CODE_ID_DEFAULT_WINDOW_HEIGHT: str = "C0003"
"""str - メインウィンドウ初期高さのコードID"""
CODE_ID_MIN_WINDOW_WIDTH: str = "C0004"
"""str - メインウィンドウ最小幅のコードID"""
CODE_ID_MIN_WINDOW_HEIGHT: str = "C0005"
"""str - メインウィンドウ最小高さのコードID"""
CODE_ID_DEFAULT_MAIN_SASH_RATIO: str = "C0006"
"""str - メイン左右分割ペイン初期サッシュ位置比率のコードID"""
CODE_ID_DEFAULT_RIGHT_BODY_SASH_RATIO: str = "C0007"
"""str - 右ペイン上下分割初期サッシュ位置比率のコードID"""
CODE_ID_DEFAULT_EDITOR_SASH_RATIO: str = "C0008"
"""str - シート・ワークフロー分割初期サッシュ位置比率のコードID"""
CODE_GROUP_SHEET_SETTINGS: str = "GC0003"
"""str - 共通マスタの方眼紙シート設定コードグループID"""
CODE_ID_DEFAULT_CELL_WIDTH: str = "C0009"
"""str - 方眼紙セル標準幅のコードID"""
CODE_ID_MIN_CELL_WIDTH: str = "C0010"
"""str - 方眼紙セル最小幅のコードID"""
CODE_ID_DEFAULT_ROW_COUNT: str = "C0011"
"""str - 方眼紙シート初期行数のコードID"""
CODE_ID_DEFAULT_COL_COUNT: str = "C0012"
"""str - 方眼紙シート初期列数のコードID"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーション各種パス集約オブジェクト"""
APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーションロガー"""
DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウの初期幅（px）（共通マスタから読み込み）"""
DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウの初期高さ（px）（共通マスタから読み込み）"""
MIN_WINDOW_WIDTH: int
"""int - メインウィンドウの最小幅（px）（共通マスタから読み込み）"""
MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウの最小高さ（px）（共通マスタから読み込み）"""
DEFAULT_MAIN_SASH_RATIO: float
"""float - メイン左右分割ペインの初期サッシュ位置比率（共通マスタから読み込み）"""
DEFAULT_RIGHT_BODY_SASH_RATIO: float
"""float - 右ペイン上下分割の初期サッシュ位置比率（共通マスタから読み込み）"""
DEFAULT_EDITOR_SASH_RATIO: float
"""float - シート・ワークフロー分割の初期サッシュ位置比率（共通マスタから読み込み）"""
DEFAULT_CELL_WIDTH: int
"""int - 方眼紙セルの標準幅（px）（共通マスタから読み込み）"""
MIN_CELL_WIDTH: int
"""int - 方眼紙セルの最小幅（px）（共通マスタから読み込み）"""
DEFAULT_ROW_COUNT: int
"""int - 方眼紙シートの初期行数（共通マスタから読み込み）"""
DEFAULT_COL_COUNT: int
"""int - 方眼紙シートの初期列数（共通マスタから読み込み）"""
#endregion


#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        共通マスタDBおよび自アプリDBを初期化し、実行時定数と各種パス情報を構築します。
    Description:
        FWS_APP_PATHS を生成して fws_common_master.setup_and_initialize() を呼び出し、
        共通マスタDBスキーマ作成、data/init_db.sql 実行（自アプリDBスキーマ＋共通マスタ初期データ投入）、
        およびキャッシュ読込を一括実行します。続けて reload_master_values() で実行時定数を取得し、
        ロガー生成および Tkinter グローバル例外ハンドラ登録を行います。
    Args:
        project_dir: Path - プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリ。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_apps/tkinter/fws_manual_sheet"),
        )
        # -> None（共通マスタDB・自アプリDB初期化、定数読み込み、および FWS_APP_PATHS を構築）
    """
    global FWS_APP_PATHS, APP_LOGGER

    FWS_APP_PATHS = fws_app_paths.create_app_paths(project_dir, app_dir, APP_NAME_ENGLISH)
    fws_common_master.setup_and_initialize(
        FWS_APP_PATHS.path_master_common_db,
        FWS_APP_PATHS.dir_app_data / fws_const_lib.FILE_NAME_INIT_DB_SQL,
        APP_TOOL_ID,
        app_db_path=FWS_APP_PATHS.path_app_db_file,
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
        共通マスタキャッシュからウィンドウ設定・方眼紙シート設定の実行時定数を再読み込みします。
    Description:
        fws_common_master.get_code_value() からウィンドウ初期／最小サイズ・サッシュ比率・
        方眼紙セル設定を取得し、モジュールグローバル変数へ反映します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError - 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(DEFAULT_WINDOW_WIDTH)
        # -> 1280
    """
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
    global MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO, DEFAULT_RIGHT_BODY_SASH_RATIO, DEFAULT_EDITOR_SASH_RATIO
    global DEFAULT_CELL_WIDTH, MIN_CELL_WIDTH, DEFAULT_ROW_COUNT, DEFAULT_COL_COUNT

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
    DEFAULT_RIGHT_BODY_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_RIGHT_BODY_SASH_RATIO,
    )
    DEFAULT_EDITOR_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_EDITOR_SASH_RATIO,
    )
    DEFAULT_CELL_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_SHEET_SETTINGS,
        CODE_ID_DEFAULT_CELL_WIDTH,
    )
    MIN_CELL_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_SHEET_SETTINGS,
        CODE_ID_MIN_CELL_WIDTH,
    )
    DEFAULT_ROW_COUNT = fws_common_master.get_code_value(
        CODE_GROUP_SHEET_SETTINGS,
        CODE_ID_DEFAULT_ROW_COUNT,
    )
    DEFAULT_COL_COUNT = fws_common_master.get_code_value(
        CODE_GROUP_SHEET_SETTINGS,
        CODE_ID_DEFAULT_COL_COUNT,
    )
#endregion
