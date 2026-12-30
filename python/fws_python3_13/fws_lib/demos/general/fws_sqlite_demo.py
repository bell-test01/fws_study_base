"""
Summary:
    fws_sqlite 単体動作確認デモモジュール。
Description:
    インメモリSQLite（":memory:"）を用いてテーブル作成・トランザクション登録・
    execute_fetch_all 一覧取得・execute_scalar 件数取得を確認し、
    ボタン押下時に一時ファイル上で initialize_database / execute_script_file を
    検証するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import sqlite3
import tempfile
import tkinter as tk
from tkinter import ttk

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_sqlite


def _refresh_memo_list(
    fws_sqlite_obj: fws_sqlite.FwsSqlite,
    lst_memos: tk.Listbox,
    lbl_count: ttk.Label,
) -> int:
    """
    Summary:
        インメモリDBから全メモと件数を再取得してUIへ反映します。
    Description:
        execute_fetch_all と execute_scalar を実行して Listbox と件数ラベルを更新し、総件数を返却します。
    Args:
        fws_sqlite_obj: fws_sqlite.FwsSqlite - 操作対象の SQLite ラッパーオブジェクト。
        lst_memos: tk.Listbox - メモ一覧表示用リストボックス。
        lbl_count: ttk.Label - 総件数表示ラベル。
    Returns:
        int - 取得したメモの総件数。
    """
    rows: list[sqlite3.Row] = fws_sqlite_obj.execute_fetch_all(
        "SELECT id, content FROM demo_memos ORDER BY id DESC"
    )
    total_count: int = int(
        fws_sqlite_obj.execute_scalar("SELECT COUNT(*) FROM demo_memos", default=0)
    )
    lst_memos.delete(0, tk.END)
    row: sqlite3.Row
    for row in rows:
        lst_memos.insert(tk.END, f"#{row['id']}  {row['content']}")
    lbl_count.configure(text=f"総件数 (execute_scalar): {total_count} 件")
    return total_count


def _on_add_click(
    fws_sqlite_obj: fws_sqlite.FwsSqlite,
    ent_memo: ttk.Entry,
    lst_memos: tk.Listbox,
    lbl_count: ttk.Label,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        入力されたメモをトランザクション内で登録し一覧を更新します。
    Description:
        空入力を除外した上で transaction() コンテキスト内で INSERT と last_insert_rowid() 取得を行い、
        一覧表示とイベントログを更新します。
    Args:
        fws_sqlite_obj: fws_sqlite.FwsSqlite - 操作対象の SQLite ラッパーオブジェクト。
        ent_memo: ttk.Entry - メモ入力欄。
        lst_memos: tk.Listbox - メモ一覧表示用リストボックス。
        lbl_count: ttk.Label - 総件数表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter キーイベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    content: str = ent_memo.get().strip()
    if not content:
        log_callback("fws_sqlite", "メモ内容が空のため登録をスキップしました")
        return

    with fws_sqlite_obj.transaction():
        fws_sqlite_obj.execute_non_query(
            "INSERT INTO demo_memos (content) VALUES (?)", (content,)
        )
        memo_id: int = int(
            fws_sqlite_obj.execute_scalar("SELECT last_insert_rowid()", default=0)
        )

    ent_memo.delete(0, tk.END)
    total_count: int = _refresh_memo_list(fws_sqlite_obj, lst_memos, lbl_count)
    log_callback("fws_sqlite", f"INSERT完了 (id={memo_id}, 総件数={total_count})")


def _on_reload_click(
    fws_sqlite_obj: fws_sqlite.FwsSqlite,
    lst_memos: tk.Listbox,
    lbl_count: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        execute_fetch_all / execute_scalar を再実行して表示を更新します。
    Description:
        インメモリDBから一覧と総件数を再取得して画面を更新し、件数をログへ出力します。
    Args:
        fws_sqlite_obj: fws_sqlite.FwsSqlite - 操作対象の SQLite ラッパーオブジェクト。
        lst_memos: tk.Listbox - メモ一覧表示用リストボックス。
        lbl_count: ttk.Label - 総件数表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    total_count: int = _refresh_memo_list(fws_sqlite_obj, lst_memos, lbl_count)
    log_callback("fws_sqlite", f"一覧を再取得しました (総件数={total_count})")


def _on_verify_sql_file_click(
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時ディレクトリ上で initialize_database と execute_script_file の動作を検証します。
    Description:
        ボタン押下時のみ一時SQLファイルと一時DBを作成し、スキーマ初期化・初期データ投入・
        件数取得を実行してイベントログへ結果を出力します。
    Args:
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    with tempfile.TemporaryDirectory(prefix="fws_sqlite_demo_") as tmp_dir:
        tmp_path: Path = Path(tmp_dir)
        schema_sql_path: Path = tmp_path / "schema.sql"
        seed_sql_path: Path = tmp_path / "seed.sql"
        db_path: Path = tmp_path / "demo.db"

        schema_sql_path.write_text(
            "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL);",
            encoding=fws_const_lib.ENCODING_TYPE_UTF_8,
        )
        seed_sql_path.write_text(
            "INSERT INTO items (name) VALUES ('alpha'), ('beta'), ('gamma');",
            encoding=fws_const_lib.ENCODING_TYPE_UTF_8,
        )

        fws_sqlite.initialize_database(db_path, schema_sql_path)
        with fws_sqlite.FwsSqlite(db_path) as fws_sqlite_tmp_obj:
            fws_sqlite_tmp_obj.execute_script_file(seed_sql_path)
            item_count: int = int(
                fws_sqlite_tmp_obj.execute_scalar("SELECT COUNT(*) FROM items", default=0)
            )
    log_callback(
        "fws_sqlite",
        f"initialize_database / execute_script_file 検証完了: items={item_count} 件",
    )


def _on_container_destroy(
    container: ttk.Frame,
    fws_sqlite_obj: fws_sqlite.FwsSqlite,
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時にインメモリSQLite接続を確実に閉じます。
    Description:
        ルートコンテナの破棄イベントを受けて FwsSqlite.close() を呼び出します。
    Args:
        container: ttk.Frame - デモルートコンテナフレーム。
        fws_sqlite_obj: fws_sqlite.FwsSqlite - クローズ対象の SQLite ラッパーオブジェクト。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is container:
        fws_sqlite_obj.close()


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsSqlite（:memory:）のCRUD動作確認ステージを構築します。
    Description:
        インメモリデータベースにデモ用テーブルと初期行を作成し、
        メモ登録・一覧再取得・件数確認を行えるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(frm_stage, log_callback)
        # -> None (デモUIを指定フレーム内へ構築)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(1, weight=1)

    fws_sqlite_obj: fws_sqlite.FwsSqlite = fws_sqlite.FwsSqlite(":memory:")
    with fws_sqlite_obj.transaction():
        fws_sqlite_obj.execute_non_query(
            "CREATE TABLE demo_memos ("
            "id INTEGER PRIMARY KEY, "
            "content TEXT NOT NULL)"
        )
        fws_sqlite_obj.execute_many(
            "INSERT INTO demo_memos (content) VALUES (?)",
            [("初期サンプルメモ 1",), ("初期サンプルメモ 2",)],
        )

    frm_root.bind(
        "<Destroy>",
        partial(_on_container_destroy, frm_root, fws_sqlite_obj),
        add="+",
    )

    lbl_memo: ttk.Label = ttk.Label(frm_root, text="メモ内容 (:memory:):")
    lbl_memo.grid(row=0, column=0, padx=(0, 8), pady=(0, 6), sticky=tk.W)

    ent_memo: ttk.Entry = ttk.Entry(frm_root)
    ent_memo.grid(row=0, column=1, pady=(0, 6), sticky=tk.EW)

    lbl_count: ttk.Label = ttk.Label(frm_root, text="総件数 (execute_scalar): 0 件")
    lbl_count.grid(row=0, column=4, pady=(0, 6), sticky=tk.E)

    lst_memos: tk.Listbox = tk.Listbox(frm_root, height=8)
    lst_memos.grid(row=1, column=0, columnspan=5, sticky=tk.NSEW)

    btn_add: ttk.Button = ttk.Button(
        frm_root,
        text="メモ登録",
        command=partial(
            _on_add_click,
            fws_sqlite_obj,
            ent_memo,
            lst_memos,
            lbl_count,
            log_callback,
        ),
    )
    btn_add.grid(row=0, column=2, padx=(6, 6), pady=(0, 6))

    btn_reload: ttk.Button = ttk.Button(
        frm_root,
        text="一覧再取得",
        command=partial(
            _on_reload_click, fws_sqlite_obj, lst_memos, lbl_count, log_callback
        ),
    )
    btn_reload.grid(row=0, column=3, padx=(0, 10), pady=(0, 6))

    ent_memo.bind(
        "<Return>",
        partial(
            _on_add_click,
            fws_sqlite_obj,
            ent_memo,
            lst_memos,
            lbl_count,
            log_callback,
        ),
    )

    btn_verify_sql_file: ttk.Button = ttk.Button(
        frm_root,
        text="SQLファイル初期化検証 (initialize_database / execute_script_file)",
        command=partial(_on_verify_sql_file_click, log_callback),
    )
    btn_verify_sql_file.grid(
        row=2, column=0, columnspan=5, pady=(6, 0), sticky=tk.W
    )

    _refresh_memo_list(fws_sqlite_obj, lst_memos, lbl_count)
