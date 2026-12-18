"""
Summary:
    fws_common_master 単体動作確認デモモジュール。
Description:
    本番の fws_mst_common.db には一切触れず、tempfile.TemporaryDirectory 内に
    構築した一時マスタDBに対して initialize / get_message / get_str / get_int /
    get_float / get_bool および一時レコード更新を安全に確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_sqlite

_SAMPLE_MESSAGES: tuple[tuple[str, str], ...] = (
    (fws_common_master.MSG_INFO_READY, "待機中"),
    (fws_common_master.MSG_INFO_ACTION_TARGET_DONE, "{0} [{1}] を{2}しました。"),
    (fws_common_master.MSG_WARN_REQUIRED, "{0}は必須入力です。"),
    (
        fws_common_master.MSG_ERR_INVALID_FONT_SIZE,
        "フォントサイズには {0}〜{1} の正の整数値を入力してください。",
    ),
    (fws_common_master.MSG_PARAM_SAVE, "保存"),
    (fws_common_master.MSG_PARAM_UPDATE, "更新"),
)

_SAMPLE_COMMON_VALUES: tuple[tuple[str, str], ...] = (
    (fws_common_master.KEY_APP_FONT_NAME, "Meiryo UI"),
    (fws_common_master.KEY_DEFAULT_APP_FONT_SIZE, "9"),
    (fws_common_master.KEY_MIN_APP_FONT_SIZE, "8"),
    (fws_common_master.KEY_MAX_APP_FONT_SIZE, "20"),
    ("DEMO_SCALE_RATIO", "1.25"),
    ("DEMO_FEATURE_ENABLED", "true"),
)


def _create_isolated_master_db(db_path: Path) -> None:
    """
    Summary:
        隔離された一時ディレクトリ内にデモ用マスタDBを作成・初期投入します。
    Description:
        一時DBファイルへ mst_messages および mst_common_values テーブルを作成し、
        デモ参照用のサンプルレコードをトランザクション内で投入します。
    Args:
        db_path: Path - 作成先の一時SQLiteデータベースファイルパス。
    Returns:
        None - 戻り値なし。
    """
    with fws_sqlite.FwsSqlite(db_path) as fws_sqlite_obj:
        with fws_sqlite_obj.transaction():
            fws_sqlite_obj.execute_non_query(
                "CREATE TABLE IF NOT EXISTS mst_messages ("
                "message_id TEXT PRIMARY KEY, "
                "message_text TEXT NOT NULL)"
            )
            fws_sqlite_obj.execute_non_query(
                "CREATE TABLE IF NOT EXISTS mst_common_values ("
                "value_key TEXT PRIMARY KEY, "
                "value_text TEXT NOT NULL)"
            )
            fws_sqlite_obj.execute_many(
                "INSERT OR REPLACE INTO mst_messages (message_id, message_text) VALUES (?, ?)",
                list(_SAMPLE_MESSAGES),
            )
            fws_sqlite_obj.execute_many(
                "INSERT OR REPLACE INTO mst_common_values (value_key, value_text) VALUES (?, ?)",
                list(_SAMPLE_COMMON_VALUES),
            )


def _on_resolve_message_click(
    ent_msg_id: ttk.Entry,
    ent_param: ttk.Entry,
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_message() でメッセージIDとパラメータを解決します。
    Description:
        入力されたメッセージIDとカンマ区切りパラメータから表示文字列を解決し、ラベルとログを更新します。
    Args:
        ent_msg_id: ttk.Entry - メッセージID入力欄。
        ent_param: ttk.Entry - 置換パラメータ入力欄。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message_id: str = ent_msg_id.get().strip() or fws_common_master.MSG_INFO_ACTION_TARGET_DONE
    raw_params: str = ent_param.get().strip()
    params: list[str] = [p.strip() for p in raw_params.split(",") if p.strip()]
    resolved: str = fws_common_master.get_message(message_id, params=params or None)
    lbl_output.configure(text=f"解決メッセージ: {resolved}")
    log_callback("fws_common_master", f"get_message('{message_id}') -> {resolved}")


def _on_read_typed_values_click(
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_str / get_int / get_float / get_bool の型別取得を実行します。
    Description:
        一時マスタDBからロード済みの設定値を各種型別取得関数で読み出し、ラベルとログへ出力します。
    Args:
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    font_name: str = fws_common_master.get_str(fws_common_master.KEY_APP_FONT_NAME)
    font_size: int = fws_common_master.get_int(fws_common_master.KEY_DEFAULT_APP_FONT_SIZE)
    scale_ratio: float = fws_common_master.get_float("DEMO_SCALE_RATIO")
    is_enabled: bool = fws_common_master.get_bool("DEMO_FEATURE_ENABLED")
    summary: str = (
        f"str={font_name}, int={font_size}, float={scale_ratio}, bool={is_enabled}"
    )
    lbl_output.configure(text=f"型別取得結果: {summary}")
    log_callback("fws_common_master", f"型別取得完了: {summary}")


def _on_upsert_temp_value_click(
    temp_db_path: Path,
    counter_state: dict[str, int],
    lbl_output: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時DB上のレコードを更新し、initialize() でキャッシュを再読み込みします。
    Description:
        隔離一時DB内の DEFAULT_APP_FONT_SIZE を更新した上で initialize() を再実行し、最新値を反映します。
    Args:
        temp_db_path: Path - 隔離一時マスタDBファイルパス。
        counter_state: dict[str, int] - 更新回数カウンタ保持辞書。
        lbl_output: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    counter_state["count"] += 1
    new_size: int = 9 + (counter_state["count"] % 5)
    with fws_sqlite.FwsSqlite(temp_db_path) as fws_sqlite_obj:
        with fws_sqlite_obj.transaction():
            fws_sqlite_obj.execute_non_query(
                "INSERT OR REPLACE INTO mst_common_values (value_key, value_text) VALUES (?, ?)",
                (fws_common_master.KEY_DEFAULT_APP_FONT_SIZE, str(new_size)),
            )
    fws_common_master.initialize(temp_db_path)
    loaded_size: int = fws_common_master.get_int(fws_common_master.KEY_DEFAULT_APP_FONT_SIZE)
    lbl_output.configure(
        text=f"一時DB更新・再読込完了: DEFAULT_APP_FONT_SIZE={loaded_size}"
    )
    log_callback(
        "fws_common_master",
        f"一時DB更新 + initialize() 完了: DEFAULT_APP_FONT_SIZE={loaded_size}",
    )


def _on_container_destroy(
    container: ttk.Frame,
    sandbox_state: dict[str, Any],
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時に一時ディレクトリを確実にクリーンアップします。
    Description:
        ルートコンテナ破棄時に保持している TemporaryDirectory を解放・削除します。
    Args:
        container: ttk.Frame - デモルートコンテナフレーム。
        sandbox_state: dict[str, Any] - 一時ディレクトリ参照保持辞書。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is container:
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
        一時ディレクトリ上にテスト用マスタDBを構築して initialize() を実行し、
        メッセージ解決・型別取得・一時DB更新を確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)

    temp_dir_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
        prefix="fws_common_master_demo_"
    )
    temp_db_path: Path = Path(temp_dir_obj.name) / "fws_mst_common_temp.db"
    sandbox_state: dict[str, Any] = {"temp_dir": temp_dir_obj}
    frm_root.bind(
        "<Destroy>",
        partial(_on_container_destroy, frm_root, sandbox_state),
        add="+",
    )

    _create_isolated_master_db(temp_db_path)
    fws_common_master.initialize(temp_db_path)

    lbl_db: ttk.Label = ttk.Label(
        frm_root,
        text=f"隔離一時DB使用中（本番DB未使用）: {temp_db_path}",
    )
    lbl_db.grid(row=0, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_msg_id: ttk.Label = ttk.Label(frm_root, text="メッセージID:")
    lbl_msg_id.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_msg_id: ttk.Entry = ttk.Entry(frm_root)
    ent_msg_id.insert(0, fws_common_master.MSG_INFO_ACTION_TARGET_DONE)
    ent_msg_id.grid(row=1, column=1, pady=4, sticky=tk.EW)

    lbl_param: ttk.Label = ttk.Label(frm_root, text="置換パラメータ(カンマ区切り):")
    lbl_param.grid(row=2, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_param: ttk.Entry = ttk.Entry(frm_root)
    ent_param.insert(0, f"設定ファイル,sample.json,{fws_common_master.MSG_PARAM_SAVE}")
    ent_param.grid(row=2, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=3, column=0, columnspan=2, pady=8, sticky=tk.W)

    lbl_output: ttk.Label = ttk.Label(
        frm_root,
        text="状態: 一時マスタDBの初期化完了（ボタンで参照・更新を確認できます）",
        wraplength=720,
        justify=tk.LEFT,
    )
    lbl_output.grid(row=4, column=0, columnspan=2, sticky=tk.W)

    counter_state: dict[str, int] = {"count": 0}

    btn_msg: ttk.Button = ttk.Button(
        frm_buttons,
        text="メッセージ解決 (get_message)",
        command=partial(
            _on_resolve_message_click, ent_msg_id, ent_param, lbl_output, log_callback
        ),
    )
    btn_msg.pack(side=tk.LEFT, padx=(0, 6))

    btn_typed: ttk.Button = ttk.Button(
        frm_buttons,
        text="型別設定取得 (str/int/float/bool)",
        command=partial(_on_read_typed_values_click, lbl_output, log_callback),
    )
    btn_typed.pack(side=tk.LEFT, padx=(0, 6))

    btn_update: ttk.Button = ttk.Button(
        frm_buttons,
        text="一時DB更新＋再読込 (initialize)",
        command=partial(
            _on_upsert_temp_value_click,
            temp_db_path,
            counter_state,
            lbl_output,
            log_callback,
        ),
    )
    btn_update.pack(side=tk.LEFT)
