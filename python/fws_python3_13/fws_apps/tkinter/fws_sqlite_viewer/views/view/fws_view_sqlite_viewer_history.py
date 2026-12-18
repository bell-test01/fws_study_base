"""
Summary:
    SQLite Viewer 実行履歴ダイアログ用ビューモジュール。
Description:
    複数クエリの実行履歴一覧をポップアップ表示するダイアログUIを構築します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
#endregion

#region classes
class FwsViewSqliteViewerHistory(tk.Toplevel):
    """
    Summary:
        実行履歴ダイアログのビュークラス。
    Description:
        クエリおよび処理件数を表示する Treeview と閉じるボタンを配置し、現在テーマを適用します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ウィンドウに紐づくモーダルダイアログを初期化し、ウィジェットの生成とテーマ適用を行います。
        Args:
            parent: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        # 親ウィンドウに紐づくモーダルダイアログとして最前面関係と入力専有を設定
        self.transient(parent)
        self.grab_set()
        self.title("Query Execution History")

        self.frm_main: ttk.Frame
        """ttk.Frame - メインコンテナフレーム"""
        self.trv_history: ttk.Treeview
        """ttk.Treeview - 実行履歴表示用ツリービュー"""
        self.scr_history: ttk.Scrollbar
        """ttk.Scrollbar - 実行履歴縦スクロールバー"""
        self.btn_close: ttk.Button
        """ttk.Button - ダイアログを閉じるボタン"""

        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            Treeview、スクロールバー、ストライプタグ、閉じるボタンを構築し、テーマ配色を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_main = ttk.Frame(self)
        self.frm_main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns: tuple[str, str] = ("query", "rows")
        self.trv_history = ttk.Treeview(self.frm_main, columns=columns, show="headings")
        self.trv_history.heading("query", text="Query")
        self.trv_history.heading("rows", text="Rows")
        self.trv_history.column("query", width=450, anchor=tk.W)
        self.trv_history.column("rows", width=100, anchor=tk.E)

        self.scr_history = ttk.Scrollbar(
            self.frm_main,
            orient=tk.VERTICAL,
            command=self.trv_history.yview,
        )
        self.trv_history.configure(yscrollcommand=self.scr_history.set)

        self.trv_history.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scr_history.pack(side=tk.RIGHT, fill=tk.Y)

        # 現在のカラーモードに応じた偶数／奇数行ストライプ配色タグを設定
        even_bg, odd_bg = fws_gui_util_style.get_treeview_stripe_colors()
        fg_color: str = fws_gui_util_style.get_status_fg_color()
        self.trv_history.tag_configure("even", background=even_bg, foreground=fg_color)
        self.trv_history.tag_configure("odd", background=odd_bg, foreground=fg_color)

        self.btn_close = ttk.Button(self, text="OK")
        self.btn_close.pack(pady=(0, 10))
    #endregion
#endregion
