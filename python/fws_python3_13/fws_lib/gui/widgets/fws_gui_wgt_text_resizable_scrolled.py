"""
Summary:
    縦横スクロールバー付き・右下ドラッグでリサイズ可能な Text ウィジェットモジュール。
Description:
    tk.Text を継承しつつ外枠コンテナフレームへスクロールバーとリサイズグリップを配置し、
    ジオメトリメソッドを外枠コンテナへ転送するリサイズ対応テキストウィジェットを提供します。
Attachment:
    なし
Version:
    2.5.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui._internal import fws_gui_internal_geometry, fws_gui_internal_scroll
from fws_lib.gui.utils import fws_gui_util_style
#endregion

#region classes
class FwsTextResizableScrolled(tk.Text):
    """
    Summary:
        縦横スクロールバーと右下リサイズグリップを備えた Text ウィジェットクラス。
    Description:
        tk.Text を単一継承し、外枠コンテナ（FwsManagedContainer）内に縦横スクロールバーと
        ドラッグ操作可能なリサイズグリップを配置して、pack/grid/place 操作を外枠へ転送します。
    Example:
        fws_text_resizable_scrolled_obj = FwsTextResizableScrolled(parent_frame, width=400, height=200)
        fws_text_resizable_scrolled_obj.insert("1.0", "sample")
        fws_text_resizable_scrolled_obj.get("1.0", "end-1c")
        # -> 'sample'
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Misc,
        width: int = 400,
        height: int = 200,
        min_width: int = 120,
        min_height: int = 80,
        wrap: str = tk.NONE,
        undo: bool = True,
        **text_kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            外枠コンテナ、Text本体、縦横スクロールバー、リサイズグリップを初期化・配置し、
            テーマ適用とジオメトリ転送を設定します。
        Args:
            master: tk.Misc - 親ウィジェット。
            width: int - 初期幅（ピクセル）。デフォルトは 400。
            height: int - 初期高さ（ピクセル）。デフォルトは 200。
            min_width: int - リサイズ時の最小幅（ピクセル）。デフォルトは 120。
            min_height: int - リサイズ時の最小高さ（ピクセル）。デフォルトは 80。
            wrap: str - テキスト折り返し設定。デフォルトは tk.NONE。
            undo: bool - Undo機能の有効化フラグ。デフォルトは True。
            **text_kwargs: Any - tk.Text に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_resizable_scrolled_obj = FwsTextResizableScrolled(parent_frame, width=400, height=200, min_width=120, min_height=80)
            # -> <FwsTextResizableScrolled object>
        """
        self._fws_managed_container_obj: fws_gui_internal_geometry.FwsManagedContainer = (
            fws_gui_internal_geometry.FwsManagedContainer(
                master,
                width=width,
                height=height,
            )
        )
        """fws_gui_internal_geometry.FwsManagedContainer - 外枠コンテナフレーム"""
        # 内部Text要求サイズによるコンテナ自動伸縮を止め、指定・ドラッグ変更サイズを維持する
        self._fws_managed_container_obj.grid_propagate(False)
        self._fws_managed_container_obj.columnconfigure(0, weight=1)
        self._fws_managed_container_obj.rowconfigure(0, weight=1)

        super().__init__(self._fws_managed_container_obj, undo=undo, wrap=wrap, **text_kwargs)

        self._is_destroying: bool = False
        """bool - 破棄処理中フラグ（再入・無限再帰防止用）"""
        self.min_width: int = min_width
        """int - リサイズ時の最小幅（ピクセル）"""
        self.min_height: int = min_height
        """int - リサイズ時の最小高さ（ピクセル）"""
        self._drag_start_x: int = 0
        """int - ドラッグ開始時のスクリーンX座標"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._start_width: int = width
        """int - ドラッグ開始時のコンテナ幅"""
        self._start_height: int = height
        """int - ドラッグ開始時のコンテナ高さ"""
        self.scb_vertical: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_horizontal: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        self.lbl_grip: ttk.Label
        """ttk.Label - 右下リサイズグリップ"""

        super().grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_vertical, self.scb_horizontal = fws_gui_internal_scroll.attach_scrollbars(
            self._fws_managed_container_obj,
            self,
        )

        self.lbl_grip = ttk.Label(
            self._fws_managed_container_obj,
            text="◢",
            cursor="size_nw_se",
            anchor=tk.SE,
        )
        self.lbl_grip.grid(row=1, column=1, sticky=tk.NSEW)

        self._bind_events()
        # 呼び出し元の pack/grid/place 操作を外枠コンテナへ転送し、単一Textのように扱わせる
        fws_gui_internal_geometry.bind_container_geometry(self, self._fws_managed_container_obj)
        fws_gui_util_style.apply_widget_theme(self)

    def _bind_events(self) -> None:
        """
        Summary:
            リサイズグリップのマウスドラッグイベントをバインドします。
        Description:
            左クリック押下およびドラッグ移動イベントをグリップラベルへ登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_grip.bind("<ButtonPress-1>", self._on_grip_press)
        self.lbl_grip.bind("<B1-Motion>", self._on_grip_drag)
    #endregion

    #region Public Methods
    def destroy(self) -> None:
        """
        Summary:
            ウィジェット本体と外枠コンテナを安全に破棄します。
        Description:
            再入防止フラグにより無限再帰を回避しつつ、自身の Text ウィジェットと
            外枠コンテナフレームを順次破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_resizable_scrolled_obj.destroy()
            # -> None (Text本体と外枠コンテナを安全に破棄)
        """
        # Text本体と外枠コンテナの相互destroy呼び出しによる無限再帰を防ぐ再入防止ガード
        if self._is_destroying:
            return
        self._is_destroying = True
        super().destroy()
        # 外枠側から先に破棄進行中の場合は二重破棄しない
        if (
            not self._fws_managed_container_obj.is_destroying
            and self._fws_managed_container_obj.winfo_exists()
        ):
            self._fws_managed_container_obj.destroy()
    #endregion

    #region Private Methods
    def _on_grip_press(self, event: tk.Event) -> None:
        """
        Summary:
            リサイズグリップ押下時に初期座標および現在サイズを記録します。
        Description:
            ドラッグ開始時のカーソル座標と外枠コンテナの現在幅・高さを保持します。
        Args:
            event: tk.Event - マウスボタン押下イベント。
        Returns:
            None - 戻り値なし。
        """
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root
        self._start_width = self._fws_managed_container_obj.winfo_width()
        self._start_height = self._fws_managed_container_obj.winfo_height()

    def _on_grip_drag(self, event: tk.Event) -> None:
        """
        Summary:
            リサイズグリップのドラッグ量に応じて外枠コンテナのサイズを更新します。
        Description:
            最小幅・最小高さを下回らない範囲で外枠コンテナの幅と高さを更新します。
        Args:
            event: tk.Event - マウスドラッグイベント。
        Returns:
            None - 戻り値なし。
        """
        delta_x: int = event.x_root - self._drag_start_x
        delta_y: int = event.y_root - self._drag_start_y

        # ドラッグ縮小時に最小幅・最小高さを下回って操作不能になるのを防ぐ
        new_width: int = max(self.min_width, self._start_width + delta_x)
        new_height: int = max(self.min_height, self._start_height + delta_y)

        self._fws_managed_container_obj.configure(width=new_width, height=new_height)
    #endregion
#endregion
