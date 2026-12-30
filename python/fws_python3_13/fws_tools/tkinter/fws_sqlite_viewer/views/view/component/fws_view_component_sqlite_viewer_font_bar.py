"""
Summary:
    文字サイズ入力バーの汎用 UI コンポーネントモジュール。
Description:
    Border.TFrame 内の1行レイアウトで見出しラベルと文字サイズ入力 Entry を配置し、
    Enter 確定およびフォーカス喪失時の入力文字列をデコレータ駆動イベントディスパッチへ中継します。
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
class FwsViewComponentSqliteViewerFontBar(ttk.Frame):
    """
    Summary:
        文字サイズ入力欄を提供する汎用バーコンポーネント。
    Description:
        ttk.Frame を継承し、見出しラベルと幅指定可能な文字サイズ入力欄を1行に配置します。
        Return キー押下および FocusOut 時に現在の入力文字列を毎回 emit_event() で通知します。
    Example:
        fws_view_component_sqlite_viewer_font_bar_obj = (
            FwsViewComponentSqliteViewerFontBar(root)
        )
        fws_view_component_sqlite_viewer_font_bar_obj.grid(row=0, column=0, sticky=tk.W)
        # -> <FwsViewComponentSqliteViewerFontBar object>
    """

    EVENT_ENT_FONT_SIZE_CHANGE: str = "ent_font_size_change"
    """str - 文字サイズ入力変更通知イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        label_text: str = "文字サイズ:",
        entry_width: int = 4,
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            文字サイズ入力バーを生成してウィジェット配置およびイベント接続を完結させます。
        Description:
            指定された見出し文字列・入力欄幅・イベントスコープ・スタイル・余白で初期化し、
            内部ウィジェット生成およびイベント中継バインドを順に実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            label_text: str - 左側見出しラベルの表示文字列。既定値は "文字サイズ:"。
            entry_width: int - 文字サイズ入力欄の桁幅。既定値は 4。
            event_scope: str - 同一部品複数配置時にイベントを振り分けるスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は (6, 4)。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_font_bar_obj = (
                FwsViewComponentSqliteViewerFontBar(root, label_text="Font:", entry_width=5)
            )
            # -> <FwsViewComponentSqliteViewerFontBar object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._label_text: str = label_text
        """str - 見出しラベル表示文字列"""
        self._entry_width: int = entry_width
        """int - 文字サイズ入力欄の幅"""
        self._event_scope: str = event_scope
        """str - イベント送出時スコープ名"""
        self._var_font_size: tk.StringVar = tk.StringVar(master=self)
        """tk.StringVar - 文字サイズ入力欄のバインド変数"""
        self._lbl_font_size: ttk.Label
        """ttk.Label - 文字サイズ見出しラベル"""
        self.ent_font_size: ttk.Entry
        """ttk.Entry - 文字サイズ入力エントリー"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            文字サイズ入力バー内の各ウィジェットを1行で生成・配置します。
        Description:
            見出しラベルと文字サイズ入力エントリーを横並びで grid 配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._lbl_font_size = ttk.Label(self, text=self._label_text)
        self._lbl_font_size.grid(row=0, column=0, padx=(0, 6), sticky=tk.W)

        self.ent_font_size = ttk.Entry(
            self,
            width=self._entry_width,
            textvariable=self._var_font_size,
        )
        self.ent_font_size.grid(row=0, column=1, sticky=tk.W)

    def _bind_events(self) -> None:
        """
        Summary:
            入力確定およびフォーカス喪失イベントを内部中継メソッドへ接続します。
        Description:
            Return キーおよび FocusOut の発火を _on_font_size_change へ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_font_size.bind("<Return>", self._on_font_size_change)
        self.ent_font_size.bind("<FocusOut>", self._on_font_size_change)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_font_size_text(self) -> str:
        """
        Summary:
            文字サイズ入力欄の現在文字列を取得します。
        Description:
            前後空白を除去した現在の入力文字列を返却します。
        Args:
            なし
        Returns:
            str - 前後空白除去済みの文字サイズ文字列。
        Example:
            size_text = fws_view_component_sqlite_viewer_font_bar_obj.get_font_size_text()
            print(size_text)
            # -> 10
        """
        return self._var_font_size.get().strip()

    def set_font_size_text(self, size_text: str) -> None:
        """
        Summary:
            文字サイズ入力欄の表示文字列を設定します。
        Description:
            バインド変数を通じて文字サイズ入力欄の表示値を更新します。
        Args:
            size_text: str - 表示する文字サイズ文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_font_bar_obj.set_font_size_text("12")
            # -> None（入力欄の表示値を更新）
        """
        self._var_font_size.set(size_text)
    #endregion
    #endregion

    #region Private Methods
    def _on_font_size_change(self, _event: Any = None) -> None:
        """
        Summary:
            文字サイズ入力欄の確定・フォーカス離脱をイベントハンドラへ中継します。
        Description:
            前回値との差分比較による抑止を行わず、現在の入力文字列を毎回
            EVENT_ENT_FONT_SIZE_CHANGE として送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_ENT_FONT_SIZE_CHANGE,
            self.get_font_size_text(),
            scope=self._event_scope,
        )
    #endregion
#endregion
