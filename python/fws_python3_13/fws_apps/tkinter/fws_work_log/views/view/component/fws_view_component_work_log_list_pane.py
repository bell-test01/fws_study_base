"""
Summary:
    行動記録ツールの右ペイン（検索バー・行動記録一覧テーブル）コンポーネントモジュール。
Description:
    行動タグ・日付期間（開始日〜終了日）による検索条件入力バー、今日／条件クリアボタン、
    および行動タグ・日付・時間・メモを並べて表示するソート・スクロール対応一覧テーブル
    （FwsTreeviewEditable）をまとめた右ペイン用フレームコンポーネントを提供します。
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
class FwsViewComponentWorkLogListPane(ttk.Frame):
    """
    Summary:
        行動タグ・日付検索バーと行動記録一覧テーブルをまとめた右ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、行動タグコンボボックス、日付期間（開始日〜終了日）入力欄、
        検索／今日／条件クリアボタン、件数表示、および行動タグ・日付・時間・メモの4列構成
        テーブル（FwsTreeviewEditable）を配置します。
        各種ユーザー操作は fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        fws_view_component_work_log_list_pane_obj = FwsViewComponentWorkLogListPane(parent_pane)
        # -> <FwsViewComponentWorkLogListPane object>
    """

    EVENT_BTN_SEARCH_CLICK: str = "btn_search_click"
    """str - 検索実行（ボタン押下・Enterキー・行動タグ選択）通知イベント名"""

    EVENT_BTN_SEARCH_TODAY_CLICK: str = "btn_search_today_click"
    """str - 検索条件の今日ボタン押下イベント名"""

    EVENT_BTN_SEARCH_CLEAR_CLICK: str = "btn_search_clear_click"
    """str - 検索条件クリアボタン押下イベント名"""

    EVENT_TRV_WORK_LOGS_SELECT: str = "trv_work_logs_select"
    """str - 一覧テーブルの行選択時の行動記録ID通知イベント名"""

    _COLUMNS: tuple[str, ...] = ("action_tag", "action_date", "action_time", "memo")
    """tuple[str, ...] - 行動記録一覧テーブルの列ID定義"""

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
            検索バーおよび行動記録一覧ペインを生成し、ウィジェット構築・イベント登録・テーマ適用を行います。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            検索条件エリアとソート・スクロール対応一覧テーブルを構築してテーマを適用します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_list_pane_obj = FwsViewComponentWorkLogListPane(parent_pane)
            # -> <FwsViewComponentWorkLogListPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の選択イベント再入防止フラグ"""
        self._search_tag_candidates: list[str] = [""]
        """list[str] - 検索用行動タグコンボボックスの候補一覧（先頭空文字は全件対象）"""

        self._cmb_search_tag: ttk.Combobox
        """ttk.Combobox - 検索条件の行動タグコンボボックス"""
        self._ent_date_from: ttk.Entry
        """ttk.Entry - 検索開始日入力欄（YYYY-MM-DD）"""
        self._ent_date_to: ttk.Entry
        """ttk.Entry - 検索終了日入力欄（YYYY-MM-DD）"""
        self._btn_search: ttk.Button
        """ttk.Button - 検索実行ボタン"""
        self._btn_search_today: ttk.Button
        """ttk.Button - 検索日付へ今日を設定するボタン"""
        self._btn_search_clear: ttk.Button
        """ttk.Button - 検索条件クリアボタン"""
        self._lbl_count: ttk.Label
        """ttk.Label - 現在の表示件数ラベル"""
        self._fws_treeview_editable_logs_obj: (
            fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        )
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 行動記録一覧テーブル"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            検索条件エリア・件数表示行・行動記録一覧テーブルを生成して配置します。
        Description:
            上部に行動タグと日付期間（開始日〜終了日）の検索エリアを配置し、
            下部に行動タグ・日付・時間・メモを並べて表示する FwsTreeviewEditable を伸縮配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_search: ttk.Frame = ttk.Frame(self)
        frm_search.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))
        frm_search.columnconfigure(1, weight=1)

        lbl_search_tag: ttk.Label = ttk.Label(frm_search, text="行動タグ")
        lbl_search_tag.grid(row=0, column=0, sticky=tk.W, padx=(0, 6), pady=(0, 4))

        self._cmb_search_tag = ttk.Combobox(frm_search, values=self._search_tag_candidates)
        self._cmb_search_tag.grid(row=0, column=1, sticky=tk.EW, padx=(0, 6), pady=(0, 4))

        frm_search_buttons: ttk.Frame = ttk.Frame(frm_search)
        frm_search_buttons.grid(row=0, column=2, sticky=tk.E, pady=(0, 4))

        self._btn_search = ttk.Button(frm_search_buttons, text="検索", width=8)
        self._btn_search.grid(row=0, column=0, padx=(0, 4))

        self._btn_search_today = ttk.Button(frm_search_buttons, text="今日", width=6)
        self._btn_search_today.grid(row=0, column=1, padx=(0, 4))

        self._btn_search_clear = ttk.Button(frm_search_buttons, text="クリア", width=8)
        self._btn_search_clear.grid(row=0, column=2)

        lbl_search_date: ttk.Label = ttk.Label(frm_search, text="日付")
        lbl_search_date.grid(row=1, column=0, sticky=tk.W, padx=(0, 6))

        frm_date_range: ttk.Frame = ttk.Frame(frm_search)
        frm_date_range.grid(row=1, column=1, columnspan=2, sticky=tk.EW)

        self._ent_date_from = ttk.Entry(frm_date_range, width=13)
        self._ent_date_from.grid(row=0, column=0, sticky=tk.W)

        lbl_tilde: ttk.Label = ttk.Label(frm_date_range, text="〜")
        lbl_tilde.grid(row=0, column=1, padx=4)

        self._ent_date_to = ttk.Entry(frm_date_range, width=13)
        self._ent_date_to.grid(row=0, column=2, sticky=tk.W)

        lbl_date_hint: ttk.Label = ttk.Label(frm_date_range, text="（YYYY-MM-DD / 片側のみ指定可）")
        lbl_date_hint.grid(row=0, column=3, sticky=tk.W, padx=(8, 0))

        frm_list_header: ttk.Frame = ttk.Frame(self)
        frm_list_header.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))
        frm_list_header.columnconfigure(0, weight=1)

        lbl_list_title: ttk.Label = ttk.Label(frm_list_header, text="行動記録一覧（列見出しクリックで並び替え）")
        lbl_list_title.grid(row=0, column=0, sticky=tk.W)

        self._lbl_count = ttk.Label(frm_list_header, text="表示件数: 0件")
        self._lbl_count.grid(row=0, column=1, sticky=tk.E)

        self.rowconfigure(2, weight=1)
        # 誤編集防止のため一覧上での直接セル編集は無効とし、ソート・スクロール機能を活用する
        self._fws_treeview_editable_logs_obj = (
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
        self._fws_treeview_editable_logs_obj.heading("action_tag", text="行動タグ", anchor=tk.W)
        self._fws_treeview_editable_logs_obj.heading("action_date", text="日付", anchor=tk.CENTER)
        self._fws_treeview_editable_logs_obj.heading("action_time", text="時間", anchor=tk.CENTER)
        self._fws_treeview_editable_logs_obj.heading("memo", text="メモ", anchor=tk.W)

        self._fws_treeview_editable_logs_obj.column(
            "action_tag",
            width=120,
            minwidth=80,
            stretch=False,
            anchor=tk.W,
        )
        self._fws_treeview_editable_logs_obj.column(
            "action_date",
            width=100,
            minwidth=85,
            stretch=False,
            anchor=tk.CENTER,
        )
        self._fws_treeview_editable_logs_obj.column(
            "action_time",
            width=70,
            minwidth=60,
            stretch=False,
            anchor=tk.CENTER,
        )
        self._fws_treeview_editable_logs_obj.column(
            "memo",
            width=360,
            minwidth=160,
            stretch=True,
            anchor=tk.W,
        )
        self._fws_treeview_editable_logs_obj.grid(row=2, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            検索ボタン・Enterキー・行動タグ選択・一覧行選択イベントを接続します。
        Description:
            無名 lambda を使わず、名前付き内部ハンドラ経由で emit_event() を送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_search_tag,
            self._get_search_tag_candidates,
        )
        self._cmb_search_tag.bind("<<ComboboxSelected>>", self._on_search_trigger)
        self._cmb_search_tag.bind("<Return>", self._on_search_trigger)
        self._ent_date_from.bind("<Return>", self._on_search_trigger)
        self._ent_date_to.bind("<Return>", self._on_search_trigger)

        self._btn_search.configure(command=self._on_search_click)
        self._btn_search_today.configure(command=self._on_search_today_click)
        self._btn_search_clear.configure(command=self._on_search_clear_click)
        self._fws_treeview_editable_logs_obj.bind("<<TreeviewSelect>>", self._on_tree_select)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_search_criteria(self) -> fws_types_work_log.FwsWorkLogSearchCriteria:
        """
        Summary:
            検索バーの現在入力値（行動タグ・開始日・終了日）を取得します。
        Description:
            各検索入力ウィジェットの文字列を FwsWorkLogSearchCriteria 辞書として返却します。
        Args:
            なし
        Returns:
            fws_types_work_log.FwsWorkLogSearchCriteria - 現在の検索条件辞書。
        Example:
            criteria = fws_view_component_work_log_list_pane_obj.get_search_criteria()
            # -> {'action_tag': '', 'date_from': '', 'date_to': ''}
        """
        return {
            "action_tag": self._cmb_search_tag.get(),
            "date_from": self._ent_date_from.get(),
            "date_to": self._ent_date_to.get(),
        }

    def set_search_criteria(
        self,
        action_tag: str,
        date_from: str,
        date_to: str,
    ) -> None:
        """
        Summary:
            検索条件の各入力欄を指定値へ設定します。
        Description:
            行動タグ・開始日・終了日の入力欄を上書き設定します。
        Args:
            action_tag: str - 設定する行動タグ文字列。
            date_from: str - 設定する検索開始日（YYYY-MM-DD または空文字）。
            date_to: str - 設定する検索終了日（YYYY-MM-DD または空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_list_pane_obj.set_search_criteria("", "2026-12-30", "2026-12-30")
            # -> None
        """
        self._cmb_search_tag.set(action_tag)
        self._ent_date_from.delete(0, tk.END)
        self._ent_date_from.insert(0, date_from)
        self._ent_date_to.delete(0, tk.END)
        self._ent_date_to.insert(0, date_to)

    def set_tag_candidates(self, tags: list[str]) -> None:
        """
        Summary:
            検索用行動タグコンボボックスの候補一覧を更新します。
        Description:
            先頭に空文字（全タグ対象）を付与した候補リストを保持・反映します。
        Args:
            tags: list[str] - 行動タグ候補文字列一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_list_pane_obj.set_tag_candidates(["調査", "実装"])
            # -> None
        """
        self._search_tag_candidates = [""] + list(tags)
        self._cmb_search_tag.configure(values=self._search_tag_candidates)

    def set_work_logs(
        self,
        records: list[fws_types_work_log.FwsWorkLogRecord],
        selected_log_id: str = "",
    ) -> None:
        """
        Summary:
            行動記録一覧テーブルを再構築し、件数表示と選択状態を更新します。
        Description:
            既存行を全削除した上でレコードをストライプ行タグ（even / odd）付きで挿入し、
            メモ内の改行は一覧視認性のため半角スペースへ置換表示します。
            selected_log_id が一覧内に存在する場合は再選択して可視領域へスクロールします。
        Args:
            records: list[fws_types_work_log.FwsWorkLogRecord] - 表示する行動記録レコード一覧。
            selected_log_id: str - 再選択する行動記録ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_list_pane_obj.set_work_logs(records, "")
            # -> None
        """
        # 再構築中の delete / selection_set により <<TreeviewSelect>> が誤発火しないようガードする
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._fws_treeview_editable_logs_obj)
            for index, record in enumerate(records):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                single_line_memo: str = " ".join(record["memo"].splitlines())
                self._fws_treeview_editable_logs_obj.insert(
                    "",
                    tk.END,
                    iid=record["log_id"],
                    values=(
                        record["action_tag"],
                        record["action_date"],
                        record["action_time"],
                        single_line_memo,
                    ),
                    tags=(row_tag,),
                )

            self._lbl_count.configure(text=f"表示件数: {len(records)}件")
            if selected_log_id and self._fws_treeview_editable_logs_obj.exists(selected_log_id):
                self._fws_treeview_editable_logs_obj.selection_set(selected_log_id)
                self._fws_treeview_editable_logs_obj.see(selected_log_id)
        finally:
            self._is_updating_tree = False

    def get_selected_log_id(self) -> str:
        """
        Summary:
            一覧テーブルで現在選択されている行動記録IDを取得します。
        Description:
            単一選択中の iid を返却します。未選択の場合は空文字を返します。
        Args:
            なし
        Returns:
            str - 選択中の行動記録ID（未選択時は空文字）。
        Example:
            log_id = fws_view_component_work_log_list_pane_obj.get_selected_log_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._fws_treeview_editable_logs_obj.selection()
        if not selection:
            return ""
        return selection[0]
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            一覧テーブルの選択状態およびフォーカスを安全に解除します。
        Description:
            再入防止ガードを有効にした状態で選択解除を行い、
            <<TreeviewSelect>> の意図しない通知を抑止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_list_pane_obj.clear_selection()
            # -> None
        """
        self._is_updating_tree = True
        try:
            selection: tuple[str, ...] = self._fws_treeview_editable_logs_obj.selection()
            if selection:
                self._fws_treeview_editable_logs_obj.selection_remove(*selection)
            self._fws_treeview_editable_logs_obj.focus("")
        finally:
            self._is_updating_tree = False
    #endregion

    #region Private Methods
    def _get_search_tag_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される検索用行動タグ候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 検索用行動タグ候補一覧。
        """
        return self._search_tag_candidates

    def _on_search_trigger(self, _event: tk.Event) -> None:
        """
        Summary:
            Enter キー押下または行動タグ選択時の検索要求を所属ウィンドウへ通知します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SEARCH_CLICK)

    def _on_search_click(self) -> None:
        """
        Summary:
            検索ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SEARCH_CLICK)

    def _on_search_today_click(self) -> None:
        """
        Summary:
            検索条件の今日ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SEARCH_TODAY_CLICK)

    def _on_search_clear_click(self) -> None:
        """
        Summary:
            検索条件クリアボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SEARCH_CLEAR_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            一覧行選択時に選択された行動記録IDを所属ウィンドウへイベント通知します。
        Description:
            一覧更新ガード中は無視し、有効な選択がある場合のみ EVENT_TRV_WORK_LOGS_SELECT を発火します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_log_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_WORK_LOGS_SELECT, selected_id)
    #endregion
#endregion
