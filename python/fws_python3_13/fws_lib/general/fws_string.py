"""
Summary:
    fws_lib 共通の文字列・データ操作モジュール。
Description:
    文字列の検証、日付・タイムスタンプ文字列の生成などの汎用処理を提供します。
Attachment:
    なし
Version:
    2.7.0.0
"""
#region imports
from datetime import datetime
from typing import Literal
#endregion


#region Type
DateTimeFormatType = Literal[
    # --- 日付＋時刻 ---
    "%Y-%m-%d %H:%M:%S",      # 例: 2026-10-26 02:15:30 (標準・DB・ログ用)
    "%Y/%m/%d %H:%M:%S",      # 例: 2026/10/26 02:15:30 (日本で一般的な表示形式)
    "%Y-%m-%dT%H:%M:%S",      # 例: 2026-10-26T02:15:30 (ISO 8601形式)
    "%Y-%m-%d %H:%M:%S.%f",   # 例: 2026-10-26 02:15:30.123456 (ミリ秒・詳細ログ用)
    # --- ファイル名・ID用（記号なし） ---
    "%Y%m%d_%H%M%S",          # 例: 20261026_021530 (バックアップ・ログファイル名用)
    "%Y%m%d%H%M%S",           # 例: 20261026021530 (14桁コンパクト形式)
    "%Y%m%d",                 # 例: 20261026 (日付のみコンパクト形式)
    # --- 日付のみ ---
    "%Y-%m-%d",               # 例: 2026-10-26 (ISO標準)
    "%Y/%m/%d",               # 例: 2026/10/26 (本プロジェクトの基準日フォーマット)
    # --- 時刻のみ ---
    "%H:%M:%S",               # 例: 02:15:30
    "%H%M%S",                 # 例: 021530
    # --- 日本語表記（表示・帳票用） ---
    "%Y年%m月%d日",           # 例: 2026年10月26日
    "%Y年%m月%d日 %H時%M分%S秒", # 例: 2026年10月26日 02時15分30秒
]
#endregion


#region Public Functions
def is_empty_or_whitespace(text: str | None) -> bool:
    """
    Summary:
        文字列が空、または空白文字のみで構成されているかを判定します。
    Description:
        入力が None の場合、または strip() の結果が空文字列の場合に True を返します。
    Args:
        text: str | None - 判定対象の文字列。
    Returns:
        bool - 空または空白のみの場合は True、それ以外は False。
    Example:
        is_empty_or_whitespace("   ")
        # -> True
        is_empty_or_whitespace("hello")
        # -> False
    """
    if text is None:
        return True
    return text.strip() == ""


def get_datetime_to_format_string(
    datetime_format_type: DateTimeFormatType,
    target_datetime: datetime | None = None,
) -> str:
    """
    Summary:
        日時を指定されたフォーマットの文字列として返します。
    Description:
        target_datetime が指定された場合はその日時を、省略（None）された場合は
        呼び出し時点の現在時刻（datetime.now()）を指定フォーマットの文字列へ変換します。
    Args:
        datetime_format_type: DateTimeFormatType - 日時フォーマットタイプ。
        target_datetime: datetime | None - 変換対象の日時。省略時は呼び出し時点の現在時刻を使用。
    Returns:
        str - フォーマットされたタイムスタンプ文字列。
    Example:
        get_datetime_to_format_string("%Y-%m-%d %H:%M:%S", datetime(2026, 4, 1, 9, 30, 0))
        # -> '2026-04-01 09:30:00'
        get_datetime_to_format_string("%Y/%m/%d")
        # -> '2026/04/01' (呼び出し時点の現在日付)
    """
    # デフォルト引数に datetime.now() を置くとモジュール読込時点に固定されるため、呼び出し時に解決する
    resolved_dt: datetime = (
        target_datetime if target_datetime is not None else datetime.now()
    )
    return resolved_dt.strftime(datetime_format_type)


def escape_newlines(text: str) -> str:
    r"""
    Summary:
        文字列内のバックスラッシュと改行コードを可逆なエスケープ表現へ変換します。
    Description:
        \r\n および \r を \n へ正規化した上で、\ を \\ に、実改行 \n をリテラル \n（"\\n"）へ変換して返却します。
    Args:
        text: str - 変換対象の文字列。
    Returns:
        str - バックスラッシュおよび改行コードをエスケープした文字列。
    Example:
        escape_newlines("line1\nC:\\dir")
        # -> 'line1\\nC:\\\\dir'
    """
    # Windowsパス等の '\' を保護するため、改行コード正規化後に '\' -> '\\' を先行してエスケープする
    normalized_text: str = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized_text.replace("\\", "\\\\").replace("\n", "\\n")


def unescape_newlines(text: str) -> str:
    r"""
    Summary:
        可逆エスケープされたバックスラッシュとリテラル改行文字列を元の文字列へ復元します。
    Description:
        単一パス走査により \\ を \ に、\n を実改行 "\n" へ復元して返却します。
        その他のバックスラッシュ連続や単独末尾のバックスラッシュ、既に含まれる実改行はそのまま保持します。
    Args:
        text: str - 復元対象のエスケープ済み文字列。
    Returns:
        str - 実改行および元のバックスラッシュへ復元された文字列。
    Example:
        unescape_newlines("line1\\nC:\\\\dir")
        # -> 'line1\nC:\\dir'
    """
    # replace連鎖による誤復元（例: '\\n' の二重解釈）を防ぐため、先読み付き単一パスで復元する
    result_chars: list[str] = []
    index: int = 0
    text_length: int = len(text)
    while index < text_length:
        current_char: str = text[index]
        if current_char == "\\" and index + 1 < text_length:
            next_char: str = text[index + 1]
            if next_char == "\\":
                result_chars.append("\\")
                index += 2
                continue
            if next_char == "n":
                result_chars.append("\n")
                index += 2
                continue
        result_chars.append(current_char)
        index += 1
    return "".join(result_chars)
#endregion
