"""
Summary:
    ダイアログスクリプトツールの右上ペイン（選択中ステップ詳細編集）コンポーネントモジュール。
Description:
    選択中ステップの方向・見出し・本文（FwsTextScrolled、Ctrl+; / Ctrl+: 日時挿入対応）、
    および実行モード時のみ表示する状態・実施時刻（「今」ボタン付き）・実際の返答・出典表示欄を提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsViewComponentDialogueStepDetailPane(ttk.Frame):
    """
    Summary:
        選択中ステップの詳細編集フォームをまとめた右上ペインコンポーネントクラス。
    Description:
        台本編集モードと実行モードに応じて実行専用欄の表示／非表示を切り替え、
        保存・削除・時刻入力・カーソル位置日時挿入を emit_event() で通知します。
    Example:
        pane = FwsViewComponentDialogueStepDetailPane(parent_pane)
        # -> <FwsViewComponentDialogueStepDetailPane object>
    """

    EVENT_BTN_STEP_DETAIL_SAVE_CLICK: str = "btn_step_detail_save_click"
    """str - ステップ詳細保存ボタン押下イベント名"""

    EVENT_BTN_STEP_DETAIL_DELETE_CLICK: str = "btn_step_detail_delete_click"
    """str - ステップ詳細削除ボタン押下イベント名"""

    EVENT_BTN_STEP_NOW_CLICK: str = "btn_step_now_click"
    """str - 実施時刻の「今」ボタン押下イベント名"""

    EVENT_TXT_STEP_INSERT_DATE_KEY_PRESS: str = "txt_step_insert_date_key_press"
    """str - 本文／実返答欄での Ctrl+; 日付挿入ショートカットイベント名"""

    EVENT_TXT_STEP_INSERT_TIME_KEY_PRESS: str = "txt_step_insert_time_key_press"
    """str - 本文／実返答欄での Ctrl+: / Ctrl+Shift+; 時刻挿入ショートカットイベント名"""

    _DIRECTION_OPTIONS: tuple[str, ...] = (
        "→ 実行・発話",
        "← 返答・結果",
        "◆ メモ",
    )
    """tuple[str, ...] - 方向選択選択肢"""

    _STEP_STATUS_OPTIONS: tuple[str, ...] = (
        "未着手",
        "進行中",
        "完了",
        "スキップ",
    )
    """tuple[str, ...] - 実行ステップ状態選択肢"""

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
            ステップ詳細編集ペインを生成し、ウィジェット構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            pane = FwsViewComponentDialogueStepDetailPane(parent_pane)
            # -> <FwsViewComponentDialogueStepDetailPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._workspace_mode: str = fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE
        """str - 現在のワークスペースモード（template / session）"""

        self._lbl_header: ttk.Label
        """ttk.Label - ペイン見出しラベル"""
        self._cmb_direction: ttk.Combobox
        """ttk.Combobox - 方向選択コンボボックス"""
        self._ent_summary: ttk.Entry
        """ttk.Entry - 見出し（任意1行）入力欄"""
        self._txt_content: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 本文入力欄"""
        self._frm_session_extra: ttk.Frame
        """ttk.Frame - 実行モード専用入力サブフレーム"""
        self._cmb_step_status: ttk.Combobox
        """ttk.Combobox - ステップ状態選択コンボボックス"""
        self._ent_executed_time: ttk.Entry
        """ttk.Entry - 実施時刻入力欄（HH:MM）"""
        self._btn_now: ttk.Button
        """ttk.Button - 現在時刻入力ボタン"""
        self._txt_actual_response: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 実際の返答・結果メモ入力欄"""
        self._lbl_origin_info: ttk.Label
        """ttk.Label - 出典・適用済み分岐の読み取り専用情報ラベル"""
        self._btn_save: ttk.Button
        """ttk.Button - 行保存ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self._create_widgets()
        self._bind_events()
        self.set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE)
        self.clear_form(enabled=False)
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            基本編集欄・実行モード専用欄・操作ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self._lbl_header = ttk.Label(self, text="ステップ詳細")
        self._lbl_header.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))

        frm_top: ttk.Frame = ttk.Frame(self)
        frm_top.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))
        frm_top.columnconfigure(1, weight=1)

        ttk.Label(frm_top, text="方向").grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3))
        self._cmb_direction = ttk.Combobox(
            frm_top,
            values=self._DIRECTION_OPTIONS,
            state="readonly",
            width=14,
        )
        self._cmb_direction.set("→ 実行・発話")
        self._cmb_direction.grid(row=0, column=1, sticky=tk.W, pady=(0, 3))

        ttk.Label(frm_top, text="見出し").grid(row=1, column=0, sticky=tk.W, padx=(0, 4))
        self._ent_summary = ttk.Entry(frm_top)
        self._ent_summary.grid(row=1, column=1, sticky=tk.EW)

        ttk.Label(self, text="本文（日付: Ctrl+; / 時刻: Ctrl+:）").grid(
            row=2, column=0, sticky=tk.W, pady=(2, 2)
        )
        self.rowconfigure(3, weight=1)
        self._txt_content = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            wrap=tk.WORD,
            height=5,
        )
        self._txt_content.grid(row=3, column=0, sticky=tk.NSEW, pady=(0, 4))

        # 実行モード時のみ表示する状態・時刻・実返答・出典情報エリア
        self._frm_session_extra = ttk.Frame(self)
        self._frm_session_extra.grid(row=4, column=0, sticky=tk.NSEW, pady=(0, 4))
        self._frm_session_extra.columnconfigure(0, weight=1)
        self._frm_session_extra.rowconfigure(2, weight=1)

        frm_exec_meta: ttk.Frame = ttk.Frame(self._frm_session_extra)
        frm_exec_meta.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))
        frm_exec_meta.columnconfigure(3, weight=1)

        ttk.Label(frm_exec_meta, text="状態").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self._cmb_step_status = ttk.Combobox(
            frm_exec_meta,
            values=self._STEP_STATUS_OPTIONS,
            state="readonly",
            width=9,
        )
        self._cmb_step_status.set("未着手")
        self._cmb_step_status.grid(row=0, column=1, sticky=tk.W, padx=(0, 8))

        ttk.Label(frm_exec_meta, text="時刻").grid(row=0, column=2, sticky=tk.W, padx=(0, 4))
        self._ent_executed_time = ttk.Entry(frm_exec_meta, width=8)
        self._ent_executed_time.grid(row=0, column=3, sticky=tk.EW, padx=(0, 3))

        self._btn_now = ttk.Button(frm_exec_meta, text="今", width=4)
        self._btn_now.grid(row=0, column=4, sticky=tk.E)

        ttk.Label(self._frm_session_extra, text="実際の返答・結果メモ").grid(
            row=1, column=0, sticky=tk.W, pady=(2, 2)
        )
        self._txt_actual_response = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self._frm_session_extra,
            undo=True,
            wrap=tk.WORD,
            height=4,
        )
        self._txt_actual_response.grid(row=2, column=0, sticky=tk.NSEW, pady=(0, 3))

        self._lbl_origin_info = ttk.Label(
            self._frm_session_extra,
            text="",
            wraplength=300,
            justify=tk.LEFT,
        )
        self._lbl_origin_info.grid(row=3, column=0, sticky=tk.EW)

        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.grid(row=5, column=0, sticky=tk.EW)
        frm_actions.columnconfigure(0, weight=2)
        frm_actions.columnconfigure(1, weight=1)

        self._btn_save = ttk.Button(frm_actions, text="行を保存 (Ctrl+S)")
        self._btn_save.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))

        self._btn_delete = ttk.Button(frm_actions, text="行を削除")
        self._btn_delete.grid(row=0, column=1, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            ボタン操作および本文／実返答欄の日時挿入ショートカットを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_save.configure(command=self._on_save_click)
        self._btn_delete.configure(command=self._on_delete_click)
        self._btn_now.configure(command=self._on_now_click)

        content_text: tk.Text = self._txt_content.text_widget
        content_text.bind("<Control-semicolon>", self._on_content_insert_date)
        content_text.bind("<Control-colon>", self._on_content_insert_time)
        content_text.bind("<Control-Shift-colon>", self._on_content_insert_time)
        content_text.bind("<Control-Shift-semicolon>", self._on_content_insert_time)

        response_text: tk.Text = self._txt_actual_response.text_widget
        response_text.bind("<Control-semicolon>", self._on_response_insert_date)
        response_text.bind("<Control-colon>", self._on_response_insert_time)
        response_text.bind("<Control-Shift-colon>", self._on_response_insert_time)
        response_text.bind("<Control-Shift-semicolon>", self._on_response_insert_time)
    #endregion

    #region Public Methods
    def set_workspace_mode(self, mode: str) -> None:
        """
        Summary:
            ペインを台本編集モードまたは実行モードへ切り替えます。
        Args:
            mode: str - 'template' または 'session'。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_workspace_mode("session")
            # -> None
        """
        self._workspace_mode = mode
        if mode == fws_const_dialogue_script.WORKSPACE_MODE_SESSION:
            self._frm_session_extra.grid()
            self.rowconfigure(4, weight=1)
            self._lbl_header.configure(text="ステップ詳細（実行記録）")
        else:
            self._frm_session_extra.grid_remove()
            self.rowconfigure(4, weight=0)
            self._lbl_header.configure(text="ステップ詳細（台本編集）")

    #region Getter / Setter
    def set_script_step(self, step: fws_types_dialogue_script.FwsScriptStepRecord) -> None:
        """
        Summary:
            台本ステップの内容を編集フォームへ読み込みます。
        Args:
            step: fws_types_dialogue_script.FwsScriptStepRecord - 表示対象台本ステップ。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_script_step(step)
            # -> None
        """
        self._lbl_header.configure(text=f"ステップ詳細（台本 #{step['step_order']}）")
        dir_label: str = fws_const_dialogue_script.DIRECTION_LABELS.get(
            step["direction"],
            "→ 実行・発話",
        )
        self._cmb_direction.set(dir_label)
        self._ent_summary.delete(0, tk.END)
        self._ent_summary.insert(0, step["summary"])
        self._set_text_content(self._txt_content, step["content"])
        self._set_actions_enabled(True)

    def set_session_step(self, step: fws_types_dialogue_script.FwsSessionStepRecord) -> None:
        """
        Summary:
            実行ステップの内容を編集フォームへ読み込みます。
        Args:
            step: fws_types_dialogue_script.FwsSessionStepRecord - 表示対象実行ステップ。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_session_step(step)
            # -> None
        """
        self._lbl_header.configure(text=f"ステップ詳細（実行 #{step['step_order']}）")
        dir_label: str = fws_const_dialogue_script.DIRECTION_LABELS.get(
            step["direction"],
            "→ 実行・発話",
        )
        self._cmb_direction.set(dir_label)
        self._ent_summary.delete(0, tk.END)
        self._ent_summary.insert(0, step["summary"])
        self._set_text_content(self._txt_content, step["content"])

        status_label: str = fws_const_dialogue_script.STEP_STATUS_LABELS.get(
            step["step_status"],
            "未着手",
        )
        self._cmb_step_status.set(status_label)
        self.set_executed_time(step["executed_time"])
        self._set_text_content(self._txt_actual_response, step["actual_response"])

        origin_label: str = fws_const_dialogue_script.ORIGIN_TYPE_LABELS.get(
            step["origin_type"],
            step["origin_type"],
        )
        info_parts: list[str] = []
        if step["source_script_title"]:
            info_parts.append(f"出典: {step['source_script_title']}（{origin_label}）")
        else:
            info_parts.append(f"出典: {origin_label}")
        if step["applied_switch_mode"]:
            mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                step["applied_switch_mode"],
                step["applied_switch_mode"],
            )
            info_parts.append(
                f"適用済み: [{mode_short}] {step['applied_branch_label']} → "
                f"{step['applied_target_script_title']}"
            )
        self._lbl_origin_info.configure(text="\n".join(info_parts))
        self._set_actions_enabled(True)

    def get_script_step_input(
        self,
        existing_note: str = "",
    ) -> fws_types_dialogue_script.FwsScriptStepFormInput:
        """
        Summary:
            台本ステップ保存用の入力値辞書を取得します。
        Args:
            existing_note: str - 既存補足メモ（保持用）。
        Returns:
            fws_types_dialogue_script.FwsScriptStepFormInput - 入力値辞書。
        Example:
            data = pane.get_script_step_input()
            # -> {'direction': 'out', 'summary': '', 'content': '', 'note': ''}
        """
        dir_code: str = fws_const_dialogue_script.DIRECTION_LABEL_TO_CODE.get(
            self._cmb_direction.get(),
            fws_const_dialogue_script.DIRECTION_OUT,
        )
        return {
            "direction": dir_code,
            "summary": self._ent_summary.get(),
            "content": self._txt_content.get("1.0", "end-1c"),
            "note": existing_note,
        }

    def get_session_step_input(self) -> fws_types_dialogue_script.FwsSessionStepFormInput:
        """
        Summary:
            実行ステップ保存用の入力値辞書を取得します。
        Args:
            なし
        Returns:
            fws_types_dialogue_script.FwsSessionStepFormInput - 入力値辞書。
        Example:
            data = pane.get_session_step_input()
            # -> {'direction': 'out', 'summary': '', 'content': '', 'actual_response': '', 'step_status': 'active', 'executed_time': ''}
        """
        dir_code: str = fws_const_dialogue_script.DIRECTION_LABEL_TO_CODE.get(
            self._cmb_direction.get(),
            fws_const_dialogue_script.DIRECTION_OUT,
        )
        status_code: str = fws_const_dialogue_script.STEP_STATUS_LABEL_TO_CODE.get(
            self._cmb_step_status.get(),
            fws_const_dialogue_script.STEP_STATUS_PENDING,
        )
        return {
            "direction": dir_code,
            "summary": self._ent_summary.get(),
            "content": self._txt_content.get("1.0", "end-1c"),
            "actual_response": self._txt_actual_response.get("1.0", "end-1c"),
            "step_status": status_code,
            "executed_time": self._ent_executed_time.get(),
        }

    def set_executed_time(self, time_text: str) -> None:
        """
        Summary:
            実施時刻入力欄を指定文字列へ置き換えます。
        Args:
            time_text: str - 時刻文字列（HH:MM または空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_executed_time("10:30")
            # -> None
        """
        self._ent_executed_time.delete(0, tk.END)
        self._ent_executed_time.insert(0, time_text)
    #endregion

    def clear_form(self, enabled: bool = False) -> None:
        """
        Summary:
            全入力欄をクリアし、ボタンの活性状態を設定します。
        Args:
            enabled: bool - 保存・削除ボタンを活性化する場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_form(enabled=False)
            # -> None
        """
        if self._workspace_mode == fws_const_dialogue_script.WORKSPACE_MODE_SESSION:
            self._lbl_header.configure(text="ステップ詳細（実行記録：未選択）")
        else:
            self._lbl_header.configure(text="ステップ詳細（台本編集：未選択）")
        self._cmb_direction.set("→ 実行・発話")
        self._ent_summary.delete(0, tk.END)
        self._set_text_content(self._txt_content, "")
        self._cmb_step_status.set("未着手")
        self.set_executed_time("")
        self._set_text_content(self._txt_actual_response, "")
        self._lbl_origin_info.configure(text="")
        self._set_actions_enabled(enabled)

    def insert_text_at_cursor(self, target_name: str, text: str) -> None:
        """
        Summary:
            本文欄または実返答欄の現在カーソル位置へ指定文字列を挿入します。
        Args:
            target_name: str - 'content' または 'response'。
            text: str - 挿入文字列。
        Returns:
            None - 戻り値なし。
        Example:
            pane.insert_text_at_cursor("content", "2026-12-30")
            # -> None
        """
        target_widget: tk.Text = (
            self._txt_actual_response.text_widget
            if target_name == "response"
            else self._txt_content.text_widget
        )
        if target_widget.tag_ranges(tk.SEL):
            sel_start: str = target_widget.index(tk.SEL_FIRST)
            target_widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
            target_widget.mark_set(tk.INSERT, sel_start)
        target_widget.insert(tk.INSERT, text)
        target_widget.see(tk.INSERT)

    def focus_content(self) -> None:
        """
        Summary:
            本文入力欄へフォーカスを移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.focus_content()
            # -> None
        """
        self._txt_content.text_widget.focus_set()
    #endregion

    #region Private Methods
    @staticmethod
    def _set_text_content(
        widget: fws_gui_wgt_text_scrolled.FwsTextScrolled,
        text: str,
    ) -> None:
        """
        Summary:
            FwsTextScrolled の内容を置換し Undo 履歴をリセットします。
        Args:
            widget: fws_gui_wgt_text_scrolled.FwsTextScrolled - 対象ウィジェット。
            text: str - 設定文字列。
        Returns:
            None - 戻り値なし。
        """
        widget.delete("1.0", tk.END)
        if text:
            widget.insert("1.0", text)
        widget.text_widget.edit_reset()

    def _set_actions_enabled(self, enabled: bool) -> None:
        """
        Summary:
            保存・削除・今ボタンの活性状態を一括制御します。
        Args:
            enabled: bool - 活性化する場合は True。
        Returns:
            None - 戻り値なし。
        """
        state: str = tk.NORMAL if enabled else tk.DISABLED
        self._btn_save.configure(state=state)
        self._btn_delete.configure(state=state)
        self._btn_now.configure(state=state)

    def _on_save_click(self) -> None:
        """
        Summary:
            行保存ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_DETAIL_SAVE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            行削除ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_DETAIL_DELETE_CLICK)

    def _on_now_click(self) -> None:
        """
        Summary:
            今ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_NOW_CLICK)

    def _on_content_insert_date(self, _event: tk.Event) -> str:
        """
        Summary:
            本文欄の Ctrl+; 日付挿入要求を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            str - 既定キー処理抑止用の "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_STEP_INSERT_DATE_KEY_PRESS, "content")
        return "break"

    def _on_content_insert_time(self, _event: tk.Event) -> str:
        """
        Summary:
            本文欄の Ctrl+: 時刻挿入要求を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            str - 既定キー処理抑止用の "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_STEP_INSERT_TIME_KEY_PRESS, "content")
        return "break"

    def _on_response_insert_date(self, _event: tk.Event) -> str:
        """
        Summary:
            実返答欄の Ctrl+; 日付挿入要求を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            str - 既定キー処理抑止用の "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_STEP_INSERT_DATE_KEY_PRESS, "response")
        return "break"

    def _on_response_insert_time(self, _event: tk.Event) -> str:
        """
        Summary:
            実返答欄の Ctrl+: 時刻挿入要求を通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            str - 既定キー処理抑止用の "break"。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_TXT_STEP_INSERT_TIME_KEY_PRESS, "response")
        return "break"
    #endregion
#endregion
