"""
Summary:
    時系列補足UI共通基底および最小パーツコンポーネントモジュール。
Description:
    プロバイダ・コンテキスト束ね用データクラス（FwsTimelinePartProviders, FwsTimelineItemContext）、
    パーツ共通基底 FwsTimelinePartBase、基本UIパーツ群
    （FwsTimelinePartHeaderSkip, FwsTimelinePartLabel, FwsTimelinePartText, FwsTimelinePartEntry,
    FwsTimelinePartCombo, FwsTimelinePartCheck, FwsTimelinePartMemoCheck,
    _FwsTimelineDraggableBlockBase, FwsTimelinePartBlockList）、
    および事前準備・LED確認・交換パーツブロックリスト／明細ブロック群を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.47.0.0
"""
#region imports
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import partial
import re
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Mapping, Sequence

from fws_lib.tkinter.util import fws_util_lib_style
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
    onsite_spare_provider: Callable[[], list[dict[str, str]]]
    """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
    on_folder_click: Callable[[list[str], str, str], None]
    """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    on_file_double_click: Callable[[str], None]
    """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
    building_name_provider: Callable[[], str]
    """Callable[[], str] - 左ペイン現在ビル名取得プロバイダ関数"""
    checksheet_path_resolver: Callable[[str], str]
    """Callable[[str], str] - 機種名からチェックシートフォルダパスを解決する関数"""
    device_note_images_provider: Callable[[str], list[dict[str, str]]]
    """Callable[[str], list[dict[str, str]]] - 機種注意事項画像一覧プロバイダ関数"""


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
def format_circled_index(index: int) -> str:
    """
    Summary:
        0始まりの連番を丸数字（①, ②...）表記へ変換します。
    Description:
        0〜19（1〜20番目）は Unicode 丸数字（①〜⑳）を返却し、20以上は "(N)" 形式で返却します。
    Args:
        index: int - 0始まり連番インデックス。
    Returns:
        str - 丸数字または括弧付き番号文字列。
    """
    if 0 <= index < 20:
        return chr(0x2460 + index)
    return f"({index + 1})"


def filter_valid_planned_parts(raw_parts: Any) -> list[dict[str, str]]:
    """
    Summary:
        交換予定パーツ一覧からパーツ名・シリアル番号の双方が空のレコードを除外します。
    Description:
        リスト以外の入力や非辞書要素を無視し、part_name または serial_number のいずれかに
        空白除去後の非空文字列を含む要素のみを整形済み辞書リストとして返却します。
    Args:
        raw_parts: Any - 交換予定パーツ生データ。
    Returns:
        list[dict[str, str]] - 有効な交換予定パーツ辞書リスト。
    """
    if not isinstance(raw_parts, list):
        return []
    valid_parts: list[dict[str, str]] = []
    for part in raw_parts:
        if not isinstance(part, dict):
            continue
        part_name: str = str(part.get("part_name", "")).strip()
        serial_number: str = str(part.get("serial_number", "")).strip()
        if part_name or serial_number:
            valid_parts.append(
                {
                    "part_name": part_name,
                    "serial_number": serial_number,
                }
            )
    return valid_parts


def filter_valid_prep_spares(raw_spares: Any) -> list[dict[str, str]]:
    """
    Summary:
        予備品一覧から背番号・型番・シリアル番号のすべてが空のレコードを除外します。
    Description:
        リスト以外の入力や非辞書要素を無視し、rm_number・model_name・serial_number のいずれかに
        空白除去後の非空文字列を含む要素のみを整形済み辞書リストとして返却します。
    Args:
        raw_spares: Any - 予備品生データ。
    Returns:
        list[dict[str, str]] - 有効な予備品辞書リスト。
    """
    if not isinstance(raw_spares, list):
        return []
    valid_spares: list[dict[str, str]] = []
    for spare in raw_spares:
        if not isinstance(spare, dict):
            continue
        rm_number: str = str(spare.get("rm_number", "")).strip()
        model_name: str = str(spare.get("model_name", "")).strip()
        serial_number: str = str(spare.get("serial_number", "")).strip()
        if rm_number or model_name or serial_number:
            valid_spares.append(
                {
                    "rm_number": rm_number,
                    "model_name": model_name,
                    "serial_number": serial_number,
                }
            )
    return valid_spares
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
        FwsTimelinePartBase を継承し、見出しラベル付きの ttk.Entry パーツを提供します。
        is_readonly=True の場合は読み取り専用（選択・コピー可能）で動作し、非活性復帰時も readonly を維持します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        label: str = "",
        label_width: int = 0,
        label_padx: tuple[int, int] = (0, 6),
        is_readonly: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出しラベル設定および読み取り専用フラグを保持し、ウィジェット参照属性を宣言します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            label_width: int - 左側見出しラベルの幅指定（0以下の場合は自動幅、デフォルト: 0）。
            label_padx: tuple[int, int] - 左側見出しラベルの左右余白（デフォルト: (0, 6)）。
            is_readonly: bool - 読み取り専用（選択・コピーのみ）とする場合は True（デフォルト: False）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._label: str = label
        """str - 左側見出し表示文言"""
        self._label_width: int = label_width
        """int - 左側見出しラベルの幅指定"""
        self._label_padx: tuple[int, int] = label_padx
        """tuple[int, int] - 左側見出しラベルの左右余白"""
        self._is_readonly: bool = is_readonly
        """bool - 読み取り専用（readonly）フラグ"""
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
            右に ttk.Entry を配置し、通常入力時のみ FocusOut 変更通知をバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_title = self._build_side_label(self._label, self._label_width, padx=self._label_padx)
        initial_state: str = "readonly" if self._is_readonly else "normal"
        self.ent_input = ttk.Entry(self, width=1, state=initial_state)
        self.ent_input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        if not self._is_readonly:
            self.ent_input.bind("<FocusOut>", self._notify_change)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            エントリーの活性/非活性状態を切り替えます。
        Description:
            基底クラスの非活性切替を実行した上で、活性復帰時に _is_readonly が True の場合は
            readonly 状態を維持し、ドラッグ選択・コピー可能とします。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        if not is_disabled and self._is_readonly:
            self.ent_input.configure(state="readonly")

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
            readonly または disabled 状態であっても一時的に normal へ戻して既存内容をクリア・挿入し、
            元の state を復元します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        prev_state: str = str(self.ent_input.cget("state"))
        if prev_state in ("readonly", "disabled"):
            self.ent_input.configure(state="normal")
        text_val: str = "" if val is None else str(val)
        self.ent_input.delete(0, tk.END)
        if text_val:
            self.ent_input.insert(0, text_val)
        if prev_state in ("readonly", "disabled"):
            self.ent_input.configure(state=prev_state)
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


class _FwsTimelineDraggableBlockBase(FwsTimelinePartBase):
    """
    Summary:
        ドラッグ並び替え・削除ヘッダ付きブロック共通基底クラス。
    Description:
        FwsTimelinePartBase を継承し、左端「⠿」ドラッグハンドル・連番タイトルラベル・
        右端削除ボタンからなるヘッダ行構築、連番タイトル更新、ヘッダ活性/非活性同期、
        および最後の1件削除時クリアインターフェースを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        title_prefix: str,
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、タイトル接頭辞・削除・D&D・選択バインド各コールバックおよび
            ヘッダ管理属性を初期化します。
        Args:
            master: tk.Widget - 親ウィジェット。
            title_prefix: str - ヘッダタイトル接頭辞（例: "現行機", "予備機", "LED対象機器", "作業 #"）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, style="Border.TFrame", padding=6, **kwargs)
        self._title_prefix: str = title_prefix
        """str - ヘッダタイトル接頭辞"""
        self._block_index: int = 0
        """int - 0始まりブロック連番"""
        self._on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] = on_delete
        """Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック"""
        self._on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] = on_drag_press
        """Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック"""
        self._on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] = on_drag_motion
        """Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック"""
        self._on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] = on_drag_release
        """Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック"""
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self.frm_header: ttk.Frame
        """ttk.Frame - 上部ドラッグ＆削除ヘッダフレーム"""
        self.lbl_drag_handle: ttk.Label
        """ttk.Label - ドラッグ並び替え用つかみハンドルラベル"""
        self.lbl_title: ttk.Label
        """ttk.Label - ブロック連番タイトルラベル"""
        self.btn_delete: ttk.Button
        """ttk.Button - ブロック削除ボタン"""
    #endregion

    #region Public Methods
    def set_block_index(self, index: int) -> None:
        """
        Summary:
            ブロックの連番タイトル表示を更新します。
        Description:
            0始まり連番を受け取り、_format_block_title(index) の整形結果を lbl_title へ反映します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            None - 戻り値なし。
        """
        self._block_index = index
        self.lbl_title.configure(text=self._format_block_title(index))

    def clear_values(self) -> None:
        """
        Summary:
            ブロック内の入力値を初期状態へクリアします。
        Description:
            最後の1ブロック削除時に各サブクラスでオーバーライドして入力項目を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raise NotImplementedError
    #endregion

    #region Private Methods
    def _build_drag_header(self) -> None:
        """
        Summary:
            ブロック最上部のドラッグハンドル＋連番タイトル＋削除ボタンヘッダ行を構築・配置します。
        Description:
            左側に「⠿」ハンドルと連番タイトルラベル、右側に「削除」ボタンを配置し、
            「⠿」ラベル（self.lbl_drag_handle）のみへドラッグ＆ドロップイベントと移動カーソルをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_header = ttk.Frame(self)
        self.frm_header.pack(fill=tk.X, pady=(0, 4))

        self.lbl_drag_handle = ttk.Label(
            self.frm_header,
            text="⠿",
            cursor="fleur",
        )
        self.lbl_drag_handle.pack(side=tk.LEFT, padx=(0, 3))

        self.lbl_title = ttk.Label(
            self.frm_header,
            text=self._format_block_title(self._block_index),
        )
        self.lbl_title.pack(side=tk.LEFT)

        self.btn_delete = ttk.Button(
            self.frm_header,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )
        self.btn_delete.pack(side=tk.RIGHT)

        self.lbl_drag_handle.bind("<ButtonPress-1>", partial(self._on_drag_press, self), add="+")
        self.lbl_drag_handle.bind("<B1-Motion>", partial(self._on_drag_motion, self), add="+")
        self.lbl_drag_handle.bind("<ButtonRelease-1>", partial(self._on_drag_release, self), add="+")

    def _format_block_title(self, index: int) -> str:
        """
        Summary:
            0始まり連番に対応するブロック見出し文字列を整形します。
        Description:
            デフォルト実装として "{_title_prefix}{format_circled_index(index)}" を返却します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            str - 整形済み見出し文字列。
        """
        return f"{self._title_prefix}{format_circled_index(index)}"

    def _set_header_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ヘッダ内ウィジェット（削除ボタン・タイトル・ドラッグハンドル）の活性/非活性を同期します。
        Description:
            is_disabled に応じて btn_delete、lbl_title、および lbl_drag_handle の state と
            ドラッグハンドルのカーソル表示を更新します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        state_val: str = "disabled" if is_disabled else "normal"
        drag_cursor: str = "" if is_disabled else "fleur"
        self.btn_delete.configure(state=state_val)
        self.lbl_title.configure(state=state_val)
        self.lbl_drag_handle.configure(state=state_val, cursor=drag_cursor)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時に親リストの削除・クリアコールバックを呼び出します。
        Description:
            _on_delete へ自身を渡してブロックの削除または入力クリアを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_delete(self)
    #endregion


class FwsTimelinePartBlockList(FwsTimelinePartBase):
    """
    Summary:
        行追加・削除・D&D並び替え対応の汎用ネストブロック配列コンテナパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、初期空1ブロック補完（allow_empty=True時は0件表示および0件時専用追加バー表示）、
        各ブロック直下への「行追加」ボタン1対1ペア配置、任意位置の直後挿入、2件以上削除・最後の1件入力クリア
        （allow_empty=True時は0件まで削除可）、およびヘッダ「⠿」限定ドラッグ＆ドロップ並び替え
        （2pxアクセント色ドロップインジケータ付き）と非活性制御を一元管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        block_factory: Callable[[dict[str, Any]], _FwsTimelineDraggableBlockBase] | None = None,
        allow_empty: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            変更通知コールバック、選択イベントバインド関数、任意の子ブロック生成ファクトリ、
            0件許容フラグ、ブロック管理リスト・行追加バー辞書、およびドラッグ＆ドロップ並び替え状態属性を初期化します。
        Args:
            master: tk.Widget - 親ウィジェット。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加ブロックへのカード選択イベント再帰バインド関数。
            block_factory: Callable[[dict[str, Any]], _FwsTimelineDraggableBlockBase] | None - 子ブロック生成ファクトリ（省略時はサブクラスで _create_block を実装）。
            allow_empty: bool - 0件表示および最後の1件削除を許容する場合は True。デフォルトは False。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 選択イベント再帰バインド関数"""
        self._block_factory: Callable[[dict[str, Any]], _FwsTimelineDraggableBlockBase] | None = block_factory
        """Callable[[dict[str, Any]], _FwsTimelineDraggableBlockBase] | None - 子ブロック生成ファクトリ"""
        self._allow_empty: bool = allow_empty
        """bool - 0件表示および最後の1件削除を許容するフラグ"""
        self.frm_blocks: ttk.Frame
        """ttk.Frame - 子ブロック配置コンテナフレーム"""
        self._frm_empty_add_bar: ttk.Frame
        """ttk.Frame - ブロック0件時に表示する行追加バーフレーム"""
        self._btn_empty_add: ttk.Button
        """ttk.Button - ブロック0件時に表示する行追加ボタン"""
        self.blocks: list[_FwsTimelineDraggableBlockBase] = []
        """list[_FwsTimelineDraggableBlockBase] - 生成済み子ブロック保持リスト"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self._block_add_bars: dict[_FwsTimelineDraggableBlockBase, tuple[ttk.Frame, ttk.Button]] = {}
        """dict[_FwsTimelineDraggableBlockBase, tuple[ttk.Frame, ttk.Button]] - ブロック別行追加バー辞書"""
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - ドラッグ＆ドロップ挿入位置インジケータ"""
        self._drag_block: _FwsTimelineDraggableBlockBase | None = None
        """_FwsTimelineDraggableBlockBase | None - ドラッグ中の対象ブロック"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._is_dragging: bool = False
        """bool - ドラッグ移動中フラグ"""
        self._drag_target_index: int = -1
        """int - ドラッグ中の挿入予定ギャップインデックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            リストコンテナ、ドロップインジケータ、0件時行追加バー、および初期ブロックを構築・配置します。
        Description:
            子ブロック配置フレーム、2pxアクセント色のドロップインジケータ、および0件時用行追加ボタンバーを生成し、
            allow_empty 設定に応じて初期状態の空1ブロックまたは0件時行追加ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_blocks = ttk.Frame(self)
        self.frm_blocks.pack(fill=tk.X, expand=True)
        self.frm_blocks.configure(height=1)
        self.configure(height=1)
        self._frm_drop_indicator = tk.Frame(
            self.frm_blocks,
            height=2,
            background=self._get_accent_color(),
        )
        self._frm_empty_add_bar = ttk.Frame(self.frm_blocks)
        self._btn_empty_add = ttk.Button(
            self._frm_empty_add_bar,
            text="行追加",
            command=self._on_add_empty_click,
        )
        self._btn_empty_add.pack(side=tk.LEFT)
        self._on_bind_select(self._frm_empty_add_bar)
        self.set_data([])

    def clear_blocks(self) -> None:
        """
        Summary:
            保持している全ブロックおよび行追加ボタンバーを破棄・クリアします。
        Description:
            ドラッグ状態をリセットし、0件時用行追加ボタンバーを非表示にした上で、
            全ブロックおよび紐づく行追加ボタンバーを破棄してコンテナ高さを1pxへ縮小します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        self._frm_empty_add_bar.pack_forget()
        for block in list(self.blocks):
            if block in self._block_add_bars:
                frm_bar, _ = self._block_add_bars.pop(block)
                frm_bar.destroy()
            block.destroy()
        self._block_add_bars.clear()
        self.blocks.clear()
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全ブロックの入力データを辞書リストとして取得します。
        Description:
            表示順に従って各子ブロックの get_data() 結果を返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - ブロック別入力データ辞書リスト。
        """
        return [block.get_data() for block in self.blocks]

    def set_data(self, data: Any) -> None:
        """
        Summary:
            データリストから子ブロック群を再構築します（allow_empty=False の空時は空1ブロック補完）。
        Description:
            既存ブロックと行追加ボタンバーをクリアした上で、data がリストの場合は各要素辞書から
            ブロック＋行追加ボタンペアを構築します。結果が0件かつ allow_empty=False の場合は
            空の1ブロックを補完表示し、allow_empty=True の場合は0件のまま行追加ボタンを表示します。
        Args:
            data: Any - ブロックデータ辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_blocks()
        if isinstance(data, list):
            for item_data in data:
                if isinstance(item_data, dict):
                    self._insert_block_at(len(self.blocks), item_data)
        if not self.blocks and not self._allow_empty:
            self._insert_block_at(0, {})
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            配下の全ブロックおよび各行追加ボタンへ活性/非活性状態を伝播します。
        Description:
            非活性時はドラッグ状態をリセットし、各ブロック、各行追加ボタン、および0件時行追加ボタンの
            state を切り替えた上でテーマを再適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        if is_disabled:
            self._reset_drag_state()
        btn_state: str = "disabled" if is_disabled else "normal"
        self._btn_empty_add.configure(state=btn_state)
        for block in self.blocks:
            block.set_disabled(is_disabled)
            if block in self._block_add_bars:
                _, btn_add = self._block_add_bars[block]
                btn_add.configure(state=btn_state)
        fws_util_lib_style.apply_widget_theme(self)

    def refresh_candidates(self) -> None:
        """
        Summary:
            配下の事前準備・LED確認ブロックのコンボボックスドロップダウン候補一覧を最新化します。
        Description:
            _FwsTimelinePrepBlockBase サブクラスの各ブロックに対して refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in self.blocks:
            if isinstance(block, _FwsTimelinePrepBlockBase):
                block.refresh_candidates()

    def delete_block(self, target_block: _FwsTimelineDraggableBlockBase) -> None:
        """
        Summary:
            ブロック削除ボタン押下時の削除または入力クリア処理を行います。
        Description:
            2件以上ある場合、または allow_empty=True の場合は対象ブロックと直下の行追加ボタンバーを破棄して再配置し、
            0件になった場合はコンテナ高さを1pxへ縮小します。
            allow_empty=False かつ最後の1件の場合は削除せず clear_values() で入力内容をすべて初期値へクリアします。
        Args:
            target_block: _FwsTimelineDraggableBlockBase - 削除対象のブロックインスタンス。
        Returns:
            None - 戻り値なし。
        """
        if len(self.blocks) > 1 or self._allow_empty:
            if target_block in self.blocks:
                self.blocks.remove(target_block)
            if target_block in self._block_add_bars:
                frm_bar, _ = self._block_add_bars.pop(target_block)
                frm_bar.destroy()
            target_block.destroy()
            self._repack_items()
            if not self.blocks:
                self.frm_blocks.configure(height=1)
                self.configure(height=1)
        else:
            target_block.clear_values()
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def on_block_drag_press(self, block: _FwsTimelineDraggableBlockBase, event: Any) -> None:
        """
        Summary:
            ブロックヘッダ押下時にドラッグ並び替え開始準備を行います。
        Description:
            非活性時は抑止し、活性時のみドラッグ対象ブロックおよび開始Y座標を記録します。
        Args:
            block: _FwsTimelineDraggableBlockBase - 押下されたブロックインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled:
            return
        self._drag_block = block
        self._drag_start_y = int(event.y_root)
        self._is_dragging = False
        self._drag_target_index = -1

    def on_block_drag_motion(self, block: _FwsTimelineDraggableBlockBase, event: Any) -> None:
        """
        Summary:
            ブロックドラッグ中の移動しきい値判定・挿入位置算出・インジケータ更新を行います。
        Description:
            開始Y座標から5px以上移動した時点でドラッグモードに入り、各ブロック中央Y座標から
            挿入ギャップインデックスを算出してドロップインジケータを更新します。
        Args:
            block: _FwsTimelineDraggableBlockBase - ドラッグ中のブロックインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or self._drag_block is not block:
            return
        y_root: int = int(event.y_root)
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y) < 5:
                return
            self._is_dragging = True
            self.configure(cursor="fleur")

        target_index: int = self._calc_drop_index(y_root)
        if target_index != self._drag_target_index:
            self._drag_target_index = target_index
            self._show_drop_indicator(target_index)

    def on_block_drag_release(self, block: _FwsTimelineDraggableBlockBase, _event: Any) -> None:
        """
        Summary:
            ブロックドロップ時に並び替え確定および再配置・変更通知を行います。
        Description:
            インジケータ非表示・カーソル復帰を行い、ドラッグ移動によって位置が変化した場合のみ
            blocks を並び替えて _repack_items()・テーマ適用・変更通知を実行します。
        Args:
            block: _FwsTimelineDraggableBlockBase - ドロップされたブロックインスタンス。
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_block is not block:
            return
        was_dragging: bool = self._is_dragging
        target_index: int = self._drag_target_index
        self._reset_drag_state()
        if not was_dragging or target_index < 0 or block not in self.blocks:
            return

        old_index: int = self.blocks.index(block)
        new_index: int = target_index - 1 if target_index > old_index else target_index
        if new_index == old_index:
            return

        self.blocks.pop(old_index)
        self.blocks.insert(new_index, block)
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> _FwsTimelineDraggableBlockBase:
        """
        Summary:
            要素データ辞書に対応する子ブロックを生成します。
        Description:
            block_factory が設定されている場合はそれを呼び出して子ブロックを生成し、
            未設定の場合はサブクラスでのオーバーライドを要求します。
        Args:
            item_data: dict[str, Any] - ブロック初期データ辞書。
        Returns:
            _FwsTimelineDraggableBlockBase - 生成された子ブロック。
        """
        if self._block_factory is not None:
            return self._block_factory(item_data)
        raise NotImplementedError

    def _insert_block_at(
        self,
        index: int,
        item_data: dict[str, Any],
    ) -> _FwsTimelineDraggableBlockBase:
        """
        Summary:
            指定インデックス位置へブロックと直下の行追加ボタンバーを生成・登録します。
        Description:
            ブロックを生成して build_ui() を呼び出し、対応する行追加ボタンバーを作成して
            選択イベントバインドおよび現在非活性状態を同期した上で管理リスト・辞書へ挿入します。
        Args:
            index: int - 挿入先の0始まりインデックス。
            item_data: dict[str, Any] - ブロック初期データ辞書。
        Returns:
            _FwsTimelineDraggableBlockBase - 生成・挿入された子ブロック。
        """
        block: _FwsTimelineDraggableBlockBase = self._create_block(item_data)
        block.build_ui()

        frm_bar: ttk.Frame = ttk.Frame(self.frm_blocks)
        btn_add: ttk.Button = ttk.Button(
            frm_bar,
            text="行追加",
            command=partial(self._on_add_after_click, block),
        )
        btn_add.pack(side=tk.LEFT)
        if self._is_disabled:
            block.set_disabled(True)
            btn_add.configure(state="disabled")

        self._on_bind_select(block)
        self._on_bind_select(frm_bar)
        self.blocks.insert(index, block)
        self._block_add_bars[block] = (frm_bar, btn_add)
        return block

    def _on_add_after_click(self, target_block: _FwsTimelineDraggableBlockBase) -> None:
        """
        Summary:
            任意の行追加ボタン押下時に該当ブロック直後へ新しい空ブロックを挿入します。
        Description:
            target_block の次位置に空ブロック＋行追加ボタンペアを挿入し、再配置・テーマ適用・変更通知を行います。
        Args:
            target_block: _FwsTimelineDraggableBlockBase - 押下されたボタンに対応する直前ブロック。
        Returns:
            None - 戻り値なし。
        """
        insert_idx: int = self.blocks.index(target_block) + 1
        self._insert_block_at(insert_idx, {})
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _on_add_empty_click(self) -> None:
        """
        Summary:
            0件時専用行追加ボタン押下時に先頭へ新しい空ブロックを挿入します。
        Description:
            blocks が空の状態で表示される行追加ボタン押下時に空ブロック＋行追加ボタンペアを先頭へ挿入し、
            再配置・テーマ適用・変更通知を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._insert_block_at(0, {})
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _get_accent_color(self) -> str:
        """
        Summary:
            現在テーマに応じたアクセントカラーコードを取得します。
        Description:
            is_dark_mode() に応じて DARK_PALETTE または LIGHT_PALETTE の accent_bg を返却します。
        Args:
            なし
        Returns:
            str - アクセント背景カラーコード。
        """
        palette: dict[str, str] = (
            fws_util_lib_style.DARK_PALETTE
            if fws_util_lib_style.is_dark_mode()
            else fws_util_lib_style.LIGHT_PALETTE
        )
        return palette["accent_bg"]

    def _calc_drop_index(self, y_root: int) -> int:
        """
        Summary:
            カーソルY座標からブロック間の挿入ギャップインデックスを算出します。
        Description:
            各ブロックの中央Y座標（winfo_rooty() + winfo_height() // 2）と y_root を比較し、
            0〜len(blocks) の挿入インデックスを返却します。
        Args:
            y_root: int - カーソルのスクリーンY座標。
        Returns:
            int - 挿入ギャップインデックス（0〜len(blocks)）。
        """
        for idx, current_block in enumerate(self.blocks):
            center_y: int = current_block.winfo_rooty() + (current_block.winfo_height() // 2)
            if y_root < center_y:
                return idx
        return len(self.blocks)

    def _show_drop_indicator(self, target_index: int) -> None:
        """
        Summary:
            ドロップ位置インジケータを指定ギャップ位置に表示します。
        Description:
            現在テーマのアクセント色を背景に設定し、target_index に応じた位置へ pack 配置します。
        Args:
            target_index: int - 挿入ギャップインデックス（0〜len(blocks)）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        self._frm_drop_indicator.pack_forget()
        if target_index < len(self.blocks):
            self._frm_drop_indicator.pack(
                fill=tk.X,
                pady=1,
                before=self.blocks[target_index],
            )
        else:
            self._frm_drop_indicator.pack(fill=tk.X, pady=1)

    def _reset_drag_state(self) -> None:
        """
        Summary:
            ドラッグ＆ドロップに関する内部状態および表示を初期化します。
        Description:
            ドロップ位置インジケータを非表示にし、カーソルを標準状態に戻した上でドラッグ状態変数をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_block = None
        self._drag_start_y = 0
        self._is_dragging = False
        self._drag_target_index = -1
        try:
            if self._frm_drop_indicator.winfo_exists():
                self._frm_drop_indicator.pack_forget()
            if self.winfo_exists():
                self.configure(cursor="")
        except tk.TclError:
            pass

    def _refresh_block_indices(self) -> None:
        """
        Summary:
            保持している全ブロックの連番タイトルを先頭から振り直します。
        Description:
            blocks の現在順序（0始まりインデックス）に従って各ブロックの
            set_block_index(idx) を呼び出し、タイトルを同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, block in enumerate(self.blocks):
            block.set_block_index(idx)

    def _repack_items(self) -> None:
        """
        Summary:
            blocks の順序通りに全ブロックおよび直下の行追加ボタンバー（0件時は専用行追加バー）を再配置します。
        Description:
            0件時用行追加ボタンバーおよび全ブロック・行追加ボタンバーの pack を解除した上で、
            blocks が空の場合は0件時用行追加ボタンバーのみを pack し、1件以上の場合は
            「[ブロック] ➔ [行追加]ボタン」のペア順序で再 pack し、全ブロックの連番タイトルを振り直してレイアウトを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._frm_empty_add_bar.pack_forget()
        for block in self.blocks:
            block.pack_forget()
            if block in self._block_add_bars:
                frm_bar, _ = self._block_add_bars[block]
                frm_bar.pack_forget()

        if not self.blocks:
            self._frm_empty_add_bar.pack(fill=tk.X, pady=(0, 4))
        else:
            for block in self.blocks:
                block.pack(fill=tk.X, expand=True, pady=(0, 2))
                if block in self._block_add_bars:
                    frm_bar, _ = self._block_add_bars[block]
                    frm_bar.pack(fill=tk.X, pady=(0, 4))
        self._refresh_block_indices()
        self.update_idletasks()
    #endregion


class FwsTimelinePartPrepDeviceList(FwsTimelinePartBlockList):
    """
    Summary:
        事前準備現行機確認ブロックリストパーツクラス。
    Description:
        FwsTimelinePartBlockList を継承し、左ペイン機器プロバイダ連携を備えた
        FwsTimelinePrepDeviceBlock の生成・管理を担当します。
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
            機器情報プロバイダを保持し、基底クラスの初期化および初期空1ブロック準備を行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加ブロックへのカード選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
        super().__init__(master, on_change=on_change, on_bind_select=on_bind_select, **kwargs)
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelinePrepDeviceBlock:
        """
        Summary:
            機器データ辞書から FwsTimelinePrepDeviceBlock を生成します。
        Description:
            device_provider、削除コールバック、D&Dコールバック群、および選択バインド関数を引き継いで
            FwsTimelinePrepDeviceBlock を生成します。
        Args:
            item_data: dict[str, Any] - 機器情報および交換予定パーツ情報を含む辞書。
        Returns:
            FwsTimelinePrepDeviceBlock - 生成された機器ブロック。
        """
        return FwsTimelinePrepDeviceBlock(
            self.frm_blocks,
            device_data=item_data,
            device_provider=self._device_provider,
            on_change=self.on_change,
            on_delete=self.delete_block,
            on_drag_press=self.on_block_drag_press,
            on_drag_motion=self.on_block_drag_motion,
            on_drag_release=self.on_block_drag_release,
            on_bind_select=self._on_bind_select,
        )
    #endregion


class FwsTimelinePartPrepSpareList(FwsTimelinePartBlockList):
    """
    Summary:
        事前準備予備機確認ブロックリストパーツクラス。
    Description:
        FwsTimelinePartBlockList を継承し、左ペイン予備品プロバイダ連携を備えた
        FwsTimelinePrepSpareBlock の生成・管理を担当します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            オンサイト報告予備品情報プロバイダを保持し、基底クラスの初期化を行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加ブロックへのカード選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数"""
        super().__init__(
            master,
            on_change=on_change,
            on_bind_select=on_bind_select,
            allow_empty=True,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelinePrepSpareBlock:
        """
        Summary:
            予備品データ辞書から FwsTimelinePrepSpareBlock を生成します。
        Description:
            onsite_spare_provider、削除コールバック、D&Dコールバック群、および選択バインド関数を引き継いで
            FwsTimelinePrepSpareBlock を生成します。
        Args:
            item_data: dict[str, Any] - 予備品情報（rm_number, model_name, serial_number）を含む辞書。
        Returns:
            FwsTimelinePrepSpareBlock - 生成された予備品ブロック。
        """
        return FwsTimelinePrepSpareBlock(
            self.frm_blocks,
            spare_data=item_data,
            onsite_spare_provider=self._onsite_spare_provider,
            on_change=self.on_change,
            on_delete=self.delete_block,
            on_drag_press=self.on_block_drag_press,
            on_drag_motion=self.on_block_drag_motion,
            on_drag_release=self.on_block_drag_release,
            on_bind_select=self._on_bind_select,
        )
    #endregion


class _FwsTimelinePrepBlockBase(_FwsTimelineDraggableBlockBase):
    """
    Summary:
        事前準備・LED確認明細ブロック共通基底クラス。
    Description:
        _FwsTimelineDraggableBlockBase を継承し、ラベル密着型エントリーおよび
        部分一致フィルタ付きコンボボックスの生成・候補更新・非破壊確定制御、
        およびブロック全体の活性/非活性同期の共通処理を提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        title_prefix: str,
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ドラッグヘッダ付き基底フレームを初期化し、エントリー・コンボボックス管理属性を初期化します。
        Args:
            master: tk.Widget - 親ウィジェット。
            title_prefix: str - ヘッダタイトル接頭辞（例: "現行機", "予備機", "LED対象機器"）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            title_prefix=title_prefix,
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._entries: list[FwsTimelinePartEntry] = []
        """list[FwsTimelinePartEntry] - ブロック内エントリーパーツ一覧"""
        self._comboboxes: list[tuple[ttk.Combobox, ttk.Label, Callable[[], list[str]]]] = []
        """list[tuple[ttk.Combobox, ttk.Label, Callable[[], list[str]]]] - コンボボックス・見出しラベル・候補取得関数タプル一覧"""
        self._last_committed_key: str = ""
        """str - 前回確定・補完済みのキー値"""
        self._spare_provider: Callable[[], list[dict[str, str]]] | None = None
        """Callable[[], list[dict[str, str]]] | None - 予備品情報プロバイダ関数"""
        self._spare_model_entry: FwsTimelinePartEntry | None = None
        """FwsTimelinePartEntry | None - 予備品自動補完先型番エントリー"""
        self._spare_serial_entry: FwsTimelinePartEntry | None = None
        """FwsTimelinePartEntry | None - 予備品自動補完先シリアルエントリー"""
    #endregion

    #region Public Methods
    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブロック内全エントリー・コンボボックス・ヘッダ操作の活性/非活性を切り替えます。
        Description:
            全子エントリー、コンボボックス、およびヘッダ操作（削除ボタン・連番タイトル・ドラッグハンドル）の
            状態を切り替え、テーマを適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)
        for entry_part in self._entries:
            entry_part.set_disabled(is_disabled)
        state_val: str = "disabled" if self._is_disabled else "normal"
        for cmb, lbl_title, _ in self._comboboxes:
            cmb.configure(state=state_val)
            lbl_title.configure(state=state_val)
        self._set_header_disabled(self._is_disabled)
        fws_util_lib_style.apply_widget_theme(self)

    def refresh_candidates(self) -> None:
        """
        Summary:
            ブロック内コンボボックスのドロップダウン候補一覧を最新状態へ更新します。
        Description:
            保持している全コンボボックスに対して候補取得関数を呼び出して values を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for cmb, _, candidates_getter in self._comboboxes:
            cmb.configure(values=candidates_getter())
    #endregion

    #region Private Methods

    def _create_entry(
        self,
        label: str,
        value: str,
        indent_px: int,
        container: tk.Widget | None = None,
        on_change: Callable[[], None] | None = None,
    ) -> FwsTimelinePartEntry:
        """
        Summary:
            指定ラベル・初期値で1行エントリーパーツを生成・配置します。
        Description:
            FwsTimelinePartEntry を生成して初期値を設定し、自動見出し幅（ラベルとエントリーを密着配置）と
            指定インデント付きで縦積み配置します。
        Args:
            label: str - 左側見出し表示文言。
            value: str - 初期表示文字列。
            indent_px: int - 左側インデント幅（ピクセル）。
            container: tk.Widget | None - 配置先親コンテナ（省略時は self）。
            on_change: Callable[[], None] | None - 変更通知コールバック（省略時は self.on_change）。
        Returns:
            FwsTimelinePartEntry - 生成されたエントリーパーツ。
        """
        parent_widget: tk.Widget = container if container is not None else self
        change_callback: Callable[[], None] = on_change if on_change is not None else self.on_change
        part: FwsTimelinePartEntry = FwsTimelinePartEntry(
            parent_widget,
            on_change=change_callback,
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

    def _get_unique_provider_values(
        self,
        provider: Callable[[], Sequence[Mapping[str, Any]]],
        key: str,
    ) -> list[str]:
        """
        Summary:
            プロバイダが返す辞書リストから指定キーの重複除去済み文字列一覧を取得します。
        Description:
            provider() の各レコードを走査し、key に対応する非空文字列を出現順・重複除去で返却します。
        Args:
            provider: Callable[[], Sequence[Mapping[str, Any]]] - レコード一覧取得関数。
            key: str - 抽出対象の辞書キー名。
        Returns:
            list[str] - 重複除去済みの文字列候補リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for record in provider():
            if not isinstance(record, Mapping):
                continue
            val: str = str(record.get(key, "")).strip()
            if val and val not in seen:
                seen.add(val)
                candidates.append(val)
        return candidates

    def _find_provider_record(
        self,
        provider: Callable[[], Sequence[Mapping[str, Any]]],
        key: str,
        target: str,
    ) -> Mapping[str, Any] | None:
        """
        Summary:
            プロバイダが返す辞書リストから指定キー値が一致する最初のレコードを検索します。
        Description:
            target が非空の場合に provider() を走査し、key の値が一致する最初のレコードを返却します。
        Args:
            provider: Callable[[], Sequence[Mapping[str, Any]]] - レコード一覧取得関数。
            key: str - 検索対象の辞書キー名。
            target: str - 一致判定する文字列値。
        Returns:
            Mapping[str, Any] | None - 一致したレコード（該当なし時は None）。
        """
        if not target:
            return None
        for record in provider():
            if isinstance(record, Mapping) and str(record.get(key, "")).strip() == target:
                return record
        return None

    def _create_combo(
        self,
        label: str,
        value: str,
        candidates_getter: Callable[[], list[str]],
        on_commit: Callable[[str, bool], None],
        indent_px: int = 0,
    ) -> ttk.Combobox:
        """
        Summary:
            見出し付き1行コンボボックスを生成・配置し、絞り込みおよび確定イベントをバインドします。
        Description:
            ラベル密着レイアウトの ttk.Combobox(state="normal") を生成して初期値を設定し、
            postcommand・KeyRelease・ComboboxSelected・Return・FocusOut をバインドして返却します。
        Args:
            label: str - 左側見出し表示文言。
            value: str - 初期表示文字列。
            candidates_getter: Callable[[], list[str]] - 最新候補リスト取得関数。
            on_commit: Callable[[str, bool], None] - 値確定時コールバック（確定値, 強制補完フラグ）。
            indent_px: int - 左側インデント幅（ピクセル、デフォルト: 0）。
        Returns:
            ttk.Combobox - 生成されたコンボボックスウィジェット。
        """
        frm_row: ttk.Frame = ttk.Frame(self)
        frm_row.pack(fill=tk.X, expand=True, padx=(indent_px, 0), pady=(0, 2))
        lbl_title: ttk.Label = ttk.Label(frm_row, text=label, anchor=tk.W)
        lbl_title.pack(side=tk.LEFT, padx=(0, 2))

        cmb: ttk.Combobox = ttk.Combobox(
            frm_row,
            width=1,
            state="normal",
            values=candidates_getter(),
        )
        cmb.configure(postcommand=partial(self._on_combo_postcommand, cmb, candidates_getter))
        cmb.set(value)
        cmb.pack(side=tk.LEFT, fill=tk.X, expand=True)

        cmb.bind("<KeyRelease>", partial(self._on_combo_key_release, cmb, candidates_getter))
        cmb.bind("<<ComboboxSelected>>", partial(self._on_combo_selected, cmb, on_commit))
        cmb.bind("<Return>", partial(self._on_combo_commit, cmb, on_commit))
        cmb.bind("<FocusOut>", partial(self._on_combo_commit, cmb, on_commit))

        self._comboboxes.append((cmb, lbl_title, candidates_getter))
        return cmb

    def _filter_combobox_values(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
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

    def _refresh_dropdown_values(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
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
            self._filter_combobox_values(combobox, candidates)

    def _on_combo_postcommand(
        self,
        combobox: ttk.Combobox,
        candidates_getter: Callable[[], list[str]],
    ) -> None:
        """
        Summary:
            コンボボックス展開前コールバックで候補一覧を最新化します。
        Description:
            candidates_getter() の最新候補を取得して _refresh_dropdown_values() を実行します。
        Args:
            combobox: ttk.Combobox - 対象のコンボボックス。
            candidates_getter: Callable[[], list[str]] - 最新候補リスト取得関数。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_dropdown_values(combobox, candidates_getter())

    def _on_combo_key_release(
        self,
        combobox: ttk.Combobox,
        candidates_getter: Callable[[], list[str]],
        _event: Any = None,
    ) -> None:
        """
        Summary:
            コンボボックスのキー入力時に候補を曖昧一致で絞り込みます。
        Description:
            candidates_getter() の最新候補を取得して _filter_combobox_values() を実行します。
        Args:
            combobox: ttk.Combobox - 対象のコンボボックス。
            candidates_getter: Callable[[], list[str]] - 最新候補リスト取得関数。
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._filter_combobox_values(combobox, candidates_getter())

    def _on_combo_selected(
        self,
        combobox: ttk.Combobox,
        on_commit: Callable[[str, bool], None],
        _event: Any = None,
    ) -> None:
        """
        Summary:
            コンボボックス選択確定時に強制補完フラグ付きで確定コールバックを呼び出します。
        Description:
            同一値の再選択時でも自動補完が実行されるよう force_autocomplete=True で on_commit を呼び出します。
        Args:
            combobox: ttk.Combobox - 対象のコンボボックス。
            on_commit: Callable[[str, bool], None] - 値確定時コールバック。
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        on_commit(str(combobox.get()).strip(), True)

    def _on_combo_commit(
        self,
        combobox: ttk.Combobox,
        on_commit: Callable[[str, bool], None],
        _event: Any = None,
    ) -> None:
        """
        Summary:
            コンボボックス Enter / FocusOut 時に確定コールバックを呼び出します。
        Description:
            未変更時の意図しない上書きを防ぐため force_autocomplete=False で on_commit を呼び出します。
        Args:
            combobox: ttk.Combobox - 対象のコンボボックス。
            on_commit: Callable[[str, bool], None] - 値確定時コールバック。
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        on_commit(str(combobox.get()).strip(), False)

    def _build_spare_fields(
        self,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        rm_number: str,
        model_name: str,
        serial_number: str,
        rm_indent_px: int = 0,
        model_indent_px: int = 0,
        serial_indent_px: int = 15,
        serial_label: str = "シリアル:",
    ) -> tuple[ttk.Combobox, FwsTimelinePartEntry, FwsTimelinePartEntry]:
        """
        Summary:
            予備品連動の背番号コンボボックス・型番エントリー・シリアル/S/Nエントリーを構築します。
        Description:
            onsite_spare_provider からの背番号候補取得・部分一致フィルタ・確定時自動補完を備えた
            背番号コンボボックスと、連動補完対象となる型番・シリアルエントリーを生成配置し返却します。
        Args:
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            rm_number: str - 背番号初期値。
            model_name: str - 型番初期値。
            serial_number: str - シリアル/S/N初期値。
            rm_indent_px: int - 背番号行の左インデント幅（デフォルト: 0）。
            model_indent_px: int - 型番行の左インデント幅（デフォルト: 0）。
            serial_indent_px: int - シリアル/S/N行の左インデント幅（デフォルト: 15）。
            serial_label: str - シリアル入力欄の見出し文言（デフォルト: "シリアル:"）。
        Returns:
            tuple[ttk.Combobox, FwsTimelinePartEntry, FwsTimelinePartEntry] - (背番号コンボ, 型番エントリー, シリアルエントリー)。
        """
        self._spare_provider = onsite_spare_provider
        self._last_committed_key = rm_number
        cmb_rm_number: ttk.Combobox = self._create_combo(
            label="背番号:",
            value=rm_number,
            candidates_getter=self._get_spare_rm_candidates,
            on_commit=self._handle_spare_rm_commit,
            indent_px=rm_indent_px,
        )
        ent_model_name: FwsTimelinePartEntry = self._create_entry(
            label="型番:",
            value=model_name,
            indent_px=model_indent_px,
        )
        ent_serial_number: FwsTimelinePartEntry = self._create_entry(
            label=serial_label,
            value=serial_number,
            indent_px=serial_indent_px,
        )
        self._spare_model_entry = ent_model_name
        self._spare_serial_entry = ent_serial_number
        return cmb_rm_number, ent_model_name, ent_serial_number

    def _get_spare_rm_candidates(self) -> list[str]:
        """
        Summary:
            左ペイン予備品情報から重複除去済みの背番号候補一覧を取得します。
        Description:
            _spare_provider() から取得した予備品リストを走査し、非空の rm_number を
            出現順・重複除去で返却します。
        Args:
            なし
        Returns:
            list[str] - 背番号候補文字列リスト。
        """
        if self._spare_provider is None:
            return []
        return self._get_unique_provider_values(self._spare_provider, "rm_number")

    def _handle_spare_rm_commit(self, rm_number: str, force_autocomplete: bool) -> None:
        """
        Summary:
            背番号確定時の予備品情報自動補完および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定済み背番号と同一の場合は何もしません。
            左ペイン予備品に一致レコードが存在する場合は型番・シリアルを自動補完し、
            一致しない任意手入力の場合は既存入力値を維持したまま変更通知を発火します。
        Args:
            rm_number: str - 確定された背番号文字列。
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not force_autocomplete and rm_number == self._last_committed_key:
            return
        self._last_committed_key = rm_number

        if self._spare_provider is not None:
            matched_spare: Mapping[str, Any] | None = self._find_provider_record(
                self._spare_provider,
                "rm_number",
                rm_number,
            )
            if matched_spare is not None:
                if self._spare_model_entry is not None:
                    self._spare_model_entry.set_data(str(matched_spare.get("model_name", "")).strip())
                if self._spare_serial_entry is not None:
                    self._spare_serial_entry.set_data(
                        str(matched_spare.get("serial_number", "")).strip()
                    )
        self.on_change()
    #endregion


class FwsTimelinePrepDeviceBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        事前準備現行機1台分の明細ブロックパーツクラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、D&D・削除ヘッダ、ホスト名Combobox（自動補完・任意入力対応）、
        機種名（活性）、ラック名（活性）、筐体シリアル（活性）、および動的差し替え可能な
        交換予定パーツシリアル行群を管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_data: dict[str, Any],
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象機器の初期データ辞書・機器プロバイダ・各種コールバックを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_data: dict[str, Any] - 機器情報および交換予定パーツ情報を含む辞書。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            title_prefix="現行機",
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._device_data: dict[str, Any] = dict(device_data)
        """dict[str, Any] - 機器別初期データ辞書"""
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
        self.cmb_hostname: ttk.Combobox
        """ttk.Combobox - ホスト名選択・入力コンボボックス"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 機種名入力パーツ"""
        self.ent_rack_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - ラック名入力パーツ"""
        self.ent_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 筐体シリアル入力パーツ"""
        self._frm_parts_container: ttk.Frame
        """ttk.Frame - 交換予定パーツシリアル行配置コンテナフレーム"""
        self.part_serial_rows: list[tuple[str, FwsTimelinePartEntry]] = []
        """list[tuple[str, FwsTimelinePartEntry]] - (交換パーツ名, シリアル入力パーツ) の保持リスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            機器1台分の表示・入力項目を指定順で構築・配置します。
        Description:
            ドラッグ＆削除ヘッダ、ホスト名コンボボックス、機種名（活性）、ラック名（活性）、
            筐体シリアル（活性）、および交換予定パーツごとの「{パーツ名}シリアル」（活性）を順に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self._comboboxes.clear()

        self._build_drag_header()

        initial_hostname: str = str(self._device_data.get("hostname", "")).strip()
        self._last_committed_key = initial_hostname
        self.cmb_hostname = self._create_combo(
            label="ホスト名:",
            value=initial_hostname,
            candidates_getter=self._get_hostname_candidates,
            on_commit=self._on_hostname_committed,
            indent_px=0,
        )
        self.ent_model_name = self._create_entry(
            label="機種名:",
            value=str(self._device_data.get("model_name", "")).strip(),
            indent_px=0,
        )
        self.ent_rack_name = self._create_entry(
            label="ラック名:",
            value=str(self._device_data.get("rack_name", "")).strip(),
            indent_px=15,
        )
        self.ent_serial_number = self._create_entry(
            label="筐体シリアル:",
            value=str(self._device_data.get("serial_number", "")).strip(),
            indent_px=15,
        )

        self._frm_parts_container = ttk.Frame(self)
        self._frm_parts_container.pack(fill=tk.X, expand=True)

        planned_parts: list[dict[str, str]] = filter_valid_planned_parts(
            self._device_data.get("planned_parts", []),
        )
        self._rebuild_part_rows(planned_parts)

    def clear_values(self) -> None:
        """
        Summary:
            機器ブロック内の全入力値（交換予定パーツ行含む）を空へクリアします。
        Description:
            ホスト名コンボ・機種名・ラック名・筐体シリアルを空文字にし、交換予定パーツ行を0件へ再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_key = ""
        self.cmb_hostname.set("")
        self.ent_model_name.set_data("")
        self.ent_rack_name.set_data("")
        self.ent_serial_number.set_data("")
        self._rebuild_part_rows([])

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
            "hostname": str(self.cmb_hostname.get()).strip(),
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

    #region Private Methods
    def _get_hostname_candidates(self) -> list[str]:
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
        return self._get_unique_provider_values(self._device_provider, "hostname")

    def _rebuild_part_rows(self, planned_parts: Sequence[dict[str, Any]]) -> None:
        """
        Summary:
            交換予定パーツシリアル行ウィジェットを指定データで差し替え再構築します。
        Description:
            既存のパーツ行ウィジェットおよび _entries 参照を破棄・除去した上で、
            planned_parts に沿ってパーツシリアル入力行を再生成し、選択バインド・非活性状態・テーマを適用します。
        Args:
            planned_parts: Sequence[dict[str, Any]] - 交換予定パーツ辞書シーケンス。
        Returns:
            None - 戻り値なし。
        """
        for _, old_entry in self.part_serial_rows:
            if old_entry in self._entries:
                self._entries.remove(old_entry)
            old_entry.destroy()
        self.part_serial_rows.clear()

        for part in planned_parts:
            if not isinstance(part, dict):
                continue
            part_name: str = str(part.get("part_name", "")).strip()
            part_label: str = f"{part_name}シリアル:" if part_name else "パーツシリアル:"
            ent_part_serial: FwsTimelinePartEntry = self._create_entry(
                label=part_label,
                value=str(part.get("serial_number", "")).strip(),
                indent_px=15,
                container=self._frm_parts_container,
            )
            if self._is_disabled:
                ent_part_serial.set_disabled(True)
            self.part_serial_rows.append((part_name, ent_part_serial))

        self._on_bind_select(self._frm_parts_container)
        fws_util_lib_style.apply_widget_theme(self)
        if not self.part_serial_rows:
            self._frm_parts_container.configure(height=1)

    def _on_hostname_committed(self, hostname: str, force_autocomplete: bool) -> None:
        """
        Summary:
            ホスト名確定時の機器情報自動補完および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定済みホスト名と同一の場合は何もしません。
            左ペイン機器に一致レコードが存在する場合は機種名・ラック名・筐体シリアル・交換予定パーツ行を自動補完し、
            一致しない任意手入力の場合は既存入力値を維持したまま変更通知を発火します。
        Args:
            hostname: str - 確定されたホスト名文字列。
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not force_autocomplete and hostname == self._last_committed_key:
            return
        self._last_committed_key = hostname

        matched_device: Mapping[str, Any] | None = self._find_provider_record(
            self._device_provider,
            "hostname",
            hostname,
        )
        if matched_device is not None:
            self.ent_model_name.set_data(str(matched_device.get("model_name", "")).strip())
            self.ent_rack_name.set_data(str(matched_device.get("rack_name", "")).strip())
            self.ent_serial_number.set_data(str(matched_device.get("serial_number", "")).strip())
            planned_parts: list[dict[str, str]] = filter_valid_planned_parts(
                matched_device.get("planned_parts", []),
            )
            self._rebuild_part_rows(planned_parts)
        self.on_change()
    #endregion


class FwsTimelinePrepSpareBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        事前準備予備品1行分の明細ブロックパーツクラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、D&D・削除ヘッダ、背番号Combobox（自動補完・任意入力対応）、
        型番（活性）、およびシリアル（活性）を縦並びで配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        spare_data: dict[str, Any],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象予備品の初期データ辞書・予備品プロバイダ・各種コールバックを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            spare_data: dict[str, Any] - 予備品情報辞書（rm_number, model_name, serial_number）。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            title_prefix="予備機",
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._spare_data: dict[str, Any] = dict(spare_data)
        """dict[str, Any] - 予備品別初期データ辞書"""
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - 背番号選択・入力コンボボックス"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 型番入力パーツ"""
        self.ent_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - シリアル入力パーツ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            予備品1件分の表示・入力項目を指定順で構築・配置します。
        Description:
            ドラッグ＆削除ヘッダ、背番号コンボボックス、型番（活性）、およびインデント付きのシリアル（活性）を
            順に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self._comboboxes.clear()

        self._build_drag_header()

        self.cmb_rm_number, self.ent_model_name, self.ent_serial_number = self._build_spare_fields(
            onsite_spare_provider=self._onsite_spare_provider,
            rm_number=str(self._spare_data.get("rm_number", "")).strip(),
            model_name=str(self._spare_data.get("model_name", "")).strip(),
            serial_number=str(self._spare_data.get("serial_number", "")).strip(),
            rm_indent_px=0,
            model_indent_px=0,
            serial_indent_px=15,
            serial_label="シリアル:",
        )

    def clear_values(self) -> None:
        """
        Summary:
            予備品ブロック内の全入力値を空へクリアします。
        Description:
            背番号コンボ・型番・シリアルを空文字へ初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_key = ""
        self.cmb_rm_number.set("")
        self.ent_model_name.set_data("")
        self.ent_serial_number.set_data("")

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
            "rm_number": str(self.cmb_rm_number.get()).strip(),
            "model_name": self.ent_model_name.get_data(),
            "serial_number": self.ent_serial_number.get_data(),
        }
    #endregion


class FwsTimelinePartWorkReplaceList(FwsTimelinePartBlockList):
    """
    Summary:
        作業交換パーツ確認ブロックリストパーツクラス。
    Description:
        FwsTimelinePartBlockList を継承し、左ペイン予備品プロバイダ連携を備えた
        FwsTimelineWorkReplacePartBlock の生成・管理を担当します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            オンサイト報告予備品情報プロバイダを保持し、基底クラスの初期化を行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 追加ブロックへのカード選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数"""
        super().__init__(
            master,
            on_change=on_change,
            on_bind_select=on_bind_select,
            allow_empty=True,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelineWorkReplacePartBlock:
        """
        Summary:
            交換パーツデータ辞書から FwsTimelineWorkReplacePartBlock を生成します。
        Description:
            onsite_spare_provider、削除コールバック、D&Dコールバック群、および選択バインド関数を引き継いで
            FwsTimelineWorkReplacePartBlock を生成します。
        Args:
            item_data: dict[str, Any] - 交換パーツ情報を含む辞書。
        Returns:
            FwsTimelineWorkReplacePartBlock - 生成された交換パーツブロック。
        """
        return FwsTimelineWorkReplacePartBlock(
            self.frm_blocks,
            part_data=item_data,
            onsite_spare_provider=self._onsite_spare_provider,
            on_change=self.on_change,
            on_delete=self.delete_block,
            on_drag_press=self.on_block_drag_press,
            on_drag_motion=self.on_block_drag_motion,
            on_drag_release=self.on_block_drag_release,
            on_bind_select=self._on_bind_select,
        )
    #endregion


class FwsTimelineWorkReplacePartBlock(_FwsTimelinePrepBlockBase):
    """
    Summary:
        作業交換パーツ1件分の明細ブロックパーツクラス。
    Description:
        _FwsTimelinePrepBlockBase を継承し、D&D・削除ヘッダ（交換パーツ #1〜）、
        予備品情報（背番号Combobox＋型番＋S/N）、および抜去品情報（型番または品名＋S/N＋想定背番号）を
        配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        part_data: dict[str, Any],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、交換パーツ初期データ辞書・予備品プロバイダ・各種コールバックを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            part_data: dict[str, Any] - 交換パーツ初期情報辞書。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的ウィジェットへのカード選択バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            title_prefix="交換パーツ #",
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._part_data: dict[str, Any] = dict(part_data)
        """dict[str, Any] - 交換パーツ別初期データ辞書"""
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数"""
        self.lbl_spare_info: ttk.Label
        """ttk.Label - 予備品情報見出しラベル"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - 予備品背番号選択・入力コンボボックス"""
        self.ent_spare_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 予備品型番入力パーツ"""
        self.ent_spare_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 予備品S/N入力パーツ"""
        self.lbl_removed_info: ttk.Label
        """ttk.Label - 抜去品情報見出しラベル"""
        self.ent_removed_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 抜去品型番または品名入力パーツ"""
        self.ent_removed_serial_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 抜去品S/N入力パーツ"""
        self.ent_assumed_rm_number: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 抜去品想定背番号入力パーツ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            交換パーツ1件分の表示・入力項目を指定順で構築・配置します。
        Description:
            ドラッグ＆削除ヘッダ、「・予備品情報」（背番号・型番・S/N）、
            および「・抜去品情報」（型番または品名・S/N・想定背番号）を順に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self._comboboxes.clear()

        self._build_drag_header()

        self.lbl_spare_info = ttk.Label(self, text="・予備品情報", anchor=tk.W)
        self.lbl_spare_info.pack(fill=tk.X, pady=(0, 2))
        self.cmb_rm_number, self.ent_spare_model_name, self.ent_spare_serial_number = (
            self._build_spare_fields(
                onsite_spare_provider=self._onsite_spare_provider,
                rm_number=str(self._part_data.get("spare_rm_number", "")).strip(),
                model_name=str(self._part_data.get("spare_model_name", "")).strip(),
                serial_number=str(self._part_data.get("spare_serial_number", "")).strip(),
                rm_indent_px=15,
                model_indent_px=15,
                serial_indent_px=15,
                serial_label="S/N:",
            )
        )

        self.lbl_removed_info = ttk.Label(self, text="・抜去品情報", anchor=tk.W)
        self.lbl_removed_info.pack(fill=tk.X, pady=(4, 2))
        self.ent_removed_model_name = self._create_entry(
            label="型番または品名:",
            value=str(self._part_data.get("removed_model_name", "")).strip(),
            indent_px=15,
        )
        self.ent_removed_serial_number = self._create_entry(
            label="S/N:",
            value=str(self._part_data.get("removed_serial_number", "")).strip(),
            indent_px=15,
        )
        self.ent_assumed_rm_number = self._create_entry(
            label="想定背番号:",
            value=str(self._part_data.get("assumed_rm_number", "")).strip(),
            indent_px=15,
        )

    def clear_values(self) -> None:
        """
        Summary:
            交換パーツブロック内の全6入力値および確定キーを空へクリアします。
        Description:
            最後の1件削除時に _last_committed_key と予備品・抜去品の全入力項目を空文字へ初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_key = ""
        self.cmb_rm_number.set("")
        self.ent_spare_model_name.set_data("")
        self.ent_spare_serial_number.set_data("")
        self.ent_removed_model_name.set_data("")
        self.ent_removed_serial_number.set_data("")
        self.ent_assumed_rm_number.set_data("")

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            交換パーツ1件分の表示・入力データを辞書形式で取得します。
        Description:
            予備品情報（背番号・型番・S/N）および抜去品情報（型番または品名・S/N・想定背番号）を
            辞書化して返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 交換パーツ情報辞書。
        """
        return {
            "spare_rm_number": str(self.cmb_rm_number.get()).strip(),
            "spare_model_name": self.ent_spare_model_name.get_data(),
            "spare_serial_number": self.ent_spare_serial_number.get_data(),
            "removed_model_name": self.ent_removed_model_name.get_data(),
            "removed_serial_number": self.ent_removed_serial_number.get_data(),
            "assumed_rm_number": self.ent_assumed_rm_number.get_data(),
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブロック内の全入力項目・見出しラベル・ヘッダ操作の活性/非活性を切り替えます。
        Description:
            基底クラスの set_disabled() によるエントリー・コンボ・ヘッダ切替に加え、
            予備品情報・抜去品情報の見出しラベル state を更新してテーマを適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        state_val: str = "disabled" if self._is_disabled else "normal"
        self.lbl_spare_info.configure(state=state_val)
        self.lbl_removed_info.configure(state=state_val)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _format_block_title(self, index: int) -> str:
        """
        Summary:
            0始まり連番に対応する交換パーツブロック見出し文字列（交換パーツ #1〜）を整形します。
        Description:
            "交換パーツ #" と 1始まり番号を連結した文字列を返却します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            str - 整形済み交換パーツ見出し文字列。
        """
        return f"{self._title_prefix}{index + 1}"
    #endregion


class FwsTimelinePartLedCheckDeviceList(FwsTimelinePartBlockList):
    """
    Summary:
        事前LED確認箇所ブロックリストパーツクラス。
    Description:
        FwsTimelinePartBlockList を継承し、初期空1ブロック補完・D&D並び替え・行追加/削除・
        左ペイン機器プロバイダ連携を備えた FwsTimelineLedCheckDeviceBlock 群の構築・状態管理を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        checksheet_path_resolver: Callable[[str], str],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            機器情報プロバイダ、フォルダ・ファイル起動コールバック、および機種名から
            チェックシートパスを解決する関数を保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 生成ブロックへの選択イベント再帰バインド関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック。
            on_file_double_click: Callable[[str], None] - ファイルダブルクリック時コールバック。
            checksheet_path_resolver: Callable[[str], str] - 機種名からチェックシートフォルダパスを解決する関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - チェックシートフォルダクリック時コールバック"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック"""
        self._checksheet_path_resolver: Callable[[str], str] = checksheet_path_resolver
        """Callable[[str], str] - 機種名からのチェックシートパス解決関数"""
        super().__init__(master, on_change=on_change, on_bind_select=on_bind_select, **kwargs)
    #endregion

    #region Public Methods
    def refresh_candidates(self) -> None:
        """
        Summary:
            全ブロックのホスト名候補一覧およびチェックシートリンク・ファイル一覧を最新化します。
        Description:
            基底クラスの refresh_candidates() でホスト名コンボ候補を更新した上で、
            refresh_checksheets() を呼び出してチェックシート表示を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().refresh_candidates()
        self.refresh_checksheets()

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
        for block in self.blocks:
            if isinstance(block, FwsTimelineLedCheckDeviceBlock):
                block.refresh_checksheet()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _create_block(self, item_data: dict[str, Any]) -> FwsTimelineLedCheckDeviceBlock:
        """
        Summary:
            対象機器データ辞書から FwsTimelineLedCheckDeviceBlock を生成します。
        Description:
            機器プロバイダ、削除・D&D・選択バインド・フォルダ/ファイル起動コールバック、および
            チェックシートパス解決関数を引き継いで FwsTimelineLedCheckDeviceBlock を生成します。
        Args:
            item_data: dict[str, Any] - ホスト名・機種名・チェックシートパス・LED明細行リストを含む辞書。
        Returns:
            FwsTimelineLedCheckDeviceBlock - 生成されたLED確認箇所ブロック。
        """
        return FwsTimelineLedCheckDeviceBlock(
            self.frm_blocks,
            device_data=item_data,
            device_provider=self._device_provider,
            on_change=self.on_change,
            on_delete=self.delete_block,
            on_drag_press=self.on_block_drag_press,
            on_drag_motion=self.on_block_drag_motion,
            on_drag_release=self.on_block_drag_release,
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
        _FwsTimelinePrepBlockBase を継承し、D&D・削除ヘッダ、ホスト名Combobox（自動補完・任意入力対応）、
        機種名（活性・手編集時チェックシート再解決）、インデント付きのチェックシートハイパーリンク、
        3行表示スクロール可能なチェックシートファイル名一覧ウィジェット（指定フォルダ直下のファイル名のみ表示・
        ダブルクリックでOS標準アプリ起動）、および行追加・削除対応のLED確認明細テーブルを配置・管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_data: dict[str, Any],
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_delete: Callable[[_FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        checksheet_path_resolver: Callable[[str], str],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、対象機器初期データ・機器プロバイダ・削除/D&D/起動各種コールバック
            およびパス解決関数を保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_data: dict[str, Any] - ホスト名・機種名・チェックシートパス・LED明細行データを含む辞書。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_press: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ押下時コールバック。
            on_drag_motion: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[_FwsTimelineDraggableBlockBase, Any], None] - ドロップ時コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的追加行への選択イベント再帰バインド関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック。
            on_file_double_click: Callable[[str], None] - ファイルダブルクリック時コールバック。
            checksheet_path_resolver: Callable[[str], str] - 機種名からチェックシートパスを解決する関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            title_prefix="LED対象機器",
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._device_data: dict[str, Any] = dict(device_data)
        """dict[str, Any] - 機器別初期データ辞書"""
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - ファイルダブルクリック時コールバック"""
        self._checksheet_path_resolver: Callable[[str], str] = checksheet_path_resolver
        """Callable[[str], str] - 機種名からのチェックシートパス解決関数"""
        self._checksheet_path: str = ""
        """str - 現在表示・参照中のチェックシートフォルダパス"""
        self._last_resolved_model_name: str = ""
        """str - 前回チェックシート解決済みの機種名"""
        self._last_committed_model_name: str = ""
        """str - 前回変更通知・確定済みの機種名"""
        self._led_row_counter: int = 1
        """int - LED確認明細行グリッド配置用行番号カウンタ"""
        self._header_labels: list[ttk.Label] = []
        """list[ttk.Label] - LED確認明細テーブルヘッダラベル群"""
        self.cmb_hostname: ttk.Combobox
        """ttk.Combobox - ホスト名選択・入力コンボボックス"""
        self.ent_model_name: FwsTimelinePartEntry
        """FwsTimelinePartEntry - 機種名入力パーツ"""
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
            ドラッグ＆削除ヘッダ、ホスト名コンボボックス（活性）、機種名エントリー（活性）、
            インデント付きのチェックシートハイパーリンク、3行高さのスクロール可能なフォルダ内ファイル名一覧ウィジェット、
            および行追加＋開始No/終了No/LED名称/状態明細テーブルを順に配置し、初期明細行を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._entries.clear()
        self._comboboxes.clear()
        self.led_rows.clear()
        self._header_labels.clear()
        self._led_row_counter = 1

        self._build_drag_header()

        initial_hostname: str = str(self._device_data.get("hostname", "")).strip()
        model_name: str = str(self._device_data.get("model_name", "")).strip()
        self._last_committed_key = initial_hostname
        self._last_resolved_model_name = model_name
        self._last_committed_model_name = model_name

        self.cmb_hostname = self._create_combo(
            label="ホスト名:",
            value=initial_hostname,
            candidates_getter=self._get_hostname_candidates,
            on_commit=self._on_hostname_committed,
            indent_px=0,
        )
        self.ent_model_name = self._create_entry(
            label="機種名:",
            value=model_name,
            indent_px=0,
            on_change=self._on_model_name_commit,
        )
        self.ent_model_name.ent_input.bind("<Return>", self._on_model_name_commit)
        self.ent_model_name.ent_input.bind("<KeyRelease>", self._on_model_name_key_release)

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
        if not saved_path and model_name:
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
        if not self.led_rows:
            self.add_led_row(notify=False)

    def clear_values(self) -> None:
        """
        Summary:
            LED確認箇所ブロック内の全入力値・チェックシート表示をクリアし、明細行を空の1行へリセットします。
        Description:
            ホスト名コンボ・機種名エントリー・チェックシートリンクおよびファイル一覧を空へクリアし、
            既存のLED確認明細行を破棄した上で空の1行を再配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_key = ""
        self._last_resolved_model_name = ""
        self._last_committed_model_name = ""
        self.cmb_hostname.set("")
        self.ent_model_name.set_data("")
        self._apply_checksheet_path("")
        for row in list(self.led_rows):
            row.delete(notify=False)
        self._led_row_counter = 1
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
            現在の機種名が空文字の場合は _apply_checksheet_path("") でリンクとファイル一覧をクリアし、
            非空の場合は checksheet_path_resolver で解決したパスを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        model_name: str = self.ent_model_name.get_data()
        self._last_resolved_model_name = model_name
        target_path: str = self._checksheet_path_resolver(model_name) if model_name else ""
        self._apply_checksheet_path(target_path)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            ブロック内の表示・入力情報および全LED確認明細行データを辞書形式で取得します。
        Description:
            hostname、model_name、checksheet_path、および led_rows（各明細行データ辞書配列）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - LED確認箇所ブロックのデータ辞書。
        """
        return {
            "hostname": str(self.cmb_hostname.get()).strip(),
            "model_name": self.ent_model_name.get_data(),
            "checksheet_path": self._checksheet_path,
            "led_rows": [row.get_data() for row in self.led_rows],
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブロック内の全ウィジェット・ヘッダ操作・チェックシート操作・明細行の活性/非活性を切り替えます。
        Description:
            基底クラスによるコンボボックス・エントリー・ヘッダ（ハンドル/タイトル/削除ボタン）の切替に加え、
            チェックシート見出しラベル・ファイル名一覧・行追加ボタン・テーブルヘッダ・全LED確認明細行の
            state を更新します。ハイパーリンク内部テキストの常時 disabled は保護します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        state_val: str = "disabled" if self._is_disabled else "normal"
        self.lbl_checksheet.configure(state=state_val)
        self.lst_checksheet_files.set_disabled(self._is_disabled)
        self.btn_add_row.configure(state=state_val)
        for lbl_hdr in self._header_labels:
            lbl_hdr.configure(state=state_val)
        for row in self.led_rows:
            row.set_disabled(self._is_disabled)
        fws_util_lib_style.apply_widget_theme(self)

    def notify_row_change(self) -> None:
        """
        Summary:
            明細行からの入力変更・削除通知を親コールバックへ伝播します。
        Description:
            内部の on_change コールバックを呼び出して変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.on_change()
    #endregion

    #region Private Methods
    def _get_hostname_candidates(self) -> list[str]:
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
        return self._get_unique_provider_values(self._device_provider, "hostname")

    def _on_hostname_committed(self, hostname: str, force_autocomplete: bool) -> None:
        """
        Summary:
            ホスト名確定時の機種名自動補完・チェックシート連動更新および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定済みホスト名と同一の場合は何もしません。
            左ペイン機器に一致レコードが存在する場合は対応する機種名を補完して refresh_checksheet() を実行し、
            一致しない任意手入力の場合は機種名入力値を維持したまま変更通知を発火します。
        Args:
            hostname: str - 確定されたホスト名文字列。
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        if not force_autocomplete and hostname == self._last_committed_key:
            return
        self._last_committed_key = hostname

        matched_device: Mapping[str, Any] | None = self._find_provider_record(
            self._device_provider,
            "hostname",
            hostname,
        )
        if matched_device is not None:
            resolved_model: str = str(matched_device.get("model_name", "")).strip()
            self.ent_model_name.set_data(resolved_model)
            self._last_committed_model_name = resolved_model
            self.refresh_checksheet()
        self.on_change()

    def _on_model_name_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            機種名エントリーのキー入力時にチェックシートリンクおよびファイル一覧を再解決します。
        Description:
            前回解決済み機種名と現在値が変化した場合に refresh_checksheet() を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        current_model: str = self.ent_model_name.get_data()
        if current_model != self._last_resolved_model_name:
            self.refresh_checksheet()

    def _on_model_name_commit(self, _event: Any = None) -> None:
        """
        Summary:
            機種名確定（FocusOut / Return）時に未解決・未確定の変更がある場合のみ同期・通知を行います。
        Description:
            現在値が前回解決済み機種名と異なる場合のみ refresh_checksheet() でチェックシートを再解決し、
            前回確定済み機種名と異なる場合のみ on_change() を通知して不要な再描画・重複通知を抑止します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        current_model: str = self.ent_model_name.get_data()
        if current_model != self._last_resolved_model_name:
            self.refresh_checksheet()
        if current_model != self._last_committed_model_name:
            self._last_committed_model_name = current_model
            self.on_change()

    def _apply_checksheet_path(self, folder_path: str) -> None:
        """
        Summary:
            チェックシートフォルダパスをリンクおよびファイル名一覧ウィジェットへ反映します。
        Description:
            前後空白を除去したパスを _checksheet_path へ保持し、ハイパーリンクおよび
            ファイル名一覧ウィジェットの表示を更新します。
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
        Description:
            非活性時またはパス未設定時は何もしません。活性かつパス設定済みの場合のみ
            _on_folder_click コールバックを呼び出して対象フォルダを開きます。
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
        Description:
            add_led_row(notify=True) を呼び出して新しい明細行を追加し、変更を通知します。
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
        Description:
            所属する親LED確認箇所ブロック・グリッド配置行番号・各項目初期値を保持し、
            ウィジェット参照属性を宣言します。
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
        Description:
            開始No・~区切り・終了No・LED名称・状態・削除ボタンをグリッド配置し、
            初期値の設定および確定通知イベントのバインドを行います。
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
        Description:
            開始No・終了No・LED名称・状態の前後空白を除去した文字列を辞書として返却します。
        Args:
            なし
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
        Description:
            is_disabled に応じて開始No・~区切り・終了No・LED名称・状態・削除ボタンの state を切り替えます。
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
        Description:
            保持する全ウィジェットを destroy() し、親ブロックの led_rows リストから自身を除外した上で、
            notify が True の場合は親ブロックへ変更通知を行います。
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
        Description:
            ComboboxSelected・Return・FocusOut 発火時に親ブロックの notify_row_change() を呼び出します。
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
        Description:
            自身の delete(notify=True) を呼び出して行を破棄し、変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.delete(notify=True)
    #endregion
#endregion
