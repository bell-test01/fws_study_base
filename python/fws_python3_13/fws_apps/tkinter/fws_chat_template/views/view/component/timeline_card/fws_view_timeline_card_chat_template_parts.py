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

from fws_lib.tkinter.util import (
    fws_util_lib_style,
    fws_util_lib_tkinter,
)
from fws_lib.tkinter.views.view.component import (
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

    def _build_side_label(self, label: str, label_width: int) -> ttk.Label | None:
        """
        Summary:
            入力パーツ左側に見出しラベルを生成・配置します。
        Description:
            label が非空の場合のみ ttk.Label（label_width > 0 なら width 指定）を左寄せ生成・配置し、
            生成したラベルを返却します。空文字の場合は None を返却します。
        Args:
            label: str - 左側見出し表示文言。
            label_width: int - 見出しラベル幅（0以下の場合は自動幅）。
        Returns:
            ttk.Label | None - 生成されたラベルウィジェット（非表示時は None）。
        """
        if not label:
            return None
        label_kwargs: dict[str, Any] = {"text": label, "anchor": tk.W}
        if label_width > 0:
            label_kwargs["width"] = label_width
        lbl_title: ttk.Label = ttk.Label(self, **label_kwargs)
        lbl_title.pack(side=tk.LEFT, padx=(0, 6))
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
            既存内容をクリアし、値が非空の場合のみ文字列を挿入します。
        Args:
            val: Any - 設定対象の値。
        Returns:
            None - 戻り値なし。
        """
        self.txt_input.delete("1.0", tk.END)
        text_val: str = "" if val is None else str(val)
        if text_val:
            self.txt_input.insert("1.0", text_val)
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
        self.lbl_title = self._build_side_label(self._label, self._label_width)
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
        self.cmb_input = ttk.Combobox(self, width=1, postcommand=self._postcommand)
        self.cmb_input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.cmb_input.bind("<FocusOut>", self._notify_change)
        self.cmb_input.bind("<<ComboboxSelected>>", self._on_select)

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
        frm_files.columnconfigure(0, weight=1)
        frm_files.rowconfigure(0, weight=1)

        self.trv_checksheet_files, scb_v, scb_h = fws_util_lib_tkinter.create_scrollable_treeview(frm_files)
        self.trv_checksheet_files.configure(
            columns=("file_name", "folder_name"),
            show="headings",
            height=4,
            selectmode="browse",
        )
        self.trv_checksheet_files.heading("file_name", text="ファイル名", anchor=tk.W)
        self.trv_checksheet_files.heading("folder_name", text="親フォルダ", anchor=tk.W)
        self.trv_checksheet_files.column("file_name", width=200, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.column("folder_name", width=160, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.grid(row=0, column=0, sticky="nsew")
        scb_v.grid(row=0, column=1, sticky="ns")
        scb_h.grid(row=1, column=0, sticky="ew")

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
        if self._is_disabled:
            return
        region: str = self.trv_checksheet_files.identify_region(event.x, event.y)
        if region in ("heading", "separator", "nothing"):
            return
        clicked_iid: str = self.trv_checksheet_files.identify_row(event.y)
        if not clicked_iid:
            return
        file_path: str = self._file_path_by_iid.get(clicked_iid, "")
        if file_path:
            self._on_file_double_click(file_path)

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
        self.trv_checksheet_files.delete(*self.trv_checksheet_files.get_children())
        self._file_path_by_iid.clear()

        for idx, item in enumerate(checksheet_files):
            row_tag: str = "even" if idx % 2 == 0 else "odd"
            iid: str = self.trv_checksheet_files.insert(
                "",
                tk.END,
                values=(item.get("file_name", ""), item.get("folder_name", "")),
                tags=(row_tag,),
            )
            self._file_path_by_iid[iid] = item.get("file_path", "")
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
#endregion
