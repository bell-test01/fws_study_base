"""
Summary:
    チャットテンプレートアプリの定数定義および初期化モジュール。
Description:
    アプリケーションバージョン、ツールID、パス解決、ロガー生成、Tkinter グローバル例外ハンドラ登録、
    session.json キー定数、共通マスタDB（メッセージ・固定値・画面定数）の初期化・再読込・取得窓口を
    一元管理します。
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
# -----------------------------------------------------------------------------
# アプリケーション管理値
# -----------------------------------------------------------------------------
APP_VERSION: str = "1.1.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0004"
"""str - 共通マスタ上の自アプリツールID"""

WINDOW_TITLE: str = "FWS チャットテンプレート作成ツール"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

APP_NAME_ENGLISH: str = "fws_chat_template"
"""str - アプリケーション英語名称"""

DB_NAME_MASTER_R: str = "fws_master_r"
"""str - マスタデータベース名称（兼ATTACHスキーマエイリアス名）"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーション共通パス解決オブジェクト"""

PATH_MASTER_R_DB_FILE: Path = Path()
"""Path - マスタDB（fws_master_r.db）ファイルパス"""

ATTACHE_DB_PATHS: dict[str, str | Path] = {}
"""dict[str, str | Path] - メインDB接続時のATTACHデータベースパス辞書"""

APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーション共通ロガーインスタンス"""

# -----------------------------------------------------------------------------
# 共通定数（業務）
# -----------------------------------------------------------------------------
URGENCY_LEVELS: tuple[str, ...] = ("Low", "high1", "high2", "critical")
"""tuple[str, ...] - 緊急度判定対象の正規表記一覧"""

CIRCLED_NUMBERS: str = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
"""str - ブロック連番等に用いる丸数字文字集合"""

# -----------------------------------------------------------------------------
# session.json セクション・キー定数
# -----------------------------------------------------------------------------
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
"""str - セッションJSON上のメイン左右分割サッシュ位置キー"""

SESSION_KEY_TIMELINE_SASH_POSITIONS: str = "timeline_sash_positions"
"""str - セッションJSON上の時系列上下分割サッシュ位置キー"""

SESSION_KEY_DESC_SASH_POSITIONS: str = "desc_sash_positions"
"""str - セッションJSON上のDescription領域サッシュ位置キー"""

SESSION_KEY_DEVICE_SASH_POSITIONS: str = "device_sash_positions"
"""str - セッションJSON上の機器領域サッシュ位置キー"""

SESSION_KEY_WORKSPACE_SASH_POSITIONS: str = "workspace_sash_positions"
"""str - セッションJSON上のワークスペース領域サッシュ位置キー"""

# -----------------------------------------------------------------------------
# 共通マスタ（master_code_value）コードグループ・コードID定数
# code_id は init_db.sql と完全一致（ツール内一意採番）
# -----------------------------------------------------------------------------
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

CODE_GROUP_UI_SETTINGS: str = "UI_SETTINGS"
"""str - UI設定コードグループID"""
CODE_ID_DEFAULT_WINDOW_WIDTH: str = "C0101"
"""str - メイン画面初期幅コードID"""
CODE_ID_DEFAULT_WINDOW_HEIGHT: str = "C0102"
"""str - メイン画面初期高さコードID"""
CODE_ID_MIN_WINDOW_WIDTH: str = "C0103"
"""str - メイン画面最小幅コードID"""
CODE_ID_MIN_WINDOW_HEIGHT: str = "C0104"
"""str - メイン画面最小高さコードID"""
CODE_ID_DEFAULT_DESC_IMPORT_WIDTH: str = "C0105"
"""str - Description取込子画面初期幅コードID"""
CODE_ID_DEFAULT_DESC_IMPORT_HEIGHT: str = "C0106"
"""str - Description取込子画面初期高さコードID"""
CODE_ID_MIN_DESC_IMPORT_WIDTH: str = "C0107"
"""str - Description取込子画面最小幅コードID"""
CODE_ID_MIN_DESC_IMPORT_HEIGHT: str = "C0108"
"""str - Description取込子画面最小高さコードID"""
CODE_ID_DEFAULT_FOLDER_SELECT_WIDTH: str = "C0109"
"""str - 作業フォルダ選択子画面初期幅コードID"""
CODE_ID_DEFAULT_FOLDER_SELECT_HEIGHT: str = "C0110"
"""str - 作業フォルダ選択子画面初期高さコードID"""
CODE_ID_DEFAULT_MAIN_SASH_RATIO: str = "C0111"
"""str - メイン左右分割初期サッシュ比率コードID"""
CODE_ID_DEFAULT_TIMELINE_SASH_RATIO: str = "C0112"
"""str - 時系列上下分割初期サッシュ比率コードID"""
CODE_ID_DEFAULT_DESC_SASH_RATIO: str = "C0113"
"""str - Description領域初期サッシュ比率コードID"""
CODE_ID_DEFAULT_DEVICE_SASH_RATIO: str = "C0114"
"""str - 機器領域初期サッシュ比率コードID"""
CODE_ID_DEFAULT_WORKSPACE_SASH_RATIO: str = "C0115"
"""str - ワークスペース領域初期サッシュ比率コードID"""

CODE_GROUP_APP_SETTINGS: str = "APP_SETTINGS"
"""str - アプリ設定コードグループID"""
CODE_ID_TICKET_URL_TEMPLATE: str = "C0201"
"""str - チケット番号埋め込み用URLテンプレートコードID"""
CODE_ID_ONSITE_BEHAVIOR_NOTICE_URL: str = "C0202"
"""str - 現地対応行動注意事項参照URLコードID"""
CODE_ID_WORK_FOLDER_ROOT_PATH: str = "C0203"
"""str - 作業フォルダ検索起点パスコードID"""
CODE_ID_MANUAL_FOLDER_ROOT_PATH: str = "C0204"
"""str - 手順書フォルダ検索起点パスコードID"""
CODE_ID_CHECKSHEET_FOLDER_ROOT_PATH: str = "C0205"
"""str - チェックシートフォルダ検索起点パスコードID"""
CODE_ID_DEVICE_NOTES_FOLDER_ROOT_PATH: str = "C0206"
"""str - 機種注意事項画像フォルダ検索起点パスコードID"""

CODE_GROUP_DEVICE_NOTE_IMAGE_EXTENSIONS: str = "DEVICE_NOTE_IMAGE_EXTENSIONS"
"""str - 機種注意事項画像対応拡張子コードグループID"""

CODE_GROUP_CODE_CONST: str = "CODE_CONST"
"""str - 画面定数・表示文言コードグループID"""

# -----------------------------------------------------------------------------
# 実行時設定変数（reload_master_values で共通マスタから読込）
# -----------------------------------------------------------------------------
APP_FONT_NAME: str
"""str - アプリケーション標準フォント名"""
APP_FONT_SIZE: int
"""int - アプリケーション標準フォントサイズ"""
MIN_FONT_SIZE: int
"""int - アプリケーション最小フォントサイズ"""
MAX_FONT_SIZE: int
"""int - アプリケーション最大フォントサイズ"""
DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウの初期幅（px）"""
DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウの初期高さ（px）"""
MIN_WINDOW_WIDTH: int
"""int - メインウィンドウの最小幅（px）"""
MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウの最小高さ（px）"""
DEFAULT_DESC_IMPORT_WIDTH: int
"""int - Description取込子画面の初期幅（px）"""
DEFAULT_DESC_IMPORT_HEIGHT: int
"""int - Description取込子画面の初期高さ（px）"""
MIN_DESC_IMPORT_WIDTH: int
"""int - Description取込子画面の最小幅（px）"""
MIN_DESC_IMPORT_HEIGHT: int
"""int - Description取込子画面の最小高さ（px）"""
DEFAULT_FOLDER_SELECT_WIDTH: int
"""int - 作業フォルダ選択子画面の初期幅（px）"""
DEFAULT_FOLDER_SELECT_HEIGHT: int
"""int - 作業フォルダ選択子画面の初期高さ（px）"""
DEFAULT_MAIN_SASH_RATIO: float
"""float - メイン左右分割初期サッシュ比率"""
DEFAULT_TIMELINE_SASH_RATIO: float
"""float - 時系列上下分割初期サッシュ比率"""
DEFAULT_DESC_SASH_RATIO: float
"""float - Description領域初期サッシュ比率"""
DEFAULT_DEVICE_SASH_RATIO: float
"""float - 機器領域初期サッシュ比率"""
DEFAULT_WORKSPACE_SASH_RATIO: float
"""float - ワークスペース領域初期サッシュ比率"""
TICKET_URL_TEMPLATE: str
"""str - チケット番号埋め込み用URLテンプレート"""
ONSITE_BEHAVIOR_NOTICE_URL: str
"""str - 現地対応行動注意事項参照URL"""
WORK_FOLDER_ROOT_PATH: str
"""str - 作業フォルダ検索起点パス"""
MANUAL_FOLDER_ROOT_PATH: str
"""str - 手順書フォルダ検索起点パス"""
CHECKSHEET_FOLDER_ROOT_PATH: str
"""str - チェックシートフォルダ検索起点パス"""
DEVICE_NOTES_FOLDER_ROOT_PATH: str
"""str - 機種注意事項画像フォルダ検索起点パス"""
DEVICE_NOTE_IMAGE_EXTENSIONS: tuple[str, ...]
"""tuple[str, ...] - 機種注意事項画像として読み込む対応拡張子"""
CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE: str
"""str - 機種名を検索条件に埋め込んだチェックシートフォルダパス固定テンプレート"""

# -----------------------------------------------------------------------------
# メッセージID・語句ID定数
# -----------------------------------------------------------------------------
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
MSG_INFO_CANDIDATES_FILTERED: str = "I008"
"""str - チケット候補絞り込み完了メッセージID"""
MSG_INFO_UPDATED: str = "I009"
"""str - 更新完了メッセージID"""
MSG_INFO_TARGET_LOADED: str = "I010"
"""str - 対象読み込み完了メッセージID"""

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

MSG_ERR_INVALID_FONT_SIZE: str = "E003"
"""str - 不正フォントサイズ入力エラーメッセージID"""

MSG_PARAM_TICKET: str = "P001"
"""str - 埋め込み語句ID（チケット）"""
MSG_PARAM_TASK: str = "P002"
"""str - 埋め込み語句ID（タスク）"""
MSG_PARAM_SAVE: str = "P004"
"""str - 埋め込み語句ID（保存）"""
MSG_PARAM_DELETE: str = "P006"
"""str - 埋め込み語句ID（削除）"""
MSG_PARAM_ADD_TO_TIMELINE: str = "P007"
"""str - 埋め込み語句ID（時系列に追加）"""
MSG_PARAM_COMPLETE_WORK: str = "P008"
"""str - 埋め込み語句ID（作業完了に）"""
MSG_PARAM_CONFIRM_DELETE_TITLE: str = "P009"
"""str - 埋め込み語句ID（削除確認）"""
MSG_PARAM_TIMELINE_CARD_ORDER: str = "P014"
"""str - 埋め込み語句ID（時系列カードの並び順）"""

# -----------------------------------------------------------------------------
# 画面定数・表示文言コード定数（CODE_CONST）
# -----------------------------------------------------------------------------
CODE_CONST_C0000_SKIP_CHECK_LABEL: str = "C0000_001"
"""str - 共通 セクションスキップチェックラベルコード"""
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
CODE_CONST_T0013_ENTRY_FIELD_REPORT: str = "T0013_051"
"""str - T0013 報告内容項目名コード"""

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
CODE_CONST_T0013_PRE_MEETING_FIELD_REF_URL: str = "T0013_055"
"""str - T0013 事前打ち合わせ 参照URL項目名コード"""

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
CODE_CONST_T0013_PREP_FIELD_REPORT_DEVICE: str = "T0013_061"
"""str - T0013 事前準備 対象機器報告項目名コード"""
CODE_CONST_T0013_PREP_FIELD_REPORT_LED: str = "T0013_063"
"""str - T0013 事前準備 LED情報報告項目名コード"""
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
"""str - T0015 対応結果受領内容項目名コード"""
CODE_CONST_T0015_COMPLETE_LEAVING_HEADING: str = "T0015_039"
"""str - T0015 退局指示報告項目名コード"""
CODE_CONST_T0015_COMPLETE_LEAVING_DEFAULT: str = "T0015_040"
"""str - T0015 退局指示報告初期文言コード"""
CODE_CONST_T0015_WORK_REPLACE_REMOVED_HEADING: str = "T0015_043"
"""str - T0015 交換パーツ 抜去品情報見出しコード"""
CODE_CONST_T0015_WORK_FIELD_WORK_TYPE: str = "T0015_049"
"""str - T0015 作業種別項目名コード"""
CODE_CONST_T0015_WORK_FIELD_WORK_CONTENT: str = "T0015_050"
"""str - T0015 作業内容項目名コード"""
CODE_CONST_T0015_WORK_FIELD_BRANCH_DETAIL: str = "T0015_052"
"""str - T0015 作業枝番詳細項目名コード"""
CODE_CONST_T0015_WORK_REMOVAL_GRID_TITLE: str = "T0015_057"
"""str - T0015 抜去作業開始報告グリッド見出しテンプレートコード"""
CODE_CONST_T0015_WORK_REPLACE_GRID_TITLE: str = "T0015_058"
"""str - T0015 交換パーツグリッド見出しコード"""
CODE_CONST_T0015_WORK_CHK_FINAL_STEP: str = "T0015_061"
"""str - T0015 現地最終工程完了チェックラベルコード"""
CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX: str = "T0015_062"
"""str - T0015 現地最終作業完了見出しコード"""
CODE_CONST_T0015_COMPLETE_FIELD_RESULT: str = "T0015_063"
"""str - T0015 対応結果項目名コード"""
CODE_CONST_T0015_COMPLETE_DONE_PREPEND_MEMO: str = "T0015_064"
"""str - T0015 退局完了先頭メモテンプレートコード"""
#endregion

#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーションのパス情報、共通マスタDB、自アプリDB、ロガー、および例外ハンドラを初期化します。
    Description:
        エントリポイントから受け取ったプロジェクトルート・アプリルートを基にパス一式と
        ATTACH対象DB辞書を構築し、fws_common_master.setup_and_initialize() でスキーマ作成・
        初期データ投入・キャッシュ読込を一括実行します。続けて実行時設定読込、ロガー生成、
        および Tkinter グローバル例外ハンドラ登録を行います。
    Args:
        project_dir: Path - プロジェクトルートディレクトリパス（fws_python3_13）。
        app_dir: Path - アプリケーションルートディレクトリパス。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_apps/tkinter/fws_chat_template"),
        )
        # -> None（パス・DB・キャッシュ・ロガー・例外ハンドラを初期化）
    """
    global FWS_APP_PATHS, PATH_MASTER_R_DB_FILE, ATTACHE_DB_PATHS, APP_LOGGER
    FWS_APP_PATHS = fws_app_paths.create_app_paths(project_dir, app_dir, APP_NAME_ENGLISH)
    PATH_MASTER_R_DB_FILE = FWS_APP_PATHS.dir_db / f"{DB_NAME_MASTER_R}.db"
    ATTACHE_DB_PATHS = {
        DB_NAME_MASTER_R: PATH_MASTER_R_DB_FILE,
        fws_const_lib.DB_NAME_MASTER_COMMON: FWS_APP_PATHS.path_master_common_db,
    }
    fws_common_master.setup_and_initialize(
        FWS_APP_PATHS.path_master_common_db,
        FWS_APP_PATHS.dir_app_data / fws_const_lib.FILE_NAME_INIT_DB_SQL,
        APP_TOOL_ID,
        app_db_path=FWS_APP_PATHS.path_app_db_file,
        attach_db_paths={DB_NAME_MASTER_R: PATH_MASTER_R_DB_FILE},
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
        共通マスタキャッシュから実行時設定値を再読み込みしてモジュール変数へ反映します。
    Description:
        フォント設定・UI設定・アプリ設定・画像拡張子一覧を fws_common_master.get_code_value() から
        取得し、各モジュールグローバル変数へ反映します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError: 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(DEFAULT_WINDOW_WIDTH)
        # -> 1280
    """
    global APP_FONT_NAME, APP_FONT_SIZE, MIN_FONT_SIZE, MAX_FONT_SIZE
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT, MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_DESC_IMPORT_WIDTH, DEFAULT_DESC_IMPORT_HEIGHT
    global MIN_DESC_IMPORT_WIDTH, MIN_DESC_IMPORT_HEIGHT
    global DEFAULT_FOLDER_SELECT_WIDTH, DEFAULT_FOLDER_SELECT_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO, DEFAULT_TIMELINE_SASH_RATIO, DEFAULT_DESC_SASH_RATIO
    global DEFAULT_DEVICE_SASH_RATIO, DEFAULT_WORKSPACE_SASH_RATIO
    global TICKET_URL_TEMPLATE, ONSITE_BEHAVIOR_NOTICE_URL
    global WORK_FOLDER_ROOT_PATH, MANUAL_FOLDER_ROOT_PATH
    global CHECKSHEET_FOLDER_ROOT_PATH, DEVICE_NOTES_FOLDER_ROOT_PATH
    global DEVICE_NOTE_IMAGE_EXTENSIONS, CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE

    APP_FONT_NAME = str(fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_FONT_NAME))
    APP_FONT_SIZE = int(fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_FONT_SIZE))
    MIN_FONT_SIZE = int(fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_MIN_FONT_SIZE))
    MAX_FONT_SIZE = int(fws_common_master.get_code_value(CODE_GROUP_APP_FONT, CODE_ID_MAX_FONT_SIZE))

    DEFAULT_WINDOW_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_WINDOW_WIDTH)
    )
    DEFAULT_WINDOW_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_WINDOW_HEIGHT)
    )
    MIN_WINDOW_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_MIN_WINDOW_WIDTH)
    )
    MIN_WINDOW_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_MIN_WINDOW_HEIGHT)
    )
    DEFAULT_DESC_IMPORT_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_DESC_IMPORT_WIDTH)
    )
    DEFAULT_DESC_IMPORT_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_DESC_IMPORT_HEIGHT)
    )
    MIN_DESC_IMPORT_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_MIN_DESC_IMPORT_WIDTH)
    )
    MIN_DESC_IMPORT_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_MIN_DESC_IMPORT_HEIGHT)
    )
    DEFAULT_FOLDER_SELECT_WIDTH = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_FOLDER_SELECT_WIDTH)
    )
    DEFAULT_FOLDER_SELECT_HEIGHT = int(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_FOLDER_SELECT_HEIGHT)
    )
    DEFAULT_MAIN_SASH_RATIO = float(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_MAIN_SASH_RATIO)
    )
    DEFAULT_TIMELINE_SASH_RATIO = float(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_TIMELINE_SASH_RATIO)
    )
    DEFAULT_DESC_SASH_RATIO = float(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_DESC_SASH_RATIO)
    )
    DEFAULT_DEVICE_SASH_RATIO = float(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_DEVICE_SASH_RATIO)
    )
    DEFAULT_WORKSPACE_SASH_RATIO = float(
        fws_common_master.get_code_value(CODE_GROUP_UI_SETTINGS, CODE_ID_DEFAULT_WORKSPACE_SASH_RATIO)
    )

    TICKET_URL_TEMPLATE = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_TICKET_URL_TEMPLATE)
    )
    ONSITE_BEHAVIOR_NOTICE_URL = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_ONSITE_BEHAVIOR_NOTICE_URL)
    )
    WORK_FOLDER_ROOT_PATH = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_WORK_FOLDER_ROOT_PATH)
    )
    MANUAL_FOLDER_ROOT_PATH = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_MANUAL_FOLDER_ROOT_PATH)
    )
    CHECKSHEET_FOLDER_ROOT_PATH = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_CHECKSHEET_FOLDER_ROOT_PATH)
    )
    DEVICE_NOTES_FOLDER_ROOT_PATH = str(
        fws_common_master.get_code_value(CODE_GROUP_APP_SETTINGS, CODE_ID_DEVICE_NOTES_FOLDER_ROOT_PATH)
    )
    DEVICE_NOTE_IMAGE_EXTENSIONS = tuple(
        str(ext)
        for ext in fws_common_master.get_code_value(CODE_GROUP_DEVICE_NOTE_IMAGE_EXTENSIONS).keys()
    )
    CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE = (
        rf"{CHECKSHEET_FOLDER_ROOT_PATH}\{{model_name}}_チェックシート"
    )


def get_message(message_id: str, params: list[str] | None = None) -> str:
    """
    Summary:
        メッセージIDに対応する文言を取得し、プレースホルダーを置換します。
    Description:
        fws_common_master.get_message() へ処理を委譲し、共通マスタキャッシュから
        メッセージ文言の取得およびパラメータ置換を行います。
    Args:
        message_id: str - メッセージIDまたは語句ID。
        params: list[str] | None - プレースホルダー置換用パラメータ（省略時はNone）。
    Returns:
        str - 整形済みメッセージ文言。
    Example:
        msg = get_message("I007", ["P011", "P012"])
        # -> "カラーモードを [ダークモード] に切り替えました。"
    """
    return fws_common_master.get_message(message_id, params)


def get_code_const(code_id: str) -> str:
    """
    Summary:
        画面定数コードに対応する表示文言を取得します。
    Description:
        共通マスタキャッシュ（CODE_GROUP_CODE_CONST）から画面定数コードに対応する
        表示文言を取得して返却します。
    Args:
        code_id: str - 画面定数コードID。
    Returns:
        str - 表示文言文字列。
    Raises:
        KeyError: code_id が空文字の場合、または対象コードが共通マスタに未登録の場合。
    Example:
        text = get_code_const("C0000_001")
        # -> "スキップする。"
    """
    if not code_id:
        raise KeyError("画面定数コードIDが空文字です。")
    return str(fws_common_master.get_code_value(CODE_GROUP_CODE_CONST, code_id))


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
    Example:
        path_str = resolve_checksheet_folder_path("RTX1220")
        # -> "<CHECKSHEET_FOLDER_ROOT_PATH>\\RTX1220_チェックシート"
    """
    trimmed_model: str = model_name.strip()
    if not trimmed_model:
        return ""
    return CHECKSHEET_DEVICE_FOLDER_PATH_TEMPLATE.format(model_name=trimmed_model)
#endregion
