"""
Summary:
    共通マスタデータベース参照ユーティリティモジュール。
Description:
    fws_master_common.db から起動当日の有効期間に該当する共通（T0000）および
    自アプリ（tool_id）のメッセージ・固定値マスタを読み取り専用でロードし、
    共通マスタスキーマ初期化・各アプリ init_db.sql 実行を含む一括初期化API、
    メッセージ解決API、および固定値取得APIを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from datetime import date
from enum import StrEnum
from operator import itemgetter
from pathlib import Path
import re
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite
from fws_lib.general import fws_string
#endregion


#region constants
COMMON_TOOL_ID: str = "T0000"
"""str - 全アプリ共通マスタ用のツールID"""

_PATH_INIT_SCHEMA_SQL: Path = (
    Path(__file__).resolve().parent / "sql" / "init_master_common.sql"
)
"""Path - 共通マスタDBスキーマ初期化SQLファイルパス"""

_PLACEHOLDER_PATTERN: re.Pattern[str] = re.compile(r"\{(\d+)\}")
"""re.Pattern[str] - メッセージ内の数値プレースホルダー（{0}, {1} 等）検出パターン"""


class FwsMasterValueTypeEnum(StrEnum):
    """
    Summary:
        固定値マスタ（master_code_value）の型種別を表す列挙型。
    Description:
        ロード時の型変換ルールとしてサポートする str / int / float / bool を定義します。
    Example:
        value_type = FwsMasterValueTypeEnum.INT
        # -> 'int'
    """

    STR = "str"
    """str - 文字列型（unescape_newlines 適用）"""
    INT = "int"
    """str - 整数型"""
    FLOAT = "float"
    """str - 浮動小数点数型"""
    BOOL = "bool"
    """str - 真偽値型"""
#endregion


#region private variables
_MESSAGES_DATA: dict[str, str] = {}
"""dict[str, str] - メッセージ定義キャッシュ辞書（message_id -> message_text）"""

_CODE_VALUES_BY_ID: dict[tuple[str, str], Any] = {}
"""dict[tuple[str, str], Any] - 固定値個別キャッシュ辞書（(code_group_id, code_id) -> 変換済み値）"""

_CODE_VALUE_GROUPS: dict[str, dict[Any, str]] = {}
"""dict[str, dict[Any, str]] - 固定値グループキャッシュ辞書（code_group_id -> {変換済み値: 表示名}）"""
#endregion


#region public functions
def setup_and_initialize(
    master_common_db_path: Path,
    init_db_sql_path: Path,
    tool_id: str,
    app_db_path: Path | None = None,
    attach_db_paths: dict[str, str | Path] | None = None,
) -> None:
    """
    Summary:
        共通マスタDBのスキーマ作成、各アプリDB初期化SQLの実行、およびキャッシュ読込を一括実行します。
    Description:
        ① 共通マスタDBの親ディレクトリを作成し、init_master_common.sql を実行して3テーブルを構築します。
        ② app_db_path（未指定時は ":memory:"）に接続し、fws_master_common および任意の追加DBを
           ATTACH した状態で init_db_sql_path を実行します。
        ③ initialize() を呼び出して指定 tool_id の有効レコードを内部キャッシュへロードします。
    Args:
        master_common_db_path: Path - 共通マスタDBファイルのパス。
        init_db_sql_path: Path - 各アプリ共通のDB初期化SQLファイルのパス（fws_master_common.* への INSERT OR IGNORE 想定）。
        tool_id: str - 読み込み対象のアプリケーションツールID（例: "T0005"）。
        app_db_path: Path | None - 自アプリDBファイルのパス。未指定（None）の場合は ":memory:" をメインDBとして使用。
        attach_db_paths: dict[str, str | Path] | None - 追加でATTACHするDBのエイリアス名とパスの辞書。
    Returns:
        None - 戻り値なし。
    Raises:
        FileNotFoundError: スキーマ初期化SQLまたはアプリDB初期化SQLファイルが存在しない場合。
        ValueError: master_code_value の value_type または値の型変換が不正な場合。
    Example:
        fws_common_master.setup_and_initialize(
            Path("db/fws_master_common.db"),
            Path("data/init_db.sql"),
            "T0005",
            app_db_path=Path("db/fws_sample_app.db"),
        )
        # -> None (DB初期化・初期データ投入・キャッシュ読込を一括実行)
    """
    # ① 共通マスタDB未存在時は自動作成＋3テーブル構築、既存時は冪等保持
    fws_file.create_dir(master_common_db_path.parent)
    init_schema_sql: str = fws_file.read_text_all(_PATH_INIT_SCHEMA_SQL)
    with fws_sqlite.FwsSqlite(master_common_db_path) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_schema_sql)

    # ② 自アプリDB（未指定時は :memory:）へ fws_master_common 等を ATTACH して init_db.sql を実行
    main_db_path: str | Path = app_db_path if app_db_path is not None else ":memory:"
    merged_attach_db_paths: dict[str, str | Path] = (
        dict(attach_db_paths) if attach_db_paths is not None else {}
    )
    merged_attach_db_paths[fws_const_lib.DB_NAME_MASTER_COMMON] = master_common_db_path
    init_db_sql: str = fws_file.read_text_all(init_db_sql_path)
    with fws_sqlite.FwsSqlite(main_db_path, merged_attach_db_paths) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_db_sql)

    # ③ 指定 tool_id の有効レコードを内部キャッシュへロード
    initialize(master_common_db_path, tool_id)


def initialize(master_common_db_path: Path, tool_id: str) -> None:
    """
    Summary:
        共通マスタDBから有効世代のメッセージおよび固定値を読み込みます。
    Description:
        起動当日の日付（YYYY-MM-DD）で有効な共通（T0000）および指定 tool_id のレコードを
        SELECT文のみで取得し、重複世代優先解決・アプリ側マージ上書き・型変換・改行展開を行った上で
        内部キャッシュ辞書を原子的に一括更新します。
    Args:
        master_common_db_path: Path - 共通マスタDBファイルのパス。
        tool_id: str - 読み込み対象のアプリケーションツールID（例: "T0001"）。
    Returns:
        None - 戻り値なし。
    Raises:
        FileNotFoundError: 共通マスタDBファイルが存在しない場合。
        ValueError: master_code_value の value_type または値の型変換が不正な場合。
    Example:
        fws_common_master.initialize(Path("fws_master_common.db"), "T0001")
        # -> None (共通マスタキャッシュを初期化)
    """
    if not fws_file.is_file(master_common_db_path):
        raise FileNotFoundError(f"共通マスタDBが見つかりません: {master_common_db_path}")

    today_str: str = date.today().isoformat()
    # 共通(T0000)をベースに読み、自アプリ(tool_id)側で後勝ち上書きする順序を構築
    target_tool_ids: list[str] = [COMMON_TOOL_ID]
    if tool_id != COMMON_TOOL_ID:
        target_tool_ids.append(tool_id)

    messages_data: dict[str, str] = {}
    merged_code_rows: dict[tuple[str, str], Any] = {}

    with fws_sqlite.FwsSqlite(master_common_db_path) as fws_sqlite_obj:
        for target_tool_id in target_tool_ids:
            message_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT message_id, message_text "
                "FROM master_messages "
                "WHERE tool_id = ? AND start_date <= ? AND ? <= end_date "
                "ORDER BY start_date DESC;",
                (target_tool_id, today_str, today_str),
            )
            # start_date DESC で取得した先頭1件（最新開始日）のみ採用して同一ツール内の重複世代を解決
            tool_messages: dict[str, str] = {}
            for row in message_rows:
                message_id: str = row["message_id"]
                if message_id not in tool_messages:
                    tool_messages[message_id] = fws_string.unescape_newlines(
                        row["message_text"]
                    )
            # T0000 の結果へ自アプリ tool_id を message_id 単位で上書き
            messages_data.update(tool_messages)

            code_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                "SELECT code_group_id, code_id, display_order, value_type, "
                "value_text, value_display_text "
                "FROM master_code_value "
                "WHERE tool_id = ? AND start_date <= ? AND ? <= end_date "
                "ORDER BY start_date DESC;",
                (target_tool_id, today_str, today_str),
            )
            # start_date DESC で取得した先頭1件のみ採用して同一ツール内の重複世代を解決
            tool_code_rows: dict[tuple[str, str], Any] = {}
            for row in code_rows:
                code_key: tuple[str, str] = (row["code_group_id"], row["code_id"])
                if code_key not in tool_code_rows:
                    tool_code_rows[code_key] = row
            # T0000 の結果へ (code_group_id, code_id) 単位でマージ上書き（同 code_id のみ置換、異 code_id は合算）
            merged_code_rows.update(tool_code_rows)

    code_values_by_id: dict[tuple[str, str], Any] = {}
    grouped_entries: dict[str, list[tuple[int, str, Any, str]]] = {}
    for (code_group_id, code_id), row in merged_code_rows.items():
        converted_value: Any = _convert_code_value(
            row["value_type"],
            row["value_text"],
            code_group_id,
            code_id,
        )
        code_values_by_id[(code_group_id, code_id)] = converted_value

        raw_display_text: str = row["value_display_text"]
        if raw_display_text:
            display_text: str = fws_string.unescape_newlines(raw_display_text)
        else:
            display_text = str(converted_value)

        grouped_entries.setdefault(code_group_id, []).append(
            (int(row["display_order"]), code_id, converted_value, display_text)
        )

    code_value_groups: dict[str, dict[Any, str]] = {}
    for code_group_id, entries in grouped_entries.items():
        # コンボボックス等での表示順を保証するため (display_order, code_id) 昇順で整列する
        entries.sort(key=itemgetter(0, 1))
        code_value_groups[code_group_id] = {
            converted_value: display_text
            for _, _, converted_value, display_text in entries
        }

    # 全テーブルのロードと型変換がすべて成功した後にキャッシュを原子的に一括差し替え（途中失敗時の不整合を防止）
    _MESSAGES_DATA.clear()
    _MESSAGES_DATA.update(messages_data)
    _CODE_VALUES_BY_ID.clear()
    _CODE_VALUES_BY_ID.update(code_values_by_id)
    _CODE_VALUE_GROUPS.clear()
    _CODE_VALUE_GROUPS.update(code_value_groups)


def get_message(message_id: str, params: list[Any] | tuple[Any, ...] | None = None) -> str:
    """
    Summary:
        メッセージIDおよび置換パラメータから表示用メッセージ文字列を取得します。
    Description:
        内部キャッシュからメッセージテンプレートを取得し、params が指定されている場合は
        各パラメータについても内部キャッシュから埋め込み語句を解決した上で、
        逐次置換によるパラメータ内プレースホルダーの二重置換を防ぐ1パス置換を行います。
        未登録のメッセージIDが指定された場合は message_id をそのまま返却します。
    Args:
        message_id: str - 取得対象のメッセージID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換パラメータ列。
    Returns:
        str - 解決済みのメッセージ文字列。
    Example:
        msg = fws_common_master.get_message("I003", ["設定", "app.json"])
        # -> "設定 [app.json] を保存しました。"
    """
    # 未登録IDはID文字列のままフォールバックし、置換パラメータ自体もマスタ語句IDとして解決する
    message_text: str = _MESSAGES_DATA.get(message_id, message_id)
    if params:
        resolved_params: list[str] = [
            _MESSAGES_DATA.get(str(param), str(param)) for param in params
        ]

        def _replace_placeholder(match: re.Match[str]) -> str:
            idx: int = int(match.group(1))
            if 0 <= idx < len(resolved_params):
                return resolved_params[idx]
            return match.group(0)

        # 逐次 replace によるパラメータ内プレースホルダーの二重置換を防ぐため1パスで置換する
        message_text = _PLACEHOLDER_PATTERN.sub(_replace_placeholder, message_text)
    return message_text


def get_code_value(code_group_id: str, code_id: str = "") -> Any:
    """
    Summary:
        固定値マスタから個別値またはグループ辞書を取得します。
    Description:
        code_id が指定された場合は変換済みの単一値を返却します。
        code_id が空文字の場合は対象グループの (display_order, code_id) 昇順を保持した
        {変換済み値: 表示名} 辞書のコピーを返却します。未登録時は KeyError を送出します。
    Args:
        code_group_id: str - 取得対象のコードグループID。
        code_id: str - 個別取得時のコードID。空文字の場合はグループ全体を取得。
    Returns:
        Any - 個別取得時は変換済み値、グループ取得時は dict[Any, str]。
    Raises:
        KeyError: 指定された code_group_id または (code_group_id, code_id) が未登録の場合。
    Example:
        font_size = fws_common_master.get_code_value("APP_SETTINGS", "FONT_SIZE")
        # -> 12
        fmt_map = fws_common_master.get_code_value("EXPORT_FORMAT")
        # -> {'csv': 'CSV形式', 'json': 'JSON形式'}
    """
    if code_id:
        return _CODE_VALUES_BY_ID[(code_group_id, code_id)]
    # 呼び出し側の変更による内部キャッシュ破壊を防ぐため浅いコピーを返却
    return dict(_CODE_VALUE_GROUPS[code_group_id])
#endregion


#region private functions
def _convert_code_value(
    value_type: str,
    value_text: str,
    code_group_id: str,
    code_id: str,
) -> Any:
    """
    Summary:
        value_type の指定に従って固定値文字列をPython型へ変換します。
    Description:
        str は unescape_newlines() を適用し、int / float / bool はそれぞれの型へ変換します。
        bool は前後空白除去・小文字化の上で "true"/"1" を True、"false"/"0" を False とします。
    Args:
        value_type: str - 型種別文字列（str / int / float / bool）。
        value_text: str - DBに格納されている生の値文字列。
        code_group_id: str - エラーメッセージ出力用のコードグループID。
        code_id: str - エラーメッセージ出力用のコードID。
    Returns:
        Any - 指定された型へ変換済みの値。
    Raises:
        ValueError: 未知の value_type が指定された場合、または値変換に失敗した場合。
    """
    if value_type == FwsMasterValueTypeEnum.STR:
        return fws_string.unescape_newlines(value_text)
    if value_type == FwsMasterValueTypeEnum.INT:
        return int(value_text)
    if value_type == FwsMasterValueTypeEnum.FLOAT:
        return float(value_text)
    if value_type == FwsMasterValueTypeEnum.BOOL:
        # 前後空白・大文字小文字の表記揺れを吸収した上で明示的な真偽値のみ許可する
        normalized_text: str = value_text.strip().lower()
        if normalized_text in ("true", "1"):
            return True
        if normalized_text in ("false", "0"):
            return False
        raise ValueError(
            f"bool値に変換できません: ({code_group_id}, {code_id})={value_text}"
        )
    raise ValueError(
        f"未知のvalue_typeです: ({code_group_id}, {code_id})={value_type}"
    )
#endregion
