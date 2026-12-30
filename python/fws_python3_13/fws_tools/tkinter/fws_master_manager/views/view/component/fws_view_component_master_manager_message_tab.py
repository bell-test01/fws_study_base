"""
Summary:
    FWS マスタ管理ツール「メッセージ管理」タブ View コンポーネントモジュール。
Description:
    メッセージマスタ（master_messages）の絞り込みバー（ツールID・有効のみ・キーワード）・
    一覧（Treeview）・詳細入力フォーム・操作ボタンバーを上下 PanedWindow 分割で提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_resize_grip
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_tools.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_tools.tkinter.fws_master_manager.views.model import (
    fws_model_master_manager_message,
)
#endregion


#region classes
@dataclass(frozen=True)
class FwsMasterManagerMessageTabCallbacks:
    """
    Summary:
        メッセージ管理タブのユーザー操作コールバック束ねデータクラス。
    Description:
        メッセージ管理タブから Event 層へ通知する各種操作ハンドラを保持します。
    Example:
        callbacks = FwsMasterManagerMessageTabCallbacks(
            on_filter_change=on_filter,
            on_row_select=on_select,
            on_new_click=on_new,
            on_save_click=on_save,
            on_copy_click=on_copy,
            on_retire_click=on_retire,
            on_delete_click=on_delete,
            on_export_tsv_click=on_export_tsv,
            on_import_tsv_click=on_import_tsv,
            on_auto_id_trigger=on_auto_id,
        )
        # -> FwsMasterManagerMessageTabCallbacks(...)
    """

    on_filter_change: Callable[[], None]
    """Callable[[], None] - 絞り込み条件変更時コールバック"""
    on_row_select: Callable[[tuple[str, str, str]], None]
    """Callable[[tuple[str, str, str]], None] - 一覧行選択時コールバック（引数: (tool_id, message_id, start_date)）"""
    on_new_click: Callable[[], None]
    """Callable[[], None] - 新規ボタン押下時コールバック"""
    on_save_click: Callable[[], None]
    """Callable[[], None] - 保存ボタン押下時コールバック"""
    on_copy_click: Callable[[], None]
    """Callable[[], None] - 複製（新世代）ボタン押下時コールバック"""
    on_retire_click: Callable[[], None]
    """Callable[[], None] - 廃止ボタン押下時コールバック"""
    on_delete_click: Callable[[], None]
    """Callable[[], None] - 物理削除ボタン押下時コールバック"""
    on_export_tsv_click: Callable[[], None]
    """Callable[[], None] - TSV出力ボタン押下時コールバック"""
    on_import_tsv_click: Callable[[], None]
    """Callable[[], None] - TSV取込ボタン押下時コールバック"""
    on_auto_id_trigger: Callable[[], None]
    """Callable[[], None] - ツールID・種別変更時の自動採番トリガーコールバック"""


class FwsViewComponentMasterManagerMessageTab(ttk.Frame):
    """
    Summary:
        メッセージ管理タブ UI コンポーネントクラス。
    Description:
        上下 ttk.PanedWindow 構成で上段にメッセージ一覧とツールID・有効・キーワード絞り込み、
        下段に複数行本文・説明対応の詳細フォームと操作ボタンバーを構築します。
    Example:
        fws_view_component_master_manager_message_tab_obj = FwsViewComponentMasterManagerMessageTab(notebook)
        fws_view_component_master_manager_message_tab_obj.set_callbacks(callbacks)
        fws_view_component_master_manager_message_tab_obj.build_ui()
        # -> <FwsViewComponentMasterManagerMessageTab object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc) -> None:
        """
        Summary:
            メッセージ管理タブの内部状態とバインド変数を初期化します。
        Description:
            UIウィジェットの生成は build_ui() で実施するため、本コンストラクタでは
            変数・内部マップおよび属性宣言のみを行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj = FwsViewComponentMasterManagerMessageTab(notebook)
        """
        super().__init__(parent)
        self._callbacks: FwsMasterManagerMessageTabCallbacks
        """FwsMasterManagerMessageTabCallbacks - Event層通知用コールバック束"""

        self._var_filter_tool_id: tk.StringVar = tk.StringVar(
            master=self,
            value=fws_const_master_manager.FILTER_ALL_LABEL,
        )
        """tk.StringVar - 絞り込み用ツール表示値"""
        self._var_active_only: tk.BooleanVar = tk.BooleanVar(master=self, value=True)
        """tk.BooleanVar - 有効のみ表示チェック状態"""
        self._var_keyword: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - キーワード絞り込み文字列"""

        self._var_tool_id: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: ツールID（表示文字列または直接入力）"""
        self._var_message_id: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: メッセージID"""
        self._var_start_date: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: 適用開始日"""
        self._var_end_date: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: 適用終了日"""

        self._filter_display_to_tool_id: dict[str, str] = {
            fws_const_master_manager.FILTER_ALL_LABEL: fws_const_master_manager.FILTER_ALL_VALUE
        }
        """dict[str, str] - 絞り込みコンボ表示文言 -> tool_id マップ"""
        self._form_display_to_tool_id: dict[str, str] = {}
        """dict[str, str] - フォームコンボ表示文言 -> tool_id マップ"""
        self._tool_id_to_display: dict[str, str] = {}
        """dict[str, str] - tool_id -> コンボ表示文言マップ"""
        self._message_prefix_map: dict[str, str] = {}
        """dict[str, str] - メッセージ種別プレフィックスの内部値 -> 表示名マップ"""
        self._row_pk_map: dict[str, tuple[str, str, str]] = {}
        """dict[str, tuple[str, str, str]] - Treeview iid -> 主キー (tool_id, message_id, start_date) マップ"""
        self._is_updating_tree: bool = False
        """bool - 一覧再描画・プログラム選択復元中の選択イベント抑止フラグ"""

        self._pnd_main: ttk.PanedWindow
        """ttk.PanedWindow - 上下分割ペインウィンドウ"""
        self._cmb_filter_tool_id: ttk.Combobox
        """ttk.Combobox - 絞り込み用ツール選択コンボボックス"""
        self._chk_active_only: ttk.Checkbutton
        """ttk.Checkbutton - 有効のみ表示チェックボタン"""
        self._ent_keyword: ttk.Entry
        """ttk.Entry - キーワード絞り込み入力欄"""
        self._btn_clear_filter: ttk.Button
        """ttk.Button - 絞り込みクリアボタン"""
        self._fws_debouncer_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - キーワード入力デバウンサー"""
        self._trv_messages: ttk.Treeview
        """ttk.Treeview - メッセージ一覧ツリービュー"""
        self._fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 下段フォームスクロールコンテナ"""
        self._cmb_tool_id: ttk.Combobox
        """ttk.Combobox - フォーム入力用ツールIDコンボボックス"""
        self._cmb_message_prefix: ttk.Combobox
        """ttk.Combobox - メッセージ種別プレフィックス選択コンボボックス"""
        self._ent_message_id: ttk.Entry
        """ttk.Entry - メッセージID入力欄"""
        self._ent_start_date: ttk.Entry
        """ttk.Entry - 適用開始日入力欄"""
        self._ent_end_date: ttk.Entry
        """ttk.Entry - 適用終了日入力欄"""
        self._txt_message_text: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - メッセージ本文入力欄"""
        self._txt_description: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 説明入力欄"""
        self._btn_new: ttk.Button
        """ttk.Button - 新規ボタン"""
        self._btn_save: ttk.Button
        """ttk.Button - 保存ボタン"""
        self._btn_copy: ttk.Button
        """ttk.Button - 複製（新世代）ボタン"""
        self._btn_retire: ttk.Button
        """ttk.Button - 廃止ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 物理削除ボタン"""
        self._btn_export_tsv: ttk.Button
        """ttk.Button - TSV出力ボタン"""
        self._btn_import_tsv: ttk.Button
        """ttk.Button - TSV取込ボタン"""
    #endregion

    #region Public Methods
    def set_callbacks(self, callbacks: FwsMasterManagerMessageTabCallbacks) -> None:
        """
        Summary:
            ユーザー操作時に呼び出すコールバック群を登録します。
        Args:
            callbacks: FwsMasterManagerMessageTabCallbacks - コールバック定義オブジェクト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_callbacks(callbacks)
            # -> None
        """
        self._callbacks = callbacks

    def build_ui(self) -> None:
        """
        Summary:
            メッセージ管理タブの全UIウィジェットを構築・配置します。
        Description:
            上下 PanedWindow、絞り込みバー、メッセージ一覧 Treeview、詳細フォーム、
            および操作ボタンバーを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.build_ui()
            # -> None
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._pnd_main = ttk.PanedWindow(self, orient=tk.VERTICAL)
        self._pnd_main.grid(row=0, column=0, sticky=tk.NSEW, padx=4, pady=4)

        frm_top: ttk.Frame = ttk.Frame(self._pnd_main, style="Border.TFrame", padding=6)
        frm_top.columnconfigure(0, weight=1)
        frm_top.rowconfigure(1, weight=1)
        self._pnd_main.add(frm_top, weight=3)

        self._build_filter_bar(frm_top)
        self._build_treeview(frm_top)

        frm_bottom: ttk.Frame = ttk.Frame(
            self._pnd_main,
            style="Border.TFrame",
            padding=6,
        )
        frm_bottom.columnconfigure(0, weight=1)
        frm_bottom.rowconfigure(0, weight=1)
        self._pnd_main.add(frm_bottom, weight=2)

        self._build_form_area(frm_bottom)
        self._build_action_bar(frm_bottom)
        self.refresh_theme()

    def set_tool_choices(self, choices: list[tuple[str, str]]) -> None:
        """
        Summary:
            絞り込みコンボおよびフォーム用ツールIDコンボの選択肢を更新します。
        Description:
            (tool_id, tool_name) のペアから「tool_id: tool_name」表示文字列を構築し、
            既存の選択値を可能な限り維持したままコンボボックス候補を更新します。
        Args:
            choices: list[tuple[str, str]] - (ツールID, ツール名) の一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_tool_choices([('T0000', '全アプリ共通'), ('T0001', 'FWS マスタ管理ツール')])
            # -> None
        """
        current_filter_tool_id: str = self._get_filter_tool_id()
        current_form_tool_id: str = self._extract_form_tool_id()

        self._filter_display_to_tool_id = {
            fws_const_master_manager.FILTER_ALL_LABEL: fws_const_master_manager.FILTER_ALL_VALUE
        }
        self._form_display_to_tool_id = {}
        self._tool_id_to_display = {}

        filter_values: list[str] = [fws_const_master_manager.FILTER_ALL_LABEL]
        form_values: list[str] = []
        for tool_id, tool_name in choices:
            display_label: str = f"{tool_id}: {tool_name}" if tool_name else tool_id
            self._filter_display_to_tool_id[display_label] = tool_id
            self._form_display_to_tool_id[display_label] = tool_id
            self._tool_id_to_display[tool_id] = display_label
            filter_values.append(display_label)
            form_values.append(display_label)

        self._cmb_filter_tool_id["values"] = filter_values
        if current_filter_tool_id in self._tool_id_to_display:
            self._var_filter_tool_id.set(
                self._tool_id_to_display[current_filter_tool_id]
            )
        else:
            self._var_filter_tool_id.set(fws_const_master_manager.FILTER_ALL_LABEL)

        self._cmb_tool_id["values"] = form_values
        if current_form_tool_id in self._tool_id_to_display:
            self._var_tool_id.set(self._tool_id_to_display[current_form_tool_id])

    def set_message_prefix_map(self, prefix_map: dict[str, str]) -> None:
        """
        Summary:
            メッセージ種別プレフィックスコンボボックスの選択肢辞書を設定します。
        Description:
            設計書 3-3 に準拠して list(map.values()) を選択肢へ設定し、
            現在の選択値を維持します。未選択時または候補外時は DEFAULT_MESSAGE_PREFIX を選択します。
        Args:
            prefix_map: dict[str, str] - {プレフィックス内部値: 表示名} の順序付き辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_message_prefix_map({'I': 'I (情報)', 'W': 'W (警告)'})
            # -> None
        """
        current_key: str = self.get_selected_message_prefix()
        self._message_prefix_map = dict(prefix_map)
        self._cmb_message_prefix["values"] = list(self._message_prefix_map.values())
        if current_key in self._message_prefix_map:
            self._cmb_message_prefix.set(self._message_prefix_map[current_key])
        elif (
            fws_const_master_manager.DEFAULT_MESSAGE_PREFIX
            in self._message_prefix_map
        ):
            self._cmb_message_prefix.set(
                self._message_prefix_map[
                    fws_const_master_manager.DEFAULT_MESSAGE_PREFIX
                ]
            )
        elif self._message_prefix_map:
            self._cmb_message_prefix.set(next(iter(self._message_prefix_map.values())))
        else:
            self._cmb_message_prefix.set("")

    def get_selected_message_prefix(self) -> str:
        """
        Summary:
            現在選択中のメッセージ種別プレフィックス内部値を取得します。
        Description:
            マップが空または未選択の場合は DEFAULT_MESSAGE_PREFIX を返却します。
        Args:
            なし
        Returns:
            str - 選択中のプレフィックス内部値（例: "I"）。
        Example:
            prefix = fws_view_component_master_manager_message_tab_obj.get_selected_message_prefix()
            # -> 'I'
        """
        if not self._message_prefix_map:
            return fws_const_master_manager.DEFAULT_MESSAGE_PREFIX
        current_index: int = self._cmb_message_prefix.current()
        keys: list[str] = list(self._message_prefix_map.keys())
        if 0 <= current_index < len(keys):
            return keys[current_index]
        return fws_const_master_manager.DEFAULT_MESSAGE_PREFIX

    def set_suggested_message_id(self, message_id: str) -> None:
        """
        Summary:
            自動採番されたメッセージID候補を入力欄へ反映します。
        Args:
            message_id: str - 設定するメッセージID文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_suggested_message_id("I103")
            # -> None
        """
        self._var_message_id.set(message_id)

    def set_rows(
        self,
        models: list[fws_model_master_manager_message.FwsModelMasterManagerMessage],
    ) -> None:
        """
        Summary:
            メッセージ一覧 Treeview の表示行を更新します。
        Description:
            既存行をクリアし、渡されたモデル一覧と状態別行タグを再構築します。
        Args:
            models: list[FwsModelMasterManagerMessage] - 表示対象のメッセージModel一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_rows(models)
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_messages)
            self._row_pk_map.clear()
            for idx, fws_model_master_manager_message_obj in enumerate(models):
                iid: str = f"message_row_{idx}"
                self._row_pk_map[iid] = (
                    fws_model_master_manager_message_obj.tool_id,
                    fws_model_master_manager_message_obj.message_id,
                    fws_model_master_manager_message_obj.start_date,
                )
                row_tag: str = self._resolve_row_tag(
                    idx, fws_model_master_manager_message_obj.status
                )
                self._trv_messages.insert(
                    "",
                    tk.END,
                    iid=iid,
                    values=(
                        fws_model_master_manager_message_obj.tool_id,
                        fws_model_master_manager_message_obj.message_id,
                        fws_model_master_manager_message_obj.status,
                        fws_model_master_manager_message_obj.start_date,
                        fws_model_master_manager_message_obj.end_date,
                        fws_model_master_manager_message_obj.message_preview,
                        fws_model_master_manager_message_obj.description_preview,
                    ),
                    tags=(row_tag,),
                )
        finally:
            self._is_updating_tree = False

    def set_form_data(
        self,
        fws_model_master_manager_message_obj: fws_model_master_manager_message.FwsModelMasterManagerMessage,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            指定モデルの値を詳細フォームへ反映し、主キー欄の編集可否を切り替えます。
        Args:
            fws_model_master_manager_message_obj: FwsModelMasterManagerMessage - 反映元のメッセージModel。
            is_edit_mode: bool - True の場合は編集モード（主キー保護）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.set_form_data(fws_model_master_manager_message_obj, is_edit_mode=True)
            # -> None
        """
        self._set_pk_readonly(is_edit_mode)
        self._var_tool_id.set(
            self._tool_id_to_display.get(
                fws_model_master_manager_message_obj.tool_id,
                fws_model_master_manager_message_obj.tool_id,
            )
        )
        self._var_message_id.set(fws_model_master_manager_message_obj.message_id)
        self._var_start_date.set(fws_model_master_manager_message_obj.start_date)
        self._var_end_date.set(fws_model_master_manager_message_obj.end_date)

        fws_gui_util_widget.clear_text_widget(self._txt_message_text.text_widget)
        self._txt_message_text.insert(
            "1.0", fws_model_master_manager_message_obj.message_text
        )

        fws_gui_util_widget.clear_text_widget(self._txt_description.text_widget)
        self._txt_description.insert(
            "1.0", fws_model_master_manager_message_obj.description
        )

    def reset_form(
        self,
        default_tool_id: str,
        default_start_date: str,
        default_end_date: str,
    ) -> None:
        """
        Summary:
            詳細フォームを新規登録用の初期状態へリセットします。
        Args:
            default_tool_id: str - 新規登録時の初期ツールID。
            default_start_date: str - 適用開始日の初期値。
            default_end_date: str - 適用終了日の初期値。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.reset_form("T0000", "2026-04-01", "9999-12-31")
            # -> None
        """
        self._set_pk_readonly(False)
        self._var_tool_id.set(
            self._tool_id_to_display.get(default_tool_id, default_tool_id)
        )
        self._var_message_id.set("")
        self._var_start_date.set(default_start_date)
        self._var_end_date.set(default_end_date)
        fws_gui_util_widget.clear_text_widget(self._txt_message_text.text_widget)
        fws_gui_util_widget.clear_text_widget(self._txt_description.text_widget)
        self._clear_tree_selection()

    def get_form_data(self) -> dict[str, str]:
        """
        Summary:
            詳細フォームの現在の入力値を辞書として取得します。
        Description:
            1行項目は前後空白をトリムし、コンボ表示文言からは内部ツールIDを解決します。
            複数行テキスト項目（message_text, description）は非トリムで取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 各入力項目キーと文字列値の辞書。
        Example:
            form_data = fws_view_component_master_manager_message_tab_obj.get_form_data()
            # -> {'tool_id': 'T0000', 'message_id': 'I001', ...}
        """
        return {
            "tool_id": self._extract_form_tool_id(),
            "message_id": self._var_message_id.get().strip(),
            "start_date": self._var_start_date.get().strip(),
            "end_date": self._var_end_date.get().strip(),
            "message_text": fws_gui_util_widget.get_all_text(self._txt_message_text.text_widget),
            "description": fws_gui_util_widget.get_all_text(self._txt_description.text_widget),
        }

    def get_filter_state(self) -> tuple[str, bool, str]:
        """
        Summary:
            現在の絞り込み状態（ツールID・有効のみ・キーワード）を取得します。
        Args:
            なし
        Returns:
            tuple[str, bool, str] - (ツールID, 有効のみ表示フラグ, キーワード文字列)。
        Example:
            tool_id, active_only, keyword = fws_view_component_master_manager_message_tab_obj.get_filter_state()
            # -> ('', True, '')
        """
        return (
            self._get_filter_tool_id(),
            self._var_active_only.get(),
            self._var_keyword.get().strip(),
        )

    def select_row_by_pk(
        self,
        tool_id: str,
        message_id: str,
        start_date: str,
    ) -> None:
        """
        Summary:
            指定主キーに一致する一覧行を選択状態にします。
        Args:
            tool_id: str - 選択対象のツールID。
            message_id: str - 選択対象のメッセージID。
            start_date: str - 選択対象の適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.select_row_by_pk("T0000", "I001", "2026-01-01")
            # -> None
        """
        target_pk: tuple[str, str, str] = (tool_id, message_id, start_date)
        for iid, row_pk in self._row_pk_map.items():
            if row_pk == target_pk:
                self._is_updating_tree = True
                try:
                    self._trv_messages.selection_set(iid)
                    self._trv_messages.focus(iid)
                    self._trv_messages.see(iid)
                finally:
                    self._is_updating_tree = False
                return

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに合わせて状態行タグおよびテキスト配色を再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_message_tab_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._trv_messages.tag_configure(
            "even_before",
            background=palette["stripe_even_bg"],
            foreground=palette["link_fg"],
        )
        self._trv_messages.tag_configure(
            "odd_before",
            background=palette["stripe_odd_bg"],
            foreground=palette["link_fg"],
        )
        self._trv_messages.tag_configure(
            "even_expired",
            background=palette["stripe_even_bg"],
            foreground=palette["disabled_fg"],
        )
        self._trv_messages.tag_configure(
            "odd_expired",
            background=palette["stripe_odd_bg"],
            foreground=palette["disabled_fg"],
        )
        fws_gui_util_style.apply_widget_theme(self._txt_message_text)
        fws_gui_util_style.apply_widget_theme(self._txt_description)
    #endregion

    #region Private Methods
    def _build_filter_bar(self, parent: ttk.Frame) -> None:
        """
        Summary:
            上段の絞り込みバーを構築します。
        Args:
            parent: ttk.Frame - 配置先の上段フレーム。
        Returns:
            None - 戻り値なし。
        """
        frm_filter: ttk.Frame = ttk.Frame(parent)
        frm_filter.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))
        frm_filter.columnconfigure(4, weight=1)

        lbl_tool: ttk.Label = ttk.Label(frm_filter, text="ツール:")
        lbl_tool.grid(row=0, column=0, padx=(0, 4), sticky=tk.W)

        self._cmb_filter_tool_id = ttk.Combobox(
            frm_filter,
            textvariable=self._var_filter_tool_id,
            values=[fws_const_master_manager.FILTER_ALL_LABEL],
            state="readonly",
            width=26,
        )
        self._cmb_filter_tool_id.grid(row=0, column=1, padx=(0, 12), sticky=tk.W)
        self._cmb_filter_tool_id.bind(
            "<<ComboboxSelected>>", self._cmb_filter_tool_select
        )

        self._chk_active_only = ttk.Checkbutton(
            frm_filter,
            text="有効のみ表示",
            variable=self._var_active_only,
            command=self._chk_active_only_click,
        )
        self._chk_active_only.grid(row=0, column=2, padx=(0, 12), sticky=tk.W)

        lbl_keyword: ttk.Label = ttk.Label(frm_filter, text="キーワード:")
        lbl_keyword.grid(row=0, column=3, padx=(0, 4), sticky=tk.W)

        self._ent_keyword = ttk.Entry(frm_filter, textvariable=self._var_keyword)
        self._ent_keyword.grid(row=0, column=4, padx=(0, 6), sticky=tk.EW)

        self._fws_debouncer_obj = fws_gui_util_widget.FwsDebouncer(
            self._ent_keyword,
            200,
            self._ent_keyword_change,
        )
        self._ent_keyword.bind("<KeyRelease>", self._fws_debouncer_obj.trigger)
        self._ent_keyword.bind("<Return>", self._ent_keyword_change)

        self._btn_clear_filter = ttk.Button(
            frm_filter,
            text="クリア",
            command=self._btn_clear_filter_click,
        )
        self._btn_clear_filter.grid(row=0, column=5, sticky=tk.E)

    def _build_treeview(self, parent: ttk.Frame) -> None:
        """
        Summary:
            上段のスクロールバー付きメッセージ一覧 Treeview を構築します。
        Args:
            parent: ttk.Frame - 配置先の上段フレーム。
        Returns:
            None - 戻り値なし。
        """
        frm_tree: ttk.Frame = ttk.Frame(parent)
        frm_tree.grid(row=1, column=0, sticky=tk.NSEW)
        frm_tree.columnconfigure(0, weight=1)
        frm_tree.rowconfigure(0, weight=1)

        self._trv_messages = ttk.Treeview(frm_tree)
        self._trv_messages.configure(
            columns=(
                "tool_id",
                "message_id",
                "status",
                "start_date",
                "end_date",
                "message_preview",
                "description",
            ),
            show="headings",
            selectmode="browse",
        )
        column_specs: list[tuple[str, str, int, str]] = [
            ("tool_id", "ツールID", 80, tk.W),
            ("message_id", "メッセージID", 100, tk.W),
            ("status", "状態", 75, tk.CENTER),
            ("start_date", "適用開始日", 100, tk.CENTER),
            ("end_date", "適用終了日", 100, tk.CENTER),
            ("message_preview", "メッセージ本文", 360, tk.W),
            ("description", "説明", 240, tk.W),
        ]
        for col_id, heading_text, col_width, anchor in column_specs:
            self._trv_messages.heading(col_id, text=heading_text)
            self._trv_messages.column(
                col_id,
                width=col_width,
                minwidth=60,
                anchor=anchor,
                stretch=(col_id == "message_preview"),
            )

        self._trv_messages.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(
            frm_tree,
            self._trv_messages,
            enable_vertical=True,
            enable_horizontal=True,
        )
        self._trv_messages.bind("<<TreeviewSelect>>", self._trv_messages_select)

    def _build_form_area(self, parent: ttk.Frame) -> None:
        """
        Summary:
            下段のスクロール対応詳細入力フォームを構築します。
        Args:
            parent: ttk.Frame - 配置先の下段フレーム。
        Returns:
            None - 戻り値なし。
        """
        self._fws_frame_scrolled_obj = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(
            parent
        )
        self._fws_frame_scrolled_obj.grid(row=0, column=0, sticky=tk.NSEW)

        frm_content: ttk.Frame = self._fws_frame_scrolled_obj.content_frame
        for col_idx in (1, 3):
            frm_content.columnconfigure(col_idx, weight=1)

        lbl_tool: ttk.Label = ttk.Label(frm_content, text="ツールID *")
        lbl_tool.grid(row=0, column=0, padx=(0, 6), pady=3, sticky=tk.W)
        self._cmb_tool_id = ttk.Combobox(
            frm_content,
            textvariable=self._var_tool_id,
            state="normal",
        )
        self._cmb_tool_id.grid(row=0, column=1, padx=(0, 12), pady=3, sticky=tk.EW)
        self._cmb_tool_id.bind("<<ComboboxSelected>>", self._cmb_auto_id_change)
        self._cmb_tool_id.bind("<FocusOut>", self._cmb_auto_id_change)

        lbl_message_id: ttk.Label = ttk.Label(frm_content, text="メッセージID *")
        lbl_message_id.grid(row=0, column=2, padx=(0, 6), pady=3, sticky=tk.W)
        frm_message_id: ttk.Frame = ttk.Frame(frm_content)
        frm_message_id.grid(row=0, column=3, padx=(0, 12), pady=3, sticky=tk.EW)
        frm_message_id.columnconfigure(1, weight=1)
        self._cmb_message_prefix = ttk.Combobox(
            frm_message_id,
            state="readonly",
            width=14,
        )
        self._cmb_message_prefix.grid(row=0, column=0, padx=(0, 4), sticky=tk.W)
        self._cmb_message_prefix.bind(
            "<<ComboboxSelected>>", self._cmb_auto_id_change
        )
        self._ent_message_id = ttk.Entry(
            frm_message_id,
            textvariable=self._var_message_id,
        )
        self._ent_message_id.grid(row=0, column=1, sticky=tk.EW)
        self._ent_start_date = self._add_labeled_entry(
            frm_content, 1, 0, "適用開始日 *", self._var_start_date
        )
        self._ent_end_date = self._add_labeled_entry(
            frm_content, 1, 2, "適用終了日 *", self._var_end_date
        )

        lbl_msg_text: ttk.Label = ttk.Label(frm_content, text="メッセージ本文 *")
        lbl_msg_text.grid(row=2, column=0, padx=(0, 6), pady=(4, 4), sticky=tk.NW)
        frm_message_text: ttk.Frame = ttk.Frame(frm_content)
        frm_message_text.columnconfigure(0, weight=1)
        frm_message_text.rowconfigure(0, weight=1)
        self._txt_message_text = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_message_text,
            height=5,
            wrap=tk.WORD,
            undo=True,
        )
        self._txt_message_text.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_wgt_resize_grip.FwsResizeGrip(
            frm_message_text,
            target_widget=self._txt_message_text.text_widget,
            min_lines=3,
            max_lines=20,
        ).grid(row=1, column=0, sticky=tk.EW)
        frm_message_text.grid(
            row=2,
            column=1,
            columnspan=3,
            pady=(4, 4),
            sticky=tk.EW,
        )

        lbl_desc: ttk.Label = ttk.Label(frm_content, text="説明")
        lbl_desc.grid(row=3, column=0, padx=(0, 6), pady=(4, 4), sticky=tk.NW)
        frm_description: ttk.Frame = ttk.Frame(frm_content)
        frm_description.columnconfigure(0, weight=1)
        frm_description.rowconfigure(0, weight=1)
        self._txt_description = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_description,
            height=5,
            wrap=tk.WORD,
            undo=True,
        )
        self._txt_description.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_wgt_resize_grip.FwsResizeGrip(
            frm_description,
            target_widget=self._txt_description.text_widget,
            min_lines=3,
            max_lines=20,
        ).grid(row=1, column=0, sticky=tk.EW)
        frm_description.grid(
            row=3,
            column=1,
            columnspan=3,
            pady=(4, 4),
            sticky=tk.EW,
        )

    def _build_action_bar(self, parent: ttk.Frame) -> None:
        """
        Summary:
            下段下部の固定操作ボタンバーを構築します。
        Args:
            parent: ttk.Frame - 配置先の下段フレーム。
        Returns:
            None - 戻り値なし。
        """
        frm_actions: ttk.Frame = ttk.Frame(parent)
        frm_actions.grid(row=1, column=0, sticky=tk.EW, pady=(6, 0))

        self._btn_new = ttk.Button(
            frm_actions,
            text="新規",
            command=partial(self._handle_action_click, "new"),
        )
        self._btn_save = ttk.Button(
            frm_actions,
            text="保存",
            command=partial(self._handle_action_click, "save"),
        )
        self._btn_copy = ttk.Button(
            frm_actions,
            text="複製（新世代）",
            command=partial(self._handle_action_click, "copy"),
        )
        self._btn_retire = ttk.Button(
            frm_actions,
            text="廃止",
            command=partial(self._handle_action_click, "retire"),
        )
        self._btn_delete = ttk.Button(
            frm_actions,
            text="物理削除",
            command=partial(self._handle_action_click, "delete"),
        )

        for btn_widget in (
            self._btn_new,
            self._btn_save,
            self._btn_copy,
            self._btn_retire,
            self._btn_delete,
        ):
            btn_widget.pack(side=tk.LEFT, padx=(0, 6))

        self._btn_export_tsv = ttk.Button(
            frm_actions,
            text="TSV出力",
            command=partial(self._handle_action_click, "export_tsv"),
        )
        self._btn_import_tsv = ttk.Button(
            frm_actions,
            text="TSV取込",
            command=partial(self._handle_action_click, "import_tsv"),
        )
        # 右端の並びを [TSV出力] [TSV取込] にするため先に TSV取込 を RIGHT へ配置する
        self._btn_import_tsv.pack(side=tk.RIGHT, padx=(6, 0))
        self._btn_export_tsv.pack(side=tk.RIGHT, padx=(6, 0))

    def _add_labeled_entry(
        self,
        parent: ttk.Frame,
        row: int,
        col: int,
        label_text: str,
        text_var: tk.StringVar,
    ) -> ttk.Entry:
        """
        Summary:
            ラベルと 1 行 Entry のペアを指定グリッド位置へ配置します。
        Args:
            parent: ttk.Frame - 配置先フレーム。
            row: int - 行インデックス。
            col: int - ラベル列インデックス。
            label_text: str - ラベル表示文言。
            text_var: tk.StringVar - バインド変数。
        Returns:
            ttk.Entry - 生成した Entry ウィジェット。
        """
        lbl_field: ttk.Label = ttk.Label(parent, text=label_text)
        lbl_field.grid(row=row, column=col, padx=(0, 6), pady=3, sticky=tk.W)

        ent_field: ttk.Entry = ttk.Entry(parent, textvariable=text_var)
        ent_field.grid(row=row, column=col + 1, padx=(0, 12), pady=3, sticky=tk.EW)
        return ent_field

    def _set_pk_readonly(self, is_readonly: bool) -> None:
        """
        Summary:
            主キー欄（ツールID・メッセージID・適用開始日）の編集可否を切り替えます。
        Args:
            is_readonly: bool - True の場合は編集不可（保護）、False の場合は編集可。
        Returns:
            None - 戻り値なし。
        """
        self._cmb_tool_id.configure(state="disabled" if is_readonly else "normal")
        self._cmb_message_prefix.configure(
            state="disabled" if is_readonly else "readonly"
        )
        entry_state: str = "readonly" if is_readonly else "normal"
        self._ent_message_id.configure(state=entry_state)
        self._ent_start_date.configure(state=entry_state)

    def _get_filter_tool_id(self) -> str:
        """
        Summary:
            絞り込みコンボボックスの現在選択表示文言から内部ツールIDを解決します。
        Args:
            なし
        Returns:
            str - 内部ツールID（全件選択時は空文字）。
        """
        display_text: str = self._var_filter_tool_id.get()
        return self._filter_display_to_tool_id.get(
            display_text,
            fws_const_master_manager.FILTER_ALL_VALUE,
        )

    def _extract_form_tool_id(self) -> str:
        """
        Summary:
            フォームのツールIDコンボ入力文字列から内部ツールIDを抽出します。
        Description:
            候補辞書に完全一致する場合はその内部値を返し、未登録ツールIDの手入力や
            編集時はコロン区切り先頭（コロン無し時は入力文字列そのまま）を返します。
        Args:
            なし
        Returns:
            str - 抽出されたツールID文字列。
        """
        raw_text: str = self._var_tool_id.get().strip()
        if raw_text in self._form_display_to_tool_id:
            return self._form_display_to_tool_id[raw_text]
        return raw_text.split(":", 1)[0].strip()

    def _clear_tree_selection(self) -> None:
        """
        Summary:
            Treeview の現在の選択状態をイベント抑止付きで解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_iids: tuple[str, ...] = self._trv_messages.selection()
        if not selected_iids:
            return
        self._is_updating_tree = True
        try:
            self._trv_messages.selection_remove(*selected_iids)
        finally:
            self._is_updating_tree = False

    def _resolve_row_tag(self, row_index: int, status: str) -> str:
        """
        Summary:
            行番号の偶奇と有効状態から適用すべき Treeview タグ名を決定します。
        Args:
            row_index: int - 0 始まりの行インデックス。
            status: str - 状態表示文言。
        Returns:
            str - Treeview 行タグ名。
        """
        stripe: str = "even" if row_index % 2 == 0 else "odd"
        if status == fws_const_master_manager.STATUS_BEFORE:
            return f"{stripe}_before"
        if status == fws_const_master_manager.STATUS_EXPIRED:
            return f"{stripe}_expired"
        return stripe

    def _cmb_filter_tool_select(self, _event: Any = None) -> None:
        """
        Summary:
            絞り込みツール選択変更時に一覧再検索を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール絞り込みコンボ変更 - 絞り込み条件変更コールバックを呼び出す。
        """
        self._callbacks.on_filter_change()

    def _cmb_auto_id_change(self, _event: Any = None) -> None:
        """
        Summary:
            フォームのツールIDまたはメッセージ種別変更時に自動採番更新を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツールIDまたは種別プレフィックス変更 - 自動採番トリガーコールバックを呼び出す。
        """
        self._callbacks.on_auto_id_trigger()

    def _chk_active_only_click(self) -> None:
        """
        Summary:
            有効のみ表示チェック変更時に絞り込み更新を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            有効のみ表示チェッククリック - 絞り込み条件変更コールバックを呼び出す。
        """
        self._callbacks.on_filter_change()

    def _ent_keyword_change(self, _event: Any = None) -> None:
        """
        Summary:
            キーワード入力確定またはデバウンス完了時に絞り込み更新を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            キーワード入力・Enter押下 - 絞り込み条件変更コールバックを呼び出す。
        """
        self._callbacks.on_filter_change()

    def _btn_clear_filter_click(self) -> None:
        """
        Summary:
            絞り込み条件（ツール・キーワード）を初期状態に戻して再検索を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            クリアボタンクリック - ツール絞り込みとキーワードをリセットして再検索する。
        """
        self._fws_debouncer_obj.cancel()
        self._var_filter_tool_id.set(fws_const_master_manager.FILTER_ALL_LABEL)
        self._var_keyword.set("")
        self._callbacks.on_filter_change()

    def _trv_messages_select(self, _event: Any = None) -> None:
        """
        Summary:
            一覧行選択時に選択行の主キーを Event 層へ通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            メッセージ一覧行クリック - 選択行の主キーをフォーム反映コールバックへ通知する。
        """
        if self._is_updating_tree:
            return
        selected_iids: tuple[str, ...] = self._trv_messages.selection()
        if not selected_iids:
            return
        selected_pk: tuple[str, str, str] | None = self._row_pk_map.get(
            selected_iids[0]
        )
        if selected_pk is None:
            return
        self._callbacks.on_row_select(selected_pk)

    def _handle_action_click(self, action_name: str) -> None:
        """
        Summary:
            操作ボタン種別に応じた Event 層コールバックを実行します。
        Args:
            action_name: str - 操作種別（new / save / copy / retire / delete / export_tsv / import_tsv）。
        Returns:
            None - 戻り値なし。
        UserAction:
            操作ボタンクリック - 押下されたボタンに対応するコールバックを呼び出す。
        """
        action_map: dict[str, Callable[[], None]] = {
            "new": self._callbacks.on_new_click,
            "save": self._callbacks.on_save_click,
            "copy": self._callbacks.on_copy_click,
            "retire": self._callbacks.on_retire_click,
            "delete": self._callbacks.on_delete_click,
            "export_tsv": self._callbacks.on_export_tsv_click,
            "import_tsv": self._callbacks.on_import_tsv_click,
        }
        action_map[action_name]()
    #endregion
#endregion
