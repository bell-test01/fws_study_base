"""
Summary:
    Tkinterのウィンドウ操作に関するユーティリティモジュール。
Description:
    ウィンドウの最前面表示、透過度設定、中央配置など、
    Tkinterのウィンドウ(TkまたはToplevel)に対する共通操作を提供します。
Attachment:
    なし
Version:
    5.6.0.0
"""

#region imports
import functools
import tkinter as tk
from typing import Any
#endregion


#region Public Functions
def set_window_topmost(window: tk.Tk | tk.Toplevel, is_topmost: bool) -> None:
    """
    Summary:
        ウィンドウの最前面表示設定を切り替えます。
    Description:
        指定されたウィンドウの最前面表示(topmost)属性を、is_topmostの値に応じて設定します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
        is_topmost: bool - Trueの場合は最前面に固定し、Falseの場合は解除します。
    Returns:
        None - 戻り値なし。
    Example:
        set_window_topmost(root, True)
        # -> None（ウィンドウを最前面表示に固定）
    """
    window.attributes("-topmost", is_topmost)


def set_window_alpha(window: tk.Tk | tk.Toplevel, alpha: float) -> None:
    """
    Summary:
        ウィンドウの透過度を設定します。
    Description:
        指定されたウィンドウの透過度(alpha)属性を設定します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
        alpha: float - 透過度 (0.0: 完全に透明 ～ 1.0: 完全に不透明)。
    Returns:
        None - 戻り値なし。
    Example:
        set_window_alpha(root, 0.9)
        # -> None（ウィンドウの透過度を 0.9 に設定）
    """
    window.attributes("-alpha", alpha)


def center_window(window: tk.Tk | tk.Toplevel, width: int, height: int) -> None:
    """
    Summary:
        ウィンドウを画面の中央に配置します。
    Description:
        指定された幅と高さで、ウィンドウをディスプレイの水平・垂直方向の中央に配置します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
        width: int - ウィンドウの幅 (ピクセル)。
        height: int - ウィンドウの高さ (ピクセル)。
    Returns:
        None - 戻り値なし。
    Example:
        center_window(root, 800, 600)
        # -> None（幅 800 x 高さ 600 で画面中央に配置）
    """
    # 画面の幅と高さを取得
    screen_width: int = window.winfo_screenwidth()
    screen_height: int = window.winfo_screenheight()

    # 高DPIスケーリングや小型画面で負座標による不正ジオメトリ（+-）やタイトルバー見切れを防ぐため0以上へ補正する
    x: int = max(0, (screen_width - width) // 2)
    y: int = max(0, (screen_height - height) // 2)

    # ジオメトリを設定
    window.geometry(f"{width}x{height}+{x}+{y}")


def maximize_window(window: tk.Tk | tk.Toplevel) -> None:
    """
    Summary:
        ウィンドウを最大化します。
    Description:
        ウィンドウをディスプレイの最大サイズに設定します（ズーム）。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
    Returns:
        None - 戻り値なし。
    Example:
        maximize_window(root)
        # -> None（ウィンドウを最大化）
    """
    window.state("zoomed")


def bring_to_front(window: tk.Tk | tk.Toplevel) -> None:
    """
    Summary:
        ウィンドウを最前面にアクティブ化します。
    Description:
        他のウィンドウの後ろに隠れているウィンドウを前に出し、フォーカスを当てます。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
    Returns:
        None - 戻り値なし。
    Example:
        bring_to_front(root)
        # -> None（ウィンドウを最前面へ移動しフォーカスを付与）
    """
    window.lift()
    window.focus_force()


def set_min_size(window: tk.Tk | tk.Toplevel, width: int, height: int) -> None:
    """
    Summary:
        ウィンドウの最小サイズを設定します。
    Description:
        ウィンドウがこれ以上小さくならないように最小の幅と高さを制限します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
        width: int - 最小の幅 (ピクセル)。
        height: int - 最小の高さ (ピクセル)。
    Returns:
        None - 戻り値なし。
    Example:
        set_min_size(root, 640, 480)
        # -> None（最小サイズを幅 640 x 高さ 480 に制限）
    """
    window.minsize(width, height)


def toggle_fullscreen(window: tk.Tk | tk.Toplevel, is_fullscreen: bool) -> None:
    """
    Summary:
        ウィンドウのフルスクリーン表示を切り替えます。
    Description:
        is_fullscreen が True の場合はフルスクリーン化し、False の場合は解除します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
        is_fullscreen: bool - フルスクリーンにする場合は True。
    Returns:
        None - 戻り値なし。
    Example:
        toggle_fullscreen(root, True)
        # -> None（フルスクリーン表示を有効化）
    """
    window.attributes("-fullscreen", is_fullscreen)


def bind_escape_to_close(window: tk.Tk | tk.Toplevel) -> None:
    """
    Summary:
        Escapeキーでウィンドウを閉じるイベントをバインドします。
    Description:
        ウィンドウ上でEscapeキーが押下された際に、ウィンドウを破棄(destroy)するように設定します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
    Returns:
        None - 戻り値なし。
    Example:
        bind_escape_to_close(sub_window)
        # -> None（Escape キー押下でウィンドウを破棄するよう設定）
    """
    window.bind("<Escape>", functools.partial(_on_escape_close, window))


def setup_child_window(
    window: tk.Toplevel,
    parent: tk.Misc,
    geometry_str: str,
    default_width: int,
    default_height: int,
) -> None:
    """
    Summary:
        子ウィンドウ（ダイアログ）の最前面・透過度継承および親画面中央配置を行います。
    Description:
        親ウィンドウまたは親配下のウィジェットから親トップレベルウィンドウを解決し、
        親ウィンドウが最前面固定（-topmost）である場合は最前面属性を、
        さらに親ウィンドウの透過度（-alpha）を子ウィンドウへ継承します。
        また、geometry_str（"WxH"）を解析（不正値または失敗時は default_width, default_height）して
        親ウィンドウの中央座標へジオメトリを設定します。
    Args:
        window: tk.Toplevel - 配置対象の子ウィンドウ。
        parent: tk.Misc - 親ウィンドウまたは親配下のウィジェット。
        geometry_str: str - 保存済みジオメトリ文字列（"WxH" 形式）。
        default_width: int - パース失敗時のデフォルト幅。
        default_height: int - パース失敗時のデフォルト高さ。
    Returns:
        None - 戻り値なし。
    Example:
        setup_child_window(sub_window, root, "600x400", 500, 350)
        # -> None（最前面・透過度属性を継承し、600x400 で親ウィンドウ中央に配置）
    """
    # Frame 等の子ウィジェットが渡された場合でも親ウィンドウの属性・外枠座標を正しく扱うためトップレベルへ解決する
    top_parent: tk.Misc = parent.winfo_toplevel()

    # 親画面が最前面固定の場合、子画面が親の背面に隠れて操作不能になるのを防ぐため -topmost を継承
    if bool(top_parent.attributes("-topmost")):
        window.attributes("-topmost", True)
    # 親画面の透過度設定を子画面へも継承して表示の一貫性を保つ
    window.attributes("-alpha", float(top_parent.attributes("-alpha")))

    w: int = default_width
    h: int = default_height
    # 保存済みジオメトリのパース失敗や 0 以下の不正値による極小/異常ウィンドウ生成を防ぐため正数のみ採用する
    try:
        parsed_w, parsed_h = map(int, geometry_str.split("x"))
        if parsed_w > 0 and parsed_h > 0:
            w = parsed_w
            h = parsed_h
    except ValueError:
        pass

    # 親ウィンドウの最新座標・実サイズを確定させ、タイトルバー等が画面外（負座標）へ見切れないよう 0 以上へ補正して中央配置する
    top_parent.update_idletasks()
    x: int = max(0, top_parent.winfo_x() + (top_parent.winfo_width() - w) // 2)
    y: int = max(0, top_parent.winfo_y() + (top_parent.winfo_height() - h) // 2)
    window.geometry(f"{w}x{h}+{x}+{y}")


def get_normal_window_size(window: tk.Tk | tk.Toplevel) -> tuple[int, int] | None:
    """
    Summary:
        通常状態（normal）のウィンドウサイズ（幅, 高さ）を取得します。
    Description:
        ウィンドウが生存しており、かつ表示状態が "normal"（最大化・最小化・非表示以外）で
        幅・高さがともに 2 ピクセル以上の場合に (width, height) のタプルを返却します。
        破棄済み・TclError 発生時・非 normal 状態・未描画（1x1以下）の場合は None を返却します。
    Args:
        window: tk.Tk | tk.Toplevel - 対象のウィンドウオブジェクト。
    Returns:
        tuple[int, int] | None - 通常状態の (幅, 高さ) タプル。取得不可時は None。
    Example:
        size = get_normal_window_size(root)
        # -> (1280, 820)
    """
    try:
        if not window.winfo_exists():
            return None
        if window.state() != "normal":
            return None
        width: int = window.winfo_width()
        height: int = window.winfo_height()
    except tk.TclError:
        return None
    if width <= 1 or height <= 1:
        return None
    return (width, height)
#endregion


#region Private Functions
def _on_escape_close(
    window: tk.Tk | tk.Toplevel,
    _event: Any = None,
) -> None:
    """
    Summary:
        Escapeキー押下時にウィンドウを破棄します。
    Description:
        bind_escape_to_close から functools.partial 経由で呼び出され、対象ウィンドウを閉じます。
    Args:
        window: tk.Tk | tk.Toplevel - 破棄対象のウィンドウオブジェクト。
        _event: Any - Tkinter のイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    window.destroy()
#endregion


