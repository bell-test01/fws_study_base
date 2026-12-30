"""
Summary:
    行動記録ツールの用語集タブ左ペイン（登録・編集フォーム）コンポーネントモジュール。
Description:
    業務・タイミング（部分一致絞り込みコンボボックス）・用語/よく使う言葉・説明/メモの4項目入力欄、
    および新規・登録／更新・削除・クリア操作ボタンをまとめた左ペイン用フレームコンポーネントを提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsViewComponentWorkLogGlossaryFormPane(ttk.Frame):
    """
    Summary:
        用語集の新規登録・編集入力欄をまとめた左ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、モード表示、業務コンボボックス、タイミングコンボボックス、
        用語・よく使う言葉入力欄、スクロール付き説明・メモ欄（FwsTextScrolled）、および操作ボタンを配置します。
        各種ユーザー操作は fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知します。
    Example:
        fws_view_component_work_log_glossary_form_pane_obj = (
            FwsViewComponentWorkLogGlossaryFormPane(parent_pane)
        )
        # -> <FwsViewComponentWorkLogGlossaryFormPane object>
    """

    EVENT_BTN_GLOSSARY_NEW_CLICK: str = "btn_glossary_new_click"
    """str - 用語集フォームの新規ボタン押下イベント名"""

    EVENT_BTN_GLOSSARY_SAVE_CLICK: str = "btn_glossary_save_click"
    """str - 用語集フォームの登録／更新ボタン押下イベント名"""

    EVENT_BTN_GLOSSARY_DELETE_CLICK: str = "btn_glossary_delete_click"
    """str - 用語集フォームの削除ボタン押下イベント名"""

    EVENT_BTN_GLOSSARY_CLEAR_CLICK: str = "btn_glossary_clear_click"
    """str - 用語集フォームのクリアボタン押下イベント名"""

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
            用語集登録・編集フォームペインを生成し、ウィジェット構築・イベント登録・テーマ適用を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_form_pane_obj = (
                FwsViewComponentWorkLogGlossaryFormPane(parent_pane)
            )
            # -> <FwsViewComponentWorkLogGlossaryFormPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._work_category_candidates: list[str] = []
        """list[str] - 業務コンボボックスの絞り込み元候補一覧"""
        self._timing_candidates: list[str] = []
        """list[str] - タイミングコンボボックスの絞り込み元候補一覧"""

        self._lbl_mode: ttk.Label
        """ttk.Label - 現在の登録／編集モード表示ラベル"""
        self._btn_new: ttk.Button
        """ttk.Button - 新規登録モード切替ボタン"""
        self._cmb_work_category: ttk.Combobox
        """ttk.Combobox - 業務入力・選択コンボボックス"""
        self._cmb_timing: ttk.Combobox
        """ttk.Combobox - タイミング入力・選択コンボボックス"""
        self._ent_term: ttk.Entry
        """ttk.Entry - 用語・よく使う言葉入力欄"""
        self._fws_text_scrolled_description_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 説明・メモ入力テキスト欄"""
        self._btn_save: ttk.Button
        """ttk.Button - 登録／更新実行ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 選択中用語の削除ボタン"""
        self._btn_clear: ttk.Button
        """ttk.Button - 入力内容クリアボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            モードヘッダ・業務・タイミング・用語・説明・下部操作ボタンを生成して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))
        frm_header.columnconfigure(0, weight=1)

        self._lbl_mode = ttk.Label(frm_header, text="用語集 [新規登録]")
        self._lbl_mode.grid(row=0, column=0, sticky=tk.W)

        self._btn_new = ttk.Button(frm_header, text="新規 (Ctrl+Alt+N)")
        self._btn_new.grid(row=0, column=1, sticky=tk.E)

        # 右ペイン下段の縦スペースを有効活用するため、業務とタイミングを横並びに配置する
        frm_meta: ttk.Frame = ttk.Frame(self)
        frm_meta.grid(row=1, column=0, sticky=tk.EW, pady=(0, 6))
        frm_meta.columnconfigure(0, weight=1)
        frm_meta.columnconfigure(1, weight=1)

        lbl_work_category: ttk.Label = ttk.Label(frm_meta, text="業務")
        lbl_work_category.grid(row=0, column=0, sticky=tk.W, padx=(0, 4))

        lbl_timing: ttk.Label = ttk.Label(frm_meta, text="タイミング")
        lbl_timing.grid(row=0, column=1, sticky=tk.W, padx=(4, 0))

        self._cmb_work_category = ttk.Combobox(frm_meta)
        self._cmb_work_category.grid(row=1, column=0, sticky=tk.EW, padx=(0, 4), pady=(2, 0))

        self._cmb_timing = ttk.Combobox(frm_meta)
        self._cmb_timing.grid(row=1, column=1, sticky=tk.EW, padx=(4, 0), pady=(2, 0))

        lbl_term: ttk.Label = ttk.Label(self, text="用語・よく使う言葉（必須）")
        lbl_term.grid(row=2, column=0, sticky=tk.W)

        self._ent_term = ttk.Entry(self)
        self._ent_term.grid(row=3, column=0, sticky=tk.EW, pady=(2, 6))

        lbl_description: ttk.Label = ttk.Label(self, text="説明・メモ")
        lbl_description.grid(row=4, column=0, sticky=tk.W)

        # 説明・メモ欄をペインの余剰高さに合わせて伸縮させる
        self.rowconfigure(5, weight=1)
        self._fws_text_scrolled_description_obj = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            wrap=tk.WORD,
            height=4,
        )
        self._fws_text_scrolled_description_obj.grid(row=5, column=0, sticky=tk.NSEW, pady=(2, 6))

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
            ボタン操作および業務・タイミングコンボボックスの部分一致絞り込みを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_work_category,
            self._get_work_category_candidates,
        )
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_timing,
            self._get_timing_candidates,
        )
        self._btn_new.configure(command=self._on_new_click)
        self._btn_save.configure(command=self._on_save_click)
        self._btn_delete.configure(command=self._on_delete_click)
        self._btn_clear.configure(command=self._on_clear_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_form_input(self) -> fws_types_work_log.FwsGlossaryFormInput:
        """
        Summary:
            フォーム上の業務・タイミング・用語・説明の現在入力値を取得します。
        Args:
            なし
        Returns:
            fws_types_work_log.FwsGlossaryFormInput - 現在のフォーム入力値辞書。
        Example:
            data = fws_view_component_work_log_glossary_form_pane_obj.get_form_input()
            # -> {'work_category': '障害対応', 'timing': '一次切り分け', 'term': '疎通確認', 'description': ''}
        """
        return {
            "work_category": self._cmb_work_category.get(),
            "timing": self._cmb_timing.get(),
            "term": self._ent_term.get(),
            "description": self._fws_text_scrolled_description_obj.get("1.0", "end-1c"),
        }

    def set_form_data(
        self,
        work_category: str,
        timing: str,
        term: str,
        description: str,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            フォームの全入力欄およびモード表示・ボタン状態を反映します。
        Args:
            work_category: str - 設定する業務文字列。
            timing: str - 設定するタイミング文字列。
            term: str - 設定する用語・よく使う言葉文字列。
            description: str - 設定する説明・メモ文字列。
            is_edit_mode: bool - 既存レコード編集モードの場合は True、新規登録モードの場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_form_pane_obj.set_form_data(
                "障害対応", "一次切り分け", "疎通確認", "ping確認", False
            )
            # -> None
        """
        if is_edit_mode:
            self._lbl_mode.configure(text="用語集 [編集モード]")
            self._btn_save.configure(text="更新 (Ctrl+S)")
            self._btn_delete.configure(state=tk.NORMAL)
        else:
            self._lbl_mode.configure(text="用語集 [新規登録]")
            self._btn_save.configure(text="登録 (Ctrl+S)")
            self._btn_delete.configure(state=tk.DISABLED)

        self._cmb_work_category.set(work_category)
        self._cmb_timing.set(timing)

        self._ent_term.delete(0, tk.END)
        self._ent_term.insert(0, term)

        self._fws_text_scrolled_description_obj.delete("1.0", tk.END)
        if description:
            self._fws_text_scrolled_description_obj.insert("1.0", description)
        self._fws_text_scrolled_description_obj.text_widget.edit_reset()

    def set_candidates(
        self,
        work_categories: list[str],
        timings: list[str],
    ) -> None:
        """
        Summary:
            業務およびタイミングコンボボックスの候補一覧を更新します。
        Args:
            work_categories: list[str] - 業務候補一覧。
            timings: list[str] - タイミング候補一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_form_pane_obj.set_candidates(
                ["障害対応"], ["一次切り分け"]
            )
            # -> None
        """
        self._work_category_candidates = list(work_categories)
        self._timing_candidates = list(timings)
        self._cmb_work_category.configure(values=self._work_category_candidates)
        self._cmb_timing.configure(values=self._timing_candidates)
    #endregion

    def focus_work_category(self) -> None:
        """
        Summary:
            業務入力欄へフォーカスを移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_work_log_glossary_form_pane_obj.focus_work_category()
            # -> None
        """
        self._cmb_work_category.focus_set()
    #endregion

    #region Private Methods
    def _get_work_category_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される現在の業務候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 業務候補一覧。
        """
        return self._work_category_candidates

    def _get_timing_candidates(self) -> list[str]:
        """
        Summary:
            bind_combobox_filter から参照される現在のタイミング候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - タイミング候補一覧。
        """
        return self._timing_candidates

    def _on_new_click(self) -> None:
        """
        Summary:
            新規ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_NEW_CLICK)

    def _on_save_click(self) -> None:
        """
        Summary:
            登録／更新ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_SAVE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_DELETE_CLICK)

    def _on_clear_click(self) -> None:
        """
        Summary:
            クリアボタン押下を所属ウィンドウへイベント通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_GLOSSARY_CLEAR_CLICK)
    #endregion
#endregion
