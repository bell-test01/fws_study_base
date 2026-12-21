"""
Summary:
    スクロール可能フレームコンポーネントモジュール。
Description:
    内部に Canvas と縦スクロールバーを内包し、子要素のサイズ変化に応じて
    スクロール領域を自動追従するスクロール可能フレームを提供します。
Attachment:
    なし
Version:
    2.5.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.gui.utils import fws_gui_util_style, fws_gui_util_widget
#endregion

#region classes
class FwsFrameScrolled(ttk.Frame):
    """
    Summary:
        スクロール可能フレームクラス。
    Description:
        ttk.Frame を継承し、Canvas と垂直スクロールバーを grid 配置して、
        コンテンツフレームの動的サイズ変更や親幅レスポンシブ追従、マウスホイール連動スクロールを自律制御します。
    Example:
        fws_frame_scrolled_obj = FwsFrameScrolled(parent_frame)
        fws_frame_scrolled_obj.scroll_to_top()
        fws_frame_scrolled_obj.yview()
        # -> (0.0, 1.0)
    """

    RESIZE_DEBOUNCE_MS: int = 40
    """int - 2回目以降のCanvas幅変更追従デバウンス時間（ミリ秒）"""

    #region Constructor
    def __init__(self, parent: Any, **kwargs: Any) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            Canvasおよび垂直スクロールバーを初期化し、内部コンテンツフレームの生成とリサイズイベントのバインドを行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_scrolled_obj = FwsFrameScrolled(parent_frame)
            # -> <FwsFrameScrolled object>
        """
        super().__init__(parent, **kwargs)
        self.content_frame: ttk.Frame
        """ttk.Frame - 外部ウィジェット配置用コンテンツフレーム"""
        self._cvs_scroll: tk.Canvas
        """tk.Canvas - 内部スクロールキャンバス"""
        self._scb_v: ttk.Scrollbar
        """ttk.Scrollbar - 垂直スクロールバー"""
        self._cvs_window_id: int
        """int - キャンバス内に作成したコンテンツフレームのウィンドウID"""
        self._last_canvas_width: int = -1
        """int - 直近で適用したキャンバスウィンドウ幅"""
        self._pending_canvas_width: int = -1
        """int - after / after_idle で適用待ちのキャンバス幅"""
        self._canvas_resize_after_id: str | None = None
        """str | None - Canvas幅変更の遅延反映用 after / after_idle ジョブID"""
        self._scrollregion_after_id: str | None = None
        """str | None - スクロール領域同期の遅延反映用 after_idle ジョブID"""

        self._init_layout()
        self._bind_events()

    def _init_layout(self) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            grid の伸縮設定を行い、Canvas、垂直スクロールバー、およびコンテンツフレームを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self._scb_v = ttk.Scrollbar(self, orient=tk.VERTICAL)
        self._cvs_scroll = tk.Canvas(
            self,
            highlightthickness=0,
            yscrollcommand=self._scb_v.set,
        )
        self._scb_v.configure(command=self._cvs_scroll.yview)

        self._cvs_scroll.grid(row=0, column=0, sticky="nsew")
        self._scb_v.grid(row=0, column=1, sticky="ns")

        self.content_frame = ttk.Frame(self._cvs_scroll)
        self._cvs_window_id = self._cvs_scroll.create_window(
            (0, 0),
            window=self.content_frame,
            anchor=tk.NW,
        )
        fws_gui_util_style.apply_widget_theme(self._cvs_scroll)

    def _bind_events(self) -> None:
        """
        Summary:
            イベントバインドを行います。
        Description:
            コンテンツフレームの <Configure>・<Unmap> イベント、Canvasの <Configure> イベント、
            破棄時の後始末用 <Destroy> イベント、ならびにマウスホイールスクロールチェーンを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.content_frame.bind("<Configure>", self._on_content_configure)
        # アコーディオン折りたたみ等で子要素が非表示化された際もスクロール領域を再同期する
        self.content_frame.bind("<Unmap>", self._on_content_configure)
        self._cvs_scroll.bind("<Configure>", self._on_canvas_configure)
        self.bind("<Destroy>", self._on_destroy, add="+")
        # 子ウィジェット上のマウスホイール操作を親スクロール領域へバブリング連動させる
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)
    #endregion

    #region Public Methods
    def yview(self, *args: Any) -> Any:
        """
        Summary:
            垂直スクロールバー設定または位置取得を行います。
        Description:
            内部の Canvas.yview メソッドに処理を委譲します。
        Args:
            *args: Any - 可変長引数。
        Returns:
            Any - スクロール位置情報またはNone。
        Example:
            pos = fws_frame_scrolled_obj.yview()
            # -> (0.0, 1.0)
        """
        return self._cvs_scroll.yview(*args)

    def yview_moveto(self, fraction: float) -> None:
        """
        Summary:
            キャンバスの垂直スクロール位置を移動します。
        Description:
            内部の Canvas.yview_moveto メソッドに処理を委譲します。
        Args:
            fraction: float - 移動先位置（0.0〜1.0）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_scrolled_obj.yview_moveto(0.5)
            # -> None (垂直スクロール位置を中央付近へ移動)
        """
        self._cvs_scroll.yview_moveto(fraction)

    def scroll_to_top(self) -> None:
        """
        Summary:
            垂直スクロール位置を先頭へ移動します。
        Description:
            内部の Canvas.yview_moveto(0.0) を呼び出し、表示位置を最上部へ移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_scrolled_obj.scroll_to_top()
            # -> None (垂直スクロール位置を先頭 0.0 へ移動)
        """
        self._cvs_scroll.yview_moveto(0.0)

    def scroll_to_bottom(self) -> None:
        """
        Summary:
            垂直スクロール位置を末尾へ移動します。
        Description:
            内部の Canvas.yview_moveto(1.0) を呼び出し、表示位置を最下部へ移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_scrolled_obj.scroll_to_bottom()
            # -> None (垂直スクロール位置を末尾 1.0 へ移動)
        """
        self._cvs_scroll.yview_moveto(1.0)

    def bind_background_click(self, callback: Callable[[Any], None]) -> None:
        """
        Summary:
            空白領域クリック時のイベントコールバックを登録します。
        Description:
            内部の Canvas（_cvs_scroll）およびコンテンツフレーム（content_frame）に対して
            <ButtonPress-1> イベントを add="+" でバインドします。
        Args:
            callback: Callable[[Any], None] - クリック時に呼び出すコールバック関数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_frame_scrolled_obj.bind_background_click(lambda event: print(event.x, event.y))
            # -> None (空白領域クリック時のイベントハンドラを登録)
        """
        self._cvs_scroll.bind("<ButtonPress-1>", callback, add="+")
        self.content_frame.bind("<ButtonPress-1>", callback, add="+")
    #endregion

    #region Private Methods
    def _on_content_configure(self, event: Any) -> None:
        """
        Summary:
            コンテンツフレームのリサイズおよび状態変化イベント処理を行います。
        Description:
            子ウィジェット追加・折りたたみ等によるコンテンツサイズや表示状態の変化に応じて、
            after_idle 経由でのスクロール領域（scrollregion）および表示位置の同期を予約します。
        Args:
            event: Any - イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._schedule_scrollregion_sync()

    def _on_canvas_configure(self, event: Any) -> None:
        """
        Summary:
            Canvasのリサイズイベント処理を行います。
        Description:
            Canvasの横幅変更を即時に itemconfig へ反映せず、初回（_last_canvas_width < 0）は after_idle で、
            2回目以降の連続変更時は既存予約をキャンセルした上で RESIZE_DEBOUNCE_MS ミリ秒のデバウンス後に反映します。
            前回適用幅と同じ値へ戻った場合など不要時は進行中の幅変更予約をキャンセルし、
            スクロール領域位置補正を予約します。
        Args:
            event: Any - イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        new_width: int = int(event.width)
        # 未レイアウト時のダミー幅(1px以下)を除外し、初回はafter_idle、2回目以降はデバウンスで負荷を抑える
        if new_width > 1 and new_width != self._last_canvas_width:
            self._pending_canvas_width = new_width
            if self._last_canvas_width < 0:
                if self._canvas_resize_after_id is None:
                    self._canvas_resize_after_id = self.after_idle(self._flush_canvas_resize)
            else:
                self._cancel_canvas_resize_job()
                self._canvas_resize_after_id = self.after(
                    self.RESIZE_DEBOUNCE_MS,
                    self._flush_canvas_resize,
                )
        else:
            # デバウンス待機中に元の幅へ戻った場合は不要な幅更新予約を取り消す
            if self._canvas_resize_after_id is not None:
                self._pending_canvas_width = new_width
                self._cancel_canvas_resize_job()
            self._schedule_scrollregion_sync()

    def _flush_canvas_resize(self) -> None:
        """
        Summary:
            予約されたCanvas横幅変更をコンテンツフレームへ遅延適用します。
        Description:
            自身の生存確認後、保持中の保留幅が有効かつ前回適用値と異なる場合のみ
            itemconfig(width=...) でコンテンツフレーム幅を更新し、スクロール領域同期を予約します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._canvas_resize_after_id = None
        try:
            if not self.winfo_exists() or not self._cvs_scroll.winfo_exists():
                return
        except tk.TclError:
            return
        target_width: int = self._pending_canvas_width
        if target_width > 1 and target_width != self._last_canvas_width:
            self._last_canvas_width = target_width
            # 内部コンテンツフレームの幅をCanvas表示幅に同期させ、横方向いっぱいへ追従させる
            self._cvs_scroll.itemconfig(
                self._cvs_window_id,
                width=target_width,
            )
        self._schedule_scrollregion_sync()

    def _schedule_scrollregion_sync(self) -> None:
        """
        Summary:
            Canvasのスクロール領域同期を after_idle で1フレーム1回へ集約予約します。
        Description:
            既に同期ジョブが予約されていない場合のみ _flush_scrollregion_sync() を登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 同一イベントループ内の複数Configure発火を1回のafter_idle同期へ集約する
        if self._scrollregion_after_id is None:
            self._scrollregion_after_id = self.after_idle(self._flush_scrollregion_sync)

    def _flush_scrollregion_sync(self) -> None:
        """
        Summary:
            予約されたCanvasのスクロール領域同期を実行します。
        Description:
            自身および内部Canvasの生存確認後、_sync_scrollregion() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._scrollregion_after_id = None
        try:
            if not self.winfo_exists() or not self._cvs_scroll.winfo_exists():
                return
        except tk.TclError:
            return
        self._sync_scrollregion()

    def _on_destroy(self, event: Any = None) -> None:
        """
        Summary:
            ウィジェット破棄時の保留ジョブ後始末を行います。
        Description:
            自身の破棄イベント時に _cancel_pending_jobs() を呼び出して未実行の after / after_idle ジョブを破棄します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        # 子ウィジェット由来のDestroyバブリングを無視し、自身の破棄時のみ予約ジョブを解除する
        if event is not None and event.widget is not self:
            return
        self._cancel_pending_jobs()

    def _cancel_canvas_resize_job(self) -> None:
        """
        Summary:
            予約済みのCanvas幅変更ジョブをキャンセルします。
        Description:
            _canvas_resize_after_id が存在する場合は after_cancel() で安全に解除して None へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._canvas_resize_after_id is not None:
            try:
                self.after_cancel(self._canvas_resize_after_id)
            except tk.TclError:
                pass
            self._canvas_resize_after_id = None

    def _cancel_pending_jobs(self) -> None:
        """
        Summary:
            予約済みのリサイズおよびスクロール領域同期ジョブをキャンセルします。
        Description:
            _cancel_canvas_resize_job() および _scrollregion_after_id の after_cancel() を呼び出して
            未実行ジョブを安全に解除し None へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cancel_canvas_resize_job()
        if self._scrollregion_after_id is not None:
            try:
                self.after_cancel(self._scrollregion_after_id)
            except tk.TclError:
                pass
            self._scrollregion_after_id = None

    def _sync_scrollregion(self) -> None:
        """
        Summary:
            Canvasのスクロール領域と表示位置を同期します。
        Description:
            Canvas全体の境界ボックス（bbox）と現在の scrollregion を比較し、
            差分がある場合のみ scrollregion を更新します。
            また、コンテンツ高さがCanvas高さ以下に収まっている状態で表示位置が先頭からずれている場合は先頭へ補正します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        bbox: tuple[int, int, int, int] | None = self._cvs_scroll.bbox("all")
        if bbox is None:
            return
        target_scrollregion: str = f"{bbox[0]} {bbox[1]} {bbox[2]} {bbox[3]}"
        # 値変化時のみscrollregionを更新して不要な再描画ループを防ぐ
        if str(self._cvs_scroll.cget("scrollregion")) != target_scrollregion:
            self._cvs_scroll.configure(scrollregion=bbox)
        canvas_h: int = self._cvs_scroll.winfo_height()
        # コンテンツがCanvas高さ以下に収まった際は過去のスクロール残りを解消して先頭へ戻す
        if canvas_h > 1 and (bbox[3] - bbox[1]) <= canvas_h and self._cvs_scroll.canvasy(0) != 0.0:
            self._cvs_scroll.yview_moveto(0.0)
    #endregion
#endregion
