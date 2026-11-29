"""
Summary:
    時系列タスクカード本体基底クラスおよび共通セクションビルダーモジュール。
Description:
    全時系列カードクラス（T0006〜T0012）が継承する FwsViewTimelineCardChatTemplateBase、
    および未定義タスクテンプレートID用のフォールバッククラス FwsViewTimelineCardChatTemplateFallback を定義します。
    セクション単位の状態読み書き・部分更新・スキップ階層連動・インデント配置・共用「次のアクション指示」セクション構築を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import copy
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable
import unicodedata

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region classes
class FwsViewTimelineCardChatTemplateBase(ttk.Frame):
    """
    Summary:
        時系列タスクカード本体共通基底クラス。
    Description:
        ttk.Frame を継承し、state_data のセクション単位管理・部分更新通知（on_state_change）、
        スキップ見出し（header_skip 入れ子対応）連動非活性制御、インデント配置、
        および各カードで共用する「次のアクション指示」セクション構築ヘルパーを提供します。
    """

    INDENT_PX: int = 15
    """int - 1段階あたりの追加インデント幅（px）"""

    PART_PACK_OPTIONS: dict[str, dict[str, Any]] = {
        "header_skip": {"fill": tk.X, "pady": (4, 1)},
        "label": {"fill": tk.X, "padx": (15, 0), "pady": (2, 1)},
        "hyperlink": {"fill": tk.X, "expand": True, "padx": (15, 0), "pady": (0, 2)},
        "checkbox": {"anchor": tk.W, "padx": (15, 0), "pady": (0, 2)},
        "readonly_entry": {"fill": tk.X, "expand": True, "padx": (30, 0), "pady": (0, 2)},
        "entry": {"fill": tk.X, "expand": True, "padx": (30, 0), "pady": (0, 2)},
        "combo": {"fill": tk.X, "expand": True, "padx": (30, 0), "pady": (0, 2)},
        "text": {"fill": tk.X, "expand": True, "padx": (30, 0), "pady": (0, 4)},
        "checksheet_panel": {"fill": tk.X, "padx": (30, 0), "pady": (0, 4)},
        "block_list": {"fill": tk.X, "padx": (15, 0), "pady": (2, 4)},
    }
    """dict[str, dict[str, Any]] - パーツ種別ごとの pack 配置オプション定義"""

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        state_data: dict[str, Any],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、カード全体状態辞書・項目コンテキスト・セクション管理辞書を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            state_data: dict[str, Any] - カード全体の保存済み状態データ辞書。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)
        self._state_data: dict[str, Any] = copy.deepcopy(state_data)
        """dict[str, Any] - カード全体の状態データ辞書"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束"""
        self._section_frames: dict[str, ttk.Frame] = {}
        """dict[str, ttk.Frame] - セクションキー別コンテナフレーム辞書"""
        self._section_parts: dict[
            str, dict[str, fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase]
        ] = {}
        """dict[str, dict[str, FwsTimelinePartBase]] - セクションキー別登録パーツ辞書"""
        self._section_skip_stacks: dict[
            str, list[tuple[int, fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip]]
        ] = {}
        """dict[str, list[tuple[int, FwsTimelinePartHeaderSkip]]] - セクション別スキップ階層スタック"""
        self._section_skip_ancestors: dict[
            str,
            list[
                tuple[
                    fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase,
                    list[fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip],
                ]
            ],
        ] = {}
        """dict[str, list[tuple[FwsTimelinePartBase, list[FwsTimelinePartHeaderSkip]]]] - セクション別パーツ祖先スキップ対応表"""
        self._section_label_widths: dict[str, int] = {}
        """dict[str, int] - セクション別エントリー見出し統一幅辞書"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            カード本体のUIを構築・配置します。
        Description:
            各カードサブクラスでオーバーライドし、セクションおよびパーツの構築を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass

    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            カード全体の現在状態データ辞書のコピーを取得します。
        Description:
            各セクションに登録されている全パーツの最新値を収集して _state_data を同期した上で、
            ディープコピーを返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - カード全体の状態データ辞書。
        """
        for sec_key in self._section_parts:
            self._state_data[sec_key] = self._collect_section_data(sec_key)
        return copy.deepcopy(self._state_data)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン情報等に連動する動的UI部品を最新状態へ更新します。
        Description:
            動的に左ペインデータを再参照するカードサブクラスでオーバーライドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass
    #endregion

    #region Private Methods
    def _create_section(self, section_key: str, entry_labels: list[str] | None = None) -> ttk.Frame:
        """
        Summary:
            カード内の論理セクションコンテナおよび管理構造を初期化します。
        Description:
            指定された section_key 用の ttk.Frame を配置し、登録パーツ辞書・スキップ階層スタック・
            見出し統一ラベル幅（任意）を初期化します。
        Args:
            section_key: str - state_data 内のセクション識別キー。
            entry_labels: list[str] | None - 見出し幅を統一するエントリーのラベル一覧（任意）。
        Returns:
            ttk.Frame - 生成されたセクションコンテナフレーム。
        """
        frm_section: ttk.Frame = ttk.Frame(self)
        frm_section.pack(fill=tk.X, expand=True)
        self._section_frames[section_key] = frm_section
        self._section_parts[section_key] = {}
        self._section_skip_stacks[section_key] = []
        self._section_skip_ancestors[section_key] = []
        self._section_label_widths[section_key] = (
            self._calc_entry_label_width(entry_labels) if entry_labels else 0
        )
        return frm_section

    def _add_header_skip(
        self,
        section_key: str,
        part_key: str,
        label: str,
        level: int = 0,
        indent: int = 0,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip:
        """
        Summary:
            セクションへ見出し＋スキップチェックパーツを追加します。
        Description:
            level に応じたスキップ階層スタック管理を行いながら FwsTimelinePartHeaderSkip を生成・配置します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            label: str - 見出し表示文言。
            level: int - 入れ子スキップ階層レベル（デフォルト: 0）。
            indent: int - 追加インデント段数（デフォルト: 0）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip - 生成されたパーツ。
        """
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip(
                self._section_frames[section_key],
                label=label,
                on_skip_change=partial(self._on_skip_change, section_key),
                on_change=partial(self._handle_section_change, section_key),
            )
        )
        part.build_ui()
        self._register_and_place_part(
            section_key=section_key,
            part_type="header_skip",
            part_key=part_key,
            part=part,
            level=level,
            indent=indent,
        )
        return part

    def _add_label(
        self,
        section_key: str,
        label: str,
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel:
        """
        Summary:
            セクションへ固定見出しラベルパーツを追加します。
        Description:
            FwsTimelinePartLabel を生成・配置し、祖先スキップ連動対象へ登録します。
        Args:
            section_key: str - セクション識別キー。
            label: str - 表示文言。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
                parent_frame,
                label=label,
            )
        )
        part.build_ui()
        self._register_and_place_part(
            section_key=section_key,
            part_type="label",
            part_key="",
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_hyperlink(
        self,
        section_key: str,
        label: str,
        fixed_key_or_path: str,
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartHyperlink:
        """
        Summary:
            セクションへ見出し付きハイパーリンクパーツを追加します。
        Description:
            fixed_key_or_path を get_fixed_value でパス解決し、FwsTimelinePartHyperlink を生成・配置します。
        Args:
            section_key: str - セクション識別キー。
            label: str - 左側見出し表示文言。
            fixed_key_or_path: str - 固定値キーまたはリンクパス文字列。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartHyperlink - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        link_path: str = fws_const_chat_template.get_fixed_value(fixed_key_or_path)
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartHyperlink = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartHyperlink(
                parent_frame,
                label=label,
                link_path=link_path,
                on_file_open=self._item_context.providers.on_file_double_click,
            )
        )
        part.build_ui()
        self._register_and_place_part(
            section_key=section_key,
            part_type="hyperlink",
            part_key="",
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_entry_part(
        self,
        section_key: str,
        part_key: str,
        is_readonly: bool,
        label: str = "",
        default_value: str = "",
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry:
        """
        Summary:
            読み取り専用・通常入力共通の1行エントリーパーツ生成・配置ヘルパーです。
        Description:
            is_readonly に応じた FwsTimelinePartEntry を生成・初期値設定・登録配置します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            is_readonly: bool - 読み取り専用として扱う場合は True。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            default_value: str - 初期表示文字列（デフォルト: ""）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry(
                parent_frame,
                on_change=partial(self._handle_section_change, section_key),
                is_readonly=is_readonly,
                label=label,
                label_width=self._section_label_widths.get(section_key, 0),
            )
        )
        part.build_ui()
        if default_value:
            part.set_data(default_value)
        self._register_and_place_part(
            section_key=section_key,
            part_type="readonly_entry" if is_readonly else "entry",
            part_key=part_key,
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_readonly_entry(
        self,
        section_key: str,
        part_key: str,
        label: str = "",
        default_value: str = "",
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry:
        """
        Summary:
            セクションへ読み取り専用1行エントリーパーツを追加します。
        Description:
            _add_entry_part(is_readonly=True) へ委譲して生成・配置します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            default_value: str - 初期表示文字列（デフォルト: ""）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry - 生成されたパーツ。
        """
        return self._add_entry_part(
            section_key=section_key,
            part_key=part_key,
            is_readonly=True,
            label=label,
            default_value=default_value,
            indent=indent,
            container=container,
        )

    def _add_entry(
        self,
        section_key: str,
        part_key: str,
        label: str = "",
        default_value: str = "",
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry:
        """
        Summary:
            セクションへ1行入力エントリーパーツを追加します。
        Description:
            _add_entry_part(is_readonly=False) へ委譲して生成・配置します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            default_value: str - 初期表示文字列（デフォルト: ""）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry - 生成されたパーツ。
        """
        return self._add_entry_part(
            section_key=section_key,
            part_key=part_key,
            is_readonly=False,
            label=label,
            default_value=default_value,
            indent=indent,
            container=container,
        )

    def _add_combo(
        self,
        section_key: str,
        part_key: str,
        postcommand: Callable[[], None],
        on_select: Callable[[Any], None],
        label: str = "",
        default_value: str = "",
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo:
        """
        Summary:
            セクションへ見出し付きコンボボックス入力パーツを追加します。
        Description:
            FwsTimelinePartCombo を生成・配置し、統一見出し幅・postcommand・選択コールバック設定および
            初期値設定とセクション登録を行います。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            postcommand: Callable[[], None] - ドロップダウン展開前コールバック。
            on_select: Callable[[Any], None] - 選択確定時コールバック。
            label: str - 左側見出し表示文言（デフォルト: ""）。
            default_value: str - 初期表示文字列（デフォルト: ""）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo(
                parent_frame,
                on_change=partial(self._handle_section_change, section_key),
                postcommand=postcommand,
                on_select=on_select,
                label=label,
                label_width=self._section_label_widths.get(section_key, 0),
            )
        )
        part.build_ui()
        if default_value:
            part.set_data(default_value)
        self._register_and_place_part(
            section_key=section_key,
            part_type="combo",
            part_key=part_key,
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_text(
        self,
        section_key: str,
        part_key: str,
        label: str = "",
        default_value: str = "",
        height: int = 3,
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartText:
        """
        Summary:
            セクションへリサイズグリップ付き複数行テキストパーツを追加します。
        Description:
            FwsTimelinePartText を生成・配置し、初期値設定とセクション登録を行います。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            label: str - 上部見出し表示文言（デフォルト: ""）。
            default_value: str - 初期テキスト文字列（デフォルト: ""）。
            height: int - 初期表示行数（デフォルト: 3）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
                parent_frame,
                on_change=partial(self._handle_section_change, section_key),
                height=height,
                label=label,
            )
        )
        part.build_ui()
        if default_value:
            part.set_data(default_value)
        self._register_and_place_part(
            section_key=section_key,
            part_type="text",
            part_key=part_key,
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_checkbox(
        self,
        section_key: str,
        part_key: str,
        label: str,
        memo_template: str = "",
        indent: int = 0,
        container: ttk.Frame | None = None,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase:
        """
        Summary:
            セクションへチェックボックスパーツ（メモ転記連携あり/なし）を追加します。
        Description:
            memo_template が非空の場合は FwsTimelinePartMemoCheck を生成し、
            空文字の場合は FwsTimelinePartCheck を生成・配置してセクション登録します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名。
            label: str - チェックボックス表示文言。
            memo_template: str - チェックON時のメモ転記テンプレート（デフォルト: ""）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            container: ttk.Frame | None - 配置先親コンテナフレーム（省略時はセクションフレーム）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 生成されたパーツ。
        """
        parent_frame: ttk.Frame = container if container is not None else self._section_frames[section_key]
        on_change_cb: Callable[[], None] = partial(self._handle_section_change, section_key)
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase
        if memo_template:
            part = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
                parent_frame,
                text=label,
                memo_template=memo_template,
                part_value_getter=partial(self._get_section_part_value, section_key),
                on_memo_append=self._item_context.on_memo_append,
                on_change=on_change_cb,
            )
        else:
            part = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
                parent_frame,
                text=label,
                on_change=on_change_cb,
            )
        part.build_ui()
        self._register_and_place_part(
            section_key=section_key,
            part_type="checkbox",
            part_key=part_key,
            part=part,
            indent=indent,
            is_sub_container=container is not None,
        )
        return part

    def _add_custom_part(
        self,
        section_key: str,
        part_type: str,
        part_key: str,
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase,
        indent: int = 0,
        is_sub_container: bool = False,
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase:
        """
        Summary:
            セクションへ任意の専用パーツ（checksheet_panel, block_list 等）を追加します。
        Description:
            生成済み専用パーツ（checksheet_panel, block_list 等）の build_ui() を呼び出し、
            pack 配置およびセクション登録を行います。
        Args:
            section_key: str - セクション識別キー。
            part_type: str - 配置オプション参照用のパーツ種別名。
            part_key: str - セクション状態辞書内のキー名（表示専用パーツは ""）。
            part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 追加する専用パーツインスタンス。
            indent: int - 追加インデント段数（デフォルト: 0）。
            is_sub_container: bool - サブコンテナ内配置時は True（二重インデント抑止、デフォルト: False）。
        Returns:
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 追加した専用パーツインスタンス。
        """
        part.build_ui()
        self._register_and_place_part(
            section_key=section_key,
            part_type=part_type,
            part_key=part_key,
            part=part,
            indent=indent,
            is_sub_container=is_sub_container,
        )
        return part

    def _finalize_section(self, section_key: str) -> None:
        """
        Summary:
            セクションの保存済み状態復元およびスキップ非活性状態の初期同期を行います。
        Description:
            _state_data[section_key] に保存済みデータが存在する場合は各登録パーツへ復元適用し、
            最後に祖先 header_skip 状態に基づく活性/非活性状態を一括適用します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        section_state: Any = self._state_data.get(section_key)
        if isinstance(section_state, dict):
            for key, part in self._section_parts[section_key].items():
                if key in section_state:
                    part.set_data(section_state[key])
        self._apply_section_skip_states(section_key)

    def _build_next_action_section(self, is_input_mode: bool = False) -> None:
        """
        Summary:
            複数カードで共用する「次のアクション指示」セクションを構築・配置します。
        Description:
            is_input_mode が False の場合は UI_NEXT_ACTION（T0006, T0007 用）を構築し、
            True の場合は UI_NEXT_ACTION_INPUT（T0009〜T0012 用）を構築して状態復元まで実行します。
        Args:
            is_input_mode: bool - UI_NEXT_ACTION_INPUT 形式を使用する場合は True（デフォルト: False）。
        Returns:
            None - 戻り値なし。
        """
        sec_key: str = "next_action"
        self._create_section(sec_key)
        self._add_header_skip(sec_key, "is_skip", "次のアクション指示")
        if is_input_mode:
            self._add_label(sec_key, "・次のアクションを指定する")
            self._add_text(
                sec_key,
                "next_action_text",
                label="【表示確認】",
                default_value="",
                height=3,
            )
            self._add_checkbox(
                sec_key,
                "is_checked",
                "次のアクションの転記完了",
                memo_template="{next_action_text}",
            )
        else:
            self._add_text(
                sec_key,
                "note_text",
                label="",
                default_value="■次のアクション\n・",
                height=3,
            )
            self._add_checkbox(
                sec_key,
                "is_checked",
                "故障票に次のアクションを転記した。",
                memo_template="{note_text}",
            )
        self._finalize_section(sec_key)

    def _register_part_with_ancestors(
        self,
        section_key: str,
        part_key: str,
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase,
        level: int = 0,
        indent: int = 0,
    ) -> int:
        """
        Summary:
            パーツをセクション管理辞書および祖先スキップ対応表へ登録し、インデント段数を算出します。
        Description:
            独自サブコンテナ内に配置されるパーツも含め、header_skip 階層の算出・登録を行います。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - セクション状態辞書内のキー名（表示専用パーツは ""）。
            part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 登録対象パーツ。
            level: int - header_skip 階層レベル（デフォルト: 0）。
            indent: int - 追加インデント段数（デフォルト: 0）。
        Returns:
            int - 算出したインデント段数。
        """
        skip_stack: list[
            tuple[int, fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip]
        ] = self._section_skip_stacks[section_key]
        if isinstance(part, fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip):
            while skip_stack and skip_stack[-1][0] >= level:
                skip_stack.pop()
            ancestors: list[fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip] = [
                item[1] for item in skip_stack
            ]
            indent_steps: int = level + indent
            skip_stack.append((level, part))
        else:
            ancestors = [item[1] for item in skip_stack]
            skip_offset: int = max(0, len(ancestors) - 1)
            indent_steps = skip_offset + indent

        if part_key:
            self._section_parts[section_key][part_key] = part
        self._section_skip_ancestors[section_key].append((part, ancestors))
        return indent_steps

    def _register_and_place_part(
        self,
        section_key: str,
        part_type: str,
        part_key: str,
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase,
        level: int = 0,
        indent: int = 0,
        is_sub_container: bool = False,
    ) -> None:
        """
        Summary:
            パーツの階層インデント計算・pack配置・キー登録・祖先スキップ紐付けを行います。
        Description:
            _register_part_with_ancestors で祖先スキップ紐付けとインデント段数を解決した上で pack 配置します。
            is_sub_container が True の場合は親コンテナ側で基本インデント制御済みとみなし、二重インデントを防ぎます。
        Args:
            section_key: str - セクション識別キー。
            part_type: str - パーツ種別名。
            part_key: str - セクション状態辞書内のキー名（表示専用パーツは ""）。
            part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 配置対象パーツ。
            level: int - header_skip 階層レベル（デフォルト: 0）。
            indent: int - 追加インデント段数（デフォルト: 0）。
            is_sub_container: bool - サブコンテナ内配置時は True（デフォルト: False）。
        Returns:
            None - 戻り値なし。
        """
        indent_steps: int = self._register_part_with_ancestors(
            section_key=section_key,
            part_key=part_key,
            part=part,
            level=level,
            indent=indent,
        )
        pack_kwargs: dict[str, Any] = dict(self.PART_PACK_OPTIONS.get(part_type, {"fill": tk.X}))
        if is_sub_container:
            raw_padx: Any = pack_kwargs.get("padx", (0, 0))
            right_px: int = raw_padx[1] if isinstance(raw_padx, tuple) else 0
            pack_kwargs["padx"] = (indent * self.INDENT_PX, right_px)
        elif indent_steps > 0:
            raw_padx = pack_kwargs.get("padx", (0, 0))
            left_px, right_px = raw_padx if isinstance(raw_padx, tuple) else (int(raw_padx), 0)
            pack_kwargs["padx"] = (left_px + indent_steps * self.INDENT_PX, right_px)
        part.pack(**pack_kwargs)

    def _calc_display_width(self, text: str) -> int:
        """
        Summary:
            文字列の表示幅（全角2・半角1換算）を算出します。
        Description:
            unicodedata.east_asian_width を用いて東アジア全角幅文字を2、その他を1として合計表示幅を計算します。
        Args:
            text: str - 計測対象文字列。
        Returns:
            int - 換算表示幅。
        """
        return sum(2 if unicodedata.east_asian_width(ch) in ("F", "W", "A") else 1 for ch in text)

    def _calc_entry_label_width(self, labels: list[str]) -> int:
        """
        Summary:
            見出し付きエントリー間の統一ラベル幅を算出します。
        Description:
            非空ラベルの表示幅の最大値 + 1（該当なし時は 0）を返却します。
        Args:
            labels: list[str] - ラベル文字列のリスト。
        Returns:
            int - 統一ラベル幅（文字幅単位）。
        """
        widths: list[int] = [self._calc_display_width(label) for label in labels if label]
        return max(widths) + 1 if widths else 0

    def _get_section_part_value(self, section_key: str, part_key: str) -> str:
        """
        Summary:
            指定セクション内の指定キーに対応するパーツ現在値を文字列として取得します。
        Description:
            対象パーツが存在する場合は get_data() の文字列化結果を返却し、未存在時は空文字列を返却します。
        Args:
            section_key: str - セクション識別キー。
            part_key: str - パーツキー名。
        Returns:
            str - パーツ現在値文字列。
        """
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase | None = (
            self._section_parts[section_key].get(part_key)
        )
        if part is None:
            return ""
        val: Any = part.get_data()
        return "" if val is None else str(val)

    def _apply_section_skip_states(self, section_key: str) -> None:
        """
        Summary:
            セクション内の全パーツへ祖先 header_skip 状態に基づく活性/非活性を一括適用します。
        Description:
            各パーツの祖先 header_skip のいずれかが True の場合は非活性（True）、
            すべて False の場合は活性（False）として set_disabled を呼び出します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        for part, ancestors in self._section_skip_ancestors[section_key]:
            is_disabled: bool = any(anc.get_data() for anc in ancestors)
            part.set_disabled(is_disabled)

    def _collect_section_data(self, section_key: str) -> dict[str, Any]:
        """
        Summary:
            指定セクションの全登録パーツから現在状態辞書を収集します。
        Description:
            _section_parts[section_key] に登録された全パーツの get_data() を辞書化して返却します。
            追加フラグをセクション状態へ含める場合はサブクラスでオーバーライドします。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            dict[str, Any] - 収集したセクション状態データ辞書。
        """
        return {
            key: part.get_data()
            for key, part in self._section_parts[section_key].items()
        }

    def _on_skip_change(self, section_key: str, _is_skip: bool) -> None:
        """
        Summary:
            スキップチェック状態変更時に配下パーツの非活性状態を同期します。
        Description:
            対象セクションの _apply_section_skip_states を呼び出します。
        Args:
            section_key: str - セクション識別キー。
            _is_skip: bool - 最新のスキップ状態（階層再評価のため未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._apply_section_skip_states(section_key)

    def _handle_section_change(self, section_key: str) -> None:
        """
        Summary:
            セクション配下パーツ変更時にセクション状態を更新しカード全体の状態辞書を通知します。
        Description:
            対象セクション内の現在値を収集して _state_data[section_key] を更新し、
            _item_context.on_state_change へカード全体の状態辞書のコピーを通知します。
        Args:
            section_key: str - 変更されたセクションの識別キー。
        Returns:
            None - 戻り値なし。
        """
        self._state_data[section_key] = self._collect_section_data(section_key)
        self._item_context.on_state_change(copy.deepcopy(self._state_data))
    #endregion


class FwsViewTimelineCardChatTemplateFallback(FwsViewTimelineCardChatTemplateBase):
    """
    Summary:
        未定義タスクテンプレートID用のフォールバックカード本体クラス。
    Description:
        TIMELINE_CARD_REGISTRY に未登録の task_template_id が指定された場合に、
        クラッシュや無表示を防ぎ案内メッセージを表示します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        state_data: dict[str, Any],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        task_template_id: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底クラスを初期化し、対象タスクテンプレートIDを保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            state_data: dict[str, Any] - カード全体の状態データ辞書。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            task_template_id: str - 未定義のタスクテンプレートID。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, state_data=state_data, item_context=item_context, **kwargs)
        self._task_template_id: str = task_template_id
        """str - 未定義のタスクテンプレートID"""
        self.lbl_fallback: ttk.Label
        """ttk.Label - フォールバック案内ラベル"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            未定義テンプレート案内ラベルを構築・配置します。
        Description:
            対象 task_template_id が未定義であることを示すラベルを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        msg: str = (
            f"未定義のタスクテンプレートです ({self._task_template_id})"
            if self._task_template_id
            else "未定義のタスクテンプレートです"
        )
        self.lbl_fallback = ttk.Label(self, text=msg, anchor=tk.W)
        self.lbl_fallback.pack(fill=tk.X, padx=4, pady=4)
    #endregion
#endregion
