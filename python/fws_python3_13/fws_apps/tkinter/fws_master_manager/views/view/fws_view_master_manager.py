"""
Summary:
    FWS マスタ管理ツール メイン画面 View モジュール。
Description:
    ヘッダバー（DBパス表示・再読込・ダークモード切替）、3つの管理タブ（ttk.Notebook）、
    および下部ステータスバーを統括し、Event 層へ単一の公開インターフェースを提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    2.0.1.0
"""
#region imports
from collections.abc import Callable
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_tkinter
from fws_lib.gui.utils import fws_gui_util_window

from fws_apps.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_code_value,
)
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_message,
)
from fws_apps.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_tool,
)
from fws_apps.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_code_value_tab,
)
from fws_apps.tkinter.fws_master_manager.views.view.component import (
    fws_view_component_master_manager_message_tab,
)
from fws_apps.tkinter.fws_master_manager.views.view.component import (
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
            on_dark_mode_toggle=on_dark_mode,
            on_window_close=on_close,
            tool_tab_callbacks=tool_callbacks,
            message_tab_callbacks=message_callbacks,
            code_value_tab_callbacks=code_value_callbacks,
        )
        # -> FwsMasterManagerViewCallbacks(...)
    """

    on_reload_click: Callable[[], None]
    """Callable[[], None] - 再読込ボタン押下時コールバック"""
    on_dark_mode_toggle: Callable[[bool], None]
    """Callable[[bool], None] - ダークモードチェック切替時コールバック"""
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
        self._var_dark_mode: tk.BooleanVar = tk.BooleanVar(master=self, value=False)
        """tk.BooleanVar - ダークモード有効状態"""
        self._var_status: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - 下部ステータスバー表示文字列"""
        self._is_status_error: bool = False
        """bool - ステータスバー文字列のエラー配色フラグ"""

        self._btn_reload: ttk.Button
        """ttk.Button - マスタ再読込ボタン"""
        self._chk_dark_mode: ttk.Checkbutton
        """ttk.Checkbutton - ダークモード切替チェックボタン"""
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
        self.protocol("WM_DELETE_WINDOW", self._win_main_close)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header_bar()
        self._build_notebook()
        self._build_status_bar()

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

    def apply_theme(self, is_dark: bool, app_font: tuple[str, int]) -> None:
        """
        Summary:
            カラーモードおよび標準フォントを画面全体と全タブへ適用します。
        Args:
            is_dark: bool - ダークモードを有効化する場合は True。
            app_font: tuple[str, int] - (フォント名, フォントサイズ)。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_master_manager_obj.apply_theme(False, ("Meiryo UI", 9))
            # -> None
        """
        self._var_dark_mode.set(is_dark)
        fws_gui_util_style.apply_color_mode(self, is_dark, app_font=app_font)
        self._fws_view_component_master_manager_tool_tab_obj.refresh_theme()
        self._fws_view_component_master_manager_message_tab_obj.refresh_theme()
        self._fws_view_component_master_manager_code_value_tab_obj.refresh_theme()
        self._lbl_status.configure(
            foreground=fws_gui_util_style.get_status_fg_color(
                is_error=self._is_status_error
            )
        )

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
        fws_gui_util_tkinter.restore_geometry(self, f"{width}x{height}")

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
            上部ヘッダバー（DBパス表示・再読込・ダークモード切替）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_header: ttk.Frame = ttk.Frame(self, style="Border.TFrame", padding=(8, 4))
        frm_header.grid(row=0, column=0, sticky=tk.EW, padx=6, pady=(6, 4))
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
        self._btn_reload.grid(row=0, column=2, padx=(0, 10), sticky=tk.E)

        self._chk_dark_mode = ttk.Checkbutton(
            frm_header,
            text="ダークモード",
            variable=self._var_dark_mode,
            command=self._chk_dark_mode_click,
        )
        self._chk_dark_mode.grid(row=0, column=3, sticky=tk.E)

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
        self._nbk_main.grid(row=1, column=0, sticky=tk.NSEW, padx=6, pady=0)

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
        frm_status.grid(row=2, column=0, sticky=tk.EW, padx=6, pady=(4, 6))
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
        UserAction:
            再読込ボタンクリック - マスタ再読込コールバックを呼び出す。
        """
        self._callbacks.on_reload_click()

    def _chk_dark_mode_click(self) -> None:
        """
        Summary:
            ダークモードチェック切替を Event 層へ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ダークモードチェッククリック - 現在のチェック状態を通知してテーマを切り替える。
        """
        self._callbacks.on_dark_mode_toggle(self._var_dark_mode.get())

    def _win_main_close(self) -> None:
        """
        Summary:
            ウィンドウ終了要求を Event 層へ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ閉じるボタン押下 - 終了時コールバックを呼び出す。
        """
        self._callbacks.on_window_close()
    #endregion
#endregion
