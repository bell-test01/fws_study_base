"""
Summary:
    共通マスタデータベース参照ユーティリティモジュール。
Description:
    fws_mst_common.db からメッセージおよび汎用設定値を読み取り専用でロードし、
    メッセージ解決APIおよび型別設定値取得APIを提供します。
Attachment:
    なし
Version:
    2.3.0.1
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite
#endregion


#region constants
# ------------------------------------------------------------------------------
# 情報メッセージ ID
# ------------------------------------------------------------------------------
MSG_INFO_READY: str = "I001"
"""str - 待機中"""
MSG_INFO_LAUNCHED: str = "I002"
"""str - {0}を起動しました。"""
MSG_INFO_ACTION_TARGET_DONE: str = "I003"
"""str - {0} [{1}] を{2}しました。"""
MSG_INFO_SWITCHED: str = "I007"
"""str - {0}を [{1}] に切り替えました。"""
MSG_INFO_UPDATED: str = "I009"
"""str - {0}を更新しました。"""
MSG_INFO_TARGET_LOADED: str = "I010"
"""str - {0} [{1}] を読み込みました。"""
MSG_INFO_COPIED_TEXT: str = "I107"
"""str - [{0}] をクリップボードにコピーしました。"""
MSG_INFO_COPIED_ROWS: str = "I108"
"""str - {0} 行をクリップボードにコピーしました。"""
MSG_INFO_COPIED_ROWS_WITH_HEADER: str = "I109"
"""str - ヘッダー付きで {0} 行をクリップボードにコピーしました。"""

# ------------------------------------------------------------------------------
# 警告メッセージ ID
# ------------------------------------------------------------------------------
MSG_WARN_REQUIRED: str = "W001"
"""str - {0}は必須入力です。"""
MSG_WARN_TARGET_NOT_EXISTS: str = "W006"
"""str - {0} [{1}] は存在しません。"""

# ------------------------------------------------------------------------------
# エラーメッセージ ID
# ------------------------------------------------------------------------------
MSG_ERR_INVALID_FONT_SIZE: str = "E003"
"""str - フォントサイズには {0}〜{1} の正の整数値を入力してください。"""
MSG_ERR_FILE_NOT_FOUND: str = "E105"
"""str - 対象ファイルが見つかりません: {0}"""
MSG_ERR_OPERATION_FAILED: str = "E107"
"""str - {0}に失敗しました: {1}"""

# ------------------------------------------------------------------------------
# 埋め込み語句 ID
# ------------------------------------------------------------------------------
MSG_PARAM_SAVE: str = "P004"
"""str - 保存"""
MSG_PARAM_UPDATE: str = "P005"
"""str - 更新"""
MSG_PARAM_DELETE: str = "P006"
"""str - 削除"""
MSG_PARAM_CONFIRM_DELETE_TITLE: str = "P009"
"""str - 削除確認"""
MSG_PARAM_COLOR_MODE: str = "P011"
"""str - カラーモード"""
MSG_PARAM_DARK_MODE: str = "P012"
"""str - ダークモード"""
MSG_PARAM_LIGHT_MODE: str = "P013"
"""str - ライトモード"""
MSG_PARAM_DONE: str = "P106"
"""str - 完了（ダイアログタイトル）"""
MSG_PARAM_WARNING: str = "P107"
"""str - 警告（ダイアログタイトル）"""
MSG_PARAM_ERROR: str = "P108"
"""str - エラー（ダイアログタイトル）"""

# ------------------------------------------------------------------------------
# 汎用設定値キー
# ------------------------------------------------------------------------------
KEY_APP_FONT_NAME: str = "APP_FONT_NAME"
"""str - アプリケーション標準フォント名キー"""
KEY_DEFAULT_APP_FONT_SIZE: str = "DEFAULT_APP_FONT_SIZE"
"""str - アプリケーション標準フォントサイズ（デフォルト値）キー"""
KEY_MIN_APP_FONT_SIZE: str = "MIN_APP_FONT_SIZE"
"""str - アプリケーション標準フォントサイズ（最小値）キー"""
KEY_MAX_APP_FONT_SIZE: str = "MAX_APP_FONT_SIZE"
"""str - アプリケーション標準フォントサイズ（最大値）キー"""
#endregion


#region private variables
_MESSAGES_DATA: dict[str, str] = {}
"""dict[str, str] - メッセージ定義キャッシュ辞書"""
_COMMON_VALUES_DATA: dict[str, str] = {}
"""dict[str, str] - 汎用設定値キャッシュ辞書"""
#endregion


#region public functions
def initialize(mst_common_db_path: Path) -> None:
    """
    Summary:
        共通マスタDBからメッセージおよび汎用設定値を読み込みます。
    Description:
        SELECT文のみを実行して mst_messages および mst_common_values の全件を取得し、
        内部キャッシュ辞書を更新します。対象DBファイルが存在しない場合は FileNotFoundError を送出します。
    Args:
        mst_common_db_path: Path - 共通マスタDBファイルのパス。
    Returns:
        None - 戻り値なし。
    """
    if not fws_file.is_file(mst_common_db_path):
        raise FileNotFoundError(f"共通マスタDBが見つかりません: {mst_common_db_path}")

    with fws_sqlite.FwsSqlite(mst_common_db_path) as fws_sqlite_obj:
        message_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
            "SELECT message_id, message_text FROM mst_messages;"
        )
        common_value_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
            "SELECT value_key, value_text FROM mst_common_values;"
        )

    messages_data: dict[str, str] = {
        row["message_id"]: row["message_text"] for row in message_rows
    }
    common_values_data: dict[str, str] = {
        row["value_key"]: row["value_text"] for row in common_value_rows
    }

    # DB取得完了後にキャッシュを一括更新（途中失敗時のキャッシュ不整合・空状態化を防止）
    _MESSAGES_DATA.clear()
    _MESSAGES_DATA.update(messages_data)
    _COMMON_VALUES_DATA.clear()
    _COMMON_VALUES_DATA.update(common_values_data)


def get_message(message_id: str, params: list[Any] | tuple[Any, ...] | None = None) -> str:
    """
    Summary:
        メッセージIDおよび置換パラメータから表示用メッセージ文字列を取得します。
    Description:
        内部キャッシュからメッセージテンプレートを取得し、params が指定されている場合は
        各パラメータについても内部キャッシュから埋め込み語句を解決した上でプレースホルダーを置換します。
    Args:
        message_id: str - 取得対象のメッセージID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換パラメータ列。
    Returns:
        str - 解決済みのメッセージ文字列。
    """
    # 未登録IDはID文字列のままフォールバックし、置換パラメータ自体もマスタ語句IDとして解決する
    message_text: str = _MESSAGES_DATA.get(message_id, message_id)
    if params:
        for idx, param in enumerate(params):
            resolved_param: str = _MESSAGES_DATA.get(str(param), str(param))
            message_text = message_text.replace(f"{{{idx}}}", resolved_param)
    return message_text


def get_str(value_key: str) -> str:
    """
    Summary:
        汎用設定値を文字列として取得します。
    Description:
        指定されたキーに対応する設定値をそのまま返却します。未登録時は KeyError を送出します。
    Args:
        value_key: str - 設定値キー。
    Returns:
        str - 設定値（文字列）。
    """
    return _COMMON_VALUES_DATA[value_key]


def get_int(value_key: str) -> int:
    """
    Summary:
        汎用設定値を整数として取得します。
    Description:
        指定されたキーに対応する設定値を int に変換して返却します。
        未登録時は KeyError、変換不可時は ValueError を送出します。
    Args:
        value_key: str - 設定値キー。
    Returns:
        int - 設定値（整数）。
    """
    return int(_COMMON_VALUES_DATA[value_key])


def get_float(value_key: str) -> float:
    """
    Summary:
        汎用設定値を浮動小数点数として取得します。
    Description:
        指定されたキーに対応する設定値を float に変換して返却します。
        未登録時は KeyError、変換不可時は ValueError を送出します。
    Args:
        value_key: str - 設定値キー。
    Returns:
        float - 設定値（浮動小数点数）。
    """
    return float(_COMMON_VALUES_DATA[value_key])


def get_bool(value_key: str) -> bool:
    """
    Summary:
        汎用設定値を真偽値として取得します。
    Description:
        指定されたキーに対応する設定値を小文字化・前後空白除去した上で真偽値に変換します。
        "true" / "1" は True、"false" / "0" は False とし、それ以外は ValueError を送出します。
    Args:
        value_key: str - 設定値キー。
    Returns:
        bool - 設定値（真偽値）。
    """
    # 前後空白・大文字小文字の表記揺れを吸収した上で明示的な真偽値のみ許可する
    raw_value: str = _COMMON_VALUES_DATA[value_key].strip().lower()
    if raw_value in ("true", "1"):
        return True
    if raw_value in ("false", "0"):
        return False
    raise ValueError(f"bool値に変換できません: {value_key}={_COMMON_VALUES_DATA[value_key]}")
#endregion
