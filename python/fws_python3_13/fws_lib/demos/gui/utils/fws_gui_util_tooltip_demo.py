"""
Summary:
    fws_gui_util_tooltip 単体動作確認デモモジュール。
Description:
    ttk.Label / ttk.Button / ttk.Entry の標準ウィジェットへ attach_tooltip を付与し、
    ホバー表示とボタン押下時のログ連動を確認するデモUIを構築します。
Attachment:
    fws_apps/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_tooltip


def _on_sample_button_click(log_callback: Callable[[str, str], None]) -> None:
    """
    Summary:
        ホバー確認用ボタン押下時にツールチップ非表示とクリックログを記録します。
    Description:
        ツールチップ付きボタンのクリックイベントを受け取り、ログコールバックへ通知します。
    Args:
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    log_callback("attach_tooltip", "ホバー確認用ボタンがクリックされました")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        attach_tooltip の単体動作確認ステージを構築します。
    Description:
        ttk.Label / ttk.Button / ttk.Entry に対して attach_tooltip を適用し、
        マウスホバー表示とクリック動作を確認できるデモUIを構築します。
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

    lbl_sample: ttk.Label = ttk.Label(
        frm_root,
        text="各ウィジェットへマウスカーソルを載せて約0.4秒待つとツールチップが表示されます。",
    )
    lbl_sample.grid(row=0, column=0, pady=(4, 10), sticky=tk.W)

    btn_sample: ttk.Button = ttk.Button(
        frm_root,
        text="ホバー確認用ボタン（delay_ms=300）",
        command=partial(_on_sample_button_click, log_callback),
    )
    btn_sample.grid(row=1, column=0, pady=(0, 10), sticky=tk.W)

    ent_sample: ttk.Entry = ttk.Entry(frm_root, width=44)
    ent_sample.insert(0, "入力欄へのマウスホバーでもツールチップが表示されます")
    ent_sample.grid(row=2, column=0, sticky=tk.W)

    fws_gui_util_tooltip.attach_tooltip(
        lbl_sample, "ttk.Label に付与した標準ツールチップです。"
    )
    fws_gui_util_tooltip.attach_tooltip(
        btn_sample,
        "ttk.Button に付与したツールチップです。\nクリックすると自動的に閉じます。",
        delay_ms=300,
    )
    fws_gui_util_tooltip.attach_tooltip(
        ent_sample, "ttk.Entry に付与したツールチップです。"
    )
