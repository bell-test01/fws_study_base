"""
Summary:
    行動記録ツールの左下ペイン（登録・編集フォーム）コンポーネントモジュール。
Description:
    行動タグ（部分一致絞り込みコンボボックス）・日付・時間・複数行メモの入力欄、
    今日／今クイック入力ボタン、および新規・登録／更新・削除・クリア操作ボタンをまとめた
    左下ペイン用フレームコンポーネントを提供します。
Attachment:
    なし
Version:
    1.2.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsViewComponentWorkLogFormPane(ttk.Frame):
    """
    Summary:
        行動記録の新規登録・編集入力欄をまとめた左下ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、モード表示、行動タグコンボボックス、日付・時間入力欄、
        スクロール付きメモ欄（FwsTextScrolled）、および各種操作ボタンを配置します。
        各種ユーザー操作は fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        fws_view_component_work_log_form_pane_obj = FwsViewComponentWorkLogFormPane(parent_pane)
        # -> <FwsViewComponentWorkLogFormPane object>
    """

    EVENT_BTN_NEW_CLICK: str = "btn_new_click"
    """str - 新規モード切替ボタン押下イベント名"""

    EVENT_BTN_TODAY_CLICK: str = "btn_today_click"
    """str - 日付の今日ボタン押下イベント名"""

    EVENT_BTN_NOW_CLICK: str = "btn_now_click"
    """str - 時間の今ボタン押下イベント名"""

    EVENT_BTN_SAVE_CLICK: str = "btn_save_click"
    """str - 登録／更新ボタン押下イベント名"""

    EVENT_BTN_DELETE_CLICK: str = "btn_delete_click"
    """str - 削除ボタン押下イベント名"""

    EVENT_BTN_CLEAR_CLICK: str = "btn_clear_click"
    """str - フォームクリアボタン押下イベント名"""

    EVENT_TXT_MEMO_INSERT_DATE_KEY_PRESS: str = "txt_memo_insert_date_key_press"
    """str - メモ欄での Ctrl+; 日付挿入ショートカット押下イベント名"""

    EVENT_TXT_MEMO_INSERT_TIME_KEY_PRESS: str = "txt_memo_insert_time_key_press"
    """str - メモ欄での Ctrl+: / Ctrl+Shift+; 時間挿入ショートカット押下イベント名"""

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
            登録・編集フォームペインを生成し、ウィジェット構築・イベント登録・テーマ適用を行います。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            行動タグ・日付・時間・メモ・操作ボタンを生成配置してテーマを適用します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj = FwsViewComponentWorkLogFormPane(parent_pane)
            # -> <FwsViewComponentWorkLogFormPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._tag_candidates: list[str] = []
        """list[str] - 行動タグコンボボックスの絞り込み元候補一覧"""

        self._lbl_mode: ttk.Label
        """ttk.Label - 現在の登録／編集モード表示ラベル"""
        self._btn_new: ttk.Button
        """ttk.Button - 新規登録モード切替ボタン"""
        self._cmb_action_tag: ttk.Combobox
        """ttk.Combobox - 行動タグ入力・選択コンボボックス"""
        self._ent_action_date: ttk.Entry
        """ttk.Entry - 行動日付入力欄（YYYY-MM-DD）"""
        self._btn_today: ttk.Button
        """ttk.Button - 当日日付入力ボタン"""
        self._ent_action_time: ttk.Entry
        """ttk.Entry - 行動時間入力欄（HH:MM）"""
        self._btn_now: ttk.Button
        """ttk.Button - 現在時刻入力ボタン"""
        self._fws_text_scrolled_memo_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 行動メモ入力テキスト欄"""
        self._btn_save: ttk.Button
        """ttk.Button - 登録／更新実行ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 選択中行動記録の削除ボタン"""
        self._btn_clear: ttk.Button
        """ttk.Button - 入力内容クリアボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            モードヘッダ・各入力欄・メモ領域・下部操作ボタンを生成して配置します。
        Description:
            メモ入力欄のみ縦方向へ伸縮させ、他入力欄およびボタン行は固定高さで配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))
        frm_header.columnconfigure(0, weight=1)

        self._lbl_mode = ttk.Label(frm_header, text="行動記録 [新規登録]")
        self._lbl_mode.grid(row=0, column=0, sticky=tk.W)

        self._btn_new = ttk.Button(frm_header, text="新規 (Ctrl+Alt+N)")
        self._btn_new.grid(row=0, column=1, sticky=tk.E)

        lbl_tag: ttk.Label = ttk.Label(self, text="行動タグ")
        lbl_tag.grid(row=1, column=0, sticky=tk.W)

        self._cmb_action_tag = ttk.Combobox(self)
        self._cmb_action_tag.grid(row=2, column=0, sticky=tk.EW, pady=(2, 6))

        # 左ペイン下段の縦スペースを有効活用するため、日付と時間を横並びに配置する
        frm_datetime: ttk.Frame = ttk.Frame(self)
        frm_datetime.grid(row=3, column=0, sticky=tk.EW, pady=(0, 6))
        frm_datetime.columnconfigure(0, weight=1)
        frm_datetime.columnconfigure(1, weight=1)

        lbl_date: ttk.Label = ttk.Label(frm_datetime, text="日付（YYYY-MM-DD）")
        lbl_date.grid(row=0, column=0, sticky=tk.W, padx=(0, 4))

        lbl_time: ttk.Label = ttk.Label(frm_datetime, text="時間（HH:MM）")
        lbl_time.grid(row=0, column=1, sticky=tk.W, padx=(4, 0))

        frm_date: ttk.Frame = ttk.Frame(frm_datetime)
        frm_date.grid(row=1, column=0, sticky=tk.EW, padx=(0, 4), pady=(2, 0))
        frm_date.columnconfigure(0, weight=1)

        self._ent_action_date = ttk.Entry(frm_date)
        self._ent_action_date.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))

        self._btn_today = ttk.Button(frm_date, text="今日", width=6)
        self._btn_today.grid(row=0, column=1, sticky=tk.E)

        frm_time: ttk.Frame = ttk.Frame(frm_datetime)
        frm_time.grid(row=1, column=1, sticky=tk.EW, padx=(4, 0), pady=(2, 0))
        frm_time.columnconfigure(0, weight=1)

        self._ent_action_time = ttk.Entry(frm_time)
        self._ent_action_time.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))

        self._btn_now = ttk.Button(frm_time, text="今", width=6)
        self._btn_now.grid(row=0, column=1, sticky=tk.E)

        lbl_memo: ttk.Label = ttk.Label(self, text="メモ（日付: Ctrl+; / 時間: Ctrl+:）")
        lbl_memo.grid(row=4, column=0, sticky=tk.W)

        # メモ入力欄をペインの余剰高さに合わせて伸縮させる
        self.rowconfigure(5, weight=1)
        self._fws_text_scrolled_memo_obj = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            wrap=tk.WORD,
            height=4,
        )
        self._fws_text_scrolled_memo_obj.grid(row=5, column=0, sticky=tk.NSEW, pady=(2, 6))

        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.grid(row=6, column=0, sticky=tk.EW)
        frm_actions.columnconfigure(0, weight=2)
        frm_actions.columnconfigure(1, weight=1)
        frm_actions.columnconfigure(2, weight=1)

        self._btn_save = ttk.Button(frm_actions, text="登録 (Ctrl+S)")
        self._btn_save.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))

        self._btn_delete = ttk.Button(frm_actions, text="削除", state=tk.DISABLED)
        self._btn_delete.grid(row=0, column=1, sticky=tk.EW, padx=4)

        self._btn_clear = ttk.Button(frm_actions, text="クリア")
        self._btn_clear.grid(row=0, column=2, sticky=tk.EW, padx=(4, 0))

    def _bind_events(self) -> None:
        """
        Summary:
            ボタン操作、行動タグコンボボックスの部分一致絞り込み、およびメモ欄の日付・時間ショートカットを接続します。
        Description:
            無名 lambda を使わず、名前付き内部ハンドラ経由で emit_event() を送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_action_tag,
            self._get_tag_candidates,
        )
        self._btn_new.configure(command=self._on_new_click)
        self._btn_today.configure(command=self._on_today_click)
        self._btn_now.configure(command=self._on_now_click)
        self._btn_save.configure(command=self._on_save_click)
        self._btn_delete.configure(command=self._on_delete_click)
        self._btn_clear.configure(command=self._on_clear_click)

        # Excel 互換の日付（Ctrl+;）・時間（JIS: Ctrl+: / US: Ctrl+Shift+;）挿入ショートカットをメモ欄へ接続
        memo_text: tk.Text = self._fws_text_scrolled_memo_obj.text_widget
        memo_text.bind("<Control-semicolon>", self._on_memo_insert_date_key_press)
        memo_text.bind("<Control-colon>", self._on_memo_insert_time_key_press)
        memo_text.bind("<Control-Shift-colon>", self._on_memo_insert_time_key_press)
        memo_text.bind("<Control-Shift-semicolon>", self._on_memo_insert_time_key_press)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_form_input(self) -> fws_types_work_log.FwsWorkLogFormInput:
        """
        Summary:
            フォーム上の行動タグ・日付・時間・メモの現在入力値を取得します。
        Description:
            各入力ウィジェットから文字列を取り出して FwsWorkLogFormInput 辞書として返却します。
        Args:
            なし
        Returns:
            fws_types_work_log.FwsWorkLogFormInput - 現在のフォーム入力値辞書。
        Example:
            data = fws_view_component_work_log_form_pane_obj.get_form_input()
            # -> {'action_tag': '調査', 'action_date': '2026-12-30', 'action_time': '09:30', 'memo': ''}
        """
        return {
            "action_tag": self._cmb_action_tag.get(),
            "action_date": self._ent_action_date.get(),
            "action_time": self._ent_action_time.get(),
            "memo": self._fws_text_scrolled_memo_obj.get("1.0", "end-1c"),
        }

    def set_form_data(
        self,
        action_tag: str,
        action_date: str,
        action_time: str,
        memo: str,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            フォームの全入力欄およびモード表示・ボタン状態を反映します。
        Description:
            新規登録モードと編集モードに応じてモードラベル・保存ボタン文言・削除ボタン活性状態を切り替え、
            行動タグ・日付・時間・メモを設定します。メモ設定時は Undo 履歴をリセットします。
        Args:
            action_tag: str - 設定する行動タグ文字列。
            action_date: str - 設定する日付文字列（YYYY-MM-DD）。
            action_time: str - 設定する時間文字列（HH:MM）。
            memo: str - 設定するメモ文字列。
            is_edit_mode: bool - 既存レコード編集モードの場合は True、新規登録モードの場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.set_form_data(
                "調査", "2026-12-30", "09:30", "ログ確認", False
            )
            # -> None
        """
        if is_edit_mode:
            self._lbl_mode.configure(text="行動記録 [編集モード]")
            self._btn_save.configure(text="更新 (Ctrl+S)")
            self._btn_delete.configure(state=tk.NORMAL)
        else:
            self._lbl_mode.configure(text="行動記録 [新規登録]")
            self._btn_save.configure(text="登録 (Ctrl+S)")
            self._btn_delete.configure(state=tk.DISABLED)

        self._cmb_action_tag.set(action_tag)
        self.set_action_date(action_date)
        self.set_action_time(action_time)

        self._fws_text_scrolled_memo_obj.delete("1.0", tk.END)
        if memo:
            self._fws_text_scrolled_memo_obj.insert("1.0", memo)
        self._fws_text_scrolled_memo_obj.text_widget.edit_reset()

    def set_action_date(self, date_text: str) -> None:
        """
        Summary:
            日付入力欄の文字列を置き換えます。
        Description:
            既存の入力値をクリアしてから指定文字列を挿入します。
        Args:
            date_text: str - 設定する日付文字列（YYYY-MM-DD）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.set_action_date("2026-12-30")
            # -> None
        """
        self._ent_action_date.delete(0, tk.END)
        self._ent_action_date.insert(0, date_text)

    def set_action_time(self, time_text: str) -> None:
        """
        Summary:
            時間入力欄の文字列を置き換えます。
        Description:
            既存の入力値をクリアしてから指定文字列を挿入します。
        Args:
            time_text: str - 設定する時間文字列（HH:MM）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.set_action_time("09:30")
            # -> None
        """
        self._ent_action_time.delete(0, tk.END)
        self._ent_action_time.insert(0, time_text)

    def set_tag_candidates(self, tags: list[str]) -> None:
        """
        Summary:
            行動タグコンボボックスの候補一覧を更新します。
        Description:
            内部候補リストとコンボボックスの values を更新します。現在の入力文字列は保持します。
        Args:
            tags: list[str] - 行動タグ候補文字列一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.set_tag_candidates(["調査", "実装"])
            # -> None
        """
        self._tag_candidates = list(tags)
        self._cmb_action_tag.configure(values=self._tag_candidates)
    #endregion

    def focus_action_tag(self) -> None:
        """
        Summary:
            行動タグ入力欄へフォーカスを移動します。
        Description:
            新規入力開始時に素早くタグを入力できるようフォーカスを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.focus_action_tag()
            # -> None
        """
        self._cmb_action_tag.focus_set()

    def insert_text_at_memo_cursor(self, text: str) -> None:
        """
        Summary:
            メモ入力欄の現在カーソル位置へ指定文字列を挿入します。
        Description:
            選択範囲がある場合は選択テキストを置き換えて挿入し、挿入位置が表示されるようスクロールします。
        Args:
            text: str - 挿入する文字列（例: "2026-12-30" や "09:30"）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_form_pane_obj.insert_text_at_memo_cursor("2026-12-30")
            # -> None
        """
        memo_text: tk.Text = self._fws_text_scrolled_memo_obj.text_widget
        if memo_text.tag_ranges(tk.SEL):
            sel_start: str = memo_text.index(tk.SEL_FIRST)
            memo_text.delete(tk.SEL_FIRST, tk.SEL_LAST)
            memo_text.mark_set(tk.INSERT, sel_start)
        memo_text.insert(tk.INSERT, text)
        memo_text.see(tk.INSERT)
    #endregion

    #region Private Methods
    def _get_tag_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される現在の行動タグ候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 行動タグ候補一覧。
        """
        return self._tag_candidates

    def _on_new_click(self) -> None:
        """
        Summary:
            新規ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_NEW_CLICK)

    def _on_today_click(self) -> None:
        """
        Summary:
            今日ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TODAY_CLICK)

    def _on_now_click(self) -> None:
        """
        Summary:
            今ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_NOW_CLICK)

    def _on_save_click(self) -> None:
        """
        Summary:
            登録／更新ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SAVE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_DELETE_CLICK)

    def _on_clear_click(self) -> None:
        """
        Summary:
            クリアボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_CLEAR_CLICK)

    def _on_memo_insert_date_key_press(self, _event: tk.Event) -> str:
        """
        Summary:
            メモ欄の Ctrl+; 押下による現在日付挿入要求を所属ウィンドウへ通知します。
        Args:
            _event: tk.Event - Tkinter キーイベントオブジェクト。
        Returns:
            str - 既定キー入力を抑止する "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_MEMO_INSERT_DATE_KEY_PRESS)
        return "break"

    def _on_memo_insert_time_key_press(self, _event: tk.Event) -> str:
        """
        Summary:
            メモ欄の Ctrl+: / Ctrl+Shift+; 押下による現在時刻挿入要求を所属ウィンドウへ通知します。
        Args:
            _event: tk.Event - Tkinter キーイベントオブジェクト。
        Returns:
            str - 既定キー入力を抑止する "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_MEMO_INSERT_TIME_KEY_PRESS)
        return "break"
    #endregion
#endregion
