"""
Summary:
    FWS マスタ管理ツール「ツール管理」タブ View コンポーネントモジュール。
Description:
    ツールマスタ（master_tools）の絞り込みバー・一覧（Treeview）・詳細入力フォーム・
    操作ボタンバーを上下 PanedWindow 分割で提供し、コールバック経由で Event 層と連携します。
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
    fws_model_master_manager_tool,
)
#endregion


#region classes
@dataclass(frozen=True)
class FwsMasterManagerToolTabCallbacks:
    """
    Summary:
        ツール管理タブのユーザー操作コールバック束ねデータクラス。
    Description:
        ツール管理タブから Event 層へ通知する各種操作ハンドラを保持します。
    Example:
        callbacks = FwsMasterManagerToolTabCallbacks(
            on_filter_change=on_filter,
            on_row_select=on_select,
            on_new_click=on_new,
            on_save_click=on_save,
            on_copy_click=on_copy,
            on_retire_click=on_retire,
            on_delete_click=on_delete,
            on_export_tsv_click=on_export_tsv,
            on_import_tsv_click=on_import_tsv,
        )
        # -> FwsMasterManagerToolTabCallbacks(...)
    """

    on_filter_change: Callable[[], None]
    """Callable[[], None] - 絞り込み条件変更時コールバック"""
    on_row_select: Callable[[tuple[str, str]], None]
    """Callable[[tuple[str, str]], None] - 一覧行選択時コールバック（引数: (tool_id, start_date)）"""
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


class FwsViewComponentMasterManagerToolTab(ttk.Frame):
    """
    Summary:
        ツール管理タブ UI コンポーネントクラス。
    Description:
        上下 ttk.PanedWindow 構成で上段にツール一覧と絞り込みバー、
        下段にスクロール対応詳細フォームと操作ボタンバーを構築します。
    Example:
        fws_view_component_master_manager_tool_tab_obj = FwsViewComponentMasterManagerToolTab(notebook)
        fws_view_component_master_manager_tool_tab_obj.set_callbacks(callbacks)
        fws_view_component_master_manager_tool_tab_obj.build_ui()
        # -> <FwsViewComponentMasterManagerToolTab object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc) -> None:
        """
        Summary:
            ツール管理タブの内部状態とバインド変数を初期化します。
        Description:
            UIウィジェットの生成は build_ui() で行うため、本コンストラクタでは
            状態保持用の変数およびバインド変数宣言のみを実施します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット（ttk.Notebook 等）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj = FwsViewComponentMasterManagerToolTab(notebook)
        """
        super().__init__(parent)
        self._callbacks: FwsMasterManagerToolTabCallbacks
        """FwsMasterManagerToolTabCallbacks - Event層通知用コールバック束"""

        self._var_active_only: tk.BooleanVar = tk.BooleanVar(master=self, value=True)
        """tk.BooleanVar - 有効のみ表示チェック状態"""
        self._var_keyword: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - キーワード絞り込み文字列"""
        self._var_tool_id: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: ツールID"""
        self._var_start_date: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: 適用開始日"""
        self._var_end_date: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: 適用終了日"""
        self._var_tool_code: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: ツールコード"""
        self._var_tool_name: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - フォーム入力: ツール名"""

        self._row_pk_map: dict[str, tuple[str, str]] = {}
        """dict[str, tuple[str, str]] - Treeview iid から主キー (tool_id, start_date) への対応マップ"""
        self._is_updating_tree: bool = False
        """bool - 一覧再描画・プログラム選択復元中の選択イベント抑止フラグ"""

        self._pnd_main: ttk.PanedWindow
        """ttk.PanedWindow - 上下分割ペインウィンドウ"""
        self._chk_active_only: ttk.Checkbutton
        """ttk.Checkbutton - 有効のみ表示チェックボタン"""
        self._ent_keyword: ttk.Entry
        """ttk.Entry - キーワード絞り込み入力欄"""
        self._btn_clear_filter: ttk.Button
        """ttk.Button - 絞り込みクリアボタン"""
        self._fws_debouncer_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - キーワード入力デバウンサー"""
        self._trv_tools: ttk.Treeview
        """ttk.Treeview - ツール一覧ツリービュー"""
        self._fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 下段フォームスクロールコンテナ"""
        self._ent_tool_id: ttk.Entry
        """ttk.Entry - ツールID入力欄"""
        self._ent_start_date: ttk.Entry
        """ttk.Entry - 適用開始日入力欄"""
        self._ent_end_date: ttk.Entry
        """ttk.Entry - 適用終了日入力欄"""
        self._ent_tool_code: ttk.Entry
        """ttk.Entry - ツールコード入力欄"""
        self._ent_tool_name: ttk.Entry
        """ttk.Entry - ツール名入力欄"""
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
    def set_callbacks(self, callbacks: FwsMasterManagerToolTabCallbacks) -> None:
        """
        Summary:
            ユーザー操作時に呼び出すコールバック群を登録します。
        Description:
            build_ui() 呼び出し前に Event 層から注入されたコールバック束を保持します。
        Args:
            callbacks: FwsMasterManagerToolTabCallbacks - コールバック定義オブジェクト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.set_callbacks(callbacks)
            # -> None
        """
        self._callbacks = callbacks

    def build_ui(self) -> None:
        """
        Summary:
            ツール管理タブの全UIウィジェットを構築・配置します。
        Description:
            上下 PanedWindow、絞り込みバー、ツール一覧 Treeview、詳細入力フォーム、
            および下部固定操作ボタンバーを生成し、イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.build_ui()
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

    def set_rows(
        self,
        models: list[fws_model_master_manager_tool.FwsModelMasterManagerTool],
    ) -> None:
        """
        Summary:
            ツール一覧 Treeview の表示行を更新します。
        Description:
            既存行をすべてクリアした上で渡されたモデル一覧を挿入し、
            内部の一意 iid -> 主キーマップおよび状態別タグを再構築します。
        Args:
            models: list[FwsModelMasterManagerTool] - 表示対象のツールModel一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.set_rows(models)
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_tools)
            self._row_pk_map.clear()
            for idx, fws_model_master_manager_tool_obj in enumerate(models):
                iid: str = f"tool_row_{idx}"
                self._row_pk_map[iid] = (
                    fws_model_master_manager_tool_obj.tool_id,
                    fws_model_master_manager_tool_obj.start_date,
                )
                row_tag: str = self._resolve_row_tag(
                    idx, fws_model_master_manager_tool_obj.status
                )
                self._trv_tools.insert(
                    "",
                    tk.END,
                    iid=iid,
                    values=(
                        fws_model_master_manager_tool_obj.tool_id,
                        fws_model_master_manager_tool_obj.status,
                        fws_model_master_manager_tool_obj.tool_code,
                        fws_model_master_manager_tool_obj.tool_name,
                        fws_model_master_manager_tool_obj.start_date,
                        fws_model_master_manager_tool_obj.end_date,
                        fws_model_master_manager_tool_obj.description_preview,
                    ),
                    tags=(row_tag,),
                )
        finally:
            self._is_updating_tree = False

    def set_form_data(
        self,
        fws_model_master_manager_tool_obj: fws_model_master_manager_tool.FwsModelMasterManagerTool,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            指定モデルの値を詳細フォームへ反映し、主キー欄の編集可否を切り替えます。
        Description:
            編集モード時は主キー欄（tool_id, start_date）を readonly にして保護し、
            複製・新規モード時は編集可能状態へ戻します。
        Args:
            fws_model_master_manager_tool_obj: FwsModelMasterManagerTool - 反映元のツールModel。
            is_edit_mode: bool - True の場合は編集モード（主キー読み取り専用）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.set_form_data(fws_model_master_manager_tool_obj, is_edit_mode=True)
            # -> None
        """
        self._set_pk_readonly(is_edit_mode)
        self._var_tool_id.set(fws_model_master_manager_tool_obj.tool_id)
        self._var_start_date.set(fws_model_master_manager_tool_obj.start_date)
        self._var_end_date.set(fws_model_master_manager_tool_obj.end_date)
        self._var_tool_code.set(fws_model_master_manager_tool_obj.tool_code)
        self._var_tool_name.set(fws_model_master_manager_tool_obj.tool_name)
        fws_gui_util_widget.clear_text_widget(self._txt_description.text_widget)
        self._txt_description.insert(
            "1.0", fws_model_master_manager_tool_obj.description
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
        Description:
            主キー欄を編集可能に戻し、次回ツールIDと既定の適用期間を設定して
            その他の入力項目および一覧選択をクリアします。
        Args:
            default_tool_id: str - 新規ツールIDの初期値。
            default_start_date: str - 適用開始日の初期値。
            default_end_date: str - 適用終了日の初期値。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.reset_form("T0002", "2026-04-01", "9999-12-31")
            # -> None
        """
        self._set_pk_readonly(False)
        self._var_tool_id.set(default_tool_id)
        self._var_start_date.set(default_start_date)
        self._var_end_date.set(default_end_date)
        self._var_tool_code.set("")
        self._var_tool_name.set("")
        fws_gui_util_widget.clear_text_widget(self._txt_description.text_widget)
        self._clear_tree_selection()

    def get_form_data(self) -> dict[str, str]:
        """
        Summary:
            詳細フォームの現在の入力値を辞書として取得します。
        Description:
            1行 Entry 項目は前後空白をトリムし、複数行テキスト項目（description）は
            末尾の自動改行のみを除いて非トリムで取得します。
        Args:
            なし
        Returns:
            dict[str, str] - 各入力項目キーと文字列値の辞書。
        Example:
            form_data = fws_view_component_master_manager_tool_tab_obj.get_form_data()
            # -> {'tool_id': 'T0002', 'start_date': '2026-04-01', ...}
        """
        return {
            "tool_id": self._var_tool_id.get().strip(),
            "start_date": self._var_start_date.get().strip(),
            "end_date": self._var_end_date.get().strip(),
            "tool_code": self._var_tool_code.get().strip(),
            "tool_name": self._var_tool_name.get().strip(),
            "description": fws_gui_util_widget.get_all_text(self._txt_description.text_widget),
        }

    def get_filter_state(self) -> tuple[bool, str]:
        """
        Summary:
            現在の絞り込み状態を取得します。
        Description:
            有効のみ表示フラグとキーワード入力文字列を返却します。
        Args:
            なし
        Returns:
            tuple[bool, str] - (有効のみ表示フラグ, キーワード文字列)。
        Example:
            active_only, keyword = fws_view_component_master_manager_tool_tab_obj.get_filter_state()
            # -> (True, '')
        """
        return (self._var_active_only.get(), self._var_keyword.get().strip())

    def select_row_by_pk(self, tool_id: str, start_date: str) -> None:
        """
        Summary:
            指定主キーに一致する一覧行を選択状態にします。
        Description:
            再入防止フラグを有効にした状態で対象行を選択・フォーカス移動し、
            該当行が画面内に見える位置へスクロールします。
        Args:
            tool_id: str - 選択対象のツールID。
            start_date: str - 選択対象の適用開始日。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.select_row_by_pk("T0001", "2026-01-01")
            # -> None
        """
        target_pk: tuple[str, str] = (tool_id, start_date)
        for iid, row_pk in self._row_pk_map.items():
            if row_pk == target_pk:
                self._is_updating_tree = True
                try:
                    self._trv_tools.selection_set(iid)
                    self._trv_tools.focus(iid)
                    self._trv_tools.see(iid)
                finally:
                    self._is_updating_tree = False
                return

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに合わせて状態行タグおよびテキスト配色を再適用します。
        Description:
            有効／適用前／期限切れのストライプ行タグ色と詳細テキスト欄の色を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_master_manager_tool_tab_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._trv_tools.tag_configure(
            "even_before",
            background=palette["stripe_even_bg"],
            foreground=palette["link_fg"],
        )
        self._trv_tools.tag_configure(
            "odd_before",
            background=palette["stripe_odd_bg"],
            foreground=palette["link_fg"],
        )
        self._trv_tools.tag_configure(
            "even_expired",
            background=palette["stripe_even_bg"],
            foreground=palette["disabled_fg"],
        )
        self._trv_tools.tag_configure(
            "odd_expired",
            background=palette["stripe_odd_bg"],
            foreground=palette["disabled_fg"],
        )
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
        frm_filter.columnconfigure(2, weight=1)

        self._chk_active_only = ttk.Checkbutton(
            frm_filter,
            text="有効のみ表示",
            variable=self._var_active_only,
            command=self._chk_active_only_click,
        )
        self._chk_active_only.grid(row=0, column=0, padx=(0, 12), sticky=tk.W)

        lbl_keyword: ttk.Label = ttk.Label(frm_filter, text="キーワード:")
        lbl_keyword.grid(row=0, column=1, padx=(0, 4), sticky=tk.W)

        self._ent_keyword = ttk.Entry(frm_filter, textvariable=self._var_keyword)
        self._ent_keyword.grid(row=0, column=2, padx=(0, 6), sticky=tk.EW)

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
        self._btn_clear_filter.grid(row=0, column=3, sticky=tk.E)

    def _build_treeview(self, parent: ttk.Frame) -> None:
        """
        Summary:
            上段のスクロールバー付きツール一覧 Treeview を構築します。
        Args:
            parent: ttk.Frame - 配置先の上段フレーム。
        Returns:
            None - 戻り値なし。
        """
        frm_tree: ttk.Frame = ttk.Frame(parent)
        frm_tree.grid(row=1, column=0, sticky=tk.NSEW)
        frm_tree.columnconfigure(0, weight=1)
        frm_tree.rowconfigure(0, weight=1)

        self._trv_tools = ttk.Treeview(frm_tree)
        self._trv_tools.configure(
            columns=(
                "tool_id",
                "status",
                "tool_code",
                "tool_name",
                "start_date",
                "end_date",
                "description",
            ),
            show="headings",
            selectmode="browse",
        )
        column_specs: list[tuple[str, str, int, str]] = [
            ("tool_id", "ツールID", 80, tk.W),
            ("status", "状態", 75, tk.CENTER),
            ("tool_code", "ツールコード", 170, tk.W),
            ("tool_name", "ツール名", 210, tk.W),
            ("start_date", "適用開始日", 100, tk.CENTER),
            ("end_date", "適用終了日", 100, tk.CENTER),
            ("description", "説明", 340, tk.W),
        ]
        for col_id, heading_text, col_width, anchor in column_specs:
            self._trv_tools.heading(col_id, text=heading_text)
            self._trv_tools.column(
                col_id,
                width=col_width,
                minwidth=60,
                anchor=anchor,
                stretch=(col_id == "description"),
            )

        self._trv_tools.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(
            frm_tree,
            self._trv_tools,
            enable_vertical=True,
            enable_horizontal=True,
        )
        self._trv_tools.bind("<<TreeviewSelect>>", self._trv_tools_select)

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
        for col_idx in (1, 3, 5):
            frm_content.columnconfigure(col_idx, weight=1)

        self._ent_tool_id = self._add_labeled_entry(
            frm_content, 0, 0, "ツールID *", self._var_tool_id
        )
        self._ent_start_date = self._add_labeled_entry(
            frm_content, 0, 2, "適用開始日 *", self._var_start_date
        )
        self._ent_end_date = self._add_labeled_entry(
            frm_content, 0, 4, "適用終了日 *", self._var_end_date
        )
        self._ent_tool_code = self._add_labeled_entry(
            frm_content, 1, 0, "ツールコード *", self._var_tool_code
        )
        self._ent_tool_name = self._add_labeled_entry(
            frm_content, 1, 2, "ツール名 *", self._var_tool_name, columnspan=3
        )

        lbl_desc: ttk.Label = ttk.Label(frm_content, text="説明")
        lbl_desc.grid(row=2, column=0, padx=(0, 6), pady=(4, 4), sticky=tk.NW)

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
            row=2,
            column=1,
            columnspan=5,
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
        columnspan: int = 1,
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
            columnspan: int - Entry の列結合数。既定値は 1。
        Returns:
            ttk.Entry - 生成した Entry ウィジェット。
        """
        lbl_field: ttk.Label = ttk.Label(parent, text=label_text)
        lbl_field.grid(row=row, column=col, padx=(0, 6), pady=3, sticky=tk.W)

        ent_field: ttk.Entry = ttk.Entry(parent, textvariable=text_var)
        ent_field.grid(
            row=row,
            column=col + 1,
            columnspan=columnspan,
            padx=(0, 12),
            pady=3,
            sticky=tk.EW,
        )
        return ent_field

    def _set_pk_readonly(self, is_readonly: bool) -> None:
        """
        Summary:
            主キー欄（ツールID・適用開始日）の編集可否を切り替えます。
        Args:
            is_readonly: bool - True の場合は readonly、False の場合は normal。
        Returns:
            None - 戻り値なし。
        """
        state: str = "readonly" if is_readonly else "normal"
        self._ent_tool_id.configure(state=state)
        self._ent_start_date.configure(state=state)

    def _clear_tree_selection(self) -> None:
        """
        Summary:
            Treeview の現在の選択状態をイベント抑止付きで解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_iids: tuple[str, ...] = self._trv_tools.selection()
        if not selected_iids:
            return
        self._is_updating_tree = True
        try:
            self._trv_tools.selection_remove(*selected_iids)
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
            キーワード欄をクリアして絞り込み再検索を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            クリアボタンクリック - キーワードを空にして絞り込み条件変更コールバックを呼び出す。
        """
        self._fws_debouncer_obj.cancel()
        self._var_keyword.set("")
        self._callbacks.on_filter_change()

    def _trv_tools_select(self, _event: Any = None) -> None:
        """
        Summary:
            一覧行選択時に選択行の主キーを Event 層へ通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツール一覧行クリック - 選択行の主キーをフォーム反映コールバックへ通知する。
        """
        # プログラムによる一覧再構築・選択復元中のイベント発火は無視して再入を防ぐ
        if self._is_updating_tree:
            return
        selected_iids: tuple[str, ...] = self._trv_tools.selection()
        if not selected_iids:
            return
        selected_pk: tuple[str, str] | None = self._row_pk_map.get(selected_iids[0])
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
