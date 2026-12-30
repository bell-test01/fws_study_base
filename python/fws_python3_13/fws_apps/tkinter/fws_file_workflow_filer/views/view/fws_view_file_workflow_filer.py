"""
Summary:
    FWS 3ペインファイルワークフロー メイン画面のビューモジュール。
Description:
    FwsTk を継承したメインウィンドウの骨格配置（制御バー・プリセットバー・横3分割ペイン・ステータスバー）、
    共通フォントおよびテーマの初期化・再適用、および終了・リフレッシュ要求イベントの中継を行います。
Attachment:
    なし
Version:
    1.6.0.0
"""

#region imports
import tkinter as tk
from tkinter import font as tkfont
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_const_file_workflow_filer
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_preset_bar,
)
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_source_pane,
)
from fws_apps.tkinter.fws_file_workflow_filer.views.view.component import (
    fws_view_component_file_workflow_filer_work_pane,
)
#endregion


#region classes
class FwsViewFileWorkflowFiler(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        FWS 3ペインファイルワークフロー メインウィンドウクラス。
    Description:
        上部ウィンドウ制御バー、プリセットバー（フロー操作バー）、
        中央横3分割（左: 参照元 / 中央: 作業領域 / 右: 出力先）、
        下部ステータスバーの骨格を管理します。各ペインは公開属性経由で操作します。
    Example:
        fws_view_file_workflow_filer_obj = FwsViewFileWorkflowFiler()
        # -> <FwsViewFileWorkflowFiler object>
    """

    SCOPE_SOURCE: str = "source"
    """str - 参照元（左ペイン）イベント識別用スコープ名"""

    SCOPE_WORK: str = "work"
    """str - 作業領域（中央ペイン）イベント識別用スコープ名"""

    SCOPE_DEST: str = "dest"
    """str - 出力先（右ペイン）イベント識別用スコープ名"""

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ終了要求イベント名"""

    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 キーによるリフレッシュ要求イベント名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウの初期設定・骨格生成・イベント登録を完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_file_workflow_filer_obj = FwsViewFileWorkflowFiler()
            # -> <FwsViewFileWorkflowFiler object>
        """
        super().__init__()
        self.app_font: tkfont.Font
        """tkfont.Font - アプリ共通名前付きフォント"""
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バー"""
        self.fws_view_component_file_workflow_filer_preset_bar_obj: (
            fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar
        )
        """fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar - プリセット操作バー"""
        self.fws_paned_window_main_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 横3分割メインペイン"""
        self.fws_view_component_file_workflow_filer_source_pane_obj: (
            fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane
        )
        """fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane - 参照元（左ペイン）コンポーネント"""
        self.fws_view_component_file_workflow_filer_work_pane_obj: (
            fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane
        )
        """fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane - 作業領域（中央ペイン）コンポーネント"""
        self.fws_directory_explorer_dest_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        )
        """fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 出力先（右ペイン）ディレクトリエクスプローラ"""
        self.fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 共通ステータスバー"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            ウィンドウの基本属性・フォント・初期テーマを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(
            f"{fws_const_file_workflow_filer.WINDOW_TITLE} "
            f"v{fws_const_file_workflow_filer.APP_VERSION}"
        )
        self.set_window_size(
            fws_const_file_workflow_filer.DEFAULT_WINDOW_WIDTH,
            fws_const_file_workflow_filer.DEFAULT_WINDOW_HEIGHT,
        )
        fws_gui_util_window.set_min_size(
            self,
            fws_const_file_workflow_filer.MIN_WINDOW_WIDTH,
            fws_const_file_workflow_filer.MIN_WINDOW_HEIGHT,
        )
        self.app_font = tkfont.Font(
            self,
            family=fws_const_file_workflow_filer.APP_FONT_NAME,
            size=fws_const_file_workflow_filer.APP_FONT_SIZE,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False, app_font=self.app_font)

    def _create_widgets(self) -> None:
        """
        Summary:
            制御バー・プリセットバー（フロー操作バー）・横3分割ペイン・各コンポーネント・ステータスバーを骨格配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(
                self,
                initial_font_size=fws_const_file_workflow_filer.APP_FONT_SIZE,
                font_family=fws_const_file_workflow_filer.APP_FONT_NAME,
            )
        )
        self.fws_window_control_bar_obj.grid(row=0, column=0, sticky=tk.EW)

        self.fws_view_component_file_workflow_filer_preset_bar_obj = (
            fws_view_component_file_workflow_filer_preset_bar.FwsViewComponentFileWorkflowFilerPresetBar(
                self
            )
        )
        self.fws_view_component_file_workflow_filer_preset_bar_obj.grid(
            row=1,
            column=0,
            sticky=tk.EW,
            padx=6,
            pady=(6, 0),
        )

        self.rowconfigure(2, weight=1)
        self.fws_paned_window_main_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.fws_paned_window_main_obj.grid(
            row=2,
            column=0,
            sticky=tk.NSEW,
            padx=6,
            pady=6,
        )

        self.fws_view_component_file_workflow_filer_source_pane_obj = (
            fws_view_component_file_workflow_filer_source_pane.FwsViewComponentFileWorkflowFilerSourcePane(
                self.fws_paned_window_main_obj,
                event_scope=self.SCOPE_SOURCE,
            )
        )
        self.fws_paned_window_main_obj.add(
            self.fws_view_component_file_workflow_filer_source_pane_obj,
            weight=1,
        )

        self.fws_view_component_file_workflow_filer_work_pane_obj = (
            fws_view_component_file_workflow_filer_work_pane.FwsViewComponentFileWorkflowFilerWorkPane(
                self.fws_paned_window_main_obj,
                event_scope=self.SCOPE_WORK,
            )
        )
        self.fws_paned_window_main_obj.add(
            self.fws_view_component_file_workflow_filer_work_pane_obj,
            weight=1,
        )

        self.fws_directory_explorer_dest_obj = (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer(
                self.fws_paned_window_main_obj,
                title_text="出力先",
                dialog_title="出力先ディレクトリ選択",
                enable_row_stripe=True,
                enable_file_operations=True,
                enable_search=True,
                confirm_preview_limit=fws_const_file_workflow_filer.CONFIRM_DIALOG_MAX_PREVIEW_ITEMS,
                event_scope=self.SCOPE_DEST,
                style="Border.TFrame",
                padding=8,
            )
        )
        self.fws_paned_window_main_obj.add(
            self.fws_directory_explorer_dest_obj,
            weight=1,
        )

        # 初回描画時に共通マスタの既定3分割比率を反映（セッション復元がある場合は後から上書きされる）
        self.fws_paned_window_main_obj.set_sash_positions(
            (
                fws_const_file_workflow_filer.DEFAULT_MAIN_SASH_RATIO_1,
                fws_const_file_workflow_filer.DEFAULT_MAIN_SASH_RATIO_2,
            )
        )

        self.fws_status_bar_obj = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_const_file_workflow_filer.get_message(
                fws_const_file_workflow_filer.MSG_INFO_READY
            ),
        )
        self.fws_status_bar_obj.grid(row=3, column=0, sticky=tk.EW)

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
        # 独自ショートカットは Control+Alt 併用（F5 単体はツリー更新用）
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
    #endregion

    #region Public Methods
    def refresh_font_and_theme(self) -> None:
        """
        Summary:
            現在の文字サイズとカラーモードを維持したままフォント設定とテーマを全ウィジェットへ再適用します。
        Description:
            制御バーが保持している現在フォントサイズを取得し、名前付きフォント（app_font）および
            Tk 標準名前付きフォント群へ反映した上で、現在選択中のカラーモードで再配色します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_file_workflow_filer_obj.refresh_font_and_theme()
            # -> None
        """
        current_size: int = self.fws_window_control_bar_obj.get_font_size()
        self.app_font.configure(
            family=fws_const_file_workflow_filer.APP_FONT_NAME,
            size=current_size,
        )
        fws_gui_util_style.apply_font_size(
            self,
            current_size,
            font_family=fws_const_file_workflow_filer.APP_FONT_NAME,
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
