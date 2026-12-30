"""
Summary:
    FWS 3ペインファイルワークフロー共通の定数および初期化モジュール。
Description:
    アプリケーションバージョン、ツールID、アプリ英語名称、バッチ対応拡張子・監視間隔、
    session.json 識別定数、共通マスタ識別定数、メッセージID定数、
    共通マスタDB初期化・再読込、ロガー生成、Tkinter グローバル例外ハンドラ登録、
    およびメッセージ解決窓口を一元管理します。
Attachment:
    なし
Version:
    1.5.0.0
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
APP_VERSION: str = "1.5.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0008"
"""str - 共通マスタDB上のアプリケーションツールID"""

APP_NAME_ENGLISH: str = "fws_file_workflow_filer"
"""str - アプリケーション英語名称"""

WINDOW_TITLE: str = "FWS 3ペインファイルワークフロー"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

SUPPORTED_BATCH_EXTENSIONS: tuple[str, ...] = (".bat", ".cmd", ".vbs")
"""tuple[str, ...] - 実行許可するバッチ・VBSファイル拡張子（小文字）"""

BATCH_POLL_INTERVAL_MS: int = 500
"""int - 非同期バッチプロセス終了監視の間隔（ミリ秒）"""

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

SESSION_KEY_MAIN_SASH_POSITIONS: str = "main_sash_positions"
"""str - セッションJSON上のメイン3分割サッシュ位置キー"""

SESSION_KEY_SOURCE_BLOCKS: str = "source_blocks"
"""str - セッションJSON上の参照元（左ペイン）ブロック一覧キー"""

SOURCE_TREE_DEFAULT_HEIGHT_LINES: int = 8
"""int - 参照元ディレクトリツリーの既定表示行数"""

SOURCE_TREE_MIN_HEIGHT_LINES: int = 3
"""int - 参照元ディレクトリツリーの最小表示行数"""

SOURCE_TREE_MAX_HEIGHT_LINES: int = 40
"""int - 参照元ディレクトリツリーの最大表示行数"""

SOURCE_TREE_LINE_HEIGHT_PX: int = 20
"""int - 参照元ディレクトリツリーのリサイズ計算用1行あたりピクセル高さ"""

SESSION_KEY_WORK_ROOT_DIR: str = "work_root_dir"
"""str - セッションJSON上の作業領域（中央ペイン）ルートディレクトリキー"""

SESSION_KEY_DEST_ROOT_DIR: str = "dest_root_dir"
"""str - セッションJSON上の出力先（右ペイン）ルートディレクトリキー"""

SESSION_KEY_BATCH_FILE_PATH: str = "batch_file_path"
"""str - セッションJSON上の実行バッチファイルパスキー"""

SESSION_KEY_SELECTED_PRESET_NAME: str = "selected_preset_name"
"""str - セッションJSON上の選択中フロー名キー"""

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

CODE_ID_DEFAULT_MAIN_SASH_RATIO_1: str = "C0005"
"""str - 横3分割第1サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_MAIN_SASH_RATIO_2: str = "C0006"
"""str - 横3分割第2サッシュ初期比率の固定値ID"""

MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

MSG_INFO_REFRESHED: str = "I101"
"""str - 全体リフレッシュ完了通知メッセージID"""

MSG_INFO_COPY_COMPLETED: str = "I102"
"""str - コピー完了通知メッセージID"""

MSG_INFO_PREVIEW_OPENED: str = "I103"
"""str - 参照元一時コピー閲覧起動通知メッセージID"""

MSG_INFO_BATCH_STARTED: str = "I104"
"""str - バッチ実行開始通知メッセージID"""

MSG_INFO_BATCH_FINISHED: str = "I105"
"""str - バッチ正常終了通知メッセージID"""

MSG_INFO_PRESET_SAVED: str = "I106"
"""str - フロー保存完了通知メッセージID"""

MSG_INFO_PRESET_LOADED: str = "I107"
"""str - フロー読込完了通知メッセージID"""

MSG_INFO_PRESET_DELETED: str = "I108"
"""str - フロー削除完了通知メッセージID"""

MSG_WARN_ROOT_DIR_INVALID: str = "W101"
"""str - ルートディレクトリ不正警告メッセージID"""

MSG_WARN_SOURCE_NOT_SELECTED: str = "W102"
"""str - コピー元未選択・不存在警告メッセージID"""

MSG_WARN_DEST_DIR_INVALID: str = "W103"
"""str - コピー先ディレクトリ無効警告メッセージID"""

MSG_WARN_COPY_DEST_PROTECTED: str = "W104"
"""str - 参照元ルート同一時のコピー拒否警告メッセージID"""

MSG_WARN_COPY_SELF_OR_DESCENDANT: str = "W105"
"""str - 自己コピー・配下再帰コピー拒否警告メッセージID"""

MSG_WARN_COPY_TYPE_MISMATCH: str = "W106"
"""str - 同名異種別エントリ衝突警告メッセージID"""

MSG_WARN_COPY_CANCELED: str = "W107"
"""str - 上書きコピー確認キャンセル通知メッセージID"""

MSG_WARN_BATCH_FILE_INVALID: str = "W108"
"""str - バッチファイル不正警告メッセージID"""

MSG_WARN_BATCH_WORK_DIR_INVALID: str = "W109"
"""str - バッチ作業ディレクトリ無効警告メッセージID"""

MSG_WARN_BATCH_FAILED_EXIT: str = "W110"
"""str - バッチ異常終了通知メッセージID"""

MSG_WARN_OPEN_FAILED: str = "W111"
"""str - OS起動・エクスプローラ起動失敗警告メッセージID"""

MSG_WARN_BATCH_WORK_DIR_PROTECTED: str = "W112"
"""str - 参照元ルート同一時のバッチ実行拒否警告メッセージID"""

MSG_WARN_FILE_OPS_DISABLED_PROTECTED: str = "W113"
"""str - 参照元ルート同一によるファイル操作自動無効化警告メッセージID"""

MSG_WARN_PRESET_NAME_EMPTY: str = "W114"
"""str - フロー名未入力警告メッセージID"""

MSG_WARN_PRESET_NOT_FOUND: str = "W115"
"""str - フロー未存在警告メッセージID"""

MSG_WARN_PRESET_LOADED_WITH_INVALID_DIRS: str = "W116"
"""str - 不存在ディレクトリ含むフロー読込警告メッセージID"""

MSG_ERR_COPY_FAILED: str = "E101"
"""str - コピー処理エラーメッセージID"""

MSG_ERR_PREVIEW_COPY_FAILED: str = "E102"
"""str - 一時コピー作成エラーメッセージID"""

MSG_ERR_BATCH_LAUNCH_FAILED: str = "E103"
"""str - バッチ起動エラーメッセージID"""

MSG_ERR_REFRESH_FAILED: str = "E104"
"""str - リフレッシュエラーメッセージID"""

MSG_ERR_PRESET_OPERATION_FAILED: str = "E105"
"""str - フロー操作エラーメッセージID"""

MSG_CONFIRM_COPY_OVERWRITE: str = "Q101"
"""str - 上書きコピー実行前確認メッセージID"""

MSG_CONFIRM_PRESET_OVERWRITE: str = "Q102"
"""str - フロー上書き保存確認メッセージID"""

MSG_CONFIRM_PRESET_DELETE: str = "Q103"
"""str - フロー削除確認メッセージID"""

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

DEFAULT_MAIN_SASH_RATIO_1: float
"""float - 横3分割第1サッシュ初期比率（0.0〜1.0・共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO_2: float
"""float - 横3分割第2サッシュ初期比率（0.0〜1.0・共通マスタから読込）"""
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
            Path("fws_python3_13/fws_apps/tkinter/fws_file_workflow_filer"),
        )
        print(APP_VERSION)
        # -> 1.5.0.0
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
        error_dialog_title=WINDOW_TITLE,
    )


def reload_master_values() -> None:
    """
    Summary:
        共通マスタキャッシュから実行時設定値8項目を再読み込みして反映します。
    Description:
        フォント設定およびウィンドウ・横3分割ペイン設定を fws_common_master.get_code_value() から取得し、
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
    global DEFAULT_MAIN_SASH_RATIO_1, DEFAULT_MAIN_SASH_RATIO_2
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
    DEFAULT_MAIN_SASH_RATIO_1 = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO_1,
    )
    DEFAULT_MAIN_SASH_RATIO_2 = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO_2,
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
        msg = get_message(MSG_INFO_BATCH_FINISHED, ["run.bat"])
        # -> 'バッチ実行が完了しました: run.bat（終了コード: 0）'
    """
    return fws_common_master.get_message(message_id, params)
#endregion
