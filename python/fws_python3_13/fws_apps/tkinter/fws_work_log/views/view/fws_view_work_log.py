"""
Summary:
    行動記録ツールのメイン画面ビューモジュール。
Description:
    fws_gui_wgt_window.FwsTk を継承したメインウィンドウクラスを定義し、
    ウィンドウタイトル、サイズ、最小サイズ、共通フォント・初期テーマの設定、
    最上部のウィンドウ制御バー、中央横2ペイン構成（左: 行動記録［上: 検索・一覧 / 下: 登録・編集フォーム］、
    右: 用語集［上: 検索・一覧 / 下: 登録・編集フォーム］）、最下部のステータスバーの骨格配置、
    および閉じる・ショートカットキー操作のイベント通知を行います。
Attachment:
    なし
Version:
    1.2.0.0
"""
#region imports
import tkinter as tk
from tkinter import font as tkfont
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_apps.tkinter.fws_work_log.constant import fws_const_work_log
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_form_pane,
)
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_glossary_form_pane,
)
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_glossary_list_pane,
)
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_list_pane,
)
#endregion


#region classes
class FwsViewWorkLog(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        行動記録ツールのメインウィンドウビュークラス。
    Description:
        上部ウィンドウ制御バー、中央横2分割（左: 行動記録の上下分割［上: 検索・一覧 / 下: 登録・編集フォーム］、
        右: 用語集の上下分割［上: 検索・一覧 / 下: 登録・編集フォーム］）、下部ステータスバーの
        骨格配置と共通フォント・テーマ適用、および各種ショートカットの中継を担います。
        インスタンス化時点で画面基本設定・初期ウィジェット配置・イベントバインドが完了します。
    Example:
        fws_view_work_log_obj = FwsViewWorkLog()
        # -> <FwsViewWorkLog object>
    """

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ閉じる操作通知イベント名"""

    EVENT_WIN_MAIN_SAVE_KEY_PRESS: str = "win_main_save_key_press"
    """str - メインウィンドウ Ctrl+S 保存操作通知イベント名"""

    EVENT_WIN_MAIN_NEW_KEY_PRESS: str = "win_main_new_key_press"
    """str - メインウィンドウ Ctrl+Alt+N 新規入力切替通知イベント名"""

    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 キーによるリフレッシュ要求イベント名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウを生成し、画面基本設定・ウィジェット・イベントバインドを初期化します。
        Description:
            FwsTk の初期化に続けて _init_screen、_create_widgets、_bind_events を呼び出し、
            画面構築およびイベント接続を完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_work_log_obj = FwsViewWorkLog()
            # -> <FwsViewWorkLog object>
        """
        super().__init__()
        self.app_font: tkfont.Font
        """tkfont.Font - アプリ共通名前付きフォント"""
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バー"""
        self.fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - メイン横2分割ペイン"""
        self.fws_paned_window_work_log_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 左ペイン行動記録上下分割ペイン"""
        self.fws_view_component_work_log_list_pane_obj: (
            fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane
        )
        """fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane - 左上ペイン行動記録検索・一覧"""
        self.fws_view_component_work_log_form_pane_obj: (
            fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane
        )
        """fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane - 左下ペイン行動記録登録・編集フォーム"""
        self.fws_paned_window_glossary_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 右ペイン用語集上下分割ペイン"""
        self.fws_view_component_work_log_glossary_list_pane_obj: (
            fws_view_component_work_log_glossary_list_pane.FwsViewComponentWorkLogGlossaryListPane
        )
        """fws_view_component_work_log_glossary_list_pane.FwsViewComponentWorkLogGlossaryListPane - 右上ペイン用語集検索・一覧"""
        self.fws_view_component_work_log_glossary_form_pane_obj: (
            fws_view_component_work_log_glossary_form_pane.FwsViewComponentWorkLogGlossaryFormPane
        )
        """fws_view_component_work_log_glossary_form_pane.FwsViewComponentWorkLogGlossaryFormPane - 右下ペイン用語集登録・編集フォーム"""
        self.fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 下部共通ステータスバー"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            メインウィンドウの基本プロパティ・フォント・初期テーマを設定します。
        Description:
            共通マスタから読み込んだウィンドウサイズ・最小サイズ・フォントを適用し、
            ライトモードの配色スタイルで初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(
            f"{fws_const_work_log.WINDOW_TITLE} v{fws_const_work_log.APP_VERSION}"
        )
        self.set_window_size(
            fws_const_work_log.DEFAULT_WINDOW_WIDTH,
            fws_const_work_log.DEFAULT_WINDOW_HEIGHT,
        )
        fws_gui_util_window.set_min_size(
            self,
            fws_const_work_log.MIN_WINDOW_WIDTH,
            fws_const_work_log.MIN_WINDOW_HEIGHT,
        )
        self.app_font = tkfont.Font(
            self,
            family=fws_const_work_log.APP_FONT_NAME,
            size=fws_const_work_log.APP_FONT_SIZE,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False, app_font=self.app_font)

    def _create_widgets(self) -> None:
        """
        Summary:
            制御バー・横2分割メインペイン（行動記録上下分割／用語集上下分割）・ステータスバーを配置します。
        Description:
            row=0 にウィンドウ制御バー、row=1 に伸縮する横2分割メインペイン、
            row=2 にステータスバーを配置し、タブ切替なしで全機能を1画面完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(
                self,
                initial_font_size=fws_const_work_log.APP_FONT_SIZE,
                font_family=fws_const_work_log.APP_FONT_NAME,
            )
        )
        self.fws_window_control_bar_obj.grid(
            row=0,
            column=0,
            sticky=tk.EW,
            padx=8,
            pady=(8, 0),
        )

        self.rowconfigure(1, weight=1)
        self.fws_paned_window_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.fws_paned_window_obj.grid(
            row=1,
            column=0,
            sticky=tk.NSEW,
            padx=8,
            pady=(4, 4),
        )

        # 左ペイン: 行動記録（上: 検索・一覧 / 下: 登録・編集フォーム）
        self.fws_paned_window_work_log_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.fws_paned_window_obj,
            orient=tk.VERTICAL,
        )
        self.fws_view_component_work_log_list_pane_obj = (
            fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane(
                self.fws_paned_window_work_log_obj
            )
        )
        self.fws_view_component_work_log_form_pane_obj = (
            fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane(
                self.fws_paned_window_work_log_obj
            )
        )
        self.fws_paned_window_work_log_obj.add(
            self.fws_view_component_work_log_list_pane_obj,
            weight=1,
        )
        self.fws_paned_window_work_log_obj.add(
            self.fws_view_component_work_log_form_pane_obj,
            weight=0,
        )
        self.fws_paned_window_work_log_obj.set_sash_positions(
            (fws_const_work_log.DEFAULT_WORK_LOG_SASH_RATIO,)
        )

        # 右ペイン: 用語集（上: 検索・一覧 / 下: 登録・編集フォーム）
        self.fws_paned_window_glossary_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.fws_paned_window_obj,
            orient=tk.VERTICAL,
        )
        self.fws_view_component_work_log_glossary_list_pane_obj = (
            fws_view_component_work_log_glossary_list_pane.FwsViewComponentWorkLogGlossaryListPane(
                self.fws_paned_window_glossary_obj
            )
        )
        self.fws_view_component_work_log_glossary_form_pane_obj = (
            fws_view_component_work_log_glossary_form_pane.FwsViewComponentWorkLogGlossaryFormPane(
                self.fws_paned_window_glossary_obj
            )
        )
        self.fws_paned_window_glossary_obj.add(
            self.fws_view_component_work_log_glossary_list_pane_obj,
            weight=1,
        )
        self.fws_paned_window_glossary_obj.add(
            self.fws_view_component_work_log_glossary_form_pane_obj,
            weight=0,
        )
        self.fws_paned_window_glossary_obj.set_sash_positions(
            (fws_const_work_log.DEFAULT_GLOSSARY_SASH_RATIO,)
        )

        # 左（行動記録）と右（用語集）の2ペインを均等に伸縮させる
        self.fws_paned_window_obj.add(self.fws_paned_window_work_log_obj, weight=1)
        self.fws_paned_window_obj.add(self.fws_paned_window_glossary_obj, weight=1)
        self.fws_paned_window_obj.set_sash_positions(
            (fws_const_work_log.DEFAULT_MAIN_SASH_RATIO,)
        )

        self.fws_status_bar_obj = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_const_work_log.get_message(fws_const_work_log.MSG_INFO_READY),
        )
        self.fws_status_bar_obj.grid(
            row=2,
            column=0,
            sticky=tk.EW,
            padx=8,
            pady=(0, 8),
        )

    def _bind_events(self) -> None:
        """
        Summary:
            ウィンドウ終了要求、ショートカットキー、およびマウスホイール連動をバインドします。
        Description:
            WM_DELETE_WINDOW、Ctrl+S（OS標準特例）、Ctrl+Alt+N / Ctrl+Alt+F5（独自ショートカット）を
            内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        # 保存操作の OS 標準特例として Ctrl+S を割り当てる
        self.bind("<Control-s>", self._on_save_key_press)
        self.bind("<Control-S>", self._on_save_key_press)
        # 独自ショートカットは Control+Alt 併用
        self.bind("<Control-Alt-n>", self._on_new_key_press)
        self.bind("<Control-Alt-N>", self._on_new_key_press)
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
    #endregion

    #region Public Methods
    def is_glossary_pane_focused(self) -> bool:
        """
        Summary:
            現在フォーカスを持つウィジェットが右ペイン（用語集ペイン）配下にあるかを判定します。
        Description:
            Ctrl+S や Ctrl+Alt+N を現在操作中のペイン（行動記録側／用語集側）へ自動振り分けするために使用します。
        Args:
            なし
        Returns:
            bool - 用語集ペイン配下にフォーカスがある場合は True、それ以外は False。
        Example:
            is_glossary = fws_view_work_log_obj.is_glossary_pane_focused()
            # -> False
        """
        focused_widget: tk.Misc | None = self.focus_get()
        current: Any = focused_widget
        while current is not None:
            if current is self.fws_paned_window_glossary_obj:
                return True
            current = getattr(current, "master", None)
        return False

    def refresh_font_and_theme(self) -> None:
        """
        Summary:
            現在の文字サイズとカラーモードを維持したままフォント設定とテーマを全ウィジェットへ再適用します。
        Description:
            制御バーが保持している現在文字サイズ・ダークモード状態を取得し、
            名前付きフォントおよび全ウィジェット配色を再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_work_log_obj.refresh_font_and_theme()
            # -> None
        """
        current_size: int = self.fws_window_control_bar_obj.get_font_size()
        self.app_font.configure(
            family=fws_const_work_log.APP_FONT_NAME,
            size=current_size,
        )
        fws_gui_util_style.apply_font_size(
            self,
            current_size,
            font_family=fws_const_work_log.APP_FONT_NAME,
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

    def _on_save_key_press(self, _event: tk.Event) -> Any:
        """
        Summary:
            Ctrl+S キー押下による保存操作をイベントハンドラへ中継します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            Any - ハンドラの戻り値。未登録時は None。
        """
        return self.emit_event(self.EVENT_WIN_MAIN_SAVE_KEY_PRESS)

    def _on_new_key_press(self, _event: tk.Event) -> Any:
        """
        Summary:
            Ctrl+Alt+N キー押下による新規入力切替要求をイベントハンドラへ中継します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            Any - ハンドラの戻り値。未登録時は None。
        """
        return self.emit_event(self.EVENT_WIN_MAIN_NEW_KEY_PRESS)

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
