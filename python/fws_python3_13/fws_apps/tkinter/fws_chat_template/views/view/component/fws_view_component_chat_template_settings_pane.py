"""
Summary:
    アプリ設定・マスタ再読込・共通マスタ参照設定確認タブコンポーネントモジュール。
Description:
    フォントサイズ変更フォーム、マスタ・設定再読込ボタン（Ctrl+Alt+F5対応）、
    および共通マスタから読み込んだURLテンプレート・ルートパス群を読み取り専用ツリーで表示します。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region classes
class FwsViewComponentChatTemplateSettingsPane(ttk.Frame):
    """
    Summary:
        フォント設定・マスタ再読込・参照設定一覧を提供する設定タブコンポーネント。
    Description:
        フォント適用ボタン・マスタ再読込ボタンのイベントを Event 層へ中継し、
        共通マスタ参照設定の確認ツリーを読み取り専用で表示します。
    Example:
        fws_settings_pane_obj = FwsViewComponentChatTemplateSettingsPane(parent)
        fws_settings_pane_obj.set_font_size(10)
        # -> <FwsViewComponentChatTemplateSettingsPane object>
    """

    EVENT_BTN_APPLY_FONT_CLICK: str = "btn_apply_font_click"
    """str - フォントサイズ適用ボタン押下イベント名"""
    EVENT_BTN_REFRESH_MASTER_CLICK: str = "btn_refresh_master_click"
    """str - マスタ・設定再読込ボタン押下イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            設定ペインコンポーネントを生成し、UI構築とイベント接続を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_settings_pane_obj = FwsViewComponentChatTemplateSettingsPane(parent)
            # -> <FwsViewComponentChatTemplateSettingsPane object>
        """
        super().__init__(parent, **kwargs)
        self._var_font_size: tk.StringVar = tk.StringVar(value="")
        """tk.StringVar - フォントサイズ入力値"""
        self.ent_font_size: ttk.Entry
        """ttk.Entry - フォントサイズ入力欄"""
        self.btn_apply_font: ttk.Button
        """ttk.Button - フォントサイズ適用ボタン"""
        self.btn_refresh_master: ttk.Button
        """ttk.Button - マスタ・設定再読込ボタン"""
        self.trv_master_settings: ttk.Treeview
        """ttk.Treeview - 共通マスタ参照設定確認ツリー"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            フォント設定行・再読込ボタン行・共通マスタ参照設定ツリーを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        # フォントサイズ設定行
        frm_font: ttk.Frame = ttk.Frame(self)
        frm_font.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        ttk.Label(frm_font, text="フォントサイズ:").pack(side=tk.LEFT, padx=(0, 4))
        self.ent_font_size = ttk.Entry(frm_font, textvariable=self._var_font_size, width=8)
        self.ent_font_size.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_apply_font = ttk.Button(frm_font, text="適用")
        self.btn_apply_font.pack(side=tk.LEFT)

        # マスタ・設定再読込行
        frm_refresh: ttk.Frame = ttk.Frame(self)
        frm_refresh.grid(row=1, column=0, sticky=tk.EW, pady=(0, 8))

        self.btn_refresh_master = ttk.Button(frm_refresh, text="マスタ・設定を再読込 (Ctrl+Alt+F5)")
        self.btn_refresh_master.pack(side=tk.LEFT)

        # 共通マスタ参照設定確認ツリー
        lbl_tree: ttk.Label = ttk.Label(self, text="共通マスタ参照設定（読み取り専用）")
        lbl_tree.grid(row=2, column=0, sticky=tk.W, pady=(0, 3))

        frm_tree: ttk.Frame = ttk.Frame(self)
        frm_tree.columnconfigure(0, weight=1)
        frm_tree.rowconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        frm_tree.grid(row=3, column=0, sticky=tk.NSEW)

        self.trv_master_settings = ttk.Treeview(
            frm_tree,
            columns=("key", "value"),
            show="headings",
            selectmode="browse",
        )
        self.trv_master_settings.heading("key", text="項目", anchor=tk.W)
        self.trv_master_settings.column("key", width=220, minwidth=140, anchor=tk.W, stretch=False)
        self.trv_master_settings.heading("value", text="値", anchor=tk.W)
        self.trv_master_settings.column("value", width=300, minwidth=140, anchor=tk.W, stretch=True)
        self.trv_master_settings.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(
            frm_tree,
            self.trv_master_settings,
            enable_vertical=True,
            enable_horizontal=True,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            フォント適用およびマスタ再読込ボタンを中継専用メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_apply_font.configure(command=self._on_apply_font_click)
        self.btn_refresh_master.configure(command=self._on_refresh_master_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_font_size_text(self) -> str:
        """
        Summary:
            フォントサイズ入力欄の文字列を前後トリム済みで取得します。
        Args:
            なし
        Returns:
            str - 入力文字列。
        Example:
            size_text = fws_settings_pane_obj.get_font_size_text()
            # -> '10'
        """
        return self._var_font_size.get().strip()

    def set_font_size(self, size: int) -> None:
        """
        Summary:
            フォントサイズ入力欄へ数値を設定します。
        Args:
            size: int - 設定するフォントサイズ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_settings_pane_obj.set_font_size(10)
            # -> None
        """
        self._var_font_size.set(str(size))

    def set_master_settings(self, items: list[tuple[str, str]]) -> None:
        """
        Summary:
            共通マスタ参照設定確認ツリーの内容を置き換えます。
        Args:
            items: list[tuple[str, str]] - (項目キー, 値) タプルのリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_settings_pane_obj.set_master_settings([("WORK_FOLDER_ROOT_PATH", "C:/work")])
            # -> None
        """
        self.trv_master_settings.delete(*self.trv_master_settings.get_children(""))
        for key, value in items:
            self.trv_master_settings.insert("", tk.END, values=(key, value))
    #endregion
    #endregion

    #region Private Methods
    def _on_apply_font_click(self) -> None:
        """
        Summary:
            フォントサイズ適用ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_APPLY_FONT_CLICK)

    def _on_refresh_master_click(self) -> None:
        """
        Summary:
            マスタ・設定再読込ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_REFRESH_MASTER_CLICK)
    #endregion
#endregion
