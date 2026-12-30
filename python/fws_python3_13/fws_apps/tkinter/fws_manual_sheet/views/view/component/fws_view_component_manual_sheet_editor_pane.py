"""
Summary:
    マニュアルシートアプリの右ペイン（ヘッダ・ワークフロー連動シート・メモ欄）コンポーネントモジュール。
Description:
    編集モード表示ラベル、タイトル入力欄、保存・削除操作ボタンからなるヘッダ行と、
    上下分割 FwsPanedWindow 内に配置したシート・ワークフロー連動ペインおよびメモ欄ペインを
    まとめた右ペイン用フレームコンポーネントを提供します。
Attachment:
    なし
Version:
    1.1.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_memo_pane,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_workflow_pane,
)
#endregion


#region classes
class FwsViewComponentManualSheetEditorPane(ttk.Frame):
    """
    Summary:
        シートヘッダ（モード・タイトル・保存/削除）と上下分割ボディ（連動シート／メモ欄）をまとめた右ペインコンポーネントクラス。
    Description:
        ttk.Frame を継承し、ヘッダ行と垂直分割 FwsPanedWindow（上: シート・ワークフロー連動ペイン、
        下: メモ入力ペイン）を配置します。保存・削除ボタンの押下操作は
        fws_gui_wgt_window.emit_event() 経由で所属ウィンドウへ通知し、
        下位ペインは公開属性経由で上位層から直接利用します。
    Example:
        fws_view_component_manual_sheet_editor_pane_obj = FwsViewComponentManualSheetEditorPane(parent_pane)
        # -> <FwsViewComponentManualSheetEditorPane object>
    """

    EVENT_BTN_SAVE_CLICK: str = "btn_save_click"
    """str - 保存ボタン押下イベント名"""
    EVENT_BTN_DELETE_CLICK: str = "btn_delete_click"
    """str - 削除ボタン押下イベント名"""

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
            右ペインコンポーネントを生成し、ウィジェット構築とイベント登録を行います。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            ヘッダ行（モード・タイトル・保存/削除）と上下分割ボディ
            （シート・ワークフロー連動ペイン／メモ入力ペイン）を生成・配置した上で
            保存/削除ボタンのイベントを接続します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_editor_pane_obj = FwsViewComponentManualSheetEditorPane(parent_pane)
            # -> <FwsViewComponentManualSheetEditorPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._lbl_sheet_mode: ttk.Label
        """ttk.Label - 現在の編集モード表示ラベル（[新規原本] / [原本] / [実行]）"""
        self._ent_title: ttk.Entry
        """ttk.Entry - 手順書タイトル入力欄"""
        self._btn_save: ttk.Button
        """ttk.Button - 保存ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""
        self.fws_paned_window_body_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 右ペイン上下分割ペイン"""
        self.fws_view_component_manual_sheet_workflow_pane_obj: (
            fws_view_component_manual_sheet_workflow_pane.FwsViewComponentManualSheetWorkflowPane
        )
        """fws_view_component_manual_sheet_workflow_pane.FwsViewComponentManualSheetWorkflowPane - シート・ワークフロー連動ペイン"""
        self.fws_view_component_manual_sheet_memo_pane_obj: (
            fws_view_component_manual_sheet_memo_pane.FwsViewComponentManualSheetMemoPane
        )
        """fws_view_component_manual_sheet_memo_pane.FwsViewComponentManualSheetMemoPane - メモ入力ペイン"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            シートヘッダ行と上下分割ボディ（シート・ワークフロー連動ペイン／メモ欄）を生成・配置します。
        Description:
            row=0 にモードラベル・タイトル入力欄・保存/削除ボタンを含むヘッダフレームを配置し、
            row=1 に垂直 FwsPanedWindow（上段 weight=4: 連動ペイン、下段 weight=1: メモ欄）を配置します。
            各サッシュ初期比率および方眼紙シート設定は共通マスタ定数から設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        self._lbl_sheet_mode = ttk.Label(frm_header, text="[新規原本]")
        self._lbl_sheet_mode.grid(row=0, column=0, sticky=tk.W, padx=(0, 6))

        lbl_title: ttk.Label = ttk.Label(frm_header, text="タイトル")
        lbl_title.grid(row=0, column=1, sticky=tk.W, padx=(0, 4))

        frm_header.columnconfigure(2, weight=1)
        self._ent_title = ttk.Entry(frm_header, width=1)
        self._ent_title.grid(row=0, column=2, sticky=tk.EW, padx=(0, 6))

        self._btn_save = ttk.Button(frm_header, text="保存")
        self._btn_save.grid(row=0, column=3, sticky=tk.E, padx=(0, 4))

        self._btn_delete = ttk.Button(frm_header, text="削除")
        self._btn_delete.grid(row=0, column=4, sticky=tk.E)

        self.rowconfigure(1, weight=1)
        self.fws_paned_window_body_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.VERTICAL,
        )
        self.fws_paned_window_body_obj.grid(row=1, column=0, sticky=tk.NSEW)

        self.fws_view_component_manual_sheet_workflow_pane_obj = (
            fws_view_component_manual_sheet_workflow_pane.FwsViewComponentManualSheetWorkflowPane(
                self.fws_paned_window_body_obj,
                default_sash_ratio=fws_const_manual_sheet.DEFAULT_EDITOR_SASH_RATIO,
                enable_indent_lock=True,
                default_row_count=fws_const_manual_sheet.DEFAULT_ROW_COUNT,
                default_col_count=fws_const_manual_sheet.DEFAULT_COL_COUNT,
                cell_width=fws_const_manual_sheet.DEFAULT_CELL_WIDTH,
                min_cell_width=fws_const_manual_sheet.MIN_CELL_WIDTH,
            )
        )
        self.fws_view_component_manual_sheet_memo_pane_obj = (
            fws_view_component_manual_sheet_memo_pane.FwsViewComponentManualSheetMemoPane(
                self.fws_paned_window_body_obj
            )
        )

        self.fws_paned_window_body_obj.add(
            self.fws_view_component_manual_sheet_workflow_pane_obj,
            weight=4,
        )
        self.fws_paned_window_body_obj.add(
            self.fws_view_component_manual_sheet_memo_pane_obj,
            weight=1,
        )
        self.fws_paned_window_body_obj.set_sash_positions(
            (fws_const_manual_sheet.DEFAULT_RIGHT_BODY_SASH_RATIO,)
        )

    def _bind_events(self) -> None:
        """
        Summary:
            保存ボタンおよび削除ボタンの押下イベントを接続します。
        Description:
            無名 lambda を使わず、名前付き内部ハンドラ経由で emit_event() を送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_save.configure(command=self._on_save_click)
        self._btn_delete.configure(command=self._on_delete_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_header(self, mode_label: str, title: str) -> None:
        """
        Summary:
            ヘッダの編集モード表示ラベルとタイトル入力欄を更新します。
        Description:
            指定されたモードラベルを設定し、タイトルエントリーの内容を置き換えます。
        Args:
            mode_label: str - モード表示文字列（[新規原本] / [原本] / [実行]）。
            title: str - 手順書タイトル。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_editor_pane_obj.set_header("[新規原本]", "")
            # -> None
        """
        self._lbl_sheet_mode.configure(text=mode_label)
        self._ent_title.delete(0, tk.END)
        self._ent_title.insert(0, title)

    def get_title(self) -> str:
        """
        Summary:
            タイトル入力欄の文字列を取得します。
        Description:
            ヘッダタイトルエントリーの現在値をそのまま返却します。
        Args:
            なし
        Returns:
            str - 入力されたタイトル文字列。
        Example:
            title = fws_view_component_manual_sheet_editor_pane_obj.get_title()
            # -> '作業手順A'
        """
        return self._ent_title.get()
    #endregion
    #endregion

    #region Private Methods
    def _on_save_click(self) -> None:
        """
        Summary:
            保存ボタン押下を所属ウィンドウへイベント通知します。
        Description:
            EVENT_BTN_SAVE_CLICK イベントを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SAVE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下を所属ウィンドウへイベント通知します。
        Description:
            EVENT_BTN_DELETE_CLICK イベントを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_DELETE_CLICK)
    #endregion
#endregion
