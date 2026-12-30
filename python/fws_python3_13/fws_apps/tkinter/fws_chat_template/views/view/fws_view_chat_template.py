"""
Summary:
    チャットテンプレートアプリ メイン画面のビューモジュール。
Description:
    FwsTk を継承したメインウィンドウの骨格配置（制御バー・左右分割ペイン・
    左固定ヘッダー＋3タブ・右2タブ［時系列分割ペイン＋設定タブ］・ステータスバー）、
    共通フォントおよびテーマの初期化・再適用、および終了・リフレッシュ要求イベントの中継を行います。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style, fws_gui_util_widget, fws_gui_util_window
from fws_lib.gui.widgets import (
    fws_gui_wgt_paned_window,
    fws_gui_wgt_status_bar,
    fws_gui_wgt_window,
    fws_gui_wgt_window_control_bar,
)

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_description_pane,
    fws_view_component_chat_template_device_pane,
    fws_view_component_chat_template_engineer_pane,
    fws_view_component_chat_template_settings_pane,
    fws_view_component_chat_template_ticket_header,
    fws_view_component_chat_template_timeline_list,
    fws_view_component_chat_template_timeline_workspace,
)
#endregion


#region classes
class FwsViewChatTemplate(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        チャットテンプレートアプリ メインウィンドウクラス。
    Description:
        上部ウィンドウ制御バー、中央左右分割（左: 固定ヘッダー＋3タブ / 右: 時系列＋設定タブ）、
        下部ステータスバーの骨格を配置します。各ペインは公開属性経由で Event 層から直接操作します。
    Example:
        fws_view_chat_template_obj = FwsViewChatTemplate()
        # -> <FwsViewChatTemplate object>
    """

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ終了要求イベント名"""

    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 キーによるリフレッシュ要求イベント名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウの初期設定・骨格配置・イベント中継登録を完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj = FwsViewChatTemplate()
            # -> <FwsViewChatTemplate object>
        """
        super().__init__()
        self.app_font: tkfont.Font
        """tkfont.Font - アプリ共通名前付きフォント"""
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バー"""
        self.fws_paned_window_main_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 左右2分割メインペイン"""
        self.fws_ticket_header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        )
        """FwsViewComponentChatTemplateTicketHeader - 左ペイン上部固定チケットヘッダー"""
        self.nbk_left: ttk.Notebook
        """ttk.Notebook - 左ペイン3タブノートブック"""
        self.fws_description_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        )
        """FwsViewComponentChatTemplateDescriptionPane - Description・解析タブペイン"""
        self.fws_device_pane_obj: (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane
        )
        """FwsViewComponentChatTemplateDevicePane - 機器・予備品タブペイン"""
        self.fws_engineer_pane_obj: (
            fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane
        )
        """FwsViewComponentChatTemplateEngineerPane - 保守員タブペイン"""
        self.nbk_right: ttk.Notebook
        """ttk.Notebook - 右ペイン2タブノートブック"""
        self.fws_paned_window_timeline_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 時系列タブ左右分割ペイン"""
        self.fws_timeline_list_obj: (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList
        )
        """FwsViewComponentChatTemplateTimelineList - 時系列タスク一覧コンポーネント"""
        self.fws_timeline_workspace_obj: (
            fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace
        )
        """FwsViewComponentChatTemplateTimelineWorkspace - 時系列ワークスペースコンポーネント"""
        self.fws_settings_pane_obj: (
            fws_view_component_chat_template_settings_pane.FwsViewComponentChatTemplateSettingsPane
        )
        """FwsViewComponentChatTemplateSettingsPane - 設定タブペイン"""
        self.fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 共通ステータスバー"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            ウィンドウ基本属性・共通フォント・初期テーマおよびホイール連動を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(f"{fws_const_chat_template.WINDOW_TITLE} v{fws_const_chat_template.APP_VERSION}")
        self.set_window_size(
            fws_const_chat_template.DEFAULT_WINDOW_WIDTH,
            fws_const_chat_template.DEFAULT_WINDOW_HEIGHT,
        )
        fws_gui_util_window.set_min_size(
            self,
            fws_const_chat_template.MIN_WINDOW_WIDTH,
            fws_const_chat_template.MIN_WINDOW_HEIGHT,
        )
        self.app_font = tkfont.Font(
            self,
            family=fws_const_chat_template.APP_FONT_NAME,
            size=fws_const_chat_template.APP_FONT_SIZE,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False, app_font=self.app_font)
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            制御バー・左右分割ペイン・各タブコンポーネント・ステータスバーを骨格配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.fws_window_control_bar_obj = fws_gui_wgt_window_control_bar.FwsWindowControlBar(
            self,
            min_font_size=fws_const_chat_template.MIN_FONT_SIZE,
            max_font_size=fws_const_chat_template.MAX_FONT_SIZE,
            initial_font_size=fws_const_chat_template.APP_FONT_SIZE,
            font_family=fws_const_chat_template.APP_FONT_NAME,
        )
        self.fws_window_control_bar_obj.grid(row=0, column=0, sticky=tk.EW)

        self.rowconfigure(1, weight=1)
        self.fws_paned_window_main_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.fws_paned_window_main_obj.grid(row=1, column=0, sticky=tk.NSEW, padx=6, pady=6)

        # 左ペイン: 固定チケットヘッダー ＋ 3タブノートブック
        _frm_left: ttk.Frame = ttk.Frame(self.fws_paned_window_main_obj, style="Border.TFrame", padding=6)
        self.fws_paned_window_main_obj.add(_frm_left, weight=1)
        _frm_left.columnconfigure(0, weight=1)

        self.fws_ticket_header_obj = (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader(_frm_left)
        )
        self.fws_ticket_header_obj.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        _frm_left.rowconfigure(1, weight=1)
        self.nbk_left = ttk.Notebook(_frm_left)
        self.nbk_left.grid(row=1, column=0, sticky=tk.NSEW)

        self.fws_description_pane_obj = (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane(
                self.nbk_left,
                padding=6,
            )
        )
        self.fws_description_pane_obj.set_sash_positions((fws_const_chat_template.DEFAULT_DESC_SASH_RATIO,))
        self.nbk_left.add(self.fws_description_pane_obj, text="Description・解析")

        self.fws_device_pane_obj = (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane(
                self.nbk_left,
                padding=6,
            )
        )
        self.fws_device_pane_obj.set_sash_positions((fws_const_chat_template.DEFAULT_DEVICE_SASH_RATIO,))
        self.nbk_left.add(self.fws_device_pane_obj, text="機器・予備品")

        self.fws_engineer_pane_obj = (
            fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane(
                self.nbk_left,
                padding=6,
            )
        )
        self.nbk_left.add(self.fws_engineer_pane_obj, text="保守員")

        # 右ペイン: 時系列タブ（左右分割）＋ 設定タブ
        _frm_right: ttk.Frame = ttk.Frame(self.fws_paned_window_main_obj, style="Border.TFrame", padding=6)
        self.fws_paned_window_main_obj.add(_frm_right, weight=2)
        _frm_right.columnconfigure(0, weight=1)
        _frm_right.rowconfigure(0, weight=1)

        self.nbk_right = ttk.Notebook(_frm_right)
        self.nbk_right.grid(row=0, column=0, sticky=tk.NSEW)

        self.fws_paned_window_timeline_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.nbk_right,
            orient=tk.HORIZONTAL,
        )
        self.nbk_right.add(self.fws_paned_window_timeline_obj, text="時系列")

        self.fws_timeline_list_obj = (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList(
                self.fws_paned_window_timeline_obj,
                padding=6,
            )
        )
        self.fws_paned_window_timeline_obj.add(self.fws_timeline_list_obj, weight=1)

        self.fws_timeline_workspace_obj = (
            fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace(
                self.fws_paned_window_timeline_obj,
                padding=6,
            )
        )
        self.fws_timeline_workspace_obj.set_sash_positions((fws_const_chat_template.DEFAULT_WORKSPACE_SASH_RATIO,))
        self.fws_paned_window_timeline_obj.add(self.fws_timeline_workspace_obj, weight=2)
        self.fws_paned_window_timeline_obj.set_sash_positions((fws_const_chat_template.DEFAULT_TIMELINE_SASH_RATIO,))

        self.fws_settings_pane_obj = (
            fws_view_component_chat_template_settings_pane.FwsViewComponentChatTemplateSettingsPane(
                self.nbk_right,
                padding=6,
            )
        )
        self.nbk_right.add(self.fws_settings_pane_obj, text="設定")

        # 初回描画時の既定分割比率を設定（セッション復元がある場合は後から上書きされる）
        self.fws_paned_window_main_obj.set_sash_positions((fws_const_chat_template.DEFAULT_MAIN_SASH_RATIO,))

        self.fws_status_bar_obj = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_READY),
        )
        self.fws_status_bar_obj.grid(row=2, column=0, sticky=tk.EW)

        # 全コンポーネント配置後に子孫の tk 系ウィジェットと Treeview タグへ初期テーマを統一適用する
        fws_gui_util_style.apply_widget_theme(self)

    def _bind_events(self) -> None:
        """
        Summary:
            ウィンドウ終了要求および Ctrl+Alt+F5 リフレッシュキーを内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        # 独自ショートカットは Control+Alt 併用（F5 単体は廃止・部品固有操作へ譲渡）
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
    #endregion

    #region Public Methods
    def refresh_font_and_theme(self, font_size: int | None = None) -> None:
        """
        Summary:
            共通フォント設定と現在のカラーモードを全ウィジェットへ再適用します。
        Description:
            font_size 指定時はその値で、未指定時は現在の制御バー保持サイズで
            名前付きフォント app_font および Tk 標準名前付きフォント群を更新し、
            現在のカラーモードで全体を再配色します。
        Args:
            font_size: int | None - 適用するフォントサイズ。省略時は制御バーの現在サイズを使用。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.refresh_font_and_theme(10)
            # -> None
        """
        target_size: int = (
            font_size
            if font_size is not None
            else self.fws_window_control_bar_obj.get_font_size()
        )
        self.app_font.configure(family=fws_const_chat_template.APP_FONT_NAME, size=target_size)
        fws_gui_util_style.apply_font_size(
            self,
            target_size,
            font_family=fws_const_chat_template.APP_FONT_NAME,
        )
        fws_gui_util_style.apply_color_mode(
            self,
            is_dark=self.fws_window_control_bar_obj.get_dark_mode(),
            app_font=self.app_font,
        )
    #endregion

    #region Private Methods
    def _on_main_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_MAIN_CLOSE)

    def _on_refresh_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            Ctrl+Alt+F5 キー押下によるリフレッシュ要求をイベントハンドラへ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播抑止用の "break"。
        """
        self.emit_event(self.EVENT_WIN_MAIN_REFRESH_KEY_PRESS)
        return "break"
    #endregion
#endregion
