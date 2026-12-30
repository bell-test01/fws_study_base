"""
Summary:
    FWS マスタ管理ツール メイン画面 View モジュール。
Description:
    ウィンドウ制御バー（最前面固定・透過度・ダークモード・文字サイズ）、ヘッダバー（DBパス表示・再読込）、
    3つの管理タブ（ttk.Notebook）、および下部ステータスバーを統括し、Event 層へ単一の公開インターフェースを提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.1.0.0
"""
#region imports
from collections.abc import Callable
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_tools.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_code_value,
)
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_message,
)
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_tool,
)
from fws_tools.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_code_value_tab,
)
from fws_tools.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_message_tab,
)
from fws_tools.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_tool_tab,
)
#endregion


#region classes
@dataclass(frozen=True)
class FwsMasterManagerViewCallbacks:
    """
    Summary:
        メイン画面および各タブのコールバック束ねデータクラス。
    Description:
        メインウィンドウの共通操作コールバックと3タブ分の操作コールバックを保持します。
    Example:
        callbacks = FwsMasterManagerViewCallbacks(
            on_reload_click=on_reload,
            on_window_close=on_close,
            tool_tab_callbacks=tool_callbacks,
            message_tab_callbacks=message_callbacks,
            code_value_tab_callbacks=code_value_callbacks,
        )
        # -> FwsMasterManagerViewCallbacks(...)
    """

    on_reload_click: Callable[[], None]
    """Callable[[], None] - 再読込ボタン押下時コールバック"""
    on_window_close: Callable[[], None]
    """Callable[[], None] - ウィンドウ終了時コールバック"""
    tool_tab_callbacks: (
        fws_view_component_master_manager_tool_tab.FwsMasterManagerToolTabCallbacks
    )
    """FwsMasterManagerToolTabCallbacks - ツール管理タブコールバック束"""
    message_tab_callbacks: (
        fws_view_component_master_manager_message_tab.FwsMasterManagerMessageTabCallbacks
    )
    """FwsMasterManagerMessageTabCallbacks - メッセージ管理タブコールバック束"""
    code_value_tab_callbacks: (
        fws_view_component_master_manager_code_value_tab.FwsMasterManagerCodeValueTabCallbacks
    )
    """FwsMasterManagerCodeValueTabCallbacks - 固定値管理タブコールバック束"""


class FwsViewMasterManager(tk.Tk):
    """
    Summary:
        FWS マスタ管理ツール メインウィンドウ View クラス。
    Description:
        tk.Tk を継承したメインウィンドウとしてヘッダ・Notebook・ステータスバーを構築し、
        配下タブの操作・更新をすべて公開メソッド経由でカプセル化して提供します。
    Example:
        fws_view_master_manager_obj = FwsViewMasterManager()
        fws_view_master_manager_obj.set_callbacks(callbacks)
        fws_view_master_manager_obj.build_ui()
        # -> <FwsViewMasterManager object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウの基本設定および内部変数を初期化します。
        Description:
            ウィンドウタイトルと最小サイズを設定し、ウィジェットおよびバインド変数の宣言のみを行います。
            実際のUI生成は set_callbacks() 後に build_ui() で実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj = FwsViewMasterManager()
        """
        super().__init__()
        self.title(fws_const_master_manager.APP_NAME_JP)
        self.minsize(
            fws_const_master_manager.MIN_WINDOW_WIDTH,
            fws_const_master_manager.MIN_WINDOW_HEIGHT,
        )

        self._callbacks: FwsMasterManagerViewCallbacks
        """FwsMasterManagerViewCallbacks - Event層通知用コールバック束"""

        self._var_db_path: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - 接続中DBファイルパス表示文字列"""
        self._var_status: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - 下部ステータスバー表示文字列"""
        self._is_status_error: bool = False
        """bool - ステータスバー文字列のエラー配色フラグ"""
        self._is_ui_built: bool = False
        """bool - 全UIウィジェット生成完了フラグ（先行テーマ適用時の refresh_theme 早期ガード用）"""

        self.fws_window_control_bar_obj: (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar
        )
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バーウィジェット"""
        self._btn_reload: ttk.Button
        """ttk.Button - マスタ再読込ボタン"""
        self._lbl_db_path: ttk.Label
        """ttk.Label - DBファイルパス表示ラベル"""
        self._nbk_main: ttk.Notebook
        """ttk.Notebook - 管理対象切替ノートブック"""
        self._lbl_status: ttk.Label
        """ttk.Label - 下部ステータスバー表示ラベル"""

        self._fws_view_component_master_manager_tool_tab_obj: (
            fws_view_component_master_manager_tool_tab.FwsViewComponentMasterManagerToolTab
        )
        """FwsViewComponentMasterManagerToolTab - ツール管理タブコンポーネント"""
        self._fws_view_component_master_manager_message_tab_obj: (
            fws_view_component_master_manager_message_tab.FwsViewComponentMasterManagerMessageTab
        )
        """FwsViewComponentMasterManagerMessageTab - メッセージ管理タブコンポーネント"""
        self._fws_view_component_master_manager_code_value_tab_obj: (
            fws_view_component_master_manager_code_value_tab.FwsViewComponentMasterManagerCodeValueTab
        )
        """FwsViewComponentMasterManagerCodeValueTab - 固定値管理タブコンポーネント"""
    #endregion

    #region Public Methods
    def set_callbacks(self, callbacks: FwsMasterManagerViewCallbacks) -> None:
        """
        Summary:
            メイン画面および配下タブのコールバック束を登録します。
        Args:
            callbacks: FwsMasterManagerViewCallbacks - コールバック定義オブジェクト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_callbacks(callbacks)
            # -> None
        """
        self._callbacks = callbacks

    def build_ui(self) -> None:
        """
        Summary:
            メインウィンドウ全体のUIウィジェットを構築・配置します。
        Description:
            ヘッダバー、3タブを含む ttk.Notebook、ステータスバーを構築し、
            各タブへコールバックを注入して build_ui() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.build_ui()
            # -> None
        """
        # Border.TFrame スタイルを先に定義してから制御バーと各フレームを生成する
        fws_gui_util_style.apply_color_mode(self, False)
        self.protocol("WM_DELETE_WINDOW", self._win_main_close)
        self.bind("<Control-Alt-F5>", self._on_refresh_key_press)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(self)
        )
        self.fws_window_control_bar_obj.grid(
            row=0, column=0, sticky=tk.EW, padx=6, pady=(6, 0)
        )
        self._build_header_bar()
        self._build_notebook()
        self._build_status_bar()
        self._is_ui_built = True

    def set_db_path_text(self, db_path_text: str) -> None:
        """
        Summary:
            ヘッダバーの接続先DBパス表示を更新します。
        Args:
            db_path_text: str - 表示するデータベースファイルパス文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_db_path_text("C:/db/fws_master_common.db")
            # -> None
        """
        self._var_db_path.set(db_path_text)

    def set_status_message(self, message: str, is_error: bool = False) -> None:
        """
        Summary:
            下部ステータスバーの表示文言および文字色を更新します。
        Args:
            message: str - 表示するステータス文言。
            is_error: bool - エラー表示色にする場合は True。既定値は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_status_message("待機中")
            # -> None
        """
        self._is_status_error = is_error
        self._var_status.set(message)
        self._lbl_status.configure(
            foreground=fws_gui_util_style.get_status_fg_color(is_error=is_error)
        )

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて下部ステータスバーの文字色を更新します。
        Description:
            apply_widget_theme() の再帰走査から自動連動して呼び出されます。
            無限再帰防止のため内部から apply_widget_theme() / apply_color_mode() は呼び出しません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.refresh_theme()
            # -> None
        """
        # Border.TFrame 先行定義のための apply_color_mode() 呼び出し時は未生成のためスキップする
        if not self._is_ui_built:
            return
        self._lbl_status.configure(
            foreground=fws_gui_util_style.get_status_fg_color(
                is_error=self._is_status_error
            )
        )

    def apply_theme(
        self,
        font_family: str,
        font_size: int | None = None,
    ) -> None:
        """
        Summary:
            現在の制御バー設定（ダークモード・文字サイズ）を維持してフォントファミリとテーマを適用します。
        Args:
            font_family: str - 適用する標準フォントファミリ名。
            font_size: int | None - 適用するフォントサイズ（pt）。None の場合は制御バーの現在値を使用。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.apply_theme("Meiryo UI", 9)
            # -> None
        """
        is_dark: bool = self.fws_window_control_bar_obj.get_dark_mode()
        target_font_size: int = (
            self.fws_window_control_bar_obj.get_font_size()
            if font_size is None
            else font_size
        )
        # apply_font_size でファミリ・サイズを更新した上で apply_color_mode 経由で全子孫と refresh_theme() を連動させる
        updated_font = fws_gui_util_style.apply_font_size(
            self,
            target_font_size,
            font_family=font_family,
        )
        fws_gui_util_style.apply_color_mode(self, is_dark, app_font=updated_font)

    def restore_window_size(self, width: int, height: int) -> None:
        """
        Summary:
            ウィンドウの幅と高さを復元します（位置座標は変更しません）。
        Args:
            width: int - ウィンドウ幅（ピクセル）。
            height: int - ウィンドウ高さ（ピクセル）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.restore_window_size(1180, 760)
            # -> None
        """
        fws_gui_util_window.restore_geometry(self, f"{width}x{height}")

    def get_window_size(self) -> tuple[int, int] | None:
        """
        Summary:
            通常状態時のウィンドウサイズ（幅, 高さ）を取得します。
        Description:
            fws_gui_util_window.get_normal_window_size() へ委譲し、
            通常表示時のみ (ウィンドウ幅, ウィンドウ高さ) を返却します。
            最大化・最小化・未描画・破棄済み時は None を返却します。
        Args:
            なし
        Returns:
            tuple[int, int] | None - (ウィンドウ幅, ウィンドウ高さ) のタプル。取得不可時は None。
        Example:
            window_size = fws_view_master_manager_obj.get_window_size()
            # -> (1180, 760)
        """
        return fws_gui_util_window.get_normal_window_size(self)

    # --- ツール管理タブ委譲メソッド ---
    def set_tool_rows(
        self,
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool],
    ) -> None:
        """
        Summary:
            ツール管理タブの一覧表示を更新します。
        Args:
            models: list[FwsModelMasterManagerTool] - ツールModel一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_tool_rows(models)
        """
        self._fws_view_component_master_manager_tool_tab_obj.set_rows(models)

    def set_tool_form_data(
        self,
        fws_model_master_manager_tool_obj: fws_model_master_manager_tool.FwsModelMasterManagerTool,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            ツール管理タブの詳細フォームへモデル値を設定します。
        Args:
            fws_model_master_manager_tool_obj: FwsModelMasterManagerTool - ツールModel。
            is_edit_mode: bool - 編集モードフラグ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_tool_form_data(fws_model_master_manager_tool_obj, True)
        """
        self._fws_view_component_master_manager_tool_tab_obj.set_form_data(
            fws_model_master_manager_tool_obj, is_edit_mode
        )

    def reset_tool_form(
        self,
        default_tool_id: str,
        default_start_date: str,
        default_end_date: str,
    ) -> None:
        """
        Summary:
            ツール管理タブの詳細フォームを新規モードへ初期化します。
        Args:
            default_tool_id: str - 新規ツールID既定値。
            default_start_date: str - 適用開始日既定値。
            default_end_date: str - 適用終了日既定値。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.reset_tool_form("T0002", "2026-04-01", "9999-12-31")
        """
        self._fws_view_component_master_manager_tool_tab_obj.reset_form(
            default_tool_id, default_start_date, default_end_date
        )

    def get_tool_form_data(self) -> dict[str, str]:
        """
        Summary:
            ツール管理タブの詳細フォーム入力値を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 入力値辞書。
        Example:
            data = fws_view_master_manager_obj.get_tool_form_data()
        """
        return self._fws_view_component_master_manager_tool_tab_obj.get_form_data()

    def get_tool_filter_state(self) -> tuple[bool, str]:
        """
        Summary:
            ツール管理タブの絞り込み状態を取得します。
        Args:
            なし
        Returns:
            tuple[bool, str] - (有効のみ表示フラグ, キーワード)。
        Example:
            active_only, keyword = fws_view_master_manager_obj.get_tool_filter_state()
        """
        return self._fws_view_component_master_manager_tool_tab_obj.get_filter_state()

    def select_tool_row_by_pk(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            ツール管理タブの一覧で指定主キー行を選択状態にします。
        Args:
            tool_id: str - ツールID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.select_tool_row_by_pk("T0001", "2026-01-01")
        """
        self._fws_view_component_master_manager_tool_tab_obj.select_row_by_pk(
            tool_id, start_date
        )

    # --- メッセージ管理タブ委譲メソッド ---
    def set_message_tool_choices(self, choices: list[tuple[str, str]]) -> None:
        """
        Summary:
            メッセージ管理タブのツールID候補を更新します。
        Args:
            choices: list[tuple[str, str]] - (ツールID, ツール名) 一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_message_tool_choices(choices)
        """
        self._fws_view_component_master_manager_message_tab_obj.set_tool_choices(
            choices
        )

    def set_message_prefix_map(self, prefix_map: dict[str, str]) -> None:
        """
        Summary:
            メッセージ管理タブの種別プレフィックス候補マップを更新します。
        Args:
            prefix_map: dict[str, str] - {内部値: 表示名} 辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_message_prefix_map({'I': 'I (情報)', 'W': 'W (警告)'})
        """
        self._fws_view_component_master_manager_message_tab_obj.set_message_prefix_map(
            prefix_map
        )

    def get_selected_message_prefix(self) -> str:
        """
        Summary:
            メッセージ管理タブで選択中の種別プレフィックス内部値を取得します。
        Args:
            なし
        Returns:
            str - 選択中のプレフィックス内部値。
        Example:
            prefix = fws_view_master_manager_obj.get_selected_message_prefix()
        """
        return (
            self._fws_view_component_master_manager_message_tab_obj.get_selected_message_prefix()
        )

    def set_suggested_message_id(self, message_id: str) -> None:
        """
        Summary:
            メッセージ管理タブへ自動採番されたメッセージID候補を反映します。
        Args:
            message_id: str - 設定するメッセージID文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_suggested_message_id("I103")
        """
        self._fws_view_component_master_manager_message_tab_obj.set_suggested_message_id(
            message_id
        )

    def set_message_rows(
        self,
        models: list[fws_model_master_manager_message.FwsModelMasterManagerMessage],
    ) -> None:
        """
        Summary:
            メッセージ管理タブの一覧表示を更新します。
        Args:
            models: list[FwsModelMasterManagerMessage] - メッセージModel一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_message_rows(models)
        """
        self._fws_view_component_master_manager_message_tab_obj.set_rows(models)

    def set_message_form_data(
        self,
        fws_model_master_manager_message_obj: fws_model_master_manager_message.FwsModelMasterManagerMessage,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            メッセージ管理タブの詳細フォームへモデル値を設定します。
        Args:
            fws_model_master_manager_message_obj: FwsModelMasterManagerMessage - メッセージModel。
            is_edit_mode: bool - 編集モードフラグ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_message_form_data(fws_model_master_manager_message_obj, True)
        """
        self._fws_view_component_master_manager_message_tab_obj.set_form_data(
            fws_model_master_manager_message_obj, is_edit_mode
        )

    def reset_message_form(
        self,
        default_tool_id: str,
        default_start_date: str,
        default_end_date: str,
    ) -> None:
        """
        Summary:
            メッセージ管理タブの詳細フォームを新規モードへ初期化します。
        Args:
            default_tool_id: str - 初期ツールID。
            default_start_date: str - 適用開始日既定値。
            default_end_date: str - 適用終了日既定値。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.reset_message_form("T0000", "2026-04-01", "9999-12-31")
        """
        self._fws_view_component_master_manager_message_tab_obj.reset_form(
            default_tool_id, default_start_date, default_end_date
        )

    def get_message_form_data(self) -> dict[str, str]:
        """
        Summary:
            メッセージ管理タブの詳細フォーム入力値を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 入力値辞書。
        Example:
            data = fws_view_master_manager_obj.get_message_form_data()
        """
        return (
            self._fws_view_component_master_manager_message_tab_obj.get_form_data()
        )

    def get_message_filter_state(self) -> tuple[str, bool, str]:
        """
        Summary:
            メッセージ管理タブの絞り込み状態を取得します。
        Args:
            なし
        Returns:
            tuple[str, bool, str] - (ツールID, 有効のみ表示フラグ, キーワード)。
        Example:
            tool_id, active_only, keyword = fws_view_master_manager_obj.get_message_filter_state()
        """
        return (
            self._fws_view_component_master_manager_message_tab_obj.get_filter_state()
        )

    def select_message_row_by_pk(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            メッセージ管理タブの一覧で指定主キー行を選択状態にします。
        Args:
            tool_id: str - ツールID。
            message_id: str - メッセージID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.select_message_row_by_pk("T0000", "I001", "2026-01-01")
        """
        self._fws_view_component_master_manager_message_tab_obj.select_row_by_pk(
            tool_id, message_id, start_date
        )

    # --- 固定値管理タブ委譲メソッド ---
    def set_code_value_tool_choices(self, choices: list[tuple[str, str]]) -> None:
        """
        Summary:
            固定値管理タブのツールID候補を更新します。
        Args:
            choices: list[tuple[str, str]] - (ツールID, ツール名) 一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_code_value_tool_choices(choices)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_tool_choices(
            choices
        )

    def set_code_value_group_choices(self, group_ids: list[str]) -> None:
        """
        Summary:
            固定値管理タブのコードグループID候補を更新します。
        Args:
            group_ids: list[str] - コードグループID一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_code_value_group_choices(group_ids)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_group_choices(
            group_ids
        )

    def set_code_value_type_map(self, value_type_map: dict[str, str]) -> None:
        """
        Summary:
            固定値管理タブの値種別マップを更新します。
        Args:
            value_type_map: dict[str, str] - {内部値: 表示名} 辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_code_value_type_map(value_type_map)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_value_type_map(
            value_type_map
        )

    def set_suggested_code_value_defaults(
        self,
        code_id: str,
        display_order: int,
    ) -> None:
        """
        Summary:
            固定値管理タブへ自動採番されたコードID・表示順候補を反映します。
        Args:
            code_id: str - 設定するコードID候補。
            display_order: int - 設定する表示順候補。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_suggested_code_value_defaults("C001", 1)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_suggested_code_value_defaults(
            code_id, display_order
        )

    def set_code_value_rows(
        self,
        models: list[
            fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue
        ],
    ) -> None:
        """
        Summary:
            固定値管理タブの一覧表示を更新します。
        Args:
            models: list[FwsModelMasterManagerCodeValue] - 固定値Model一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_code_value_rows(models)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_rows(models)

    def set_code_value_form_data(
        self,
        fws_model_master_manager_code_value_obj: fws_model_master_manager_code_value.FwsModelMasterManagerCodeValue,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            固定値管理タブの詳細フォームへモデル値を設定します。
        Args:
            fws_model_master_manager_code_value_obj: FwsModelMasterManagerCodeValue - 固定値Model。
            is_edit_mode: bool - 編集モードフラグ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.set_code_value_form_data(fws_model_master_manager_code_value_obj, True)
        """
        self._fws_view_component_master_manager_code_value_tab_obj.set_form_data(
            fws_model_master_manager_code_value_obj, is_edit_mode
        )

    def reset_code_value_form(
        self,
        default_tool_id: str,
        default_code_group_id: str,
        default_start_date: str,
        default_end_date: str,
    ) -> None:
        """
        Summary:
            固定値管理タブの詳細フォームを新規モードへ初期化します。
        Args:
            default_tool_id: str - 初期ツールID。
            default_code_group_id: str - 初期コードグループID。
            default_start_date: str - 適用開始日既定値。
            default_end_date: str - 適用終了日既定値。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.reset_code_value_form("T0000", "APP_FONT", "2026-04-01", "9999-12-31")
        """
        self._fws_view_component_master_manager_code_value_tab_obj.reset_form(
            default_tool_id,
            default_code_group_id,
            default_start_date,
            default_end_date,
        )

    def get_code_value_form_data(self) -> dict[str, str]:
        """
        Summary:
            固定値管理タブの詳細フォーム入力値を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 入力値辞書。
        Example:
            data = fws_view_master_manager_obj.get_code_value_form_data()
        """
        return (
            self._fws_view_component_master_manager_code_value_tab_obj.get_form_data()
        )

    def get_code_value_filter_state(self) -> tuple[str, str, bool, str]:
        """
        Summary:
            固定値管理タブの絞り込み状態を取得します。
        Args:
            なし
        Returns:
            tuple[str, str, bool, str] - (ツールID, グループID, 有効のみ表示フラグ, キーワード)。
        Example:
            tool_id, group_id, active_only, keyword = fws_view_master_manager_obj.get_code_value_filter_state()
        """
        return (
            self._fws_view_component_master_manager_code_value_tab_obj.get_filter_state()
        )

    def select_code_value_row_by_pk(
        self,
        tool_id: str,
        code_group_id: str,
        code_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            固定値管理タブの一覧で指定主キー行を選択状態にします。
        Args:
            tool_id: str - ツールID。
            code_group_id: str - コードグループID。
            code_id: str - コードID。
            start_date: str - 適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.select_code_value_row_by_pk("T0000", "APP_FONT", "FONT_NAME", "2026-01-01")
        """
        self._fws_view_component_master_manager_code_value_tab_obj.select_row_by_pk(
            tool_id, code_group_id, code_id, start_date
        )
    #endregion

    #region Private Methods
    def _build_header_bar(self) -> None:
        """
        Summary:
            上部ヘッダバー（DBパス表示・再読込）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_header: ttk.Frame = ttk.Frame(self, style="Border.TFrame", padding=(8, 4))
        frm_header.grid(row=1, column=0, sticky=tk.EW, padx=6, pady=(4, 4))
        frm_header.columnconfigure(1, weight=1)

        lbl_db_title: ttk.Label = ttk.Label(frm_header, text="DB:")
        lbl_db_title.grid(row=0, column=0, padx=(0, 4), sticky=tk.W)

        self._lbl_db_path = ttk.Label(
            frm_header,
            textvariable=self._var_db_path,
            anchor=tk.W,
        )
        self._lbl_db_path.grid(row=0, column=1, padx=(0, 12), sticky=tk.EW)

        self._btn_reload = ttk.Button(
            frm_header,
            text="再読込",
            command=self._btn_reload_click,
        )
        self._btn_reload.grid(row=0, column=2, sticky=tk.E)

    def _build_notebook(self) -> None:
        """
        Summary:
            中央の ttk.Notebook および3つの管理タブを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._nbk_main = ttk.Notebook(self)
        self._nbk_main.grid(row=2, column=0, sticky=tk.NSEW, padx=6, pady=0)

        self._fws_view_component_master_manager_tool_tab_obj = (
            fws_view_component_master_manager_tool_tab.FwsViewComponentMasterManagerToolTab(
                self._nbk_main
            )
        )
        self._fws_view_component_master_manager_tool_tab_obj.set_callbacks(
            self._callbacks.tool_tab_callbacks
        )
        self._fws_view_component_master_manager_tool_tab_obj.build_ui()
        self._nbk_main.add(
            self._fws_view_component_master_manager_tool_tab_obj,
            text="ツール管理",
        )

        self._fws_view_component_master_manager_message_tab_obj = (
            fws_view_component_master_manager_message_tab.FwsViewComponentMasterManagerMessageTab(
                self._nbk_main
            )
        )
        self._fws_view_component_master_manager_message_tab_obj.set_callbacks(
            self._callbacks.message_tab_callbacks
        )
        self._fws_view_component_master_manager_message_tab_obj.build_ui()
        self._nbk_main.add(
            self._fws_view_component_master_manager_message_tab_obj,
            text="メッセージ管理",
        )

        self._fws_view_component_master_manager_code_value_tab_obj = (
            fws_view_component_master_manager_code_value_tab.FwsViewComponentMasterManagerCodeValueTab(
                self._nbk_main
            )
        )
        self._fws_view_component_master_manager_code_value_tab_obj.set_callbacks(
            self._callbacks.code_value_tab_callbacks
        )
        self._fws_view_component_master_manager_code_value_tab_obj.build_ui()
        self._nbk_main.add(
            self._fws_view_component_master_manager_code_value_tab_obj,
            text="固定値管理",
        )

    def _build_status_bar(self) -> None:
        """
        Summary:
            下部ステータスバーを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_status: ttk.Frame = ttk.Frame(self, style="Border.TFrame", padding=(8, 3))
        frm_status.grid(row=3, column=0, sticky=tk.EW, padx=6, pady=(4, 6))
        frm_status.columnconfigure(0, weight=1)

        self._lbl_status = ttk.Label(
            frm_status,
            textvariable=self._var_status,
            anchor=tk.W,
        )
        self._lbl_status.grid(row=0, column=0, sticky=tk.EW)

    def _btn_reload_click(self) -> None:
        """
        Summary:
            再読込ボタン押下を Event 層へ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._callbacks.on_reload_click()

    def _on_refresh_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に再読込処理を実行します。
        Args:
            _event: Any - Tkinter キーイベントオブジェクト（未使用）。
        Returns:
            str - 後続イベント伝播を抑止する "break"。
        """
        self._callbacks.on_reload_click()
        return "break"

    def _win_main_close(self) -> None:
        """
        Summary:
            ウィンドウ終了要求を Event 層へ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._callbacks.on_window_close()
    #endregion
#endregion
