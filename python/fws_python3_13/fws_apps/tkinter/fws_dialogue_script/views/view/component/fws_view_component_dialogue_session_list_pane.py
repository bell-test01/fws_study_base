"""
Summary:
    ダイアログスクリプトツールの左下ペイン（実行記録一覧・検索）コンポーネントモジュール。
Description:
    実行セッションのキーワード検索（デバウンス・Enter即時）、状態フィルタ（全て/進行中/完了/中断）、
    実行記録一覧テーブル、および空で開始・削除操作ボタンを提供します。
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
class FwsViewComponentDialogueSessionListPane(ttk.Frame):
    """
    Summary:
        実行記録検索バー・一覧テーブル・操作ボタンをまとめた左下ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、実行セッションの検索・選択・白紙開始・削除操作を
        fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        pane = FwsViewComponentDialogueSessionListPane(parent_pane)
        # -> <FwsViewComponentDialogueSessionListPane object>
    """

    EVENT_BTN_SESSION_SEARCH_CLICK: str = "btn_session_search_click"
    """str - 実行記録検索実行イベント名"""

    EVENT_ENT_SESSION_KEYWORD_CHANGE: str = "ent_session_keyword_change"
    """str - 実行記録キーワードデバウンス検索イベント名"""

    EVENT_BTN_SESSION_SEARCH_CLEAR_CLICK: str = "btn_session_search_clear_click"
    """str - 実行記録検索クリアボタン押下イベント名"""

    EVENT_TRV_SESSIONS_SELECT: str = "trv_sessions_select"
    """str - 実行記録一覧行選択イベント名"""

    EVENT_BTN_SESSION_NEW_BLANK_CLICK: str = "btn_session_new_blank_click"
    """str - 空で開始ボタン押下イベント名"""

    EVENT_BTN_SESSION_DELETE_CLICK: str = "btn_session_delete_click"
    """str - 実行記録削除ボタン押下イベント名"""

    _COLUMNS: tuple[str, ...] = (
        "status_label",
        "session_date",
        "session_time",
        "title",
        "root_script_title",
    )
    """tuple[str, ...] - 実行記録一覧テーブルの列ID定義"""

    _STATUS_FILTER_OPTIONS: tuple[str, ...] = ("全て", "進行中", "完了", "中断")
    """tuple[str, ...] - 状態フィルタ選択肢"""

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
            実行記録一覧ペインを生成し、ウィジェット構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            pane = FwsViewComponentDialogueSessionListPane(parent_pane)
            # -> <FwsViewComponentDialogueSessionListPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の再入防止フラグ"""
        self._keyword_debouncer: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - キーワード入力デバウンス制御"""

        self._ent_keyword: ttk.Entry
        """ttk.Entry - キーワード検索欄"""
        self._cmb_status: ttk.Combobox
        """ttk.Combobox - 状態絞り込みコンボボックス"""
        self._btn_search: ttk.Button
        """ttk.Button - 検索ボタン"""
        self._btn_clear: ttk.Button
        """ttk.Button - 検索条件クリアボタン"""
        self._lbl_count: ttk.Label
        """ttk.Label - 表示件数ラベル"""
        self._trv_sessions: fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 実行記録一覧テーブル"""
        self._btn_new_blank: ttk.Button
        """ttk.Button - 空で開始ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 実行記録削除ボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            ヘッダ・検索バー・実行記録一覧テーブル・操作ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 4))
        frm_header.columnconfigure(0, weight=1)

        lbl_title: ttk.Label = ttk.Label(frm_header, text="実行記録（セッション）")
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

        lbl_status: ttk.Label = ttk.Label(frm_search, text="状態")
        lbl_status.grid(row=1, column=0, sticky=tk.W, padx=(0, 4))

        self._cmb_status = ttk.Combobox(
            frm_search,
            values=self._STATUS_FILTER_OPTIONS,
            state="readonly",
        )
        self._cmb_status.set("全て")
        self._cmb_status.grid(row=1, column=1, columnspan=3, sticky=tk.EW)

        self.rowconfigure(2, weight=1)
        self._trv_sessions = fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            self,
            editable_columns=(),
            enable_sort=True,
            enable_row_drag=False,
            columns=self._COLUMNS,
            show="headings",
            selectmode="browse",
        )
        self._trv_sessions.heading("status_label", text="状態", anchor=tk.CENTER)
        self._trv_sessions.heading("session_date", text="日付", anchor=tk.CENTER)
        self._trv_sessions.heading("session_time", text="時刻", anchor=tk.CENTER)
        self._trv_sessions.heading("title", text="セッション名", anchor=tk.W)
        self._trv_sessions.heading("root_script_title", text="開始台本", anchor=tk.W)

        self._trv_sessions.column("status_label", width=50, minwidth=44, stretch=False, anchor=tk.CENTER)
        self._trv_sessions.column("session_date", width=78, minwidth=70, stretch=False, anchor=tk.CENTER)
        self._trv_sessions.column("session_time", width=46, minwidth=40, stretch=False, anchor=tk.CENTER)
        self._trv_sessions.column("title", width=130, minwidth=80, stretch=True, anchor=tk.W)
        self._trv_sessions.column("root_script_title", width=95, minwidth=65, stretch=False, anchor=tk.W)
        self._trv_sessions.grid(row=2, column=0, sticky=tk.NSEW, pady=(0, 4))

        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.grid(row=3, column=0, sticky=tk.EW)
        frm_actions.columnconfigure(0, weight=1)
        frm_actions.columnconfigure(1, weight=1)

        self._btn_new_blank = ttk.Button(frm_actions, text="空で開始")
        self._btn_new_blank.grid(row=0, column=0, sticky=tk.EW, padx=(0, 2))

        self._btn_delete = ttk.Button(frm_actions, text="削除")
        self._btn_delete.grid(row=0, column=1, sticky=tk.EW, padx=(2, 0))

    def _bind_events(self) -> None:
        """
        Summary:
            検索・状態フィルタ・一覧選択・ボタン操作イベントを接続します。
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
        self._cmb_status.bind("<<ComboboxSelected>>", self._on_search_trigger)

        self._btn_search.configure(command=self._on_search_click)
        self._btn_clear.configure(command=self._on_clear_click)
        self._trv_sessions.bind("<<TreeviewSelect>>", self._on_tree_select)

        self._btn_new_blank.configure(command=self._on_new_blank_click)
        self._btn_delete.configure(command=self._on_delete_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_search_criteria(self) -> fws_types_dialogue_script.FwsSessionSearchCriteria:
        """
        Summary:
            現在の実行記録検索条件（状態・キーワード）を取得します。
        Args:
            なし
        Returns:
            fws_types_dialogue_script.FwsSessionSearchCriteria - 検索条件辞書。
        Example:
            criteria = pane.get_search_criteria()
            # -> {'status': '', 'keyword': ''}
        """
        status_label: str = self._cmb_status.get()
        status_code: str = fws_const_dialogue_script.SESSION_STATUS_LABEL_TO_CODE.get(
            status_label,
            "",
        )
        return {
            "status": status_code,
            "keyword": self._ent_keyword.get(),
        }

    def set_search_criteria(self, status_code: str, keyword: str) -> None:
        """
        Summary:
            実行記録検索条件欄を上書き設定します。
        Args:
            status_code: str - 状態コード（空文字時は '全て'）。
            keyword: str - キーワード文字列。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_search_criteria("", "")
            # -> None
        """
        status_label: str = fws_const_dialogue_script.SESSION_STATUS_LABELS.get(
            status_code,
            "全て",
        )
        self._cmb_status.set(status_label)
        self._ent_keyword.delete(0, tk.END)
        self._ent_keyword.insert(0, keyword)

    def set_sessions(
        self,
        records: list[fws_types_dialogue_script.FwsSessionRecord],
        selected_session_id: str = "",
    ) -> None:
        """
        Summary:
            実行記録一覧テーブルを再構築し、件数表示および選択状態を更新します。
        Args:
            records: list[fws_types_dialogue_script.FwsSessionRecord] - 表示対象一覧。
            selected_session_id: str - 再選択するセッションID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_sessions(records, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_sessions)
            for index, record in enumerate(records):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                status_label: str = fws_const_dialogue_script.SESSION_STATUS_LABELS.get(
                    record["status"],
                    record["status"],
                )
                self._trv_sessions.insert(
                    "",
                    tk.END,
                    iid=record["session_id"],
                    values=(
                        status_label,
                        record["session_date"],
                        record["session_time"],
                        record["title"],
                        record["root_script_title"],
                    ),
                    tags=(row_tag,),
                )
            self._lbl_count.configure(text=f"{len(records)}件")
            if selected_session_id and self._trv_sessions.exists(selected_session_id):
                self._trv_sessions.selection_set(selected_session_id)
                self._trv_sessions.see(selected_session_id)
        finally:
            self._is_updating_tree = False

    def get_selected_session_id(self) -> str:
        """
        Summary:
            現在選択中の実行セッションIDを返却します（未選択時は空文字）。
        Args:
            なし
        Returns:
            str - 選択中セッションID。
        Example:
            session_id = pane.get_selected_session_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._trv_sessions.selection()
        return selection[0] if selection else ""
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            実行記録一覧テーブルの選択状態を安全に解除します。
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
            selection: tuple[str, ...] = self._trv_sessions.selection()
            if selection:
                self._trv_sessions.selection_remove(*selection)
            self._trv_sessions.focus("")
        finally:
            self._is_updating_tree = False
    #endregion

    #region Private Methods
    def _on_keyword_debounced(self, _text: str) -> None:
        """
        Summary:
            キーワード入力のデバウンス確定を通知します。
        Args:
            _text: str - 入力文字列（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENT_SESSION_KEYWORD_CHANGE)

    def _on_search_trigger(self, _event: tk.Event) -> None:
        """
        Summary:
            Enter押下または状態選択時の検索実行を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_SEARCH_CLICK)

    def _on_search_click(self) -> None:
        """
        Summary:
            検索ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_SEARCH_CLICK)

    def _on_clear_click(self) -> None:
        """
        Summary:
            クリアボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_SEARCH_CLEAR_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            実行記録行選択時にセッションIDを通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_session_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_SESSIONS_SELECT, selected_id)

    def _on_new_blank_click(self) -> None:
        """
        Summary:
            空で開始ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_NEW_BLANK_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_DELETE_CLICK)
    #endregion
#endregion
