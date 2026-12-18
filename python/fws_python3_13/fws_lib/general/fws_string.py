"""
Summary:
    fws_lib 共通の文字列・データ操作モジュール。
Description:
    文字列の検証、日付・タイムスタンプ文字列の生成などの汎用処理を提供します。
Attachment:
    なし
Version:
    2.3.0.1
"""
from datetime import datetime
from typing import Literal, Optional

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

def is_empty_or_whitespace(text: Optional[str]) -> bool:
    """
    Summary:
        文字列が空、または空白文字のみで構成されているかを判定します。
    Description:
        入力が None の場合、または strip() の結果が空文字列の場合に True を返します。
    Args:
        text: Optional[str] - 判定対象の文字列。
    Returns:
        bool - 空または空白のみの場合は True、それ以外は False。
    """
    if text is None:
        return True
    return text.strip() == ""

def get_datetime_to_format_string(datetime_format_type:DateTimeFormatType,target_datetime:datetime = datetime.now()):
    """
    Summary:
        現在時刻を指定されたフォーマットの文字列として返します。
    Description:
        デフォルトでは '%Y-%m-%d %H:%M:%S' 形式で返します。
    Args:
        datetime_format_type: DateTimeFormatType - 日時フォーマットタイプ。
        target_datetime: datetime - 変換対象の日時。
    Returns:
        str - フォーマットされたタイムスタンプ文字列。
    """
    return target_datetime.strftime(datetime_format_type)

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