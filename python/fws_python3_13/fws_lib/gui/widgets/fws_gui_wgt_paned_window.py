"""
Summary:
    初期サッシュ位置復元・現在位置取得対応 PanedWindow コンポーネントモジュール。
Description:
    ttk.PanedWindow を継承し、比率（0.0 < pos < 1.0 の float）またはピクセル値による
    初期サッシュ位置の適用（未描画時は初回 <Configure> 時に 1 回のみ反映・手動ドラッグ後の上書き防止）、
    不正値時のスキップ（現在値・初期値維持）、および現在サッシュ位置取得機能を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import math
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion


#region classes
class FwsPanedWindow(ttk.PanedWindow):
    """
    Summary:
        初期サッシュ位置設定・取得機能を備えた PanedWindow クラス。
    Description:
        ttk.PanedWindow を継承し、ペイン追加前後のどちらでも呼び出せる
        set_sash_positions() と現在位置を返す get_sash_positions() を提供します。
        ttk ウィジェットのみで構成され独自配色を持たないため、テーマ再適用フックは不要です。
    Example:
        fws_paned_window_obj = FwsPanedWindow(parent, orient=tk.HORIZONTAL)
        fws_paned_window_obj.set_sash_positions((0.35,))
        # -> <FwsPanedWindow object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            PanedWindow を生成し、サッシュ位置管理用の状態とイベントを初期化します。
        Description:
            未適用の目標サッシュ位置と適用済みフラグを初期化し、
            手動ドラッグ検知および初回サイズ確定時適用のイベントを登録します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.PanedWindow へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_paned_window_obj = FwsPanedWindow(parent, orient=tk.HORIZONTAL)
            # -> <FwsPanedWindow object>
        """
        super().__init__(parent, **kwargs)
        self._target_sash_positions: tuple[int | float, ...] = ()
        """tuple[int | float, ...] - 初回描画時または即時適用の目標サッシュ位置列"""
        self._is_sash_applied: bool = False
        """bool - 目標サッシュ位置を適用済みまたはユーザーが手動ドラッグ済みかどうか"""

        self._bind_events()

    def _bind_events(self) -> None:
        """
        Summary:
            手動ドラッグ検知およびサイズ確定時の初期サッシュ適用イベントを登録します。
        Description:
            <B1-Motion> で手動調整済みフラグを立て、<Configure> で未適用時の初期配置を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.bind("<B1-Motion>", self._on_sash_drag, add="+")
        self.bind("<Configure>", self._on_configure, add="+")
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_sash_positions(
        self,
        sash_positions: Any,
    ) -> None:
        """
        Summary:
            サッシュ位置（比率またはピクセル）を設定し、描画済みなら即時・未描画なら初回描画時に適用します。
        Description:
            sash_positions を検証・正規化し、有効値の場合のみ適用します。
            None・空・不正値の場合は何もしません（現在位置・初期位置を維持）。
        Args:
            sash_positions: Any - 適用候補のサッシュ位置列（正の有限数値からなる list / tuple）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_paned_window_obj.set_sash_positions((0.28,))
            # -> None（有効値を適用予約・即時反映）
        """
        resolved: tuple[int | float, ...] = _normalize_sash_positions(sash_positions)
        if not resolved:
            return

        self._target_sash_positions = resolved
        self._is_sash_applied = False
        self._apply_sash_positions()

    def get_sash_positions(self) -> list[int]:
        """
        Summary:
            全サッシュの現在位置（ピクセル）リストを取得します。
        Description:
            ウィジェットが生存している場合に全サッシュの sashpos() を取得して返却します。
            破棄済みまたは tk.TclError 発生時は空リストを返却します。
        Args:
            なし
        Returns:
            list[int] - 各サッシュのピクセル位置リスト。取得不可時は空リスト。
        Example:
            positions = fws_paned_window_obj.get_sash_positions()
            # -> [260]
        """
        try:
            if not self.winfo_exists():
                return []
            return [int(self.sashpos(idx)) for idx in range(len(self.panes()) - 1)]
        except tk.TclError:
            return []
    #endregion
    #endregion

    #region Private Methods
    def _on_sash_drag(self, _event: Any = None) -> None:
        """
        Summary:
            ユーザーの手動ドラッグ開始時に初期位置の上書きを停止します。
        Description:
            適用済みフラグを True に設定し、以後の <Configure> で初期位置へ戻らないよう保護します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._is_sash_applied = True

    def _on_configure(self, _event: Any = None) -> None:
        """
        Summary:
            初回サイズ確定時に未適用の目標サッシュ位置を反映します。
        Description:
            未適用かつ目標位置が設定されている場合のみ _apply_sash_positions() を呼び出します。
        Args:
            _event: Any - Tkinter Configure イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_sash_applied and self._target_sash_positions:
            self._apply_sash_positions()

    def _apply_sash_positions(self) -> None:
        """
        Summary:
            目標サッシュ位置列を現在のウィジェットサイズに基づいて sashpos() へ反映します。
        Description:
            (0.0, 1.0) の float は全体サイズ比率、それ以外はピクセル値としてクランプ適用し、
            反映後に適用済みフラグを True へ更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # Tcl_Obj 返却に備えて文字列化してから方向を判定する
        orient: str = str(self.cget("orient"))
        total_size: int = (
            self.winfo_width() if orient == "horizontal" else self.winfo_height()
        )
        pane_count: int = len(self.panes())
        if pane_count < 2 or total_size <= 1:
            return

        for idx in range(min(len(self._target_sash_positions), pane_count - 1)):
            pos: int | float = self._target_sash_positions[idx]
            if isinstance(pos, float) and 0.0 < pos < 1.0:
                target_px: int = int(total_size * pos)
            else:
                target_px = min(total_size, int(pos))
            try:
                self.sashpos(idx, target_px)
            except tk.TclError:
                continue
        self._is_sash_applied = True
    #endregion
#endregion


#region Private Functions
def _normalize_sash_positions(raw_positions: Any) -> tuple[int | float, ...]:
    """
    Summary:
        任意の入力値を有効な正数有限サッシュ位置タプルへ正規化します。
    Description:
        非空の list / tuple かつ全要素が bool 以外の int / float で有限正数（> 0）の場合のみ
        タプル化して返却し、それ以外は空タプルを返却します。
    Args:
        raw_positions: Any - 検証対象のサッシュ位置データ。
    Returns:
        tuple[int | float, ...] - 有効なサッシュ位置タプル。無効時は空タプル。
    """
    if not isinstance(raw_positions, (list, tuple)) or not raw_positions:
        return ()
    if not all(
        isinstance(pos, (int, float))
        and not isinstance(pos, bool)
        and math.isfinite(pos)
        and pos > 0
        for pos in raw_positions
    ):
        return ()
    return tuple(raw_positions)
#endregion
