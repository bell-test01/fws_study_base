"""
Summary:
    fws_common_master 単体動作確認デモモジュール。
Description:
    本番の fws_master_common.db には一切触れず、tempfile.TemporaryDirectory 内に
    init_master_common.sql から構築した一時マスタDBに対して tool_id 切替（T0000 / T0001）、
    get_message、get_code_value（個別・グループ）、コンボボックス連動、KeyError 捕捉、
    および setup_and_initialize による一括初期化を安全に確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite

_SAMPLE_TOOLS: tuple[tuple[str, str, str, str, str, str], ...] = (
    ("T0000", "2020-01-01", "9999-12-31", "COMMON", "全アプリ共通", "全アプリ共通マスタ"),
    ("T0001", "2019-01-01", "2019-12-31", "DEMO_OLD", "旧デモアプリ", "過去期限切れレコード例"),
    ("T0001", "2020-01-01", "9999-12-31", "DEMO_APP", "サンプルアプリ", "デモ用個別アプリ"),
)
"""tuple[tuple[str, str, str, str, str, str], ...] - デモ用ツールマスタサンプルレコード"""

_SAMPLE_MESSAGES: tuple[tuple[str, str, str, str, str, str], ...] = (
    ("T0000", "I001", "2020-01-01", "9999-12-31", "旧世代: 共通待機中", "重複世代（旧）"),
    ("T0000", "I001", "2025-01-01", "9999-12-31", "最新世代: 共通待機中", "重複世代（最新採用）"),
    ("T0000", "I003", "2020-01-01", "9999-12-31", "{0} [{1}] を{2}しました。\\n対象: {3}", "改行・語句置換"),
    ("T0000", "I999", "2020-01-01", "2020-12-31", "期限切れメッセージ", "過去期限切れ除外確認"),
    ("T0000", "P001", "2020-01-01", "9999-12-31", "保存", "共通埋込語句"),
    ("T0000", "P002", "2020-01-01", "9999-12-31", "共通ラベル", "T0001上書き確認対象"),
    ("T0001", "P002", "2020-01-01", "9999-12-31", "T0001専用ラベル", "自アプリ上書き"),
    ("T0001", "I002", "2020-01-01", "9999-12-31", "T0001固有メッセージ\\n2行目表示", "アプリ固有改行メッセージ"),
)
"""tuple[tuple[str, str, str, str, str, str], ...] - デモ用メッセージマスタサンプルレコード"""

_SAMPLE_CODE_VALUES: tuple[tuple[str, str, str, str, str, int, str, str, str, str], ...] = (
    ("T0000", "APP_SETTINGS", "FONT_NAME", "2020-01-01", "9999-12-31", 1, "str", "Meiryo UI", "メイリオUI", "文字列型"),
    ("T0000", "APP_SETTINGS", "FONT_SIZE", "2020-01-01", "9999-12-31", 2, "int", "9", "", "重複世代（旧）"),
    ("T0000", "APP_SETTINGS", "FONT_SIZE", "2025-01-01", "9999-12-31", 2, "int", "10", "", "重複世代（最新・空表示補完）"),
    ("T0000", "APP_SETTINGS", "SCALE_RATIO", "2020-01-01", "9999-12-31", 3, "float", "1.25", "125%", "浮動小数点型"),
    ("T0000", "APP_SETTINGS", "DARK_MODE", "2020-01-01", "9999-12-31", 4, "bool", "true", "有効", "真偽値型"),
    ("T0000", "APP_SETTINGS", "EXPIRED_KEY", "2020-01-01", "2020-12-31", 9, "str", "old", "期限切れ", "過去期限切れ除外確認"),
    ("T0001", "APP_SETTINGS", "FONT_SIZE", "2025-06-01", "9999-12-31", 2, "int", "12", "", "T0001個別上書き（空表示補完）"),
    ("T0000", "EXPORT_FORMAT", "CSV", "2020-01-01", "9999-12-31", 10, "str", "csv", "CSV形式", "共通選択肢"),
    ("T0000", "EXPORT_FORMAT", "JSON", "2020-01-01", "9999-12-31", 20, "str", "json", "JSON形式", "共通選択肢"),
    ("T0000", "EXPORT_FORMAT", "TEXT", "2020-01-01", "9999-12-31", 30, "str", "txt\\nutf8", "", "改行・空表示補完確認"),
    ("T0001", "EXPORT_FORMAT", "JSON", "2020-01-01", "9999-12-31", 5, "str", "json", "JSON形式 (T0001優先)", "同code_id上書き・表示順変更"),
    ("T0001", "EXPORT_FORMAT", "XLSX", "2020-01-01", "9999-12-31", 15, "str", "xlsx", "Excel形式 (T0001追加)", "異code_id合算確認"),
)
"""tuple[tuple[str, str, str, str, str, int, str, str, str, str], ...] - デモ用固定値マスタサンプルレコード"""


def _create_isolated_master_db(db_path: Path) -> None:
    """
    Summary:
        隔離された一時ディレクトリ内に init_master_common.sql を用いてデモ用マスタDBを構築します。
    Description:
        SQLファイルから3テーブルを作成し、T0000 / T0001 上書き・マージ、改行エスケープ、
        重複世代、過去期限切れ、4種の型、表示名空補完を網羅したサンプルレコードを投入します。
    Args:
        db_path: Path - 作成先の一時SQLiteデータベースファイルパス。
    Returns:
        None - 戻り値なし。
    """
    init_sql_path: Path = (
        Path(fws_common_master.__file__).resolve().parent / "sql" / "init_master_common.sql"
    )
    init_sql_text: str = fws_file.read_text_all(init_sql_path)

    with fws_sqlite.FwsSqlite(db_path) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_sql_text)
        with fws_sqlite_obj.transaction():
            fws_sqlite_obj.execute_many(
                "INSERT INTO master_tools "
                "(tool_id, start_date, end_date, tool_code, tool_name, description) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                list(_SAMPLE_TOOLS),
            )
            fws_sqlite_obj.execute_many(
                "INSERT INTO master_messages "
                "(tool_id, message_id, start_date, end_date, message_text, description) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                list(_SAMPLE_MESSAGES),
            )
            fws_sqlite_obj.execute_many(
                "INSERT INTO master_code_value "
                "(tool_id, code_group_id, code_id, start_date, end_date, "
                "display_order, value_type, value_text, value_display_text, description) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                list(_SAMPLE_CODE_VALUES),
            )


def _refresh_format_combobox(cmb_format: ttk.Combobox) -> None:
    """
    Summary:
        EXPORT_FORMAT グループ辞書の内容でコンボボックス選択肢を更新します。
    Description:
        get_code_value("EXPORT_FORMAT") の戻り値から選択肢をセットし、先頭項目を選択状態にします。
    Args:
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
    Returns:
        None - 戻り値なし。
    """
    fmt_map: dict[Any, str] = fws_common_master.get_code_value("EXPORT_FORMAT")
    cmb_format["values"] = list(fmt_map.values())
    if fmt_map:
        cmb_format.current(0)


def _reload_master_tool(
    temp_db_path: Path,
    cmb_tool_id: ttk.Combobox,
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        選択された tool_id で initialize() を再実行し、グループ選択肢を更新します。
    Description:
        T0000 または T0001 でマスタを再ロードし、上書き・マージ結果をコンボボックスと結果ラベルに反映します。
    Args:
        temp_db_path: Path - 隔離一時マスタDBファイルパス。
        cmb_tool_id: ttk.Combobox - tool_id 選択コンボボックス。
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected_tool_id: str = cmb_tool_id.get()
    fws_common_master.initialize(temp_db_path, selected_tool_id)
    _refresh_format_combobox(cmb_format)
    fmt_map: dict[Any, str] = fws_common_master.get_code_value("EXPORT_FORMAT")
    lbl_output.configure(
        text=f"initialize('{selected_tool_id}') 完了: EXPORT_FORMAT={list(fmt_map.items())}"
    )
    log_callback(
        "fws_common_master",
        f"initialize(tool_id='{selected_tool_id}') 実行 / 選択肢数={len(fmt_map)}",
    )


def _show_selected_format(
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        コンボボックス選択値から get_code_value グループ辞書の内部値を逆引きして表示します。
    Description:
        list(fmt_map.keys())[cmb.current()] パターンで選択中項目に対応する内部値を取得・表示します。
    Args:
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fmt_map: dict[Any, str] = fws_common_master.get_code_value("EXPORT_FORMAT")
    selected_idx: int = cmb_format.current()
    selected_val: Any = list(fmt_map.keys())[selected_idx]
    selected_disp: str = cmb_format.get()
    lbl_output.configure(
        text=f"グループ連動取得: 表示名={selected_disp!r} -> 内部値={selected_val!r}"
    )
    log_callback(
        "fws_common_master",
        f"コンボ選択内部値取得: index={selected_idx}, value={selected_val!r}",
    )


def _cmb_tool_id_select(
    temp_db_path: Path,
    cmb_tool_id: ttk.Combobox,
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
    event: tk.Event,
) -> None:
    """
    Summary:
        tool_id コンボボックス選択時のイベント処理を行います。
    Description:
        選択された tool_id でマスタ再読込ヘルパーを呼び出します。
    Args:
        temp_db_path: Path - 隔離一時マスタDBファイルパス。
        cmb_tool_id: ttk.Combobox - tool_id 選択コンボボックス。
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        event: tk.Event - Tkinter ComboboxSelected イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    UserAction:
        tool_id コンボボックス変更 - 選択した tool_id でマスタが再読込される。
    """
    _reload_master_tool(temp_db_path, cmb_tool_id, cmb_format, lbl_output, log_callback)


def _btn_reload_click(
    temp_db_path: Path,
    cmb_tool_id: ttk.Combobox,
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        initialize 再読込ボタン押下時のイベント処理を行います。
    Description:
        選択中の tool_id でマスタ再読込ヘルパーを呼び出します。
    Args:
        temp_db_path: Path - 隔離一時マスタDBファイルパス。
        cmb_tool_id: ttk.Combobox - tool_id 選択コンボボックス。
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        initialize 再読込ボタンクリック - 現在の tool_id でマスタが再読込される。
    """
    _reload_master_tool(temp_db_path, cmb_tool_id, cmb_format, lbl_output, log_callback)


def _btn_msg_click(
    ent_msg_id: ttk.Entry,
    ent_param: ttk.Entry,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        メッセージ解決ボタン押下時のイベント処理を行います。
    Description:
        入力されたメッセージIDとカンマ区切りパラメータから get_message() を実行し、結果を表示します。
    Args:
        ent_msg_id: ttk.Entry - メッセージID入力欄。
        ent_param: ttk.Entry - 置換パラメータ入力欄。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        メッセージ解決ボタンクリック - 改行展開・語句置換済みのメッセージが表示される。
    """
    message_id: str = ent_msg_id.get().strip()
    raw_params: str = ent_param.get().strip()
    params: list[str] = [part.strip() for part in raw_params.split(",") if part.strip()]
    resolved: str = fws_common_master.get_message(message_id, params=params)
    lbl_output.configure(text=f"解決メッセージ:\n{resolved}")
    log_callback("fws_common_master", f"get_message('{message_id}') -> {resolved!r}")


def _btn_msg_no_double_click(
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        二重置換防止確認ボタン押下時のイベント処理を行います。
    Description:
        パラメータ値に別プレースホルダー（{1}）を含む引数リストを I003 へ渡し、
        1パス置換によって二重置換が発生しない結果をラベルとログへ表示します。
    Args:
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        二重置換防止確認ボタンクリック - {1}_backup.txt が二重置換されずに表示される。
    """
    params: list[str] = ["{1}_backup.txt", "output", "P001", "P002"]
    resolved: str = fws_common_master.get_message("I003", params=params)
    lbl_output.configure(text=f"二重置換防止確認 (I003):\n{resolved}")
    log_callback(
        "fws_common_master",
        f"二重置換防止確認 get_message('I003', {params}) -> {resolved!r}",
    )


def _btn_code_single_click(
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        個別値取得ボタン押下時のイベント処理を行います。
    Description:
        APP_SETTINGS の各型（str/int/float/bool）を get_code_value() で取得し、値と型名を表示します。
    Args:
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        個別値取得ボタンクリック - str/int/float/bool 型の変換結果と型名が表示される。
    """
    font_name: str = fws_common_master.get_code_value("APP_SETTINGS", "FONT_NAME")
    font_size: int = fws_common_master.get_code_value("APP_SETTINGS", "FONT_SIZE")
    scale_ratio: float = fws_common_master.get_code_value("APP_SETTINGS", "SCALE_RATIO")
    is_dark: bool = fws_common_master.get_code_value("APP_SETTINGS", "DARK_MODE")
    summary: str = (
        f"FONT_NAME={font_name!r} ({type(font_name).__name__}), "
        f"FONT_SIZE={font_size!r} ({type(font_size).__name__}), "
        f"SCALE_RATIO={scale_ratio!r} ({type(scale_ratio).__name__}), "
        f"DARK_MODE={is_dark!r} ({type(is_dark).__name__})"
    )
    lbl_output.configure(text=f"個別取得結果 (APP_SETTINGS):\n{summary}")
    log_callback("fws_common_master", f"個別取得完了: {summary}")


def _cmb_format_select(
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
    event: tk.Event,
) -> None:
    """
    Summary:
        グループ連動コンボボックス選択時のイベント処理を行います。
    Description:
        選択項目の内部値を逆引きして表示する共通ヘルパーを呼び出します。
    Args:
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        event: tk.Event - Tkinter ComboboxSelected イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    UserAction:
        出力形式コンボボックス選択 - 選択した表示名に対応する内部値が表示される。
    """
    _show_selected_format(cmb_format, lbl_output, log_callback)


def _btn_code_group_click(
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        コンボ内部値取得ボタン押下時のイベント処理を行います。
    Description:
        選択中項目の内部値を逆引きして表示する共通ヘルパーを呼び出します。
    Args:
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        コンボ内部値取得ボタンクリック - 選択中の出力形式に対応する内部値が表示される。
    """
    _show_selected_format(cmb_format, lbl_output, log_callback)


def _btn_restore_fmt_click(
    cmb_format: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        保存値復元ボタン押下時のイベント処理を行います。
    Description:
        保存済み内部値（'json'）に対し val in fmt_map 判定と cmb.set(fmt_map[saved_val]) を実演します。
    Args:
        cmb_format: ttk.Combobox - 出力形式選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        保存値 'json' 復元ボタンクリック - コンボボックスが 'json' に対応する表示名へ復元される。
    """
    fmt_map: dict[Any, str] = fws_common_master.get_code_value("EXPORT_FORMAT")
    saved_val: str = "json"
    if saved_val in fmt_map:
        cmb_format.set(fmt_map[saved_val])
    lbl_output.configure(
        text=f"保存値復元確認: saved_val={saved_val!r} -> 表示={cmb_format.get()!r}"
    )
    log_callback(
        "fws_common_master",
        f"cmb.set(fmt_map[{saved_val!r}]) -> {cmb_format.get()!r}",
    )


def _btn_key_error_click(
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        未登録キー KeyError 確認ボタン押下時のイベント処理を行います。
    Description:
        期限切れ個別キーおよび未登録グループに対する KeyError 送出を捕捉し、結果ラベルとログへ記録します。
    Args:
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        未登録キー KeyError 確認ボタンクリック - 例外が安全に捕捉され結果が表示される。
    """
    captured_messages: list[str] = []
    try:
        fws_common_master.get_code_value("APP_SETTINGS", "EXPIRED_KEY")
    except KeyError as exc:
        captured_messages.append(f"期限切れ個別取得 KeyError: {exc}")

    try:
        fws_common_master.get_code_value("UNKNOWN_GROUP")
    except KeyError as exc:
        captured_messages.append(f"未登録グループ取得 KeyError: {exc}")

    result_text: str = "\n".join(captured_messages)
    lbl_output.configure(text=f"例外捕捉確認:\n{result_text}")
    log_callback("fws_common_master", f"KeyError捕捉確認完了: {captured_messages}")


def _btn_setup_init_click(
    temp_db_path: Path,
    cmb_tool_id: ttk.Combobox,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一括初期化確認ボタン押下時のイベント処理を行います。
    Description:
        本番DBには一切触れず、一時ディレクトリ内に別DBと初期データSQLを作成して
        fws_common_master.setup_and_initialize() を実行し、取得結果をラベルとログへ出力します。
        実行後は必ず元の隔離一時DB・選択中 tool_id へキャッシュを復元します。
    Args:
        temp_db_path: Path - 復元元の隔離一時マスタDBファイルパス。
        cmb_tool_id: ttk.Combobox - 復元対象の tool_id 選択コンボボックス。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    UserAction:
        一括初期化確認ボタンクリック - 一時DBで setup_and_initialize() を検証し、元のキャッシュへ復帰する。
    """
    setup_sql: str = (
        "CREATE TABLE IF NOT EXISTS demo_app_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL);\n"
        "INSERT OR IGNORE INTO fws_master_common.master_tools "
        "(tool_id, start_date, end_date, tool_code, tool_name, description) VALUES "
        "('T0000', '2026-01-01', '9999-12-31', 'fws_common', '全アプリ共通', '共通'), "
        "('T9999', '2026-01-01', '9999-12-31', 'demo_setup', 'デモ一括初期化', '一時確認用');\n"
        "INSERT OR IGNORE INTO fws_master_common.master_code_value "
        "(tool_id, code_group_id, code_id, start_date, end_date, display_order, "
        "value_type, value_text, value_display_text, description) VALUES "
        "('T9999', 'GC9001', 'C9001', '2026-01-01', '9999-12-31', 1, "
        "'int', '42', 'テスト数値', 'setup_and_initialize確認用');\n"
    )
    try:
        with tempfile.TemporaryDirectory(
            prefix="fws_common_master_setup_demo_"
        ) as setup_tmp_dir:
            setup_dir_path: Path = Path(setup_tmp_dir)
            setup_db_path: Path = setup_dir_path / "fws_master_common_setup.db"
            app_db_path: Path = setup_dir_path / "demo_app.db"
            init_db_sql_path: Path = setup_dir_path / "init_db.sql"
            fws_file.write_text_all(init_db_sql_path, setup_sql)
            fws_common_master.setup_and_initialize(
                setup_db_path,
                init_db_sql_path,
                "T9999",
                app_db_path=app_db_path,
            )
            loaded_val: int = fws_common_master.get_code_value("GC9001", "C9001")
            with fws_sqlite.FwsSqlite(app_db_path) as fws_sqlite_obj:
                table_name: str | None = fws_sqlite_obj.execute_scalar(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='demo_app_items';"
                )
    finally:
        # デモ他ボタン操作が破綻しないよう、元の隔離一時DBと選択中 tool_id へ必ずキャッシュを復元
        fws_common_master.initialize(temp_db_path, cmb_tool_id.get())

    lbl_output.configure(
        text=(
            f"setup_and_initialize 確認完了: "
            f"GC9001/C9001={loaded_val!r} ({type(loaded_val).__name__}), "
            f"app_table={table_name!r} / 元キャッシュ復元済み"
        )
    )
    log_callback(
        "fws_common_master",
        f"setup_and_initialize 確認完了: value={loaded_val!r}, "
        f"app_table={table_name!r}, restored_tool_id='{cmb_tool_id.get()}'",
    )


def _frm_root_destroy(
    frm_root: ttk.Frame,
    sandbox_state: dict[str, Any],
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時に一時ディレクトリを確実にクリーンアップします。
    Description:
        ルートコンテナ破棄時に保持している TemporaryDirectory を解放・削除します。
    Args:
        frm_root: ttk.Frame - デモルートコンテナフレーム。
        sandbox_state: dict[str, Any] - 一時ディレクトリ参照保持辞書。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is frm_root:
        temp_dir_obj: tempfile.TemporaryDirectory[str] | None = sandbox_state.get(
            "temp_dir"
        )
        if temp_dir_obj is not None:
            temp_dir_obj.cleanup()
            sandbox_state["temp_dir"] = None


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_common_master の隔離一時DB動作確認ステージを構築します。
    Description:
        一時ディレクトリ上に init_master_common.sql からテスト用マスタDBを構築し、
        tool_id 切替・メッセージ解決・固定値個別/グループ取得・コンボ連動・KeyError 捕捉を
        対話的に確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        fws_common_master_demo.build_demo(parent_frame, log_func)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)

    temp_dir_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
        prefix="fws_common_master_demo_"
    )
    temp_db_path: Path = Path(temp_dir_obj.name) / "fws_master_common_temp.db"
    sandbox_state: dict[str, Any] = {"temp_dir": temp_dir_obj}
    frm_root.bind(
        "<Destroy>",
        partial(_frm_root_destroy, frm_root, sandbox_state),
        add="+",
    )

    _create_isolated_master_db(temp_db_path)
    fws_common_master.initialize(temp_db_path, "T0001")

    lbl_db: ttk.Label = ttk.Label(
        frm_root,
        text=f"隔離一時DB使用中（本番DB未使用）: {temp_db_path}",
    )
    lbl_db.grid(row=0, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_tool: ttk.Label = ttk.Label(frm_root, text="対象 tool_id:")
    lbl_tool.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    frm_tool: ttk.Frame = ttk.Frame(frm_root)
    frm_tool.grid(row=1, column=1, pady=4, sticky=tk.EW)
    cmb_tool_id: ttk.Combobox = ttk.Combobox(
        frm_tool,
        state="readonly",
        values=["T0000", "T0001"],
        width=12,
    )
    cmb_tool_id.set("T0001")
    cmb_tool_id.pack(side=tk.LEFT, padx=(0, 6))

    lbl_msg_id: ttk.Label = ttk.Label(frm_root, text="メッセージID:")
    lbl_msg_id.grid(row=2, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_msg_id: ttk.Entry = ttk.Entry(frm_root)
    ent_msg_id.insert(0, "I003")
    ent_msg_id.grid(row=2, column=1, pady=4, sticky=tk.EW)

    lbl_param: ttk.Label = ttk.Label(frm_root, text="置換パラメータ(カンマ区切り):")
    lbl_param.grid(row=3, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_param: ttk.Entry = ttk.Entry(frm_root)
    ent_param.insert(0, "設定ファイル,sample.json,P001,P002")
    ent_param.grid(row=3, column=1, pady=4, sticky=tk.EW)

    lbl_format: ttk.Label = ttk.Label(frm_root, text="グループ連動コンボ (EXPORT_FORMAT):")
    lbl_format.grid(row=4, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    frm_format: ttk.Frame = ttk.Frame(frm_root)
    frm_format.grid(row=4, column=1, pady=4, sticky=tk.EW)
    cmb_format: ttk.Combobox = ttk.Combobox(frm_format, state="readonly", width=28)
    _refresh_format_combobox(cmb_format)
    cmb_format.pack(side=tk.LEFT, padx=(0, 6))

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=5, column=0, columnspan=2, pady=(8, 4), sticky=tk.W)

    frm_buttons_row2: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons_row2.grid(row=6, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_output: ttk.Label = ttk.Label(
        frm_root,
        text="状態: 一時マスタDBの初期化完了 (tool_id=T0001)",
        wraplength=760,
        justify=tk.LEFT,
    )
    lbl_output.grid(row=7, column=0, columnspan=2, sticky=tk.W)

    cmb_tool_id.bind(
        "<<ComboboxSelected>>",
        partial(
            _cmb_tool_id_select,
            temp_db_path,
            cmb_tool_id,
            cmb_format,
            lbl_output,
            log_callback,
        ),
    )
    btn_reload: ttk.Button = ttk.Button(
        frm_tool,
        text="initialize 再読込",
        command=partial(
            _btn_reload_click,
            temp_db_path,
            cmb_tool_id,
            cmb_format,
            lbl_output,
            log_callback,
        ),
    )
    btn_reload.pack(side=tk.LEFT)

    cmb_format.bind(
        "<<ComboboxSelected>>",
        partial(_cmb_format_select, cmb_format, lbl_output, log_callback),
    )
    btn_restore_fmt: ttk.Button = ttk.Button(
        frm_format,
        text="保存値 'json' 復元",
        command=partial(_btn_restore_fmt_click, cmb_format, lbl_output, log_callback),
    )
    btn_restore_fmt.pack(side=tk.LEFT)

    btn_msg: ttk.Button = ttk.Button(
        frm_buttons,
        text="メッセージ解決 (get_message)",
        command=partial(
            _btn_msg_click, ent_msg_id, ent_param, lbl_output, log_callback
        ),
    )
    btn_msg.pack(side=tk.LEFT, padx=(0, 6))

    btn_code_single: ttk.Button = ttk.Button(
        frm_buttons,
        text="個別値取得 (str/int/float/bool)",
        command=partial(_btn_code_single_click, lbl_output, log_callback),
    )
    btn_code_single.pack(side=tk.LEFT, padx=(0, 6))

    btn_code_group: ttk.Button = ttk.Button(
        frm_buttons,
        text="コンボ内部値取得",
        command=partial(_btn_code_group_click, cmb_format, lbl_output, log_callback),
    )
    btn_code_group.pack(side=tk.LEFT, padx=(0, 6))

    btn_key_error: ttk.Button = ttk.Button(
        frm_buttons,
        text="未登録キー KeyError 確認",
        command=partial(_btn_key_error_click, lbl_output, log_callback),
    )
    btn_key_error.pack(side=tk.LEFT, padx=(0, 6))

    btn_msg_no_double: ttk.Button = ttk.Button(
        frm_buttons,
        text="二重置換防止確認",
        command=partial(_btn_msg_no_double_click, lbl_output, log_callback),
    )
    btn_msg_no_double.pack(side=tk.LEFT)

    btn_setup_init: ttk.Button = ttk.Button(
        frm_buttons_row2,
        text="一括初期化確認 (setup_and_initialize)",
        command=partial(
            _btn_setup_init_click,
            temp_db_path,
            cmb_tool_id,
            lbl_output,
            log_callback,
        ),
    )
    btn_setup_init.pack(side=tk.LEFT)
