"""
Summary:
    時系列補足UI共通基底および最小パーツコンポーネントモジュール。
Description:
    プロバイダ・コンテキスト束ね用データクラス（FwsTimelinePartProviders, FwsTimelineItemContext）、
    パーツ共通基底 FwsTimelinePartBase、基本UIパーツ群
    （FwsTimelinePartHeaderSkip, FwsTimelinePartLabel, FwsTimelinePartText, FwsTimelinePartEntry,
    FwsTimelinePartCombo, FwsTimelinePartCheck, FwsTimelinePartMemoCheck,
    _FwsTimelineDraggableBlockBase, FwsTimelinePartBlockList, FwsTimelinePartGrid）、
    および現行機確認2階層グリッド群、予備機確認グリッド、LED確認箇所2階層グリッド群、
    ならびに交換パーツ2階層グリッド群を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from functools import partial
import re
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import (
    fws_gui_wgt_folder_file_list,
    fws_gui_wgt_hyperlink,
    fws_gui_wgt_resize_grip,
)

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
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
    onsite_engineer_provider: Callable[[], dict[str, Any]]
    """Callable[[], dict[str, Any]] - オンサイト報告保守員情報プロバイダ関数"""
    on_folder_click: Callable[[list[str], str, str], None]
    """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    on_file_double_click: Callable[[str], None]
    """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
    building_name_provider: Callable[[], str]
    """Callable[[], str] - 左ペイン現在ビル名取得プロバイダ関数"""
    ticket_keys_provider: Callable[[], tuple[str, str, str]]
    """Callable[[], tuple[str, str, str]] - 左ペイン現在チケット複合キー取得プロバイダ関数"""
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
    on_memo_prepend: Callable[[str], None]
    """Callable[[str], None] - 親カードメモ先頭挿入＋DBオートセーブコールバック"""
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
    # Unicode 丸数字（①〜⑳）は20個までのため、21件目以降は括弧付き数字へフォールバックする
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


def _replace_memo_placeholder(
    part_value_getter: Callable[[str], str],
    match: re.Match[str],
) -> str:
    """
    Summary:
        メモテンプレート内の {part_key} プレースホルダーを対応する値へ置換します。
    Description:
        正規表現マッチから抽出したキー名を part_value_getter へ渡して現在値を返却します。
    Args:
        part_value_getter: Callable[[str], str] - キーに対応する現在値取得関数。
        match: re.Match[str] - プレースホルダー正規表現マッチオブジェクト。
    Returns:
        str - 対応する現在値文字列。
    """
    return part_value_getter(match.group(1))


def apply_resolved_memo(
    memo_template: str,
    part_value_getter: Callable[[str], str],
    on_memo_apply: Callable[[str], None],
) -> None:
    """
    Summary:
        メモ転記テンプレート内のプレースホルダーおよび時刻を展開し、メモ適用コールバックを呼び出します。
    Description:
        {key} プレースホルダーを part_value_getter で解決し、[時刻] を現在時刻（[HH:MM]）へ置換した上で、
        CRLF を LF へ正規化・末尾改行除去し、非空であれば on_memo_apply を呼び出します。
    Args:
        memo_template: str - メモ転記フォーマット文字列。
        part_value_getter: Callable[[str], str] - キーに対応する現在値取得関数。
        on_memo_apply: Callable[[str], None] - 展開済み文字列を適用するコールバック関数。
    Returns:
        None - 戻り値なし。
    """
    if not memo_template:
        return
    resolved_text: str = re.sub(
        r"\{([a-zA-Z0-9_]+)\}",
        partial(_replace_memo_placeholder, part_value_getter),
        memo_template,
    )
    if "[時刻]" in resolved_text:
        now_time_str: str = datetime.now().strftime("%H:%M")
        resolved_text = resolved_text.replace("[時刻]", f"[{now_time_str}]")
    resolved_line: str = resolved_text.replace("\r\n", "\n").rstrip("\n")
    if resolved_line:
        on_memo_apply(resolved_line)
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
            FwsTimelinePartBase 子パーツおよび FwsHyperlink を除いた配下ウィジェットの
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
        fws_gui_util_style.apply_widget_theme(self)

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            登録済み子パーツへテーマ再適用を伝播します。
        Description:
            _parts に登録された全子パーツの refresh_theme(sync_layout=sync_layout) を順次呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        for part in self._parts.values():
            part.refresh_theme(sync_layout=sync_layout)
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
            FwsHyperlink（常時 disabled 保護）は走査対象外とし、
            その他の対象ウィジェット種別（Entry, Combobox, Checkbutton, Button, Text, Label）の
            state を切り替えて子ウィジェットへ再帰適用します。
        Args:
            widget: tk.Misc - 走査対象ウィジェット。
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        # 独自に状態管理するパーツ基底クラスと、常時 disabled 保護が必要なハイパーリンクは再帰走査から除外する
        if isinstance(widget, (FwsTimelinePartBase, fws_gui_wgt_hyperlink.FwsHyperlink)):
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
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
            ),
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
        垂直スクロールバー・リサイズグリップ付き複数行テキストパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、undo=True の複数行 tk.Text、垂直 ttk.Scrollbar、
        および FwsResizeGrip を一体化して提供します。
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
            複数行テキストの初期表示行数・見出し表示文言を保持し、ウィジェット属性を宣言します。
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
        self.scb_v: ttk.Scrollbar
        """ttk.Scrollbar - テキスト入力欄用垂直スクロールバー"""
        self.grp_input: fws_gui_wgt_resize_grip.FwsResizeGrip
        """fws_gui_wgt_resize_grip.FwsResizeGrip - テキスト入力欄用リサイズグリップ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            見出しラベル（任意）・垂直スクロールバー付きテキストおよびリサイズグリップウィジェットを生成・配置します。
        Description:
            label が非空の場合は上部に見出しラベルを配置し、内包フレーム（frm_text_wrap）へ
            width=1, wrap=tk.NONE, undo=True の tk.Text と垂直 ttk.Scrollbar を grid 交差配置して双方向接続した上で、
            直下にリサイズグリップを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._label:
            self.lbl_title = ttk.Label(self, text=self._label, anchor=tk.W)
            self.lbl_title.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
        frm_text_wrap: ttk.Frame = ttk.Frame(self)
        frm_text_wrap.pack(fill=tk.X, expand=True, pady=1)
        frm_text_wrap.rowconfigure(0, weight=1)
        frm_text_wrap.columnconfigure(0, weight=1)

        self.txt_input = tk.Text(
            frm_text_wrap,
            height=self._height,
            width=1,
            wrap=tk.NONE,
            undo=True,
        )
        self.txt_input.grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_v = ttk.Scrollbar(
            frm_text_wrap,
            orient=tk.VERTICAL,
            command=self.txt_input.yview,
        )
        self.scb_v.grid(row=0, column=1, sticky=tk.NS)
        self.txt_input.configure(yscrollcommand=self.scb_v.set)
        self.txt_input.bind("<FocusOut>", self._notify_change)

        self.grp_input = fws_gui_wgt_resize_grip.FwsResizeGrip(
            self,
            target_widget=self.txt_input,
        )
        self.grp_input.pack(fill=tk.X, pady=(1, 0))

    def get_data(self) -> str:
        """
        Summary:
            テキスト入力値を文字列として取得します。
        Description:
            入力テキスト全文（末尾の改行・空白を保持）を返却します。
        Args:
            なし
        Returns:
            str - 入力テキスト文字列。
        """
        return self.txt_input.get("1.0", "end-1c")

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
        # Tkinter の disabled 状態中はプログラムからの delete/insert も無視されるため一時的に normal へ戻す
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
        # 基底クラスの再帰切替で normal になるため、読み取り専用指定時は readonly を復元してコピー可能を保つ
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
        # readonly / disabled 状態中はプログラムからの書き換えも拒否されるため一時的に normal へ戻す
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
        FwsTimelinePartBase を継承し、チェックON時に prepend_memo_template および memo_template 内の
        {part_key} プレースホルダー・[時刻] を現在値・現在時刻（[HH:MM]）へ展開し、
        親カードメモ欄へ先頭挿入・末尾追記した上で変更通知を発火します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        text: str,
        memo_template: str,
        part_value_getter: Callable[[str], str],
        on_memo_append: Callable[[str], None],
        on_memo_prepend: Callable[[str], None],
        on_change: Callable[[], None],
        prepend_memo_template: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            表示文言・メモ転記テンプレート（末尾追記／先頭挿入）・他パーツ値取得関数・
            メモ追記/先頭挿入コールバックを保持します。ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            text: str - チェックボックス表示文言。
            memo_template: str - メモ末尾追記フォーマット文字列。
            part_value_getter: Callable[[str], str] - 同一項目内の他パーツ現在値取得関数。
            on_memo_append: Callable[[str], None] - 親カードメモ末尾追記＋DBオートセーブコールバック関数。
            on_memo_prepend: Callable[[str], None] - 親カードメモ先頭挿入＋DBオートセーブコールバック関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            prepend_memo_template: str - メモ先頭挿入フォーマット文字列（デフォルト空文字）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._text: str = text
        """str - チェックボックス表示文言"""
        self._memo_template: str = memo_template
        """str - メモ末尾追記フォーマット文字列"""
        self._prepend_memo_template: str = prepend_memo_template
        """str - メモ先頭挿入フォーマット文字列"""
        self._part_value_getter: Callable[[str], str] = part_value_getter
        """Callable[[str], str] - 同一項目内の他パーツ現在値取得関数"""
        self._on_memo_append: Callable[[str], None] = on_memo_append
        """Callable[[str], None] - 親カードメモ追記コールバック関数"""
        self._on_memo_prepend: Callable[[str], None] = on_memo_prepend
        """Callable[[str], None] - 親カードメモ先頭挿入コールバック関数"""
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
    def _on_toggle(self) -> None:
        """
        Summary:
            チェックボックストグル時のメモ転記および変更通知処理を行います。
        Description:
            チェックON時に apply_resolved_memo() により先頭挿入テンプレートおよび末尾追記テンプレートを
            順に展開して親カードメモへ反映し、最後に _notify_change() を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # ユーザー操作でチェックONにした瞬間のみメモへ転記し、OFFへの戻しや set_data 復元では発火しない
        if self.var_check.get():
            apply_resolved_memo(
                memo_template=self._prepend_memo_template,
                part_value_getter=self._part_value_getter,
                on_memo_apply=self._on_memo_prepend,
            )
            apply_resolved_memo(
                memo_template=self._memo_template,
                part_value_getter=self._part_value_getter,
                on_memo_apply=self._on_memo_append,
            )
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
            title_prefix: str - ヘッダタイトル接頭辞（例: "交換パーツ #", "作業 #"）。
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
        add_button_text: str = "行追加",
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
            add_button_text: str - 追加ボタンの表示文言。デフォルトは "行追加"。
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
        self._add_button_text: str = add_button_text
        """str - 追加ボタンの表示文言"""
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
        # Tkinter Frame は子0件になっても最後の要求高さを保持して縮まないため height=1 を明示して余白残存を防ぐ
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
            text=self._add_button_text,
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
        fws_gui_util_style.apply_widget_theme(self)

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
        fws_gui_util_style.apply_widget_theme(self)

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            ドロップインジケータ色および配下ブロックのテーマを再適用します。
        Description:
            _frm_drop_indicator の背景色を現在テーマのアクセント色へ更新し、
            保持している全ブロックの refresh_theme(sync_layout=sync_layout) を呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        for block in self.blocks:
            block.refresh_theme(sync_layout=sync_layout)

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
        fws_gui_util_style.apply_widget_theme(self)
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
            # 通常のクリック押下での誤ドラッグを防ぐため5px以上の移動でドラッグ開始とみなす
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
        # 後方移動時は pop(old_index) により後続要素が1つ前へ詰まるため挿入インデックスを -1 補正する
        new_index: int = target_index - 1 if target_index > old_index else target_index
        if new_index == old_index:
            return

        self.blocks.pop(old_index)
        self.blocks.insert(new_index, block)
        self._repack_items()
        fws_gui_util_style.apply_widget_theme(self)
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
            text=self._add_button_text,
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
        fws_gui_util_style.apply_widget_theme(self)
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
        fws_gui_util_style.apply_widget_theme(self)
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
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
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
            # 任意の場所に行挿入できるよう「[ブロック] ➔ [行追加バー]」の1対1ペア順で再配置する
            for block in self.blocks:
                block.pack(fill=tk.X, expand=True, pady=(0, 2))
                if block in self._block_add_bars:
                    frm_bar, _ = self._block_add_bars[block]
                    frm_bar.pack(fill=tk.X, pady=(0, 4))
        # 追加・削除・D&D後の表示順に合わせて連番タイトル（作業 #1〜 / ①〜）を先頭から振り直す
        self._refresh_block_indices()
    #endregion


class FwsTimelinePartGrid[
    TGrid: fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
](FwsTimelinePartBase):
    """
    Summary:
        共通グリッド（FwsViewComponentChatTemplateGridBase）ラップパーツクラス。
    Description:
        FwsTimelinePartBase を継承し、指定されたグリッドファクトリから生成した
        FwsViewComponentChatTemplateGridBase サブクラスインスタンスを保持・構築し、
        データ取得・復元・非活性制御およびテーマ更新を内包グリッドへ直接委譲します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        grid_factory: Callable[..., TGrid],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            グリッド生成ファクトリ・入力変更通知コールバック・カード選択バインドコールバックを
            必須引数として受け取り、内包グリッド属性を宣言します。ウィジェット構築は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            grid_factory: Callable[..., TGrid] - 内包グリッド生成ファクトリ。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 動的生成ウィジェット用カード選択イベント再帰バインド関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, **kwargs)
        self._grid_factory: Callable[..., TGrid] = grid_factory
        """Callable[..., TGrid] - 内包グリッド生成ファクトリ"""
        self._on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 動的生成ウィジェット用カード選択イベント再帰バインド関数"""
        self.grid: TGrid
        """TGrid - 内包する共通グリッドインスタンス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            内包グリッドを生成・構築し全幅配置します。
        Description:
            grid_factory へ親ウィジェット・変更通知・選択バインドコールバックを渡して
            グリッドインスタンスを生成し、build_ui() 実行後に fill=tk.X, expand=True で配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.grid = self._grid_factory(
            self,
            on_change=self._notify_change,
            on_bind_select=self._on_bind_select,
        )
        self.grid.build_ui()
        self.grid.pack(fill=tk.X, expand=True)

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            内包グリッドの全明細行データを取得します。
        Description:
            self.grid.get_data() の返却結果をそのまま返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - グリッド明細行データ辞書リスト。
        """
        return self.grid.get_data()

    def set_data(self, data: Any) -> None:
        """
        Summary:
            明細行データリストを内包グリッドへ設定します。
        Description:
            data が list の場合に self.grid.set_data(data) を呼び出します。
        Args:
            data: Any - 設定対象の明細行データリスト。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(data, list):
            self.grid.set_data(data)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            内包グリッドの活性/非活性状態を切り替えます。
        Description:
            基底の汎用ウィジェット再帰切替は行わず、self.grid.set_disabled() へ直接委譲して
            ヘッダ・読み取り専用入力・tk.Text 配色の整合を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        # 基底の汎用再帰切替を通すとヘッダや読み取り専用セル・Text配色が崩れるため内包グリッドへ直接委譲する
        self.grid.set_disabled(is_disabled)

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            内包グリッドのテーマ配色およびジオメトリを再適用します。
        Description:
            self.grid.refresh_theme(sync_layout=sync_layout) へ直接委譲します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self.grid.refresh_theme(sync_layout=sync_layout)
    #endregion


class _FwsTimelineDeviceGridBase(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        機器選択グリッド共通中間基底クラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、左ペイン機器情報プロバイダ（device_provider）の保持、
        ホスト名候補一覧取得（get_hostname_candidates）、およびホスト名による機器レコード検索
        （find_device_record）を共通提供します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出しなし・行追加ボタン表示・0件不可設定で基底グリッドを初期化し、
            左ペイン機器情報プロバイダを保持します。
        Args:
            parent: Any - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="",
            add_button_text="行追加",
            allow_empty=False,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._device_provider: Callable[[], list[dict[str, Any]]] = device_provider
        """Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数"""
    #endregion

    #region Public Methods
    def get_hostname_candidates(self) -> list[str]:
        """
        Summary:
            左ペイン機器情報から重複除去済みのホスト名候補一覧を取得します。
        Description:
            device_provider() の返却リストから hostname を抽出し、
            出現順維持・空文字除外・重複除去済みリストを返却します。
        Args:
            なし
        Returns:
            list[str] - 重複除去済みのホスト名候補文字列リスト。
        """
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [
                str(record.get("hostname", ""))
                for record in self._device_provider()
                if isinstance(record, Mapping)
            ]
        )

    def find_device_record(self, hostname: str) -> dict[str, Any] | None:
        """
        Summary:
            指定ホスト名に一致する左ペイン機器レコードの先頭1件を検索します。
        Description:
            hostname の前後空白を除去し、非空の場合に device_provider() を走査して
            hostname が完全一致する最初のレコードを返却します。未一致時は None を返却します。
        Args:
            hostname: str - 検索対象のホスト名文字列。
        Returns:
            dict[str, Any] | None - 一致した機器レコード辞書（該当なし時は None）。
        """
        host_key: str = hostname.strip()
        if not host_key:
            return None
        for record in self._device_provider():
            if isinstance(record, Mapping) and str(record.get("hostname", "")).strip() == host_key:
                return dict(record)
        return None
    #endregion


class FwsTimelinePrepDeviceGrid(_FwsTimelineDeviceGridBase):
    """
    Summary:
        事前準備現行機確認グリッドコンポーネントクラス（第1階層）。
    Description:
        _FwsTimelineDeviceGridBase を継承し、全8列
        （ハンドル・No・パーツ・ホスト名・機種名・ラック名・筐体シリアル・削除）の
        グリッドを構築します（見出しなし・行追加ボタン表示・allow_empty=False）。
        左ペイン機器プロバイダ連携によるホスト名候補提供・レコード検索・候補更新を提供します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_PARTS: int = 2
    """int - 交換予定パーツ展開トグル列インデックス"""
    COL_HOSTNAME: int = 3
    """int - ホスト名列インデックス"""
    COL_MODEL: int = 4
    """int - 機種名列インデックス"""
    COL_RACK: int = 5
    """int - ラック名列インデックス"""
    COL_SERIAL: int = 6
    """int - 筐体シリアル列インデックス"""
    COL_DELETE: int = 7
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "パーツ", "ホスト名", "機種名", "ラック名", "筐体シリアル", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 44, 95, 95, 75, 95, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 40, 50, 50, 45, 50, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 2, 2, 1, 2, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_PARTS, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        device_provider: Callable[[], list[dict[str, Any]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            共通機器グリッド基底クラスを初期化します。
        Args:
            parent: Any - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            device_provider=device_provider,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
    #endregion

    #region Public Methods
    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全現行機行のホスト名コンボボックス候補一覧を最新化します。
        Description:
            rows 内の各行に対して refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_candidates()
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelinePrepDeviceRow:
        """
        Summary:
            事前準備現行機確認用の明細行インスタンスを生成します。
        Description:
            FwsTimelinePrepDeviceRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期現行機データ辞書（デフォルト None）。
        Returns:
            FwsTimelinePrepDeviceRow - 生成された現行機明細行。
        """
        return FwsTimelinePrepDeviceRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelinePrepDeviceRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        事前準備現行機確認グリッドの1行分明細および配下交換予定パーツ子グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、メイン8列
        （ハンドル・No・パーツトグル・ホスト名・機種名・ラック名・筐体シリアル・削除）と、
        初期展開状態の frm_child_row（FwsTimelinePrepPartGrid）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelinePrepDeviceGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            初期展開フラグを True へ設定し、親現行機確認グリッド参照・前回確定ホスト名・
            各入力ウィジェットおよび子パーツグリッド参照属性を初期化します。ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelinePrepDeviceGrid - 親現行機確認グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期現行機データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._is_expanded = True
        self._device_grid: FwsTimelinePrepDeviceGrid = grid_component
        """FwsTimelinePrepDeviceGrid - 親現行機確認グリッドコンポーネント"""
        self._last_committed_hostname: str = ""
        """str - 前回確定済みのホスト名文字列"""
        self._cmb_hostname: ttk.Combobox
        """ttk.Combobox - ホスト名選択・入力コンボボックス"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 機種名入力テキストボックス"""
        self._ent_rack: ttk.Entry
        """ttk.Entry - ラック名入力テキストボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - 筐体シリアル入力テキストボックス"""
        self._part_grid: FwsTimelinePrepPartGrid
        """FwsTimelinePrepPartGrid - 配下の交換予定パーツ子グリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン8列および直下の展開用子行（交換予定パーツ子グリッド）を構築します。
        Description:
            パーツトグルボタンを初期展開「▼」で生成し、ホスト名連動および各エントリーの変更通知を接続した上で、
            frm_child_row 内に FwsTimelinePrepPartGrid をマウントし、初期データの値を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._device_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._device_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._device_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._device_grid.COL_PARTS:
                btn_expand: ttk.Button = self._create_toggle_button_cell(
                    frm_cell,
                    command=self._toggle_child_grid,
                )
                btn_expand.configure(text="▼")
            elif col_idx == self._device_grid.COL_HOSTNAME:
                self._cmb_hostname = self._create_combobox_cell(
                    frm_cell,
                    self._device_grid.get_hostname_candidates,
                    on_selected=self._on_hostname_selected,
                )
                self._cmb_hostname.bind("<FocusOut>", self._on_hostname_commit, add="+")
                self._cmb_hostname.bind("<Return>", self._on_hostname_commit, add="+")
            elif col_idx == self._device_grid.COL_MODEL:
                self._ent_model = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_RACK:
                self._ent_rack = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._part_grid = FwsTimelinePrepPartGrid(
            self.frm_child_row,
            on_change=self._grid_component.notify_change,
            on_bind_select=self._device_grid.bind_select_target,
            on_geometry_change=self._device_grid.sync_geometry,
        )
        raw_parts: Any = self._initial_data.get("parts")
        if raw_parts is None:
            raw_parts = self._initial_data.get("planned_parts", [])
        planned_parts: list[dict[str, str]] = filter_valid_planned_parts(raw_parts)
        self._mount_child_grid(self._part_grid, initial_data=planned_parts)

        initial_hostname: str = str(self._initial_data.get("hostname", "")).strip()
        self._last_committed_hostname = initial_hostname
        self._cmb_hostname.set(initial_hostname)

        for ent_widget, key in (
            (self._ent_model, "model_name"),
            (self._ent_rack, "rack_name"),
            (self._ent_serial, "serial_number"),
        ):
            ent_widget.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            ent_widget.bind("<Return>", self._grid_component.notify_change, add="+")
            initial_val: str = str(self._initial_data.get(key, "")).strip()
            if initial_val:
                ent_widget.insert(0, initial_val)

    def refresh_candidates(self) -> None:
        """
        Summary:
            ホスト名コンボボックスの候補一覧を最新化します。
        Description:
            親グリッドから最新のホスト名候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_hostname.configure(values=self._device_grid.get_hostname_candidates())

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            現行機行の入力情報および配下交換予定パーツデータを取得します。
        Description:
            hostname、model_name、rack_name、serial_number、および parts
            （子グリッド get_data() 結果）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 現行機確認データ辞書。
        """
        return {
            "hostname": str(self._cmb_hostname.get()).strip(),
            "model_name": str(self._ent_model.get()).strip(),
            "rack_name": str(self._ent_rack.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
            "parts": self._part_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            現行機行の全入力欄および配下交換予定パーツ子グリッドを初期化します。
        Description:
            前回確定ホスト名・ホスト名Combobox・機種名・ラック名・筐体シリアルを空文字にし、
            配下子グリッドをクリアした上でホスト名候補一覧を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_hostname = ""
        self._cmb_hostname.set("")
        self._ent_model.delete(0, tk.END)
        self._ent_rack.delete(0, tk.END)
        self._ent_serial.delete(0, tk.END)
        self._part_grid.clear_rows()
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _on_hostname_selected(self) -> None:
        """
        Summary:
            ホスト名コンボボックス選択時に強制補完モードで確定処理を実行します。
        Description:
            同一ホスト名再選択時にも機種名・ラック名・筐体シリアル・交換予定パーツを自動補完するため
            force_autocomplete=True で _on_hostname_committed() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_hostname_committed(force_autocomplete=True)

    def _on_hostname_commit(self, _event: Any = None) -> None:
        """
        Summary:
            ホスト名コンボボックスの FocusOut / Return 時に確定処理を実行します。
        Description:
            未変更時の無動作判定を有効にするため force_autocomplete=False で処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._on_hostname_committed(force_autocomplete=False)

    def _on_hostname_committed(self, force_autocomplete: bool) -> None:
        """
        Summary:
            ホスト名確定時の機器情報自動補完および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定ホスト名と同一の場合は何もしません。
            一致レコードが存在する場合は機種名・ラック名・筐体シリアルを自動補完し、
            配下交換予定パーツは既存有効パーツを非破壊保持した上で未登録の予定パーツのみ末尾へ追加します。
            未一致時は既存値を非破壊保持したまま notify_change() を呼び出します。
        Args:
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        hostname: str = str(self._cmb_hostname.get()).strip()
        # FocusOut 等の再発火時に値が前回確定時と同一なら補完・変更通知をスキップする
        if not force_autocomplete and hostname == self._last_committed_hostname:
            return
        self._last_committed_hostname = hostname

        matched_device: dict[str, Any] | None = self._device_grid.find_device_record(hostname)
        if matched_device is not None:
            for ent_widget, key in (
                (self._ent_model, "model_name"),
                (self._ent_rack, "rack_name"),
                (self._ent_serial, "serial_number"),
            ):
                resolved_val: str = str(matched_device.get(key, "")).strip()
                ent_widget.delete(0, tk.END)
                if resolved_val:
                    ent_widget.insert(0, resolved_val)
            planned_parts: list[dict[str, str]] = filter_valid_planned_parts(
                matched_device.get("planned_parts", []),
            )
            if planned_parts:
                current_raw_parts: list[dict[str, Any]] = self._part_grid.get_data()
                existing_parts: list[dict[str, str]] = filter_valid_planned_parts(current_raw_parts)
                # ユーザーが手動追加・編集済みのパーツを消さず、重複しない予定パーツのみ末尾へ非破壊マージする
                existing_keys: set[tuple[str, str]] = {
                    (p["part_name"], p["serial_number"]) for p in existing_parts
                }
                merged_parts: list[dict[str, str]] = list(existing_parts)
                for part in planned_parts:
                    part_key: tuple[str, str] = (part["part_name"], part["serial_number"])
                    if part_key not in existing_keys:
                        existing_keys.add(part_key)
                        merged_parts.append(part)
                if merged_parts != current_raw_parts:
                    self._part_grid.set_data(merged_parts)
        self._grid_component.notify_change()
    #endregion


class FwsTimelinePrepPartGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        事前準備現行機行直下に展開される交換予定パーツ子グリッドコンポーネントクラス（第2階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全5列
        （ハンドル・No・パーツ名・シリアル・削除）の構成で交換予定パーツ行を管理します
        （見出し付き・パーツ追加ボタン表示・allow_empty=True）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_PART_NAME: int = 2
    """int - パーツ名列インデックス"""
    COL_SERIAL: int = 3
    """int - シリアル列インデックス"""
    COL_DELETE: int = 4
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "パーツ名", "シリアル", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 120, 120, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 60, 60, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 1, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_geometry_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し付き・パーツ追加ボタン表示・0件許容設定で基底グリッドを初期化し、
            変更通知・選択バインド・ジオメトリ同期コールバックを設定します。
        Args:
            parent: Any - 親ウィジェット（現行機行の frm_child_row）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            on_geometry_change: Callable[[], None] - 高さ・サイズ変化時の親グリッド同期通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_PART_GRID_TITLE
            ),
            add_button_text="パーツ追加",
            allow_empty=True,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelinePrepPartRow:
        """
        Summary:
            交換予定パーツ用の明細行インスタンスを生成します。
        Description:
            FwsTimelinePrepPartRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期交換予定パーツデータ辞書（デフォルト None）。
        Returns:
            FwsTimelinePrepPartRow - 生成された交換予定パーツ明細行。
        """
        return FwsTimelinePrepPartRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelinePrepPartRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        交換予定パーツ子グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全5列セル
        （ハンドル・No・パーツ名・シリアル・削除）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelinePrepPartGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親交換予定パーツグリッド参照・初期データ辞書および各入力ウィジェット属性を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelinePrepPartGrid - 親交換予定パーツグリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する交換予定パーツデータ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._part_grid: FwsTimelinePrepPartGrid = grid_component
        """FwsTimelinePrepPartGrid - 親交換予定パーツグリッドコンポーネント"""
        self._ent_part_name: ttk.Entry
        """ttk.Entry - パーツ名入力テキストボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            全5列のセルを構築し、初期値設定および変更通知イベントをバインドします。
        Description:
            ハンドル・No・パーツ名・シリアル・削除ボタンの各セルを生成し、
            確定イベントおよび初期データの保存値を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._part_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._part_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._part_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._part_grid.COL_PART_NAME:
                self._ent_part_name = self._create_entry_cell(frm_cell)
            elif col_idx == self._part_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._part_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        for ent_widget, key in (
            (self._ent_part_name, "part_name"),
            (self._ent_serial, "serial_number"),
        ):
            ent_widget.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            ent_widget.bind("<Return>", self._grid_component.notify_change, add="+")
            initial_val: str = str(self._initial_data.get(key, "")).strip()
            if initial_val:
                ent_widget.insert(0, initial_val)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            交換予定パーツ行の入力データを取得します。
        Description:
            パーツ名・シリアルの各入力値から前後空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - {"part_name", "serial_number"} の辞書。
        """
        return {
            "part_name": str(self._ent_part_name.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            交換予定パーツ行の全入力欄を初期状態へクリアします。
        Description:
            パーツ名・シリアルの各入力欄を空文字へ初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_part_name.delete(0, tk.END)
        self._ent_serial.delete(0, tk.END)
    #endregion


class _FwsTimelineSpareGridBase(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        予備品選択グリッド共通中間基底クラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、左ペイン予備品情報プロバイダ（onsite_spare_provider）の保持、
        背番号候補一覧取得（get_rm_candidates）、背番号による予備品レコード検索（find_spare_record）、
        および表示中全行の背番号候補最新化（refresh_candidates）を共通提供します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        title_text: str,
        add_button_text: str,
        allow_empty: bool,
        show_add_button: bool,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを指定構成で初期化し、左ペイン予備品情報プロバイダを保持します。
        Args:
            parent: Any - 親ウィジェット。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            title_text: str - 見出し文字列。
            add_button_text: str - 下部追加ボタン表示文字列。
            allow_empty: bool - 0件許容フラグ。
            show_add_button: bool - 下部追加ボタン表示フラグ。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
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
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数"""
    #endregion

    #region Public Methods
    def get_rm_candidates(self) -> list[str]:
        """
        Summary:
            左ペイン予備品情報から重複除去済みの背番号候補一覧を取得します。
        Description:
            onsite_spare_provider() の返却リストから rm_number を抽出し、
            出現順維持・空文字除外・重複除去済みリストを返却します。
        Args:
            なし
        Returns:
            list[str] - 重複除去済みの背番号候補文字列リスト。
        """
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [
                str(record.get("rm_number", ""))
                for record in self._onsite_spare_provider()
                if isinstance(record, Mapping)
            ]
        )

    def find_spare_record(self, rm_number: str) -> dict[str, str] | None:
        """
        Summary:
            指定背番号に一致する左ペイン予備品レコードの先頭1件を検索します。
        Description:
            rm_number の前後空白を除去し、非空の場合に onsite_spare_provider() を走査して
            rm_number が完全一致する最初のレコードを返却します。未一致時は None を返却します。
        Args:
            rm_number: str - 検索対象の背番号文字列。
        Returns:
            dict[str, str] | None - 一致した予備品データ辞書（該当なし時は None）。
        """
        rm_key: str = rm_number.strip()
        if not rm_key:
            return None
        for record in self._onsite_spare_provider():
            if isinstance(record, Mapping) and str(record.get("rm_number", "")).strip() == rm_key:
                return {
                    "rm_number": str(record.get("rm_number", "")).strip(),
                    "model_name": str(record.get("model_name", "")).strip(),
                    "serial_number": str(record.get("serial_number", "")).strip(),
                }
        return None

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全明細行における背番号コンボボックス候補を最新化します。
        Description:
            rows 内の各行に対して refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_candidates()
    #endregion


class FwsTimelinePrepSpareGrid(_FwsTimelineSpareGridBase):
    """
    Summary:
        事前準備予備機確認グリッドコンポーネントクラス。
    Description:
        _FwsTimelineSpareGridBase を継承し、「・予備機確認」見出し・
        全6列（ハンドル・No・背番号・型番・シリアル・削除）の明細グリッド
        （allow_empty=True・追加ボタン表示）を構築し、左ペイン予備品プロバイダ連携を提供します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_RM: int = 2
    """int - 背番号列インデックス"""
    COL_MODEL: int = 3
    """int - 型番列インデックス"""
    COL_SERIAL: int = 4
    """int - シリアル列インデックス"""
    COL_DELETE: int = 5
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "背番号", "型番", "シリアル", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 72, 95, 95, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 40, 50, 50, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 2, 3, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し「・予備機確認」・行追加ボタン表示・0件許容設定で共通予備品基底グリッドを初期化します。
        Args:
            parent: Any - 親ウィジェット。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            onsite_spare_provider=onsite_spare_provider,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_SPARE_GRID_TITLE
            ),
            add_button_text="行追加",
            allow_empty=True,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelinePrepSpareRow:
        """
        Summary:
            事前準備予備機確認用の明細行インスタンスを生成します。
        Description:
            FwsTimelinePrepSpareRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期予備品データ辞書（デフォルト None）。
        Returns:
            FwsTimelinePrepSpareRow - 生成された予備品明細行。
        """
        return FwsTimelinePrepSpareRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelinePrepSpareRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        事前準備予備機確認グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全6列セル（ハンドル・No・背番号・型番・シリアル・削除）を
        構築・制御し、背番号確定時の型番・シリアル自動補完および入力変更通知を行います。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelinePrepSpareGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親予備機確認グリッド参照、初期データ辞書、前回確定背番号およびウィジェット参照属性を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelinePrepSpareGrid - 親予備機確認グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する予備品データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._spare_grid: FwsTimelinePrepSpareGrid = grid_component
        """FwsTimelinePrepSpareGrid - 親予備機確認グリッドコンポーネント"""
        self._last_committed_rm: str = ""
        """str - 前回確定済みの背番号文字列"""
        self._cmb_rm: ttk.Combobox
        """ttk.Combobox - 背番号選択・入力コンボボックス"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 型番入力テキストボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            全6列のセルを構築し、初期値設定および背番号自動補完・変更通知イベントをバインドします。
        Description:
            ハンドル・No・背番号Combobox・型番Entry・シリアルEntry・削除ボタンを配置し、
            確定イベントおよび初期データの保存値を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._spare_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._spare_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._spare_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._spare_grid.COL_RM:
                self._cmb_rm = self._create_combobox_cell(
                    frm_cell,
                    self._spare_grid.get_rm_candidates,
                    on_selected=self._on_rm_selected,
                )
                self._cmb_rm.bind("<FocusOut>", self._on_rm_commit, add="+")
                self._cmb_rm.bind("<Return>", self._on_rm_commit, add="+")
            elif col_idx == self._spare_grid.COL_MODEL:
                self._ent_model = self._create_entry_cell(frm_cell)
                self._ent_model.bind("<FocusOut>", self._grid_component.notify_change, add="+")
                self._ent_model.bind("<Return>", self._grid_component.notify_change, add="+")
            elif col_idx == self._spare_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
                self._ent_serial.bind("<FocusOut>", self._grid_component.notify_change, add="+")
                self._ent_serial.bind("<Return>", self._grid_component.notify_change, add="+")
            elif col_idx == self._spare_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        rm_number: str = str(self._initial_data.get("rm_number", "")).strip()
        model_name: str = str(self._initial_data.get("model_name", "")).strip()
        serial_number: str = str(self._initial_data.get("serial_number", "")).strip()
        self._last_committed_rm = rm_number
        self._cmb_rm.set(rm_number)
        if model_name:
            self._ent_model.insert(0, model_name)
        if serial_number:
            self._ent_serial.insert(0, serial_number)

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号コンボボックスの候補一覧を最新化します。
        Description:
            親グリッドから最新の背番号候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.configure(values=self._spare_grid.get_rm_candidates())

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            予備機行の入力データを取得します。
        Description:
            背番号・型番・シリアルの各入力値から前後空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 予備品データ辞書（rm_number, model_name, serial_number）。
        """
        return {
            "rm_number": str(self._cmb_rm.get()).strip(),
            "model_name": str(self._ent_model.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            予備機行の全入力欄をクリアし候補一覧を復元します。
        Description:
            確定済み背番号・背番号Combobox・型番Entry・シリアルEntryを空にし、候補一覧を再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_rm = ""
        self._cmb_rm.set("")
        self._ent_model.delete(0, tk.END)
        self._ent_serial.delete(0, tk.END)
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _on_rm_selected(self) -> None:
        """
        Summary:
            背番号コンボボックス選択時に強制補完モードで確定処理を実行します。
        Description:
            同一値再選択時にも型番・シリアルを自動補完できるよう force_autocomplete=True で処理します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._commit_rm(force_autocomplete=True)

    def _on_rm_commit(self, _event: Any = None) -> None:
        """
        Summary:
            背番号コンボボックスの FocusOut / Return 時に確定処理を実行します。
        Description:
            未変更時の無動作判定を有効にするため force_autocomplete=False で処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._commit_rm(force_autocomplete=False)

    def _commit_rm(self, force_autocomplete: bool) -> None:
        """
        Summary:
            背番号確定時の型番・シリアル自動補完および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定値と同一の場合は何もしません。
            一致レコードがある場合は型番・シリアルを自動補完し、未一致時は既存値を非破壊保持したまま
            notify_change() を呼び出します。
        Args:
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        rm_number: str = str(self._cmb_rm.get()).strip()
        if not force_autocomplete and rm_number == self._last_committed_rm:
            return
        self._last_committed_rm = rm_number

        matched_spare: dict[str, str] | None = self._spare_grid.find_spare_record(rm_number)
        if matched_spare is not None:
            self._ent_model.delete(0, tk.END)
            if matched_spare["model_name"]:
                self._ent_model.insert(0, matched_spare["model_name"])
            self._ent_serial.delete(0, tk.END)
            if matched_spare["serial_number"]:
                self._ent_serial.insert(0, matched_spare["serial_number"])
        self._grid_component.notify_change()
    #endregion


class FwsTimelineLedCheckDeviceGrid(_FwsTimelineDeviceGridBase):
    """
    Summary:
        事前LED確認箇所対象機器グリッドコンポーネントクラス（第1階層）。
    Description:
        _FwsTimelineDeviceGridBase を継承し、全6列（ハンドル・No・詳細・ホスト名・機種名・削除）の
        グリッドを構築します（見出しなし・行追加ボタン表示・allow_empty=False）。
        左ペイン機器プロバイダ連携、チェックシートパス解決、フォルダ・ファイル起動、およびテーマ更新を提供します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_DETAIL: int = 2
    """int - 詳細展開トグル列インデックス"""
    COL_HOSTNAME: int = 3
    """int - ホスト名列インデックス"""
    COL_MODEL: int = 4
    """int - 機種名列インデックス"""
    COL_DELETE: int = 5
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "詳細", "ホスト名", "機種名", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 44, 120, 120, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 40, 60, 60, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 1, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_DETAIL, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        device_provider: Callable[[], list[dict[str, Any]]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        checksheet_path_resolver: Callable[[str], str],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            共通機器グリッド基底クラスを初期化し、チェックシートフォルダ・ファイル起動コールバック、
            およびパス解決関数を保持します。
        Args:
            parent: Any - 親ウィジェット。
            device_provider: Callable[[], list[dict[str, Any]]] - 左ペイン機器情報プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック。
            on_file_double_click: Callable[[str], None] - ファイルダブルクリック時コールバック。
            checksheet_path_resolver: Callable[[str], str] - 機種名からチェックシートフォルダパスを解決する関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            device_provider=device_provider,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - チェックシートフォルダクリック時コールバック"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック"""
        self._checksheet_path_resolver: Callable[[str], str] = checksheet_path_resolver
        """Callable[[str], str] - 機種名からのチェックシートパス解決関数"""
    #endregion

    #region Public Methods
    def resolve_checksheet_path(self, model_name: str) -> str:
        """
        Summary:
            機種名に対応するチェックシートフォルダパスを解決します。
        Description:
            model_name の前後空白を除去し、非空の場合は checksheet_path_resolver で解決した文字列、
            空文字の場合は空文字列を返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            str - 解決されたチェックシートフォルダパス文字列。
        """
        trimmed_model: str = model_name.strip()
        return self._checksheet_path_resolver(trimmed_model) if trimmed_model else ""

    def open_checksheet_folder(self, folder_path: str) -> None:
        """
        Summary:
            チェックシートフォルダクリック時のフォルダ起動処理を呼び出します。
        Description:
            on_folder_click コールバックへ対象フォルダパスと複数候補選択ダイアログ文言を渡します。
        Args:
            folder_path: str - 開く対象のチェックシートフォルダパス。
        Returns:
            None - 戻り値なし。
        """
        self._on_folder_click(
            [folder_path],
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_CHECKSHEET_DIALOG_TITLE
            ),
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_CHECKSHEET_DIALOG_MSG
            ),
        )

    def open_checksheet_file(self, file_path: str) -> None:
        """
        Summary:
            チェックシートファイルダブルクリック時のファイル起動処理を呼び出します。
        Description:
            on_file_double_click コールバックへ実ファイルパスを渡して起動します。
        Args:
            file_path: str - 起動対象のファイルパス。
        Returns:
            None - 戻り値なし。
        """
        self._on_file_double_click(file_path)

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全機器行のホスト名候補およびチェックシート表示を最新化します。
        Description:
            各行に対して refresh_candidates() および refresh_checksheet() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_candidates()
            row.refresh_checksheet()
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelineLedCheckDeviceRow:
        """
        Summary:
            LED確認箇所対象機器用の明細行インスタンスを生成します。
        Description:
            FwsTimelineLedCheckDeviceRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期機器データ辞書（デフォルト None）。
        Returns:
            FwsTimelineLedCheckDeviceRow - 生成されたLED確認対象機器明細行。
        """
        return FwsTimelineLedCheckDeviceRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelineLedCheckDeviceRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        LED確認箇所対象機器グリッドの1行分明細および配下チェックシート・LED明細子グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、メイン6列（ハンドル・No・詳細トグル・ホスト名・機種名・削除）と、
        初期展開状態の frm_child_row（チェックシートリンク・ファイル名一覧・FwsTimelineLedCheckItemGrid）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelineLedCheckDeviceGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            初期展開フラグを True へ設定し、親グリッド参照・非活性状態・チェックシート状態・
            各ウィジェット参照属性を初期化します。ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelineLedCheckDeviceGrid - 親LED確認対象機器グリッド。
            initial_data: dict[str, Any] | None - 初期機器データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._is_expanded = True
        self._device_grid: FwsTimelineLedCheckDeviceGrid = grid_component
        """FwsTimelineLedCheckDeviceGrid - 親LED確認対象機器グリッド"""
        self._is_disabled: bool = False
        """bool - 行の非活性状態フラグ"""
        self._checksheet_path: str = ""
        """str - 現在参照中のチェックシートフォルダパス"""
        self._last_committed_hostname: str = ""
        """str - 前回確定済みのホスト名文字列"""
        self._last_resolved_model_name: str = ""
        """str - 前回チェックシート解決済みの機種名"""
        self._last_committed_model_name: str = ""
        """str - 前回変更通知・確定済みの機種名"""
        self._cmb_hostname: ttk.Combobox
        """ttk.Combobox - ホスト名選択・入力コンボボックス"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 機種名入力テキストボックス"""
        self._frm_checksheet: ttk.Frame
        """ttk.Frame - チェックシートリンク配置フレーム"""
        self._lbl_checksheet: ttk.Label
        """ttk.Label - チェックシート見出しラベル"""
        self._txt_checksheet: fws_gui_wgt_hyperlink.FwsHyperlink
        """fws_gui_wgt_hyperlink.FwsHyperlink - チェックシートフォルダハイパーリンク"""
        self._lst_checksheet_files: fws_gui_wgt_folder_file_list.FwsFolderFileList
        """fws_gui_wgt_folder_file_list.FwsFolderFileList - チェックシートファイル一覧ウィジェット"""
        self._led_item_grid: FwsTimelineLedCheckItemGrid
        """FwsTimelineLedCheckItemGrid - 配下のLED確認明細子グリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン6列および直下の展開用子行（チェックシートリンク・ファイル一覧・LED確認明細子グリッド）を構築します。
        Description:
            詳細トグルボタンを初期展開「▼」で生成し、ホスト名・機種名の連動イベントを接続した上で、
            frm_child_row 内にチェックシートパスリンク・ファイル一覧および FwsTimelineLedCheckItemGrid をマウントし、
            初期データの値を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._device_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._device_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._device_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._device_grid.COL_DETAIL:
                btn_expand: ttk.Button = self._create_toggle_button_cell(
                    frm_cell,
                    command=self._toggle_child_grid,
                )
                btn_expand.configure(text="▼")
            elif col_idx == self._device_grid.COL_HOSTNAME:
                self._cmb_hostname = self._create_combobox_cell(
                    frm_cell,
                    self._device_grid.get_hostname_candidates,
                    on_selected=self._on_hostname_selected,
                )
                self._cmb_hostname.bind("<FocusOut>", self._on_hostname_commit, add="+")
                self._cmb_hostname.bind("<Return>", self._on_hostname_commit, add="+")
            elif col_idx == self._device_grid.COL_MODEL:
                self._ent_model = self._create_entry_cell(frm_cell)
                self._ent_model.bind("<KeyRelease>", self._on_model_key_release, add="+")
                self._ent_model.bind("<FocusOut>", self._on_model_commit, add="+")
                self._ent_model.bind("<Return>", self._on_model_commit, add="+")
            elif col_idx == self._device_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._frm_checksheet = ttk.Frame(
            self.frm_child_row,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._frm_checksheet.pack(fill=tk.X, expand=True, padx=(6, 6), pady=(4, 2))
        self._frm_checksheet.columnconfigure(1, weight=1)

        self._lbl_checksheet = ttk.Label(
            self._frm_checksheet,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_CHECKSHEET_LABEL
            ),
            style="TargetDeviceGridCellEven.TLabel",
            anchor=tk.W,
        )
        self._lbl_checksheet.grid(row=0, column=0, sticky=tk.NW, padx=(0, 4))
        self._stripe_labels.append(self._lbl_checksheet)

        self._txt_checksheet = fws_gui_wgt_hyperlink.FwsHyperlink(
            self._frm_checksheet,
            width=1,
        )
        self._txt_checksheet.set_callbacks(self._on_checksheet_link_click)
        self._txt_checksheet.grid(row=0, column=1, sticky=tk.EW)

        self._lst_checksheet_files = (
            fws_gui_wgt_folder_file_list.FwsFolderFileList(
                self.frm_child_row,
                height=3,
                on_file_double_click=self._device_grid.open_checksheet_file,
            )
        )
        self._lst_checksheet_files.pack(fill=tk.X, expand=True, padx=(6, 6), pady=(0, 4))

        raw_rows: Any = self._initial_data.get("led_rows")
        led_rows: list[dict[str, Any]] = (
            [dict(item) for item in raw_rows if isinstance(item, dict)]
            if isinstance(raw_rows, list)
            else []
        )
        self._led_item_grid = FwsTimelineLedCheckItemGrid(
            self.frm_child_row,
            on_change=self._grid_component.notify_change,
            on_bind_select=self._device_grid.bind_select_target,
            on_geometry_change=self._device_grid.sync_geometry,
        )
        self._mount_child_grid(self._led_item_grid, initial_data=led_rows)

        initial_hostname: str = str(self._initial_data.get("hostname", "")).strip()
        model_name: str = str(self._initial_data.get("model_name", "")).strip()
        self._last_committed_hostname = initial_hostname
        self._last_resolved_model_name = model_name
        self._last_committed_model_name = model_name
        self._cmb_hostname.set(initial_hostname)
        if model_name:
            self._ent_model.insert(0, model_name)

        saved_path: str = str(self._initial_data.get("checksheet_path", "")).strip()
        if not saved_path and model_name:
            saved_path = self._device_grid.resolve_checksheet_path(model_name)
        self._apply_checksheet_path(saved_path)

    def refresh_theme(self) -> None:
        """
        Summary:
            行内セル・子グリッドおよび展開用チェックシート部品へ現在テーマ配色を同期します。
        Description:
            基底クラスのテーマ更新の後、二重適用を避けるためチェックシートフレームと
            ファイル一覧ウィジェットのみに対して apply_widget_theme() を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().refresh_theme()
        fws_gui_util_style.apply_widget_theme(self._frm_checksheet)
        fws_gui_util_style.apply_widget_theme(self._lst_checksheet_files)

    def refresh_checksheet(self) -> None:
        """
        Summary:
            機種名からチェックシートフォルダパスおよびファイル一覧を再解決して反映します。
        Description:
            現在の機種名入力値を取得し、resolve_checksheet_path() の解決結果を
            ハイパーリンクおよびファイル一覧ウィジェットへ適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        model_name: str = str(self._ent_model.get()).strip()
        self._last_resolved_model_name = model_name
        target_path: str = self._device_grid.resolve_checksheet_path(model_name)
        self._apply_checksheet_path(target_path)

    def refresh_candidates(self) -> None:
        """
        Summary:
            ホスト名コンボボックスの候補一覧を最新化します。
        Description:
            親グリッドから最新のホスト名候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_hostname.configure(values=self._device_grid.get_hostname_candidates())

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            対象機器の入力情報および配下LED確認明細行データを取得します。
        Description:
            hostname、model_name、checksheet_path、および led_rows（子グリッド get_data() 結果）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - LED確認対象機器データ辞書。
        """
        return {
            "hostname": str(self._cmb_hostname.get()).strip(),
            "model_name": str(self._ent_model.get()).strip(),
            "checksheet_path": self._checksheet_path,
            "led_rows": self._led_item_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            対象機器の全入力値・チェックシート表示および配下LED明細子グリッドを初期化します。
        Description:
            ホスト名・機種名・チェックシート表示をクリアし、配下子グリッドを空1行状態へリセットした上で
            ホスト名候補一覧を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_hostname = ""
        self._last_resolved_model_name = ""
        self._last_committed_model_name = ""
        self._cmb_hostname.set("")
        self._ent_model.delete(0, tk.END)
        self._apply_checksheet_path("")
        self._led_item_grid.clear_rows()
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _apply_extra_row_style(self, is_even: bool) -> None:
        """
        Summary:
            チェックシートリンク配置フレームのスタイルを行の偶数/奇数ストライプへ同期します。
        Description:
            偶数行・奇数行に応じて TargetDeviceGridCellEven.TFrame または Odd.TFrame を適用します。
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
        self._frm_checksheet.configure(style=frame_style)

    def _apply_extra_disabled_state(self, is_disabled: bool) -> None:
        """
        Summary:
            展開用チェックシート領域の活性/非活性状態を同期します。
        Description:
            チェックシート見出しラベルおよびファイル一覧ウィジェットの状態を切り替え、
            ハイパーリンク内部テキストの常時 disabled 設計を保護したままクリック抑止用フラグを更新します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        # FwsHyperlink 本体は文字編集不可保護のため常時 disabled なので、クリック抑止は _is_disabled フラグ側で制御する
        self._is_disabled = bool(is_disabled)
        self._lbl_checksheet.configure(state="disabled" if self._is_disabled else "normal")
        self._lst_checksheet_files.set_disabled(self._is_disabled)

    def _on_hostname_selected(self) -> None:
        """
        Summary:
            ホスト名コンボボックス選択時に強制補完モードで確定処理を実行します。
        Description:
            同一ホスト名再選択時にも機種名補完とチェックシート再解決を実行するため
            force_autocomplete=True で _on_hostname_committed() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_hostname_committed(force_autocomplete=True)

    def _on_hostname_commit(self, _event: Any = None) -> None:
        """
        Summary:
            ホスト名コンボボックスの FocusOut / Return 時に確定処理を実行します。
        Description:
            未変更時の無動作判定を有効にするため force_autocomplete=False で処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._on_hostname_committed(force_autocomplete=False)

    def _on_hostname_committed(self, force_autocomplete: bool) -> None:
        """
        Summary:
            ホスト名確定時の機種名自動補完・チェックシート更新および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定ホスト名と同一の場合は何もしません。
            一致レコードが存在する場合は機種名を自動補完して refresh_checksheet() を実行し、
            未一致時は既存機種名を非破壊保持したまま notify_change() を呼び出します。
        Args:
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        hostname: str = str(self._cmb_hostname.get()).strip()
        # FocusOut 等の再発火時に値が前回確定時と同一なら補完・変更通知をスキップする
        if not force_autocomplete and hostname == self._last_committed_hostname:
            return
        self._last_committed_hostname = hostname

        matched_device: dict[str, Any] | None = self._device_grid.find_device_record(hostname)
        if matched_device is not None:
            resolved_model: str = str(matched_device.get("model_name", "")).strip()
            self._ent_model.delete(0, tk.END)
            if resolved_model:
                self._ent_model.insert(0, resolved_model)
            self._last_committed_model_name = resolved_model
            self.refresh_checksheet()
        self._grid_component.notify_change()

    def _on_model_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            機種名入力欄のキーリリース時にチェックシートリンク・ファイル一覧を再解決します。
        Description:
            前回解決済み機種名と現在値が変化した場合に refresh_checksheet() を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        # キー入力中はリンク・ファイル表示のリアルタイム追従のみ行い、DB保存通知は確定時（Commit）まで遅延する
        current_model: str = str(self._ent_model.get()).strip()
        if current_model != self._last_resolved_model_name:
            self.refresh_checksheet()

    def _on_model_commit(self, _event: Any = None) -> None:
        """
        Summary:
            機種名確定（FocusOut / Return）時にチェックシート同期および変更通知を行います。
        Description:
            現在値が前回解決済み機種名と異なる場合に refresh_checksheet() を実行し、
            前回確定済み機種名と異なる場合に notify_change() を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        current_model: str = str(self._ent_model.get()).strip()
        if current_model != self._last_resolved_model_name:
            self.refresh_checksheet()
        if current_model != self._last_committed_model_name:
            self._last_committed_model_name = current_model
            self._grid_component.notify_change()

    def _apply_checksheet_path(self, folder_path: str) -> None:
        """
        Summary:
            チェックシートフォルダパスをリンクおよびファイル名一覧ウィジェットへ反映します。
        Description:
            前後空白を除去したパスを _checksheet_path へ保持し、ハイパーリンクおよび
            ファイル名一覧ウィジェットを更新します。
        Args:
            folder_path: str - 表示・走査対象のチェックシートフォルダパス。
        Returns:
            None - 戻り値なし。
        """
        trimmed_path: str = folder_path.strip()
        self._checksheet_path = trimmed_path
        if trimmed_path:
            self._txt_checksheet.set_link(trimmed_path, trimmed_path)
        else:
            self._txt_checksheet.set_link("", "")
        self._lst_checksheet_files.set_folder_path(trimmed_path)

    def _on_checksheet_link_click(self, _target: str) -> None:
        """
        Summary:
            チェックシートハイパーリンククリック時にフォルダ起動処理を呼び出します。
        Description:
            非活性時またはパス未設定時はクリックを抑止し、それ以外の場合に
            親グリッドの open_checksheet_folder() を呼び出します。
        Args:
            _target: str - リンク設定パス（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or not self._checksheet_path:
            return
        self._device_grid.open_checksheet_folder(self._checksheet_path)
    #endregion


class FwsTimelineLedCheckItemGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        LED確認箇所対象機器行直下に展開されるLED確認明細子グリッドコンポーネントクラス（第2階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全7列
        （ハンドル・No・開始No・終了No・LED名称・状態・削除）の構成でLED確認明細行を管理します
        （見出し付き・行追加ボタン表示・allow_empty=False）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_START_NO: int = 2
    """int - 開始No列インデックス"""
    COL_END_NO: int = 3
    """int - 終了No列インデックス"""
    COL_LED_NAME: int = 4
    """int - LED名称列インデックス"""
    COL_LED_STATUS: int = 5
    """int - 状態列インデックス"""
    COL_DELETE: int = 6
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "開始No", "終了No", "LED名称", "状態", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 56, 56, 90, 90, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 46, 46, 50, 50, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 0, 1, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_geometry_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し付き・行追加ボタン表示・0件不可設定で基底グリッドを初期化し、
            変更通知・選択バインド・ジオメトリ同期コールバックを設定します。
        Args:
            parent: Any - 親ウィジェット（対象機器行の frm_child_row）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            on_geometry_change: Callable[[], None] - 高さ・サイズ変化時の親グリッド同期通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_ITEM_GRID_TITLE
            ),
            add_button_text="行追加",
            allow_empty=False,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelineLedCheckItemRow:
        """
        Summary:
            LED確認明細用の明細行インスタンスを生成します。
        Description:
            FwsTimelineLedCheckItemRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期LED明細データ辞書（デフォルト None）。
        Returns:
            FwsTimelineLedCheckItemRow - 生成されたLED確認明細行。
        """
        return FwsTimelineLedCheckItemRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelineLedCheckItemRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        LED確認明細子グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全7列セル
        （ハンドル・No・開始No・終了No・LED名称・状態・削除）を構築・制御します。
    """

    LED_NUMBER_VALUES: tuple[str, ...] = tuple(f"{idx:02d}" for idx in range(1, 100))
    """tuple[str, ...] - 開始No/終了Noコンボボックス候補（01〜99）"""

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelineLedCheckItemGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親LED確認明細グリッド参照・初期データ辞書および各入力ウィジェット属性を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelineLedCheckItemGrid - 親LED確認明細グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定するLED明細データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._item_grid: FwsTimelineLedCheckItemGrid = grid_component
        """FwsTimelineLedCheckItemGrid - 親LED確認明細グリッドコンポーネント"""
        self._cmb_start_no: ttk.Combobox
        """ttk.Combobox - 開始No入力・選択コンボボックス（01〜99）"""
        self._cmb_end_no: ttk.Combobox
        """ttk.Combobox - 終了No入力・選択コンボボックス（01〜99）"""
        self._ent_led_name: ttk.Entry
        """ttk.Entry - LED名称入力テキストボックス"""
        self._ent_led_status: ttk.Entry
        """ttk.Entry - 状態入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            全7列のセルを構築し、初期値設定および変更通知イベントをバインドします。
        Description:
            ハンドル・No・開始No・終了No・LED名称・状態・削除ボタンの各セルを生成し、
            確定イベントおよび初期データの保存値を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._item_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._item_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._item_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._item_grid.COL_START_NO:
                self._cmb_start_no = self._create_combobox_cell(
                    frm_cell,
                    self._get_led_number_candidates,
                    on_selected=self._grid_component.notify_change,
                )
                self._cmb_start_no.bind("<Return>", self._grid_component.notify_change, add="+")
                self._cmb_start_no.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            elif col_idx == self._item_grid.COL_END_NO:
                self._cmb_end_no = self._create_combobox_cell(
                    frm_cell,
                    self._get_led_number_candidates,
                    on_selected=self._grid_component.notify_change,
                )
                self._cmb_end_no.bind("<Return>", self._grid_component.notify_change, add="+")
                self._cmb_end_no.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            elif col_idx == self._item_grid.COL_LED_NAME:
                self._ent_led_name = self._create_entry_cell(frm_cell)
                self._ent_led_name.bind("<Return>", self._grid_component.notify_change, add="+")
                self._ent_led_name.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            elif col_idx == self._item_grid.COL_LED_STATUS:
                self._ent_led_status = self._create_entry_cell(frm_cell)
                self._ent_led_status.bind("<Return>", self._grid_component.notify_change, add="+")
                self._ent_led_status.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            elif col_idx == self._item_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        start_no: str = str(self._initial_data.get("start_no", "")).strip()
        end_no: str = str(self._initial_data.get("end_no", "")).strip()
        led_name: str = str(self._initial_data.get("led_name", "")).strip()
        led_status: str = str(self._initial_data.get("led_status", "")).strip()
        if start_no:
            self._cmb_start_no.set(start_no)
        if end_no:
            self._cmb_end_no.set(end_no)
        if led_name:
            self._ent_led_name.insert(0, led_name)
        if led_status:
            self._ent_led_status.insert(0, led_status)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            LED確認明細行の入力データを取得します。
        Description:
            開始No・終了No・LED名称・状態の各入力値から前後空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - {"start_no", "end_no", "led_name", "led_status"} の辞書。
        """
        return {
            "start_no": str(self._cmb_start_no.get()).strip(),
            "end_no": str(self._cmb_end_no.get()).strip(),
            "led_name": str(self._ent_led_name.get()).strip(),
            "led_status": str(self._ent_led_status.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            LED確認明細行の全入力欄を初期状態へクリアします。
        Description:
            開始No・終了No・LED名称・状態の各入力欄を空文字へ初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_start_no.set("")
        self._cmb_end_no.set("")
        self._ent_led_name.delete(0, tk.END)
        self._ent_led_status.delete(0, tk.END)
    #endregion

    #region Private Methods
    def _get_led_number_candidates(self) -> list[str]:
        """
        Summary:
            開始No / 終了No コンボボックス向けの番号候補リストを取得します。
        Description:
            LED_NUMBER_VALUES（01〜99）をリスト化して返却します。
        Args:
            なし
        Returns:
            list[str] - 01〜99 のゼロ埋め番号文字列リスト。
        """
        return list(self.LED_NUMBER_VALUES)
    #endregion


class FwsTimelineWorkReplacePartGrid(_FwsTimelineSpareGridBase):
    """
    Summary:
        現地対応(作業)交換パーツ一覧グリッドコンポーネントクラス（第1階層）。
    Description:
        _FwsTimelineSpareGridBase を継承し、「・交換パーツ」見出し・全7列
        （ハンドル・No・抜去品トグル・背番号・型番・S/N・削除）の明細グリッド
        （allow_empty=True・パーツ追加ボタン表示）を構築し、各行配下に抜去品情報子グリッドを保持します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_REMOVED: int = 2
    """int - 抜去品展開トグル列インデックス"""
    COL_RM: int = 3
    """int - 背番号列インデックス"""
    COL_MODEL: int = 4
    """int - 型番列インデックス"""
    COL_SERIAL: int = 5
    """int - S/N列インデックス"""
    COL_DELETE: int = 6
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "抜去品", "背番号", "型番", "S/N", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 52, 72, 95, 95, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 44, 40, 50, 50, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 2, 3, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_REMOVED, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し「・交換パーツ」・パーツ追加ボタン表示・0件許容設定で共通予備品基底グリッドを初期化します。
        Args:
            parent: Any - 親ウィジェット。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - 左ペイン予備品情報プロバイダ関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            onsite_spare_provider=onsite_spare_provider,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REPLACE_GRID_TITLE
            ),
            add_button_text="パーツ追加",
            allow_empty=True,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelineWorkReplacePartRow:
        """
        Summary:
            交換パーツ用の明細行インスタンスを生成します。
        Description:
            FwsTimelineWorkReplacePartRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期交換パーツデータ辞書（デフォルト None）。
        Returns:
            FwsTimelineWorkReplacePartRow - 生成された交換パーツ明細行。
        """
        return FwsTimelineWorkReplacePartRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelineWorkReplacePartRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        現地対応(作業)交換パーツ一覧グリッドの1行分明細および配下抜去品子グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、メイン7列
        （ハンドル・No・抜去品トグル・背番号・型番・S/N・削除）と、
        初期展開状態の frm_child_row（FwsTimelineWorkRemovedPartGrid）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelineWorkReplacePartGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            初期展開フラグを True へ設定し、親交換パーツグリッド参照・前回確定背番号・
            各入力ウィジェットおよび子抜去品グリッド参照属性を初期化します。ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelineWorkReplacePartGrid - 親交換パーツグリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期交換パーツデータ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._is_expanded = True
        self._replace_grid: FwsTimelineWorkReplacePartGrid = grid_component
        """FwsTimelineWorkReplacePartGrid - 親交換パーツグリッドコンポーネント"""
        self._last_committed_rm: str = ""
        """str - 前回確定済みの背番号文字列"""
        self._cmb_rm: ttk.Combobox
        """ttk.Combobox - 背番号選択・入力コンボボックス"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 型番入力テキストボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - S/N入力テキストボックス"""
        self._removed_grid: FwsTimelineWorkRemovedPartGrid
        """FwsTimelineWorkRemovedPartGrid - 配下の抜去品情報子グリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン7列および直下の展開用子行（抜去品情報子グリッド）を構築します。
        Description:
            抜去品トグルボタンを初期展開「▼」で生成し、背番号連動および型番・S/N の変更通知を接続した上で、
            frm_child_row 内に FwsTimelineWorkRemovedPartGrid をマウントし、初期データ（旧フラット形式互換含む）を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._replace_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._replace_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._replace_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._replace_grid.COL_REMOVED:
                btn_expand: ttk.Button = self._create_toggle_button_cell(
                    frm_cell,
                    command=self._toggle_child_grid,
                )
                btn_expand.configure(text="▼")
            elif col_idx == self._replace_grid.COL_RM:
                self._cmb_rm = self._create_combobox_cell(
                    frm_cell,
                    self._replace_grid.get_rm_candidates,
                    on_selected=self._on_rm_selected,
                )
                self._cmb_rm.bind("<FocusOut>", self._on_rm_commit, add="+")
                self._cmb_rm.bind("<Return>", self._on_rm_commit, add="+")
            elif col_idx == self._replace_grid.COL_MODEL:
                self._ent_model = self._create_entry_cell(frm_cell)
            elif col_idx == self._replace_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._replace_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._removed_grid = FwsTimelineWorkRemovedPartGrid(
            self.frm_child_row,
            on_change=self._grid_component.notify_change,
            on_bind_select=self._replace_grid.bind_select_target,
            on_geometry_change=self._replace_grid.sync_geometry,
        )
        raw_removed: Any = self._initial_data.get("removed_parts")
        removed_parts: list[dict[str, Any]]
        # 新2階層形式（removed_parts リスト）と旧フラット形式（親辞書直下キー）の双方を復元可能にする
        if isinstance(raw_removed, list):
            removed_parts = [dict(item) for item in raw_removed if isinstance(item, dict)]
        else:
            legacy_model: str = str(self._initial_data.get("removed_model_name", "")).strip()
            legacy_serial: str = str(self._initial_data.get("removed_serial_number", "")).strip()
            legacy_assumed_rm: str = str(self._initial_data.get("assumed_rm_number", "")).strip()
            if legacy_model or legacy_serial or legacy_assumed_rm:
                removed_parts = [
                    {
                        "removed_model_name": legacy_model,
                        "removed_serial_number": legacy_serial,
                        "assumed_rm_number": legacy_assumed_rm,
                    }
                ]
            else:
                removed_parts = []
        self._mount_child_grid(self._removed_grid, initial_data=removed_parts)

        rm_number: str = str(self._initial_data.get("spare_rm_number", "")).strip()
        self._last_committed_rm = rm_number
        self._cmb_rm.set(rm_number)

        for ent_widget, key in (
            (self._ent_model, "spare_model_name"),
            (self._ent_serial, "spare_serial_number"),
        ):
            ent_widget.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            ent_widget.bind("<Return>", self._grid_component.notify_change, add="+")
            initial_val: str = str(self._initial_data.get(key, "")).strip()
            if initial_val:
                ent_widget.insert(0, initial_val)

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号コンボボックスの候補一覧を最新化します。
        Description:
            親グリッドから最新の背番号候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.configure(values=self._replace_grid.get_rm_candidates())

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            交換パーツ行の入力情報および配下抜去品データを取得します。
        Description:
            spare_rm_number、spare_model_name、spare_serial_number、および removed_parts
            （子グリッド get_data() 結果）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 交換パーツデータ辞書。
        """
        return {
            "spare_rm_number": str(self._cmb_rm.get()).strip(),
            "spare_model_name": str(self._ent_model.get()).strip(),
            "spare_serial_number": str(self._ent_serial.get()).strip(),
            "removed_parts": self._removed_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            交換パーツ行の全入力欄および配下抜去品子グリッドを初期化します。
        Description:
            前回確定背番号・背番号Combobox・型番・S/N を空文字にし、
            配下子グリッドをクリアした上で背番号候補一覧を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._last_committed_rm = ""
        self._cmb_rm.set("")
        self._ent_model.delete(0, tk.END)
        self._ent_serial.delete(0, tk.END)
        self._removed_grid.clear_rows()
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _on_rm_selected(self) -> None:
        """
        Summary:
            背番号コンボボックス選択時に強制補完モードで確定処理を実行します。
        Description:
            同一背番号再選択時にも型番・S/N を自動補完できるよう force_autocomplete=True で処理します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._commit_rm(force_autocomplete=True)

    def _on_rm_commit(self, _event: Any = None) -> None:
        """
        Summary:
            背番号コンボボックスの FocusOut / Return 時に確定処理を実行します。
        Description:
            未変更時の無動作判定を有効にするため force_autocomplete=False で処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._commit_rm(force_autocomplete=False)

    def _commit_rm(self, force_autocomplete: bool) -> None:
        """
        Summary:
            背番号確定時の型番・S/N 自動補完および変更通知を行います。
        Description:
            force_autocomplete が False かつ前回確定値と同一の場合は何もしません。
            一致レコードがある場合は型番・S/N を自動補完し、未一致時は既存値を非破壊保持したまま
            notify_change() を呼び出します。
        Args:
            force_autocomplete: bool - 同一値再選択時にも補完を実行する場合は True。
        Returns:
            None - 戻り値なし。
        """
        rm_number: str = str(self._cmb_rm.get()).strip()
        if not force_autocomplete and rm_number == self._last_committed_rm:
            return
        self._last_committed_rm = rm_number

        matched_spare: dict[str, str] | None = self._replace_grid.find_spare_record(rm_number)
        if matched_spare is not None:
            self._ent_model.delete(0, tk.END)
            if matched_spare["model_name"]:
                self._ent_model.insert(0, matched_spare["model_name"])
            self._ent_serial.delete(0, tk.END)
            if matched_spare["serial_number"]:
                self._ent_serial.insert(0, matched_spare["serial_number"])
        self._grid_component.notify_change()
    #endregion


class FwsTimelineWorkRemovedPartGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        現地対応(作業)交換パーツ行直下に展開される抜去品情報子グリッドコンポーネントクラス（第2階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全6列
        （ハンドル・No・型番または品名・S/N・想定背番号・削除）の構成で抜去品明細行を管理します
        （見出し付き・抜去品追加ボタン表示・allow_empty=False）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_MODEL: int = 2
    """int - 型番または品名列インデックス"""
    COL_SERIAL: int = 3
    """int - S/N列インデックス"""
    COL_ASSUMED_RM: int = 4
    """int - 想定背番号列インデックス"""
    COL_DELETE: int = 5
    """int - 削除ボタン列インデックス"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "型番または品名", "S/N", "想定背番号", "削除")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (24, 30, 120, 100, 90, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 60, 50, 50, 42)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 2, 2, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_DELETE})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        on_change: Callable[[], None],
        on_bind_select: Callable[[tk.Misc], None],
        on_geometry_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            見出し「・抜去品情報」・抜去品追加ボタン表示・0件不可設定で基底グリッドを初期化し、
            変更通知・選択バインド・ジオメトリ同期コールバックを設定します。
        Args:
            parent: Any - 親ウィジェット（交換パーツ行の frm_child_row）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_bind_select: Callable[[tk.Misc], None] - 選択イベント再帰バインド関数。
            on_geometry_change: Callable[[], None] - 高さ・サイズ変化時の親グリッド同期通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REPLACE_REMOVED_HEADING
            ),
            add_button_text="抜去品追加",
            allow_empty=False,
            show_add_button=True,
            on_change=on_change,
            on_bind_select=on_bind_select,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsTimelineWorkRemovedPartRow:
        """
        Summary:
            抜去品情報用の明細行インスタンスを生成します。
        Description:
            FwsTimelineWorkRemovedPartRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期抜去品データ辞書（デフォルト None）。
        Returns:
            FwsTimelineWorkRemovedPartRow - 生成された抜去品明細行。
        """
        return FwsTimelineWorkRemovedPartRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsTimelineWorkRemovedPartRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        抜去品情報子グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全6列セル
        （ハンドル・No・型番または品名・S/N・想定背番号・削除）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsTimelineWorkRemovedPartGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親抜去品グリッド参照・初期データ辞書および各入力ウィジェット属性を初期化します。
            ウィジェット構築は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsTimelineWorkRemovedPartGrid - 親抜去品グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する抜去品データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._removed_grid: FwsTimelineWorkRemovedPartGrid = grid_component
        """FwsTimelineWorkRemovedPartGrid - 親抜去品グリッドコンポーネント"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 型番または品名入力テキストボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - S/N入力テキストボックス"""
        self._ent_assumed_rm: ttk.Entry
        """ttk.Entry - 想定背番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            全6列のセルを構築し、初期値設定および変更通知イベントをバインドします。
        Description:
            ハンドル・No・型番または品名・S/N・想定背番号・削除ボタンの各セルを生成し、
            確定イベントおよび初期データの保存値を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()
        self._stripe_labels.clear()
        self._readonly_widgets.clear()

        for col_idx in range(len(self._removed_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._removed_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._removed_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._removed_grid.COL_MODEL:
                self._ent_model = self._create_entry_cell(frm_cell)
            elif col_idx == self._removed_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._removed_grid.COL_ASSUMED_RM:
                self._ent_assumed_rm = self._create_entry_cell(frm_cell)
            elif col_idx == self._removed_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        for ent_widget, key in (
            (self._ent_model, "removed_model_name"),
            (self._ent_serial, "removed_serial_number"),
            (self._ent_assumed_rm, "assumed_rm_number"),
        ):
            ent_widget.bind("<FocusOut>", self._grid_component.notify_change, add="+")
            ent_widget.bind("<Return>", self._grid_component.notify_change, add="+")
            initial_val: str = str(self._initial_data.get(key, "")).strip()
            if initial_val:
                ent_widget.insert(0, initial_val)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            抜去品行の入力データを取得します。
        Description:
            型番または品名・S/N・想定背番号の各入力値から前後空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - {"removed_model_name", "removed_serial_number", "assumed_rm_number"} の辞書。
        """
        return {
            "removed_model_name": str(self._ent_model.get()).strip(),
            "removed_serial_number": str(self._ent_serial.get()).strip(),
            "assumed_rm_number": str(self._ent_assumed_rm.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            抜去品行の全入力欄を初期状態へクリアします。
        Description:
            型番または品名・S/N・想定背番号の各入力欄を空文字へ初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_model.delete(0, tk.END)
        self._ent_serial.delete(0, tk.END)
        self._ent_assumed_rm.delete(0, tk.END)
    #endregion
#endregion
