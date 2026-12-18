"""
Summary:
    横スクロール・列幅可変・1px格子線・D&D並び替え対応の共通グリッド基盤モジュール。
Description:
    作業対象機器登録（3階層）およびオンサイト報告予備品管理など、
    見出し・左15pxインデント（見出し空時はインデント0）・横スクロール Canvas・
    常時視認可能な水平スクロールバー・下部密着追加ボタン・1px格子線・
    列幅自動伸縮・ヘッダ5pxドラッグ列リサイズ・行追加/削除/1行目クリア（allow_empty対応）・
    「⠿」限定 D&D 並び替え（展開中子行の高さ考慮）・テーマ追従を共通提供する
    FwsViewComponentChatTemplateGridBase / FwsViewComponentChatTemplateGridRowBase、
    ならびに宣言型定義データクラス（FwsChatTemplateFormFieldSpec / FwsChatTemplateTableColumnSpec）と
    汎用フォーム・テーブルグリッド（FormGrid / TableGrid / FormRow / TableRow）を
    トップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Any, Literal
import weakref

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import (
    fws_gui_wgt_hyperlink,
    fws_gui_wgt_resize_grip,
)

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion


# Toplevel 破棄時に自動解放されるテーマ・フォント単位のスタイル設定キャッシュ
_GRID_STYLE_CACHE: weakref.WeakKeyDictionary[
    tk.Misc,
    tuple[tuple[bool, str], tuple[str, str, int, int] | None],
] = weakref.WeakKeyDictionary()
"""weakref.WeakKeyDictionary[tk.Misc, tuple[tuple[bool, str], tuple[str, str, int, int] | None]] - Toplevel単位の共通グリッドスタイルキャッシュ"""


#region dataclasses
@dataclass(frozen=True)
class FwsChatTemplateFormFieldSpec:
    """
    Summary:
        汎用フォームグリッド（FwsViewComponentChatTemplateFormGrid）用フィールド定義データクラス。
    Description:
        項目名・内容（および任意の操作列ボタン）構成フォームグリッドにおける各行の保存キー・見出し・
        ウィジェット種別・複数行テキスト初期行数・チェックボックス文言・初期値・操作ボタン設定を宣言的に定義します。
    """

    key: str
    """str - セクション直下の state_data キー名"""
    label: str
    """str - 項目名列に表示する文字列"""
    widget_type: Literal["entry", "text", "check", "combo", "hyperlink", "custom", "button"]
    """Literal["entry", "text", "check", "combo", "hyperlink", "custom", "button"] - 入力ウィジェット種別"""
    height: int = 3
    """int - widget_type == "text" 時の初期表示行数"""
    check_text: str = ""
    """str - widget_type == "check" 時のチェックボックス表示文言"""
    combo_values: tuple[str, ...] = ()
    """tuple[str, ...] - widget_type == "combo" 時の選択肢候補タプル"""
    combo_readonly: bool = True
    """bool - widget_type == "combo" 時の読み取り専用フラグ"""
    default_value: Any = ""
    """Any - 初期値およびクリア時復帰値"""
    action_label: str = ""
    """str - 操作列ボタン表示文言（空文字時はボタン非配置）"""
    on_action: Callable[[], None] | None = None
    """Callable[[], None] | None - 操作列ボタン押下時コールバック"""
    url: str = ""
    """str - widget_type == "hyperlink" 時の遷移先URLまたはパス"""
    on_link_click: Callable[[str], None] | None = None
    """Callable[[str], None] | None - widget_type == "hyperlink" 時のクリックコールバック"""
    on_custom_build: Callable[[ttk.Frame], None] | None = None
    """Callable[[ttk.Frame], None] | None - widget_type == "custom" 時のコンテナ内UI構築コールバック"""
    button_text: str = ""
    """str - widget_type == "button" 時のボタン表示文言"""
    on_button_click: Callable[[], None] | None = None
    """Callable[[], None] | None - widget_type == "button" 時の押下コールバック"""


@dataclass(frozen=True)
class FwsChatTemplateTableColumnSpec:
    """
    Summary:
        汎用テーブルグリッド（FwsViewComponentChatTemplateTableGrid）用列定義データクラス。
    Description:
        動的明細テーブルグリッドの各列種別（handle / no / text / delete）・データキー・
        ヘッダ見出し・初期幅・最小幅・伸縮比率・ヘッダ中央揃え・複数行テキスト初期行数を宣言的に定義します。
    """

    kind: Literal["handle", "no", "text", "delete"]
    """Literal["handle", "no", "text", "delete"] - 列種別"""
    key: str = ""
    """str - 入出力辞書キー名（kind == "text" 時に指定）"""
    title: str = ""
    """str - ヘッダ表示文字列"""
    initial_width: int = 100
    """int - 初期列幅（ピクセル）"""
    min_width: int = 40
    """int - 最小列幅（ピクセル）"""
    weight: int = 0
    """int - 列伸縮比率（weight）"""
    center_header: bool = False
    """bool - ヘッダ文字を中央揃えにする場合は True"""
    height: int = 3
    """int - kind == "text" 時の初期表示行数"""
#endregion


#region functions
def get_palette() -> dict[str, str]:
    """
    Summary:
        現在のカラーモードに応じたパレット辞書を取得します。
    Description:
        is_dark_mode() に応じて DARK_PALETTE または LIGHT_PALETTE を返却します。
    Args:
        なし
    Returns:
        dict[str, str] - 現在テーマのカラーパレット辞書。
    """
    return (
        fws_gui_util_style.DARK_PALETTE
        if fws_gui_util_style.is_dark_mode()
        else fws_gui_util_style.LIGHT_PALETTE
    )


def get_accent_color() -> str:
    """
    Summary:
        現在テーマのアクセントカラーコードを取得します。
    Description:
        現在パレットの accent_bg カラーコードを返却します。
    Args:
        なし
    Returns:
        str - アクセント背景カラーコード。
    """
    return get_palette()["accent_bg"]


def configure_target_grid_styles(
    widget: tk.Misc,
    link_font: tkfont.Font | None = None,
) -> dict[str, str]:
    """
    Summary:
        共通グリッド用の ttk.Style 一式を現在テーマのパレットで定義・更新します。
    Description:
        widget.winfo_toplevel() をキーとしたキャッシュを参照し、(is_dark, theme_use) の基本シグネチャおよび
        リンクフォントシグネチャに変化がない場合はスタイル再設定をスキップしてパレット辞書のみ返却します。
        link_font が None の呼び出しでは既存のリンクフォントキャッシュを消去せず維持します。
    Args:
        widget: tk.Misc - ttk.Style 取得基準となるウィジェット。
        link_font: tkfont.Font | None - ハイパーリンク用下線フォント（省略時はリンクフォント指定をスキップ）。
    Returns:
        dict[str, str] - 適用されたカラーパレット辞書。
    """
    is_dark: bool = fws_gui_util_style.is_dark_mode()
    palette: dict[str, str] = (
        fws_gui_util_style.DARK_PALETTE
        if is_dark
        else fws_gui_util_style.LIGHT_PALETTE
    )
    style: ttk.Style = ttk.Style(widget)
    root_widget: tk.Misc = widget.winfo_toplevel()
    base_sig: tuple[bool, str] = (is_dark, str(style.theme_use()))

    cached: tuple[tuple[bool, str], tuple[str, str, int, int] | None] | None = (
        _GRID_STYLE_CACHE.get(root_widget)
    )
    cached_base_sig: tuple[bool, str] | None = cached[0] if cached is not None else None
    cached_link_sig: tuple[str, str, int, int] | None = cached[1] if cached is not None else None

    # 基本テーマとリンクフォントの2軸シグネチャで変更有無を判定し、未変更時は再設定をスキップ
    base_changed: bool = cached_base_sig != base_sig
    # link_font=None 呼び出し時は既存のリンクフォントキャッシュを引き継いで破壊を防ぐ
    new_link_sig: tuple[str, str, int, int] | None = cached_link_sig
    link_changed: bool = False
    if link_font is not None:
        actual_info: dict[str, Any] = link_font.actual()
        new_link_sig = (
            str(link_font),
            str(actual_info.get("family", "")),
            int(actual_info.get("size", 0)),
            int(actual_info.get("underline", 0)),
        )
        link_changed = cached_link_sig != new_link_sig

    if not base_changed and not link_changed:
        return palette

    if base_changed:
        style.configure("TargetDeviceGridBorder.TFrame", background=palette["border"])
        style.configure("TargetDeviceGridHeader.TFrame", background=palette["button_bg"])
        style.configure(
            "TargetDeviceGridHeader.TLabel",
            background=palette["button_bg"],
            foreground=palette["fg"],
        )
        style.map(
            "TargetDeviceGridHeader.TLabel",
            background=[
                ("disabled", palette["button_bg"]),
                ("active", palette["button_bg"]),
            ],
            foreground=[("disabled", palette["disabled_fg"])],
        )
        style.configure("TargetDeviceGridCellEven.TFrame", background=palette["stripe_even_bg"])
        style.configure(
            "TargetDeviceGridCellEven.TLabel",
            background=palette["stripe_even_bg"],
            foreground=palette["fg"],
        )
        style.map(
            "TargetDeviceGridCellEven.TLabel",
            background=[
                ("disabled", palette["stripe_even_bg"]),
                ("active", palette["stripe_even_bg"]),
            ],
            foreground=[("disabled", palette["disabled_fg"])],
        )
        style.configure("TargetDeviceGridCellOdd.TFrame", background=palette["stripe_odd_bg"])
        style.configure(
            "TargetDeviceGridCellOdd.TLabel",
            background=palette["stripe_odd_bg"],
            foreground=palette["fg"],
        )
        style.map(
            "TargetDeviceGridCellOdd.TLabel",
            background=[
                ("disabled", palette["stripe_odd_bg"]),
                ("active", palette["stripe_odd_bg"]),
            ],
            foreground=[("disabled", palette["disabled_fg"])],
        )
        for style_prefix, bg_key in (
            ("TargetDeviceGridCellEven", "stripe_even_bg"),
            ("TargetDeviceGridCellOdd", "stripe_odd_bg"),
        ):
            chk_style_name: str = f"{style_prefix}.TCheckbutton"
            style.configure(
                chk_style_name,
                background=palette[bg_key],
                foreground=palette["fg"],
                indicatorbackground=palette["input_bg"],
                indicatorforeground=palette["fg"],
            )
            style.map(
                chk_style_name,
                background=[("disabled", palette[bg_key]), ("active", palette[bg_key])],
                foreground=[("disabled", palette["disabled_fg"])],
                indicatorbackground=[
                    ("disabled", palette["disabled_bg"]),
                    ("selected", palette["accent_bg"]),
                    ("active", palette["hover_bg"]),
                ],
                indicatorforeground=[
                    ("disabled", palette["disabled_fg"]),
                    ("selected", palette["select_fg"]),
                ],
            )

        style.configure("TargetDeviceGridButton.TButton", padding=(4, 0))
        horizontal_layout: Any = style.layout("Horizontal.TScrollbar")
        if horizontal_layout:
            style.layout("TargetDeviceGrid.Horizontal.TScrollbar", horizontal_layout)
        style.configure(
            "TargetDeviceGrid.Horizontal.TScrollbar",
            background=palette["border"],
            troughcolor=palette["root_bg"],
            bordercolor=palette["panel_bg"],
            lightcolor=palette["border"],
            darkcolor=palette["border"],
            relief=tk.FLAT,
            troughrelief=tk.FLAT,
            borderwidth=0,
            gripcount=0,
            arrowsize=10,
        )
        style.map(
            "TargetDeviceGrid.Horizontal.TScrollbar",
            background=[
                ("disabled", palette["border"]),
                ("pressed", palette["accent_bg"]),
                ("active", palette["disabled_fg"]),
            ],
            lightcolor=[
                ("disabled", palette["border"]),
                ("pressed", palette["accent_bg"]),
                ("active", palette["disabled_fg"]),
            ],
            darkcolor=[
                ("disabled", palette["border"]),
                ("pressed", palette["accent_bg"]),
                ("active", palette["disabled_fg"]),
            ],
        )

    if base_changed or link_changed:
        link_even_opts: dict[str, Any] = {
            "background": palette["stripe_even_bg"],
            "foreground": palette["link_fg"],
        }
        link_odd_opts: dict[str, Any] = {
            "background": palette["stripe_odd_bg"],
            "foreground": palette["link_fg"],
        }
        if link_font is not None:
            link_even_opts["font"] = link_font
            link_odd_opts["font"] = link_font
        style.configure("TargetDeviceGridLinkEven.TLabel", **link_even_opts)
        style.configure("TargetDeviceGridLinkOdd.TLabel", **link_odd_opts)

    _GRID_STYLE_CACHE[root_widget] = (base_sig, new_link_sig)
    return palette


def filter_combobox(combobox: ttk.Combobox, candidates: Sequence[str]) -> None:
    """
    Summary:
        指定コンボボックスの選択肢を現在の入力文字列で曖昧検索（部分一致）絞り込みします。
    Description:
        入力文字列の前後の空白を除去して小文字化し、候補シーケンスから大文字小文字を無視した
        部分一致で絞り込んだ結果をコンボボックスの選択肢（values）へ設定します。
    Args:
        combobox: ttk.Combobox - 絞り込み対象のコンボボックス。
        candidates: Sequence[str] - 絞り込み元の全候補文字列シーケンス。
    Returns:
        None - 戻り値なし。
    """
    norm_key: str = str(combobox.get()).strip().lower()
    filtered: list[str] = [item for item in candidates if norm_key in item.lower()]
    combobox.configure(values=filtered)


def refresh_dropdown_values(combobox: ttk.Combobox, candidates: Sequence[str]) -> None:
    """
    Summary:
        指定コンボボックスの選択肢を最新候補または部分一致絞り込み結果で更新します。
    Description:
        入力値が候補と完全一致する場合は最新の全候補を、それ以外は filter_combobox() で
        部分一致絞り込み（空文字時は全件一致）を設定します。
    Args:
        combobox: ttk.Combobox - 更新対象のコンボボックス。
        candidates: Sequence[str] - 最新の全候補文字列シーケンス。
    Returns:
        None - 戻り値なし。
    """
    candidate_list: list[str] = list(candidates)
    current_text: str = str(combobox.get()).strip()
    if current_text in candidate_list:
        combobox.configure(values=candidate_list)
    else:
        filter_combobox(combobox, candidate_list)


def bind_combobox_search(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_selected: Callable[[], None] | None = None,
    on_key_release: Callable[[], None] | None = None,
) -> None:
    """
    Summary:
        コンボボックスへ最新の候補提供プロバイダに基づく曖昧検索・展開更新・選択後イベントを一括設定します。
    Description:
        初期 values の設定、postcommand および <Button-1>（add="+"）によるドロップダウン候補更新、
        <KeyRelease>（add="+"）による部分一致絞り込み＋追加コールバック実行、
        <<ComboboxSelected>>（add="+"）による全候補復元＋選択後コールバック実行を
        functools.partial を用いてバインドします。
    Args:
        combobox: ttk.Combobox - バインド対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補シーケンスを返却するプロバイダ関数。
        on_selected: Callable[[], None] | None - 候補選択完了後に追加実行するコールバック（省略時は None）。
        on_key_release: Callable[[], None] | None - キーリリース絞り込み後に追加実行するコールバック（省略時は None）。
    Returns:
        None - 戻り値なし。
    """
    combobox.configure(
        values=list(candidates_provider()),
        postcommand=partial(_handle_combobox_postcommand, combobox, candidates_provider),
    )
    combobox.bind(
        "<Button-1>",
        partial(_handle_combobox_button_press, combobox, candidates_provider),
        add="+",
    )
    combobox.bind(
        "<KeyRelease>",
        partial(_handle_combobox_key_release, combobox, candidates_provider, on_key_release),
        add="+",
    )
    combobox.bind(
        "<<ComboboxSelected>>",
        partial(_handle_combobox_selected, combobox, candidates_provider, on_selected),
        add="+",
    )


def rebuild_unique_candidates(*candidate_groups: Sequence[str]) -> list[str]:
    """
    Summary:
        複数の候補シーケンスを出現順維持・空白除外・重複除去で結合します。
    Description:
        各候補グループを順次走査し、前後空白除去後の空文字を除外した上で
        最初に出現した順序を保った一意な文字列リストを返却します。
    Args:
        *candidate_groups: Sequence[str] - 結合対象の候補文字列シーケンス群。
    Returns:
        list[str] - 重複除去済みの結合候補リスト。
    """
    candidates: list[str] = []
    seen: set[str] = set()
    for group in candidate_groups:
        for item in group:
            val: str = str(item).strip()
            if val and val not in seen:
                seen.add(val)
                candidates.append(val)
    return candidates


def _handle_combobox_postcommand(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
) -> None:
    """
    Summary:
        コンボボックスのドロップダウン展開前コールバックを処理します。
    Description:
        candidates_provider から最新候補を取得し、refresh_dropdown_values() を実行します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
    Returns:
        None - 戻り値なし。
    """
    refresh_dropdown_values(combobox, candidates_provider())


def _handle_combobox_button_press(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックスクリック時の候補更新イベントを処理します。
    Description:
        candidates_provider から最新候補を取得し、refresh_dropdown_values() を実行します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    refresh_dropdown_values(combobox, candidates_provider())


def _handle_combobox_key_release(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_key_release: Callable[[], None] | None,
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックスのキーリリース時に候補絞り込みと追加コールバックを実行します。
    Description:
        filter_combobox() で部分一致絞り込みを行った後、on_key_release が指定されていれば呼び出します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        on_key_release: Callable[[], None] | None - 絞り込み後コールバック。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    filter_combobox(combobox, candidates_provider())
    if on_key_release is not None:
        on_key_release()


def _handle_combobox_selected(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_selected: Callable[[], None] | None,
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックス選択確定時に全候補復元と選択後コールバックを実行します。
    Description:
        選択肢を candidates_provider() の全候補へ復元し、on_selected が指定されていれば呼び出します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        on_selected: Callable[[], None] | None - 選択後コールバック。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    combobox.configure(values=list(candidates_provider()))
    if on_selected is not None:
        on_selected()
#endregion


#region classes
class FwsViewComponentChatTemplateGridBase(ttk.Frame):
    """
    Summary:
        1px格子線・横スクロール・列幅ドラッグ可変・D&D並び替え対応の共通グリッド基底クラス。
    Description:
        見出しラベル（title_text が非空時のみ生成しコンテナを15pxインデント、空時はインデント0）・
        横スクロール Canvas・常時視認可能な水平スクロールバー・下部密着追加ボタン・
        allow_empty に応じた0件/1件保持制御・列幅自動伸縮・ヘッダ5pxドラッグリサイズ・
        「⠿」限定 D&D 並び替え・一括データ入出力（get_data / set_data / clear_rows）・
        テーマ配色同期・および上位グリッドへのサイズ変更伝播を一元提供します。
    """

    INDENT_PX: int = 15
    """int - 見出し配下のテーブルコンテナ左インデント幅（ピクセル）"""
    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = ()
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = ()
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = ()
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ()
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({1})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""
    DRAG_THRESHOLD_PX: int = 5
    """int - ドラッグ＆ドロップ開始判定の移動しきい値（ピクセル）"""
    RESIZE_HANDLE_WIDTH: int = 5
    """int - ヘッダ右端のリサイズハンドル幅（ピクセル）"""
    _global_batch_depth: int = 0
    """int - 全グリッド横断のバッチジオメトリ同期抑止ネスト深度"""
    _pending_batch_grids: list[FwsViewComponentChatTemplateGridBase] = []
    """list[FwsViewComponentChatTemplateGridBase] - バッチ終了時に一括ジオメトリ同期するルートグリッド一覧"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        title_text: str = "",
        add_button_text: str = "行追加",
        allow_empty: bool = False,
        on_geometry_change: Callable[[], None] | None = None,
        show_add_button: bool = True,
        on_change: Callable[[], None] | None = None,
        on_bind_select: Callable[[tk.Misc], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し文字列・追加ボタン文字列・0件許容フラグ・追加ボタン表示フラグ・
            上位通知/変更通知/選択バインド各コールバック・列幅・伸縮比率・
            明細行リスト・列リサイズ状態および D&D 状態を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            title_text: str - 見出し文字列（空文字時は見出し生成せず左インデント0、非空時は15pxインデント）。
            add_button_text: str - 下部追加ボタンの表示文字列（デフォルト "行追加"）。
            allow_empty: bool - 0件表示および最後の1件削除を許容する場合は True（デフォルト False）。
            on_geometry_change: Callable[[], None] | None - 高さ・サイズ変化時の上位通知コールバック（最上位時は None）。
            show_add_button: bool - 下部追加ボタンを生成・表示する場合は True（デフォルト True）。
            on_change: Callable[[], None] | None - 入力・行操作変更時の通知コールバック（省略時は None）。
            on_bind_select: Callable[[tk.Misc], None] | None - 行追加時にセルへ適用する選択バインド関数（省略時は None）。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._title_text: str = title_text
        """str - セクション見出し文字列"""
        self._add_button_text: str = add_button_text
        """str - 下部追加ボタン表示文字列"""
        self._allow_empty: bool = allow_empty
        """bool - 0件表示および最後の1件削除を許容するフラグ"""
        self._on_geometry_change: Callable[[], None] | None = on_geometry_change
        """Callable[[], None] | None - 上位グリッドへのサイズ同期通知コールバック"""
        self._show_add_button: bool = show_add_button
        """bool - 下部追加ボタンを生成・表示するかのフラグ"""
        self._on_change: Callable[[], None] | None = on_change
        """Callable[[], None] | None - 入力・行操作変更時の通知コールバック"""
        self._on_bind_select: Callable[[tk.Misc], None] | None = on_bind_select
        """Callable[[tk.Misc], None] | None - 行追加時の選択イベント再帰バインド関数"""
        self._is_disabled: bool = False
        """bool - グリッド全体の非活性状態フラグ"""
        self._parent_grid: FwsViewComponentChatTemplateGridBase | None = None
        """FwsViewComponentChatTemplateGridBase | None - 親グリッドコンポーネント参照"""
        self._geometry_sync_depth: int = 0
        """int - バッチジオメトリ同期抑止ネスト深度"""
        self._last_synced_font_spec: tuple[str, int] | None = None
        """tuple[str, int] | None - 直近でジオメトリ同期した基準フォント仕様"""
        self._parent_stripe_even: bool | None = None
        """bool | None - 親展開行の偶数/奇数ストライプ状態（最上位グリッド時は None）"""
        self._lbl_title: ttk.Label | None = None
        """ttk.Label | None - セクション見出しラベル（title_text 空時は None）"""
        self._frm_table_container: ttk.Frame
        """ttk.Frame - テーブル配置コンテナ"""
        self._cvs_grid: tk.Canvas
        """tk.Canvas - 横スクロール用キャンバス"""
        self._scb_h: ttk.Scrollbar
        """ttk.Scrollbar - 横スクロールバー"""
        self._frm_grid: ttk.Frame
        """ttk.Frame - 1px格子線背景を持つグリッド本体フレーム"""
        self._cvs_window_id: int = 0
        """int - キャンバスに配置したグリッドフレームのウィンドウID"""
        self._btn_add_row: ttk.Button | None = None
        """ttk.Button | None - グリッド下部追加ボタン（非表示設定時は None）"""
        self._col_widths: list[int] = list(self.INITIAL_COL_WIDTHS)
        """list[int] - 現在の各列幅（ピクセル）"""
        self._col_weights: list[int] = list(self.COL_WEIGHTS)
        """list[int] - 現在の各列伸縮比率（weight）"""
        self._header_cells: list[ttk.Frame] = []
        """list[ttk.Frame] - ヘッダセルフレームリスト"""
        self._header_labels: list[ttk.Label] = []
        """list[ttk.Label] - ヘッダラベルリスト"""
        self.rows: list[Any] = []
        """list[Any] - 表示中の明細行オブジェクトリスト"""

        # 列リサイズ制御状態
        self._resize_col_idx: int = -1
        """int - リサイズ中の列インデックス（未操作時は -1）"""
        self._resize_start_x: int = 0
        """int - 列リサイズ開始時のスクリーンX座標"""
        self._resize_start_width: int = 0
        """int - 列リサイズ開始時の対象列幅"""
        self._col_resize_after_id: str | None = None
        """str | None - 列幅リサイズ遅延反映用 after_idle ジョブID"""
        self._col_resize_pending_col: int = -1
        """int - 遅延反映待ちのリサイズ対象列インデックス"""
        self._configure_sync_after_id: str | None = None
        """str | None - Configureイベント経由ジオメトリ同期の遅延反映用 after_idle ジョブID"""
        self._configure_notify_parent: bool = False
        """bool - 遅延ジオメトリ同期完了時に親グリッド通知を行うかのフラグ"""

        # ドラッグ＆ドロップ並び替え制御状態
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - ドラッグ＆ドロップ挿入位置インジケータ"""
        self._drag_row: FwsViewComponentChatTemplateGridRowBase | None = None
        """FwsViewComponentChatTemplateGridRowBase | None - ドラッグ中の対象行"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._is_dragging: bool = False
        """bool - ドラッグ移動中フラグ"""
        self._drag_target_index: int = -1
        """int - ドラッグ中の挿入予定ギャップインデックス"""
    #endregion

    #region Public Methods
    @staticmethod
    @contextmanager
    def batch_geometry_sync() -> Iterator[None]:
        """
        Summary:
            複数グリッド連続構築・更新時のジオメトリ同期をコンテキスト終了時へ一括遅延します。
        Description:
            入室時に FwsViewComponentChatTemplateGridBase._global_batch_depth を加算して個別グリッド構築・データ設定時の
            update_idletasks() および Configure 同期を抑止し、最外層の退室時に
            _flush_pending_batch_grids() で蓄積された全ルートグリッドのジオメトリを一括確定します。
        Args:
            なし
        Returns:
            Iterator[None] - コンテキストブロック制御用イテレータ。
        """
        # 最外層のバッチ終了時のみ蓄積済みルートグリッドのジオメトリを一括同期し、中間 update_idletasks() を抑止
        FwsViewComponentChatTemplateGridBase._global_batch_depth += 1
        try:
            yield
        finally:
            FwsViewComponentChatTemplateGridBase._global_batch_depth -= 1
            if FwsViewComponentChatTemplateGridBase._global_batch_depth == 0:
                FwsViewComponentChatTemplateGridBase._flush_pending_batch_grids()

    def build_ui(self, initial_data: Sequence[dict[str, Any]] | None = None) -> None:
        """
        Summary:
            グリッドの見出し・コンテナ・横スクロール Canvas・スクロールバー・下部追加ボタン・ヘッダ・初期行を構築します。
        Description:
            共通スタイルを適用した上で、title_text が非空なら見出しラベル＋15pxインデント、
            空なら見出しなし・インデント0で横スクロール対応 Canvas、水平スクロールバー、下部追加ボタン、
            ヘッダ行、および initial_data に応じた初期行（allow_empty=True かつ空時は0行）を
            バッチ保護下で構築し、最上位ルートの場合のみテーマ配色とサブツリージオメトリを1回同期します。
            グローバルバッチ抑止中の場合は配色適用のみ行い、最上位ルートを一括同期リストへ登録します。
        Args:
            initial_data: Sequence[dict[str, Any]] | None - 初期表示する行データシーケンス（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self._geometry_sync_depth += 1
        try:
            self._configure_styles()

            if self._title_text:
                self._lbl_title = ttk.Label(self, text=self._title_text, anchor=tk.W)
                self._lbl_title.pack(side=tk.TOP, fill=tk.X, pady=(0, 2))
                container_padx: tuple[int, int] | int = (self.INDENT_PX, 0)
            else:
                container_padx = 0

            self._frm_table_container = ttk.Frame(self)
            self._frm_table_container.pack(side=tk.TOP, fill=tk.X, padx=container_padx)
            self._frm_table_container.columnconfigure(0, weight=1)
            self._frm_table_container.rowconfigure(0, weight=1)

            self._cvs_grid = tk.Canvas(
                self._frm_table_container,
                highlightthickness=0,
                borderwidth=0,
                height=1,
            )
            self._scb_h = ttk.Scrollbar(
                self._frm_table_container,
                orient=tk.HORIZONTAL,
                style="TargetDeviceGrid.Horizontal.TScrollbar",
                command=self._cvs_grid.xview,
            )
            self._cvs_grid.configure(xscrollcommand=self._scb_h.set)
            self._cvs_grid.grid(row=0, column=0, sticky=tk.NSEW)
            self._scb_h.grid(row=1, column=0, sticky=tk.EW)

            if self._show_add_button:
                self._btn_add_row = ttk.Button(
                    self._frm_table_container,
                    text=self._add_button_text,
                    style="TargetDeviceGridButton.TButton",
                    command=self._on_add_row_click,
                )
                self._btn_add_row.grid(row=2, column=0, sticky=tk.W, pady=0)

            # 親フレームの padding(1,1,0,0) と各セルの padx/pady(0,1) で Border 背景を露出させ 1px 格子線を描画
            self._frm_grid = ttk.Frame(
                self._cvs_grid,
                style="TargetDeviceGridBorder.TFrame",
                padding=(1, 1, 0, 0),
            )
            self._cvs_window_id = self._cvs_grid.create_window(
                (0, 0),
                window=self._frm_grid,
                anchor=tk.NW,
            )

            self._frm_drop_indicator = tk.Frame(
                self._frm_grid,
                height=2,
                background=get_accent_color(),
            )

            self._build_header()
            if initial_data:
                for item_data in initial_data:
                    self._append_row(item_data)
            elif not self._allow_empty:
                self._append_row()
            self._regrid_rows()

            self._frm_grid.bind("<Configure>", self._on_grid_configure, add="+")
            self._cvs_grid.bind("<Configure>", self._on_canvas_configure, add="+")
            self.bind("<Destroy>", self._on_destroy, add="+")
        finally:
            self._geometry_sync_depth -= 1

        self._complete_batch_mutation(notify_parent=False)

    def apply_parent_stripe(self, is_even: bool) -> None:
        """
        Summary:
            親展開行の偶数/奇数ストライプに合わせて外枠・見出し・コンテナ・Canvas背景スタイルを更新します。
        Description:
            子・孫グリッドが配置された親展開行の背景色と自然に同化するよう、
            TargetDeviceGridCellEven / Odd スタイルおよび対応する Canvas 背景色を適用します。
        Args:
            is_even: bool - 親行が偶数インデックス行の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._parent_stripe_even = is_even
        frame_style: str = (
            "TargetDeviceGridCellEven.TFrame"
            if is_even
            else "TargetDeviceGridCellOdd.TFrame"
        )
        label_style: str = (
            "TargetDeviceGridCellEven.TLabel"
            if is_even
            else "TargetDeviceGridCellOdd.TLabel"
        )
        self.configure(style=frame_style)
        if self._lbl_title is not None:
            self._lbl_title.configure(style=label_style)
        self._frm_table_container.configure(style=frame_style)
        self._cvs_grid.configure(background=self._get_container_bg_color())

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            現在テーマに合わせてスタイル・Canvas背景・ドロップインジケータ色・配下行を更新し、必要時のみジオメトリ同期します。
        Description:
            _refresh_theme_colors() で配下全行・子孫グリッドまでの配色を同期した上で、
            バッチ保護外かつ sync_layout=True または基準フォント仕様に変更がある場合のみ _sync_subtree_geometry() を実行します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_theme_colors()
        if not self._is_batch_suspended() and (sync_layout or self._has_font_changed()):
            self._sync_subtree_geometry()

    def notify_change(self, _event: Any = None) -> None:
        """
        Summary:
            グリッド内の入力変更・行操作変更を上位コールバックへ通知します。
        Description:
            _on_change コールバックが設定されている場合に呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if self._on_change is not None:
            self._on_change()

    def bind_select_target(self, widget: tk.Misc) -> None:
        """
        Summary:
            指定ウィジェットへカード選択イベントを再帰バインドします。
        Description:
            _on_bind_select コールバックが設定されている場合に widget を渡して呼び出します。
        Args:
            widget: tk.Misc - 選択イベントをバインドする対象ウィジェット。
        Returns:
            None - 戻り値なし。
        """
        if self._on_bind_select is not None:
            self._on_bind_select(widget)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            グリッド全体の活性/非活性状態を切り替えます。
        Description:
            非活性時はドラッグ状態をリセットし、下部追加ボタン（表示時）・ヘッダラベル・全明細行を
            切り替えた上で、配下の tk ウィジェット配色および Canvas 背景色を同期します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)
        if self._is_disabled:
            self._reset_drag_state()
        state_val: str = "disabled" if self._is_disabled else "normal"
        if self._lbl_title is not None:
            self._lbl_title.configure(state=state_val)
        if self._btn_add_row is not None:
            self._btn_add_row.configure(state=state_val)
        for lbl_header in self._header_labels:
            lbl_header.configure(state=state_val)
        for row in self.rows:
            row.set_disabled(self._is_disabled)
        fws_gui_util_style.apply_widget_theme(self)
        self._cvs_grid.configure(background=self._get_container_bg_color())

    def sync_geometry(self) -> None:
        """
        Summary:
            自身のレイアウト確定後に Canvas サイズを同期し、上位グリッドへサイズ変更を通知します。
        Description:
            バッチ処理中（_is_batch_suspended() が True）の場合は処理をスキップし、
            通常時のみ _frm_grid のレイアウト確定後に _sync_canvas_geometry() と上位通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_batch_suspended():
            return
        self._frm_grid.update_idletasks()
        self._sync_canvas_geometry()
        if self._on_geometry_change is not None:
            self._on_geometry_change()

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            表示中の全明細行から入力データを収集して返却します。
        Description:
            rows の表示順に従って各行の get_data() を呼び出し、辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - 明細行データ辞書のリスト。
        """
        return [row.get_data() for row in self.rows]

    def set_data(self, data_list: Sequence[dict[str, Any]]) -> None:
        """
        Summary:
            データリストに基づき全明細行を再構築します。
        Description:
            ドラッグ状態をリセットし、バッチ保護下で既存全行の破棄・新規行構築・再配置を実行します。
            保護解除後にバッチ抑止中でなければ、テーマ配色反映・ボトムアップジオメトリ同期・上位通知を行います。
            グローバルバッチ抑止中の場合は配色適用のみ行い、最上位ルートを一括同期リストへ登録します。
        Args:
            data_list: Sequence[dict[str, Any]] - 設定する明細行データ辞書のシーケンス。
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        self._geometry_sync_depth += 1
        try:
            for row in self.rows:
                row.destroy_widgets()
            self.rows.clear()

            if data_list:
                for item_data in data_list:
                    self._append_row(item_data)
            elif not self._allow_empty:
                self._append_row()

            self._regrid_rows()
        finally:
            self._geometry_sync_depth -= 1

        self._complete_batch_mutation(notify_parent=True)
        if self._is_disabled:
            self.set_disabled(True)

    def add_row(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateGridRowBase:
        """
        Summary:
            グリッド末尾へ新しい明細行を追加し、テーマとジオメトリを同期します。
        Description:
            バッチ保護下で末尾行追加と再配置を行い、解除後に自身がバッチ抑止外であれば
            テーマ配色・ボトムアップジオメトリ同期・上位通知を実行します（変更通知は発火しません）。
            グローバルバッチ抑止中の場合は配色適用のみ行い、最上位ルートを一括同期リストへ登録します。
        Args:
            item_data: dict[str, Any] | None - 行に設定する初期データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateGridRowBase - 追加された行インスタンス。
        """
        self._geometry_sync_depth += 1
        try:
            row: FwsViewComponentChatTemplateGridRowBase = self._append_row(item_data)
            self._regrid_rows()
        finally:
            self._geometry_sync_depth -= 1

        self._complete_batch_mutation(notify_parent=True)
        if self._is_disabled:
            self.set_disabled(True)
        return row

    def clear_rows(self) -> None:
        """
        Summary:
            明細行リストを初期状態（allow_empty=True時は0件、False時は1行目ブランク）へリセットします。
        Description:
            set_data([]) を呼び出して初期状態へ再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.set_data([])

    def delete_row(self, row: FwsViewComponentChatTemplateGridRowBase) -> None:
        """
        Summary:
            指定行を削除または1行のみ時の入力クリアを行います。
        Description:
            2行以上ある場合、または allow_empty=True の場合は対象行（子孫展開フレーム含む）を破棄して
            残りの行を再配置・同期します（0行時はヘッダのみ高さへ縮小）。
            allow_empty=False かつ1行のみの場合は行を削除せず全入力値および子孫グリッドを初期化します。
        Args:
            row: FwsViewComponentChatTemplateGridRowBase - 削除対象の行インスタンス。
        Returns:
            None - 戻り値なし。
        """
        # allow_empty=False で最後の1行の場合は行枠を消さず入力内容と子グリッドのみ初期化
        if len(self.rows) > 1 or self._allow_empty:
            self.rows.remove(row)
            row.destroy_widgets()
            self._regrid_rows()
        else:
            row.clear_values()
        self.notify_change()

    def on_row_drag_press(self, row: FwsViewComponentChatTemplateGridRowBase, event: Any) -> None:
        """
        Summary:
            「⠿」ハンドル押下時に行ドラッグ並び替えの開始準備を行います。
        Description:
            非活性時またはハンドル列を持たないグリッド時は抑止し、
            それ以外の場合にドラッグ対象行および開始スクリーンY座標を記録します。
        Args:
            row: FwsViewComponentChatTemplateGridRowBase - 押下された行インスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or self.COL_HANDLE < 0:
            return
        self._drag_row = row
        self._drag_start_y = int(event.y_root)
        self._is_dragging = False
        self._drag_target_index = -1

    def on_row_drag_motion(self, row: FwsViewComponentChatTemplateGridRowBase, event: Any) -> None:
        """
        Summary:
            行ドラッグ中の移動しきい値判定・挿入位置算出・ドロップインジケータ表示を行います。
        Description:
            開始Y座標から5px以上移動した時点でドラッグモードに入り、展開中子行も含む
            行ブロック全体の中央Y座標から挿入先ギャップインデックスを算出してインジケータを更新します。
        Args:
            row: FwsViewComponentChatTemplateGridRowBase - ドラッグ中の行インスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or self._drag_row is not row:
            return
        y_root: int = int(event.y_root)
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y) < self.DRAG_THRESHOLD_PX:
                return
            self._is_dragging = True
            self._frm_grid.configure(cursor="fleur")

        target_index: int = self._calc_drop_index(y_root)
        if target_index != self._drag_target_index:
            self._drag_target_index = target_index
            self._show_drop_indicator(target_index)

    def on_row_drag_release(
        self,
        row: FwsViewComponentChatTemplateGridRowBase,
        _event: Any = None,
    ) -> None:
        """
        Summary:
            行ドロップ時に並び替え確定および再配置を実行します。
        Description:
            ドロップインジケータを非表示にしてカーソルを復元し、位置が変化した場合のみ
            rows を並び替えて連番・ストライプ配色・グリッド配置を更新します。
        Args:
            row: FwsViewComponentChatTemplateGridRowBase - ドロップされた行インスタンス。
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_row is not row:
            return
        was_dragging: bool = self._is_dragging
        target_index: int = self._drag_target_index
        self._reset_drag_state()
        if not was_dragging or target_index < 0:
            return

        old_index: int = self.rows.index(row)
        # pop により後方要素のインデックスが1つ前に詰まるため、後方移動時は挿入位置を -1 補正
        new_index: int = target_index - 1 if target_index > old_index else target_index
        if new_index == old_index:
            return

        self.rows.pop(old_index)
        self.rows.insert(new_index, row)
        self._regrid_rows()
        self.notify_change()
    #endregion

    #region Private Methods
    def _configure_styles(self) -> dict[str, str]:
        """
        Summary:
            グリッド専用の ttk.Style を現在テーマへ更新します。
        Description:
            configure_target_grid_styles(self) を呼び出して共通スタイルを設定します。
            固有のリンクフォント等を扱うサブクラスでは必要に応じてオーバーライドします。
        Args:
            なし
        Returns:
            dict[str, str] - 適用されたカラーパレット辞書。
        """
        return configure_target_grid_styles(self)

    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateGridRowBase:
        """
        Summary:
            サブクラス固有の明細行インスタンスを生成します。
        Description:
            各サブクラスでオーバーライドし、初期データを受け取って対応する行クラスインスタンスを返却します。
        Args:
            item_data: dict[str, Any] | None - 行に設定する初期データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateGridRowBase - 生成された行インスタンス。
        """
        raise NotImplementedError

    def _get_container_bg_color(self) -> str:
        """
        Summary:
            自身の親ストライプ状態に応じた Canvas 背景色を取得します。
        Description:
            最上位グリッド時は panel_bg、子孫グリッド時は親行の stripe_even_bg または stripe_odd_bg を返却します。
        Args:
            なし
        Returns:
            str - 背景カラーコード。
        """
        palette: dict[str, str] = get_palette()
        if self._parent_stripe_even is None:
            return palette["panel_bg"]
        return palette["stripe_even_bg"] if self._parent_stripe_even else palette["stripe_odd_bg"]

    def _build_header(self) -> None:
        """
        Summary:
            全列のヘッダセルおよび列幅リサイズ用ドラッグハンドルを構築します。
        Description:
            各列の minsize および伸縮比率 weight を設定して見出しラベルを配置し、
            全ヘッダセルの右端に 5px 幅の列幅リサイズハンドルを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._header_cells.clear()
        self._header_labels.clear()
        for col_idx, width_px in enumerate(self._col_widths):
            self._frm_grid.columnconfigure(
                col_idx,
                minsize=width_px,
                weight=self._col_weights[col_idx],
            )

            frm_cell: ttk.Frame = ttk.Frame(
                self._frm_grid,
                style="TargetDeviceGridHeader.TFrame",
            )
            frm_cell.grid(
                row=0,
                column=col_idx,
                sticky=tk.NSEW,
                padx=(0, 1),
                pady=(0, 1),
            )
            self._header_cells.append(frm_cell)

            anchor_val: str = tk.CENTER if col_idx in self.CENTER_HEADER_COLS else tk.W
            # width=1 と minsize の組み合わせで文字長による列の自動膨張を抑止
            lbl_header: ttk.Label = ttk.Label(
                frm_cell,
                text=self.HEADER_TITLES[col_idx],
                style="TargetDeviceGridHeader.TLabel",
                width=1,
                anchor=anchor_val,
            )
            lbl_header.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)
            self._header_labels.append(lbl_header)

            # セル右端 5px にリサイズハンドルを重ねて最前面に配置
            frm_resize_handle: ttk.Frame = ttk.Frame(
                frm_cell,
                style="TargetDeviceGridHeader.TFrame",
                width=self.RESIZE_HANDLE_WIDTH,
                cursor="sb_h_double_arrow",
            )
            frm_resize_handle.place(
                relx=1.0,
                rely=0.0,
                relheight=1.0,
                width=self.RESIZE_HANDLE_WIDTH,
                anchor=tk.NE,
            )
            frm_resize_handle.lift()
            frm_resize_handle.bind(
                "<ButtonPress-1>",
                partial(self._on_col_resize_press, col_idx),
                add="+",
            )
            frm_resize_handle.bind("<B1-Motion>", self._on_col_resize_motion, add="+")
            frm_resize_handle.bind("<ButtonRelease-1>", self._on_col_resize_release, add="+")

    def _append_row(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateGridRowBase:
        """
        Summary:
            グリッド末尾に新しい明細行インスタンスを生成・登録します。
        Description:
            _create_row_instance(item_data) で行を生成して build_ui() を実行し、rows 末尾へ追加します。
        Args:
            item_data: dict[str, Any] | None - 行に設定する初期データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateGridRowBase - 生成した行インスタンス。
        """
        row: FwsViewComponentChatTemplateGridRowBase = self._create_row_instance(item_data)
        row.build_ui()
        self.rows.append(row)
        if self._on_bind_select is not None:
            for frm_cell in row.cell_frames:
                self._on_bind_select(frm_cell)
            if row.frm_child_row is not None:
                self._on_bind_select(row.frm_child_row)
        return row

    def _set_parent_grid(
        self,
        parent_grid: FwsViewComponentChatTemplateGridBase | None,
    ) -> None:
        """
        Summary:
            親グリッドコンポーネント参照を設定します。
        Description:
            バッチ同期抑止の親子連鎖判定に使用する _parent_grid を登録します。
        Args:
            parent_grid: FwsViewComponentChatTemplateGridBase | None - 親グリッドインスタンス。
        Returns:
            None - 戻り値なし。
        """
        self._parent_grid = parent_grid

    def _is_widgets_alive(self) -> bool:
        """
        Summary:
            自身および内部グリッドフレーム・Canvasが破棄されず生存しているかを判定します。
        Description:
            winfo_exists() により自身・_frm_grid・_cvs_grid の生存を検証し、
            TclError 発生時は破棄済みとして False を返却します。
        Args:
            なし
        Returns:
            bool - すべて生存している場合は True。
        """
        try:
            return bool(
                self.winfo_exists()
                and self._frm_grid.winfo_exists()
                and self._cvs_grid.winfo_exists()
            )
        except tk.TclError:
            return False

    def _get_root_grid(self) -> FwsViewComponentChatTemplateGridBase:
        """
        Summary:
            自身から親グリッド連鎖を辿り最上位のルートグリッドを取得します。
        Description:
            _parent_grid が None になるまで親方向へ辿った先頭のグリッドインスタンスを返却します。
        Args:
            なし
        Returns:
            FwsViewComponentChatTemplateGridBase - 最上位ルートグリッドインスタンス。
        """
        current: FwsViewComponentChatTemplateGridBase = self
        while current._parent_grid is not None:
            current = current._parent_grid
        return current

    def _complete_batch_mutation(self, notify_parent: bool = False) -> None:
        """
        Summary:
            build_ui / set_data / add_row 等の構造変更後の配色適用・ジオメトリ同期完了処理を行います。
        Description:
            ローカルのバッチ保護外（_is_local_batch_suspended() が False）の場合にのみ処理を行い、
            通常時は配色反映・サブツリー同期・（notify_parent=True 時の）親通知を実行します。
            グローバルバッチ抑止中（_global_batch_depth > 0）の場合は配色反映のみ行い、
            最上位ルートグリッド（_get_root_grid()）を一括同期リストへ登録します。
        Args:
            notify_parent: bool - 通常時に _on_geometry_change() を通知する場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_local_batch_suspended():
            return
        self._refresh_theme_colors()
        if FwsViewComponentChatTemplateGridBase._global_batch_depth > 0:
            FwsViewComponentChatTemplateGridBase._register_pending_batch_grid(
                self._get_root_grid()
            )
            return
        self._sync_subtree_geometry()
        if notify_parent and self._on_geometry_change is not None:
            self._on_geometry_change()

    @staticmethod
    def _register_pending_batch_grid(
        grid: FwsViewComponentChatTemplateGridBase,
    ) -> None:
        """
        Summary:
            バッチ終了時の一括ジオメトリ同期対象リストへルートグリッドを重複なく登録します。
        Description:
            同一インスタンスが FwsViewComponentChatTemplateGridBase._pending_batch_grids に未登録の場合のみ末尾へ追加します。
        Args:
            grid: FwsViewComponentChatTemplateGridBase - 登録対象のルートグリッドインスタンス。
        Returns:
            None - 戻り値なし。
        """
        if grid not in FwsViewComponentChatTemplateGridBase._pending_batch_grids:
            FwsViewComponentChatTemplateGridBase._pending_batch_grids.append(grid)

    @staticmethod
    def _run_idle_tasks_for_roots(
        root_grids: Sequence[FwsViewComponentChatTemplateGridBase],
    ) -> bool:
        """
        Summary:
            生存中の先頭ルートグリッドを通じて update_idletasks() を1回実行します。
        Description:
            root_grids から生存中のグリッドを探索し、その _frm_grid に対して
            update_idletasks() を1回実行します。すべて破棄済みの場合は False を返却します。
        Args:
            root_grids: Sequence[FwsViewComponentChatTemplateGridBase] - ルートグリッド一覧。
        Returns:
            bool - update_idletasks() を実行できた場合は True。
        """
        for root_grid in root_grids:
            if not root_grid._is_widgets_alive():
                continue
            try:
                root_grid._frm_grid.update_idletasks()
                return True
            except tk.TclError:
                continue
        return False

    @staticmethod
    def _sync_levels_bottom_up(
        root_levels_list: Sequence[
            tuple[
                FwsViewComponentChatTemplateGridBase,
                list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]],
            ]
        ],
        flush_root_width_change: bool,
    ) -> None:
        """
        Summary:
            収集済みの深さ別グリッド群をボトムアップ 1 パスで一括同期します。
        Description:
            生存ルートグリッドで update_idletasks() を1回実行した上で、最深層からレベル1まで各子グリッドの
            生存確認後に _sync_canvas_geometry_detail(flush_width_change=False) を適用します。
            可視展開中でサイズ変化が生じたレベルのみ親レベル計算前に update_idletasks() を1回実行し、
            最後に各生存ルートグリッド（レベル0）の Canvas ジオメトリと生存全グリッドの _last_synced_font_spec を更新します。
        Args:
            root_levels_list: Sequence[tuple[FwsViewComponentChatTemplateGridBase, list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]]]] -
                (ルートグリッド, 深さ別グリッド配列) のシーケンス。
            flush_root_width_change: bool - ルートグリッドの幅変更時に update_idletasks() を即時実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not root_levels_list:
            return
        root_grids: list[FwsViewComponentChatTemplateGridBase] = [
            root_grid for root_grid, _ in root_levels_list
        ]
        if not FwsViewComponentChatTemplateGridBase._run_idle_tasks_for_roots(root_grids):
            return

        # 最深層からルートへ向かうボトムアップ順で Canvas 高さを確定させ、子グリッドの拡張を親行へ伝播
        max_depth: int = max(len(levels) for _, levels in root_levels_list)
        for depth in range(max_depth - 1, 0, -1):
            need_parent_update: bool = False
            for _, levels in root_levels_list:
                if depth >= len(levels):
                    continue
                for child_grid, parent_expanded in levels[depth]:
                    if not child_grid._is_widgets_alive():
                        continue
                    try:
                        height_changed, width_changed = child_grid._sync_canvas_geometry_detail(
                            flush_width_change=False
                        )
                    except tk.TclError:
                        continue
                    # 展開中かつサイズが変化した子がある場合のみ親層計算前にアイドルタスクを1回確定
                    if parent_expanded and (height_changed or width_changed):
                        need_parent_update = True
            if need_parent_update:
                if not FwsViewComponentChatTemplateGridBase._run_idle_tasks_for_roots(root_grids):
                    return

        for root_grid, levels in root_levels_list:
            if not root_grid._is_widgets_alive():
                continue
            try:
                root_grid._sync_canvas_geometry(flush_width_change=flush_root_width_change)
                current_font_spec: tuple[str, int] | None = root_grid._resolve_current_font_spec()
            except tk.TclError:
                continue
            for level_grids in levels:
                for target_grid, _ in level_grids:
                    if target_grid._is_widgets_alive():
                        target_grid._last_synced_font_spec = current_font_spec

    @staticmethod
    def _flush_pending_batch_grids() -> None:
        """
        Summary:
            バッチ抑止中に蓄積された全ルートグリッドのジオメトリを一括ボトムアップ同期します。
        Description:
            生存中のルートグリッドのみを抽出し、全ルートグリッドを _geometry_sync_depth += 1 で保護した上で
            _sync_levels_bottom_up(..., flush_root_width_change=False) によりボトムアップ同期を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pending: list[FwsViewComponentChatTemplateGridBase] = list(
            FwsViewComponentChatTemplateGridBase._pending_batch_grids
        )
        FwsViewComponentChatTemplateGridBase._pending_batch_grids.clear()

        pending_roots: list[FwsViewComponentChatTemplateGridBase] = [
            grid
            for grid in pending
            if grid._parent_grid is None and grid._is_widgets_alive()
        ]
        if not pending_roots:
            return

        for root_grid in pending_roots:
            root_grid._geometry_sync_depth += 1
        try:
            root_levels_list: list[
                tuple[
                    FwsViewComponentChatTemplateGridBase,
                    list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]],
                ]
            ] = [
                (root_grid, root_grid._collect_grids_by_depth())
                for root_grid in pending_roots
            ]
            FwsViewComponentChatTemplateGridBase._sync_levels_bottom_up(
                root_levels_list=root_levels_list,
                flush_root_width_change=False,
            )
        finally:
            for root_grid in pending_roots:
                root_grid._geometry_sync_depth -= 1

    def _is_local_batch_suspended(self) -> bool:
        """
        Summary:
            自身または親グリッド連鎖がローカルのジオメトリ同期抑止中かを判定します。
        Description:
            自身から _parent_grid を辿り、いずれかで _geometry_sync_depth > 0 であれば True を返却します。
        Args:
            なし
        Returns:
            bool - ローカルバッチ抑止中の場合は True。
        """
        current: FwsViewComponentChatTemplateGridBase | None = self
        while current is not None:
            if current._geometry_sync_depth > 0:
                return True
            current = current._parent_grid
        return False

    def _is_batch_suspended(self) -> bool:
        """
        Summary:
            グローバルバッチまたは自身・親グリッド連鎖がバッチジオメトリ同期抑止中かを判定します。
        Description:
            基底クラス FwsViewComponentChatTemplateGridBase._global_batch_depth > 0 の場合、
            または _is_local_batch_suspended() が True であれば True を返却します。
        Args:
            なし
        Returns:
            bool - バッチ抑止中の場合は True。
        """
        if FwsViewComponentChatTemplateGridBase._global_batch_depth > 0:
            return True
        return self._is_local_batch_suspended()

    def _resolve_current_font_spec(self) -> tuple[str, int] | None:
        """
        Summary:
            現在の ttk 基準フォント（"."）のファミリーとサイズを取得します。
        Description:
            style.configure(".", "font") から実フォント情報を解決し、(family, size) タプルを返却します。
            未設定時は None を返却します。
        Args:
            なし
        Returns:
            tuple[str, int] | None - (フォントファミリー, フォントサイズ) または None。
        """
        style: ttk.Style = ttk.Style(self)
        base_font: Any = style.configure(".", "font")
        if not base_font:
            return None
        try:
            font_obj: tkfont.Font = tkfont.nametofont(str(base_font))
            actual_info: dict[str, Any] = font_obj.actual()
        except tk.TclError:
            font_obj = tkfont.Font(root=self, font=base_font)
            actual_info = font_obj.actual()
        return (str(actual_info.get("family", "")), int(actual_info.get("size", 0)))

    def _has_font_changed(self) -> bool:
        """
        Summary:
            直近のジオメトリ同期時点から基準フォント仕様が変化したかを判定します。
        Description:
            _resolve_current_font_spec() と _last_synced_font_spec を比較します。
        Args:
            なし
        Returns:
            bool - フォント仕様が変化している場合は True。
        """
        return self._resolve_current_font_spec() != self._last_synced_font_spec

    def _refresh_theme_colors(self) -> None:
        """
        Summary:
            自身および配下全行・子孫グリッドのテーマ配色・スタイルのみを再帰更新します。
        Description:
            レイアウト再計算を行わず、_configure_styles()・Canvas 背景色・ドロップインジケータ色・
            全明細行（および配下子孫グリッド）のカラー更新のみを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._configure_styles()
        self._cvs_grid.configure(background=self._get_container_bg_color())
        self._frm_drop_indicator.configure(background=get_accent_color())
        for row in self.rows:
            row.refresh_theme()

    def _collect_grids_by_depth(
        self,
    ) -> list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]]:
        """
        Summary:
            自身をルートとするサブツリー内の全グリッドを深さ別配列として収集します。
        Description:
            各要素は (グリッドインスタンス, 親展開行が可視展開中か) のタプルとして幅優先で収集します。
        Args:
            なし
        Returns:
            list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]] - 深さ別グリッド配列。
        """
        levels: list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]] = []
        queue: list[tuple[FwsViewComponentChatTemplateGridBase, int, bool]] = [(self, 0, True)]
        head: int = 0
        while head < len(queue):
            current_grid, depth, is_visible_branch = queue[head]
            head += 1
            while len(levels) <= depth:
                levels.append([])
            levels[depth].append((current_grid, is_visible_branch))
            for row in current_grid.rows:
                if row._child_grid is not None:
                    queue.append(
                        (
                            row._child_grid,
                            depth + 1,
                            is_visible_branch and row._is_expanded,
                        )
                    )
        return levels

    def _sync_subtree_geometry(self) -> None:
        """
        Summary:
            配下全グリッドの Canvas ジオメトリをボトムアップ 1 パスで一括同期します。
        Description:
            _geometry_sync_depth += 1 保護下で深さ別グリッド一覧を取得し、
            _sync_levels_bottom_up(..., flush_root_width_change=True) へ委譲して
            配下全グリッドと自身の Canvas ジオメトリおよびフォント仕様を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._geometry_sync_depth += 1
        try:
            root_levels_list: list[
                tuple[
                    FwsViewComponentChatTemplateGridBase,
                    list[list[tuple[FwsViewComponentChatTemplateGridBase, bool]]],
                ]
            ] = [(self, self._collect_grids_by_depth())]
            FwsViewComponentChatTemplateGridBase._sync_levels_bottom_up(
                root_levels_list=root_levels_list,
                flush_root_width_change=True,
            )
        finally:
            self._geometry_sync_depth -= 1

    def _regrid_rows(self) -> None:
        """
        Summary:
            全明細行のグリッド配置、連番、ストライプ配色およびジオメトリを同期します。
        Description:
            rows の現在順序に従って各行へ 0 始まりインデックスと偶数/奇数フラグを適用し、
            バッチ保護外の場合のみ sync_geometry() で Canvas と上位グリッドのサイズを最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row in enumerate(self.rows):
            row.apply_row_state(row_index=idx, is_even=(idx % 2 == 0))
        if not self._is_batch_suspended():
            self.sync_geometry()

    def _on_add_row_click(self) -> None:
        """
        Summary:
            下部追加ボタン押下時に末尾へ空行を追加して変更通知を発火します。
        Description:
            add_row() で末尾へ空行を追加した後、notify_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.add_row()
        self.notify_change()

    def _on_grid_configure(self, _event: Any = None) -> None:
        """
        Summary:
            グリッド本体フレームのサイズ変化時に Canvas ジオメトリ遅延同期を予約します。
        Description:
            バッチ処理中は処理をスキップし、通常時は上位通知フラグを立てた上で
            after_idle 経由でのジオメトリ同期を予約します。
        Args:
            _event: Any - Configure イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_batch_suspended():
            return
        self._configure_notify_parent = True
        self._schedule_configure_sync()

    def _on_canvas_configure(self, _event: Any = None) -> None:
        """
        Summary:
            Canvas の表示幅変化時にジオメトリ遅延同期を予約します。
        Description:
            バッチ処理中は処理をスキップし、通常時は after_idle 経由でのジオメトリ同期を予約します。
        Args:
            _event: Any - Configure イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_batch_suspended():
            return
        self._schedule_configure_sync()

    def _schedule_configure_sync(self) -> None:
        """
        Summary:
            Configure イベント由来の Canvas ジオメトリ同期を after_idle で1フレーム1回へ予約します。
        Description:
            未予約の場合のみ _flush_configure_sync() を after_idle へ登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._configure_sync_after_id is None:
            self._configure_sync_after_id = self.after_idle(self._flush_configure_sync)

    def _flush_configure_sync(self) -> None:
        """
        Summary:
            予約された Configure イベント由来の Canvas ジオメトリ同期を実行します。
        Description:
            自身および内部フレーム・Canvas の生存確認とバッチ抑止外確認を行った上で、
            flush_width_change=False（同期 update_idletasks() なし）で _sync_canvas_geometry() を実行し、
            親通知要求ありかつ高さが変化した場合のみ _on_geometry_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._configure_sync_after_id = None
        notify_parent: bool = self._configure_notify_parent
        self._configure_notify_parent = False
        if not self._is_widgets_alive() or self._is_batch_suspended():
            return
        height_changed: bool = self._sync_canvas_geometry(flush_width_change=False)
        if notify_parent and height_changed and self._on_geometry_change is not None:
            self._on_geometry_change()

    def _sync_canvas_geometry(self, flush_width_change: bool = True) -> bool:
        """
        Summary:
            Canvas のウィンドウ幅・表示高さおよび横スクロール領域（scrollregion）を同期します。
        Description:
            _sync_canvas_geometry_detail() を呼び出してサイズと scrollregion を同期し、
            Canvas の表示高さが変更されたかを返却します。
        Args:
            flush_width_change: bool - ウィンドウ幅変更時に update_idletasks() を即時実行する場合は True（デフォルト True）。
        Returns:
            bool - Canvas の表示高さが変更された場合は True。
        """
        height_changed, _ = self._sync_canvas_geometry_detail(
            flush_width_change=flush_width_change
        )
        return height_changed

    def _sync_canvas_geometry_detail(
        self,
        flush_width_change: bool = True,
    ) -> tuple[bool, bool]:
        """
        Summary:
            Canvas のウィンドウ幅・表示高さ・scrollregion を同期し、高さ変化と幅変化の有無を返却します。
        Description:
            _frm_grid の reqwidth と Canvas 表示幅の大きい方を target_w とし、
            itemconfig(width=target_w) でグリッド幅を自動追従させます。
            flush_width_change が True かつウィンドウ幅が変わった場合のみ update_idletasks() を呼び出します。
            また reqheight を Canvas height に設定し、scrollregion を (0, 0, target_w, req_h) に更新します。
        Args:
            flush_width_change: bool - ウィンドウ幅変更時に update_idletasks() を即時実行する場合は True（デフォルト True）。
        Returns:
            tuple[bool, bool] - (height_changed, width_changed) のタプル。
        """
        # 内容幅が Canvas 表示幅以下なら親幅いっぱいに広げ、超過時のみ横スクロールさせる
        req_w: int = max(1, self._frm_grid.winfo_reqwidth())
        canvas_w: int = self._cvs_grid.winfo_width()
        target_w: int = max(req_w, canvas_w)
        width_changed: bool = False

        if canvas_w > 1:
            current_win_w: int = int(
                float(self._cvs_grid.itemcget(self._cvs_window_id, "width") or 0)
            )
            if current_win_w != target_w:
                self._cvs_grid.itemconfig(self._cvs_window_id, width=target_w)
                width_changed = True
                if flush_width_change:
                    self._frm_grid.update_idletasks()

        req_h: int = max(1, self._frm_grid.winfo_reqheight())
        height_changed: bool = int(float(self._cvs_grid.cget("height"))) != req_h
        if height_changed:
            self._cvs_grid.configure(height=req_h)

        target_region: str = f"0 0 {target_w} {req_h}"
        if str(self._cvs_grid.cget("scrollregion")) != target_region:
            self._cvs_grid.configure(scrollregion=(0, 0, target_w, req_h))

        # 横スクロール不要な幅に戻った際に残ったスクロール位置ずれを左端へ戻す
        if canvas_w > 1 and req_w <= canvas_w and self._cvs_grid.xview()[0] != 0.0:
            self._cvs_grid.xview_moveto(0.0)

        return height_changed, width_changed

    def _on_col_resize_press(self, col_idx: int, event: Any) -> None:
        """
        Summary:
            ヘッダ右端ドラッグハンドル押下時に列幅リサイズを開始します。
        Description:
            対象列インデックス・開始X座標および現在の設定幅と実描画幅の大きい方を開始幅として記録します。
        Args:
            col_idx: int - リサイズ対象の列インデックス。
            event: Any - Tkinterイベントオブジェクト（x_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        self._resize_col_idx = col_idx
        self._resize_start_x = int(event.x_root)
        self._resize_start_width = max(
            self._col_widths[col_idx],
            self._header_cells[col_idx].winfo_width(),
        )

    def _on_col_resize_motion(self, event: Any) -> None:
        """
        Summary:
            列幅リサイズドラッグ中のリアルタイム列幅更新を行います。
        Description:
            開始X座標からの変位量と最小幅クランプから新しい幅を算出し、
            データ列の場合は少なくとも1つの伸縮列が残る範囲で対象列の weight を 0 へ切り替えて
            手動幅を固定した上で minsize と Canvas scrollregion を即時更新します。
        Args:
            event: Any - Tkinterイベントオブジェクト（x_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._resize_col_idx < 0:
            return
        col_idx: int = self._resize_col_idx
        delta_x: int = int(event.x_root) - self._resize_start_x
        min_w: int = self.MIN_COL_WIDTHS[col_idx]
        new_w: int = max(min_w, self._resize_start_width + delta_x)

        # 手動リサイズ列は weight=0 で幅固定化するが、全列固定化を防ぐため他に伸縮列が残る場合のみ解除
        new_weight: int = self._col_weights[col_idx]
        if new_weight > 0:
            has_other_stretch: bool = any(
                w > 0 for idx, w in enumerate(self._col_weights) if idx != col_idx
            )
            if has_other_stretch:
                new_weight = 0

        if new_w != self._col_widths[col_idx] or new_weight != self._col_weights[col_idx]:
            self._col_widths[col_idx] = new_w
            self._col_weights[col_idx] = new_weight
            self._col_resize_pending_col = col_idx
            if self._col_resize_after_id is None:
                self._col_resize_after_id = self.after_idle(self._flush_col_resize)

    def _flush_col_resize(self) -> None:
        """
        Summary:
            after_idle で予約された列幅リサイズおよび Canvas ジオメトリ更新を反映します。
        Description:
            保留中の列インデックスに対して columnconfigure(minsize, weight) と update_idletasks() を実行し、
            Canvas ジオメトリを同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._col_resize_after_id = None
        col_idx: int = self._col_resize_pending_col
        if col_idx < 0:
            return
        self._col_resize_pending_col = -1
        try:
            if not self.winfo_exists() or not self._frm_grid.winfo_exists():
                return
        except tk.TclError:
            return
        self._frm_grid.columnconfigure(
            col_idx,
            minsize=self._col_widths[col_idx],
            weight=self._col_weights[col_idx],
        )
        self._frm_grid.update_idletasks()
        self._sync_canvas_geometry()

    def _cancel_col_resize_job(self) -> None:
        """
        Summary:
            予約済みの列幅リサイズ after_idle ジョブを安全にキャンセルします。
        Description:
            _col_resize_after_id が設定されている場合に after_cancel() を実行して None へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._col_resize_after_id is not None:
            try:
                self.after_cancel(self._col_resize_after_id)
            except tk.TclError:
                pass
            self._col_resize_after_id = None

    def _on_col_resize_release(self, _event: Any = None) -> None:
        """
        Summary:
            列幅リサイズドラッグ終了時の保留反映・状態クリアと scrollregion 再同期を行います。
        Description:
            予約中の after_idle ジョブをキャンセルし、未反映の列幅変更があれば即時 _flush_col_resize() を実行した上で、
            リサイズ対象インデックスを初期化して Canvas ジオメトリを確定させます。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_col_resize_job()
        if self._col_resize_pending_col >= 0:
            self._flush_col_resize()
        self._resize_col_idx = -1
        self._sync_canvas_geometry()

    def _cancel_configure_sync_job(self) -> None:
        """
        Summary:
            予約済みの Configure ジオメトリ同期 after_idle ジョブを安全にキャンセルします。
        Description:
            _configure_sync_after_id が設定されている場合に after_cancel() を実行して None へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._configure_sync_after_id is not None:
            try:
                self.after_cancel(self._configure_sync_after_id)
            except tk.TclError:
                pass
            self._configure_sync_after_id = None

    def _on_destroy(self, event: Any = None) -> None:
        """
        Summary:
            ウィジェット破棄時に予約済みの列幅リサイズおよび Configure 同期ジョブをキャンセルします。
        Description:
            自身の破棄イベント時に _cancel_col_resize_job() および _cancel_configure_sync_job() を呼び出して
            未実行ジョブと保留状態の後始末を行います。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and event.widget is not self:
            return
        self._cancel_col_resize_job()
        self._cancel_configure_sync_job()
        self._col_resize_pending_col = -1
        self._configure_notify_parent = False

    def _calc_drop_index(self, y_root: int) -> int:
        """
        Summary:
            カーソルY座標から行間の挿入ギャップインデックスを算出します。
        Description:
            展開中の子グリッド領域を含む各行ブロック全体の中央Y座標と y_root を比較し、
            0〜len(rows) の挿入インデックスを返却します。
        Args:
            y_root: int - カーソルのスクリーンY座標。
        Returns:
            int - 挿入ギャップインデックス（0〜len(rows)）。
        """
        for idx, current_row in enumerate(self.rows):
            if y_root < current_row.get_block_center_rooty():
                return idx
        return len(self.rows)

    def _show_drop_indicator(self, target_index: int) -> None:
        """
        Summary:
            ドロップ挿入位置インジケータを指定ギャップ座標へ表示します。
        Description:
            現在テーマのアクセント色を背景に持つ2pxラインをグリッド幅いっぱいに place 配置し、
            展開中の子グリッド行も含めた行ブロック上下端を基準に最前面へ表示します。
        Args:
            target_index: int - 挿入ギャップインデックス（0〜len(rows)）。
        Returns:
            None - 戻り値なし。
        """
        if not self.rows:
            return
        self._frm_drop_indicator.configure(background=get_accent_color())
        grid_w: int = self._frm_grid.winfo_width()
        if target_index < len(self.rows):
            y_pos: int = max(0, self.rows[target_index].get_block_top_y() - 1)
        else:
            y_pos = max(0, self.rows[-1].get_block_bottom_y() - 1)
        self._frm_drop_indicator.place(x=0, y=y_pos, width=grid_w, height=2)
        self._frm_drop_indicator.lift()

    def _reset_drag_state(self) -> None:
        """
        Summary:
            ドラッグ＆ドロップ並び替えの状態およびインジケータ表示を初期化します。
        Description:
            ドロップ位置インジケータを非表示にし、カーソルを通常状態へ戻して管理属性をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_row = None
        self._drag_start_y = 0
        self._is_dragging = False
        self._drag_target_index = -1
        try:
            if self._frm_drop_indicator.winfo_exists():
                self._frm_drop_indicator.place_forget()
            if self._frm_grid.winfo_exists():
                self._frm_grid.configure(cursor="")
        except tk.TclError:
            pass
    #endregion


class FwsViewComponentChatTemplateFormGrid(FwsViewComponentChatTemplateGridBase):
    """
    Summary:
        固定行・異種項目混在型の宣言型汎用フォームグリッドクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、FwsChatTemplateFormFieldSpec の並びから
        「項目名 | 内容」または「項目名 | 内容 | 操作」構成のフォームグリッド
        （追加ボタン非表示・ハンドルなし・allow_empty=False）をサブクラス定義なしで構築・データ入出力します。
    """

    COL_HANDLE: int = -1
    """int - 並び替えハンドル列インデックス（非表示）"""
    COL_NO: int = -1
    """int - No列インデックス（非表示）"""
    COL_LABEL: int = 0
    """int - 項目名列インデックス"""
    COL_INPUT: int = 1
    """int - 内容入力列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("項目名", "内容")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 1)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset()
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        fields: Sequence[FwsChatTemplateFormFieldSpec],
        title_text: str = "",
        initial_col_widths: tuple[int, ...] = fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS,
        min_col_widths: tuple[int, ...] = fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS,
        has_action_col: bool | None = None,
        on_change: Callable[[], None] | None = None,
        on_field_change: Callable[[str], None] | None = None,
        on_bind_select: Callable[[tk.Misc], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し・追加ボタン非表示・0件不可設定で基底グリッドを初期化し、
            has_action_col（None時は fields の action_label 有無で自動判定）に応じて
            2列構成または3列構成（操作列あり）の列設定・列幅・フィールド変更通知および
            フォーム項目定義シーケンスを保持します。
        Args:
            parent: Any - 親ウィジェット。
            fields: Sequence[FwsChatTemplateFormFieldSpec] - フォーム項目定義シーケンス。
            title_text: str - 見出し文字列（デフォルト ""）。
            initial_col_widths: tuple[int, ...] - 初期列幅（デフォルト (54, 260)）。
            min_col_widths: tuple[int, ...] - 最小列幅（デフォルト (50, 120)）。
            has_action_col: bool | None - 3列目（操作列）を表示するか（None時は action_label 有無で自動判定）。
            on_change: Callable[[], None] | None - 入力変更通知コールバック（省略時は None）。
            on_field_change: Callable[[str], None] | None - 変更されたフィールドキーを通知するコールバック（省略時は None）。
            on_bind_select: Callable[[tk.Misc], None] | None - 選択イベント再帰バインド関数（省略時は None）。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text=title_text,
            add_button_text="",
            allow_empty=False,
            show_add_button=False,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._on_field_change: Callable[[str], None] | None = on_field_change
        """Callable[[str], None] | None - フィールド単位入力変更通知コールバック"""
        self._fields: tuple[FwsChatTemplateFormFieldSpec, ...] = tuple(fields)
        """tuple[FwsChatTemplateFormFieldSpec, ...] - フォーム項目定義タプル"""
        resolved_has_action_col: bool = (
            any(field.action_label for field in self._fields)
            if has_action_col is None
            else bool(has_action_col)
        )
        self._has_action_col: bool = resolved_has_action_col
        """bool - 操作列（3列目）を表示する場合は True"""

        if self._has_action_col:
            self.HEADER_TITLES = ("項目名", "内容", "操作")
            self.COL_WEIGHTS = (0, 1, 0)
            self.CENTER_HEADER_COLS = frozenset({2})
            # 2列用の幅設定が渡された場合も操作列（3列目）の幅を自動補完して破綻を防ぐ
            if len(initial_col_widths) == 2:
                if tuple(initial_col_widths) == fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS:
                    self.INITIAL_COL_WIDTHS = fws_const_chat_template.GRID_FORM_ACTION_INITIAL_COL_WIDTHS
                else:
                    self.INITIAL_COL_WIDTHS = (
                        initial_col_widths[0],
                        initial_col_widths[1],
                        fws_const_chat_template.GRID_COL_WIDTH_DELETE,
                    )
            else:
                self.INITIAL_COL_WIDTHS = tuple(initial_col_widths)

            if len(min_col_widths) == 2:
                if tuple(min_col_widths) == fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS:
                    self.MIN_COL_WIDTHS = fws_const_chat_template.GRID_FORM_ACTION_MIN_COL_WIDTHS
                else:
                    self.MIN_COL_WIDTHS = (
                        min_col_widths[0],
                        min_col_widths[1],
                        fws_const_chat_template.GRID_COL_MIN_WIDTH_DELETE,
                    )
            else:
                self.MIN_COL_WIDTHS = tuple(min_col_widths)
        else:
            self.INITIAL_COL_WIDTHS = tuple(initial_col_widths)
            self.MIN_COL_WIDTHS = tuple(min_col_widths)

        self._col_widths = list(self.INITIAL_COL_WIDTHS)
        self._col_weights = list(self.COL_WEIGHTS)
    #endregion

    #region Public Methods
    def build_ui(self, initial_data: Sequence[dict[str, Any]] | None = None) -> None:
        """
        Summary:
            定義されたフィールドシーケンスに基づき固定フォーム行群を構築します。
        Description:
            各 FwsChatTemplateFormFieldSpec を {"_spec": spec} として基底の build_ui() へ渡し、
            固定行群を構築します。
        Args:
            initial_data: Sequence[dict[str, Any]] | None - 基底シグネチャ互換引数（本クラスでは未使用）。
        Returns:
            None - 戻り値なし。
        """
        spec_items: list[dict[str, Any]] = [{"_spec": spec} for spec in self._fields]
        super().build_ui(initial_data=spec_items)

    def notify_field_change(self, field_key: str) -> None:
        """
        Summary:
            指定フィールドの入力変更をフィールド別コールバックおよびグリッド全体通知へ伝播します。
        Description:
            on_field_change が設定されている場合に field_key を渡して呼び出し、
            続けて notify_change() を1回呼び出します。
        Args:
            field_key: str - 変更が発生したフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if self._on_field_change is not None:
            self._on_field_change(field_key)
        self.notify_change()

    def get_form_data(self) -> dict[str, Any]:
        """
        Summary:
            データ入力対象フォーム行の現在値をフラットな辞書として取得します。
        Description:
            rows のうち has_data_value が True の行（entry / text / check）のみを走査し、
            各行の field_key と現在入力値を {field_key: value} 形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - フィールドキー別の現在入力値辞書。
        """
        return {
            row.field_key: row.get_value()
            for row in self.rows
            if row.has_data_value
        }

    def set_form_data(self, data: Mapping[str, Any]) -> None:
        """
        Summary:
            フラットな辞書データから各データ入力対象行へ値を設定または初期値へ復元します。
        Description:
            rows のうち has_data_value が True の行のみを走査し、row.field_key が data に含まれる場合は
            row.set_value() を反映し、含まれない場合（新規時・未保存キー）は row.clear_values() を呼んで
            default_value へ戻します。
        Args:
            data: Mapping[str, Any] - 復元対象のフィールドキー別値マッピング。
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            if not row.has_data_value:
                continue
            if row.field_key in data:
                row.set_value(data[row.field_key])
            else:
                row.clear_values()

    def get_custom_container(self, key: str) -> ttk.Frame:
        """
        Summary:
            指定キーに対応する custom フィールド行のコンテナフレームを取得します。
        Description:
            rows から field_key == key かつ custom_container が存在する行を検索して返却します。
            該当しない場合は KeyError を送出します。
        Args:
            key: str - 取得対象の custom フィールドキー名。
        Returns:
            ttk.Frame - custom 行の配置用コンテナフレーム。
        """
        for row in self.rows:
            if row.field_key == key and row.custom_container is not None:
                return row.custom_container
        raise KeyError(key)

    def has_field(self, key: str) -> bool:
        """
        Summary:
            指定キーのフィールドを保持しているかを判定します。
        Description:
            rows 内に field_key == key の行が存在するかを返却します。
        Args:
            key: str - 判定対象のフィールドキー名。
        Returns:
            bool - 指定キーのフィールドを保持している場合は True。
        """
        return any(row.field_key == key for row in self.rows)

    def get_field_value(self, key: str) -> Any:
        """
        Summary:
            指定キーに対応するフォーム行の現在値を取得します。
        Description:
            rows から field_key == key に一致する行を検索して get_value() を返却します。
            該当キーが存在しない場合は KeyError を送出します。
        Args:
            key: str - 取得対象のフィールドキー名。
        Returns:
            Any - 指定フィールドの現在入力値。
        """
        for row in self.rows:
            if row.field_key == key:
                return row.get_value()
        raise KeyError(key)

    def set_field_value(self, key: str, value: Any) -> None:
        """
        Summary:
            指定キーに対応するフォーム行へ値を設定します。
        Description:
            rows から field_key == key に一致する行を検索して set_value(value) を呼び出します。
            該当キーが存在しない場合は KeyError を送出します。
        Args:
            key: str - 設定対象のフィールドキー名。
            value: Any - 設定する値。
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            if row.field_key == key:
                row.set_value(value)
                return
        raise KeyError(key)

    def set_field_disabled(self, key: str, is_disabled: bool) -> None:
        """
        Summary:
            指定キーに対応するフォーム行の活性/非活性状態を切り替えます。
        Description:
            rows から field_key == key に一致する行を検索して row.set_disabled(is_disabled) を呼び出し、
            テーマ配色を再適用します。該当キーが存在しない場合は KeyError を送出します。
        Args:
            key: str - 対象フィールドキー名。
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            if row.field_key == key:
                row.set_disabled(is_disabled)
                fws_gui_util_style.apply_widget_theme(self)
                return
        raise KeyError(key)

    def clear_rows(self) -> None:
        """
        Summary:
            全フォーム行の入力値を初期値（default_value）へ安全にクリアします。
        Description:
            固定行構成（_fields）を維持したままドラッグ状態をリセットし、
            全行の clear_values() を呼び出して入力値のみを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        for row in self.rows:
            row.clear_values()

    def set_data(self, data_list: Sequence[dict[str, Any]]) -> None:
        """
        Summary:
            データリストに基づき全フォーム行の入力値を更新します。
        Description:
            固定行構成を維持したまま全行の入力値をクリアし、data_list が非空の場合は
            各要素のキーと値を統合して set_form_data() へ反映します。
        Args:
            data_list: Sequence[dict[str, Any]] - 設定する行データ辞書のシーケンス。
        Returns:
            None - 戻り値なし。
        """
        self.clear_rows()
        if not data_list:
            return
        merged: dict[str, Any] = {}
        for item_data in data_list:
            merged.update(item_data)
        self.set_form_data(merged)
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateFormRow:
        """
        Summary:
            項目定義に対応するフォーム行インスタンスを生成します。
        Description:
            item_data["_spec"] の FwsChatTemplateFormFieldSpec と操作列表示フラグを渡して
            FwsViewComponentChatTemplateFormRow を生成・返却します。
        Args:
            item_data: dict[str, Any] | None - {"_spec": FwsChatTemplateFormFieldSpec} を含む辞書。
        Returns:
            FwsViewComponentChatTemplateFormRow - 生成されたフォーム行インスタンス。
        """
        field_spec: FwsChatTemplateFormFieldSpec = (item_data or {})["_spec"]
        return FwsViewComponentChatTemplateFormRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            field_spec=field_spec,
            has_action_col=self._has_action_col,
        )
    #endregion


class FwsViewComponentChatTemplateTableGrid(FwsViewComponentChatTemplateGridBase):
    """
    Summary:
        動的明細行の追加・削除・並び替えに対応した宣言型汎用テーブルグリッドクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、FwsChatTemplateTableColumnSpec の並びから
        列構成・幅・伸縮比率・ヘッダ揃えを動的に導出し、サブクラス定義なしで明細テーブルを構築します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        columns: Sequence[FwsChatTemplateTableColumnSpec],
        title_text: str = "",
        add_button_text: str = "行追加",
        allow_empty: bool = False,
        show_add_button: bool = True,
        on_change: Callable[[], None] | None = None,
        on_bind_select: Callable[[tk.Misc], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを初期化した上で、columns からハンドル列・No列インデックス・
            ヘッダタイトル・初期列幅・最小列幅・伸縮比率・中央揃え列集合を動的に導出します。
        Args:
            parent: Any - 親ウィジェット。
            columns: Sequence[FwsChatTemplateTableColumnSpec] - テーブル列定義シーケンス。
            title_text: str - 見出し文字列（デフォルト ""）。
            add_button_text: str - 追加ボタン文言（デフォルト "行追加"）。
            allow_empty: bool - 0件許容フラグ（デフォルト False）。
            show_add_button: bool - 追加ボタン表示フラグ（デフォルト True）。
            on_change: Callable[[], None] | None - 入力変更通知コールバック（省略時は None）。
            on_bind_select: Callable[[tk.Misc], None] | None - 選択イベント再帰バインド関数（省略時は None）。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text=title_text,
            add_button_text=add_button_text,
            allow_empty=allow_empty,
            show_add_button=show_add_button,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._columns: tuple[FwsChatTemplateTableColumnSpec, ...] = tuple(columns)
        """tuple[FwsChatTemplateTableColumnSpec, ...] - テーブル列定義タプル"""
        self.COL_HANDLE: int = next(
            (idx for idx, col in enumerate(self._columns) if col.kind == "handle"),
            -1,
        )
        """int - 並び替えハンドル列インデックス"""
        self.COL_NO: int = next(
            (idx for idx, col in enumerate(self._columns) if col.kind == "no"),
            -1,
        )
        """int - No列インデックス"""
        self.HEADER_TITLES: tuple[str, ...] = tuple(
            col.title or ("操作" if col.kind == "delete" else "")
            for col in self._columns
        )
        """tuple[str, ...] - 各列のヘッダ表示文字列"""
        self.INITIAL_COL_WIDTHS: tuple[int, ...] = tuple(col.initial_width for col in self._columns)
        """tuple[int, ...] - 各列の初期幅（ピクセル）"""
        self.MIN_COL_WIDTHS: tuple[int, ...] = tuple(col.min_width for col in self._columns)
        """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
        self.COL_WEIGHTS: tuple[int, ...] = tuple(col.weight for col in self._columns)
        """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
        self.CENTER_HEADER_COLS: frozenset[int] = frozenset(
            idx for idx, col in enumerate(self._columns) if col.center_header
        )
        """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""
        self._col_widths = list(self.INITIAL_COL_WIDTHS)
        self._col_weights = list(self.COL_WEIGHTS)
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateTableRow:
        """
        Summary:
            列定義に対応する汎用テーブル明細行インスタンスを生成します。
        Description:
            self._columns を渡して FwsViewComponentChatTemplateTableRow を生成・返却します。
        Args:
            item_data: dict[str, Any] | None - 初期行データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateTableRow - 生成されたテーブル明細行インスタンス。
        """
        return FwsViewComponentChatTemplateTableRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            columns=self._columns,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateGridRowBase:
    """
    Summary:
        共通グリッド明細行基底クラス。
    Description:
        共通列（「⠿」D&Dハンドル、No連番、削除ボタン）および入力セル（ttk.Entry / 曖昧検索付き ttk.Combobox /
        展開トグルボタン）の生成・状態更新・削除通知・展開可能子グリッド行（frm_child_row）の
        2行占有配置・開閉切替・ブロック座標算出・テーマ伝播・破棄を一元管理します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsViewComponentChatTemplateGridBase,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親グリッドフレーム参照、親グリッドコンポーネント参照、初期データ辞書、セルリスト、
            および子グリッド展開管理属性を初期化します。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsViewComponentChatTemplateGridBase - 所属するグリッドコンポーネント。
            initial_data: dict[str, Any] | None - 行に設定する初期データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self._grid_parent: ttk.Frame = grid_parent
        """ttk.Frame - セル配置先の親グリッド本体フレーム"""
        self._grid_component: FwsViewComponentChatTemplateGridBase = grid_component
        """FwsViewComponentChatTemplateGridBase - 所属するグリッドコンポーネント"""
        self._initial_data: dict[str, Any] = dict(initial_data) if initial_data else {}
        """dict[str, Any] - 行構築時に設定する初期データ辞書"""
        self.cell_frames: list[ttk.Frame] = []
        """list[ttk.Frame] - 全列分のセルフレームリスト"""
        self._lbl_handle: ttk.Label | None = None
        """ttk.Label | None - ドラッグ並び替え用「⠿」ハンドルラベル"""
        self._lbl_no: ttk.Label | None = None
        """ttk.Label | None - No表示ラベル"""
        self._btn_delete: ttk.Button | None = None
        """ttk.Button | None - 行削除ボタン"""
        self._stripe_labels: list[ttk.Label] = []
        """list[ttk.Label] - ストライプ配色連動対象のデータラベルリスト"""
        self._readonly_widgets: list[ttk.Entry | ttk.Combobox] = []
        """list[ttk.Entry | ttk.Combobox] - 活性復帰時に readonly を維持するウィジェットリスト"""
        self._is_even: bool = True
        """bool - 現在の行が偶数インデックス行であるかのフラグ"""
        self.frm_child_row: ttk.Frame | None = None
        """ttk.Frame | None - 直下に配置する展開用子グリッド行フレーム"""
        self._child_grid: FwsViewComponentChatTemplateGridBase | None = None
        """FwsViewComponentChatTemplateGridBase | None - 展開用子グリッドインスタンス"""
        self._btn_expand: ttk.Button | None = None
        """ttk.Button | None - 子グリッド開閉トグルボタン"""
        self._is_expanded: bool = False
        """bool - 子グリッドの展開状態フラグ"""
        self._grips: list[fws_gui_wgt_resize_grip.FwsResizeGrip] = []
        """list[FwsResizeGrip] - 行内テキスト用リサイズグリップ一覧"""
        self._text_wrap_frames: list[ttk.Frame] = []
        """list[ttk.Frame] - リサイズグリップ付きテキスト内包フレーム一覧"""
        self._grip_sync_after_id: str | None = None
        """str | None - グリップドラッグ時ジオメトリ追従用 after_idle ジョブID"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全列セルフレームおよび内部ウィジェットを構築します。
        Description:
            各サブクラスでオーバーライドし、行の全セルおよび必要に応じて直下の子グリッドを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raise NotImplementedError

    def apply_row_state(self, row_index: int, is_even: bool) -> None:
        """
        Summary:
            行番号・ストライプ配色およびグリッド配置（子行持つ場合は2行占有）を同期します。
        Description:
            No列を 1 始まりの連番文字列へ更新し、全列セルフレームのスタイル設定・grid 再配置を行います。
            展開用子グリッドを保持する場合はメイン行直下に全列横断で frm_child_row を配置し、
            折りたたみ時は grid_remove() します。
        Args:
            row_index: int - 0始まりの明細行インデックス。
            is_even: bool - 偶数インデックス行の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._is_even = is_even
        if self._lbl_no is not None:
            self._lbl_no.configure(text=str(row_index + 1))

        frame_style: str = (
            "TargetDeviceGridCellEven.TFrame"
            if is_even
            else "TargetDeviceGridCellOdd.TFrame"
        )
        label_style: str = (
            "TargetDeviceGridCellEven.TLabel"
            if is_even
            else "TargetDeviceGridCellOdd.TLabel"
        )

        # 子グリッド展開行を持つ場合は1データ行につきメイン行＋展開行の2行を占有配置する
        grid_row: int = (1 + (row_index * 2)) if self.frm_child_row is not None else (1 + row_index)
        for col_idx, frm_cell in enumerate(self.cell_frames):
            frm_cell.configure(style=frame_style)
            frm_cell.grid(
                row=grid_row,
                column=col_idx,
                sticky=tk.NSEW,
                padx=(0, 1),
                pady=(0, 1),
            )

        if self._lbl_no is not None:
            self._lbl_no.configure(style=label_style)
        if self._lbl_handle is not None:
            self._lbl_handle.configure(style=label_style)
        for lbl_stripe in self._stripe_labels:
            lbl_stripe.configure(style=label_style)
        self._apply_extra_row_style(is_even=is_even)

        if self.frm_child_row is not None and self._child_grid is not None:
            child_grid_row: int = grid_row + 1
            self.frm_child_row.configure(style=frame_style)
            self._child_grid.apply_parent_stripe(is_even=is_even)
            self.frm_child_row.grid(
                row=child_grid_row,
                column=0,
                columnspan=len(self._grid_component.INITIAL_COL_WIDTHS),
                sticky=tk.NSEW,
                padx=(0, 1),
                pady=(0, 1),
            )
            # 折りたたみ時は grid_remove() で columnspan 等の配置情報を保持したまま非表示化
            if not self._is_expanded:
                self.frm_child_row.grid_remove()

    def get_block_top_y(self) -> int:
        """
        Summary:
            グリッドフレーム内におけるこの行ブロックの上端Y座標を取得します。
        Description:
            メインセル行先頭セルの winfo_y() を返却します。
        Args:
            なし
        Returns:
            int - 行ブロックの上端Y座標（ピクセル）。
        """
        return self.cell_frames[0].winfo_y()

    def get_block_bottom_y(self) -> int:
        """
        Summary:
            グリッドフレーム内におけるこの行ブロックの下端Y座標を取得します。
        Description:
            子グリッド展開時は frm_child_row の下端Y座標、それ以外はメインセル行の下端Y座標を返却します。
        Args:
            なし
        Returns:
            int - 行ブロックの下端Y座標（ピクセル）。
        """
        if self._is_expanded and self.frm_child_row is not None:
            return self.frm_child_row.winfo_y() + self.frm_child_row.winfo_height()
        first_cell: ttk.Frame = self.cell_frames[0]
        return first_cell.winfo_y() + first_cell.winfo_height()

    def get_block_center_rooty(self) -> int:
        """
        Summary:
            展開中子グリッド領域を含むこの行ブロック全体のスクリーン中央Y座標を取得します。
        Description:
            メインセル行上端からブロック下端（展開時は frm_child_row 下端）までの中央Y座標を返却します。
        Args:
            なし
        Returns:
            int - 行ブロック全体のスクリーン中央Y座標（ピクセル）。
        """
        first_cell: ttk.Frame = self.cell_frames[0]
        top_rooty: int = first_cell.winfo_rooty()
        # 展開中は子グリッド行も含めたブロック全体の中央を基準にしてドロップ判定する
        if self._is_expanded and self.frm_child_row is not None:
            bottom_rooty: int = self.frm_child_row.winfo_rooty() + self.frm_child_row.winfo_height()
        else:
            bottom_rooty = top_rooty + first_cell.winfo_height()
        return (top_rooty + bottom_rooty) // 2

    def refresh_theme(self) -> None:
        """
        Summary:
            行内セルの tk ウィジェットおよび配下子グリッドへ現在テーマ配色を同期します。
        Description:
            各セルフレーム配下（tk.Text 等）へ apply_widget_theme() を適用し、
            _child_grid が存在する場合は _refresh_theme_colors() を呼び出して二重バッチ実行を防ぎつつ配色のみ伝播します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for frm_cell in self.cell_frames:
            fws_gui_util_style.apply_widget_theme(frm_cell)
        if self._child_grid is not None:
            # 親側で一括ジオメトリ同期するため、子グリッドへは配色更新のみを伝播し二重同期を防ぐ
            self._child_grid._refresh_theme_colors()

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            行内の全セル・ハンドル・子グリッドの活性/非活性状態を切り替えます。
        Description:
            各セルフレーム配下の対象ウィジェットを再帰的に切り替え、活性復帰時は _readonly_widgets を
            readonly へ復元します。ドラッグハンドルが存在する場合はカーソルを切り替え、
            子グリッドへの伝播および追加状態フック（_apply_extra_disabled_state）を呼び出します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        for frm_cell in self.cell_frames:
            self._set_widget_disabled_recursive(frm_cell, is_disabled)
        # 一括活性復帰で normal に戻った readonly 指定ウィジェットを保護状態へ戻す
        if not is_disabled:
            for readonly_widget in self._readonly_widgets:
                readonly_widget.configure(state="readonly")
        if self._lbl_handle is not None:
            self._lbl_handle.configure(cursor="" if is_disabled else "fleur")
        if self._child_grid is not None:
            self._child_grid.set_disabled(is_disabled)
        self._apply_extra_disabled_state(is_disabled)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            行内の入力データを辞書として取得します。
        Description:
            各サブクラスでオーバーライドし、配下の子グリッドデータを含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 行入力データ辞書。
        """
        raise NotImplementedError

    def clear_values(self) -> None:
        """
        Summary:
            行内の全入力項目および子グリッドを初期状態へクリアします。
        Description:
            各サブクラスでオーバーライドして入力項目をブランク化し、子グリッドが存在する場合は clear_rows() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raise NotImplementedError

    def destroy_widgets(self) -> None:
        """
        Summary:
            この行に属する予約済みグリップジョブを停止し、全セルフレーム・子展開フレームを破棄します。
        Description:
            未実行のグリップジオメトリ追従 after_idle ジョブをキャンセルし、グリップおよび内包フレームリストをクリアした後、
            全セルフレームおよび frm_child_row（存在する場合）を破棄して管理リストをクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cancel_grip_sync_job()
        self._grips.clear()
        self._text_wrap_frames.clear()
        for frm_cell in self.cell_frames:
            frm_cell.destroy()
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()
        if self.frm_child_row is not None:
            self.frm_child_row.destroy()
    #endregion

    #region Private Methods
    def _create_cell_frame(self) -> ttk.Frame:
        """
        Summary:
            1セル分のベースフレームを生成して cell_frames へ登録します。
        Description:
            初期スタイル TargetDeviceGridCellEven.TFrame で ttk.Frame を生成しリストに追加して返却します。
        Args:
            なし
        Returns:
            ttk.Frame - 生成されたセルフレーム。
        """
        frm_cell: ttk.Frame = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self.cell_frames.append(frm_cell)
        return frm_cell

    def _create_handle_cell(self, frm_cell: ttk.Frame) -> None:
        """
        Summary:
            並び替え用「⠿」ハンドルラベルを構築し D&D イベントをバインドします。
        Description:
            中央揃え・fleur カーソルでラベルを配置し、親グリッドのドラッグハンドラを接続します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
        Returns:
            None - 戻り値なし。
        """
        self._lbl_handle = ttk.Label(
            frm_cell,
            text="⠿",
            style="TargetDeviceGridCellEven.TLabel",
            width=1,
            anchor=tk.CENTER,
            cursor="fleur",
        )
        self._lbl_handle.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        self._lbl_handle.bind(
            "<ButtonPress-1>",
            partial(self._grid_component.on_row_drag_press, self),
            add="+",
        )
        self._lbl_handle.bind(
            "<B1-Motion>",
            partial(self._grid_component.on_row_drag_motion, self),
            add="+",
        )
        self._lbl_handle.bind(
            "<ButtonRelease-1>",
            partial(self._grid_component.on_row_drag_release, self),
            add="+",
        )

    def _create_no_cell(self, frm_cell: ttk.Frame) -> None:
        """
        Summary:
            連番表示用の No ラベルを構築します。
        Description:
            width=1・中央揃えで ttk.Label を配置します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
        Returns:
            None - 戻り値なし。
        """
        self._lbl_no = ttk.Label(
            frm_cell,
            text="",
            style="TargetDeviceGridCellEven.TLabel",
            width=1,
            anchor=tk.CENTER,
        )
        self._lbl_no.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

    def _create_delete_cell(self, frm_cell: ttk.Frame) -> None:
        """
        Summary:
            行削除ボタンを構築し削除ハンドラを接続します。
        Description:
            TargetDeviceGridButton.TButton スタイル・width=1 で削除ボタンを配置します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
        Returns:
            None - 戻り値なし。
        """
        self._btn_delete = ttk.Button(
            frm_cell,
            text="削除",
            width=1,
            style="TargetDeviceGridButton.TButton",
            command=self._on_delete_click,
        )
        self._btn_delete.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)

    def _create_toggle_button_cell(
        self,
        frm_cell: ttk.Frame,
        command: Callable[[], None],
    ) -> ttk.Button:
        """
        Summary:
            子グリッド開閉用の「▶」トグルボタンを構築します。
        Description:
            TargetDeviceGridButton.TButton スタイル・width=1 でトグルボタンを生成し、_btn_expand として保持します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            command: Callable[[], None] - ボタン押下時に呼び出すコールバック関数。
        Returns:
            ttk.Button - 生成されたトグルボタン。
        """
        btn_toggle: ttk.Button = ttk.Button(
            frm_cell,
            text="▶",
            width=1,
            style="TargetDeviceGridButton.TButton",
            command=command,
        )
        btn_toggle.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)
        self._btn_expand = btn_toggle
        return btn_toggle

    def _create_entry_cell(self, frm_cell: ttk.Frame, is_readonly: bool = False) -> ttk.Entry:
        """
        Summary:
            常時表示の 1 行入力用 ttk.Entry をセル内に構築・配置します。
        Description:
            width=1 を指定し pack(fill=tk.BOTH, expand=True, padx=2, pady=1) でセル幅へ追従させます。
            is_readonly=True の場合は readonly 状態で生成し、活性復帰用リストへ登録します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            is_readonly: bool - 読み取り専用（選択・コピーのみ）とする場合は True（デフォルト False）。
        Returns:
            ttk.Entry - 生成された Entry ウィジェット。
        """
        state_val: str = "readonly" if is_readonly else "normal"
        ent_widget: ttk.Entry = ttk.Entry(frm_cell, width=1, state=state_val)
        ent_widget.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)
        if is_readonly:
            self._readonly_widgets.append(ent_widget)
        return ent_widget

    def _create_combobox_cell(
        self,
        frm_cell: ttk.Frame,
        candidates_provider: Callable[[], list[str]],
        on_selected: Callable[[], None] | None = None,
        on_key_release: Callable[[], None] | None = None,
        is_readonly: bool = False,
    ) -> ttk.Combobox:
        """
        Summary:
            常時表示の曖昧検索付き ttk.Combobox をセル内に構築・配置します。
        Description:
            width=1 で配置し、bind_combobox_search() による候補展開・曖昧検索を適用します。
            is_readonly=True の場合は readonly 状態で生成し、活性復帰用リストへ登録します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            candidates_provider: Callable[[], list[str]] - 候補リスト返却プロバイダ。
            on_selected: Callable[[], None] | None - 選択確定後コールバック（省略時は None）。
            on_key_release: Callable[[], None] | None - キーリリース絞り込み後コールバック（省略時は None）。
            is_readonly: bool - 読み取り専用とする場合は True（デフォルト False）。
        Returns:
            ttk.Combobox - 生成された Combobox ウィジェット。
        """
        state_val: str = "readonly" if is_readonly else "normal"
        cmb_widget: ttk.Combobox = ttk.Combobox(frm_cell, width=1, state=state_val)
        cmb_widget.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)
        bind_combobox_search(
            cmb_widget,
            candidates_provider,
            on_selected=on_selected,
            on_key_release=on_key_release,
        )
        if is_readonly:
            self._readonly_widgets.append(cmb_widget)
        return cmb_widget

    def _create_label_cell(
        self,
        frm_cell: ttk.Frame,
        text: str = "",
        anchor: str = tk.W,
    ) -> ttk.Label:
        """
        Summary:
            ストライプ配色連動のデータ表示用 ttk.Label をセル内に構築・配置します。
        Description:
            width=1 で配置し、_stripe_labels へ登録して行の偶数/奇数スタイルと非活性グレーアウトへ連動させます。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            text: str - ラベル初期表示文字列（デフォルト ""）。
            anchor: str - テキスト配置アンカー（デフォルト tk.W）。
        Returns:
            ttk.Label - 生成された Label ウィジェット。
        """
        lbl_cell: ttk.Label = ttk.Label(
            frm_cell,
            text=text,
            style="TargetDeviceGridCellEven.TLabel",
            width=1,
            anchor=anchor,
        )
        lbl_cell.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)
        self._stripe_labels.append(lbl_cell)
        return lbl_cell

    def _create_button_cell(
        self,
        frm_cell: ttk.Frame,
        text: str,
        command: Callable[[], None],
    ) -> ttk.Button:
        """
        Summary:
            コンパクトボタン（ttk.Button）をセル内に構築・配置します。
        Description:
            TargetDeviceGridButton.TButton スタイル・width=1 でセル幅へ追従配置します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            text: str - ボタン表示文字列。
            command: Callable[[], None] - ボタン押下時に呼び出すコールバック関数。
        Returns:
            ttk.Button - 生成された Button ウィジェット。
        """
        btn_cell: ttk.Button = ttk.Button(
            frm_cell,
            text=text,
            width=1,
            style="TargetDeviceGridButton.TButton",
            command=command,
        )
        btn_cell.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)
        return btn_cell

    def _mount_child_grid(
        self,
        child_grid: FwsViewComponentChatTemplateGridBase,
        initial_data: Sequence[dict[str, Any]] | None = None,
    ) -> None:
        """
        Summary:
            展開用フレーム（frm_child_row）に指定された子グリッドを構築・配置します。
        Description:
            子グリッドの build_ui(initial_data=...) を実行し、frm_child_row 内に
            padx=(6, 6), pady=(3, 4) で配置します。
        Args:
            child_grid: FwsViewComponentChatTemplateGridBase - frm_child_row に内包する子グリッドインスタンス。
            initial_data: Sequence[dict[str, Any]] | None - 子グリッドの初期データシーケンス（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self._child_grid = child_grid
        child_grid._set_parent_grid(self._grid_component)
        child_grid.build_ui(initial_data=initial_data)
        child_grid.pack(fill=tk.X, expand=True, padx=(6, 6), pady=(3, 4))

    def _toggle_child_grid(self) -> None:
        """
        Summary:
            直下子グリッドの展開/折りたたみを切り替え、親グリッドのジオメトリを同期します。
        Description:
            _is_expanded を反転し、トグルボタン文字（▶ / ▼）と frm_child_row の表示切替を行い、
            _grid_component.sync_geometry() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.frm_child_row is None or self._btn_expand is None:
            return
        self._is_expanded = not self._is_expanded
        if self._is_expanded:
            self._btn_expand.configure(text="▼")
            self.frm_child_row.grid()
        else:
            self._btn_expand.configure(text="▶")
            self.frm_child_row.grid_remove()
        self._grid_component.sync_geometry()

    def _set_widget_disabled_recursive(self, widget: tk.Misc, is_disabled: bool) -> None:
        """
        Summary:
            セル配下の通常ウィジェットを再帰走査して活性/非活性状態を切り替えます。
        Description:
            ネストされた FwsViewComponentChatTemplateGridBase および子グリッド開閉トグルボタン
            （_btn_expand）は走査対象外として状態を保護し、
            Entry, Combobox, Checkbutton, Button, tk.Text, Label の state を切り替えて子へ再帰適用します。
        Args:
            widget: tk.Misc - 走査対象ウィジェット。
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        # ネストされた子グリッド（個別管理）、リンク、開閉ボタンはロック状態保護のため再帰対象から除外
        if isinstance(widget, FwsViewComponentChatTemplateGridBase):
            return
        if isinstance(widget, fws_gui_wgt_hyperlink.FwsHyperlink):
            return
        if widget is self._btn_expand:
            return
        state_val: str = "disabled" if is_disabled else "normal"
        if isinstance(widget, (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Button, tk.Text, ttk.Label)):
            widget.configure(state=state_val)
        for child in widget.winfo_children():
            self._set_widget_disabled_recursive(child, is_disabled)

    def _create_text_grip_cell(
        self,
        frm_cell: ttk.Frame,
        initial_text: str,
        height: int = 3,
    ) -> tk.Text:
        """
        Summary:
            垂直スクロールバー・リサイズグリップ付き複数行テキストセルを構築・配置します。
        Description:
            内包フレーム（frm_text_wrap）へ height 行・width=1・wrap=tk.NONE・undo=True の tk.Text と
            垂直スクロールバー（ttk.Scrollbar）を grid 交差配置して双方向接続し、初期テキストを設定した上で
            直下に FwsResizeGrip を配置してドラッグ間引き・Release確定・Destroyキャンセルイベントを
            接続し、_text_wrap_frames と _grips へ登録します。FocusOut 変更通知は呼び出し側で接続します。
        Args:
            frm_cell: ttk.Frame - 配置先セルフレーム。
            initial_text: str - 初期表示文字列。
            height: int - 初期表示行数（デフォルト 3）。
        Returns:
            tk.Text - 生成された複数行テキストウィジェット本体。
        """
        frm_text_wrap: ttk.Frame = ttk.Frame(
            frm_cell,
            style="TargetDeviceGridCellEven.TFrame",
        )
        frm_text_wrap.pack(fill=tk.BOTH, expand=True, padx=2, pady=(1, 0))
        frm_text_wrap.rowconfigure(0, weight=1)
        frm_text_wrap.columnconfigure(0, weight=1)
        self._text_wrap_frames.append(frm_text_wrap)

        txt_widget: tk.Text = tk.Text(
            frm_text_wrap,
            height=height,
            width=1,
            wrap=tk.NONE,
            undo=True,
        )
        txt_widget.grid(row=0, column=0, sticky=tk.NSEW)
        scb_v: ttk.Scrollbar = ttk.Scrollbar(
            frm_text_wrap,
            orient=tk.VERTICAL,
            command=txt_widget.yview,
        )
        scb_v.grid(row=0, column=1, sticky=tk.NS)
        txt_widget.configure(yscrollcommand=scb_v.set)
        if initial_text:
            txt_widget.insert("1.0", initial_text)

        grp_widget: fws_gui_wgt_resize_grip.FwsResizeGrip = (
            fws_gui_wgt_resize_grip.FwsResizeGrip(
                frm_cell,
                target_widget=txt_widget,
            )
        )
        grp_widget.pack(fill=tk.X, padx=2, pady=(1, 1))
        grp_widget.bind("<B1-Motion>", self._on_grip_drag_motion, add="+")
        grp_widget.sep_grip.bind("<B1-Motion>", self._on_grip_drag_motion, add="+")
        grp_widget.bind("<ButtonRelease-1>", self._on_grip_drag_release, add="+")
        grp_widget.sep_grip.bind("<ButtonRelease-1>", self._on_grip_drag_release, add="+")
        grp_widget.bind("<Destroy>", self._on_grip_destroy, add="+")
        self._grips.append(grp_widget)
        return txt_widget

    def _apply_extra_row_style(self, is_even: bool) -> None:
        """
        Summary:
            保持する全リサイズグリップフレーム・テキスト内包フレームおよび追加要素のスタイルを行ストライプ配色と同期します。
        Description:
            偶数行・奇数行に応じて _grips および _text_wrap_frames 内の全フレームへ
            TargetDeviceGridCellEven.TFrame または Odd.TFrame を適用します。
            サブクラスで追加スタイル同期が必要な場合は継承して拡張します。
        Args:
            is_even: bool - 偶数インデックス行の場合は True。
        Returns:
            None - 戻り値なし。
        """
        frame_style: str = (
            "TargetDeviceGridCellEven.TFrame"
            if is_even
            else "TargetDeviceGridCellOdd.TFrame"
        )
        for grp_widget in self._grips:
            grp_widget.configure(style=frame_style)
        for frm_text_wrap in self._text_wrap_frames:
            frm_text_wrap.configure(style=frame_style)

    def _on_grip_drag_motion(self, _event: Any = None) -> None:
        """
        Summary:
            リサイズグリップドラッグ中の親グリッドジオメトリ追従更新を after_idle で間引き予約します。
        Description:
            未予約時のみ after_idle(self._flush_grip_geometry) を登録し、連続ドラッグ時の冗長な再計算を抑止します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if self._grip_sync_after_id is None and self._grips:
            self._grip_sync_after_id = self._grips[0].after_idle(self._flush_grip_geometry)

    def _flush_grip_geometry(self) -> None:
        """
        Summary:
            予約されたリサイズグリップ追従ジオメトリ同期を実行します。
        Description:
            ジョブIDをクリアし、保持するグリップウィジェットがすべて存在する場合のみ
            _grid_component.sync_geometry() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._grip_sync_after_id = None
        if not self._grips:
            return
        try:
            if not all(grp_widget.winfo_exists() for grp_widget in self._grips):
                return
        except tk.TclError:
            return
        self._grid_component.sync_geometry()

    def _on_grip_drag_release(self, _event: Any = None) -> None:
        """
        Summary:
            リサイズグリップドラッグ終了時に未実行ジョブをキャンセルし即時ジオメトリ同期を行います。
        Description:
            予約中の after_idle ジョブを破棄した上で _grid_component.sync_geometry() を即座に確定実行します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_grip_sync_job()
        self._grid_component.sync_geometry()

    def _on_grip_destroy(self, event: Any = None) -> None:
        """
        Summary:
            リサイズグリップ破棄時に予約済み after_idle ジョブをキャンセルします。
        Description:
            保持リスト内のグリップ自身の破棄イベント時のみ _cancel_grip_sync_job() を呼び出します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and event.widget not in self._grips:
            return
        self._cancel_grip_sync_job()

    def _cancel_grip_sync_job(self) -> None:
        """
        Summary:
            予約済みのグリップジオメトリ追従 after_idle ジョブを安全にキャンセルします。
        Description:
            _grip_sync_after_id が設定されている場合に after_cancel() を実行して None へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._grip_sync_after_id is not None:
            for grp_widget in self._grips:
                try:
                    grp_widget.after_cancel(self._grip_sync_after_id)
                    break
                except tk.TclError:
                    continue
            self._grip_sync_after_id = None

    def _apply_extra_disabled_state(self, is_disabled: bool) -> None:
        """
        Summary:
            サブクラス固有の追加非活性状態更新フックです。
        Description:
            必要に応じてサブクラスでオーバーライドし、行の活性/非活性切替に伴う固有ウィジェット状態を更新します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        return None

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時に親グリッドの行削除・クリア処理を呼び出します。
        Description:
            所属するグリッドコンポーネントの delete_row(self) へ処理を委譲します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._grid_component.delete_row(self)
    #endregion


class FwsViewComponentChatTemplateFormRow(FwsViewComponentChatTemplateGridRowBase):
    """
    Summary:
        汎用フォームグリッド（FwsViewComponentChatTemplateFormGrid）の1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、FwsChatTemplateFormFieldSpec に基づいて
        項目名ラベルセル・入力/表示セル（ttk.Entry / リサイズグリップ付き tk.Text / ttk.Checkbutton /
        ttk.Combobox / FwsHyperlink / custom ttk.Frame / ttk.Button）および
        任意の操作列ボタンセルを構築・管理します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsViewComponentChatTemplateFormGrid,
        field_spec: FwsChatTemplateFormFieldSpec,
        has_action_col: bool = False,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親フォームグリッド参照・フィールド定義・保存キー・操作列表示フラグおよび各種ウィジェット属性を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsViewComponentChatTemplateFormGrid - 親フォームグリッドコンポーネント。
            field_spec: FwsChatTemplateFormFieldSpec - この行の項目定義データクラス。
            has_action_col: bool - 3列目（操作列）を構築する場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
        )
        self._field_spec: FwsChatTemplateFormFieldSpec = field_spec
        """FwsChatTemplateFormFieldSpec - フォーム項目定義"""
        self.field_key: str = field_spec.key
        """str - セクション直下の state_data キー名"""
        self._has_action_col: bool = has_action_col
        """bool - 3列目（操作列）を構築する場合は True"""
        self._is_disabled: bool = False
        """bool - 行の非活性状態フラグ"""
        self._input_widget: (
            ttk.Entry
            | tk.Text
            | ttk.Checkbutton
            | ttk.Combobox
            | fws_gui_wgt_hyperlink.FwsHyperlink
            | ttk.Frame
            | ttk.Button
        )
        """ttk.Entry | tk.Text | ttk.Checkbutton | ttk.Combobox | FwsHyperlink | ttk.Frame | ttk.Button - 行内の主要ウィジェット"""
        self._chk_var: tk.BooleanVar | None = None
        """tk.BooleanVar | None - widget_type == "check" 時のチェック状態変数"""
        self._chk_widget: ttk.Checkbutton | None = None
        """ttk.Checkbutton | None - widget_type == "check" 時のチェックボタン"""
        self.custom_container: ttk.Frame | None = None
        """ttk.Frame | None - widget_type == "custom" 時の配置用コンテナフレーム"""
    #endregion

    #region Properties
    @property
    def has_data_value(self) -> bool:
        """
        Summary:
            この行が状態保存・復元対象のデータ値を持つフィールド種別かを返却します。
        Description:
            widget_type が entry / text / check / combo の場合は True、hyperlink / custom / button の場合は False を返却します。
        Returns:
            bool - 保存・復元対象フィールドの場合は True。
        """
        return self._field_spec.widget_type in ("entry", "text", "check", "combo")
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            項目名セル・項目種別に応じた内容セルおよび任意の操作列セルを構築します。
        Description:
            列0へ項目名ラベルセルを、列1へ entry / text / check / combo / hyperlink / custom / button セルを配置してイベントを接続し、
            has_action_col=True の場合は列2へ操作列セルフレーム（action_label 非空時はボタン）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()
        self._grips.clear()
        self._text_wrap_frames.clear()
        self._chk_var = None
        self._chk_widget = None
        self.custom_container = None

        frm_label_cell: ttk.Frame = self._create_cell_frame()
        self._create_label_cell(
            frm_label_cell,
            text=self._field_spec.label,
            anchor=tk.W,
        )

        frm_input_cell: ttk.Frame = self._create_cell_frame()
        default_val: Any = self._field_spec.default_value
        if self._field_spec.widget_type == "entry":
            ent_widget: ttk.Entry = self._create_entry_cell(frm_input_cell)
            default_str: str = "" if default_val is None else str(default_val)
            if default_str:
                ent_widget.insert(0, default_str)
            ent_widget.bind("<FocusOut>", self._on_input_change, add="+")
            self._input_widget = ent_widget
        elif self._field_spec.widget_type == "text":
            default_str = "" if default_val is None else str(default_val)
            txt_widget: tk.Text = self._create_text_grip_cell(
                frm_input_cell,
                initial_text=default_str,
                height=self._field_spec.height,
            )
            txt_widget.bind("<FocusOut>", self._on_input_change, add="+")
            self._input_widget = txt_widget
        elif self._field_spec.widget_type == "check":
            self._chk_var = tk.BooleanVar(value=self._to_bool(default_val))
            chk_widget: ttk.Checkbutton = ttk.Checkbutton(
                frm_input_cell,
                text=self._field_spec.check_text,
                variable=self._chk_var,
                command=self._on_input_change,
                style="TargetDeviceGridCellEven.TCheckbutton",
            )
            chk_widget.pack(anchor=tk.W, fill=tk.BOTH, expand=True, padx=4, pady=2)
            self._chk_widget = chk_widget
            self._input_widget = chk_widget
        elif self._field_spec.widget_type == "combo":
            cmb_widget: ttk.Combobox = self._create_combobox_cell(
                frm_input_cell,
                candidates_provider=self._get_combo_values,
                on_selected=self._on_input_change,
                is_readonly=self._field_spec.combo_readonly,
            )
            default_str = "" if default_val is None else str(default_val)
            if default_str:
                cmb_widget.set(default_str)
            if not self._field_spec.combo_readonly:
                cmb_widget.bind("<FocusOut>", self._on_input_change, add="+")
                cmb_widget.bind("<Return>", self._on_input_change, add="+")
            self._input_widget = cmb_widget
        elif self._field_spec.widget_type == "hyperlink":
            lnk_widget: fws_gui_wgt_hyperlink.FwsHyperlink = (
                fws_gui_wgt_hyperlink.FwsHyperlink(
                    frm_input_cell,
                    url=self._field_spec.url,
                    width=1,
                )
            )
            lnk_widget.set_callbacks(self._on_hyperlink_click)
            lnk_widget.pack(fill=tk.BOTH, expand=True, padx=2, pady=1)
            self._input_widget = lnk_widget
        elif self._field_spec.widget_type == "custom":
            frm_custom: ttk.Frame = ttk.Frame(
                frm_input_cell,
                style="TargetDeviceGridCellEven.TFrame",
            )
            frm_custom.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)
            self.custom_container = frm_custom
            self._input_widget = frm_custom
            if self._field_spec.on_custom_build is not None:
                self._field_spec.on_custom_build(frm_custom)
        elif self._field_spec.widget_type == "button":
            btn_widget: ttk.Button = ttk.Button(
                frm_input_cell,
                text=self._field_spec.button_text,
                style="TargetDeviceGridButton.TButton",
                command=self._on_button_field_click,
            )
            btn_widget.pack(side=tk.LEFT, padx=4, pady=2)
            self._input_widget = btn_widget
        else:
            raise ValueError(f"Unsupported widget_type: {self._field_spec.widget_type}")

        if self._has_action_col:
            frm_action_cell: ttk.Frame = self._create_cell_frame()
            if self._field_spec.action_label:
                self._create_button_cell(
                    frm_action_cell,
                    text=self._field_spec.action_label,
                    command=self._on_action_click,
                )

    def get_value(self) -> Any:
        """
        Summary:
            行内の入力ウィジェット現在値を取得します。
        Description:
            hyperlink / custom / button 時は空文字列を返却します。
            check の場合は bool、tk.Text の場合は入力テキスト全文（末尾改行・空白保持）、
            ttk.Combobox / ttk.Entry の場合は前後空白除去文字列を返却します。
        Args:
            なし
        Returns:
            Any - 入力値（bool または str）。
        """
        if not self.has_data_value:
            return ""
        if self._chk_var is not None:
            return bool(self._chk_var.get())
        if isinstance(self._input_widget, tk.Text):
            return self._input_widget.get("1.0", "end-1c")
        if isinstance(self._input_widget, ttk.Combobox):
            return self._input_widget.get().strip()
        if isinstance(self._input_widget, ttk.Entry):
            return self._input_widget.get().strip()
        return ""

    def set_value(self, val: Any) -> None:
        """
        Summary:
            行内の入力ウィジェットへ値を設定します。
        Description:
            hyperlink / custom / button 時は何もしません。
            check の場合は文字列表現も含めて bool 変換し BooleanVar へ反映します。
            entry / text / combo の場合は disabled 状態や readonly 状態中であっても一時 normal へ切り替えて値を設定し復元します
            （combo かつ読み取り専用かつ活性時は readonly へ復元）。
        Args:
            val: Any - 設定する値。
        Returns:
            None - 戻り値なし。
        """
        if not self.has_data_value:
            return
        if self._chk_var is not None:
            self._chk_var.set(self._to_bool(val))
            return
        text_val: str = "" if val is None else str(val)
        # disabled / readonly 中でもプログラムからの値設定を通すため一時 normal 化し、設定後に元状態へ復元
        prev_state: str = str(self._input_widget.cget("state"))
        if prev_state != "normal":
            self._input_widget.configure(state="normal")
        if isinstance(self._input_widget, tk.Text):
            self._input_widget.delete("1.0", tk.END)
            if text_val:
                self._input_widget.insert("1.0", text_val)
            if prev_state != "normal":
                self._input_widget.configure(state=prev_state)
        elif isinstance(self._input_widget, ttk.Combobox):
            self._input_widget.set(text_val)
            restore_state: str = (
                "readonly"
                if self._field_spec.combo_readonly and not self._is_disabled
                else prev_state
            )
            if restore_state != "normal":
                self._input_widget.configure(state=restore_state)
        elif isinstance(self._input_widget, ttk.Entry):
            self._input_widget.delete(0, tk.END)
            if text_val:
                self._input_widget.insert(0, text_val)
            if prev_state != "normal":
                self._input_widget.configure(state=prev_state)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            行内の入力データを {field_key: value} 形式の辞書として取得します。
        Description:
            基底抽象メソッド仕様に基づき、自身の field_key と get_value() を辞書化して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - {field_key: 入力値} の辞書。
        """
        return {self.field_key: self.get_value()}

    def clear_values(self) -> None:
        """
        Summary:
            行内の入力値をフィールド定義の初期値（default_value）へリセットします。
        Description:
            hyperlink / custom / button 時は何もしません。
            それ以外は set_value(self._field_spec.default_value) を呼び出して入力内容を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self.has_data_value:
            return
        self.set_value(self._field_spec.default_value)
    #endregion

    #region Private Methods
    @staticmethod
    def _to_bool(val: Any) -> bool:
        """
        Summary:
            任意の値をチェックボックス用の bool 値へ変換します。
        Description:
            文字列 "true" / "1" / "yes" / "on"（大文字小文字・前後空白無視）を含めて真偽値へ正規化します。
        Args:
            val: Any - 変換対象の値。
        Returns:
            bool - 正規化された真偽値。
        """
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.strip().lower() in ("true", "1", "yes", "on")
        return bool(val)

    def _apply_extra_row_style(self, is_even: bool) -> None:
        """
        Summary:
            グリップ・テキスト内包フレームに加え、チェックボックスおよび custom コンテナのストライプスタイルを同期します。
        Description:
            基底クラスの _apply_extra_row_style() を呼び出した上で、_chk_widget には
            TargetDeviceGridCellEven/Odd.TCheckbutton を、custom_container には
            TargetDeviceGridCellEven/Odd.TFrame を適用します。
        Args:
            is_even: bool - 偶数インデックス行の場合は True。
        Returns:
            None - 戻り値なし。
        """
        super()._apply_extra_row_style(is_even)
        if self._chk_widget is not None:
            check_style: str = (
                "TargetDeviceGridCellEven.TCheckbutton"
                if is_even
                else "TargetDeviceGridCellOdd.TCheckbutton"
            )
            self._chk_widget.configure(style=check_style)
        if self.custom_container is not None:
            frame_style: str = (
                "TargetDeviceGridCellEven.TFrame"
                if is_even
                else "TargetDeviceGridCellOdd.TFrame"
            )
            self.custom_container.configure(style=frame_style)

    def _apply_extra_disabled_state(self, is_disabled: bool) -> None:
        """
        Summary:
            行の非活性状態を保持し、ハイパーリンクのクリック抑止判定へ反映します。
        Description:
            基底フックをオーバーライドし、_is_disabled フラグを更新します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)

    def _on_hyperlink_click(self, target_url: str) -> None:
        """
        Summary:
            ハイパーリンククリック時に非活性状態を確認した上で遷移コールバックを実行します。
        Description:
            非活性中（_is_disabled）または空URLの場合は起動を抑止し、
            それ以外で field_spec.on_link_click が設定されていれば target_url を渡して呼び出します。
        Args:
            target_url: str - クリックされたハイパーリンクURLまたはパス。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or not target_url:
            return
        if self._field_spec.on_link_click is not None:
            self._field_spec.on_link_click(target_url)

    def _on_action_click(self) -> None:
        """
        Summary:
            操作列ボタン押下時に対象フィールドの on_action コールバックを実行します。
        Description:
            field_spec.on_action が設定されている場合に呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._field_spec.on_action is not None:
            self._field_spec.on_action()

    def _on_button_field_click(self) -> None:
        """
        Summary:
            ボタン型フィールド押下時に対象フィールドの on_button_click コールバックを実行します。
        Description:
            field_spec.on_button_click が設定されている場合に呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._field_spec.on_button_click is not None:
            self._field_spec.on_button_click()

    def _get_combo_values(self) -> list[str]:
        """
        Summary:
            フィールド定義に保持されたコンボボックス選択肢候補一覧を返却します。
        Description:
            _field_spec.combo_values をリスト化して返却します。
        Args:
            なし
        Returns:
            list[str] - コンボボックス選択肢文字列リスト。
        """
        return list(self._field_spec.combo_values)

    def _on_input_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力ウィジェットの変更時に自身のフィールドキーを親フォームグリッドへ通知します。
        Description:
            _grid_component.notify_field_change(self.field_key) を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._grid_component.notify_field_change(self.field_key)
    #endregion


class FwsViewComponentChatTemplateTableRow(FwsViewComponentChatTemplateGridRowBase):
    """
    Summary:
        汎用テーブルグリッド（FwsViewComponentChatTemplateTableGrid）の1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、FwsChatTemplateTableColumnSpec タプルに基づき
        ハンドル・No・リサイズグリップ付き複数行テキスト・削除ボタンの各列を構築・管理します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsViewComponentChatTemplateTableGrid,
        columns: tuple[FwsChatTemplateTableColumnSpec, ...],
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブルグリッド参照・列定義タプル・初期データ辞書およびテキストウィジェット辞書を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsViewComponentChatTemplateTableGrid - 親テーブルグリッドコンポーネント。
            columns: tuple[FwsChatTemplateTableColumnSpec, ...] - テーブル列定義タプル。
            initial_data: dict[str, Any] | None - 初期行データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._columns: tuple[FwsChatTemplateTableColumnSpec, ...] = columns
        """tuple[FwsChatTemplateTableColumnSpec, ...] - テーブル列定義タプル"""
        self._text_inputs: dict[str, tk.Text] = {}
        """dict[str, tk.Text] - テキスト列キー別 tk.Text ウィジェット辞書"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            列定義タプルに従い全列のセルおよびウィジェットを構築します。
        Description:
            handle / no / text / delete の各種別セルを順に生成・配置し、
            text 列へ初期テキスト設定と FocusOut 変更通知を接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()
        self._grips.clear()
        self._text_wrap_frames.clear()
        self._text_inputs.clear()

        for col in self._columns:
            frm_cell: ttk.Frame = self._create_cell_frame()
            if col.kind == "handle":
                self._create_handle_cell(frm_cell)
            elif col.kind == "no":
                self._create_no_cell(frm_cell)
            elif col.kind == "text":
                raw_val: Any = self._initial_data.get(col.key, "")
                initial_text: str = "" if raw_val is None else str(raw_val)
                txt_widget: tk.Text = self._create_text_grip_cell(
                    frm_cell,
                    initial_text=initial_text,
                    height=col.height,
                )
                txt_widget.bind("<FocusOut>", self._grid_component.notify_change, add="+")
                self._text_inputs[col.key] = txt_widget
            elif col.kind == "delete":
                self._create_delete_cell(frm_cell)
            else:
                raise ValueError(f"Unsupported column kind: {col.kind}")

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            行内の全テキスト列入力値を辞書として取得します。
        Description:
            _text_inputs の各キーに対して、入力テキスト全文（末尾の改行・空白を保持）を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 列キー別の入力文字列辞書。
        """
        return {
            key: txt.get("1.0", "end-1c")
            for key, txt in self._text_inputs.items()
        }

    def clear_values(self) -> None:
        """
        Summary:
            行内の全テキスト入力欄を空文字列へクリアします。
        Description:
            非活性状態中であっても一時的に normal へ戻して内容を空文字へクリアし、
            元の state を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for txt_widget in self._text_inputs.values():
            prev_state: str = str(txt_widget.cget("state"))
            if prev_state == "disabled":
                txt_widget.configure(state="normal")
            txt_widget.delete("1.0", tk.END)
            if prev_state == "disabled":
                txt_widget.configure(state="disabled")
    #endregion
#endregion
