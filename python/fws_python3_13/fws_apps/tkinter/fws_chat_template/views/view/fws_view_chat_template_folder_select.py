"""
Summary:
    複数候補からフォルダを選択する汎用モーダル子画面Viewモジュール。
Description:
    FwsToplevel を継承し、案内メッセージ・スクロール付き候補一覧（FwsListboxScrolled）・
    開く／キャンセルボタンを備えた汎用フォルダ選択ダイアログを提供します。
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
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_listbox_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

#region classes
class FwsViewChatTemplateFolderSelect(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        複数候補から1件のフォルダパスを選択するモーダルダイアログViewクラス。
    Description:
        FwsListboxScrolled で候補一覧を表示し、開くボタン・ダブルクリック・Enter で確定、
        キャンセルボタン・Escape・閉じるボタンでキャンセルを Event 層へ通知します。
    Example:
        fws_view_chat_template_folder_select_obj = FwsViewChatTemplateFolderSelect(
            root,
            ["C:/work/A", "C:/work/B"],
            "フォルダ選択",
            "開くフォルダを選択してください。",
        )
        # -> <FwsViewChatTemplateFolderSelect object>
    """

    EVENT_BTN_OPEN_CLICK: str = "btn_open_click"
    """str - 開くボタン押下・候補ダブルクリック・Enter 時に送出するイベント名"""

    EVENT_BTN_CANCEL_CLICK: str = "btn_cancel_click"
    """str - キャンセルボタン押下・Escape 時に送出するイベント名"""

    EVENT_WIN_FOLDER_SELECT_CLOSE: str = "win_folder_select_close"
    """str - ウィンドウ閉じるボタン押下時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        candidates: list[str],
        title: str,
        message: str,
    ) -> None:
        """
        Summary:
            フォルダ選択子画面を生成し、UI構築・イベント接続・テーマ適用・親中央配置を行います。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            candidates: list[str] - 選択候補となるフォルダパスのリスト。
            title: str - ダイアログタイトル文字列。
            message: str - 案内メッセージ文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_folder_select_obj = FwsViewChatTemplateFolderSelect(
                root,
                ["C:/work/A", "C:/work/B"],
                "フォルダ選択",
                "開くフォルダを選択してください。",
            )
            # -> <FwsViewChatTemplateFolderSelect object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウ参照"""
        self._candidates: list[str] = list(candidates)
        """list[str] - 候補フォルダパス一覧"""
        self._title: str = title
        """str - ダイアログタイトル"""
        self._message: str = message
        """str - 案内メッセージ"""
        self.lst_folders: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled
        """fws_gui_wgt_listbox_scrolled.FwsListboxScrolled - 候補フォルダ一覧リストボックス"""
        self.btn_open: ttk.Button
        """ttk.Button - 開く確定ボタン"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

        fws_gui_util_style.apply_widget_theme(self)
        self.update_idletasks()
        default_geometry: str = (
            f"{fws_const_chat_template.DEFAULT_FOLDER_SELECT_WIDTH}"
            f"x{fws_const_chat_template.DEFAULT_FOLDER_SELECT_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self,
            self._parent,
            default_geometry,
            fws_const_chat_template.DEFAULT_FOLDER_SELECT_WIDTH,
            fws_const_chat_template.DEFAULT_FOLDER_SELECT_HEIGHT,
        )

    def _init_screen(self) -> None:
        """
        Summary:
            モーダル子画面の基本ウィンドウ属性を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.transient(self._parent.winfo_toplevel())
        self.grab_set()
        self.title(self._title)
        self.minsize(420, 220)

    def _create_widgets(self) -> None:
        """
        Summary:
            案内メッセージ・下部ボタン行・中央フォルダ候補リストを生成して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_message: ttk.Label = ttk.Label(self, text=self._message, justify=tk.LEFT)
        lbl_message.pack(side=tk.TOP, anchor=tk.W, padx=10, pady=(10, 6))

        # 縮小時のボタン見切れを防ぐため、伸縮するリスト領域より先に下部ボタン行を配置
        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=(6, 10))

        self.btn_cancel = ttk.Button(frm_actions, text="キャンセル")
        self.btn_cancel.pack(side=tk.RIGHT)
        self.btn_open = ttk.Button(frm_actions, text="開く")
        self.btn_open.pack(side=tk.RIGHT, padx=(0, 6))

        self.lst_folders = fws_gui_wgt_listbox_scrolled.FwsListboxScrolled(self)
        self.lst_folders.set_items(self._candidates)
        if self._candidates:
            self.lst_folders.lst_items.selection_set(0)
            self.lst_folders.lst_items.activate(0)
        self.lst_folders.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=0)

    def _bind_events(self) -> None:
        """
        Summary:
            ボタン・ダブルクリック・キーボード・閉じる操作を中継専用メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_open.configure(command=self._on_open_click)
        self.btn_cancel.configure(command=self._on_cancel_click)
        self.lst_folders.lst_items.bind("<Double-Button-1>", self._on_open_click)
        self.bind("<Return>", self._on_open_click)
        self.bind("<Escape>", self._on_cancel_click)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    #endregion

    #region Public Methods
    def get_selected_path(self) -> str:
        """
        Summary:
            現在リストボックスで選択されているフォルダパスを返却します。
        Description:
            未選択の場合は空文字を返却します。
        Args:
            なし
        Returns:
            str - 選択中のフォルダパス（未選択時は空文字）。
        Example:
            path = fws_view_chat_template_folder_select_obj.get_selected_path()
            # -> 'C:/work/A'
        """
        selected_index: int | None = self.lst_folders.get_selected_index()
        if selected_index is None or selected_index >= len(self._candidates):
            return ""
        return self._candidates[selected_index]
    #endregion

    #region Private Methods
    def _on_open_click(self, _event: Any = None) -> None:
        """
        Summary:
            開く決定操作イベントを Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_OPEN_CLICK)

    def _on_cancel_click(self, _event: Any = None) -> None:
        """
        Summary:
            キャンセル操作イベントを Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_CANCEL_CLICK)

    def _on_close(self) -> None:
        """
        Summary:
            ウィンドウクローズイベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_FOLDER_SELECT_CLOSE)
    #endregion
#endregion
