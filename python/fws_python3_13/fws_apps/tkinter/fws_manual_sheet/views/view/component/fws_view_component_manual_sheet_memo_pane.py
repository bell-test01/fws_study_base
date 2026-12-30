"""
Summary:
    見出し・垂直スクロールバー付き複数行メモ入力コンポーネントモジュール。
Description:
    ラベルと undo=True の tk.Text（垂直スクロールバー付き）を1フレームに集約した
    メモ入力ペインコンポーネントを提供します。
    将来の fws_lib 昇格を見据え、fws_apps.* への依存を持たない汎用構成としています。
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
#endregion


#region classes
class FwsViewComponentManualSheetMemoPane(ttk.Frame):
    """
    Summary:
        見出しラベルと垂直スクロールバー付きメモ入力欄（tk.Text）の複合フレームコンポーネントクラス。
    Description:
        ttk.Frame を継承し、上段に見出しラベル、下段専用サブフレーム内に undo=True の
        tk.Text と垂直スクロールバーを配置します。取得時は末尾改行を除いた文字列を非トリムで返却します。
    Example:
        fws_view_component_manual_sheet_memo_pane_obj = (
            FwsViewComponentManualSheetMemoPane(parent_pane)
        )
        # -> <FwsViewComponentManualSheetMemoPane object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        label_text: str = "メモ",
        height: int = 6,
        wrap: str = tk.WORD,
        padding: Any = (0, 6, 0, 0),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            メモ入力ペインコンポーネントを生成し、ウィジェット構築とテーマ適用を行います。
        Description:
            ラベル文言・表示行数・折り返し設定・余白を初期化し、
            見出しラベルとスクロールバー付き tk.Text を配置した上で現在カラーモードを適用します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            label_text: str - 見出しラベル文言。既定値は "メモ"。
            height: int - tk.Text の初期表示行数。既定値は 6。
            wrap: str - tk.Text の折り返し設定。既定値は tk.WORD。
            padding: Any - フレーム内側余白。既定値は (0, 6, 0, 0)。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_memo_pane_obj = (
                FwsViewComponentManualSheetMemoPane(parent_pane)
            )
            # -> <FwsViewComponentManualSheetMemoPane object>
        """
        super().__init__(parent, padding=padding, **kwargs)
        self._label_text: str = label_text
        """str - メモ欄の見出しラベル文言"""
        self._height: int = height
        """int - メモ入力欄の初期表示行数"""
        self._wrap: str = wrap
        """str - メモ入力欄の折り返し設定"""
        self._txt_body: tk.Text
        """tk.Text - 複数行メモ入力ウィジェット"""

        self._create_widgets()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            見出しラベルと垂直スクロールバー付き tk.Text を生成・配置します。
        Description:
            attach_scrollbars() の本体 (row=0, column=0) 配置前提を満たすため、
            row=1 に専用サブフレーム frm_body を設けて Text と垂直スクロールバーを格納します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        lbl_memo: ttk.Label = ttk.Label(self, text=self._label_text)
        lbl_memo.grid(row=0, column=0, sticky=tk.W)

        self.rowconfigure(1, weight=1)
        frm_body: ttk.Frame = ttk.Frame(self)
        frm_body.grid(row=1, column=0, sticky=tk.NSEW)
        frm_body.columnconfigure(0, weight=1)
        frm_body.rowconfigure(0, weight=1)

        self._txt_body = tk.Text(
            frm_body,
            undo=True,
            wrap=self._wrap,
            height=self._height,
        )
        self._txt_body.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(
            frm_body,
            self._txt_body,
            enable_vertical=True,
            enable_horizontal=False,
        )
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_text(self) -> str:
        """
        Summary:
            メモ入力欄の本文文字列を非トリムで取得します。
        Description:
            tk.Text 末尾の自動付与改行のみを除いた "1.0"〜"end-1c" の範囲をそのまま返却します。
        Args:
            なし
        Returns:
            str - 入力されているメモ本文文字列。
        Example:
            memo = fws_view_component_manual_sheet_memo_pane_obj.get_text()
            # -> '注意事項\n'
        """
        return self._txt_body.get("1.0", "end-1c")

    def set_text(self, text: str, clear_history: bool = False) -> None:
        """
        Summary:
            メモ入力欄へ本文を設定し、必要に応じて Undo/Redo 履歴を初期化します。
        Description:
            保存後の同一テキスト再読込でカーソルや編集履歴が不要に破棄されないよう、
            clear_history が True または現在本文と異なる場合のみ内容を書き換えます。
        Args:
            text: str - 設定するメモ本文文字列。
            clear_history: bool - Undo/Redo 履歴を初期化する場合は True。既定値は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_memo_pane_obj.set_text("備考", clear_history=True)
            # -> None
        """
        if clear_history or self._txt_body.get("1.0", "end-1c") != text:
            self._txt_body.delete("1.0", tk.END)
            self._txt_body.insert("1.0", text)
        if clear_history:
            self._txt_body.edit_reset()
    #endregion
    #endregion
#endregion
