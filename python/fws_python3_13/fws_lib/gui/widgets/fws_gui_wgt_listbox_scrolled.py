"""
Summary:
    縦スクロールバー付きリストボックスコンポーネントモジュール。
Description:
    内部に tk.Listbox と縦 ttk.Scrollbar を grid 配置で連携させ、
    項目設定および選択インデックス取得の共通インターフェースを提供します。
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
class FwsListboxScrolled(ttk.Frame):
    """
    Summary:
        縦スクロールバー付きリストボックスクラス。
    Description:
        ttk.Frame を継承し、内部に tk.Listbox と縦 ttk.Scrollbar を配置します。
        他ウィジェット操作時に選択表示が解除されないよう exportselection=False を既定とします。
    Example:
        fws_listbox_scrolled_obj = FwsListboxScrolled(parent_frame, width=24)
        fws_listbox_scrolled_obj.set_items(["項目A", "項目B"])
        # -> <FwsListboxScrolled object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        exportselection: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            縦スクロールバー付きリストボックスを生成し、テーマを初期適用します。
        Description:
            内部の tk.Listbox と縦 ttk.Scrollbar を構築・連携配置し、
            現在カラーモードの配色を適用します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            exportselection: bool - 選択状態を OS クリップボード選択へエクスポートするか。既定値は False。
            **kwargs: Any - tk.Listbox に渡す追加オプション（width, height 等）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_listbox_scrolled_obj = FwsListboxScrolled(parent_frame, width=24)
            # -> <FwsListboxScrolled object>
        """
        super().__init__(parent)
        self.lst_items: tk.Listbox
        """tk.Listbox - 内部リストボックス本体"""
        self._scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""

        self._create_widgets(exportselection=exportselection, **kwargs)
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(
        self,
        exportselection: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            内部リストボックスと縦スクロールバーを生成・配置します。
        Description:
            他ウィジェット操作時に選択表示が解除されないよう exportselection=False を既定とし、
            リストボックス本体のみ伸縮するよう grid 配置とスクロール連動を構成します。
        Args:
            exportselection: bool - 選択状態を OS クリップボード選択へエクスポートするか。既定値は False。
            **kwargs: Any - tk.Listbox 生成オプション。
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        # 他ウィジェット操作時に選択表示が解除されないよう exportselection=False を既定とする
        self.lst_items = tk.Listbox(self, exportselection=exportselection, **kwargs)
        self.lst_items.grid(row=0, column=0, sticky=tk.NSEW)

        self._scb_v, _ = fws_gui_util_widget.attach_scrollbars(
            self,
            self.lst_items,
            enable_vertical=True,
            enable_horizontal=False,
        )
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_items(self, items: list[str]) -> None:
        """
        Summary:
            リストボックスの表示項目を指定リストで置き換えます。
        Description:
            既存項目をすべて削除した後、渡された文字列リストを先頭から順に挿入します。
        Args:
            items: list[str] - 表示する項目文字列のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_listbox_scrolled_obj.set_items(["項目1", "項目2"])
            # -> None（リストボックスに2件の項目を設定）
        """
        self.lst_items.delete(0, tk.END)
        for item in items:
            self.lst_items.insert(tk.END, item)

    def get_selected_index(self) -> int | None:
        """
        Summary:
            現在選択されている先頭項目のインデックスを取得します。
        Description:
            選択項目が存在する場合は 0 始まりの整数インデックスを返却し、未選択時は None を返します。
        Args:
            なし
        Returns:
            int | None - 選択項目の 0 始まりインデックス。未選択時は None。
        Example:
            idx = fws_listbox_scrolled_obj.get_selected_index()
            # -> 0（先頭項目選択時）
        """
        selection: tuple[int, ...] = self.lst_items.curselection()
        return int(selection[0]) if selection else None
    #endregion
    #endregion
#endregion
