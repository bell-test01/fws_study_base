"""
Summary:
    参照 DB 選択バーの UI コンポーネントモジュール。
Description:
    Border.TFrame 内の1行レイアウトで DB パスラベル・入力/履歴 Combobox・
    開く/追加/新規ボタンを配置し、各操作をデコレータ駆動イベントディスパッチへ中継します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsViewComponentSqliteViewerDbBar(ttk.Frame):
    """
    Summary:
        参照 DB パス入力および開く・追加・新規操作を提供するバーコンポーネント。
    Description:
        ttk.Frame を継承し、DB パスの入力・履歴選択・操作ボタン群を1行に配置します。
        各ユーザー操作は emit_event() を通じて Event 層へ中継します。
    Example:
        fws_view_component_sqlite_viewer_db_bar_obj = (
            FwsViewComponentSqliteViewerDbBar(root)
        )
        fws_view_component_sqlite_viewer_db_bar_obj.grid(row=2, column=0, sticky=tk.EW)
        # -> <FwsViewComponentSqliteViewerDbBar object>
    """

    EVENT_CMB_DB_PATH_KEY_PRESS: str = "cmb_db_path_key_press"
    """str - DBパスコンボボックス Enter 確定イベント名"""

    EVENT_CMB_DB_PATH_SELECT: str = "cmb_db_path_select"
    """str - DBパスコンボボックス履歴選択イベント名"""

    EVENT_BTN_OPEN_DB_CLICK: str = "btn_open_db_click"
    """str - 開くボタン押下イベント名"""

    EVENT_BTN_ATTACH_DB_CLICK: str = "btn_attach_db_click"
    """str - 追加ボタン押下イベント名"""

    EVENT_BTN_NEW_DB_CLICK: str = "btn_new_db_click"
    """str - 新規ボタン押下イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            参照 DB 選択バーを生成してウィジェット配置およびイベント接続を完結させます。
        Description:
            既定スタイル・余白として Border.TFrame / (6, 4) を適用し、
            内部ウィジェット生成およびイベント中継バインドを順に実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は (6, 4)。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_bar_obj = (
                FwsViewComponentSqliteViewerDbBar(root)
            )
            # -> <FwsViewComponentSqliteViewerDbBar object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._var_db_path: tk.StringVar = tk.StringVar(master=self)
        """tk.StringVar - DBパス入力コンボボックスのバインド変数"""
        self._lbl_db_path: ttk.Label
        """ttk.Label - DBパス見出しラベル"""
        self.cmb_db_path: ttk.Combobox
        """ttk.Combobox - DBパス入力・履歴選択コンボボックス"""
        self.btn_open_db: ttk.Button
        """ttk.Button - DBファイルを開くボタン"""
        self.btn_attach_db: ttk.Button
        """ttk.Button - DBファイルをアタッチ追加するボタン"""
        self.btn_new_db: ttk.Button
        """ttk.Button - 新規DBファイルを作成するボタン"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            参照 DB 選択バー内の各ウィジェットを1行で生成・配置します。
        Description:
            DBパスコンボボックスを伸縮主体（column=1, weight=1）として、
            ラベル・コンボボックス・開く・追加・新規ボタンを grid 配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        self._lbl_db_path = ttk.Label(self, text="DB:")
        self._lbl_db_path.grid(row=0, column=0, padx=(0, 6), sticky=tk.W)

        self.cmb_db_path = ttk.Combobox(
            self,
            textvariable=self._var_db_path,
            state="normal",
            width=1,
        )
        self.cmb_db_path.grid(row=0, column=1, padx=(0, 6), sticky=tk.EW)

        self.btn_open_db = ttk.Button(self, text="開く")
        self.btn_open_db.grid(row=0, column=2, padx=(0, 4))

        self.btn_attach_db = ttk.Button(self, text="追加")
        self.btn_attach_db.grid(row=0, column=3, padx=(0, 4))

        self.btn_new_db = ttk.Button(self, text="新規")
        self.btn_new_db.grid(row=0, column=4)

    def _bind_events(self) -> None:
        """
        Summary:
            バー内の各ウィジェット操作を内部中継メソッドへ接続します。
        Description:
            コンボボックスの Enter 確定・履歴選択、および各ボタンの押下操作を登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_db_path.bind("<Return>", self._on_db_path_key_press)
        self.cmb_db_path.bind("<<ComboboxSelected>>", self._on_db_path_select)
        self.btn_open_db.configure(command=self._on_open_db_click)
        self.btn_attach_db.configure(command=self._on_attach_db_click)
        self.btn_new_db.configure(command=self._on_new_db_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_db_path(self) -> str:
        r"""
        Summary:
            DB パスコンボボックスの入力文字列を取得します。
        Description:
            前後空白を除去した現在の DB パス文字列を返却します。
        Args:
            なし
        Returns:
            str - 前後空白除去済みの DB パス文字列。
        Example:
            db_path = fws_view_component_sqlite_viewer_db_bar_obj.get_db_path()
            print(db_path)
            # -> C:\data\sample.db
        """
        return self._var_db_path.get().strip()

    def set_db_path(self, db_path: str) -> None:
        r"""
        Summary:
            DB パスコンボボックスの表示文字列を設定します。
        Description:
            バインド変数を通じてコンボボックスの現在値を更新します。
        Args:
            db_path: str - 表示する DB パス文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_bar_obj.set_db_path(r"C:\data\sample.db")
            # -> None（コンボボックス表示値を更新）
        """
        self._var_db_path.set(db_path)

    def set_db_history(self, db_paths: list[str]) -> None:
        """
        Summary:
            DB パスコンボボックスの候補履歴リストを更新します。
        Description:
            渡されたパス一覧をコンボボックスのドロップダウン候補へ設定します。
        Args:
            db_paths: list[str] - ドロップダウンへ設定する DB パス履歴リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_bar_obj.set_db_history(["a.db", "b.db"])
            # -> None（コンボボックス候補履歴を更新）
        """
        self.cmb_db_path["values"] = db_paths
    #endregion
    #endregion

    #region Private Methods
    def _on_db_path_key_press(self, _event: Any = None) -> None:
        """
        Summary:
            DB パス入力欄の Enter キー確定をイベントハンドラへ中継します。
        Description:
            現在の DB パス文字列を添えて EVENT_CMB_DB_PATH_KEY_PRESS を送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CMB_DB_PATH_KEY_PRESS,
            self.get_db_path(),
        )

    def _on_db_path_select(self, _event: Any = None) -> None:
        """
        Summary:
            DB パス履歴の選択操作をイベントハンドラへ中継します。
        Description:
            選択された DB パス文字列を添えて EVENT_CMB_DB_PATH_SELECT を送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CMB_DB_PATH_SELECT,
            self.get_db_path(),
        )

    def _on_open_db_click(self) -> None:
        """
        Summary:
            開くボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_OPEN_DB_CLICK を emit_event() で送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_OPEN_DB_CLICK)

    def _on_attach_db_click(self) -> None:
        """
        Summary:
            追加ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_ATTACH_DB_CLICK を emit_event() で送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_ATTACH_DB_CLICK)

    def _on_new_db_click(self) -> None:
        """
        Summary:
            新規ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_NEW_DB_CLICK を emit_event() で送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_NEW_DB_CLICK)
    #endregion
#endregion
