"""
Summary:
    FWS 3ペインファイルワークフロー中央ペイン（作業領域）コンポーネントモジュール。
Description:
    fws_lib の FwsDirectoryExplorer を見出し「作業領域」・ファイル操作有効で内包し、
    バッチファイル指定・実行行および出力先（右ペイン）へのコピー・移動ボタンを配置します。
Attachment:
    なし
Version:
    1.6.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_const_file_workflow_filer
#endregion


#region classes
class FwsViewComponentFileWorkflowFilerWorkPane(ttk.Frame):
    """
    Summary:
        作業領域（中央ペイン）のエクスプローラ・バッチ操作行・右コピー／移動ボタンを提供するコンポーネント。
    Description:
        外枠を Border.TFrame で統一し、内包する FwsDirectoryExplorer は二重枠回避のため
        style="TFrame", padding=0 で配置します。
    Example:
        fws_view_component_file_workflow_filer_work_pane_obj = (
            FwsViewComponentFileWorkflowFilerWorkPane(parent_frame, event_scope="work")
        )
        # -> <FwsViewComponentFileWorkflowFilerWorkPane object>
    """

    EVENT_BTN_BROWSE_BATCH_CLICK: str = "btn_browse_batch_click"
    """str - バッチ参照ボタン押下時に送出するイベント名"""

    EVENT_BTN_RUN_BATCH_CLICK: str = "btn_run_batch_click"
    """str - バッチ実行ボタン押下時に送出するイベント名"""

    EVENT_BTN_COPY_TO_DEST_CLICK: str = "btn_copy_to_dest_click"
    """str - 「右へコピー →」ボタン押下時に送出するイベント名"""

    EVENT_BTN_MOVE_TO_DEST_CLICK: str = "btn_move_to_dest_click"
    """str - 「右へ移動 →」ボタン押下時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = 8,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            作業領域ペインを生成し、エクスプローラ・バッチ操作行・コピー／移動ボタン・イベントを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            event_scope: str - 内包 FwsDirectoryExplorer へ透過渡しするスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_work_pane_obj = (
                FwsViewComponentFileWorkflowFilerWorkPane(parent_frame, event_scope="work")
            )
            # -> <FwsViewComponentFileWorkflowFilerWorkPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._event_scope: str = event_scope
        """str - 内包 FwsDirectoryExplorer へ透過渡しするスコープ名"""
        self._var_batch_file: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - バッチファイルパス入力欄のバインド変数"""
        self.fws_directory_explorer_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        )
        """fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 作業領域ディレクトリエクスプローラ"""
        self.ent_batch_file: ttk.Entry
        """ttk.Entry - バッチファイルパス入力エントリー"""
        self.btn_browse_batch: ttk.Button
        """ttk.Button - バッチファイル参照ボタン"""
        self.btn_run_batch: ttk.Button
        """ttk.Button - バッチ実行ボタン"""
        self.btn_copy_to_dest: ttk.Button
        """ttk.Button - 出力先（右ペイン）へコピーするボタン"""
        self.btn_move_to_dest: ttk.Button
        """ttk.Button - 出力先（右ペイン）へ移動するボタン"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            作業領域ディレクトリエクスプローラ・バッチ操作行・「右へコピー →」／「右へ移動 →」ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        # 外枠二重化を避けるため内包 FwsDirectoryExplorer は枠線なし・余白 0 とする
        self.fws_directory_explorer_obj = (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer(
                self,
                title_text="作業領域",
                dialog_title="作業領域ディレクトリ選択",
                enable_row_stripe=True,
                enable_file_operations=True,
                enable_search=True,
                confirm_preview_limit=fws_const_file_workflow_filer.CONFIRM_DIALOG_MAX_PREVIEW_ITEMS,
                event_scope=self._event_scope,
                style="TFrame",
                padding=0,
            )
        )
        self.fws_directory_explorer_obj.grid(
            row=0,
            column=0,
            sticky=tk.NSEW,
        )

        frm_batch: ttk.Frame = ttk.Frame(self)
        frm_batch.grid(row=1, column=0, sticky=tk.EW, pady=(8, 0))

        lbl_batch: ttk.Label = ttk.Label(frm_batch, text="バッチ:")
        lbl_batch.grid(row=0, column=0, padx=(0, 4))

        frm_batch.columnconfigure(1, weight=1)
        self.ent_batch_file = ttk.Entry(
            frm_batch,
            textvariable=self._var_batch_file,
            width=1,
        )
        self.ent_batch_file.grid(row=0, column=1, sticky=tk.EW, padx=(0, 4))

        self.btn_browse_batch = ttk.Button(frm_batch, text="参照")
        self.btn_browse_batch.grid(row=0, column=2, padx=(0, 4))

        self.btn_run_batch = ttk.Button(frm_batch, text="バッチ実行")
        self.btn_run_batch.grid(row=0, column=3)

        frm_dest_actions: ttk.Frame = ttk.Frame(self)
        frm_dest_actions.grid(row=2, column=0, sticky=tk.E, pady=(8, 0))

        self.btn_copy_to_dest = ttk.Button(frm_dest_actions, text="右へコピー →")
        self.btn_copy_to_dest.grid(row=0, column=0, padx=(0, 6))

        self.btn_move_to_dest = ttk.Button(frm_dest_actions, text="右へ移動 →")
        self.btn_move_to_dest.grid(row=0, column=1)

    def _bind_events(self) -> None:
        """
        Summary:
            バッチ参照・バッチ実行・右コピー・右移動の各ボタンを内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_browse_batch.configure(command=self._on_browse_batch_click)
        self.btn_run_batch.configure(command=self._on_run_batch_click)
        self.btn_copy_to_dest.configure(command=self._on_copy_to_dest_click)
        self.btn_move_to_dest.configure(command=self._on_move_to_dest_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_batch_file_path(self) -> str:
        """
        Summary:
            入力欄に表示されているバッチファイルパスを取得します。
        Description:
            1行入力値のため前後空白をトリムして返却します。
        Args:
            なし
        Returns:
            str - バッチファイルパス文字列。
        Example:
            batch_path = fws_view_component_file_workflow_filer_work_pane_obj.get_batch_file_path()
            # -> 'C:\\tools\\run.bat'
        """
        return self._var_batch_file.get().strip()

    def set_batch_file_path(self, path_str: str) -> None:
        """
        Summary:
            バッチファイルパス入力欄の表示文字列を更新します。
        Args:
            path_str: str - 設定するバッチファイルパス文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_work_pane_obj.set_batch_file_path("C:/tools/run.bat")
            # -> None
        """
        self._var_batch_file.set(path_str)
    #endregion
    #endregion

    #region Private Methods
    def _on_browse_batch_click(self) -> None:
        """
        Summary:
            バッチ参照ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_BROWSE_BATCH_CLICK)

    def _on_run_batch_click(self) -> None:
        """
        Summary:
            バッチ実行ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_RUN_BATCH_CLICK)

    def _on_copy_to_dest_click(self) -> None:
        """
        Summary:
            「右へコピー →」ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_COPY_TO_DEST_CLICK)

    def _on_move_to_dest_click(self) -> None:
        """
        Summary:
            「右へ移動 →」ボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_MOVE_TO_DEST_CLICK)
    #endregion
#endregion
