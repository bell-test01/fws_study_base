"""
Summary:
    マニュアルシートアプリの左ペイン（検索・操作ボタン・原本/実行シート階層ツリー）コンポーネントモジュール。
Description:
    検索入力欄、新規原本・実行コピー操作ボタン、および原本を親ノード・実行シートを子ノードとする
    階層ツリー（ttk.Treeview）をまとめた左ペイン用フレームコンポーネントを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_manual_sheet.constant import fws_types_manual_sheet
#endregion


#region classes
class FwsViewComponentManualSheetListPane(ttk.Frame):
    """
    Summary:
        検索欄・操作ボタン・原本（親）/実行シート（子）階層ツリーをまとめた左ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、インクリメンタル検索エントリー、新規原本/実行コピーボタン、
        および縦横スクロールバー付き ttk.Treeview を配置します。
        各種ユーザー操作は fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        fws_view_component_manual_sheet_list_pane_obj = FwsViewComponentManualSheetListPane(parent_pane)
        # -> <FwsViewComponentManualSheetListPane object>
    """

    EVENT_ENT_SEARCH_CHANGE: str = "ent_search_change"
    """str - デバウンス後検索キーワード変更イベント名"""
    EVENT_TRV_MANUALS_SELECT: str = "trv_manuals_select"
    """str - ツリーノード選択時の手順書ID通知イベント名"""
    EVENT_BTN_NEW_TEMPLATE_CLICK: str = "btn_new_template_click"
    """str - 新規原本ボタン押下イベント名"""
    EVENT_BTN_COPY_EXECUTION_CLICK: str = "btn_copy_execution_click"
    """str - 実行コピーボタン押下イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = 8,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            左ペインコンポーネントを生成し、ウィジェット構築・イベント登録・テーマ適用を行います。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            検索欄・操作ボタン・縦横スクロールバー付き ttk.Treeview を生成・配置した上で
            デバウンス検索等のイベントを接続し、現在カラーモードを適用します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_list_pane_obj = FwsViewComponentManualSheetListPane(parent_pane)
            # -> <FwsViewComponentManualSheetListPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._is_updating_tree: bool = False
        """bool - ツリー再構築・選択解除中の選択イベント再入防止フラグ"""
        self._fws_debouncer_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - 検索入力デバウンス制御オブジェクト"""

        self._ent_search: ttk.Entry
        """ttk.Entry - 手順書検索キーワード入力欄"""
        self._btn_new_template: ttk.Button
        """ttk.Button - 新規原本ボタン"""
        self._btn_copy_execution: ttk.Button
        """ttk.Button - 実行コピーボタン"""
        self._trv_manuals: ttk.Treeview
        """ttk.Treeview - 原本（親）・実行シート（子）の階層一覧ツリー"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            検索欄・操作ボタン・原本/実行シート階層一覧ツリーとスクロールバーを生成・配置します。
        Description:
            検索ラベル・検索エントリー・新規原本/実行コピーボタン行・専用サブフレーム内ツリーを
            上から順に配置し、attach_scrollbars の (0, 0) 前提を満たしつつツリー領域のみ伸縮させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        lbl_search: ttk.Label = ttk.Label(self, text="検索")
        lbl_search.grid(row=0, column=0, sticky=tk.W)

        self._ent_search = ttk.Entry(self)
        self._ent_search.grid(row=1, column=0, sticky=tk.EW, pady=(2, 8))

        frm_buttons: ttk.Frame = ttk.Frame(self)
        frm_buttons.grid(row=2, column=0, sticky=tk.EW, pady=(0, 8))
        frm_buttons.columnconfigure(0, weight=1)
        frm_buttons.columnconfigure(1, weight=1)

        self._btn_new_template = ttk.Button(frm_buttons, text="新規原本")
        self._btn_new_template.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))

        self._btn_copy_execution = ttk.Button(frm_buttons, text="実行コピー")
        self._btn_copy_execution.grid(row=0, column=1, sticky=tk.EW, padx=(4, 0))

        # attach_scrollbars は本体が (row=0, column=0) にある前提のため専用サブフレーム内へツリーを配置する
        self.rowconfigure(3, weight=1)
        frm_tree: ttk.Frame = ttk.Frame(self)
        frm_tree.grid(row=3, column=0, sticky=tk.NSEW)
        frm_tree.columnconfigure(0, weight=1)
        frm_tree.rowconfigure(0, weight=1)

        self._trv_manuals = ttk.Treeview(
            frm_tree,
            show="tree headings",
            selectmode="browse",
        )
        self._trv_manuals.heading("#0", text="手順書一覧", anchor=tk.W)
        self._trv_manuals.column("#0", width=220, minwidth=140, stretch=True)

        self._trv_manuals.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(frm_tree, self._trv_manuals)

    def _bind_events(self) -> None:
        """
        Summary:
            検索入力デバウンス・操作ボタン・ツリー選択イベントを接続します。
        Description:
            無名 lambda を使わず、名前付き内部ハンドラ経由で emit_event() を送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_debouncer_obj = fws_gui_util_widget.bind_debounced_entry(
            self._ent_search,
            self._on_search_debounced,
        )
        self._btn_new_template.configure(command=self._on_new_template_click)
        self._btn_copy_execution.configure(command=self._on_copy_execution_click)
        self._trv_manuals.bind("<<TreeviewSelect>>", self._on_tree_select)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_manual_tree(
        self,
        nodes: list[fws_types_manual_sheet.FwsManualSheetTreeNode],
        selected_manual_id: str,
    ) -> None:
        """
        Summary:
            原本・実行シートの階層ツリーを再構築し、展開状態と選択状態を反映します。
        Description:
            再構築前に現在開かれている親ノード ID を記憶し、ノード再挿入時に
            should_expand または既展開状態を復元します。
            selected_manual_id がツリー内に存在する場合は親を展開した上で選択・可視化します。
        Args:
            nodes: list[fws_types_manual_sheet.FwsManualSheetTreeNode] - 表示する原本ノード一覧。
            selected_manual_id: str - 再選択する手順書ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_list_pane_obj.set_manual_tree(nodes, "")
            # -> None
        """
        # 再構築中の selection_set / delete により <<TreeviewSelect>> が誤発火しないようガードする
        self._is_updating_tree = True
        try:
            expanded_ids: set[str] = {
                iid
                for iid in self._trv_manuals.get_children("")
                if self._trv_manuals.item(iid, "open")
            }
            fws_gui_util_widget.clear_treeview(self._trv_manuals)

            for node in nodes:
                parent_id: str = node["manual_id"]
                self._trv_manuals.insert(
                    "",
                    tk.END,
                    iid=parent_id,
                    text=node["title"],
                    open=node["should_expand"] or parent_id in expanded_ids,
                )
                for exec_row in node["executions"]:
                    self._trv_manuals.insert(
                        parent_id,
                        tk.END,
                        iid=exec_row["manual_id"],
                        text=exec_row["title"],
                    )

            if selected_manual_id and self._trv_manuals.exists(selected_manual_id):
                parent_iid: str = self._trv_manuals.parent(selected_manual_id)
                if parent_iid:
                    self._trv_manuals.item(parent_iid, open=True)
                self._trv_manuals.selection_set(selected_manual_id)
                self._trv_manuals.see(selected_manual_id)
        finally:
            self._is_updating_tree = False

    def get_search_keyword(self) -> str:
        """
        Summary:
            現在の検索入力欄の文字列を取得します。
        Description:
            検索エントリーの値をそのまま返却します。
        Args:
            なし
        Returns:
            str - 検索キーワード文字列。
        Example:
            keyword = fws_view_component_manual_sheet_list_pane_obj.get_search_keyword()
            # -> ''
        """
        return self._ent_search.get()

    def get_selected_manual_id(self) -> str:
        """
        Summary:
            ツリーで現在選択されている手順書IDを取得します。
        Description:
            単一選択中の iid を返却します。未選択の場合は空文字を返します。
        Args:
            なし
        Returns:
            str - 選択中の手順書ID（未選択時は空文字）。
        Example:
            manual_id = fws_view_component_manual_sheet_list_pane_obj.get_selected_manual_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._trv_manuals.selection()
        if not selection:
            return ""
        return selection[0]
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            ツリーの選択状態およびフォーカスを安全に解除します。
        Description:
            再入防止ガードを有効にした状態で選択解除を行い、
            <<TreeviewSelect>> の意図しない通知を抑止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_list_pane_obj.clear_selection()
            # -> None
        """
        self._is_updating_tree = True
        try:
            selection: tuple[str, ...] = self._trv_manuals.selection()
            if selection:
                self._trv_manuals.selection_remove(*selection)
            self._trv_manuals.focus("")
        finally:
            self._is_updating_tree = False
    #endregion

    #region Private Methods
    def _on_search_debounced(self, keyword: str) -> None:
        """
        Summary:
            デバウンス確定後の検索キーワードを所属ウィンドウへイベント通知します。
        Description:
            bind_debounced_entry 経由で呼び出され、EVENT_ENT_SEARCH_CHANGE イベントを発火します。
        Args:
            keyword: str - 検索入力欄の現在文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENT_SEARCH_CHANGE, keyword)

    def _on_new_template_click(self) -> None:
        """
        Summary:
            新規原本ボタン押下を所属ウィンドウへイベント通知します。
        Description:
            EVENT_BTN_NEW_TEMPLATE_CLICK イベントを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_NEW_TEMPLATE_CLICK)

    def _on_copy_execution_click(self) -> None:
        """
        Summary:
            実行コピーボタン押下を所属ウィンドウへイベント通知します。
        Description:
            EVENT_BTN_COPY_EXECUTION_CLICK イベントを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_COPY_EXECUTION_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            ツリー選択変更時に選択された手順書IDを所属ウィンドウへイベント通知します。
        Description:
            ツリー更新ガード中は無視し、有効な選択がある場合のみ EVENT_TRV_MANUALS_SELECT を発火します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_manual_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_MANUALS_SELECT, selected_id)
    #endregion
#endregion
