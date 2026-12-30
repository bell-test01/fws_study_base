"""
Summary:
    FWS 3ペインファイルワークフローのプリセット操作バーコンポーネントモジュール。
Description:
    フロー（プリセット）名の選択・入力用コンボボックスと、保存・削除ボタンを
    1行左寄せで横並び配置し、各操作イベントを Event 層へ中継します。
Attachment:
    なし
Version:
    1.4.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsViewComponentFileWorkflowFilerPresetBar(ttk.Frame):
    """
    Summary:
        フロー（プリセット）選択・保存・削除バーを提供する UI コンポーネント。
    Description:
        ラベル、編集可能なコンボボックス、保存ボタン、削除ボタンを1行左寄せで配置します。
    Example:
        fws_view_component_file_workflow_filer_preset_bar_obj = (
            FwsViewComponentFileWorkflowFilerPresetBar(parent_frame)
        )
        # -> <FwsViewComponentFileWorkflowFilerPresetBar object>
    """

    EVENT_CMB_PRESET_SELECT: str = "cmb_preset_select"
    """str - プリセットコンボボックス項目選択時に送出するイベント名"""

    EVENT_BTN_PRESET_SAVE_CLICK: str = "btn_preset_save_click"
    """str - 保存ボタン押下時に送出するイベント名"""

    EVENT_BTN_PRESET_DELETE_CLICK: str = "btn_preset_delete_click"
    """str - 削除ボタン押下時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "TFrame",
        padding: Any = 0,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            プリセット操作バーを生成し、ウィジェット配置とイベント登録を完結させます。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "TFrame"。
            padding: Any - フレーム内側余白。既定値は 0。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_preset_bar_obj = (
                FwsViewComponentFileWorkflowFilerPresetBar(parent_frame)
            )
            # -> <FwsViewComponentFileWorkflowFilerPresetBar object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._var_preset_name: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - プリセット名コンボボックスのバインド変数"""
        self.cmb_preset: ttk.Combobox
        """ttk.Combobox - プリセット選択・入力コンボボックス"""
        self.btn_preset_save: ttk.Button
        """ttk.Button - プリセット保存ボタン"""
        self.btn_preset_delete: ttk.Button
        """ttk.Button - プリセット削除ボタン"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            ラベル・コンボボックス・保存ボタン・削除ボタンを1行左寄せで配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_preset: ttk.Label = ttk.Label(self, text="フロー:")
        lbl_preset.grid(row=0, column=0, padx=(0, 6))

        self.cmb_preset = ttk.Combobox(
            self,
            textvariable=self._var_preset_name,
            state="normal",
            width=36,
        )
        self.cmb_preset.grid(row=0, column=1, padx=(0, 6))

        self.btn_preset_save = ttk.Button(self, text="保存")
        self.btn_preset_save.grid(row=0, column=2, padx=(0, 4))

        self.btn_preset_delete = ttk.Button(self, text="削除")
        self.btn_preset_delete.grid(row=0, column=3)

    def _bind_events(self) -> None:
        """
        Summary:
            コンボボックス選択および保存・削除ボタンを内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_preset.bind("<<ComboboxSelected>>", self._on_preset_select)
        self.btn_preset_save.configure(command=self._on_preset_save_click)
        self.btn_preset_delete.configure(command=self._on_preset_delete_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_preset_names(self, names: list[str]) -> None:
        """
        Summary:
            コンボボックスの候補一覧を更新します（現在の入力テキストは保持）。
        Args:
            names: list[str] - 設定するプリセット名一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_names(
                ["日次集計", "月次締め"]
            )
            # -> None
        """
        self.cmb_preset.configure(values=names)

    def get_preset_name(self) -> str:
        """
        Summary:
            コンボボックスに入力・選択されているプリセット名を前後空白トリムして取得します。
        Args:
            なし
        Returns:
            str - トリム済みプリセット名。
        Example:
            preset_name = fws_view_component_file_workflow_filer_preset_bar_obj.get_preset_name()
            # -> '日次集計'
        """
        return self._var_preset_name.get().strip()

    def set_preset_name(self, preset_name: str) -> None:
        """
        Summary:
            コンボボックスの表示・入力文字列を更新します。
        Args:
            preset_name: str - 設定するプリセット名文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_preset_bar_obj.set_preset_name("日次集計")
            # -> None
        """
        self._var_preset_name.set(preset_name)
    #endregion
    #endregion

    #region Private Methods
    def _on_preset_select(self, _event: Any = None) -> None:
        """
        Summary:
            コンボボックス項目選択を選択解除後にイベントハンドラへ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_preset.selection_clear()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CMB_PRESET_SELECT)

    def _on_preset_save_click(self) -> None:
        """
        Summary:
            保存ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_PRESET_SAVE_CLICK)

    def _on_preset_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_PRESET_DELETE_CLICK)
    #endregion
#endregion
