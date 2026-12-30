"""
Summary:
    fws_gui_wgt_treeview_hierarchy_editable 単体動作確認デモモジュール。
Description:
    FwsTreeviewHierarchyEditable の3階層ツリー表示、親ノード既定読み取り専用、
    ノード×列単位エディタ切替（ENTRY / COMBOBOX_READONLY / COMBOBOX_EDITABLE / READONLY）、
    #0 ツリー列編集切替、Tab / Shift+Tab 連続移動、および同一親内兄弟 D&D 並べ替えを確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_treeview_hierarchy_editable
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsTreeviewDemoEventHandler:
    """
    Summary:
        FwsTreeviewHierarchyEditable デモ用の @on_event 受信ハンドラクラス。
    Description:
        セル編集確定・兄弟並べ替え確定のカスタムイベントを受信し、
        ステータスラベルとイベントログへ発火回数・詳細を出力します。
    Example:
        fws_treeview_demo_event_handler_obj = FwsTreeviewDemoEventHandler(
            lbl_last_edit,
            lbl_last_reorder,
            log_callback,
        )
        # -> <FwsTreeviewDemoEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        lbl_last_edit: ttk.Label,
        lbl_last_reorder: ttk.Label,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            表示ラベルとログ出力コールバックを保持し、発火回数カウンタを初期化します。
        Args:
            lbl_last_edit: ttk.Label - 直近編集内容表示ラベル。
            lbl_last_reorder: ttk.Label - 直近並べ替え内容表示ラベル。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_demo_event_handler_obj = FwsTreeviewDemoEventHandler(
                lbl_last_edit,
                lbl_last_reorder,
                log_callback,
            )
            # -> <FwsTreeviewDemoEventHandler object>
        """
        self._lbl_last_edit: ttk.Label = lbl_last_edit
        """ttk.Label - 直近編集内容表示ラベル"""
        self._lbl_last_reorder: ttk.Label = lbl_last_reorder
        """ttk.Label - 直近並べ替え内容表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
        self._edit_count: int = 0
        """int - セル編集イベント受信回数"""
        self._reorder_count: int = 0
        """int - 兄弟並べ替えイベント受信回数"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE
    )
    def trv_hierarchy_cell_change(self, info: dict[str, str]) -> None:
        """
        Summary:
            trv_hierarchy_cell_change イベント受信時に編集詳細を表示・記録します。
        Args:
            info: dict[str, str] - 編集詳細辞書（item_id, column, old_value, new_value）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリーセル編集確定 - 直近編集内容ラベルとログが更新される。
        """
        self._edit_count += 1
        detail: str = (
            f"item_id={info['item_id']}, column={info['column']}, "
            f"old='{info['old_value']}', new='{info['new_value']}'"
        )
        self._lbl_last_edit.configure(
            text=f"編集 ({self._edit_count}回): {detail}",
        )
        self._log_callback(
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE,
            detail,
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_ROW_CHANGE
    )
    def trv_hierarchy_row_change(self, info: dict[str, str | int]) -> None:
        """
        Summary:
            trv_hierarchy_row_change イベント受信時に並べ替え詳細を表示・記録します。
        Args:
            info: dict[str, str | int] - 並べ替え詳細辞書（item_id, parent_id, old_index, new_index）。
        Returns:
            None - 戻り値なし。
        UserAction:
            兄弟ノードD&D並べ替え確定 - 直近並べ替え内容ラベルとログが更新される。
        """
        self._reorder_count += 1
        detail: str = (
            f"item_id={info['item_id']}, parent_id='{info['parent_id']}', "
            f"{info['old_index']} -> {info['new_index']}"
        )
        self._lbl_last_reorder.configure(
            text=f"並べ替え ({self._reorder_count}回): {detail}",
        )
        self._log_callback(
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_ROW_CHANGE,
            detail,
        )
    #endregion
#endregion


#region Private Functions
def _populate_sample_tree(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
) -> None:
    """
    Summary:
        複数機器 × 基本情報・パーツS/Nの3階層サンプルデータをツリーへ投入します。
    Description:
        親・中分類ノードは readonly_parent_nodes=True により既定で編集不可となりますが、
        dev_a の value 列のみ個別設定（set_node_editor）で ENTRY 編集可能に上書きします。
        葉ノードには ENTRY / COMBOBOX_READONLY / COMBOBOX_EDITABLE / READONLY を混在配置します。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 投入先ツリー。
    Returns:
        None - 戻り値なし。
    """
    device_specs: tuple[tuple[str, str, str, str, str, str, str], ...] = (
        (
            "dev_a",
            "検査装置 A",
            "第1工場",
            "機器ノード (value=ENTRY)",
            "DEV-A-001",
            "稼働中",
            "192.168.10.11",
        ),
        (
            "dev_b",
            "検査装置 B",
            "",
            "機器ノード (READONLY)",
            "DEV-B-002",
            "保守中",
            "192.168.10.12",
        ),
    )
    for dev_id, dev_name, dev_value, dev_note, asset_code, status, ip_addr in device_specs:
        fws_treeview_hierarchy_editable_obj.insert(
            "",
            tk.END,
            iid=dev_id,
            text=dev_name,
            values=(dev_value, dev_note),
            open=True,
        )

        basic_id: str = f"{dev_id}_basic"
        fws_treeview_hierarchy_editable_obj.insert(
            dev_id,
            tk.END,
            iid=basic_id,
            text="基本情報",
            values=("", "中分類"),
            open=True,
        )

        asset_id: str = f"{dev_id}_asset"
        fws_treeview_hierarchy_editable_obj.insert(
            basic_id,
            tk.END,
            iid=asset_id,
            text="管理番号",
            values=(asset_code, "READONLY"),
        )
        fws_treeview_hierarchy_editable_obj.set_node_editor(
            asset_id,
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum.READONLY,
            column="value",
        )

        status_id: str = f"{dev_id}_status"
        fws_treeview_hierarchy_editable_obj.insert(
            basic_id,
            tk.END,
            iid=status_id,
            text="稼働状態",
            values=(status, "COMBOBOX_READONLY"),
        )
        fws_treeview_hierarchy_editable_obj.set_node_editor(
            status_id,
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum.COMBOBOX_READONLY,
            column="value",
            values=("稼働中", "保守中", "停止", "廃棄予定"),
        )

        ip_id: str = f"{dev_id}_ip"
        fws_treeview_hierarchy_editable_obj.insert(
            basic_id,
            tk.END,
            iid=ip_id,
            text="IPアドレス",
            values=(ip_addr, "ENTRY"),
        )
        fws_treeview_hierarchy_editable_obj.set_node_editor(
            ip_id,
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum.ENTRY,
            column="value",
        )

        parts_id: str = f"{dev_id}_parts"
        fws_treeview_hierarchy_editable_obj.insert(
            dev_id,
            tk.END,
            iid=parts_id,
            text="パーツS/N",
            values=("", "D&D可 (既定)"),
            open=True,
        )
        fws_treeview_hierarchy_editable_obj.set_sibling_drag_enabled(parts_id, True)

        part_specs: tuple[tuple[str, str, str, str], ...] = (
            ("cpu", "CPUボード", "SN-CPU-101", "Rev.A"),
            ("sensor", "光学センサー", "SN-SNS-204", "Rev.B"),
            ("power", "電源ユニット", "SN-PWR-309", "Rev.A"),
        )
        for suffix, label, serial, rev in part_specs:
            part_id: str = f"{dev_id}_part_{suffix}"
            fws_treeview_hierarchy_editable_obj.insert(
                parts_id,
                tk.END,
                iid=part_id,
                text=label,
                values=(serial, rev),
            )
            fws_treeview_hierarchy_editable_obj.set_node_editor(
                part_id,
                fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum.COMBOBOX_EDITABLE,
                column="note",
                values=("Rev.A", "Rev.B", "Rev.C"),
            )

    # 子ノードを持つ親ノードでも個別指定（set_node_editor）による編集可能セルの挙動を確認できるようにする
    fws_treeview_hierarchy_editable_obj.set_node_editor(
        "dev_a",
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum.ENTRY,
        column="value",
    )


def _set_all_open_state(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
    is_open: bool,
) -> None:
    """
    Summary:
        ツリー内の全親ノードの展開・折りたたみ状態を一括変更します。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 対象ツリー。
        is_open: bool - 展開する場合は True、折りたたむ場合は False。
    Returns:
        None - 戻り値なし。
    """
    stack: list[str] = list(fws_treeview_hierarchy_editable_obj.get_children(""))
    while stack:
        node_id: str = stack.pop()
        children: tuple[str, ...] = fws_treeview_hierarchy_editable_obj.get_children(node_id)
        if children:
            fws_treeview_hierarchy_editable_obj.item(node_id, open=is_open)
            stack.extend(children)


def _toggle_tree_column_edit(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
    allow_tree_var: tk.BooleanVar,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        #0 ツリー列の編集許可フラグを切り替えます。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 対象ツリー。
        allow_tree_var: tk.BooleanVar - チェック状態変数。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = allow_tree_var.get()
    fws_treeview_hierarchy_editable_obj.allow_tree_column_edit = enabled
    log_callback("設定変更", f"allow_tree_column_edit={enabled}")


def _toggle_global_sibling_drag(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
    drag_all_var: tk.BooleanVar,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        全階層に対する兄弟 D&D 並べ替えの既定有効状態を切り替えます。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 対象ツリー。
        drag_all_var: tk.BooleanVar - チェック状態変数。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = drag_all_var.get()
    fws_treeview_hierarchy_editable_obj.enable_sibling_drag = enabled
    log_callback("設定変更", f"enable_sibling_drag={enabled}（パーツS/N配下は常に個別許可）")


def _commit_tree_edit(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        編集中セルがあれば確定してエディタを閉じます。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 対象ツリー。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_treeview_hierarchy_editable_obj.commit_edit()
    log_callback("編集確定", "commit_edit() を実行しました。")


def _refresh_tree_theme(
    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ),
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        D&D インジケータの色を現在のカラーモードへ同期します。
    Args:
        fws_treeview_hierarchy_editable_obj: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable - 対象ツリー。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_treeview_hierarchy_editable_obj.refresh_theme()
    log_callback("テーマ同期", "refresh_theme() を実行しました。")
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTreeviewHierarchyEditable の単体動作確認ステージを構築します。
    Description:
        3階層ツリーサンプル、エディタ切替・兄弟D&D操作パネル、
        および trv_hierarchy_cell_change / trv_hierarchy_row_change 表示領域を構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(demo_frame, log_callback)
        # -> None
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(3, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "ダブルクリック / F2 / Return でセル編集、Tab / Shift+Tab で展開中の編集可能セルを連続移動します。"
            "行ダブルクリックでは自動開閉せず、▶/▼ インジケータまたは左右キーで開閉します。"
            "既定では「パーツS/N」配下のみ同一親内ドラッグ並べ替えが可能です。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 6), sticky=tk.W)

    frm_controls: ttk.Frame = ttk.Frame(frm_root)
    frm_controls.grid(row=1, column=0, pady=(0, 6), sticky=tk.EW)

    frm_status: ttk.Frame = ttk.Frame(frm_root)
    frm_status.grid(row=2, column=0, pady=(0, 8), sticky=tk.EW)
    frm_status.columnconfigure(0, weight=1)
    frm_status.columnconfigure(1, weight=1)

    lbl_last_edit: ttk.Label = ttk.Label(frm_status, text="編集 (0回): なし")
    lbl_last_edit.grid(row=0, column=0, padx=(0, 12), sticky=tk.W)

    lbl_last_reorder: ttk.Label = ttk.Label(frm_status, text="並べ替え (0回): なし")
    lbl_last_reorder.grid(row=0, column=1, sticky=tk.W)

    fws_treeview_hierarchy_editable_obj: (
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
    ) = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable(
        frm_root,
        columns=("value", "note"),
        editable_columns=("value", "note"),
        allow_tree_column_edit=False,
        readonly_parent_nodes=True,
        enable_sibling_drag=False,
        height=12,
    )
    fws_treeview_hierarchy_editable_obj.heading("#0", text="項目ツリー (#0)")
    fws_treeview_hierarchy_editable_obj.heading("value", text="値 (value)")
    fws_treeview_hierarchy_editable_obj.heading("note", text="備考・種別 (note)")
    fws_treeview_hierarchy_editable_obj.column("#0", width=210, anchor=tk.W)
    fws_treeview_hierarchy_editable_obj.column("value", width=180, anchor=tk.W)
    fws_treeview_hierarchy_editable_obj.column("note", width=160, anchor=tk.W)
    fws_treeview_hierarchy_editable_obj.grid(row=3, column=0, sticky=tk.NSEW)

    _populate_sample_tree(fws_treeview_hierarchy_editable_obj)

    allow_tree_var: tk.BooleanVar = tk.BooleanVar(value=False)
    chk_allow_tree: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls,
        text="#0 編集許可",
        variable=allow_tree_var,
        command=partial(
            _toggle_tree_column_edit,
            fws_treeview_hierarchy_editable_obj,
            allow_tree_var,
            log_callback,
        ),
    )
    chk_allow_tree.pack(side=tk.LEFT, padx=(0, 10))

    drag_all_var: tk.BooleanVar = tk.BooleanVar(value=False)
    chk_drag_all: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls,
        text="兄弟D&D有効化（全階層）",
        variable=drag_all_var,
        command=partial(
            _toggle_global_sibling_drag,
            fws_treeview_hierarchy_editable_obj,
            drag_all_var,
            log_callback,
        ),
    )
    chk_drag_all.pack(side=tk.LEFT, padx=(0, 12))

    btn_expand_all: ttk.Button = ttk.Button(
        frm_controls,
        text="全展開",
        command=partial(_set_all_open_state, fws_treeview_hierarchy_editable_obj, True),
    )
    btn_expand_all.pack(side=tk.LEFT, padx=(0, 6))

    btn_collapse_all: ttk.Button = ttk.Button(
        frm_controls,
        text="全折りたたみ",
        command=partial(_set_all_open_state, fws_treeview_hierarchy_editable_obj, False),
    )
    btn_collapse_all.pack(side=tk.LEFT, padx=(0, 6))

    btn_commit_edit: ttk.Button = ttk.Button(
        frm_controls,
        text="編集確定",
        command=partial(_commit_tree_edit, fws_treeview_hierarchy_editable_obj, log_callback),
    )
    btn_commit_edit.pack(side=tk.LEFT, padx=(0, 6))

    btn_refresh_theme: ttk.Button = ttk.Button(
        frm_controls,
        text="テーマ色同期",
        command=partial(_refresh_tree_theme, fws_treeview_hierarchy_editable_obj, log_callback),
    )
    btn_refresh_theme.pack(side=tk.LEFT)

    fws_treeview_demo_event_handler_obj: FwsTreeviewDemoEventHandler = (
        FwsTreeviewDemoEventHandler(lbl_last_edit, lbl_last_reorder, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(top_window, (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel)):
        top_window.set_event_handler(fws_treeview_demo_event_handler_obj)
#endregion
