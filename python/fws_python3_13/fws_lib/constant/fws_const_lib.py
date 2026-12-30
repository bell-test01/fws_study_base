"""
Summary:
    fws_lib パッケージ全体の定数モジュール。
Description:
    各アプリから横断的に参照されるライブラリ全体のバージョン情報や、
    共通の定数値を一元管理します。
Attachment:
    なし
Version:
    1.0.1.0
"""

#region imports
from typing import Final
#endregion

#region constants
APP_VERSION: str = "1.0.1.0"
"""str - アプリケーション/ライブラリバージョン"""

ENCODING_TYPE_UTF_8: Final = "utf-8"
"""str - デフォルトのファイルエンコーディング"""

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

DIR_NAME_DB: str = "db"
"""str - 共通データベースディレクトリ名"""

FILE_NAME_SESSION: str = "session.json"
"""str - セッション設定ファイル名"""

DB_NAME_MASTER_COMMON: str = "fws_master_common"
"""str - 共通マスタデータベース名兼ATTACHスキーマエイリアス名"""

FILE_NAME_MASTER_COMMON_DB: str = f"{DB_NAME_MASTER_COMMON}.db"
"""str - 共通マスタデータベースファイル名"""

FILE_NAME_INIT_DB_SQL: str = "init_db.sql"
"""str - 各アプリ共通のDB初期化SQLファイル名"""
#endregion

