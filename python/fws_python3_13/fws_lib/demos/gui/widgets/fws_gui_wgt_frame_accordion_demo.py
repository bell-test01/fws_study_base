"""
Summary:
    fws_gui_wgt_frame_accordion 単体動作確認デモモジュール。
Description:
    FwsFrameAccordion のヘッダークリック開閉、expand / collapse / set_title 操作、
    および @on_event による EVENT_FRM_ACCORDION_CHANGE イベント通知を確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_frame_accordion
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsDemoFrameAccordionEventHandler:
    """
    Summary:
        FwsFrameAccordion の開閉状態変化イベントを受信してログ記録するハンドラクラス。
    Description:
        @on_event で EVENT_FRM_ACCORDION_CHANGE を購読し、
        タイトルと展開状態をイベントログへ出力します。
    Example:
        fws_demo_frame_accordion_event_handler_obj = FwsDemoFrameAccordionEventHandler(
            fws_frame_accordion_obj, log_callback
        )
        # -> <FwsDemoFrameAccordionEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            対象アコーディオンとログコールバックを保持して初期化します。
        Args:
            fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion - 対象アコーディオンウィジェット。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_frame_accordion_event_handler_obj = FwsDemoFrameAccordionEventHandler(
                fws_frame_accordion_obj, log_callback
            )
            # -> <FwsDemoFrameAccordionEventHandler object>
        """
        self._fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion = (
            fws_frame_accordion_obj
        )
        """fws_gui_wgt_frame_accordion.FwsFrameAccordion - 対象アコーディオンウィジェット"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_frame_accordion.FwsFrameAccordion.EVENT_FRM_ACCORDION_CHANGE
    )
    def frm_accordion_change(self, is_expanded: bool) -> None:
        """
        Summary:
            アコーディオン開閉イベントを受信して状態をログへ記録します。
        Description:
            受信した展開フラグとアコーディオンの現在タイトルをイベントログへ追記します。
        Args:
            is_expanded: bool - 変更後の展開状態フラグ（True: 展開, False: 折りたたみ）。
        Returns:
            None - 戻り値なし。
        UserAction:
            アコーディオン開閉操作 - タイトルと開閉状態がイベントログへ出力される。
        """
        state_label: str = "展開" if is_expanded else "折りたたみ"
        self._log_callback(
            fws_gui_wgt_frame_accordion.FwsFrameAccordion.EVENT_FRM_ACCORDION_CHANGE,
            f"{self._fws_frame_accordion_obj.get_title()} -> {state_label}",
        )
    #endregion
#endregion


#region Private Functions


def _on_expand_click(
    fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion,
) -> None:
    """
    Summary:
        アコーディオンを展開します。
    Description:
        FwsFrameAccordion.expand() を呼び出してコンテンツ領域を開きます。
    Args:
        fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion - 対象アコーディオンウィジェット。
    Returns:
        None - 戻り値なし。
    """
    fws_frame_accordion_obj.expand()


def _on_collapse_click(
    fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion,
) -> None:
    """
    Summary:
        アコーディオンを折りたたみます。
    Description:
        FwsFrameAccordion.collapse() を呼び出してコンテンツ領域を閉じます。
    Args:
        fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion - 対象アコーディオンウィジェット。
    Returns:
        None - 戻り値なし。
    """
    fws_frame_accordion_obj.collapse()


def _on_rename_click(
    fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion,
    counter_state: dict[str, int],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        アコーディオンのタイトル文字列を連番で更新します。
    Description:
        カウンタをインクリメントしたタイトルを set_title() へ反映し、ログへ記録します。
    Args:
        fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion - 対象アコーディオンウィジェット。
        counter_state: dict[str, int] - タイトル更新回数管理辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    counter_state["count"] += 1
    new_title: str = f"単体確認用アコーディオン（更新 #{counter_state['count']}）"
    fws_frame_accordion_obj.set_title(new_title)
    log_callback("FwsFrameAccordion", f"set_title(): {new_title}")


#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsFrameAccordion の単体動作確認ステージを構築します。
    Description:
        アコーディオンウィジェット本体および expand / collapse / set_title 操作ボタンを配置し、
        EVENT_FRM_ACCORDION_CHANGE ハンドラを登録するデモUIを構築します。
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
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)

    fws_frame_accordion_obj: fws_gui_wgt_frame_accordion.FwsFrameAccordion = (
        fws_gui_wgt_frame_accordion.FwsFrameAccordion(
            frm_root,
            title="単体確認用アコーディオン（ヘッダークリックで開閉）",
            is_expanded=True,
        )
    )
    fws_frame_accordion_obj.grid(row=1, column=0, sticky=tk.EW)

    lbl_body: ttk.Label = ttk.Label(
        fws_frame_accordion_obj.container,
        text=(
            "FwsFrameAccordion 単体のボディ領域です。"
            "ヘッダークリックまたは上部のボタンで開閉および @on_event 通知を確認できます。"
        ),
        wraplength=640,
        justify=tk.LEFT,
    )
    lbl_body.pack(anchor=tk.W)

    counter_state: dict[str, int] = {"count": 0}

    btn_expand: ttk.Button = ttk.Button(
        frm_toolbar,
        text="展開 (expand)",
        command=partial(_on_expand_click, fws_frame_accordion_obj),
    )
    btn_expand.pack(side=tk.LEFT, padx=(0, 6))

    btn_collapse: ttk.Button = ttk.Button(
        frm_toolbar,
        text="折りたたみ (collapse)",
        command=partial(_on_collapse_click, fws_frame_accordion_obj),
    )
    btn_collapse.pack(side=tk.LEFT, padx=(0, 6))

    btn_rename: ttk.Button = ttk.Button(
        frm_toolbar,
        text="タイトル変更 (set_title)",
        command=partial(
            _on_rename_click, fws_frame_accordion_obj, counter_state, log_callback
        ),
    )
    btn_rename.pack(side=tk.LEFT)

    fws_demo_frame_accordion_event_handler_obj: FwsDemoFrameAccordionEventHandler = (
        FwsDemoFrameAccordionEventHandler(fws_frame_accordion_obj, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_frame_accordion_event_handler_obj)
#endregion
