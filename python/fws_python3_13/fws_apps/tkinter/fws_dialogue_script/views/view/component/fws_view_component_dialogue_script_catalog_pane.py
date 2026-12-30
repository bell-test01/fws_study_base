"""
Summary:
    ダイアログスクリプトツールの左上ペイン（台本一覧・検索）コンポーネントモジュール。
Description:
    台本のキーワード検索（デバウンス・Enter即時）、カテゴリ絞り込み、台本一覧テーブル、
    および新規台本・実行開始・複製・削除操作ボタンを提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_treeview_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsViewComponentDialogueScriptCatalogPane(ttk.Frame):
    """
    Summary:
        台本検索バー・台本一覧テーブル・操作ボタンをまとめた左上ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、台本の検索・選択および新規作成・実行開始・複製・削除操作を
        fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        pane = FwsViewComponentDialogueScriptCatalogPane(parent_pane)
        # -> <FwsViewComponentDialogueScriptCatalogPane object>
    """

    EVENT_BTN_SCRIPT_SEARCH_CLICK: str = "btn_script_search_click"
    """str - 台本検索実行イベント名"""

    EVENT_ENT_SCRIPT_KEYWORD_CHANGE: str = "ent_script_keyword_change"
    """str - 台本キーワードデバウンス検索イベント名"""

    EVENT_BTN_SCRIPT_SEARCH_CLEAR_CLICK: str = "btn_script_search_clear_click"
    """str - 台本検索クリアボタン押下イベント名"""

    EVENT_TRV_SCRIPTS_SELECT: str = "trv_scripts_select"
    """str - 台本一覧行選択イベント名"""

    EVENT_BTN_SCRIPT_NEW_CLICK: str = "btn_script_new_click"
    """str - 新規台本ボタン押下イベント名"""

    EVENT_BTN_SCRIPT_START_SESSION_CLICK: str = "btn_script_start_session_click"
    """str - 選択台本から実行開始ボタン押下イベント名"""

    EVENT_BTN_SCRIPT_DUPLICATE_CLICK: str = "btn_script_duplicate_click"
    """str - 台本複製ボタン押下イベント名"""

    EVENT_BTN_SCRIPT_DELETE_CLICK: str = "btn_script_delete_click"
    """str - 台本削除ボタン押下イベント名"""

    _COLUMNS: tuple[str, ...] = ("category", "usage_label", "title", "step_count")
    """tuple[str, ...] - 台本一覧テーブルの列ID定義"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = 6,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            台本一覧ペインを生成し、ウィジェット構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            pane = FwsViewComponentDialogueScriptCatalogPane(parent_pane)
            # -> <FwsViewComponentDialogueScriptCatalogPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の再入防止フラグ"""
        self._category_candidates: list[str] = [""]
        """list[str] - 検索用カテゴリ候補一覧（先頭空文字は全件対象）"""
        self._keyword_debouncer: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - キーワード入力デバウンス制御"""

        self._ent_keyword: ttk.Entry
        """ttk.Entry - キーワード検索欄"""
        self._cmb_category: ttk.Combobox
        """ttk.Combobox - カテゴリ絞り込みコンボボックス"""
        self._btn_search: ttk.Button
        """ttk.Button - 検索ボタン"""
        self._btn_clear: ttk.Button
        """ttk.Button - 検索条件クリアボタン"""
        self._lbl_count: ttk.Label
        """ttk.Label - 表示件数ラベル"""
        self._trv_scripts: fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 台本一覧テーブル"""
        self._btn_new: ttk.Button
        """ttk.Button - 新規台本ボタン"""
        self._btn_start: ttk.Button
        """ttk.Button - 実行開始ボタン"""
        self._btn_duplicate: ttk.Button
        """ttk.Button - 複製ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            ヘッダ・検索バー・台本一覧テーブル・操作ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 4))
        frm_header.columnconfigure(0, weight=1)

        lbl_title: ttk.Label = ttk.Label(frm_header, text="台本一覧（テンプレート）")
        lbl_title.grid(row=0, column=0, sticky=tk.W)

        self._lbl_count = ttk.Label(frm_header, text="0件")
        self._lbl_count.grid(row=0, column=1, sticky=tk.E)

        frm_search: ttk.Frame = ttk.Frame(self)
        frm_search.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))
        frm_search.columnconfigure(1, weight=1)

        lbl_kw: ttk.Label = ttk.Label(frm_search, text="検索")
        lbl_kw.grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3))

        self._ent_keyword = ttk.Entry(frm_search)
        self._ent_keyword.grid(row=0, column=1, sticky=tk.EW, padx=(0, 4), pady=(0, 3))

        self._btn_search = ttk.Button(frm_search, text="検索", width=5)
        self._btn_search.grid(row=0, column=2, padx=(0, 2), pady=(0, 3))

        self._btn_clear = ttk.Button(frm_search, text="クリア", width=6)
        self._btn_clear.grid(row=0, column=3, pady=(0, 3))

        lbl_cat: ttk.Label = ttk.Label(frm_search, text="分類")
        lbl_cat.grid(row=1, column=0, sticky=tk.W, padx=(0, 4))

        self._cmb_category = ttk.Combobox(frm_search, values=self._category_candidates)
        self._cmb_category.grid(row=1, column=1, columnspan=3, sticky=tk.EW)

        self.rowconfigure(2, weight=1)
        self._trv_scripts = fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            self,
            editable_columns=(),
            enable_sort=True,
            enable_row_drag=False,
            columns=self._COLUMNS,
            show="headings",
            selectmode="browse",
        )
        self._trv_scripts.heading("category", text="カテゴリ", anchor=tk.W)
        self._trv_scripts.heading("usage_label", text="用途", anchor=tk.CENTER)
        self._trv_scripts.heading("title", text="台本名", anchor=tk.W)
        self._trv_scripts.heading("step_count", text="行数", anchor=tk.CENTER)

        self._trv_scripts.column("category", width=76, minwidth=55, stretch=False, anchor=tk.W)
        self._trv_scripts.column("usage_label", width=44, minwidth=38, stretch=False, anchor=tk.CENTER)
        self._trv_scripts.column("title", width=155, minwidth=90, stretch=True, anchor=tk.W)
        self._trv_scripts.column("step_count", width=42, minwidth=36, stretch=False, anchor=tk.CENTER)
        self._trv_scripts.grid(row=2, column=0, sticky=tk.NSEW, pady=(0, 4))

        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.grid(row=3, column=0, sticky=tk.EW)
        frm_actions.columnconfigure(0, weight=1)
        frm_actions.columnconfigure(1, weight=1)
        frm_actions.columnconfigure(2, weight=1)
        frm_actions.columnconfigure(3, weight=1)

        self._btn_new = ttk.Button(frm_actions, text="新規台本")
        self._btn_new.grid(row=0, column=0, sticky=tk.EW, padx=(0, 2))

        self._btn_start = ttk.Button(frm_actions, text="▶ 実行開始")
        self._btn_start.grid(row=0, column=1, sticky=tk.EW, padx=2)

        self._btn_duplicate = ttk.Button(frm_actions, text="複製")
        self._btn_duplicate.grid(row=0, column=2, sticky=tk.EW, padx=2)

        self._btn_delete = ttk.Button(frm_actions, text="削除")
        self._btn_delete.grid(row=0, column=3, sticky=tk.EW, padx=(2, 0))

    def _bind_events(self) -> None:
        """
        Summary:
            検索・絞り込み・一覧選択・ボタン操作イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._keyword_debouncer = fws_gui_util_widget.bind_debounced_entry(
            self._ent_keyword,
            self._on_keyword_debounced,
            delay_ms=250,
        )
        self._ent_keyword.bind("<Return>", self._on_search_trigger)
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_category,
            self._get_category_candidates,
        )
        self._cmb_category.bind("<<ComboboxSelected>>", self._on_search_trigger)
        self._cmb_category.bind("<Return>", self._on_search_trigger)

        self._btn_search.configure(command=self._on_search_click)
        self._btn_clear.configure(command=self._on_clear_click)
        self._trv_scripts.bind("<<TreeviewSelect>>", self._on_tree_select)

        self._btn_new.configure(command=self._on_new_click)
        self._btn_start.configure(command=self._on_start_click)
        self._btn_duplicate.configure(command=self._on_duplicate_click)
        self._btn_delete.configure(command=self._on_delete_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_search_criteria(self) -> fws_types_dialogue_script.FwsScriptSearchCriteria:
        """
        Summary:
            現在の台本検索条件（カテゴリ・キーワード）を取得します。
        Args:
            なし
        Returns:
            fws_types_dialogue_script.FwsScriptSearchCriteria - 検索条件辞書。
        Example:
            criteria = pane.get_search_criteria()
            # -> {'category': '', 'keyword': ''}
        """
        return {
            "category": self._cmb_category.get(),
            "keyword": self._ent_keyword.get(),
        }

    def set_search_criteria(self, category: str, keyword: str) -> None:
        """
        Summary:
            台本検索条件欄を上書き設定します。
        Args:
            category: str - カテゴリ文字列。
            keyword: str - キーワード文字列。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_search_criteria("", "")
            # -> None
        """
        self._cmb_category.set(category)
        self._ent_keyword.delete(0, tk.END)
        self._ent_keyword.insert(0, keyword)

    def set_category_candidates(self, categories: list[str]) -> None:
        """
        Summary:
            検索用カテゴリコンボボックスの候補一覧を更新します。
        Args:
            categories: list[str] - カテゴリ候補一覧。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_category_candidates(["障害対応", "保守作業"])
            # -> None
        """
        self._category_candidates = [""] + list(categories)
        self._cmb_category.configure(values=self._category_candidates)

    def set_scripts(
        self,
        records: list[fws_types_dialogue_script.FwsScriptRecord],
        selected_script_id: str = "",
    ) -> None:
        """
        Summary:
            台本一覧テーブルを再構築し、件数表示および選択状態を更新します。
        Args:
            records: list[fws_types_dialogue_script.FwsScriptRecord] - 表示対象台本一覧。
            selected_script_id: str - 再選択する台本ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_scripts(records, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_scripts)
            for index, record in enumerate(records):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                usage_label: str = fws_const_dialogue_script.USAGE_TYPE_LABELS.get(
                    record["usage_type"],
                    record["usage_type"],
                )
                self._trv_scripts.insert(
                    "",
                    tk.END,
                    iid=record["script_id"],
                    values=(
                        record["category"],
                        usage_label,
                        record["title"],
                        record["step_count"],
                    ),
                    tags=(row_tag,),
                )
            self._lbl_count.configure(text=f"{len(records)}件")
            if selected_script_id and self._trv_scripts.exists(selected_script_id):
                self._trv_scripts.selection_set(selected_script_id)
                self._trv_scripts.see(selected_script_id)
        finally:
            self._is_updating_tree = False

    def get_selected_script_id(self) -> str:
        """
        Summary:
            現在選択中の台本IDを返却します（未選択時は空文字）。
        Args:
            なし
        Returns:
            str - 選択中台本ID。
        Example:
            script_id = pane.get_selected_script_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._trv_scripts.selection()
        return selection[0] if selection else ""
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            台本一覧テーブルの選択状態を安全に解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_selection()
            # -> None
        """
        self._is_updating_tree = True
        try:
            selection: tuple[str, ...] = self._trv_scripts.selection()
            if selection:
                self._trv_scripts.selection_remove(*selection)
            self._trv_scripts.focus("")
        finally:
            self._is_updating_tree = False
    #endregion

    #region Private Methods
    def _get_category_candidates(self) -> list[str]:
        """
        Summary:
            カテゴリ候補絞り込み用のリストを返却します。
        Args:
            なし
        Returns:
            list[str] - カテゴリ候補一覧。
        """
        return self._category_candidates

    def _on_keyword_debounced(self, _text: str) -> None:
        """
        Summary:
            キーワード入力のデバウンス確定を通知します。
        Args:
            _text: str - 入力文字列（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENT_SCRIPT_KEYWORD_CHANGE)

    def _on_search_trigger(self, _event: tk.Event) -> None:
        """
        Summary:
            Enter押下またはカテゴリ選択時の検索実行を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_SEARCH_CLICK)

    def _on_search_click(self) -> None:
        """
        Summary:
            検索ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_SEARCH_CLICK)

    def _on_clear_click(self) -> None:
        """
        Summary:
            クリアボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_SEARCH_CLEAR_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            台本行選択時に台本IDを通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_script_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_SCRIPTS_SELECT, selected_id)

    def _on_new_click(self) -> None:
        """
        Summary:
            新規台本ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_NEW_CLICK)

    def _on_start_click(self) -> None:
        """
        Summary:
            実行開始ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_START_SESSION_CLICK)

    def _on_duplicate_click(self) -> None:
        """
        Summary:
            複製ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_DUPLICATE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SCRIPT_DELETE_CLICK)
    #endregion
#endregion
