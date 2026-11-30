"""
Summary:
    時系列補足UI共通基底および最小パーツコンポーネントモジュール。
Description:
    プロバイダ・コンテキスト束ね用データクラス（FwsTimelinePartProviders, FwsTimelineItemContext）、
    パーツ共通基底 FwsTimelinePartBase、および各最小UIパーツ群
    （FwsTimelinePartHeaderSkip, FwsTimelinePartLabel, FwsTimelinePartText, FwsTimelinePartEntry,
    FwsTimelinePartCombo, FwsTimelinePartCheck, FwsTimelinePartMemoCheck, FwsTimelinePartHyperlink,
    FwsTimelinePartChecksheetPanel, FwsTimelinePartBlockList）を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable
import unicodedata

from fws_lib.tkinter.util import (
    fws_util_lib_style,
    fws_util_lib_tkinter,
)
from fws_lib.tkinter.views.view.component import (
    fws_view_component_lib_folder_file_list,
    fws_view_component_lib_hyperlink,
    fws_view_component_lib_resize_grip,
)
#endregion


#region dataclasses
@dataclass(frozen=True)
class FwsTimelinePartProviders:
    """
    Summary:
        時系列パーツ用外部データプロバイダ・起動コールバック束ねデータクラス。
    Description:
        左ペイン各種データ参照プロバイダおよびフォルダ・ファイル起動コールバック群を
        不変データクラスとして集約します。
    """

    device_provider: Callable[[], list[dict[str, Any]]]
    """Callable[[], list[dict[str, Any]]] - 機器情報プロバイダ関数"""
    planned_part_provider: Callable[[], list[dict[str, Any]]]
    """Callable[[], list[dict[str, Any]]] - 交換予定パーツ情報プロバイダ関数"""
    onsite_spare_provider: Callable[[], list[dict[str, str]]]
    """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
    device_docs_provider: Callable[[str], dict[str, Any]]
    """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
    on_folder_click: Callable[[list[str], str, str], None]
    """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    on_file_double_click: Callable[[str], None]
    """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
    building_name_provider: Callable[[], str] = lambda: ""
    """Callable[[], str] - 左ペイン現在ビル名取得プロバイダ関数"""


@dataclass(frozen=True)
class FwsTimelineItemContext:
    """
    Summary:
        時系列カード本体および配下パーツ構築用コンテキストデータクラス。
    Description:
        外部プロバイダ束（providers）およびカード本体固有コールバック群を不変データクラスとして集約し、
        各カード本体（FwsViewTimelineCardChatTemplateBase サブクラス）および現地対応パーツ群へ伝播します。
    """

    providers: FwsTimelinePartProviders
    """FwsTimelinePartProviders - 外部データプロバイダ・起動コールバック束"""
    on_state_change: Callable[[dict[str, Any]], None]
    """Callable[[dict[str, Any]], None] - カード状態辞書変更通知コールバック"""
    on_memo_append: Callable[[str], None]
    """Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック"""
    on_bind_select: Callable[[tk.Misc], None]
    """Callable[[tk.Misc], None] - 動的生成ウィジェット用カード選択イベント再帰バインドコールバック"""
#endregion


#region functions
def calc_entry_label_width(labels: list[str]) -> int:
    """
    Summary:
        見出し付きエントリー間の統一ラベル幅（文字幅単位）を算出します。
    Description:
        unicodedata.east_asian_width を用いて東アジア全角幅文字を2、その他を1として
        各非空ラベルの表示幅を算出し、最大値 + 1（該当なし時は 0）を返却します。
    Args:
        labels: list[str] - ラベル文字列のリスト。
    Returns:
        int - 統一ラベル幅（文字幅単位）。
    """
    widths: list[int] = [
        sum(2 if unicodedata.east_asian_width(ch) in ("F", "W", "A") else 1 for ch in label)
        for label in labels
        if label
    ]
    return max(widths) + 1 if widths else 0


def _create_checksheet_file_treeview(
    frm_container: tk.Widget,
    height: int = 4,
) -> ttk.Treeview:
    """
    Summary:
        縦横スクロールバー付きのチェックシートファイル一覧Treeviewを生成・配置します。
    Description:
        2列構成（ファイル名・親フォルダ）の browse モード Treeview と縦横スクロールバーを
        コンテナフレーム内へグリッド配置して Treeview ウィジェットを返却します。
    Args:
        frm_container: tk.Widget - 配置先コンテナフレーム。
        height: int - 表示行数（デフォルト: 4）。
    Returns:
        ttk.Treeview - 生成されたチェックシートファイル一覧Treeview。
    """
    frm_container.columnconfigure(0, weight=1)
    frm_container.rowconfigure(0, weight=1)

    trv_files, scb_v, scb_h = fws_util_lib_tkinter.create_scrollable_treeview(frm_container)
    trv_files.configure(
        columns=("file_name", "folder_name"),
        show="headings",
        height=height,
        selectmode="browse",
    )
    trv_files.heading("file_name", text="ファイル名", anchor=tk.W)
    trv_files.heading("folder_name", text="親フォルダ", anchor=tk.W)
    trv_files.column("file_name", width=200, anchor=tk.W, stretch=True)
    trv_files.column("folder_name", width=160, anchor=tk.W, stretch=True)
    trv_files.grid(row=0, column=0, sticky="nsew")
    scb_v.grid(row=0, column=1, sticky="ns")
    scb_h.grid(row=1, column=0, sticky="ew")
    return trv_files


def _populate_checksheet_file_treeview(
    tree: ttk.Treeview,
    file_path_by_iid: dict[str, str],
    checksheet_files: list[dict[str, str]],
) -> None:
    """
    Summary:
        チェックシートファイル一覧Treeviewへ検索・走査済みファイル行を投入します。
    Description:
        既存行および行IDマップをクリアし、偶数・奇数行に応じたストライプタグ（even/odd）付きで全件挿入します。
    Args:
        tree: ttk.Treeview - 投入対象のTreeview。
        file_path_by_iid: dict[str, str] - Treeview行IDと実ファイルパスの対応辞書。
        checksheet_files: list[dict[str, str]] - ファイル情報辞書リスト。
    Returns:
        None - 戻り値なし。
    """
    tree.delete(*tree.get_children())
    file_path_by_iid.clear()

    for idx, item in enumerate(checksheet_files):
        row_tag: str = "even" if idx % 2 == 0 else "odd"
        iid: str = tree.insert(
            "",
            tk.END,
            values=(item.get("file_name", ""), item.get("folder_name", "")),
            tags=(row_tag,),
        )
        file_path_by_iid[iid] = item.get("file_path", "")


def _dispatch_checksheet_tree_double_click(
    tree: ttk.Treeview,
    file_path_by_iid: dict[str, str],
    is_disabled: bool,
    on_file_double_click: Callable[[str], None],
    event: tk.Event,
) -> None:
    """
    Summary:
        チェックシートファイルTreeviewのダブルクリック時に該当ファイルパスを通知します。
    Description:
        非活性状態およびヘッダ・区切り・余白領域でのイベントを除外し、
        有効行に対応する実ファイルパスが見つかった場合のみ on_file_double_click を呼び出します。
    Args:
        tree: ttk.Treeview - 対象のTreeview。
        file_path_by_iid: dict[str, str] - Treeview行IDと実ファイルパスの対応辞書。
        is_disabled: bool - 非活性状態フラグ。
        on_file_double_click: Callable[[str], None] - ダブルクリック通知先コールバック。
        event: tk.Event - ダブルクリックイベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if is_disabled:
        return
    region: str = tree.identify_region(event.x, event.y)
    if region in ("heading", "separator", "nothing"):
        return
    clicked_iid: str = tree.identify_row(event.y)
    if not clicked_iid:
        return
    file_path: str = file_path_by_iid.get(clicked_iid, "")
    if file_path:
        on_file_double_click(file_path)
#endregion


#region classes
class FwsTimelinePartBase(ttk.Frame):
    """
    Summary:
        時系列補足UIパーツ共通基底クラス。
    Description:
        ttk.Frame を継承し、build_ui() によるUI構築エントリーポイント、子パーツ辞書（_parts）の登録・
        データ集約取得（get_data）・一括復元（set_data）・活性/非活性連動（set_disabled）および
        変更通知（_notify_change）の共通インターフェースを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、登録済み子パーツ辞書と変更通知コールバックを保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)
        self._parts: dict[str, FwsTimelinePartBase] = {}
        """dict[str, FwsTimelinePartBase] - 登録済み子パーツ辞書"""
        self.on_change: Callable[[], None] = on_change
        """Callable[[], None] - 入力変更通知コールバック"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            パーツのUIを構築・配置します。
        Description:
            各サブクラスでオーバーライドし、ウィジェット生成およびレイアウト配置を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass

    def get_data(self) -> Any:
        """
        Summary:
            登録済み子パーツの入力データを辞書形式で取得します。
        Description:
            _parts に登録された各子パーツの get_data() 結果をキー付き辞書として返却します。
        Args:
            なし
        Returns:
            Any - 入力データ辞書。
        """
        return {key: part.get_data() for key, part in self._parts.items()}

    def set_data(self, data: Any) -> None:
        """
        Summary:
            辞書データを登録済み子パーツへ一括設定します。
        Description:
            data が dict の場合、_parts に存在するキーのみ対象子パーツの set_data() を呼び出します。
            削除済みキーは無視し、未存在キーは初期状態を維持します。
        Args:
            data: Any - 設定対象データ。
        Returns:
            None - 戻り値なし。
        """
        if not isinstance(data, dict):
            return
        for key, part in self._parts.items():
            if key in data:
                part.set_data(data[key])

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            配下ウィジェットおよび登録済み子パーツの活性/非活性状態を一括設定します。
        Description:
            FwsTimelinePartBase 子パーツおよび FwsViewComponentLibHyperlink を除いた配下ウィジェットの
            state を切り替えた上で、登録済み _parts の set_disabled() を呼び出し、
            最後に現在テーマの配色を適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        for child in self.winfo_children():
            self._set_widget_disabled_recursive(child, is_disabled)
        for part in self._parts.values():
            part.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _register_part(self, key: str, part: FwsTimelinePartBase) -> None:
        """
        Summary:
            子パーツを指定キーで登録します。
        Description:
            get_data / set_data / set_disabled の自動集約・伝播対象として _parts へ登録します。
        Args:
            key: str - データキー名。
            part: FwsTimelinePartBase - 登録対象の子パーツインスタンス。
        Returns:
            None - 戻り値なし。
        """
        self._parts[key] = part

    def _set_widget_disabled_recursive(self, widget: tk.Misc, is_disabled: bool) -> None:
        """
        Summary:
            通常ウィジェットを再帰走査して活性/非活性状態を切り替えます。
        Description:
            FwsTimelinePartBase（自身で set_disabled 管理）および
            FwsViewComponentLibHyperlink（常時 disabled 保護）は走査対象外とし、
            その他の対象ウィジェット種別（Entry, Combobox, Checkbutton, Button, Text, Label）の
            state を切り替えて子ウィジェットへ再帰適用します。
        Args:
            widget: tk.Misc - 走査対象ウィジェット。
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(widget, (FwsTimelinePartBase, fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink)):
            return
        state_val: str = "disabled" if is_disabled else "normal"
        if isinstance(widget, (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Button, tk.Text, ttk.Label)):
            widget.configure(state=state_val)
        for child in widget.winfo_children():
            self._set_widget_disabled_recursive(child, is_disabled)

    def _notify_change(self, event: Any = None) -> None:
        """
        Summary:
            入力値変更を親コールバックへ通知します。
        Description:
            設定されている on_change コールバックを呼び出します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.on_change()

    def _noop_change(self) -> None:
        """
        Summary:
            表示専用パーツ向けの無動作変更通知メソッドです。
        Description:
            入力値を持たない表示専用サブクラスが基底クラス初期化時に渡すデフォルトコールバックとして使用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass

    def _build_side_label(
        self,
        label: str,
        label_width: int,
        padx: tuple[int, int] = (0, 6),
    ) -> ttk.Label | None:
        """
        Summary:
            入力パーツ左側に見出しラベルを生成・配置します。
        Description:
            label が非空の場合のみ ttk.Label（label_width > 0 なら width 指定）を左寄せ生成・配置し、
            生成したラベルを返却します。空文字の場合は None を返却します。
        Args:
            label: str - 左側見出し表示文言。
            label_width: int - 見出しラベル幅（0以下の場合は自動幅）。
            padx: tuple[int, int] - 左右余白（デフォルト (0, 6)）。
        Returns:
            ttk.Label | None - 生成されたラベルウィジェット（非表示時は None）。
        """
        if not label:
            return None
        label_kwargs: dict[str, Any] = {"text": label, "anchor": tk.W}
        if label_width > 0:
            label_kwargs["width"] = label_width
        lbl_title: ttk.Label = ttk.Label(self, **label_kwargs)
        lbl_title.pack(side=tk.LEFT, padx=padx)
        return lbl_title
    #endregion


class FwsTimelinePartHeaderSkip(FwsTimelinePartBase):
    """
    Summary:
        見出し＋スキップチェックボックスパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、「・{label}　□スキップする。」を横並びで配置します。
        基底クラスの set_disabled を継承し、親スキップ連動時のグレーアウト・非活性化に対応します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        label: str,
        on_skip_change: Callable[[bool], None],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し文言および状態変更コールバックを保持し、属性宣言を行います。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            label: str - 見出し表示文言。
            on_skip_change: Callable[[bool], None] - スキップ状態変更時コールバック。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._label: str = label
        """str - 見出し表示文言"""
        self._on_skip_change: Callable[[bool], None] = on_skip_change
        """Callable[[bool], None] - スキップ状態変更時コールバック"""
        self.var_skip: tk.BooleanVar
        """tk.BooleanVar - スキップ状態変数"""
        self.lbl_title: ttk.Label
        """ttk.Label - 見出しラベルウィジェット"""
        self.chk_skip: ttk.Checkbutton
        """ttk.Checkbutton - スキップチェックボタンウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベルおよびスキップチェックボタンを生成・配置します。
        Description:
            「・{label}」と「スキップする。」チェックボタンを横並びで左寄せ配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.var_skip = tk.BooleanVar(value=False)
        self.lbl_title = ttk.Label(self, text=f"・{self._label}")
        self.lbl_title.pack(side=tk.LEFT)

        self.chk_skip = ttk.Checkbutton(
            self,
            text="スキップする。",
            variable=self.var_skip,
            command=self._on_toggle,
        )
        self.chk_skip.pack(side=tk.LEFT, padx=(10, 0))

    def get_data(self) -> bool:
        """
        Summary:
            スキップ状態を真偽値として取得します。
        Description:
            var_skip の現在値を bool として返却します。
        Args:
            なし
        Returns:
            bool - スキップ状態。
        """
        return bool(self.var_skip.get())

    def set_data(self, val: Any) -> None:
        """
        Summary:
            スキップ状態を設定します。
        Description:
            渡された値を bool に変換して var_skip へ反映します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        self.var_skip.set(bool(val))
    #endregion

    #region Private Methods
    def _on_toggle(self) -> None:
        """
        Summary:
            スキップチェックトグル時の連動通知処理を行います。
        Description:
            on_skip_change に最新スキップ状態を通知した後、on_change() を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_skip_change(bool(self.var_skip.get()))
        self._notify_change()
    #endregion


class FwsTimelinePartLabel(FwsTimelinePartBase):
    """
    Summary:
        固定見出しラベルパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、単一の固定見出し ttk.Label を提供します。
        入力値を持たないため親の _parts には登録されませんが、親コンテナのスキップ連動対象として
        set_disabled() によるスキップ時のグレーアウト表示に連動します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        label: str,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            表示文言を保持し、属性宣言を行います。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            label: str - 表示文言。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=self._noop_change, **kwargs)
        self._label: str = label
        """str - 表示文言"""
        self.lbl_text: ttk.Label
        """ttk.Label - 固定見出しラベルウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            ラベルウィジェットを生成・配置します。
        Description:
            左寄せで全幅配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_text = ttk.Label(self, text=self._label, anchor=tk.W)
        self.lbl_text.pack(fill=tk.X, anchor=tk.W)
    #endregion


class FwsTimelinePartText(FwsTimelinePartBase):
    """
    Summary:
        リサイズグリップ付き複数行テキストパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、undo=True の複数行 tk.Text と
        FwsViewComponentLibResizeGrip を一体化して提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        height: int = 3,
        label: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            複数行テキストの初期表示行数・見出し表示文言を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            height: int - 初期表示行数（デフォルト: 3）。
            label: str - 上部見出し表示文言（デフォルト: ""）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._height: int = height
        """int - 初期表示行数"""
        self._label: str = label
        """str - 上部見出し表示文言"""
        self.lbl_title: ttk.Label | None = None
        """ttk.Label | None - 上部見出しラベルウィジェット"""
        self.txt_input: tk.Text
        """tk.Text - 複数行テキスト入力ウィジェット"""
        self.grp_input: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - テキスト入力欄用リサイズグリップ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベル（任意）・テキストおよびリサイズグリップウィジェットを生成・配置します。
        Description:
            label が非空の場合は txt_input の上に見出しラベルを配置し、
            width=1, wrap=tk.NONE, undo=True で tk.Text を配置した上で直下にリサイズグリップを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._label:
            self.lbl_title = ttk.Label(self, text=self._label, anchor=tk.W)
            self.lbl_title.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
        self.txt_input = tk.Text(self, height=self._height, width=1, wrap=tk.NONE, undo=True)
        self.txt_input.pack(fill=tk.X, expand=True, pady=1)
        self.txt_input.bind("<FocusOut>", self._notify_change)
        self.grp_input = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_input,
        )
        self.grp_input.pack(fill=tk.X, pady=(1, 0))

    def get_data(self) -> str:
        """
        Summary:
            テキスト入力値を文字列として取得します。
        Description:
            末尾の改行を除去した入力テキスト全文を返却します。
        Args:
            なし
        Returns:
            str - 入力テキスト文字列。
        """
        return self.txt_input.get("1.0", "end-1c").rstrip("\r\n")

    def set_data(self, val: Any) -> None:
        """
        Summary:
            テキストウィジェットへ文字列を設定します。
        Description:
            非活性状態中であっても一時的に normal へ戻して既存内容をクリア・挿入し、
            元の state を復元します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        prev_state: str = str(self.txt_input.cget("state"))
        if prev_state == "disabled":
            self.txt_input.configure(state="normal")
        self.txt_input.delete("1.0", tk.END)
        text_val: str = "" if val is None else str(val)
        if text_val:
            self.txt_input.insert("1.0", text_val)
        if prev_state == "disabled":
            self.txt_input.configure(state="disabled")
    #endregion


class FwsTimelinePartEntry(FwsTimelinePartBase):
    """
    Summary:
        1行エントリー入力パーツクラス。
    Description:
        FwsTimelinePartBase を継承し、通常入力および読み取り専用（is_readonly=True）の
        両方に対応した ttk.Entry パーツを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        is_readonly: bool = False,
        label: str = "",
        label_width: int = 0,
        label_padx: tuple[int, int] = (0, 6),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            読み取り専用モードおよび見出しラベル設定を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            is_readonly: bool - 読み取り専用として扱う場合は True（デフォルト: False）。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            label_width: int - 左側見出しラベルの幅指定（0以下の場合は自動幅、デフォルト: 0）。
            label_padx: tuple[int, int] - 左側見出しラベルの左右余白（デフォルト: (0, 6)）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._is_readonly: bool = is_readonly
        """bool - 読み取り専用モードフラグ"""
        self._label: str = label
        """str - 左側見出し表示文言"""
        self._label_width: int = label_width
        """int - 左側見出しラベルの幅指定"""
        self._label_padx: tuple[int, int] = label_padx
        """tuple[int, int] - 左側見出しラベルの左右余白"""
        self.lbl_title: ttk.Label | None = None
        """ttk.Label | None - 左側見出しラベルウィジェット"""
        self.ent_input: ttk.Entry
        """ttk.Entry - 1行エントリー入力ウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベル（任意）およびエントリーウィジェットを生成・配置します。
        Description:
            label が非空の場合は左に見出しラベル（label_width > 0 なら width 指定）を、
            右に is_readonly に応じた初期 state の ttk.Entry を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        initial_state: str = "readonly" if self._is_readonly else "normal"
        self.lbl_title = self._build_side_label(self._label, self._label_width, padx=self._label_padx)
        self.ent_input = ttk.Entry(self, width=1, state=initial_state)
        self.ent_input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        if not self._is_readonly:
            self.ent_input.bind("<FocusOut>", self._notify_change)

    def get_data(self) -> str:
        """
        Summary:
            エントリーの入力文字列を取得します。
        Description:
            前後空白を除去した文字列を返却します。
        Args:
            なし
        Returns:
            str - 入力文字列。
        """
        return self.ent_input.get().strip()

    def set_data(self, val: Any) -> None:
        """
        Summary:
            エントリーへ文字列を設定します。
        Description:
            読み取り専用時は一時的に normal にして文字を設定した上で readonly へ戻します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        text_val: str = "" if val is None else str(val)
        if self._is_readonly:
            self.ent_input.configure(state="normal")
        self.ent_input.delete(0, tk.END)
        if text_val:
            self.ent_input.insert(0, text_val)
        if self._is_readonly:
            self.ent_input.configure(state="readonly")

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            エントリーの活性/非活性状態を切り替えます。
        Description:
            基底クラスの非活性切替を実行した上で、活性復帰時に is_readonly が True の場合は
            readonly 状態を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        if not is_disabled and self._is_readonly:
            self.ent_input.configure(state="readonly")
    #endregion


class FwsTimelinePartCombo(FwsTimelinePartBase):
    """
    Summary:
        コンボボックス入力パーツクラス。
    Description:
        FwsTimelinePartBase を継承し、postcommand および選択コールバックに対応した
        ttk.Combobox パーツを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        postcommand: Callable[[], None],
        on_select: Callable[[Any], None],
        label: str = "",
        label_width: int = 0,
        is_readonly: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ドロップダウン展開前・選択確定時のコールバックおよび見出しラベル設定を保持し、属性宣言を行います。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            postcommand: Callable[[], None] - ドロップダウン展開前コールバック。
            on_select: Callable[[Any], None] - 選択確定時コールバック。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            label_width: int - 左側見出しラベルの幅指定（0以下の場合は自動幅、デフォルト: 0）。
            is_readonly: bool - 読み取り専用（選択のみ）とする場合は True（デフォルト: False）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._postcommand: Callable[[], None] = postcommand
        """Callable[[], None] - ドロップダウン展開前コールバック"""
        self._on_select: Callable[[Any], None] = on_select
        """Callable[[Any], None] - 選択確定時コールバック"""
        self._label: str = label
        """str - 左側見出し表示文言"""
        self._label_width: int = label_width
        """int - 左側見出しラベルの幅指定"""
        self._is_readonly: bool = is_readonly
        """bool - 選択専用（readonly）フラグ"""
        self.lbl_title: ttk.Label | None = None
        """ttk.Label | None - 左側見出しラベルウィジェット"""
        self.cmb_input: ttk.Combobox
        """ttk.Combobox - コンボボックスウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベル（任意）およびコンボボックスウィジェットを生成・配置します。
        Description:
            label が非空の場合は左に見出しラベル（label_width > 0 なら width 指定）を、
            右に width=1 の ttk.Combobox を配置し、postcommand・選択イベント・FocusOut イベントを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_title = self._build_side_label(self._label, self._label_width)
        state_val: str = "readonly" if self._is_readonly else "normal"
        self.cmb_input = ttk.Combobox(self, width=1, state=state_val, postcommand=self._postcommand)
        self.cmb_input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.cmb_input.bind("<FocusOut>", self._notify_change)
        self.cmb_input.bind("<<ComboboxSelected>>", self._on_select)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            コンボボックスの活性/非活性状態を切り替えます。
        Description:
            基底クラスの非活性切替を実行した上で、活性復帰時に _is_readonly が True の場合は
            readonly 状態を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        if not is_disabled and self._is_readonly:
            self.cmb_input.configure(state="readonly")

    def get_data(self) -> str:
        """
        Summary:
            コンボボックスの現在値を文字列として取得します。
        Description:
            前後空白を除去した文字列を返却します。
        Args:
            なし
        Returns:
            str - コンボボックス文字列。
        """
        return self.cmb_input.get().strip()

    def set_data(self, val: Any) -> None:
        """
        Summary:
            コンボボックスへ文字列を設定します。
        Description:
            渡された値を文字列化してコンボボックスへ設定します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_input.set("" if val is None else str(val))

    def set_values(self, values: list[str]) -> None:
        """
        Summary:
            コンボボックスのドロップダウン候補一覧を設定します。
        Description:
            values オプションを更新して選択肢を反映します。
        Args:
            values: list[str] - 候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_input.configure(values=values)
    #endregion


class FwsTimelinePartCheck(FwsTimelinePartBase):
    """
    Summary:
        チェックボックス入力パーツクラス。
    Description:
        FwsTimelinePartBase を継承し、tk.BooleanVar と ttk.Checkbutton を一体化して提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        text: str,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            表示文言および変更通知コールバックを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            text: str - チェックボックス表示文言。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._text: str = text
        """str - チェックボックス表示文言"""
        self.var_check: tk.BooleanVar
        """tk.BooleanVar - チェック状態変数"""
        self.chk_input: ttk.Checkbutton
        """ttk.Checkbutton - チェックボタンウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            チェックボタンウィジェットを生成・配置します。
        Description:
            指定文言および変更通知コマンドで左寄せ配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.var_check = tk.BooleanVar(value=False)
        self.chk_input = ttk.Checkbutton(
            self,
            text=self._text,
            variable=self.var_check,
            command=self._notify_change,
        )
        self.chk_input.pack(anchor=tk.W)

    def get_data(self) -> bool:
        """
        Summary:
            チェック状態を真偽値として取得します。
        Description:
            var_check の現在値を bool として返却します。
        Args:
            なし
        Returns:
            bool - チェック状態。
        """
        return bool(self.var_check.get())

    def set_data(self, val: Any) -> None:
        """
        Summary:
            チェック状態を設定します。
        Description:
            渡された値を bool に変換して var_check へ反映します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        self.var_check.set(bool(val))
    #endregion


class FwsTimelinePartMemoCheck(FwsTimelinePartBase):
    """
    Summary:
        メモ転記連携付きチェックボックスパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、チェックON時に memo_template 内の
        {part_key} プレースホルダーおよび [時刻] を現在値・現在時刻（[HH:MM]）へ展開し、
        親カードメモ欄へ自動追記した上で変更通知を発火します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        text: str,
        memo_template: str,
        part_value_getter: Callable[[str], str],
        on_memo_append: Callable[[str], None],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            表示文言・メモ転記テンプレート・他パーツ値取得関数・メモ追記コールバックを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            text: str - チェックボックス表示文言。
            memo_template: str - メモ転記フォーマット文字列。
            part_value_getter: Callable[[str], str] - 同一項目内の他パーツ現在値取得関数。
            on_memo_append: Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._text: str = text
        """str - チェックボックス表示文言"""
        self._memo_template: str = memo_template
        """str - メモ転記フォーマット文字列"""
        self._part_value_getter: Callable[[str], str] = part_value_getter
        """Callable[[str], str] - 同一項目内の他パーツ現在値取得関数"""
        self._on_memo_append: Callable[[str], None] = on_memo_append
        """Callable[[str], None] - 親カードメモ追記コールバック関数"""
        self.var_check: tk.BooleanVar
        """tk.BooleanVar - チェック状態変数"""
        self.chk_input: ttk.Checkbutton
        """ttk.Checkbutton - メモ連携チェックボタンウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            チェックボタンウィジェットを生成・配置します。
        Description:
            トグル時に _on_toggle を呼び出す ttk.Checkbutton を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.var_check = tk.BooleanVar(value=False)
        self.chk_input = ttk.Checkbutton(
            self,
            text=self._text,
            variable=self.var_check,
            command=self._on_toggle,
        )
        self.chk_input.pack(anchor=tk.W)

    def get_data(self) -> bool:
        """
        Summary:
            チェック状態を真偽値として取得します。
        Description:
            var_check の現在値を bool として返却します。
        Args:
            なし
        Returns:
            bool - チェック状態。
        """
        return bool(self.var_check.get())

    def set_data(self, val: Any) -> None:
        """
        Summary:
            チェック状態を設定します（復元時はメモ追記を発火しません）。
        Description:
            渡された値を bool に変換して var_check へ反映します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        self.var_check.set(bool(val))
    #endregion

    #region Private Methods
    def _replace_part_placeholder(self, match: re.Match[str]) -> str:
        """
        Summary:
            テンプレート内の {part_key} プレースホルダーを対応するパーツ値へ置換します。
        Description:
            正規表現マッチから抽出したキー名を part_value_getter へ渡して現在値を返却します。
        Args:
            match: re.Match[str] - プレースホルダー正規表現マッチオブジェクト。
        Returns:
            str - 対応するパーツ現在値文字列。
        """
        return self._part_value_getter(match.group(1))

    def _on_toggle(self) -> None:
        """
        Summary:
            チェックボックストグル時のメモ転記および変更通知処理を行います。
        Description:
            チェックONかつ memo_template が非空の場合、{part_key} 展開および [時刻] の [HH:MM] 置換を行い、
            末尾の余分な改行を整形した上で非空であれば on_memo_append へ渡し、最後に _notify_change() を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.var_check.get() and self._memo_template:
            resolved_text: str = re.sub(
                r"\{([a-zA-Z0-9_]+)\}",
                self._replace_part_placeholder,
                self._memo_template,
            )
            if "[時刻]" in resolved_text:
                now_time_str: str = datetime.now().strftime("%H:%M")
                resolved_text = resolved_text.replace("[時刻]", f"[{now_time_str}]")
            append_line: str = resolved_text.replace("\r\n", "\n").rstrip("\n")
            if append_line:
                self._on_memo_append(append_line)
        self._notify_change()
    #endregion


class FwsTimelinePartHyperlink(FwsTimelinePartBase):
    """
    Summary:
        見出し付きハイパーリンクパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、見出しラベル（任意）と FwsViewComponentLibHyperlink を横並び配置します。
        FwsViewComponentLibHyperlink 内部の常時 disabled 設計を保護するため、set_disabled では
        内部非活性フラグおよびラベル state のみを切り替え、クリック時の起動抑止を制御します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        label: str,
        link_path: str,
        on_file_open: Callable[[str], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し文言・リンクパスおよびファイル起動コールバックを保持し、属性宣言を行います。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            label: str - 左側見出し表示文言（空文字の場合は非表示）。
            link_path: str - リンク先ファイル・フォルダ・URLパス文字列。
            on_file_open: Callable[[str], None] - クリック時ファイル起動コールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=self._noop_change, **kwargs)
        self._label: str = label
        """str - 左側見出し表示文言"""
        self._link_path: str = link_path.strip()
        """str - 遷移先リンクパス"""
        self._on_file_open: Callable[[str], None] = on_file_open
        """Callable[[str], None] - クリック時ファイル起動コールバック関数"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self.lbl_title: ttk.Label | None = None
        """ttk.Label | None - 左側見出しラベルウィジェット"""
        self.txt_link: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - ハイパーリンクウィジェット"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベルおよびハイパーリンクウィジェットを生成・配置します。
        Description:
            グリッド列1を伸縮設定し、label が非空の場合は列0へ見出しラベルを配置した上で、
            列1へ FwsViewComponentLibHyperlink を全幅配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)
        if self._label:
            self.lbl_title = ttk.Label(self, text=self._label)
            self.lbl_title.grid(row=0, column=0, sticky="nw", padx=(0, 6))
        self.txt_link = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self,
            width=1,
        )
        self.txt_link.set_callbacks(self._on_link_click)
        self.txt_link.set_link(self._link_path)
        self.txt_link.grid(row=0, column=1, sticky="ew")

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ハイパーリンクパーツの活性/非活性状態を切り替えます。
        Description:
            内部非活性フラグを更新し、見出しラベルが存在する場合は state を切り替えた上でテーマを適用します。
            FwsViewComponentLibHyperlink 内部テキストの常時 disabled 状態は変更せず保護します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        if self.lbl_title is not None:
            self.lbl_title.configure(state="disabled" if is_disabled else "normal")
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _on_link_click(self, target_path: str) -> None:
        """
        Summary:
            ハイパーリンククリック時のファイル起動通知処理を行います。
        Description:
            非活性状態でなく且つ target_path が非空の場合のみ on_file_open を呼び出します。
        Args:
            target_path: str - リンクに設定された対象パス文字列。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or not target_path:
            return
        self._on_file_open(target_path)
    #endregion


class FwsTimelinePartChecksheetPanel(FwsTimelinePartBase):
    """
    Summary:
        共通チェックシート参照パネルパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、左ペイン機器情報の機種名群から合算検索したチェックシートフォルダリンク
        （FwsViewComponentLibHyperlink）およびチェックシートファイル一覧（2列Treeview＋縦横スクロールバー）を
        表示・操作する再利用可能な枠付きパネルを提供します。
        入力値を持たない表示専用パネルのため、親の _parts には登録せず画面配置＋set_disabled 連携用として利用します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、プロバイダ・コールバックおよび内部状態を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=self._noop_change, padding=4, style="Border.TFrame", **kwargs)
        self._device_docs_provider: Callable[[str], dict[str, Any]] = device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
        self._checksheet_dirs: list[str] = []
        """list[str] - 検索ヒットしたチェックシートフォルダパスリスト"""
        self._file_path_by_iid: dict[str, str] = {}
        """dict[str, str] - Treeview行IDと実ファイルパスの対応辞書"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self.lbl_checksheet_title: ttk.Label
        """ttk.Label - チェックシート項目ラベル"""
        self.txt_checksheet: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - チェックシートフォルダハイパーリンク"""
        self.lbl_files_title: ttk.Label
        """ttk.Label - チェックシートファイル項目ラベル"""
        self.trv_checksheet_files: ttk.Treeview
        """ttk.Treeview - チェックシートファイル一覧ツリービュー"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            チェックシート参照パネル内のウィジェットを生成・配置します。
        Description:
            チェックシートリンクおよび縦横スクロールバー付き2列Treeviewを配置し、
            テーマ適用とダブルクリックイベントのバインドを行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        self.lbl_checksheet_title = ttk.Label(self, text="チェックシート:")
        self.lbl_checksheet_title.grid(row=0, column=0, sticky="nw", padx=(0, 6), pady=(0, 4))
        self.txt_checksheet = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self,
            width=1,
        )
        self.txt_checksheet.set_callbacks(self._on_checksheet_link_click)
        self.txt_checksheet.grid(row=0, column=1, sticky="ew", pady=(0, 4))

        self.lbl_files_title = ttk.Label(self, text="チェックシートファイル:")
        self.lbl_files_title.grid(row=1, column=0, sticky="nw", padx=(0, 6), pady=0)

        frm_files: ttk.Frame = ttk.Frame(self)
        frm_files.grid(row=1, column=1, sticky="ew")
        self.trv_checksheet_files = _create_checksheet_file_treeview(frm_files, height=4)

        fws_util_lib_style.apply_widget_theme(self)
        self.trv_checksheet_files.bind("<Double-1>", self._on_file_tree_double_click)

    def refresh_from_devices(self, devices: list[dict[str, Any]]) -> None:
        """
        Summary:
            機器一覧の機種名群からチェックシートリンクとファイル一覧を合算更新します。
        Description:
            全機器レコードから空文字を除外し出現順を保ったまま重複除去した model_name ごとに
            device_docs_provider を呼び出し、checksheet_dirs および checksheet_files（file_path 重複除去）を
            合算してハイパーリンクと Treeview へ反映します。
        Args:
            devices: list[dict[str, Any]] - 機器情報レコード辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        model_names: list[str] = []
        seen_models: set[str] = set()
        for device in devices:
            model_name: str = str(device.get("model_name", "")).strip()
            if model_name and model_name not in seen_models:
                seen_models.add(model_name)
                model_names.append(model_name)

        merged_dirs: list[str] = []
        seen_dirs: set[str] = set()
        merged_files: list[dict[str, str]] = []
        seen_files: set[str] = set()

        for model_name in model_names:
            docs: dict[str, Any] = self._device_docs_provider(model_name)
            for dir_path in docs.get("checksheet_dirs", []):
                dir_str: str = str(dir_path)
                if dir_str and dir_str not in seen_dirs:
                    seen_dirs.add(dir_str)
                    merged_dirs.append(dir_str)
            for file_item in docs.get("checksheet_files", []):
                file_path: str = str(file_item.get("file_path", ""))
                if file_path and file_path not in seen_files:
                    seen_files.add(file_path)
                    merged_files.append(file_item)

        self._checksheet_dirs = merged_dirs
        self._apply_folder_link(self._checksheet_dirs)
        self._populate_checksheet_files(merged_files)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            パネルの活性/非活性状態を切り替えます。
        Description:
            内部非活性フラグを更新し、ラベル表示の state を切り替えます。
            非活性時はリンククリックおよびファイル一覧ダブルクリック時の起動処理を抑止し、
            FwsViewComponentLibHyperlink 内部テキストの常時 disabled 状態は変更しません。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        label_state: str = "disabled" if is_disabled else "normal"
        self.lbl_checksheet_title.configure(state=label_state)
        self.lbl_files_title.configure(state=label_state)
    #endregion

    #region Private Methods
    def _on_checksheet_link_click(self, _target: str) -> None:
        """
        Summary:
            チェックシートリンククリック時の通知処理を行います。
        Description:
            非活性状態でない場合、保持中の全チェックシートフォルダ候補パスおよび
            選択ダイアログ用タイトル・メッセージを上位コールバックへ通知します。
        Args:
            _target: str - リンクに設定された先頭パス文字列。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled:
            return
        self._on_folder_click(
            list(self._checksheet_dirs),
            "チェックシートフォルダの選択",
            "該当するチェックシートフォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _on_file_tree_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            チェックシートファイル一覧のダブルクリック時に対象ファイルパスを通知します。
        Description:
            非活性状態、ヘッダ行および余白領域を除外した上で、
            該当行の実ファイルパスを上位コールバックへ通知します。
        Args:
            event: tk.Event - ダブルクリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        _dispatch_checksheet_tree_double_click(
            tree=self.trv_checksheet_files,
            file_path_by_iid=self._file_path_by_iid,
            is_disabled=self._is_disabled,
            on_file_double_click=self._on_file_double_click,
            event=event,
        )

    def _apply_folder_link(self, paths: list[str]) -> None:
        """
        Summary:
            候補フォルダパス数に応じてチェックシートハイパーリンク表示を更新します。
        Description:
            0件時は空表示・クリック無効、1件時はパス表示、2件以上は先頭パス＋他件数表示に設定します。
        Args:
            paths: list[str] - 候補フォルダパスの文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        if not paths:
            self.txt_checksheet.set_link("", "")
        elif len(paths) == 1:
            self.txt_checksheet.set_link(paths[0], paths[0])
        else:
            self.txt_checksheet.set_link(paths[0], f"{paths[0]} (他 {len(paths) - 1} 件)")

    def _populate_checksheet_files(self, checksheet_files: list[dict[str, str]]) -> None:
        """
        Summary:
            チェックシートファイル一覧Treeviewに検索結果を投入します。
        Description:
            既存行および行IDマップをクリアした上で、偶数・奇数行に応じたストライプタグ（even/odd）を付与して挿入します。
        Args:
            checksheet_files: list[dict[str, str]] - チェックシートファイル情報辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        _populate_checksheet_file_treeview(
            tree=self.trv_checksheet_files,
            file_path_by_iid=self._file_path_by_iid,
            checksheet_files=checksheet_files,
        )
    #endregion


class FwsTimelinePartBlockList(FwsTimelinePartBase):
    """
    Summary:
        可変長ネストブロック配列コンテナパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、ブロック生成ファクトリ（block_factory）による子ブロックの動的追加・削除・
        1始まり連番振り直し・0件時高さ縮小（height=1）・一覧データ取得/復元・非活性伝播を管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        block_factory: Callable[[dict[str, Any], int], FwsTimelinePartBase],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ブロック生成ファクトリを保持します。
            ブロックコンテナの生成および初期高さ設定は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加ブロックへのカード選択イベント再帰バインド関数。
            block_factory: Callable[[dict[str, Any], int], FwsTimelinePartBase] - 子ブロック生成ファクトリ。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self.frm_blocks: ttk.Frame
        """ttk.Frame - 子ブロック配置コンテナフレーム"""
        self.blocks: list[FwsTimelinePartBase] = []
        """list[FwsTimelinePartBase] - 保持中の子ブロックリスト"""
        self._block_factory: Callable[[dict[str, Any], int], FwsTimelinePartBase] = block_factory
        """Callable[[dict[str, Any], int], FwsTimelinePartBase] - 子ブロック生成ファクトリ"""
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 選択イベント再帰バインド関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            ブロック配列コンテナのUIを構築・配置します。
        Description:
            子ブロック配置用フレーム（frm_blocks）を生成・配置し、初期0件状態として高さ1pxを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_blocks = ttk.Frame(self)
        self.frm_blocks.pack(fill=tk.X)
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def add_block(
        self,
        block_data: dict[str, Any],
    ) -> FwsTimelinePartBase:
        """
        Summary:
            ブロックデータから子ブロックを生成して末尾へ追加します。
        Description:
            block_factory を用いて 1始まり連番付きで子ブロックを生成し、build_ui() を呼び出してから pack 配置し、
            on_bind_select で選択イベントを再帰バインドします。
        Args:
            block_data: dict[str, Any] - ブロック初期データ辞書。
        Returns:
            FwsTimelinePartBase - 生成・追加された子ブロックインスタンス。
        """
        block_index: int = len(self.blocks) + 1
        block: FwsTimelinePartBase = self._block_factory(block_data, block_index)
        block.build_ui()
        block.pack(fill=tk.X, pady=(0, 4))
        self._on_bind_select(block)
        self.blocks.append(block)
        return block

    def delete_block(self, block: FwsTimelinePartBase) -> None:
        """
        Summary:
            指定ブロックを削除し、残存ブロック番号の振り直しと変更通知を行います。
        Description:
            対象ブロックを管理リストから除外して破棄し、残存ブロックへ set_block_index(1始まり) を適用します。
            0件になった場合は height=1 でコンテナ高さを縮小し、on_change() を通知します。
        Args:
            block: FwsTimelinePartBase - 削除対象のブロックインスタンス。
        Returns:
            None - 戻り値なし。
        """
        if block in self.blocks:
            self.blocks.remove(block)
        block.destroy()
        for idx, current_block in enumerate(self.blocks, start=1):
            if hasattr(current_block, "set_block_index"):
                getattr(current_block, "set_block_index")(idx)
        if not self.blocks:
            self.frm_blocks.configure(height=1)
            self.configure(height=1)
        self.on_change()

    def clear_blocks(self) -> None:
        """
        Summary:
            保持中の全ブロックを破棄・クリアします。
        Description:
            全子ブロックを destroy してリストを空にし、コンテナ高さを height=1 に縮小します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in list(self.blocks):
            block.destroy()
        self.blocks.clear()
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            保持している全ブロックのデータをリスト形式で取得します。
        Description:
            blocks の先頭から順に各ブロックの get_data() を収集して返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - ブロックデータ辞書のリスト。
        """
        return [block.get_data() for block in self.blocks]

    def set_data(self, data: Any) -> None:
        """
        Summary:
            ブロックデータリストから子ブロック群を再構築します。
        Description:
            既存ブロックをクリアした上で、data が list の場合に各要素辞書からブロックを順次生成します。
        Args:
            data: Any - ブロックデータ辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_blocks()
        if not isinstance(data, list):
            return
        for block_data in data:
            if isinstance(block_data, dict):
                self.add_block(block_data)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            保持している全子ブロックへ活性/非活性状態を伝播します。
        Description:
            各子ブロックの set_disabled() を呼び出し、コンテナへテーマを適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        for block in self.blocks:
            block.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion


class FwsTimelinePartLedDeviceTable(FwsTimelinePartBase):
    """
    Summary:
        事前LED確認対象機器（ホスト名・機種名）複数行テーブルパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、左ペインの機器情報（device_provider）からホスト名候補を取得する
        コンボボックス、選択ホスト名に応じた読み取り専用（非活性）機種名エントリー、機種追加ボタン、
        および行削除ボタンを備えた複数行テーブルを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            機器情報プロバイダ、変更通知コールバック、および選択イベントバインド関数を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加行へのカード選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 選択イベント再帰バインド関数"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置グリッドコンテナフレーム"""
        self.btn_add: ttk.Button
        """ttk.Button - 機種追加ボタン"""
        self.rows: list[FwsTimelineLedDeviceRow] = []
        """list[FwsTimelineLedDeviceRow] - 明細行インスタンス保持リスト"""
        self._row_counter: int = 1
        """int - グリッド行番号カウンタ"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            テーブルのヘッダー行およびグリッドコンテナを構築・配置します。
        Description:
            機種追加ボタン、ホスト名ヘッダー、機種名ヘッダー、操作ヘッダーの4列グリッド構成を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_rows = ttk.Frame(self, padding=4, style="Border.TFrame")
        self.frm_rows.pack(fill=tk.X, expand=True)
        self.frm_rows.columnconfigure(0, weight=0)
        self.frm_rows.columnconfigure(1, weight=1, uniform="led_device_cols")
        self.frm_rows.columnconfigure(2, weight=1, uniform="led_device_cols")
        self.frm_rows.columnconfigure(3, weight=0)

        self.btn_add = ttk.Button(
            self.frm_rows,
            text="機種追加",
            width=8,
            command=self._on_add_click,
        )
        self.btn_add.grid(row=0, column=0, padx=2, pady=(0, 4))

        lbl_hdr_hostname: ttk.Label = ttk.Label(self.frm_rows, text="ホスト名", anchor=tk.W)
        lbl_hdr_hostname.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))

        lbl_hdr_model: ttk.Label = ttk.Label(self.frm_rows, text="機種名", anchor=tk.W)
        lbl_hdr_model.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))

        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))

    def get_hostname_candidates(self) -> list[str]:
        """
        Summary:
            左ペイン機器情報から重複除去済みのホスト名候補一覧を取得します。
        Description:
            device_provider() から取得した機器リストを走査し、非空の hostname を出現順・重複除去で返却します。
        Args:
            なし
        Returns:
            list[str] - ホスト名候補文字列リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for device in self._device_provider():
            hostname: str = str(device.get("hostname", "")).strip()
            if hostname and hostname not in seen:
                seen.add(hostname)
                candidates.append(hostname)
        return candidates

    def resolve_model_by_hostname(self, hostname: str) -> str:
        """
        Summary:
            指定されたホスト名に対応する機種名を左ペイン機器情報から解決します。
        Description:
            device_provider() 内の機器レコードから hostname が完全一致する最初の機種名を返却します。
            該当なしの場合は空文字を返却します。
        Args:
            hostname: str - 検索対象のホスト名。
        Returns:
            str - 対応する機種名文字列（該当なし時は空文字）。
        """
        target: str = hostname.strip()
        if not target:
            return ""
        for device in self._device_provider():
            if str(device.get("hostname", "")).strip() == target:
                return str(device.get("model_name", "")).strip()
        return ""

    def filter_combobox(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
        """
        Summary:
            指定コンボボックスの選択肢を現在の入力文字列で部分一致絞り込みします。
        Description:
            前後空白除去・小文字化したキーワードで大文字小文字を無視した部分一致フィルタを適用します。
        Args:
            combobox: ttk.Combobox - 絞り込み対象のコンボボックス。
            candidates: list[str] - 全候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        norm_key: str = str(combobox.get()).strip().lower()
        filtered: list[str] = [item for item in candidates if norm_key in item.lower()]
        combobox.configure(values=filtered)

    def refresh_dropdown_values(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
        """
        Summary:
            指定コンボボックスのドロップダウン選択肢を最新候補で更新します。
        Description:
            入力値が候補と完全一致する場合は全候補を、それ以外は部分一致絞り込み候補を設定します。
        Args:
            combobox: ttk.Combobox - 更新対象のコンボボックス。
            candidates: list[str] - 最新の全候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        current_text: str = str(combobox.get()).strip()
        if current_text in candidates:
            combobox.configure(values=candidates)
        else:
            self.filter_combobox(combobox, candidates)

    def add_row(
        self,
        hostname: str = "",
        model_name: str = "",
        notify: bool = False,
    ) -> FwsTimelineLedDeviceRow:
        """
        Summary:
            ホスト名・機種名の明細行を1行追加します。
        Description:
            FwsTimelineLedDeviceRow を生成してテーブルグリッドへ配置し、選択イベント再帰バインド、
            テーマ適用、現在の非活性状態同期、および必要に応じた変更通知を行います。
        Args:
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期表示機種名（デフォルト ""）。
            notify: bool - 追加後に on_change を発火する場合は True（デフォルト False）。
        Returns:
            FwsTimelineLedDeviceRow - 生成された明細行インスタンス。
        """
        row: FwsTimelineLedDeviceRow = FwsTimelineLedDeviceRow(
            table=self,
            current_row=self._row_counter,
            hostname=hostname,
            model_name=model_name,
        )
        row.build_ui()
        self._row_counter += 1
        self.rows.append(row)
        self._on_bind_select(self.frm_rows)
        if self._is_disabled:
            row.set_disabled(True)
        fws_util_lib_style.apply_widget_theme(self)
        if notify:
            self._notify_change()
        return row

    def clear_rows(self) -> None:
        """
        Summary:
            保持している全明細行を破棄・クリアします。
        Description:
            全明細行の delete(notify=False) を呼び出し、rows リストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in list(self.rows):
            row.delete(notify=False)
        self.rows.clear()

    def get_data(self) -> list[dict[str, str]]:
        """
        Summary:
            全明細行のホスト名・機種名データ辞書リストを取得します。
        Description:
            現在表示中の各明細行から hostname と model_name を収集して返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - [{"hostname": ..., "model_name": ...}, ...] 形式のリスト。
        """
        return [row.get_data() for row in self.rows]

    def set_data(self, data: Any) -> None:
        """
        Summary:
            保存済みデータリストから明細行群を復元します。
        Description:
            既存行をクリアした上で、data が list の場合に各辞書から明細行を再生成します。
        Args:
            data: Any - 明細行データ辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_rows()
        if not isinstance(data, list):
            return
        for item in data:
            if isinstance(item, dict):
                self.add_row(
                    hostname=str(item.get("hostname", "")).strip(),
                    model_name=str(item.get("model_name", "")).strip(),
                    notify=False,
                )

    def refresh_from_devices(self) -> None:
        """
        Summary:
            左ペイン機器情報の更新に合わせて全行のホスト名候補と対応機種名を最新化します。
        Description:
            各行のホスト名コンボボックス候補を更新し、選択中ホスト名に対応する機種名が
            左ペインに見つかった場合は機種名表示を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_from_devices()

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            テーブル全体および全明細行の活性/非活性状態を切り替えます。
        Description:
            機種追加ボタンおよび各行のコンボボックス・削除ボタンの state を切り替え、
            機種名欄は常に非編集（readonly/disabled）を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        self.btn_add.configure(state="disabled" if is_disabled else "normal")
        for row in self.rows:
            row.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)

    def notify_row_change(self) -> None:
        """
        Summary:
            明細行からの変更通知を親コールバックへ伝播します。
        Description:
            内部の _notify_change() を呼び出してオートセーブを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._notify_change()
    #endregion

    #region Private Methods
    def _on_add_click(self) -> None:
        """
        Summary:
            機種追加ボタン押下時の行追加処理を行います。
        Description:
            空の明細行を1行追加し、変更通知を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.add_row(notify=True)
    #endregion


class FwsTimelineLedDeviceRow:
    """
    Summary:
        事前LED確認対象機器テーブル明細行クラス。
    Description:
        ホスト名選択Combobox、対応する機種名表示用の非活性（readonly）Entry、および削除Buttonを
        グリッド配置で管理し、選択時の機種名自動補完・曖昧検索・自己削除を行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsTimelinePartLedDeviceTable,
        current_row: int,
        hostname: str = "",
        model_name: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブル、グリッド行番号、および初期表示値を保持します。
        Args:
            table: FwsTimelinePartLedDeviceTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の行番号。
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期表示機種名（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsTimelinePartLedDeviceTable = table
        """FwsTimelinePartLedDeviceTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self._hostname: str = hostname
        """str - 初期表示ホスト名"""
        self._model_name: str = model_name
        """str - 初期表示機種名"""
        self.cmb_hostname: ttk.Combobox
        """ttk.Combobox - ホスト名選択コンボボックス"""
        self.ent_model_name: ttk.Entry
        """ttk.Entry - 機種名表示用非活性（readonly）エントリー"""
        self.btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            明細行のウィジェットを生成しグリッド配置します。
        Description:
            column 1 にホスト名Combobox、column 2 に読み取り専用機種名Entry、
            column 3 に削除Buttonを配置し、候補更新・機種名補完イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_hostname = ttk.Combobox(
            self.table.frm_rows,
            width=1,
            values=self.table.get_hostname_candidates(),
            postcommand=self._on_hostname_postcommand,
        )
        self.ent_model_name = ttk.Entry(self.table.frm_rows, width=1, state="readonly")
        self.btn_delete = ttk.Button(
            self.table.frm_rows,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )

        self.cmb_hostname.set(self._hostname)
        self._set_model_text(self._model_name)

        self.cmb_hostname.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_model_name.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)

        self.cmb_hostname.bind("<KeyRelease>", self._on_hostname_key_release)
        self.cmb_hostname.bind("<<ComboboxSelected>>", self._on_hostname_commit)
        self.cmb_hostname.bind("<Return>", self._on_hostname_commit)
        self.cmb_hostname.bind("<FocusOut>", self._on_hostname_commit)

    def delete(self, notify: bool = True) -> None:
        """
        Summary:
            明細行ウィジェットを破棄し親テーブルから除外します。
        Description:
            保持するウィジェットをすべて破棄し、rows リストから自身を削除した上で
            必要に応じて親テーブルへ変更通知を行います。
        Args:
            notify: bool - 削除後に変更通知を発火する場合は True（デフォルト True）。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_hostname.destroy()
        self.ent_model_name.destroy()
        self.btn_delete.destroy()
        if self in self.table.rows:
            self.table.rows.remove(self)
        if notify:
            self.table.notify_row_change()

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行のホスト名と機種名を取得します。
        Description:
            前後空白を除去した hostname および model_name の辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - {"hostname": ..., "model_name": ...} 形式の辞書。
        """
        return {
            "hostname": str(self.cmb_hostname.get()).strip(),
            "model_name": str(self.ent_model_name.get()).strip(),
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            明細行各ウィジェットの活性/非活性状態を切り替えます。
        Description:
            非活性時は全ウィジェットを disabled とし、活性復帰時はホスト名Comboboxと削除Buttonを normal、
            機種名Entryを readonly へ設定します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        if is_disabled:
            self.cmb_hostname.configure(state="disabled")
            self.ent_model_name.configure(state="disabled")
            self.btn_delete.configure(state="disabled")
        else:
            self.cmb_hostname.configure(state="normal")
            self.ent_model_name.configure(state="readonly")
            self.btn_delete.configure(state="normal")

    def refresh_from_devices(self) -> None:
        """
        Summary:
            左ペイン機器情報に合わせてホスト名候補および対応機種名を更新します。
        Description:
            ドロップダウン候補を再設定し、現在のホスト名に対応する機種名が存在すれば表示を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_hostname.configure(values=self.table.get_hostname_candidates())
        current_host: str = str(self.cmb_hostname.get()).strip()
        resolved_model: str = self.table.resolve_model_by_hostname(current_host)
        if resolved_model:
            self._set_model_text(resolved_model)
    #endregion

    #region Private Methods
    def _set_model_text(self, model_name: str) -> None:
        """
        Summary:
            読み取り専用機種名エントリーの表示文字列を更新します。
        Description:
            現在状態を一時的に normal にして文字列を書き換えた後、元の状態（readonly または disabled）へ戻します。
        Args:
            model_name: str - 表示する機種名文字列。
        Returns:
            None - 戻り値なし。
        """
        prev_state: str = str(self.ent_model_name.cget("state"))
        self.ent_model_name.configure(state="normal")
        self.ent_model_name.delete(0, tk.END)
        if model_name:
            self.ent_model_name.insert(0, model_name)
        self.ent_model_name.configure(state="disabled" if prev_state == "disabled" else "readonly")

    def _on_hostname_postcommand(self) -> None:
        """
        Summary:
            ホスト名コンボボックス展開前処理を行います。
        Description:
            最新のホスト名候補一覧に基づきドロップダウンリストを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.table.refresh_dropdown_values(self.cmb_hostname, self.table.get_hostname_candidates())

    def _on_hostname_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            ホスト名キー入力時の曖昧絞り込みを行います。
        Description:
            入力文字列でホスト名候補一覧を部分一致絞り込みします。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.table.filter_combobox(self.cmb_hostname, self.table.get_hostname_candidates())

    def _on_hostname_commit(self, _event: Any = None) -> None:
        """
        Summary:
            ホスト名確定時の機種名自動反映および変更通知を行います。
        Description:
            現在入力されているホスト名に対応する機種名を解決して機種名Entryへ設定し、
            親テーブルへ変更通知を発火します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        current_host: str = str(self.cmb_hostname.get()).strip()
        resolved_model: str = self.table.resolve_model_by_hostname(current_host)
        self._set_model_text(resolved_model)
        self.table.notify_row_change()

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時の行削除処理を行います。
        Description:
            自身の delete(notify=True) を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.delete(notify=True)
    #endregion


class _FwsTimelinePartPrepListBase(FwsTimelinePartBase):
    """
    Summary:
        事前準備生成ブロックリスト共通基底クラス。
    Description:
        FwsTimelinePartBase を継承し、事前準備の作業内容生成で作成される明細ブロック群
        （現行機確認・予備機確認）の生成・クリア・データ取得・復元・非活性伝播を共通管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            変更通知コールバックおよびカード選択イベント再帰バインド関数を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 生成ブロックへの選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 選択イベント再帰バインド関数"""
        self.frm_blocks: ttk.Frame
        """ttk.Frame - 明細ブロック配置コンテナフレーム"""
        self.device_blocks: list[_FwsTimelinePrepBlockBase] = []
        """list[_FwsTimelinePrepBlockBase] - 生成済み明細ブロック保持リスト"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            リスト配置用コンテナフレームを構築・配置します。
        Description:
            子ブロック配置フレームを生成し、初期0件時の高さ1pxを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_blocks = ttk.Frame(self)
        self.frm_blocks.pack(fill=tk.X, expand=True)
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def clear_blocks(self) -> None:
        """
        Summary:
            保持している全ブロックを破棄・クリアします。
        Description:
            全ブロックを destroy してリストを空にし、コンテナ高さを1pxへ縮小します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in list(self.device_blocks):
            block.destroy()
        self.device_blocks.clear()
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全ブロックの入力データを辞書リストとして取得します。
        Description:
            表示順に従って各明細ブロックの get_data() 結果を返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - 明細別入力データ辞書リスト。
        """
        return [block.get_data() for block in self.device_blocks]

    def set_data(self, data: Any) -> None:
        """
        Summary:
            データリストから明細ブロック群を再構築します。
        Description:
            既存ブロックをクリアした上で、data が list の場合に各要素辞書から
            明細ブロックを順次生成・配置し、テーマ・選択バインド・非活性状態を同期します。
        Args:
            data: Any - 明細データ辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_blocks()
        if not isinstance(data, list):
            return
        for item_data in data:
            if not isinstance(item_data, dict):
                continue
            block: _FwsTimelinePrepBlockBase = self._create_block(item_data)
            block.build_ui()
            block.pack(fill=tk.X, expand=True, pady=(0, 4))
            self._on_bind_select(block)
            if self._is_disabled:
                block.set_disabled(True)
            self.device_blocks.append(block)
        fws_util_lib_style.apply_widget_theme(self)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            配下の全ブロックへ活性/非活性状態を伝播します。
        Description:
            各明細ブロックの set_disabled() を呼び出し、テーマを再適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        for block in self.device_blocks:
            block.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> _FwsTimelinePrepBlockBase:
        """
        Summary:
            要素データ辞書に対応する明細ブロックを生成します。
        Description:
            各サブクラスでオーバーライドし、対応するブロックインスタンスを返却します。
        Args:
            item_data: dict[str, Any] - ブロック初期データ辞書。
        Returns:
            _FwsTimelinePrepBlockBase - 生成された明細ブロック。
        """
        raise NotImplementedError
    #endregion


class FwsTimelinePartPrepDeviceList(_FwsTimelinePartPrepListBase):
    """
    Summary:
        事前準備生成機器情報リストパーツクラス。
    Description:
        _FwsTimelinePartPrepListBase を継承し、FwsTimelinePrepDeviceBlock の生成を担当します。
    """

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelinePrepDeviceBlock:
        """
        Summary:
            機器データ辞書から FwsTimelinePrepDeviceBlock を生成します。
        Args:
            item_data: dict[str, Any] - 機器情報および交換予定パーツ情報を含む辞書。
        Returns:
            FwsTimelinePrepDeviceBlock - 生成された機器ブロック。
        """
        return FwsTimelinePrepDeviceBlock(
            self.frm_blocks,
            device_data=item_data,
            on_change=self.on_change,
        )
    #endregion


class FwsTimelinePartPrepSpareList(_FwsTimelinePartPrepListBase):
    """
    Summary:
        事前準備生成予備品情報リストパーツクラス。
    Description:
        _FwsTimelinePartPrepListBase を継承し、FwsTimelinePrepSpareBlock の生成を担当します。
    """

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelinePrepSpareBlock:
        """
        Summary:
            予備品データ辞書から FwsTimelinePrepSpareBlock を生成します。
        Args:
            item_data: dict[str, Any] - 予備品情報（rm_number, model_name, serial_number）を含む辞書。
        Returns:
            FwsTimelinePrepSpareBlock - 生成された予備品ブロック。
        """
        return FwsTimelinePrepSpareBlock(
            self.frm_blocks,
            spare_data=item_data,
            on_change=self.on_change,
        )
    #endregion


class _FwsTimelinePrepBlockBase(FwsTimelinePartBase):
    """
    Summary:
        事前準備生成明細ブロック共通基底クラス。
    Description:
        FwsTimelinePartBase を継承し、ラベル密着型エントリーの生成および活性/非活性同期の共通処理を提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、管理対象エントリーリストを準備します。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, style="Border.TFrame", padding=6, **kwargs)
        self._entries: list[FwsTimelinePartEntry] = []
        """list[FwsTimelinePartEntry] - ブロック内エントリーパーツ一覧"""
    #endregion

    #region Public Methods
    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブロック内全エントリーパーツの活性/非活性状態を切り替えます。
        Description:
            全子エントリーの set_disabled() を呼び出し、非活性解除時には
            各エントリーの readonly / normal 設定を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        for entry_part in self._entries:
            entry_part.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _create_entry(
        self,
        label: str,
        value: str,
        is_readonly: bool,
        indent_px: int,
    ) -> FwsTimelinePartEntry:
        """
        Summary:
            指定ラベル・初期値・活性設定で1行エントリーパーツを生成・配置します。
        Description:
            FwsTimelinePartEntry を生成して初期値を設定し、自動見出し幅（ラベルとエントリーを密着配置）と
            指定インデント付きで縦積み配置します。
        Args:
            label: str - 左側見出し表示文言。
            value: str - 初期表示文字列。
            is_readonly: bool - 非活性（読み取り専用）とする場合は True。
            indent_px: int - 左側インデント幅（ピクセル）。
        Returns:
            FwsTimelinePartEntry - 生成されたエントリーパーツ。
        """
        part: FwsTimelinePartEntry = FwsTimelinePartEntry(
            self,
            on_change=self.on_change,
            is_readonly=is_readonly,
            label=label,
            label_width=0,
            label_padx=(0, 2),
        )
        part.build_ui()
        if value:
            part.set_data(value)
        part.pack(fill=tk.X, expand=True, padx=(indent_px, 0), pady=(0, 2))
        self._entries.append(part)
        return part
    #endregion


class FwsTimelinePrepDeviceBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        事前準備生成機器1台分の明細ブロックパーツクラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、ホスト名（非活性）、機種名（非活性）、およびインデント付きの
        ラック名（活性）・筐体シリアル（活性）・各交換予定パーツシリアル（活性）を縦並びで配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象機器の初期データ辞書を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_data: dict[str, Any] - 機器情報および交換予定パーツ情報を含む辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._device_data: dict[str, Any] = dict(device_data)
        """dict[str, Any] - 機器別初期データ辞書"""
        self.ent_hostname: FwsTimelinePartEntry
        """FwsTimelinePartEntry - ホスト名表示用非活性（readonly）パーツ"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 機種名表示用非活性（readonly）パーツ"""
        self.ent_rack_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - ラック名入力パーツ"""
        self.ent_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 筐体シリアル入力パーツ"""
        self.part_serial_rows: list[tuple[str, FwsTimelinePartEntry]] = []
        """list[tuple[str, FwsTimelinePartEntry]] - (交換パーツ名, シリアル入力パーツ) の保持リスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            機器1台分の表示・入力項目を指定順で構築・配置します。
        Description:
            ホスト名（非活性）、機種名（非活性）、およびインデント付きのラック名（活性）、
            筐体シリアル（活性）、交換予定パーツごとの「{パーツ名}シリアル」（活性）を順に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        raw_parts: Any = self._device_data.get("planned_parts", [])
        planned_parts: list[dict[str, Any]] = (
            [p for p in raw_parts if isinstance(p, dict)]
            if isinstance(raw_parts, list)
            else []
        )

        self.ent_hostname = self._create_entry(
            label="ホスト名:",
            value=str(self._device_data.get("hostname", "")).strip(),
            is_readonly=True,
            indent_px=0,
        )
        self.ent_model_name = self._create_entry(
            label="機種名:",
            value=str(self._device_data.get("model_name", "")).strip(),
            is_readonly=True,
            indent_px=0,
        )
        self.ent_rack_name = self._create_entry(
            label="ラック名:",
            value=str(self._device_data.get("rack_name", "")).strip(),
            is_readonly=False,
            indent_px=15,
        )
        self.ent_serial_number = self._create_entry(
            label="筐体シリアル:",
            value=str(self._device_data.get("serial_number", "")).strip(),
            is_readonly=False,
            indent_px=15,
        )

        self.part_serial_rows.clear()
        for part in planned_parts:
            part_name: str = str(part.get("part_name", "")).strip()
            part_label: str = f"{part_name}シリアル:" if part_name else "パーツシリアル:"
            ent_part_serial: FwsTimelinePartEntry = self._create_entry(
                label=part_label,
                value=str(part.get("serial_number", "")).strip(),
                is_readonly=False,
                indent_px=15,
            )
            self.part_serial_rows.append((part_name, ent_part_serial))

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            機器1台分の表示・入力データを辞書形式で取得します。
        Description:
            ホスト名、機種名、ラック名、筐体シリアル、および交換予定パーツごとの
            パーツ名・シリアル番号を辞書化して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 機器1台分のデータ辞書。
        """
        return {
            "hostname": self.ent_hostname.get_data(),
            "model_name": self.ent_model_name.get_data(),
            "rack_name": self.ent_rack_name.get_data(),
            "serial_number": self.ent_serial_number.get_data(),
            "planned_parts": [
                {
                    "part_name": part_name,
                    "serial_number": ent_part_serial.get_data(),
                }
                for part_name, ent_part_serial in self.part_serial_rows
            ],
        }
    #endregion


class FwsTimelinePrepSpareBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        事前準備生成予備品1行分の明細ブロックパーツクラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、背番号（非活性）、型番（非活性）、
        およびインデント付きのシリアル（活性）を縦並びで配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        spare_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象予備品の初期データ辞書を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            spare_data: dict[str, Any] - 予備品情報辞書（rm_number, model_name, serial_number）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._spare_data: dict[str, Any] = dict(spare_data)
        """dict[str, Any] - 予備品別初期データ辞書"""
        self.ent_rm_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 背番号表示用非活性（readonly）パーツ"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 型番表示用非活性（readonly）パーツ"""
        self.ent_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - シリアル入力パーツ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            予備品1件分の表示・入力項目を指定順で構築・配置します。
        Description:
            背番号（非活性）、型番（非活性）、およびインデント付きのシリアル（活性）を順に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self.ent_rm_number = self._create_entry(
            label="背番号:",
            value=str(self._spare_data.get("rm_number", "")).strip(),
            is_readonly=True,
            indent_px=0,
        )
        self.ent_model_name = self._create_entry(
            label="型番:",
            value=str(self._spare_data.get("model_name", "")).strip(),
            is_readonly=True,
            indent_px=0,
        )
        self.ent_serial_number = self._create_entry(
            label="シリアル:",
            value=str(self._spare_data.get("serial_number", "")).strip(),
            is_readonly=False,
            indent_px=15,
        )

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            予備品1件分の表示・入力データを辞書形式で取得します。
        Description:
            背番号、型番、およびシリアル番号を辞書化して返却します。
        Args:
            なし
        Returns:
            dict[str, str] - {"rm_number": ..., "model_name": ..., "serial_number": ...} 形式の辞書。
        """
        return {
            "rm_number": self.ent_rm_number.get_data(),
            "model_name": self.ent_model_name.get_data(),
            "serial_number": self.ent_serial_number.get_data(),
        }
    #endregion


class FwsTimelinePartLedCheckDeviceList(_FwsTimelinePartPrepListBase):
    """
    Summary:
        事前LED確認箇所ブロックリストパーツクラス。
    Description:
        _FwsTimelinePartPrepListBase を継承し、LED確認箇所生成ボタンで生成される
        機器別の FwsTimelineLedCheckDeviceBlock 群の構築・状態管理を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        checksheet_path_resolver: Callable[[str], str] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            フォルダ・ファイル起動コールバックおよび機種名からチェックシートパスを解決する関数を保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 生成ブロックへの選択イベント再帰バインド関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック。
            on_file_double_click: Callable[[str], None] - ファイルダブルクリック時コールバック。
            checksheet_path_resolver: Callable[[str], str] | None - 機種名からチェックシートフォルダパスを解決する関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, on_bind_select=on_bind_select, **kwargs)
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - チェックシートフォルダクリック時コールバック"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック"""
        self._checksheet_path_resolver: Callable[[str], str] | None = checksheet_path_resolver
        """Callable[[str], str] | None - 機種名からのチェックシートパス解決関数"""
    #endregion

    #region Public Methods
    def refresh_checksheets(self) -> None:
        """
        Summary:
            生成済み全ブロックのチェックシートリンクおよびファイル一覧を再取得・更新します。
        Description:
            配下の各 FwsTimelineLedCheckDeviceBlock に対して refresh_checksheet() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in self.device_blocks:
            if isinstance(block, FwsTimelineLedCheckDeviceBlock):
                block.refresh_checksheet()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelineLedCheckDeviceBlock:
        """
        Summary:
            対象機器データ辞書から FwsTimelineLedCheckDeviceBlock を生成します。
        Args:
            item_data: dict[str, Any] - ホスト名・機種名・チェックシートパス・LED明細行リストを含む辞書。
        Returns:
            FwsTimelineLedCheckDeviceBlock - 生成されたLED確認箇所ブロック。
        """
        return FwsTimelineLedCheckDeviceBlock(
            self.frm_blocks,
            device_data=item_data,
            on_change=self.on_change,
            on_bind_select=self._on_bind_select,
            on_folder_click=self._on_folder_click,
            on_file_double_click=self._on_file_double_click,
            checksheet_path_resolver=self._checksheet_path_resolver,
        )
    #endregion


class FwsTimelineLedCheckDeviceBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        事前LED確認対象機器1台分のLED確認箇所ブロッククラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、ホスト名（非活性）、機種名（非活性）、インデント付きの
        チェックシートハイパーリンク、3行表示スクロール可能なチェックシートファイル名一覧ウィジェット
        （指定フォルダ直下のファイル名のみ表示・ダブルクリックでOS標準アプリ起動）、
        および行追加・削除対応のLED確認明細テーブルを配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_data: dict[str, Any],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        checksheet_path_resolver: Callable[[str], str] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象機器初期データ・各種コールバックおよびパス解決関数を保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_data: dict[str, Any] - ホスト名・機種名・チェックシートパス・LED明細行データを含む辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的追加行への選択イベント再帰バインド関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック。
            on_file_double_click: Callable[[str], None] - ファイルダブルクリック時コールバック。
            checksheet_path_resolver: Callable[[str], str] | None - 機種名からチェックシートパスを解決する関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._device_data: dict[str, Any] = dict(device_data)
        """dict[str, Any] - 機器別初期データ辞書"""
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 選択イベント再帰バインド関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - ファイルダブルクリック時コールバック"""
        self._checksheet_path_resolver: Callable[[str], str] | None = checksheet_path_resolver
        """Callable[[str], str] | None - 機種名からのチェックシートパス解決関数"""
        self._checksheet_path: str = ""
        """str - 現在表示・参照中のチェックシートフォルダパス"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self._led_row_counter: int = 1
        """int - LED確認明細行グリッド配置用行番号カウンタ"""
        self._header_labels: list[ttk.Label] = []
        """list[ttk.Label] - LED確認明細テーブルヘッダラベル群"""
        self.ent_hostname: FwsTimelinePartEntry
        """FwsTimelinePartEntry - ホスト名表示用非活性（readonly）パーツ"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 機種名表示用非活性（readonly）パーツ"""
        self.lbl_checksheet: ttk.Label
        """ttk.Label - チェックシート項目見出しラベル"""
        self.txt_checksheet: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - チェックシートフォルダハイパーリンク"""
        self.lst_checksheet_files: fws_view_component_lib_folder_file_list.FwsViewComponentLibFolderFileList
        """fws_view_component_lib_folder_file_list.FwsViewComponentLibFolderFileList - チェックシートファイル名一覧ウィジェット（3行表示）"""
        self.frm_led_items: ttk.Frame
        """ttk.Frame - LED確認明細テーブル配置コンテナフレーム"""
        self.btn_add_row: ttk.Button
        """ttk.Button - LED確認明細行追加ボタン"""
        self.led_rows: list[FwsTimelineLedCheckItemRow] = []
        """list[FwsTimelineLedCheckItemRow] - LED確認明細行インスタンスリスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            機器1台分のLED確認箇所UIを構築・配置します。
        Description:
            ホスト名（非活性）、機種名（非活性）、インデント付きのチェックシートハイパーリンク、
            3行高さのスクロール可能なフォルダ内ファイル名一覧ウィジェット、および行追加＋開始No/終了No/LED名称/状態
            明細テーブルを順に配置し、初期明細行を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self.led_rows.clear()
        self._header_labels.clear()
        self._led_row_counter = 1

        hostname: str = str(self._device_data.get("hostname", "")).strip()
        model_name: str = str(self._device_data.get("model_name", "")).strip()

        self.ent_hostname = self._create_entry(
            label="ホスト名:",
            value=hostname,
            is_readonly=True,
            indent_px=0,
        )
        self.ent_model_name = self._create_entry(
            label="機種名:",
            value=model_name,
            is_readonly=True,
            indent_px=0,
        )

        # チェックシートフォルダハイパーリンク行（一段インデント）
        frm_checksheet: ttk.Frame = ttk.Frame(self)
        frm_checksheet.pack(fill=tk.X, expand=True, padx=(15, 0), pady=(0, 2))
        frm_checksheet.columnconfigure(1, weight=1)
        self.lbl_checksheet = ttk.Label(frm_checksheet, text="チェックシート:", anchor=tk.W)
        self.lbl_checksheet.grid(row=0, column=0, sticky="nw", padx=(0, 2))
        self.txt_checksheet = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            frm_checksheet,
            width=1,
        )
        self.txt_checksheet.set_callbacks(self._on_checksheet_link_click)
        self.txt_checksheet.grid(row=0, column=1, sticky="ew")

        # ファイル名一覧ウィジェット（3行表示、指定フォルダ直下ファイルのみ）
        frm_files: ttk.Frame = ttk.Frame(self)
        frm_files.pack(fill=tk.X, expand=True, padx=(15, 0), pady=(0, 4))
        self.lst_checksheet_files = fws_view_component_lib_folder_file_list.FwsViewComponentLibFolderFileList(
            frm_files,
            height=3,
            on_file_double_click=self._on_file_double_click,
        )
        self.lst_checksheet_files.pack(fill=tk.X, expand=True)

        # チェックシートパス解決およびファイル一覧反映
        saved_path: str = str(self._device_data.get("checksheet_path", "")).strip()
        if not saved_path and self._checksheet_path_resolver is not None and model_name:
            saved_path = self._checksheet_path_resolver(model_name)
        self._apply_checksheet_path(saved_path)

        # LED確認明細テーブル（一段インデント）
        self.frm_led_items = ttk.Frame(self)
        self.frm_led_items.pack(fill=tk.X, expand=True, padx=(15, 0), pady=(2, 0))
        self.frm_led_items.columnconfigure(0, weight=0)
        self.frm_led_items.columnconfigure(1, weight=0)
        self.frm_led_items.columnconfigure(2, weight=0)
        self.frm_led_items.columnconfigure(3, weight=0)
        self.frm_led_items.columnconfigure(4, weight=1)
        self.frm_led_items.columnconfigure(5, weight=1)
        self.frm_led_items.columnconfigure(6, weight=0)

        self.btn_add_row = ttk.Button(
            self.frm_led_items,
            text="行追加",
            width=7,
            command=self._on_add_led_row_click,
        )
        self.btn_add_row.grid(row=0, column=0, sticky="w", padx=(0, 4), pady=(0, 2))

        header_specs: tuple[tuple[int, str, str, int], ...] = (
            (1, "開始No", "w", 0),
            (3, "終了No", "w", 0),
            (4, "LED名称", "ew", 0),
            (5, "状態", "ew", 0),
            (6, "操作", "ew", 6),
        )
        for col_idx, title, sticky_val, lbl_width in header_specs:
            lbl_kwargs: dict[str, Any] = {
                "text": title,
                "anchor": tk.CENTER if col_idx == 6 else tk.W,
            }
            if lbl_width > 0:
                lbl_kwargs["width"] = lbl_width
            lbl_hdr: ttk.Label = ttk.Label(self.frm_led_items, **lbl_kwargs)
            lbl_hdr.grid(row=0, column=col_idx, sticky=sticky_val, padx=2, pady=(0, 2))
            self._header_labels.append(lbl_hdr)

        raw_rows: Any = self._device_data.get("led_rows")
        if isinstance(raw_rows, list):
            for row_data in raw_rows:
                if isinstance(row_data, dict):
                    self.add_led_row(
                        start_no=str(row_data.get("start_no", "")).strip(),
                        end_no=str(row_data.get("end_no", "")).strip(),
                        led_name=str(row_data.get("led_name", "")).strip(),
                        led_status=str(row_data.get("led_status", "")).strip(),
                        notify=False,
                    )
        else:
            self.add_led_row(notify=False)

    def add_led_row(
        self,
        start_no: str = "",
        end_no: str = "",
        led_name: str = "",
        led_status: str = "",
        notify: bool = True,
    ) -> FwsTimelineLedCheckItemRow:
        """
        Summary:
            LED確認明細行を1行追加します。
        Description:
            開始No〜終了No・LED名称・状態・削除ボタンの1行を生成配置し、
            選択イベント再帰バインド、非活性状態同期、およびテーマ再適用を行います。
        Args:
            start_no: str - 初期開始No（デフォルト ""）。
            end_no: str - 初期終了No（デフォルト ""）。
            led_name: str - 初期LED名称（デフォルト ""）。
            led_status: str - 初期状態文字列（デフォルト ""）。
            notify: bool - 追加後に変更通知を発火する場合は True（デフォルト True）。
        Returns:
            FwsTimelineLedCheckItemRow - 追加された明細行インスタンス。
        """
        row: FwsTimelineLedCheckItemRow = FwsTimelineLedCheckItemRow(
            block=self,
            current_row=self._led_row_counter,
            start_no=start_no,
            end_no=end_no,
            led_name=led_name,
            led_status=led_status,
        )
        row.build_ui()
        self._led_row_counter += 1
        self.led_rows.append(row)
        self._on_bind_select(self.frm_led_items)
        if self._is_disabled:
            row.set_disabled(True)
        fws_util_lib_style.apply_widget_theme(self)
        if notify:
            self.on_change()
        return row

    def refresh_checksheet(self) -> None:
        """
        Summary:
            機種名からチェックシートフォルダパスとファイル一覧を再解決して画面へ反映します。
        Description:
            checksheet_path_resolver が設定されており機種名が非空の場合はパスを再解決し、
            対象フォルダ直下のファイル名一覧を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        model_name: str = self.ent_model_name.get_data()
        target_path: str = self._checksheet_path
        if self._checksheet_path_resolver is not None and model_name:
            target_path = self._checksheet_path_resolver(model_name)
        self._apply_checksheet_path(target_path)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            ブロック内の表示情報および全LED確認明細行データを辞書形式で取得します。
        Description:
            hostname、model_name、checksheet_path、および led_rows（各明細行データ辞書配列）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - LED確認箇所ブロックのデータ辞書。
        """
        return {
            "hostname": self.ent_hostname.get_data(),
            "model_name": self.ent_model_name.get_data(),
            "checksheet_path": self._checksheet_path,
            "led_rows": [row.get_data() for row in self.led_rows],
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブロック内の全ウィジェット・チェックシート操作・明細行の活性/非活性を切り替えます。
        Description:
            基底クラスのホスト名・機種名エントリー切替に加え、見出しラベル・ファイル名一覧・
            行追加ボタン・全LED確認明細行の state を更新します。ハイパーリンク内部テキストの常時 disabled は保護します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        self._is_disabled = is_disabled
        state_val: str = "disabled" if is_disabled else "normal"
        self.lbl_checksheet.configure(state=state_val)
        self.lst_checksheet_files.set_disabled(is_disabled)
        self.btn_add_row.configure(state=state_val)
        for lbl_hdr in self._header_labels:
            lbl_hdr.configure(state=state_val)
        for row in self.led_rows:
            row.set_disabled(is_disabled)
        fws_util_lib_style.apply_widget_theme(self)

    def notify_row_change(self) -> None:
        """
        Summary:
            明細行からの入力変更・削除通知を親コールバックへ伝播します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.on_change()
    #endregion

    #region Private Methods
    def _apply_checksheet_path(self, folder_path: str) -> None:
        """
        Summary:
            チェックシートフォルダパスをリンクおよびファイル名一覧ウィジェットへ反映します。
        Args:
            folder_path: str - 表示・走査対象のチェックシートフォルダパス。
        Returns:
            None - 戻り値なし。
        """
        trimmed_path: str = folder_path.strip()
        self._checksheet_path = trimmed_path
        if trimmed_path:
            self.txt_checksheet.set_link(trimmed_path, trimmed_path)
        else:
            self.txt_checksheet.set_link("", "")
        self.lst_checksheet_files.set_folder_path(trimmed_path)

    def _on_checksheet_link_click(self, _target: str) -> None:
        """
        Summary:
            チェックシートハイパーリンククリック時にフォルダ起動コールバックを呼び出します。
        Args:
            _target: str - リンク設定パス（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or not self._checksheet_path:
            return
        self._on_folder_click(
            [self._checksheet_path],
            "チェックシートフォルダの選択",
            "該当するチェックシートフォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _on_add_led_row_click(self) -> None:
        """
        Summary:
            行追加ボタン押下時に空のLED確認明細行を1行追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.add_led_row(notify=True)
    #endregion


class FwsTimelineLedCheckItemRow:
    """
    Summary:
        LED確認箇所ブロック内の1明細行（開始No〜終了No、LED名称、状態、削除）クラス。
    Description:
        01〜99の入力可能Combobox2つ（〜区切り）、LED名称・状態の活性Entry、および削除Buttonを
        グリッド配置で管理し、変更時の即時通知と自己削除を提供します。
    """

    LED_NUMBER_VALUES: tuple[str, ...] = tuple(f"{idx:02d}" for idx in range(1, 100))
    """tuple[str, ...] - 開始No/終了Noコンボボックス候補（01〜99）"""

    #region Constructor
    def __init__(
        self,
        block: FwsTimelineLedCheckDeviceBlock,
        current_row: int,
        start_no: str = "",
        end_no: str = "",
        led_name: str = "",
        led_status: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Args:
            block: FwsTimelineLedCheckDeviceBlock - 所属する親LED確認箇所ブロック。
            current_row: int - 配置先グリッド行番号。
            start_no: str - 初期開始No。
            end_no: str - 初期終了No。
            led_name: str - 初期LED名称。
            led_status: str - 初期状態。
        Returns:
            None - 戻り値なし。
        """
        self.block: FwsTimelineLedCheckDeviceBlock = block
        """FwsTimelineLedCheckDeviceBlock - 所属する親LED確認箇所ブロック"""
        self.current_row: int = current_row
        """int - 配置先グリッド行番号"""
        self._start_no: str = start_no
        """str - 初期開始No"""
        self._end_no: str = end_no
        """str - 初期終了No"""
        self._led_name: str = led_name
        """str - 初期LED名称"""
        self._led_status: str = led_status
        """str - 初期状態"""
        self.cmb_start_no: ttk.Combobox
        """ttk.Combobox - 開始No入力・選択コンボボックス（01〜99）"""
        self.lbl_tilde: ttk.Label
        """ttk.Label - 範囲区切りラベル（~）"""
        self.cmb_end_no: ttk.Combobox
        """ttk.Combobox - 終了No入力・選択コンボボックス（01〜99）"""
        self.ent_led_name: ttk.Entry
        """ttk.Entry - LED名称入力エントリー"""
        self.ent_led_status: ttk.Entry
        """ttk.Entry - 状態入力エントリー"""
        self.btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            明細行各ウィジェットを生成し親グリッドへ配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        parent: ttk.Frame = self.block.frm_led_items
        self.cmb_start_no = ttk.Combobox(
            parent,
            width=4,
            values=self.LED_NUMBER_VALUES,
            state="normal",
        )
        self.lbl_tilde = ttk.Label(parent, text="~", anchor=tk.CENTER)
        self.cmb_end_no = ttk.Combobox(
            parent,
            width=4,
            values=self.LED_NUMBER_VALUES,
            state="normal",
        )
        self.ent_led_name = ttk.Entry(parent, width=10)
        self.ent_led_status = ttk.Entry(parent, width=10)
        self.btn_delete = ttk.Button(
            parent,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )

        if self._start_no:
            self.cmb_start_no.set(self._start_no)
        if self._end_no:
            self.cmb_end_no.set(self._end_no)
        if self._led_name:
            self.ent_led_name.insert(0, self._led_name)
        if self._led_status:
            self.ent_led_status.insert(0, self._led_status)

        self.cmb_start_no.grid(row=self.current_row, column=1, sticky="w", padx=2, pady=2)
        self.lbl_tilde.grid(row=self.current_row, column=2, sticky="ns", padx=1, pady=2)
        self.cmb_end_no.grid(row=self.current_row, column=3, sticky="w", padx=2, pady=2)
        self.ent_led_name.grid(row=self.current_row, column=4, sticky="ew", padx=2, pady=2)
        self.ent_led_status.grid(row=self.current_row, column=5, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=6, sticky="ew", padx=2, pady=2)

        for cmb in (self.cmb_start_no, self.cmb_end_no):
            cmb.bind("<<ComboboxSelected>>", self._on_value_commit)
            cmb.bind("<Return>", self._on_value_commit)
            cmb.bind("<FocusOut>", self._on_value_commit)
        for ent in (self.ent_led_name, self.ent_led_status):
            ent.bind("<Return>", self._on_value_commit)
            ent.bind("<FocusOut>", self._on_value_commit)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の入力値辞書を取得します。
        Returns:
            dict[str, str] - {"start_no", "end_no", "led_name", "led_status"} の辞書。
        """
        return {
            "start_no": str(self.cmb_start_no.get()).strip(),
            "end_no": str(self.cmb_end_no.get()).strip(),
            "led_name": str(self.ent_led_name.get()).strip(),
            "led_status": str(self.ent_led_status.get()).strip(),
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            明細行各ウィジェットの活性/非活性を切り替えます。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        state_val: str = "disabled" if is_disabled else "normal"
        self.cmb_start_no.configure(state=state_val)
        self.lbl_tilde.configure(state=state_val)
        self.cmb_end_no.configure(state=state_val)
        self.ent_led_name.configure(state=state_val)
        self.ent_led_status.configure(state=state_val)
        self.btn_delete.configure(state=state_val)

    def delete(self, notify: bool = True) -> None:
        """
        Summary:
            明細行ウィジェットを破棄し親ブロックから自身を除外します。
        Args:
            notify: bool - 削除後に変更通知を発火する場合は True（デフォルト True）。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_start_no.destroy()
        self.lbl_tilde.destroy()
        self.cmb_end_no.destroy()
        self.ent_led_name.destroy()
        self.ent_led_status.destroy()
        self.btn_delete.destroy()
        if self in self.block.led_rows:
            self.block.led_rows.remove(self)
        if notify:
            self.block.notify_row_change()
    #endregion

    #region Private Methods
    def _on_value_commit(self, _event: Any = None) -> None:
        """
        Summary:
            各入力ウィジェット確定時に親ブロックへ変更通知を伝播します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.block.notify_row_change()

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時の行削除処理を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.delete(notify=True)
    #endregion
#endregion
