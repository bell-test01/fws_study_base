"""
Summary:
    アコーディオンブロックコンポーネントモジュール。
Description:
    開閉トグルボタンとタイトルラベルを備えたヘッダー、および折りたたみ可能なコンテンツコンテナを内包する
    アコーディオンブロックフレームを提供します。
Attachment:
    なし
Version:
    2.5.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion

#region classes
class FwsFrameAccordion(ttk.Frame):
    """
    Summary:
        アコーディオンブロッククラス。
    Description:
        ttk.Frame を継承し、ヘッダー（タイトルラベル、トグルボタン）とコンテンツコンテナを配置して、
        トグルボタン押下によるコンテンツ領域の表示・非表示を自律制御します。
    Example:
        fws_frame_accordion_obj = FwsFrameAccordion(parent_frame, title="詳細設定")
        fws_frame_accordion_obj.get_title()
        # -> '詳細設定'
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        title: str = "",
        is_expanded: bool = True,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            Border.TFrame 枠線スタイルを設定し、ヘッダーフレーム（トグルボタン、タイトル）とコンテンツ用コンテナを構築します。
        Args:
            parent: Any - 親ウィジェット。
            title: str - ヘッダーに表示するタイトル文字列（デフォルト ""）。
            is_expanded: bool - 初期展開状態フラグ（デフォルト True）。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_accordion_obj = FwsFrameAccordion(parent_frame, title="詳細設定", is_expanded=True)
            # -> <FwsFrameAccordion object>
        """
        super().__init__(parent, style="Border.TFrame", **kwargs)
        self.frm_header: ttk.Frame
        """ttk.Frame - ヘッダーフレーム"""
        self.frm_header_actions: ttk.Frame
        """ttk.Frame - ヘッダー右端アクションウィジェット配置用フレーム"""
        self.btn_toggle: ttk.Button
        """ttk.Button - 開閉トグルボタン"""
        self.lbl_title: ttk.Label
        """ttk.Label - ヘッダータイトルラベル"""
        self.container: ttk.Frame
        """ttk.Frame - 外部ウィジェット配置用コンテンツコンテナ"""
        self.is_expanded: bool = is_expanded
        """bool - コンテンツコンテナの展開状態フラグ"""

        self._init_layout(title)

    def _init_layout(self, title: str) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            ヘッダーフレーム（トグルボタン、タイトルラベル、右端アクション領域）およびコンテンツコンテナを配置します。
        Args:
            title: str - 表示するタイトル文字列。
        Returns:
            None - 戻り値なし。
        """
        self.frm_header = ttk.Frame(self)
        self.frm_header.pack(side=tk.TOP, fill=tk.X, padx=3, pady=3)

        self.btn_toggle = ttk.Button(
            self.frm_header,
            text="▼" if self.is_expanded else "▶",
            width=3,
            command=self.toggle,
        )
        self.btn_toggle.pack(side=tk.LEFT)

        self.lbl_title = ttk.Label(self.frm_header, text=title)
        self.lbl_title.pack(side=tk.LEFT, padx=5)

        self.frm_header_actions = ttk.Frame(self.frm_header)
        self.frm_header_actions.pack(side=tk.RIGHT)

        self.container = ttk.Frame(self)
        if self.is_expanded:
            self.container.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=2, pady=2)
    #endregion

    #region Public Methods
    def expand(self) -> None:
        """
        Summary:
            アコーディオンを展開してコンテンツコンテナを表示します。
        Description:
            既に展開中の場合は何もせず終了します。
            折りたたみ中の場合はコンテナを表示し、トグルボタン表記を「▼」へ更新して <<AccordionToggled>> 仮想イベントを発行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_accordion_obj.expand()
            fws_frame_accordion_obj.is_expanded
            # -> True
        """
        # 既に展開済みなら仮想イベントの重複発火を防ぐため早期リターン
        if self.is_expanded:
            return
        self.container.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=2, pady=2)
        self.btn_toggle.configure(text="▼")
        self.is_expanded = True
        # 親側のスクロール領域追従等を促すため状態変更後に仮想イベントを発行
        self.event_generate("<<AccordionToggled>>")

    def collapse(self) -> None:
        """
        Summary:
            アコーディオンを折りたたんでコンテンツコンテナを非表示にします。
        Description:
            既に折りたたみ中の場合は何もせず終了します。
            展開中の場合はコンテナを非表示にし、トグルボタン表記を「▶」へ更新して <<AccordionToggled>> 仮想イベントを発行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_accordion_obj.collapse()
            fws_frame_accordion_obj.is_expanded
            # -> False
        """
        # 既に折りたたみ済みなら仮想イベントの重複発火を防ぐため早期リターン
        if not self.is_expanded:
            return
        # 内部ウィジェットの状態を保持したまま非表示化するため pack_forget() を使用する
        self.container.pack_forget()
        self.btn_toggle.configure(text="▶")
        self.is_expanded = False
        # 親側のスクロール領域追従等を促すため状態変更後に仮想イベントを発行
        self.event_generate("<<AccordionToggled>>")

    def toggle(self) -> None:
        """
        Summary:
            コンテンツコンテナの開閉（トグル）を行います。
        Description:
            現在の展開状態に応じて collapse() または expand() を呼び出し、開閉状態を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_accordion_obj.toggle()
            fws_frame_accordion_obj.is_expanded
            # -> False (展開状態から呼び出した場合)
        """
        if self.is_expanded:
            self.collapse()
        else:
            self.expand()

    def set_title(self, title: str) -> None:
        """
        Summary:
            ヘッダーのタイトル文字列を更新します。
        Description:
            タイトルラベルの表示文字列を指定された文字列に変更します。
        Args:
            title: str - 新しいタイトル文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_accordion_obj.set_title("基本設定")
            fws_frame_accordion_obj.get_title()
            # -> '基本設定'
        """
        self.lbl_title.configure(text=title)

    def get_title(self) -> str:
        """
        Summary:
            現在のヘッダータイトル文字列を取得します。
        Description:
            タイトルラベルに設定されているテキストを文字列として返却します。
        Args:
            なし
        Returns:
            str - 現在のタイトル文字列。
        Example:
            title = fws_frame_accordion_obj.get_title()
            # -> '基本設定'
        """
        return str(self.lbl_title.cget("text"))
    #endregion
#endregion
