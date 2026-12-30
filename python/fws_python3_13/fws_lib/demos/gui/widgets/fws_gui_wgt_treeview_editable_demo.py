"""
Summary:
    fws_gui_wgt_treeview_editable 単体動作確認デモモジュール。
Description:
    FwsTreeviewEditable の列ヘッダークリックソート・セルダブルクリック編集
    （last_edited_info 更新および未変更時イベント抑止）・
    行ドラッグ並べ替えおよび @on_event 通知を確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_treeview_editable
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region constants
_INITIAL_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("101", "FwsFrameAccordion", "GUI", "92"),
    ("102", "FwsFrameScrolled", "GUI", "88"),
    ("103", "FwsTextResizableScrolled", "GUI", "95"),
    ("104", "FwsTreeviewEditable", "GUI", "99"),
    ("105", "FwsSqlite", "General", "91"),
)
#endregion


#region classes
class FwsDemoTreeviewEditableEventHandler:
    """
    Summary:
        FwsTreeviewEditable のセル編集・行並べ替えイベントを受信して記録するハンドラクラス。
    Description:
        @on_event で EVENT_TRV_EDITABLE_CELL_CHANGE および EVENT_TRV_EDITABLE_ROW_CHANGE を購読し、
        画面ラベルとイベントログへ結果を出力します。
    Example:
        fws_demo_treeview_editable_event_handler_obj = FwsDemoTreeviewEditableEventHandler(
            fws_treeview_editable_obj, edit_state, lbl_edit_count, lbl_last_edit, log_callback
        )
        # -> <FwsDemoTreeviewEditableEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable,
        edit_state: dict[str, int],
        lbl_edit_count: ttk.Label,
        lbl_last_edit: ttk.Label,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            対象 Treeview と表示・ログ出力先を保持して初期化します。
        Args:
            fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 対象編集可能 Treeview。
            edit_state: dict[str, int] - 発火回数を保持する状態辞書。
            lbl_edit_count: ttk.Label - 発火回数表示ラベル。
            lbl_last_edit: ttk.Label - last_edited_info 表示ラベル。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_treeview_editable_event_handler_obj = FwsDemoTreeviewEditableEventHandler(
                fws_treeview_editable_obj, edit_state, lbl_edit_count, lbl_last_edit, log_callback
            )
            # -> <FwsDemoTreeviewEditableEventHandler object>
        """
        self._fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable = (
            fws_treeview_editable_obj
        )
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 対象編集可能 Treeview"""
        self._edit_state: dict[str, int] = edit_state
        """dict[str, int] - 発火回数を保持する状態辞書"""
        self._lbl_edit_count: ttk.Label = lbl_edit_count
        """ttk.Label - 発火回数表示ラベル"""
        self._lbl_last_edit: ttk.Label = lbl_last_edit
        """ttk.Label - last_edited_info 表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_editable.FwsTreeviewEditable.EVENT_TRV_EDITABLE_CELL_CHANGE
    )
    def trv_editable_cell_change(self, edited_info: dict[str, str]) -> None:
        """
        Summary:
            セル編集イベント受信時に編集情報と発火回数を表示・記録します。
        Description:
            発火回数カウンタをインクリメントし、受信した edited_info の内容を
            表示ラベルとイベントログへ出力します。
        Args:
            edited_info: dict[str, str] - 編集内容辞書（row_id, column, old_value, new_value）。
        Returns:
            None - 戻り値なし。
        UserAction:
            セル編集確定 - 値変更時のみ発火回数・直近編集内容・ログが更新される。
        """
        self._edit_state["count"] += 1
        self._lbl_edit_count.configure(text=f"発火回数: {self._edit_state['count']}")
        detail: str = (
            f"row_id={edited_info['row_id']}, column={edited_info['column']}, "
            f"old_value='{edited_info['old_value']}', new_value='{edited_info['new_value']}'"
        )
        self._lbl_last_edit.configure(text=f"直近編集 (last_edited_info): {detail}")
        self._log_callback(
            fws_gui_wgt_treeview_editable.FwsTreeviewEditable.EVENT_TRV_EDITABLE_CELL_CHANGE,
            detail,
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_editable.FwsTreeviewEditable.EVENT_TRV_EDITABLE_ROW_CHANGE
    )
    def trv_editable_row_change(self) -> None:
        """
        Summary:
            行並べ替えイベント受信時に並び替え後のID順を記録します。
        Description:
            トップレベル全子行の id 列を順に取得し、並び替え後のID列をイベントログへ出力します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            行ドラッグ並べ替え - 並べ替え後のID順がイベントログへ出力される。
        """
        ordered_ids: list[str] = [
            str(self._fws_treeview_editable_obj.set(item_id, "id"))
            for item_id in self._fws_treeview_editable_obj.get_children("")
        ]
        self._log_callback(
            fws_gui_wgt_treeview_editable.FwsTreeviewEditable.EVENT_TRV_EDITABLE_ROW_CHANGE,
            f"現在のID順: {', '.join(ordered_ids)}",
        )
    #endregion
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTreeviewEditable の単体動作確認ステージを構築します。
    Description:
        ソート・セル編集・行ドラッグ並べ替えを有効化した FwsTreeviewEditable に初期行を投入し、
        各種 @on_event ハンドラを登録するデモUIを構築します。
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
    frm_root.rowconfigure(2, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "セルをダブルクリックして編集し Enter / FocusOut で確定します。"
            "値を変えずに確定した場合はイベントが通知されず、"
            "変更時のみ last_edited_info が更新されます。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 4), sticky=tk.W)

    frm_status: ttk.Frame = ttk.Frame(frm_root)
    frm_status.grid(row=1, column=0, pady=(0, 8), sticky=tk.EW)
    frm_status.columnconfigure(1, weight=1)

    lbl_edit_count: ttk.Label = ttk.Label(frm_status, text="発火回数: 0")
    lbl_edit_count.grid(row=0, column=0, padx=(0, 12), sticky=tk.W)

    lbl_last_edit: ttk.Label = ttk.Label(
        frm_status,
        text="直近編集 (last_edited_info): なし",
    )
    lbl_last_edit.grid(row=0, column=1, sticky=tk.W)

    fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable = (
        fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            frm_root,
            columns=("id", "name", "category", "score"),
            show="headings",
            editable_columns=("name", "category", "score"),
            enable_sort=True,
            enable_row_drag=True,
            height=8,
        )
    )
    fws_treeview_editable_obj.heading("id", text="ID (編集不可)")
    fws_treeview_editable_obj.heading("name", text="名前 (編集可)")
    fws_treeview_editable_obj.heading("category", text="分類 (編集可)")
    fws_treeview_editable_obj.heading("score", text="スコア (編集可)")
    fws_treeview_editable_obj.column("id", width=100, anchor=tk.CENTER)
    fws_treeview_editable_obj.column("name", width=220, anchor=tk.W)
    fws_treeview_editable_obj.column("category", width=110, anchor=tk.CENTER)
    fws_treeview_editable_obj.column("score", width=110, anchor=tk.E)
    fws_treeview_editable_obj.grid(row=2, column=0, sticky=tk.NSEW)

    row_values: tuple[str, str, str, str]
    for row_values in _INITIAL_ROWS:
        fws_treeview_editable_obj.insert("", tk.END, values=row_values)

    edit_state: dict[str, int] = {"count": 0}
    fws_demo_treeview_editable_event_handler_obj: FwsDemoTreeviewEditableEventHandler = (
        FwsDemoTreeviewEditableEventHandler(
            fws_treeview_editable_obj,
            edit_state,
            lbl_edit_count,
            lbl_last_edit,
            log_callback,
        )
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_treeview_editable_event_handler_obj)
#endregion
