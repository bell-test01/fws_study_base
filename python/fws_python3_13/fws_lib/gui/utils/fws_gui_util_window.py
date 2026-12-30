"""
Summary:
    Tkinterのウィンドウ操作に関するユーティリティモジュール。
Description:
    ウィンドウの最前面表示、透過度設定、中央配置、サイズ適用ヘルパーなど、
    Tkinterのウィンドウ(TkまたはToplevel)に対する共通操作を提供します。
Attachment:
    なし
Version:
    1.0.0.0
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


def restore_geometry(window: tk.Tk | tk.Toplevel, geometry_str: str) -> None:
    """
    Summary:
        ウィンドウのサイズ（幅x高さ）を適用して復元します。
    Description:
        渡されたジオメトリ文字列から位置情報を除去してサイズ部分のみをウィンドウへ適用します。
    Args:
        window: tk.Tk | tk.Toplevel - サイズ復元対象の Tkinter ウィンドウ。
        geometry_str: str - 保存済みのジオメトリ文字列。
    Returns:
        None - 戻り値なし。
    Example:
        restore_geometry(root, "800x600+100+100")
        # -> None（サイズ "800x600" のみをウィンドウに適用）
    """
    if geometry_str:
        size_only: str = geometry_str.split("+")[0]
        window.geometry(size_only)


def inherit_parent_window_attributes(window: tk.Toplevel, parent: tk.Misc) -> tk.Misc:
    """
    Summary:
        親トップレベルウィンドウの最前面・透過度属性を子ウィンドウへ継承します。
    Description:
        parent が子ウィジェットであっても winfo_toplevel() で親トップレベルウィンドウを解決し、
        最前面固定（-topmost が True の場合）と透過度（-alpha）を子ウィンドウへ継承します。
        属性取得・設定時の tk.TclError は環境差異として抑止します。
    Args:
        window: tk.Toplevel - 属性を適用する対象の子ウィンドウ。
        parent: tk.Misc - 親ウィンドウまたは親配下のウィジェット。
    Returns:
        tk.Misc - 解決された親トップレベルウィンドウ。
    Example:
        top_parent = inherit_parent_window_attributes(sub_window, parent_frame)
        # -> <tkinter.Tk object>（-topmost / -alpha を子ウィンドウへ継承）
    """
    # Frame 等の子ウィジェットが渡された場合でも親ウィンドウの属性を正しく扱うためトップレベルへ解決する
    top_parent: tk.Misc = parent.winfo_toplevel()
    # 親画面が最前面固定の場合、子画面が親の背面に隠れて操作不能になるのを防ぐため -topmost を継承
    try:
        if bool(top_parent.attributes("-topmost")):
            window.attributes("-topmost", True)
        # 親画面の透過度設定を子画面へも継承して表示の一貫性を保つ
        window.attributes("-alpha", float(top_parent.attributes("-alpha")))
    except tk.TclError:
        pass
    return top_parent


def center_window_on_parent(
    window: tk.Toplevel,
    parent: tk.Misc,
    width: int | None = None,
    height: int | None = None,
) -> None:
    """
    Summary:
        子ウィンドウを親トップレベルウィンドウの中央へ配置します。
    Description:
        parent から解決した親トップレベルウィンドウの最新実座標・実サイズを基準に、
        子ウィンドウが中央へ来る座標（画面外見切れ防止のため 0 以上へクランプ）を算出して配置します。
        width または height のいずれかが未指定の場合は、未マップ（withdraw中・生成直後）や 1x1 未確定時は
        必要サイズ（winfo_reqwidth / winfo_reqheight）、表示済みウィンドウは実測サイズを使用して位置のみを設定します。
    Args:
        window: tk.Toplevel - 配置対象の子ウィンドウ。
        parent: tk.Misc - 基準となる親ウィンドウまたは親配下のウィジェット。
        width: int | None - 指定する子ウィンドウ幅。省略時は未マップなら必要幅、表示済みなら実測幅を使用。
        height: int | None - 指定する子ウィンドウ高さ。省略時は未マップなら必要高さ、表示済みなら実測高さを使用。
    Returns:
        None - 戻り値なし。
    Example:
        center_window_on_parent(sub_window, root, width=400, height=300)
        # -> None（400x300 で親ウィンドウ中央に配置）
    """
    top_parent: tk.Misc = parent.winfo_toplevel()
    top_parent.update_idletasks()
    # geometry("+x+y") はウィンドウ外枠左上を指定するため、親も外枠原点（winfo_x/winfo_y）を基準にして装飾オフセットを相殺する
    px: int = top_parent.winfo_x()
    py: int = top_parent.winfo_y()
    pw: int = top_parent.winfo_width()
    ph: int = top_parent.winfo_height()

    if width is None or height is None:
        window.update_idletasks()
        # 未マップ（withdraw中・生成直後）や1x1未確定時は必要サイズ(req)を使い、表示済みリサイズ後ウィンドウのみ実測サイズを維持する
        if window.winfo_ismapped() and window.winfo_width() > 1 and window.winfo_height() > 1:
            w: int = window.winfo_width()
            h: int = window.winfo_height()
        else:
            w = window.winfo_reqwidth()
            h = window.winfo_reqheight()
        # 親ウィンドウが画面端付近にある場合の負座標による画面外見切れを防ぐため 0 以上へクランプする
        x: int = max(0, px + (pw - w) // 2)
        y: int = max(0, py + (ph - h) // 2)
        window.geometry(f"+{x}+{y}")
    else:
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
        window.geometry(f"{width}x{height}+{x}+{y}")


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
        inherit_parent_window_attributes() で親トップレベルの最前面・透過度属性を継承し、
        geometry_str（"WxH"）を解析（不正値または失敗時は default_width, default_height）した上で
        center_window_on_parent() により親ウィンドウ中央座標へジオメトリを設定します。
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
    inherit_parent_window_attributes(window, parent)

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

    center_window_on_parent(window, parent, width=w, height=h)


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


def set_window_size(
    window: tk.Tk | tk.Toplevel,
    width: Any,
    height: Any,
) -> None:
    """
    Summary:
        検証済みのウィンドウサイズ（幅x高さ）をウィンドウへ適用します。
    Description:
        width と height がともに bool 以外かつ整数変換可能で正の数の場合のみ
        geometry("{幅}x{高さ}") を適用し、それ以外（None・不正値・0 以下・bool）の場合は
        何もしません（現在のサイズ・初期サイズを維持）。表示位置（X・Y座標）は変更しません。
    Args:
        window: tk.Tk | tk.Toplevel - サイズ適用対象のウィンドウオブジェクト。
        width: Any - 適用候補のウィンドウ幅。
        height: Any - 適用候補のウィンドウ高さ。
    Returns:
        None - 戻り値なし。
    Example:
        set_window_size(root, 1024, 720)
        # -> None（サイズ "1024x720" をウィンドウへ適用）
    """
    if isinstance(width, bool) or isinstance(height, bool):
        return
    try:
        parsed_width: int = int(width)
        parsed_height: int = int(height)
    except (ValueError, TypeError):
        return
    if parsed_width <= 0 or parsed_height <= 0:
        return
    window.geometry(f"{parsed_width}x{parsed_height}")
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


