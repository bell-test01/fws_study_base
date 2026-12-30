"""
Summary:
    fws_gui_util_tooltip 単体動作確認デモモジュール。
Description:
    ttk.Label / ttk.Button / ttk.Entry の標準ウィジェットへ attach_tooltip を付与し、
    ホバー表示、ボタン押下時のログ連動、同一ウィジェットへの動的文言更新（二重表示防止）、
    および画面端での反転表示確認用サンプルを確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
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


def _on_update_tooltip_click(
    btn_sample: ttk.Button,
    var_update_count: tk.IntVar,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        同一ウィジェットへ attach_tooltip を再適用し、表示文言と待機時間を更新します。
    Description:
        更新回数をインクリメントして新しい文言と delay_ms を算出し、
        btn_sample へ attach_tooltip を再呼び出して二重表示されず1つのみ更新されることを確認可能にします。
    Args:
        btn_sample: ttk.Button - ツールチップ更新対象のボタン。
        var_update_count: tk.IntVar - 再設定回数を保持する変数。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    next_count: int = int(var_update_count.get()) + 1
    var_update_count.set(next_count)
    next_delay_ms: int = 150 if next_count % 2 == 1 else 500
    next_text: str = (
        f"更新済みツールチップ（第{next_count}回 / delay_ms={next_delay_ms}）\n"
        "同一ウィジェット再設定でも二重表示されません。"
    )
    fws_gui_util_tooltip.attach_tooltip(
        btn_sample,
        next_text,
        delay_ms=next_delay_ms,
    )
    btn_sample.configure(text=f"ホバー確認用ボタン（delay_ms={next_delay_ms}）")
    log_callback(
        "attach_tooltip",
        f"ツールチップ再設定 (#{next_count}): delay_ms={next_delay_ms}, text={next_text.replace(chr(10), ' ')}",
    )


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
    Example:
        build_demo(frm_stage, log_callback)
        # -> None (デモUIを指定フレーム内へ構築)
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

    var_update_count: tk.IntVar = tk.IntVar(value=0)
    btn_update_tooltip: ttk.Button = ttk.Button(
        frm_root,
        text="ホバーボタンのツールチップを動的更新",
        command=partial(
            _on_update_tooltip_click, btn_sample, var_update_count, log_callback
        ),
    )
    btn_update_tooltip.grid(row=2, column=0, pady=(0, 10), sticky=tk.W)

    ent_sample: ttk.Entry = ttk.Entry(frm_root, width=44)
    ent_sample.insert(0, "入力欄へのマウスホバーでもツールチップが表示されます")
    ent_sample.grid(row=3, column=0, pady=(0, 10), sticky=tk.W)

    lbl_edge_sample: ttk.Label = ttk.Label(
        frm_root,
        text="画面右端・下端反転確認用（ウィンドウを端へ寄せてホバー）",
    )
    lbl_edge_sample.grid(row=4, column=0, sticky=tk.W)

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
    fws_gui_util_tooltip.attach_tooltip(
        lbl_edge_sample,
        "画面右端や下端の近くでホバーした際、ツールチップが画面外へはみ出さずに\n"
        "カーソルの反対側へ自動折り返しされることを確認するための長文サンプルです。",
        delay_ms=200,
    )
