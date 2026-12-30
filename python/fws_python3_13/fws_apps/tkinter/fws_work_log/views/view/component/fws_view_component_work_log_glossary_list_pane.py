"""
Summary:
    行動記録ツールの用語集タブ右ペイン（検索バー・用語一覧テーブル）コンポーネントモジュール。
Description:
    スペース区切りANDキーワード検索欄（デバウンス検索・Enter即時検索対応）、
    業務・タイミングの絞り込みコンボボックス、および業務・タイミング・用語・説明を並べて表示する
    ソート・スクロール対応一覧テーブル（FwsTreeviewEditable）をまとめた右ペイン用フレームを提供します。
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

from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsViewComponentWorkLogGlossaryListPane(ttk.Frame):
    """
    Summary:
        スペース区切りAND検索・業務/タイミング絞り込みバーと用語一覧テーブルをまとめた右ペインクラス。
    Description:
        ttk.Frame を継承し、キーワード入力欄（スペース区切りAND検索）、業務・タイミングコンボボックス、
        検索／クリアボタン、件数表示、および4列構成テーブル（FwsTreeviewEditable）を配置します。
        各種ユーザー操作は fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        fws_view_component_work_log_glossary_list_pane_obj = (
            FwsViewComponentWorkLogGlossaryListPane(parent_pane)
        )
        # -> <FwsViewComponentWorkLogGlossaryListPane object>
    """

    EVENT_BTN_GLOSSARY_SEARCH_CLICK: str = "btn_glossary_search_click"
    """str - 用語検索実行（ボタン押下・Enter・選択変更）通知イベント名"""

    EVENT_ENT_GLOSSARY_KEYWORD_CHANGE: str = "ent_glossary_keyword_change"
    """str - 用語キーワード欄デバウンス確定時の検索通知イベント名"""

    EVENT_BTN_GLOSSARY_SEARCH_CLEAR_CLICK: str = "btn_glossary_search_clear_click"
    """str - 用語検索条件クリアボタン押下イベント名"""

    EVENT_TRV_GLOSSARY_SELECT: str = "trv_glossary_select"
    """str - 用語一覧テーブル行選択時の用語ID通知イベント名"""

    _COLUMNS: tuple[str, ...] = ("work_category", "timing", "term", "description")
    """tuple[str, ...] - 用語一覧テーブルの列ID定義"""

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
            用語集検索バーおよび一覧ペインを生成し、ウィジェット構築・イベント登録・テーマ適用を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_list_pane_obj = (
                FwsViewComponentWorkLogGlossaryListPane(parent_pane)
            )
            # -> <FwsViewComponentWorkLogGlossaryListPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の選択イベント再入防止フラグ"""
        self._search_work_category_candidates: list[str] = [""]
        """list[str] - 検索用業務コンボボックスの候補一覧（先頭空文字は全件対象）"""
        self._search_timing_candidates: list[str] = [""]
        """list[str] - 検索用タイミングコンボボックスの候補一覧（先頭空文字は全件対象）"""
        self._fws_debouncer_keyword_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - キーワード入力デバウンス制御オブジェクト"""

        self._ent_keyword: ttk.Entry
        """ttk.Entry - スペース区切りAND検索用キーワード入力欄"""
        self._cmb_work_category: ttk.Combobox
        """ttk.Combobox - 業務絞り込みコンボボックス"""
        self._cmb_timing: ttk.Combobox
        """ttk.Combobox - タイミング絞り込みコンボボックス"""
        self._btn_search: ttk.Button
        """ttk.Button - 検索実行ボタン"""
        self._btn_search_clear: ttk.Button
        """ttk.Button - 検索条件クリアボタン"""
        self._lbl_count: ttk.Label
        """ttk.Label - 現在の表示件数ラベル"""
        self._fws_treeview_editable_glossary_obj: (
            fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        )
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 用語一覧テーブル"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            キーワード／業務／タイミング検索エリア・件数表示行・用語一覧テーブルを生成して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_search: ttk.Frame = ttk.Frame(self)
        frm_search.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))
        frm_search.columnconfigure(1, weight=1)

        lbl_keyword: ttk.Label = ttk.Label(frm_search, text="キーワード")
        lbl_keyword.grid(row=0, column=0, sticky=tk.W, padx=(0, 6), pady=(0, 4))

        self._ent_keyword = ttk.Entry(frm_search)
        self._ent_keyword.grid(row=0, column=1, sticky=tk.EW, padx=(0, 6), pady=(0, 4))

        frm_search_buttons: ttk.Frame = ttk.Frame(frm_search)
        frm_search_buttons.grid(row=0, column=2, sticky=tk.E, pady=(0, 4))

        self._btn_search = ttk.Button(frm_search_buttons, text="検索", width=8)
        self._btn_search.grid(row=0, column=0, padx=(0, 4))

        self._btn_search_clear = ttk.Button(frm_search_buttons, text="クリア", width=8)
        self._btn_search_clear.grid(row=0, column=1)

        lbl_filter: ttk.Label = ttk.Label(frm_search, text="業務・場面")
        lbl_filter.grid(row=1, column=0, sticky=tk.W, padx=(0, 6))

        frm_filters: ttk.Frame = ttk.Frame(frm_search)
        frm_filters.grid(row=1, column=1, columnspan=2, sticky=tk.EW)
        frm_filters.columnconfigure(1, weight=1)
        frm_filters.columnconfigure(3, weight=1)

        lbl_cat: ttk.Label = ttk.Label(frm_filters, text="業務:")
        lbl_cat.grid(row=0, column=0, sticky=tk.W, padx=(0, 4))

        self._cmb_work_category = ttk.Combobox(
            frm_filters,
            values=self._search_work_category_candidates,
        )
        self._cmb_work_category.grid(row=0, column=1, sticky=tk.EW, padx=(0, 8))

        lbl_timing: ttk.Label = ttk.Label(frm_filters, text="タイミング:")
        lbl_timing.grid(row=0, column=2, sticky=tk.W, padx=(0, 4))

        self._cmb_timing = ttk.Combobox(
            frm_filters,
            values=self._search_timing_candidates,
        )
        self._cmb_timing.grid(row=0, column=3, sticky=tk.EW)

        lbl_hint: ttk.Label = ttk.Label(
            frm_search,
            text="※ スペース区切りで全項目をAND検索",
        )
        lbl_hint.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(2, 0))

        frm_list_header: ttk.Frame = ttk.Frame(self)
        frm_list_header.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))
        frm_list_header.columnconfigure(0, weight=1)

        lbl_list_title: ttk.Label = ttk.Label(
            frm_list_header,
            text="用語一覧",
        )
        lbl_list_title.grid(row=0, column=0, sticky=tk.W)

        self._lbl_count = ttk.Label(frm_list_header, text="表示件数: 0件")
        self._lbl_count.grid(row=0, column=1, sticky=tk.E)

        self.rowconfigure(2, weight=1)
        # 誤編集防止のため一覧上での直接セル編集は無効とし、ソート・スクロール機能を活用する
        self._fws_treeview_editable_glossary_obj = (
            fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
                self,
                editable_columns=(),
                enable_sort=True,
                enable_row_drag=False,
                columns=self._COLUMNS,
                show="headings",
                selectmode="browse",
            )
        )
        self._fws_treeview_editable_glossary_obj.heading("work_category", text="業務", anchor=tk.W)
        self._fws_treeview_editable_glossary_obj.heading("timing", text="タイミング", anchor=tk.W)
        self._fws_treeview_editable_glossary_obj.heading(
            "term",
            text="用語・言葉",
            anchor=tk.W,
        )
        self._fws_treeview_editable_glossary_obj.heading(
            "description",
            text="説明・メモ",
            anchor=tk.W,
        )

        self._fws_treeview_editable_glossary_obj.column(
            "work_category",
            width=85,
            minwidth=65,
            stretch=False,
            anchor=tk.W,
        )
        self._fws_treeview_editable_glossary_obj.column(
            "timing",
            width=85,
            minwidth=65,
            stretch=False,
            anchor=tk.W,
        )
        self._fws_treeview_editable_glossary_obj.column(
            "term",
            width=115,
            minwidth=80,
            stretch=False,
            anchor=tk.W,
        )
        self._fws_treeview_editable_glossary_obj.column(
            "description",
            width=180,
            minwidth=110,
            stretch=True,
            anchor=tk.W,
        )
        self._fws_treeview_editable_glossary_obj.grid(row=2, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            キーワードデバウンス検索・Enter即時検索・業務/タイミング絞り込み・一覧行選択を接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_debouncer_keyword_obj = fws_gui_util_widget.bind_debounced_entry(
            self._ent_keyword,
            self._on_keyword_debounced,
        )
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_work_category,
            self._get_search_work_category_candidates,
        )
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_timing,
            self._get_search_timing_candidates,
        )
        self._ent_keyword.bind("<Return>", self._on_search_trigger)
        self._cmb_work_category.bind("<<ComboboxSelected>>", self._on_search_trigger)
        self._cmb_work_category.bind("<Return>", self._on_search_trigger)
        self._cmb_timing.bind("<<ComboboxSelected>>", self._on_search_trigger)
        self._cmb_timing.bind("<Return>", self._on_search_trigger)

        self._btn_search.configure(command=self._on_search_click)
        self._btn_search_clear.configure(command=self._on_search_clear_click)
        self._fws_treeview_editable_glossary_obj.bind("<<TreeviewSelect>>", self._on_tree_select)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_search_criteria(self) -> fws_types_work_log.FwsGlossarySearchCriteria:
        """
        Summary:
            検索バーの現在入力値（業務・タイミング・キーワード）を取得します。
        Args:
            なし
        Returns:
            fws_types_work_log.FwsGlossarySearchCriteria - 現在の検索条件辞書。
        Example:
            criteria = fws_view_component_work_log_glossary_list_pane_obj.get_search_criteria()
            # -> {'work_category': '', 'timing': '', 'keyword': ''}
        """
        return {
            "work_category": self._cmb_work_category.get(),
            "timing": self._cmb_timing.get(),
            "keyword": self._ent_keyword.get(),
        }

    def set_search_criteria(
        self,
        work_category: str,
        timing: str,
        keyword: str,
    ) -> None:
        """
        Summary:
            検索条件の各入力欄を指定値へ設定します。
        Args:
            work_category: str - 設定する業務文字列。
            timing: str - 設定するタイミング文字列。
            keyword: str - 設定するキーワード文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_list_pane_obj.set_search_criteria("", "", "")
            # -> None
        """
        self._fws_debouncer_keyword_obj.cancel()
        self._cmb_work_category.set(work_category)
        self._cmb_timing.set(timing)
        self._ent_keyword.delete(0, tk.END)
        self._ent_keyword.insert(0, keyword)

    def set_candidates(
        self,
        work_categories: list[str],
        timings: list[str],
    ) -> None:
        """
        Summary:
            検索用業務・タイミングコンボボックスの候補一覧を更新します。
        Args:
            work_categories: list[str] - 業務候補一覧。
            timings: list[str] - タイミング候補一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_list_pane_obj.set_candidates(
                ["障害対応"], ["一次切り分け"]
            )
            # -> None
        """
        self._search_work_category_candidates = [""] + list(work_categories)
        self._search_timing_candidates = [""] + list(timings)
        self._cmb_work_category.configure(values=self._search_work_category_candidates)
        self._cmb_timing.configure(values=self._search_timing_candidates)

    def set_glossary_entries(
        self,
        records: list[fws_types_work_log.FwsGlossaryRecord],
        selected_entry_id: str = "",
    ) -> None:
        """
        Summary:
            用語一覧テーブルを再構築し、件数表示と選択状態を更新します。
        Args:
            records: list[fws_types_work_log.FwsGlossaryRecord] - 表示する用語レコード一覧。
            selected_entry_id: str - 再選択する用語ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_list_pane_obj.set_glossary_entries(records, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._fws_treeview_editable_glossary_obj)
            for index, record in enumerate(records):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                single_line_desc: str = " ".join(record["description"].splitlines())
                self._fws_treeview_editable_glossary_obj.insert(
                    "",
                    tk.END,
                    iid=record["entry_id"],
                    values=(
                        record["work_category"],
                        record["timing"],
                        record["term"],
                        single_line_desc,
                    ),
                    tags=(row_tag,),
                )

            self._lbl_count.configure(text=f"表示件数: {len(records)}件")
            if (
                selected_entry_id
                and self._fws_treeview_editable_glossary_obj.exists(selected_entry_id)
            ):
                self._fws_treeview_editable_glossary_obj.selection_set(selected_entry_id)
                self._fws_treeview_editable_glossary_obj.see(selected_entry_id)
        finally:
            self._is_updating_tree = False

    def get_selected_entry_id(self) -> str:
        """
        Summary:
            一覧テーブルで現在選択されている用語IDを取得します。
        Args:
            なし
        Returns:
            str - 選択中の用語ID（未選択時は空文字）。
        Example:
            entry_id = fws_view_component_work_log_glossary_list_pane_obj.get_selected_entry_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._fws_treeview_editable_glossary_obj.selection()
        if not selection:
            return ""
        return selection[0]
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            一覧テーブルの選択状態およびフォーカスを安全に解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_list_pane_obj.clear_selection()
            # -> None
        """
        self._is_updating_tree = True
        try:
            selection: tuple[str, ...] = self._fws_treeview_editable_glossary_obj.selection()
            if selection:
                self._fws_treeview_editable_glossary_obj.selection_remove(*selection)
            self._fws_treeview_editable_glossary_obj.focus("")
        finally:
            self._is_updating_tree = False
    #endregion

    #region Private Methods
    def _get_search_work_category_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される検索用業務候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 検索用業務候補一覧。
        """
        return self._search_work_category_candidates

    def _get_search_timing_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される検索用タイミング候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 検索用タイミング候補一覧。
        """
        return self._search_timing_candidates

    def _on_keyword_debounced(self, _keyword: str) -> None:
        """
        Summary:
            デバウンス確定後のキーワード入力変更を所属ウィンドウへイベント通知します。
        Args:
            _keyword: str - キーワード入力欄の現在文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENT_GLOSSARY_KEYWORD_CHANGE)

    def _on_search_trigger(self, _event: tk.Event) -> None:
        """
        Summary:
            Enter キー押下または業務・タイミング選択時の検索要求を所属ウィンドウへ通知します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._fws_debouncer_keyword_obj.cancel()
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_SEARCH_CLICK)

    def _on_search_click(self) -> None:
        """
        Summary:
            検索ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_debouncer_keyword_obj.cancel()
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_SEARCH_CLICK)

    def _on_search_clear_click(self) -> None:
        """
        Summary:
            検索条件クリアボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_SEARCH_CLEAR_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            一覧行選択時に選択された用語IDを所属ウィンドウへイベント通知します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_entry_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_GLOSSARY_SELECT, selected_id)
    #endregion
#endregion
