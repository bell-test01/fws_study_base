"""
Summary:
    標準 PhotoImage のみでグループ別画像を縦並び表示するギャラリーコンポーネントモジュール。
Description:
    Pillow 等の外部ライブラリを使わず tkinter.PhotoImage のみで画像を読み込み、
    GC 防止のためインスタンスリストへ保持した状態でグループ見出し＋ファイル名＋画像を縦配置します。
    0件または全画像読込不可時は案内メッセージを表示します。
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
#endregion

#region classes
class FwsViewComponentChatTemplateImageGallery(ttk.Frame):
    """
    Summary:
        グループ別画像一覧を縦並び表示する軽量画像ギャラリーコンポーネント。
    Description:
        将来 fws_lib 昇格を想定した汎用部品です。読込失敗画像は安全にスキップし、
        1枚も表示できない場合は empty_text を表示します。
    Example:
        fws_image_gallery_obj = FwsViewComponentChatTemplateImageGallery(parent)
        fws_image_gallery_obj.set_groups([("RTX1220", [{"name": "note1", "path": "note1.png"}])])
        # -> <FwsViewComponentChatTemplateImageGallery object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            画像ギャラリーコンポーネントを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_image_gallery_obj = FwsViewComponentChatTemplateImageGallery(parent)
            # -> <FwsViewComponentChatTemplateImageGallery object>
        """
        super().__init__(parent, **kwargs)
        self._photos: list[tk.PhotoImage] = []
        """list[tk.PhotoImage] - GC防止用の画像オブジェクト保持リスト"""
        self._image_labels: list[tk.Label] = []
        """list[tk.Label] - テーマ追従更新対象の画像表示ラベルリスト"""
        self.columnconfigure(0, weight=1)
        fws_gui_util_style.apply_widget_theme(self)
    #endregion

    #region Public Methods
    def set_groups(
        self,
        groups: list[tuple[str, list[dict[str, str]]]],
        empty_text: str = "注意事項無し",
    ) -> None:
        """
        Summary:
            グループ別の画像リストを描画します。
        Description:
            既存表示と保持画像を破棄した後、各グループの画像を tk.PhotoImage で読み込みます。
            読込失敗画像はスキップし、1枚も表示できなかった場合は empty_text ラベルを表示します。
        Args:
            groups: list[tuple[str, list[dict[str, str]]]] - (グループ見出し, [{"name": ..., "path": ...}, ...]) のリスト。
            empty_text: str - 表示対象画像が0件の場合の案内文言。既定値は "注意事項無し"。
        Returns:
            None - 戻り値なし。
        Example:
            fws_image_gallery_obj.set_groups([("RTX1220", [{"name": "note1", "path": "note1.png"}])])
            # -> None
        """
        for child in self.winfo_children():
            child.destroy()
        self._photos.clear()
        self._image_labels.clear()

        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )

        row_idx: int = 0
        loaded_count: int = 0
        for group_title, items in groups:
            loaded_items: list[tuple[str, tk.PhotoImage]] = []
            for item in items:
                img_path: str = item.get("path", "")
                if not img_path:
                    continue
                try:
                    photo: tk.PhotoImage = tk.PhotoImage(file=img_path)
                except (tk.TclError, OSError):
                    # 非対応フォーマットやアクセス不能画像はUI全体を壊さずスキップする
                    continue
                loaded_items.append((item.get("name", ""), photo))

            if not loaded_items:
                continue

            lbl_group: ttk.Label = ttk.Label(self, text=f"[{group_title}]")
            lbl_group.grid(row=row_idx, column=0, sticky=tk.W, pady=(4, 2))
            row_idx += 1

            for name, photo in loaded_items:
                self._photos.append(photo)
                loaded_count += 1
                if name:
                    lbl_name: ttk.Label = ttk.Label(self, text=name)
                    lbl_name.grid(row=row_idx, column=0, sticky=tk.W, padx=(8, 0), pady=(2, 1))
                    row_idx += 1
                lbl_img: tk.Label = tk.Label(
                    self,
                    image=photo,
                    background=palette["panel_bg"],
                    foreground=palette["fg"],
                    anchor=tk.W,
                )
                lbl_img.grid(row=row_idx, column=0, sticky=tk.W, padx=(8, 0), pady=(0, 4))
                self._image_labels.append(lbl_img)
                row_idx += 1

        if loaded_count == 0:
            lbl_empty: ttk.Label = ttk.Label(self, text=empty_text)
            lbl_empty.grid(row=0, column=0, sticky=tk.W, pady=2)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて画像表示ラベルの背景色・文字色を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_image_gallery_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        for lbl_img in self._image_labels:
            if lbl_img.winfo_exists():
                lbl_img.configure(background=palette["panel_bg"], foreground=palette["fg"])
    #endregion
#endregion
