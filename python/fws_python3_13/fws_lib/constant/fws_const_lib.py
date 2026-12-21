"""
Summary:
    fws_lib パッケージ全体の定数モジュール。
Description:
    各アプリから横断的に参照されるライブラリ全体のバージョン情報や、
    共通の定数値を一元管理します。
Attachment:
    なし
Version:
    5.4.0.0
"""

#region constants
APP_VERSION: str = "5.4.0.0"
"""str - アプリケーション/ライブラリバージョン"""

LIB_VERSION: str = APP_VERSION
"""str - ライブラリバージョン（APP_VERSIONのエイリアス）"""

ENCODING_TYPE_UTF_8: str = "utf-8"
"""str - デフォルトのファイルエンコーディング"""

DEFAULT_ENCODING: str = ENCODING_TYPE_UTF_8
"""str - デフォルトエンコーディング（ENCODING_TYPE_UTF_8のエイリアス）"""

ERROR_PREFIX: str = "[FWS_LIB_ERROR]"
"""str - 共通エラーメッセージのプレフィックス"""

DIR_NAME_DATA: str = "data"
"""str - アプリケーションデータディレクトリ名"""

DIR_NAME_OUTPUT: str = "output"
"""str - アプリケーション出力ディレクトリ名"""

DIR_NAME_TMP: str = "tmp"
"""str - アプリケーション一時ファイルディレクトリ名"""

DIR_NAME_LOG: str = "log"
"""str - アプリケーションログディレクトリ名"""

DIR_NAME_DB: str = "DB"
"""str - 共通データベースディレクトリ名"""

FILE_NAME_SESSION: str = "session.json"
"""str - セッション設定ファイル名"""

DB_NAME_MASTER_COMMON: str = "fws_master_common"
"""str - 共通マスタデータベース名兼ATTACHスキーマエイリアス名"""

FILE_NAME_MASTER_COMMON_DB: str = f"{DB_NAME_MASTER_COMMON}.db"
"""str - 共通マスタデータベースファイル名"""
#endregion

