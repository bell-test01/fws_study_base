"""
Summary:
    ダイアログスクリプトツールのメイン画面ビューモジュール。
Description:
    fws_gui_wgt_window.FwsTk を継承したメインウィンドウクラスを定義し、
    上部ウィンドウ制御バー、中央横3ペイン構成（左上下: 台本一覧／実行記録一覧、
    中央: シーケンス本体、右上下: ステップ詳細／分岐・切替）、下部ステータスバーの骨格配置、
    および閉じる・ショートカット操作の中継を行います。
Attachment:
    なし
Version:
    1.0.0.0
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

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_branch_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_script_catalog_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_sequence_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_session_list_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_step_detail_pane,
)
#endregion


#region classes
class FwsViewDialogueScript(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        ダイアログスクリプトツールのメインウィンドウビュークラス。
    Description:
        1画面完結の横3ペイン構成を構築し、共通フォント・テーマ適用、
        フォーカス領域判定、およびウィンドウ・ショートカットイベントの中継を担います。
    Example:
        view = FwsViewDialogueScript()
        # -> <FwsViewDialogueScript object>
    """

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ閉じる操作通知イベント名"""

    EVENT_WIN_MAIN_SAVE_KEY_PRESS: str = "win_main_save_key_press"
    """str - Ctrl+S 保存操作通知イベント名"""

    EVENT_WIN_MAIN_NEW_KEY_PRESS: str = "win_main_new_key_press"
    """str - Ctrl+Alt+N 新規入力切替通知イベント名"""

    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 リフレッシュ要求通知イベント名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウを生成し、画面基本設定・ウィジェット・イベントバインドを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            view = FwsViewDialogueScript()
            # -> <FwsViewDialogueScript object>
        """
        super().__init__()
        self.app_font: tkfont.Font
        """tkfont.Font - アプリ共通名前付きフォント"""
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バー"""
        self.fws_paned_window_main_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 横3分割メインペイン"""
        self.fws_paned_window_left_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 左ペイン上下分割"""
        self.fws_paned_window_right_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 右ペイン上下分割"""
        self.script_catalog_pane_obj: (
            fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane
        )
        """FwsViewComponentDialogueScriptCatalogPane - 左上: 台本一覧"""
        self.session_list_pane_obj: (
            fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane
        )
        """FwsViewComponentDialogueSessionListPane - 左下: 実行記録一覧"""
        self.sequence_pane_obj: (
            fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane
        )
        """FwsViewComponentDialogueSequencePane - 中央: シーケンス本体"""
        self.step_detail_pane_obj: (
            fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane
        )
        """FwsViewComponentDialogueStepDetailPane - 右上: ステップ詳細"""
        self.branch_pane_obj: (
            fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane
        )
        """FwsViewComponentDialogueBranchPane - 右下: 分岐・切替"""
        self.fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 下部ステータスバー"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            ウィンドウ基本プロパティ・フォント・初期ライトテーマを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(
            f"{fws_const_dialogue_script.WINDOW_TITLE} v{fws_const_dialogue_script.APP_VERSION}"
        )
        self.set_window_size(
            fws_const_dialogue_script.DEFAULT_WINDOW_WIDTH,
            fws_const_dialogue_script.DEFAULT_WINDOW_HEIGHT,
        )
        fws_gui_util_window.set_min_size(
            self,
            fws_const_dialogue_script.MIN_WINDOW_WIDTH,
            fws_const_dialogue_script.MIN_WINDOW_HEIGHT,
        )
        self.app_font = tkfont.Font(
            self,
            family=fws_const_dialogue_script.APP_FONT_NAME,
            size=fws_const_dialogue_script.APP_FONT_SIZE,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False, app_font=self.app_font)

    def _create_widgets(self) -> None:
        """
        Summary:
            制御バー・横3分割メインペイン（左上下・中央・右上下）・ステータスバーを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(
                self,
                initial_font_size=fws_const_dialogue_script.APP_FONT_SIZE,
                font_family=fws_const_dialogue_script.APP_FONT_NAME,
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
        self.fws_paned_window_main_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.fws_paned_window_main_obj.grid(
            row=1,
            column=0,
            sticky=tk.NSEW,
            padx=8,
            pady=(4, 4),
        )

        # 左ペイン: 台本一覧 / 実行記録一覧
        self.fws_paned_window_left_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.fws_paned_window_main_obj,
            orient=tk.VERTICAL,
        )
        self.script_catalog_pane_obj = (
            fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane(
                self.fws_paned_window_left_obj
            )
        )
        self.session_list_pane_obj = (
            fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane(
                self.fws_paned_window_left_obj
            )
        )
        self.fws_paned_window_left_obj.add(self.script_catalog_pane_obj, weight=1)
        self.fws_paned_window_left_obj.add(self.session_list_pane_obj, weight=1)
        self.fws_paned_window_left_obj.set_sash_positions(
            (fws_const_dialogue_script.DEFAULT_LEFT_SASH_RATIO,)
        )

        # 中央ペイン: シーケンス本体
        self.sequence_pane_obj = (
            fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane(
                self.fws_paned_window_main_obj
            )
        )

        # 右ペイン: ステップ詳細 / 分岐・切替
        self.fws_paned_window_right_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.fws_paned_window_main_obj,
            orient=tk.VERTICAL,
        )
        self.step_detail_pane_obj = (
            fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane(
                self.fws_paned_window_right_obj
            )
        )
        self.branch_pane_obj = (
            fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane(
                self.fws_paned_window_right_obj
            )
        )
        self.fws_paned_window_right_obj.add(self.step_detail_pane_obj, weight=1)
        self.fws_paned_window_right_obj.add(self.branch_pane_obj, weight=1)
        self.fws_paned_window_right_obj.set_sash_positions(
            (fws_const_dialogue_script.DEFAULT_RIGHT_SASH_RATIO,)
        )

        self.fws_paned_window_main_obj.add(self.fws_paned_window_left_obj, weight=0)
        self.fws_paned_window_main_obj.add(self.sequence_pane_obj, weight=2)
        self.fws_paned_window_main_obj.add(self.fws_paned_window_right_obj, weight=1)
        self.fws_paned_window_main_obj.set_sash_positions(
            (
                fws_const_dialogue_script.DEFAULT_MAIN_SASH_RATIO_1,
                fws_const_dialogue_script.DEFAULT_MAIN_SASH_RATIO_2,
            )
        )

        self.fws_status_bar_obj = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_READY
            ),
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
            ウィンドウ終了・ショートカットキー・マウスホイール連動をバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        self.bind("<Control-s>", self._on_save_key_press)
        self.bind("<Control-S>", self._on_save_key_press)
        self.bind("<Control-Alt-n>", self._on_new_key_press)
        self.bind("<Control-Alt-N>", self._on_new_key_press)
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
    #endregion

    #region Public Methods
    def get_focused_pane_area(self) -> str:
        """
        Summary:
            現在フォーカスを持つウィジェットが属するペイン領域識別子を返却します。
        Args:
            なし
        Returns:
            str - 'script_catalog' / 'session_list' / 'sequence' / 'step_detail' / 'branch'。
        Example:
            area = view.get_focused_pane_area()
            # -> 'sequence'
        """
        focused_widget: tk.Misc | None = self.focus_get()
        current: Any = focused_widget
        while current is not None:
            if current is self.script_catalog_pane_obj:
                return "script_catalog"
            if current is self.session_list_pane_obj:
                return "session_list"
            if current is self.step_detail_pane_obj:
                return "step_detail"
            if current is self.branch_pane_obj:
                return "branch"
            if current is self.sequence_pane_obj:
                return "sequence"
            current = getattr(current, "master", None)
        return "sequence"

    def refresh_font_and_theme(self) -> None:
        """
        Summary:
            現在の文字サイズとカラーモードでフォントとテーマを全ウィジェットへ再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            view.refresh_font_and_theme()
            # -> None
        """
        current_size: int = self.fws_window_control_bar_obj.get_font_size()
        self.app_font.configure(
            family=fws_const_dialogue_script.APP_FONT_NAME,
            size=current_size,
        )
        fws_gui_util_style.apply_font_size(
            self,
            current_size,
            font_family=fws_const_dialogue_script.APP_FONT_NAME,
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
            ウィンドウ終了要求をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_MAIN_CLOSE)

    def _on_save_key_press(self, _event: tk.Event) -> Any:
        """
        Summary:
            Ctrl+S 保存操作をイベントハンドラへ中継します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            Any - ハンドラ戻り値。
        """
        return self.emit_event(self.EVENT_WIN_MAIN_SAVE_KEY_PRESS)

    def _on_new_key_press(self, _event: tk.Event) -> Any:
        """
        Summary:
            Ctrl+Alt+N 新規操作をイベントハンドラへ中継します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            Any - ハンドラ戻り値。
        """
        return self.emit_event(self.EVENT_WIN_MAIN_NEW_KEY_PRESS)

    def _on_refresh_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            Ctrl+Alt+F5 リフレッシュ要求をイベントハンドラへ中継します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播抑止用の "break"。
        """
        self.emit_event(self.EVENT_WIN_MAIN_REFRESH_KEY_PRESS)
        return "break"
    #endregion
#endregion
