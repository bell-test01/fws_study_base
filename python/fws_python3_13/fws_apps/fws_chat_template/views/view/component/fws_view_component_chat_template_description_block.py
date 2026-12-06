"""
Summary:
    Description領域コンポーネントモジュール。
Description:
    チケット詳細テキストエリア、比較ボタン、およびアコーディオン開閉を一体化した
    専用コンポーネント FwsViewComponentChatTemplateDescriptionBlock を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.common import fws_string_util
from fws_lib.tkinter.views.view.component import (
    fws_view_component_lib_accordion_block,
    fws_view_component_lib_scrolled_text,
)
#endregion

#region classes
class FwsViewComponentChatTemplateDescriptionBlock(ttk.Frame):
    """
    Summary:
        Description領域コンポーネントクラス。
    Description:
        ttk.Frame を継承し、FwsViewComponentLibAccordionBlock を内包してチケット詳細テキストエリア（FwsViewComponentLibScrolledText）
        および比較ボタンフレームを一体化してカプセル化します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        title: str = "Description:",
        height: int = 1,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ウィジェット上に基底フレームを初期化し、タイトルおよび初期行数と内部属性を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            title: str - アコーディオンヘッダーに表示するタイトル（デフォルト "Description:"）。
            height: int - テキストエリアの最小初期行数（デフォルト 1）。
            **kwargs: Any - ttk.Frame に渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)

        self._title: str = title
        """str - アコーディオンヘッダーに表示するタイトル"""
        self._height: int = height
        """int - テキストエリアの最小初期行数"""
        self.blk_accordion: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - Descriptionアコーディオンブロック"""
        self.txt_description: fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText
        """fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText - チケット詳細スクロール付きテキストエリア"""
        self.btn_compare: ttk.Button
        """ttk.Button - 差分比較ボタン"""
        self._on_compare: Callable[[], None]
        """Callable[[], None] - 比較ボタン押下時コールバック"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            FwsViewComponentLibAccordionBlock を折りたたみ状態で配置し、その container 内に FwsViewComponentLibScrolledText
            およびボタンフレーム（比較）を順次配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. アコーディオンブロック配置
        self.blk_accordion = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(self, title=self._title, is_expanded=False)
        self.blk_accordion.pack(fill=tk.BOTH, expand=True)

        # 2. コンテナ内に各ウィジェットを順次配置
        # 2-1. スクロール付きテキストエリア
        self.txt_description = fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText(
            self.blk_accordion.container,
            width=1,
            height=self._height,
            wrap=tk.NONE,
        )
        self.txt_description.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # 2-2. ボタンフレーム（比較）
        frm_desc_buttons: ttk.Frame = ttk.Frame(self.blk_accordion.container)
        frm_desc_buttons.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(5, 2))
        self.btn_compare = ttk.Button(frm_desc_buttons, text="比較", width=12, command=self._on_compare_click)
        self.btn_compare.pack(side=tk.LEFT, padx=(0, 5))

    def set_callbacks(
        self,
        on_compare: Callable[[], None],
    ) -> None:
        """
        Summary:
            各種イベントコールバックを設定します。
        Description:
            比較ボタン押下時に呼び出す外部コールバック関数を登録します。
        Args:
            on_compare: Callable[[], None] - 比較ボタン押下時コールバック。
        Returns:
            None - 戻り値なし。
        """
        self._on_compare = on_compare

    def get_text(self) -> str:
        """
        Summary:
            テキスト内容を取得します。
        Description:
            テキストエリアの全文字列を取得して末尾の改行コードを除去した上で、
            バックスラッシュおよび実改行を可逆エスケープ表現へ変換して返却します。
        Args:
            なし
        Returns:
            str - 可逆エスケープ済みのテキスト文字列。
        """
        raw_text: str = str(self.txt_description.get("1.0", tk.END)).rstrip("\r\n")
        return fws_string_util.escape_newlines(raw_text)

    def set_text(self, text: str) -> None:
        """
        Summary:
            テキスト内容を設定します。
        Description:
            既存のテキスト内容をクリアし、可逆エスケープ表現を実改行へ復元した文字列をテキストエリアへ挿入します。
        Args:
            text: str - 設定するテキスト文字列（可逆エスケープ済み）。
        Returns:
            None - 戻り値なし。
        """
        self.clear_text()
        self.txt_description.insert("1.0", fws_string_util.unescape_newlines(text))

    def clear_text(self) -> None:
        """
        Summary:
            テキスト内容をクリアします。
        Description:
            テキストエリアの内容を先頭から末尾まで全削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_description.delete("1.0", tk.END)

    def toggle(self) -> None:
        """
        Summary:
            アコーディオンの開閉を切り替えます。
        Description:
            内包する FwsViewComponentLibAccordionBlock の toggle メソッドを呼び出し、開閉状態を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_accordion.toggle()
    #endregion

    #region Private Methods
    def _on_compare_click(self) -> None:
        """
        Summary:
            比較ボタン押下時の内部ラッパー処理を行います。
        Description:
            登録されている _on_compare コールバックを呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_compare()
    #endregion
#endregion
