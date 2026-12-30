"""
Summary:
    FWS テンプレートジェネレータ右上ペイン（対象設定）コンポーネントモジュール。
Description:
    対象種別ラジオボタン、アプリ名入力欄（デバウンス通知付き）、
    モードバッジ・検証エラー表示、必須ファイル存在状態表示、
    および初期ディレクトリ作成・同期展開ボタンを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_template_generator.constant import fws_const_template_generator
from fws_tools.tkinter.fws_template_generator.constant import fws_types_template_generator
#endregion


#region classes
class FwsViewComponentTemplateGeneratorTargetPane(ttk.Frame):
    """
    Summary:
        対象種別・アプリ名の入力および存在状態・実行ボタンを提供する右上ペインコンポーネント。
    Description:
        対象設定の変更を @on_event ハンドラへ中継し、検査結果に応じたモードバッジ・
        エラー文言・存在状態ラベル・ボタン活性状態を更新します。
        独自配色を持つ tk.Label を含むため refresh_theme() を実装します。
    Example:
        fws_view_component_template_generator_target_pane_obj = (
            FwsViewComponentTemplateGeneratorTargetPane(parent_frame)
        )
        # -> <FwsViewComponentTemplateGeneratorTargetPane object>
    """

    EVENT_RDO_TARGET_TYPE_SELECT: str = "rdo_target_type_select"
    """str - 対象種別ラジオボタン選択時に送出するイベント名"""

    EVENT_ENT_APP_NAME_CHANGE: str = "ent_app_name_change"
    """str - アプリ名入力欄の値変更（デバウンス後）時に送出するイベント名"""

    EVENT_BTN_INIT_WORKSPACE_CLICK: str = "btn_init_workspace_click"
    """str - 初期ディレクトリ作成ボタン押下時に送出するイベント名"""

    EVENT_BTN_SYNC_WORKSPACE_CLICK: str = "btn_sync_workspace_click"
    """str - アプリファイル同期・展開ボタン押下時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = 8,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            対象設定ペインを生成し、入力UI・状態表示・イベント・初期テーマを初期化します。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            ウィジェット構築とイベント登録後に apply_widget_theme(self) で初期配色を反映します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_target_pane_obj = (
                FwsViewComponentTemplateGeneratorTargetPane(parent_frame)
            )
            # -> <FwsViewComponentTemplateGeneratorTargetPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._var_target_type: tk.StringVar = tk.StringVar(
            master=self,
            value=fws_const_template_generator.TARGET_TYPE_APPS_TKINTER,
        )
        """tk.StringVar - 対象種別ラジオボタンのバインド変数"""
        self._var_app_name: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - アプリ名入力欄のバインド変数"""
        self._is_existing_target: bool = False
        """bool - モードバッジ配色判定用の既存対象フラグ"""
        self._lbl_mode_badge: tk.Label
        """tk.Label - 既存対象／新規作成のモード表示バッジ"""
        self.rdo_target_apps_tkinter: ttk.Radiobutton
        """ttk.Radiobutton - 対象種別 apps/tkinter 選択ラジオボタン"""
        self.rdo_target_apps_console: ttk.Radiobutton
        """ttk.Radiobutton - 対象種別 apps/console 選択ラジオボタン"""
        self.rdo_target_tools_tkinter: ttk.Radiobutton
        """ttk.Radiobutton - 対象種別 tools/tkinter 選択ラジオボタン"""
        self.rdo_target_tools_console: ttk.Radiobutton
        """ttk.Radiobutton - 対象種別 tools/console 選択ラジオボタン"""
        self.rdo_target_lib: ttk.Radiobutton
        """ttk.Radiobutton - 対象種別 fws_lib 選択ラジオボタン"""
        self.ent_app_name: ttk.Entry
        """ttk.Entry - アプリ名入力エントリー"""
        self._lbl_validation_error: tk.Label
        """tk.Label - バリデーションエラー表示ラベル"""
        self._lbl_exists_target_dir: ttk.Label
        """ttk.Label - 対象フォルダ存在状態表示ラベル"""
        self._lbl_exists_git_structure: ttk.Label
        """ttk.Label - git_structure.txt 存在状態表示ラベル"""
        self._lbl_exists_git_source_dir: ttk.Label
        """ttk.Label - git_source/ 存在状態表示ラベル"""
        self.btn_init_workspace: ttk.Button
        """ttk.Button - 初期ディレクトリ作成ボタン"""
        self.btn_sync_workspace: ttk.Button
        """ttk.Button - アプリファイル同期・展開ボタン"""
        self._fws_debouncer_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - アプリ名入力変更の遅延集約ヘルパー"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            対象設定フォーム・状態表示フレーム・アクションボタンを生成・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        lbl_section_title: ttk.Label = ttk.Label(self, text="対象設定")
        lbl_section_title.grid(row=0, column=0, sticky=tk.W, pady=(0, 6))

        self._lbl_mode_badge = tk.Label(
            self,
            text="新規作成（未存在）",
            padx=8,
            pady=2,
        )
        self._lbl_mode_badge.grid(row=0, column=1, sticky=tk.E, pady=(0, 6))

        lbl_target_type: ttk.Label = ttk.Label(self, text="対象種別")
        lbl_target_type.grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 6))

        frm_radios: ttk.Frame = ttk.Frame(self)
        frm_radios.grid(row=1, column=1, sticky=tk.W, pady=(0, 6))

        # 対象種別5ボタンを2行グリッド配置（1行目: apps/tkinter, apps/console, fws_lib / 2行目: tools/tkinter, tools/console）
        self.rdo_target_apps_tkinter = ttk.Radiobutton(
            frm_radios,
            text="apps/tkinter",
            value=fws_const_template_generator.TARGET_TYPE_APPS_TKINTER,
            variable=self._var_target_type,
        )
        self.rdo_target_apps_tkinter.grid(row=0, column=0, sticky=tk.W, padx=(0, 10), pady=(0, 2))

        self.rdo_target_apps_console = ttk.Radiobutton(
            frm_radios,
            text="apps/console",
            value=fws_const_template_generator.TARGET_TYPE_APPS_CONSOLE,
            variable=self._var_target_type,
        )
        self.rdo_target_apps_console.grid(row=0, column=1, sticky=tk.W, padx=(0, 10), pady=(0, 2))

        self.rdo_target_lib = ttk.Radiobutton(
            frm_radios,
            text="fws_lib",
            value=fws_const_template_generator.TARGET_TYPE_LIB,
            variable=self._var_target_type,
        )
        self.rdo_target_lib.grid(row=0, column=2, sticky=tk.W, pady=(0, 2))

        self.rdo_target_tools_tkinter = ttk.Radiobutton(
            frm_radios,
            text="tools/tkinter",
            value=fws_const_template_generator.TARGET_TYPE_TOOLS_TKINTER,
            variable=self._var_target_type,
        )
        self.rdo_target_tools_tkinter.grid(row=1, column=0, sticky=tk.W, padx=(0, 10))

        self.rdo_target_tools_console = ttk.Radiobutton(
            frm_radios,
            text="tools/console",
            value=fws_const_template_generator.TARGET_TYPE_TOOLS_CONSOLE,
            variable=self._var_target_type,
        )
        self.rdo_target_tools_console.grid(row=1, column=1, sticky=tk.W, padx=(0, 10))

        lbl_app_name: ttk.Label = ttk.Label(self, text="アプリ名")
        lbl_app_name.grid(row=2, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 4))

        self.ent_app_name = ttk.Entry(
            self,
            textvariable=self._var_app_name,
            width=1,
        )
        self.ent_app_name.grid(row=2, column=1, sticky=tk.EW, pady=(0, 4))

        self._lbl_validation_error = tk.Label(
            self,
            text="",
            anchor=tk.W,
            justify=tk.LEFT,
        )
        self._lbl_validation_error.grid(
            row=3,
            column=0,
            columnspan=2,
            sticky=tk.EW,
            pady=(0, 6),
        )

        lbf_status: ttk.LabelFrame = ttk.LabelFrame(self, text="状態", padding=6)
        lbf_status.grid(row=4, column=0, columnspan=2, sticky=tk.EW, pady=(0, 8))
        lbf_status.columnconfigure(1, weight=1)

        lbl_folder_title: ttk.Label = ttk.Label(lbf_status, text="対象フォルダ:")
        lbl_folder_title.grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 2))
        self._lbl_exists_target_dir = ttk.Label(lbf_status, text="なし")
        self._lbl_exists_target_dir.grid(row=0, column=1, sticky=tk.W, pady=(0, 2))

        lbl_structure_title: ttk.Label = ttk.Label(
            lbf_status,
            text="git_structure.txt:",
        )
        lbl_structure_title.grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 2))
        self._lbl_exists_git_structure = ttk.Label(lbf_status, text="なし")
        self._lbl_exists_git_structure.grid(row=1, column=1, sticky=tk.W, pady=(0, 2))

        lbl_source_title: ttk.Label = ttk.Label(lbf_status, text="git_source/:")
        lbl_source_title.grid(row=2, column=0, sticky=tk.W, padx=(0, 8))
        self._lbl_exists_git_source_dir = ttk.Label(lbf_status, text="なし")
        self._lbl_exists_git_source_dir.grid(row=2, column=1, sticky=tk.W)

        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.grid(row=5, column=0, columnspan=2, sticky=tk.W)

        self.btn_init_workspace = ttk.Button(
            frm_actions,
            text="初期ディレクトリ作成",
            state="disabled",
        )
        self.btn_init_workspace.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_sync_workspace = ttk.Button(
            frm_actions,
            text="アプリファイル同期・展開",
            state="disabled",
        )
        self.btn_sync_workspace.pack(side=tk.LEFT)

    def _bind_events(self) -> None:
        """
        Summary:
            ラジオボタン・アプリ名入力・アクションボタンの各イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.rdo_target_apps_tkinter.configure(command=self._on_target_type_select)
        self.rdo_target_apps_console.configure(command=self._on_target_type_select)
        self.rdo_target_tools_tkinter.configure(command=self._on_target_type_select)
        self.rdo_target_tools_console.configure(command=self._on_target_type_select)
        self.rdo_target_lib.configure(command=self._on_target_type_select)
        self._fws_debouncer_obj = fws_gui_util_widget.bind_debounced_entry(
            self.ent_app_name,
            self._on_app_name_change,
            delay_ms=150,
        )
        self.btn_init_workspace.configure(command=self._on_init_workspace_click)
        self.btn_sync_workspace.configure(command=self._on_sync_workspace_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_target_type(self) -> str:
        """
        Summary:
            現在選択されている対象種別識別子を取得します。
        Description:
            対象種別ラジオボタンのバインド変数から現在の識別子を返却します。
        Args:
            なし
        Returns:
            str - "apps_tkinter" / "apps_console" / "tools_tkinter" / "tools_console" / "fws_lib" のいずれか。
        Example:
            target_type = fws_view_component_template_generator_target_pane_obj.get_target_type()
            # -> 'apps_tkinter'
        """
        return self._var_target_type.get()

    def get_app_name(self) -> str:
        """
        Summary:
            アプリ名入力欄の現在文字列を取得します。
        Description:
            1行入力値のため前後空白をトリムして返却します。
        Args:
            なし
        Returns:
            str - アプリ名文字列。
        Example:
            app_name = fws_view_component_template_generator_target_pane_obj.get_app_name()
            # -> 'fws_sample'
        """
        return self._var_app_name.get().strip()

    def set_target_inputs(self, target_type: str, app_name: str) -> None:
        """
        Summary:
            対象種別およびアプリ名入力欄の値をプログラム的に反映します。
        Description:
            保留中の入力デバウンスをキャンセルした上でラジオボタンとアプリ名を更新し、
            fws_lib 選択時はアプリ名入力欄を非活性にします。
        Args:
            target_type: str - 設定する対象種別識別子。
            app_name: str - 設定するアプリ名。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_target_pane_obj.set_target_inputs(
                "apps_tkinter",
                "fws_sample",
            )
            # -> None
        """
        # プログラム反映直後に直前キー入力のデバウンス通知が遅延発火する競合を防ぐ
        self._fws_debouncer_obj.cancel()
        self._var_target_type.set(target_type)
        self._var_app_name.set(app_name)
        is_lib: bool = target_type == fws_const_template_generator.TARGET_TYPE_LIB
        fws_gui_util_widget.set_state(self.ent_app_name, not is_lib)

    def set_inspection(
        self,
        inspection: fws_types_template_generator.FwsTargetInspection,
    ) -> None:
        """
        Summary:
            対象状態検査結果をモードバッジ・エラー文言・状態欄・ボタン活性状態へ反映します。
        Description:
            アプリ名入力欄の活性状態、既存／新規バッジ、検証エラー文言、
            3項目の存在状態ラベル、および各実行ボタンの活性状態を更新した上で配色を再反映します。
        Args:
            inspection: fws_types_template_generator.FwsTargetInspection - 検査結果辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_target_pane_obj.set_inspection(inspection)
            # -> None
        """
        is_lib: bool = (
            inspection["target_type"] == fws_const_template_generator.TARGET_TYPE_LIB
        )
        fws_gui_util_widget.set_state(self.ent_app_name, not is_lib)

        self._is_existing_target = inspection["exists_target_dir"]
        badge_text: str = (
            "既存対象を選択中" if self._is_existing_target else "新規作成（未存在）"
        )
        self._lbl_mode_badge.configure(text=badge_text)
        self._lbl_validation_error.configure(text=inspection["validation_error"])

        self._lbl_exists_target_dir.configure(
            text="あり" if inspection["exists_target_dir"] else "なし"
        )
        self._lbl_exists_git_structure.configure(
            text="あり" if inspection["exists_git_structure"] else "なし"
        )
        self._lbl_exists_git_source_dir.configure(
            text="あり" if inspection["exists_git_source_dir"] else "なし"
        )

        fws_gui_util_widget.set_state(self.btn_init_workspace, inspection["is_valid"])
        fws_gui_util_widget.set_state(self.btn_sync_workspace, inspection["can_sync"])
        self.refresh_theme()
    #endregion

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて独自配色の tk.Label 2件の背景色・文字色を更新します。
        Description:
            fws_gui_util_style._apply_widget_theme_recursive() が tk.Label を自動配色しないため、
            モードバッジと検証エラーラベルの background / foreground をパレットから明示更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_target_pane_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        if self._is_existing_target:
            badge_bg: str = palette["select_bg"]
            badge_fg: str = palette["select_fg"]
        else:
            badge_bg = palette["button_bg"]
            badge_fg = palette["fg"]
        self._lbl_mode_badge.configure(background=badge_bg, foreground=badge_fg)
        self._lbl_validation_error.configure(
            background=palette["panel_bg"],
            foreground=palette["error_fg"],
        )
    #endregion

    #region Private Methods
    def _on_target_type_select(self) -> None:
        """
        Summary:
            対象種別ラジオボタン選択をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_RDO_TARGET_TYPE_SELECT,
            self.get_target_type(),
        )

    def _on_app_name_change(self, app_name: str) -> None:
        """
        Summary:
            デバウンス後のアプリ名入力変更をイベントハンドラへ中継します。
        Args:
            app_name: str - 入力欄の現在文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_ENT_APP_NAME_CHANGE,
            app_name,
        )

    def _on_init_workspace_click(self) -> None:
        """
        Summary:
            初期ディレクトリ作成ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_INIT_WORKSPACE_CLICK)

    def _on_sync_workspace_click(self) -> None:
        """
        Summary:
            アプリファイル同期・展開ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SYNC_WORKSPACE_CLICK)
    #endregion
#endregion
