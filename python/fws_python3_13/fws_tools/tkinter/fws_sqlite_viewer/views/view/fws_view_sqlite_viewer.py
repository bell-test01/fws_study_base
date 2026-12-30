"""
Summary:
    SQLite Viewer メイン画面のビューモジュール。
Description:
    FwsTk を継承したメインウィンドウの初期設定、ライトモードテーマ適用、
    上部バー群（ウィンドウ制御バー・ステータスバー・DB選択バー）、
    およびタブなし1画面構成の分割ペイン骨格（DBツリー・スキーマ詳細・
    SQLコードエディタ・クエリ結果）の配置を行います。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
import tkinter as tk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view.component import (
    fws_view_component_sqlite_viewer_code_editor,
    fws_view_component_sqlite_viewer_data_grid,
    fws_view_component_sqlite_viewer_db_bar,
    fws_view_component_sqlite_viewer_db_tree,
)
#endregion


#region classes
class FwsViewSqliteViewer(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        SQLite Viewer メインウィンドウクラス。
    Description:
        メインウィンドウのタイトル、初期サイズ、最小サイズ、カラーモードおよび
        4ペイン構成の骨格レイアウトを構築し、
        ウィンドウ終了要求をイベントディスパッチ機構へ通知します。
    Example:
        fws_view_sqlite_viewer_obj = FwsViewSqliteViewer()
        # -> <FwsViewSqliteViewer object>
    """

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ終了要求イベント名"""

    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 キーによるリフレッシュ要求イベント名"""

    SCOPE_SCHEMA: str = "schema"
    """str - スキーマ詳細グリッドのイベント振り分けスコープ名"""

    SCOPE_RESULT: str = "result"
    """str - クエリ結果グリッドのイベント振り分けスコープ名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウを初期化します。
        Description:
            基底クラスを初期化した上で、ウィンドウ設定・ウィジェット骨格配置・
            イベント接続を完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_obj = FwsViewSqliteViewer()
            # -> <FwsViewSqliteViewer object>
        """
        super().__init__()
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ最前面固定・透過度・ダークモード・文字サイズ制御バー"""
        self.fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 共通ステータスバー"""
        self.fws_view_component_sqlite_viewer_db_bar_obj: (
            fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar
        )
        """fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar - 参照DB選択バー"""
        self.pw_main: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - メイン左右分割ペイン"""
        self.pw_left: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 左側上下分割ペイン（DBツリー／スキーマ詳細）"""
        self.pw_right: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 右側上下分割ペイン（SQLエディタ／クエリ結果）"""
        self.fws_view_component_sqlite_viewer_db_tree_obj: (
            fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree
        )
        """fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree - DB・テーブル階層ツリー"""
        self.fws_view_component_sqlite_viewer_schema_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        )
        """fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid - スキーマ詳細グリッド"""
        self.fws_view_component_sqlite_viewer_code_editor_obj: (
            fws_view_component_sqlite_viewer_code_editor.FwsViewComponentSqliteViewerCodeEditor
        )
        """fws_view_component_sqlite_viewer_code_editor.FwsViewComponentSqliteViewerCodeEditor - SQLクエリエディタ"""
        self.fws_view_component_sqlite_viewer_result_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        )
        """fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid - クエリ結果グリッド"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            ウィンドウの基本属性および初期テーマを設定します。
        Description:
            タイトル、初期サイズ、最小サイズを設定し、clam テーマベースのライトモードと
            マウスホイール連鎖スクロールを有効化します。フォント設定は FwsWindowControlBar へ一元化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(
            f"{fws_const_sqlite_viewer.APP_NAME_ENGLISH} v{fws_const_sqlite_viewer.APP_VERSION}"
        )
        self.set_window_size(
            fws_const_sqlite_viewer.DEFAULT_WINDOW_WIDTH,
            fws_const_sqlite_viewer.DEFAULT_WINDOW_HEIGHT,
        )
        fws_gui_util_window.set_min_size(
            self,
            fws_const_sqlite_viewer.MIN_WINDOW_WIDTH,
            fws_const_sqlite_viewer.MIN_WINDOW_HEIGHT,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False)
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            メイン画面の上部バー群および4ペイン構成の主要コンポーネントを生成・配置します。
        Description:
            ウィンドウ制御バー（文字サイズ制御含む）、ステータスバー、DB選択バー、
            および左右／上下 FwsPanedWindow によるタブなし1画面骨格を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        # Border.TFrame 定義・カラーモード初期化済みの状態で生成し、初期テーマ・フォント適用を1回で完結させる
        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(
                self,
                min_font_size=fws_const_sqlite_viewer.MIN_APP_FONT_SIZE,
                max_font_size=fws_const_sqlite_viewer.MAX_APP_FONT_SIZE,
                initial_font_size=fws_const_sqlite_viewer.DEFAULT_APP_FONT_SIZE,
                font_family=fws_const_sqlite_viewer.APP_FONT_NAME,
            )
        )
        self.fws_window_control_bar_obj.grid(row=0, column=0, sticky=tk.EW)

        self.fws_status_bar_obj = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_INFO_READY
            ),
        )
        self.fws_status_bar_obj.grid(row=1, column=0, sticky=tk.EW)

        self.fws_view_component_sqlite_viewer_db_bar_obj = (
            fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar(
                self
            )
        )
        self.fws_view_component_sqlite_viewer_db_bar_obj.grid(
            row=2,
            column=0,
            sticky=tk.EW,
            padx=8,
            pady=(4, 0),
        )

        # タブなし1画面の左右・上下分割骨格（各ペイン中身は専用コンポーネントへ委譲）
        self.rowconfigure(3, weight=1)
        self.pw_main = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.pw_main.grid(row=3, column=0, sticky=tk.NSEW, padx=8, pady=(4, 8))

        self.pw_left = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.pw_main,
            orient=tk.VERTICAL,
        )
        self.pw_main.add(self.pw_left, weight=1)

        self.fws_view_component_sqlite_viewer_db_tree_obj = (
            fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree(
                self.pw_left,
                title_text="Tables",
                pin_first_root=True,
            )
        )
        self.pw_left.add(self.fws_view_component_sqlite_viewer_db_tree_obj, weight=1)

        self.fws_view_component_sqlite_viewer_schema_grid_obj = (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid(
                self.pw_left,
                title_text="Schema Details",
                enable_cell_copy_on_double_click=True,
                event_scope=self.SCOPE_SCHEMA,
            )
        )
        self.fws_view_component_sqlite_viewer_schema_grid_obj.configure_columns(
            [
                ("Name", "Column Name", 100, tk.W),
                ("Type", "Type", 80, tk.W),
                ("PK", "PK", 30, tk.W),
                ("Not Null", "Not Null", 60, tk.W),
            ]
        )
        self.pw_left.add(self.fws_view_component_sqlite_viewer_schema_grid_obj, weight=1)

        self.pw_right = fws_gui_wgt_paned_window.FwsPanedWindow(
            self.pw_main,
            orient=tk.VERTICAL,
        )
        self.pw_main.add(self.pw_right, weight=3)

        self.fws_view_component_sqlite_viewer_code_editor_obj = (
            fws_view_component_sqlite_viewer_code_editor.FwsViewComponentSqliteViewerCodeEditor(
                self.pw_right,
                title_text="SQL Query Editor",
                run_button_text="Run Query (Ctrl+Alt+X)",
            )
        )
        self.pw_right.add(self.fws_view_component_sqlite_viewer_code_editor_obj, weight=1)

        self.fws_view_component_sqlite_viewer_result_grid_obj = (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid(
                self.pw_right,
                title_text="Query Results",
                enable_inline_edit_request=True,
                event_scope=self.SCOPE_RESULT,
            )
        )
        self.pw_right.add(self.fws_view_component_sqlite_viewer_result_grid_obj, weight=3)

    def _bind_events(self) -> None:
        """
        Summary:
            ウィンドウイベントを内部中継メソッドへ接続します。
        Description:
            ウィンドウ閉じるボタン押下および Ctrl+Alt+F5 リフレッシュキーを
            内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        # 独自ショートカットは Control+Alt 併用
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
    #endregion

    #region Public Methods
    def refresh_font_and_theme(self) -> None:
        """
        Summary:
            現在のカラーモードと文字サイズを全ウィジェットへ再適用します。
        Description:
            制御バーが保持している文字サイズとダークモード状態を取得し、
            フォントサイズ（標準フォントファミリ指定）およびカラーモードを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_obj.refresh_font_and_theme()
            # -> None
        """
        updated_font = fws_gui_util_style.apply_font_size(
            self,
            self.fws_window_control_bar_obj.get_font_size(),
            font_family=fws_const_sqlite_viewer.APP_FONT_NAME,
        )
        fws_gui_util_style.apply_color_mode(
            self,
            is_dark=self.fws_window_control_bar_obj.get_dark_mode(),
            app_font=updated_font,
        )
    #endregion

    #region Private Methods
    def _on_main_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_MAIN_CLOSE を emit_event() で送出し、終了処理の実装は Event 層へ委譲します。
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
