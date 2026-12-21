"""
Summary:
    fws_const_lib 単体動作確認デモモジュール。
Description:
    fws_const_lib で定義されている全定数（バージョン・エンコーディング・標準ディレクトリ名・
    DB定義名等）の現在値および型を一覧表示し、選択値や全件をログ確認できるデモUIを構築します。
Attachment:
    なし
Version:
    4.0.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.constant import fws_const_lib

_CONSTANT_NAMES: tuple[str, ...] = (
    "APP_VERSION",
    "LIB_VERSION",
    "ENCODING_TYPE_UTF_8",
    "DEFAULT_ENCODING",
    "ERROR_PREFIX",
    "DIR_NAME_DATA",
    "DIR_NAME_OUTPUT",
    "DIR_NAME_TMP",
    "DIR_NAME_LOG",
    "DIR_NAME_DB",
    "FILE_NAME_SESSION",
    "DB_NAME_MASTER_COMMON",
    "FILE_NAME_MASTER_COMMON_DB",
)


def _on_tree_select(
    trv_constants: ttk.Treeview,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        選択した定数行の名前と値をログへ出力します。
    Description:
        Treeview の選択行から定数名・型・設定値を取得し、イベントログへ記録します。
    Args:
        trv_constants: ttk.Treeview - 定数一覧表示用 Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 選択イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    selected: tuple[str, ...] = trv_constants.selection()
    if not selected:
        return
    values: tuple[str, ...] = tuple(str(v) for v in trv_constants.item(selected[0], "values"))
    if len(values) >= 3:
        log_callback("fws_const_lib", f"{values[0]} ({values[1]}) = {values[2]!r}")


def _on_log_all_click(
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        全定数一覧の件数およびバージョン情報をログへ出力します。
    Description:
        定義済み定数名タプルの総数と APP_VERSION の値をイベントログへ記録します。
    Args:
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    log_callback(
        "fws_const_lib",
        f"全 {len(_CONSTANT_NAMES)} 定数を参照中 (APP_VERSION={fws_const_lib.APP_VERSION})",
    )


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_const_lib の定数一覧参照ステージを構築します。
    Description:
        fws_const_lib の公開定数すべてについて定数名・型・設定値を一覧表示する Treeview を構築します。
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
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    lbl_version: ttk.Label = ttk.Label(
        frm_toolbar,
        text=f"現在のライブラリバージョン (APP_VERSION): {fws_const_lib.APP_VERSION}",
    )
    lbl_version.pack(side=tk.LEFT)

    btn_log_all: ttk.Button = ttk.Button(
        frm_toolbar,
        text="定数情報をログ出力",
        command=partial(_on_log_all_click, log_callback),
    )
    btn_log_all.pack(side=tk.RIGHT)

    trv_constants: ttk.Treeview = ttk.Treeview(
        frm_root, columns=("name", "type", "value"), show="headings", height=13
    )
    trv_constants.heading("name", text="定数名")
    trv_constants.heading("type", text="型")
    trv_constants.heading("value", text="設定値")
    trv_constants.column("name", width=230, stretch=False)
    trv_constants.column("type", width=90, anchor=tk.CENTER, stretch=False)
    trv_constants.column("value", width=340)
    trv_constants.grid(row=1, column=0, sticky=tk.NSEW)

    const_name: str
    for const_name in _CONSTANT_NAMES:
        const_val: Any = getattr(fws_const_lib, const_name)
        trv_constants.insert(
            "",
            tk.END,
            values=(const_name, type(const_val).__name__, str(const_val)),
        )

    trv_constants.bind(
        "<<TreeviewSelect>>",
        partial(_on_tree_select, trv_constants, log_callback),
    )
