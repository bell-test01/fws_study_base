"""
Summary:
    マニュアルシートアプリのメイン画面ビューモジュール。
Description:
    fws_gui_wgt_window.FwsTk を継承したメインウィンドウクラスを定義し、
    ウィンドウタイトル、サイズ、最小サイズ、初期テーマの設定、
    最上部のウィンドウ制御バー（最前面固定・透過度調整）、
    左右分割ペイン（左ペインコンポーネント、右ペインコンポーネント）の配置、
    および閉じる操作・Ctrl+S 保存操作・Ctrl+Alt+F5 リフレッシュ操作のイベント通知（emit_event）を行います。
Attachment:
    なし
Version:
    1.2.0.0
"""
#region imports
import tkinter as tk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_editor_pane,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_list_pane,
)
#endregion


#region classes
class FwsViewManualSheet(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        マニュアルシートアプリのメインウィンドウビュークラス。
    Description:
        メインウィンドウの生成と画面基本設定（タイトル・サイズ・最小サイズ・カラーモード）、
        最上部へのウィンドウ制御バー（最前面固定・透過度調整）および
        左右分割ペイン（左: 原本・実行シート一覧ペイン、右: ヘッダ・連動シート＆ワークフロー・メモ欄ペイン）の
        骨格配置、ならびに閉じる操作・Ctrl+S キー押下操作のイベント中継を担います。
        インスタンス化時点で画面基本設定・初期ウィジェット配置・イベントバインドが完了します。
    Example:
        fws_view_manual_sheet_obj = FwsViewManualSheet()
        # -> <FwsViewManualSheet object>
    """

    EVENT_WIN_MAIN_CLOSE: str = "win_main_close"
    """str - メインウィンドウ閉じる操作通知イベント名"""
    EVENT_WIN_MAIN_SAVE_KEY_PRESS: str = "win_main_save_key_press"
    """str - メインウィンドウ Ctrl+S 保存操作通知イベント名"""
    EVENT_WIN_MAIN_REFRESH_KEY_PRESS: str = "win_main_refresh_key_press"
    """str - Ctrl+Alt+F5 キーによるリフレッシュ要求イベント名"""

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウを生成し、画面基本設定・ウィジェット・イベントバインドを初期化します。
        Description:
            FwsTk の初期化に続けて _init_screen、_create_widgets、_bind_events を呼び出し、
            インスタンス化時点でタイトル・サイズ・最小サイズ・カラーモードの設定、
            ウィンドウ制御バーおよび左右ペインコンポーネントの配置、
            ならびにウィンドウ閉じる操作・Ctrl+S 保存操作のバインドを完結させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj = FwsViewManualSheet()
            # -> <FwsViewManualSheet object>
        """
        super().__init__()
        self.fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ最前面固定・透過度制御バー"""
        self.fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - メイン左右分割ペイン"""
        self.fws_view_component_manual_sheet_list_pane_obj: fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane
        """fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane - 原本・実行シート一覧ペイン"""
        self.fws_view_component_manual_sheet_editor_pane_obj: fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        """fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane - ヘッダ・連動シート＆ワークフロー・メモ欄ペイン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

    def _init_screen(self) -> None:
        """
        Summary:
            メインウィンドウの基本プロパティとテーマを設定します。
        Description:
            定数モジュールからアプリ名・バージョン・ウィンドウサイズを取得して反映し、
            ライトモードの配色スタイルを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(
            f"{fws_const_manual_sheet.APP_NAME_ENGLISH} v{fws_const_manual_sheet.APP_VERSION}"
        )
        # 表示位置（X・Y座標）は OS 標準動作に任せるため、幅・高さのみを指定
        self.geometry(f"{fws_const_manual_sheet.DEFAULT_WINDOW_WIDTH}x{fws_const_manual_sheet.DEFAULT_WINDOW_HEIGHT}")
        self.minsize(
            fws_const_manual_sheet.MIN_WINDOW_WIDTH,
            fws_const_manual_sheet.MIN_WINDOW_HEIGHT,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark=False)

    def _create_widgets(self) -> None:
        """
        Summary:
            メインウィンドウに初期ウィジェットを生成・配置します。
        Description:
            最上部（row=0, column=0）にウィンドウ制御バー（最前面固定・透過度調整）を配置し、
            その下（row=1, column=0）に水平分割ペインを配置します。
            左ペインに原本・実行シート一覧ペインコンポーネント、
            右ペインにヘッダ・連動シート＆ワークフロー・メモ欄ペインコンポーネントを配置し、
            伸縮主体を右ペインへ割り当てます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        # Border.TFrame 定義・カラーモード初期化済みの状態で生成することで、初期テーマ適用を1回で完結させる
        self.fws_window_control_bar_obj = fws_gui_wgt_window_control_bar.FwsWindowControlBar(self)
        self.fws_window_control_bar_obj.grid(
            row=0,
            column=0,
            sticky=tk.EW,
            padx=8,
            pady=(8, 0),
        )

        self.rowconfigure(1, weight=1)
        self.fws_paned_window_obj = fws_gui_wgt_paned_window.FwsPanedWindow(self, orient=tk.HORIZONTAL)
        self.fws_paned_window_obj.grid(
            row=1,
            column=0,
            sticky=tk.NSEW,
            padx=8,
            pady=(4, 8),
        )

        self.fws_view_component_manual_sheet_list_pane_obj = (
            fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane(
                self.fws_paned_window_obj
            )
        )
        self.fws_view_component_manual_sheet_editor_pane_obj = (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane(
                self.fws_paned_window_obj
            )
        )

        # 左ペインは一覧幅基準とし、右ペインの方眼紙グリッドをウィンドウ伸縮主体にする
        self.fws_paned_window_obj.add(self.fws_view_component_manual_sheet_list_pane_obj, weight=0)
        self.fws_paned_window_obj.add(self.fws_view_component_manual_sheet_editor_pane_obj, weight=1)
        self.fws_paned_window_obj.set_sash_positions((fws_const_manual_sheet.DEFAULT_MAIN_SASH_RATIO,))

    def _bind_events(self) -> None:
        """
        Summary:
            メインウィンドウの閉じる操作および保存ショートカットキーをバインドします。
        Description:
            WM_DELETE_WINDOW プロトコルおよび Ctrl+S キー押下を内部中継メソッドへ接続し、
            emit_event() 経由で登録済みイベントハンドラへ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        # ファイル保存の OS 標準操作の特例として Ctrl+S を割り当てる
        self.bind("<Control-s>", self._on_save_key_press)
        self.bind("<Control-S>", self._on_save_key_press)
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
            フォントサイズおよびカラーモードを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.refresh_font_and_theme()
            # -> None
        """
        fws_gui_util_style.apply_font_size(
            self,
            self.fws_window_control_bar_obj.get_font_size(),
        )
        fws_gui_util_style.apply_color_mode(
            self,
            is_dark=self.fws_window_control_bar_obj.get_dark_mode(),
        )
    #endregion

    #region Private Methods
    def _on_main_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_MAIN_CLOSE を emit_event() で発火し、終了処理を Event 層へ委譲します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_MAIN_CLOSE)

    def _on_save_key_press(self, _event: tk.Event) -> Any:
        """
        Summary:
            Ctrl+S キー押下を保存イベントとしてハンドラへ中継します。
        Description:
            EVENT_WIN_MAIN_SAVE_KEY_PRESS を発火し、ハンドラの戻り値をそのまま返却します。
        Args:
            _event: tk.Event - Tkinter イベントオブジェクト。
        Returns:
            Any - ハンドラの戻り値。未登録時は None。
        """
        return self.emit_event(self.EVENT_WIN_MAIN_SAVE_KEY_PRESS)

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
