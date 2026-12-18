"""
Summary:
    時系列タスクカード本体基底クラスおよびセクション基底クラスモジュール。
Description:
    セクション単位の見出しスキップ・階層インデントコンテンツ・完了ロックチェックを統一管理する
    FwsViewTimelineCardChatTemplateSectionBase、宣言型コンテンツブロック定義
    （FwsTimelineSectionFormBlockSpec / FwsTimelineSectionTableBlockSpec）と汎用セクションクラス
    FwsViewTimelineCardChatTemplateGenericSection、セクション集約型カード本体基底クラス
    FwsViewTimelineCardChatTemplateBase、および未定義タスクテンプレートID用のフォールバッククラス
    FwsViewTimelineCardChatTemplateFallback を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
import copy
from dataclasses import dataclass
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Sequence

from fws_lib.gui.utils import fws_gui_util_style

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region dataclasses
@dataclass(frozen=True)
class FwsTimelineSectionFormBlockSpec:
    """
    Summary:
        汎用セクション内フォームグリッドブロック定義データクラス。
    Description:
        FwsViewTimelineCardChatTemplateGenericSection に配置する固定フォームグリッド
        （FwsViewComponentChatTemplateFormGrid）のブロックキー・見出し・項目定義タプルを保持します。
    """

    block_key: str
    """str - セクション内でのブロック識別キー"""
    title_text: str
    """str - グリッド見出し文字列"""
    fields: tuple[fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec, ...]
    """tuple[FwsChatTemplateFormFieldSpec, ...] - フォーム行定義タプル"""
    initial_col_widths: tuple[int, ...] = fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS
    """tuple[int, ...] - フォームグリッドの初期列幅（ピクセル）"""
    min_col_widths: tuple[int, ...] = fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS
    """tuple[int, ...] - フォームグリッドの最小列幅（ピクセル）"""
    has_action_col: bool | None = None
    """bool | None - 3列目（操作列）表示有無（None時は fields の action_label 有無で自動判定）"""


@dataclass(frozen=True)
class FwsTimelineSectionTableBlockSpec:
    """
    Summary:
        汎用セクション内テーブルグリッドブロック定義データクラス。
    Description:
        FwsViewTimelineCardChatTemplateGenericSection に配置する動的明細テーブルグリッド
        （FwsViewComponentChatTemplateTableGrid）の保存キー・見出し・列定義・挙動設定を保持します。
    """

    block_key: str
    """str - セクション直下の state_data 保存キー兼ブロック識別キー"""
    title_text: str
    """str - グリッド見出し文字列"""
    columns: tuple[fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec, ...]
    """tuple[FwsChatTemplateTableColumnSpec, ...] - テーブル列定義タプル"""
    allow_empty: bool = False
    """bool - 0件許容フラグ"""
    add_button_text: str = "行追加"
    """str - 追加ボタン文言"""
#endregion


#region classes
class FwsViewTimelineCardChatTemplateSectionBase(
    fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase
):
    """
    Summary:
        時系列タスクカード内セクションブロック共通基底クラス。
    Description:
        FwsTimelinePartBase を継承し、「・タイトル　□スキップする。」を上端、
        左インデント付きコンテンツコンテナ（frm_content）を中段、
        完了報告メモ転記チェックボックス（part_done_check）を左揃えで下端に配置する共通構造を提供します。
        スキップ状態（is_skip）および完了状態（done_part_key）に応じたコンテンツ非活性ロック制御と
        デッドロック防止を一元管理します。
    """

    INDENT_PX: int = 15
    """int - コンテンツ領域の左インデント幅（px）"""

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        section_key: str,
        title: str,
        done_part_key: str,
        done_label: str,
        done_memo_template: str,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        done_prepend_memo_template: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠線スタイル（Border.TFrame, padding=(1, 0)）で基底フレームを初期化し、
            セクション識別情報・完了チェック定義・項目コンテキストおよび内部管理属性を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            section_key: str - state_data 内のセクション識別キー。
            title: str - 上端見出し表示文言。
            done_part_key: str - 下端完了チェックの状態キー名。
            done_label: str - 下端完了チェックの表示文言。
            done_memo_template: str - 下端完了チェックON時のメモ末尾追記テンプレート。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            done_prepend_memo_template: str - 下端完了チェックON時のメモ先頭挿入テンプレート（デフォルト空文字）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            on_change=on_change,
            style="Border.TFrame",
            padding=(1, 0),
            **kwargs,
        )
        self.section_key: str = section_key
        """str - セクション識別キー"""
        self._title: str = title
        """str - 上端見出し表示文言"""
        self._done_part_key: str = done_part_key
        """str - 下端完了チェックの状態キー名"""
        self._done_label: str = done_label
        """str - 下端完了チェックの表示文言"""
        self._done_memo_template: str = done_memo_template
        """str - 下端完了チェックON時のメモ末尾追記テンプレート"""
        self._done_prepend_memo_template: str = done_prepend_memo_template
        """str - 下端完了チェックON時のメモ先頭挿入テンプレート"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束"""
        self._content_parts: list[fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase] = []
        """list[FwsTimelinePartBase] - コンテンツ領域内の非活性連動対象パーツリスト"""
        self.part_header_skip: fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip - 上端見出し＋スキップチェックパーツ"""
        self.frm_content: ttk.Frame
        """ttk.Frame - 中段インデント付きコンテンツ配置フレーム"""
        self.part_done_check: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 下端完了報告メモ転記チェックパーツ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            セクション共通3段構造のUIを構築・配置します。
        Description:
            上端に part_header_skip（"is_skip" 登録）、中段に左インデント付き frm_content を配置して
            _build_content(frm_content) フックを呼び出し、下端に左揃えで part_done_check（done_part_key 登録）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_header_skip = fws_view_timeline_card_chat_template_parts.FwsTimelinePartHeaderSkip(
            self,
            label=self._title,
            on_skip_change=self._on_skip_change,
            on_change=self._notify_change,
        )
        self.part_header_skip.build_ui()
        self.part_header_skip.pack(fill=tk.X, pady=(4, 1))
        self._register_part("is_skip", self.part_header_skip)

        self.frm_content = ttk.Frame(self)
        self.frm_content.pack(fill=tk.X, expand=True, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._build_content(self.frm_content)

        self.part_done_check = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
            self,
            text=self._done_label,
            memo_template=self._done_memo_template,
            part_value_getter=self._get_part_value,
            on_memo_append=self._item_context.on_memo_append,
            on_memo_prepend=self._item_context.on_memo_prepend,
            on_change=self._on_done_change,
            prepend_memo_template=self._done_prepend_memo_template,
        )
        self.part_done_check.build_ui()
        self.part_done_check.pack(anchor=tk.W, padx=(0, 0), pady=(0, 2))
        self._register_part(self._done_part_key, self.part_done_check)

    def set_data(self, data: Any) -> None:
        """
        Summary:
            保存済みセクションデータを各パーツへ復元し、追加状態と非活性状態を同期します。
        Description:
            基底クラスの set_data() で登録パーツへ値を反映した後、サブクラスの _restore_extra_state() で
            追加状態（生成済みフラグや初期行補完等）を復元し、最後に apply_disabled_states() でロック状態を同期します。
        Args:
            data: Any - セクション状態辞書。
        Returns:
            None - 戻り値なし。
        """
        super().set_data(data)
        self._restore_extra_state(data)
        self.apply_disabled_states()

    def apply_disabled_states(self) -> None:
        """
        Summary:
            スキップ状態および完了状態に基づきセクション内の活性/非活性状態を一括同期します。
        Description:
            is_skipped = part_header_skip.get_data()、is_done = part_done_check.get_data() とし、
            part_header_skip はデッドロック防止のため常に活性、part_done_check は is_skipped 時のみ非活性、
            frm_content 配下通常ウィジェットおよび _content_parts は (is_skipped or is_done) に連動して切り替え、
            現在テーマを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_skipped: bool = bool(self.part_header_skip.get_data())
        is_done: bool = bool(self.part_done_check.get_data())
        is_content_disabled: bool = is_skipped or is_done
        # スキップ解除不能なデッドロックを防ぐため、上端のスキップチェックだけは常に活性を維持する
        self.part_header_skip.set_disabled(False)
        self.part_done_check.set_disabled(is_skipped)
        self._set_content_disabled(is_content_disabled)
        fws_gui_util_style.apply_widget_theme(self)
        self.refresh_theme()

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            セクション全体の活性/非活性状態を安全に切り替えます。
        Description:
            part_header_skip の操作不能デッドロックを防止するため、is_disabled=True 時も
            part_header_skip は活性を維持したまま下位要素を非活性化し、is_disabled=False 時は
            apply_disabled_states() によりスキップ・完了状態に沿った正しい活性状態へ復帰させます。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        if is_disabled:
            # 外部一括ロック時もスキップチェックだけは活性を残し、状態復帰経路を確保する
            self.part_header_skip.set_disabled(False)
            self.part_done_check.set_disabled(True)
            self._set_content_disabled(True)
            fws_gui_util_style.apply_widget_theme(self)
            self.refresh_theme()
            return
        # 解除時は自身のスキップ・完了状態を再評価して正しい活性状態に戻す
        self.apply_disabled_states()

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            セクション内の全パーツへテーマ再適用を伝播します。
        Description:
            _parts および _content_parts に登録された全パーツから重複を排除した上で、
            各パーツの refresh_theme(sync_layout=sync_layout) を順次呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        # _parts と _content_parts の双方に登録されているパーツへの二重適用を順序維持で排除する
        for part in dict.fromkeys([*self._parts.values(), *self._content_parts]):
            part.refresh_theme(sync_layout=sync_layout)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン情報変更等に連動するセクション内動的UI部品を最新状態へ更新します。
        Description:
            動的に左ペインデータを再参照するセクションサブクラスでオーバーライドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            中段コンテンツ領域内のUI部品を構築・配置します。
        Description:
            各セクションサブクラスでオーバーライドし、frm_content 配下へウィジェット・パーツを構築します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        pass

    def _restore_extra_state(self, data: Any) -> None:
        """
        Summary:
            登録パーツ以外の追加状態や初期行補完を復元します。
        Description:
            各セクションサブクラスで必要に応じてオーバーライドし、生成済みフラグや初期明細行を復元します。
        Args:
            data: Any - セクション状態データ。
        Returns:
            None - 戻り値なし。
        """
        pass

    def _register_content_part(
        self,
        part_key: str,
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase,
    ) -> None:
        """
        Summary:
            中段コンテンツ内の FwsTimelinePartBase パーツを非活性制御対象およびデータ保存対象へ登録します。
        Description:
            _content_parts リストへ追加して apply_disabled_states() の伝播対象とし、
            part_key が非空の場合は _register_part() によりデータ収集・復元対象（_parts）にも登録します。
        Args:
            part_key: str - セクション状態辞書内のキー名（表示専用パーツは ""）。
            part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase - 登録対象パーツ。
        Returns:
            None - 戻り値なし。
        """
        self._content_parts.append(part)
        if part_key:
            self._register_part(part_key, part)

    def _get_part_value(self, part_key: str) -> str:
        """
        Summary:
            セクション内の指定キーに対応するパーツ現在値を文字列として取得します。
        Description:
            _parts に対象キーのパーツが存在する場合は get_data() の文字列化結果を返却します。
            未存在時でもチケット複合キー（ticket_number / prefecture / building_name）の場合は
            providers.ticket_keys_provider() から対応する値を返却し、それ以外は空文字列を返却します。
        Args:
            part_key: str - 参照対象パーツキー名。
        Returns:
            str - パーツ現在値文字列。
        """
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase | None = (
            self._parts.get(part_key)
        )
        if part is not None:
            val: Any = part.get_data()
            return "" if val is None else str(val)
        # 完了メモテンプレートがセクション外のチケット複合キーを参照する場合は左ペインプロバイダへフォールバックする
        ticket_key_indices: dict[str, int] = {
            "ticket_number": 0,
            "prefecture": 1,
            "building_name": 2,
        }
        if part_key in ticket_key_indices:
            return self._item_context.providers.ticket_keys_provider()[ticket_key_indices[part_key]]
        return ""

    def _set_content_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            中段コンテンツ領域の通常ウィジェットおよび登録済みパーツへ活性/非活性を一括適用します。
        Description:
            frm_content 配下の通常ウィジェット（Button 等）を _set_widget_disabled_recursive で切り替え、
            続いて _content_parts 内の各パーツへ set_disabled() を伝播します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._set_widget_disabled_recursive(self.frm_content, is_disabled)
        for part in self._content_parts:
            part.set_disabled(is_disabled)

    def _on_skip_change(self, _is_skip: bool) -> None:
        """
        Summary:
            上端スキップチェック変更時にセクション内の活性/非活性状態を同期します。
        Description:
            apply_disabled_states() を呼び出して完了チェックおよびコンテンツ領域のロック状態を更新します。
        Args:
            _is_skip: bool - 最新のスキップ状態（全体再評価のため未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.apply_disabled_states()

    def _on_done_change(self) -> None:
        """
        Summary:
            下端完了チェック変更時にセクションロックを同期し親へ変更通知を発火します。
        Description:
            apply_disabled_states() で中段コンテンツのロック状態を切り替えた後、_notify_change() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.apply_disabled_states()
        self._notify_change()
    #endregion


class FwsViewTimelineCardChatTemplateGenericSection(FwsViewTimelineCardChatTemplateSectionBase):
    """
    Summary:
        宣言型ブロック定義からフォーム・テーブルグリッド群を構築・管理する汎用セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、FwsTimelineSectionFormBlockSpec および
        FwsTimelineSectionTableBlockSpec のシーケンスから FwsTimelinePartGrid 経由で各グリッドを構築し、
        フラットフォーム値のマージ保存・復元・プレースホルダー参照・連動コールバック通知を一元管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        section_key: str,
        title: str,
        done_part_key: str,
        done_label: str,
        done_memo_template: str,
        blocks: Sequence[FwsTimelineSectionFormBlockSpec | FwsTimelineSectionTableBlockSpec],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        on_block_change: Callable[[str], None] | None = None,
        on_field_change: Callable[[str, str], None] | None = None,
        on_refresh_dynamic: Callable[[], None] | None = None,
        done_prepend_memo_template: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            セクション基本定義で基底クラスを初期化し、宣言的ブロック定義シーケンス・
            ブロック/フィールド変更連動コールバック・動的UI更新コールバックおよびフォーム/テーブルグリッド管理辞書を初期化します。
        Args:
            master: tk.Widget - 親ウィジェット。
            section_key: str - state_data 内のセクション識別キー。
            title: str - 上端見出し表示文言。
            done_part_key: str - 下端完了チェックの状態キー名。
            done_label: str - 下端完了チェックの表示文言。
            done_memo_template: str - 下端完了チェックON時のメモ末尾追記テンプレート。
            blocks: Sequence[FwsTimelineSectionFormBlockSpec | FwsTimelineSectionTableBlockSpec] - コンテンツブロック定義シーケンス。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            on_block_change: Callable[[str], None] | None - ブロック入力変更時の連動コールバック（省略時は None）。
            on_field_change: Callable[[str, str], None] | None - フォーム項目入力変更時の連動コールバック (block_key, field_key)（省略時は None）。
            on_refresh_dynamic: Callable[[], None] | None - 動的UI再構築コールバック（省略時は None）。
            done_prepend_memo_template: str - 下端完了チェックON時のメモ先頭挿入テンプレート（デフォルト空文字）。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key=section_key,
            title=title,
            done_part_key=done_part_key,
            done_label=done_label,
            done_memo_template=done_memo_template,
            item_context=item_context,
            on_change=on_change,
            done_prepend_memo_template=done_prepend_memo_template,
            **kwargs,
        )
        self._blocks: tuple[
            FwsTimelineSectionFormBlockSpec | FwsTimelineSectionTableBlockSpec,
            ...,
        ] = tuple(blocks)
        """tuple[FwsTimelineSectionFormBlockSpec | FwsTimelineSectionTableBlockSpec, ...] - ブロック定義タプル"""
        self._on_block_change: Callable[[str], None] | None = on_block_change
        """Callable[[str], None] | None - ブロック変更時連動コールバック"""
        self._on_field_change: Callable[[str, str], None] | None = on_field_change
        """Callable[[str, str], None] | None - フォーム項目変更時連動コールバック"""
        self._on_refresh_dynamic: Callable[[], None] | None = on_refresh_dynamic
        """Callable[[], None] | None - 動的UI再構築コールバック"""
        self._form_grids: dict[
            str,
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid,
        ] = {}
        """dict[str, FwsViewComponentChatTemplateFormGrid] - ブロックキー別フォームグリッド辞書"""
        self._table_grids: dict[
            str,
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateTableGrid,
        ] = {}
        """dict[str, FwsViewComponentChatTemplateTableGrid] - ブロックキー別テーブルグリッド辞書"""
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            セクション全体の状態データ辞書をフラットフォーム値込みで取得します。
        Description:
            基底クラスの get_data() で is_skip・done_part_key・各テーブルグリッドデータを収集し、
            全フォームグリッドの get_form_data() をセクション直下のキーとしてマージ返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - セクション状態辞書。
        """
        data: dict[str, Any] = super().get_data()
        for form_grid in self._form_grids.values():
            data.update(form_grid.get_form_data())
        return data

    def get_table_data(self, block_key: str) -> list[dict[str, Any]]:
        """
        Summary:
            指定ブロックキーに対応するテーブルグリッドの現在行データリストを取得します。
        Description:
            _table_grids[block_key] の get_data() 結果を返却します。
        Args:
            block_key: str - テーブルブロック識別キー。
        Returns:
            list[dict[str, Any]] - テーブル明細行データ辞書リスト。
        """
        return self._table_grids[block_key].get_data()

    def set_field_value(self, field_key: str, value: Any) -> None:
        """
        Summary:
            指定フォームキーを持つグリッドへ値を上書き設定しテーマ配色を再適用します。
        Description:
            該当フィールドを保持するフォームグリッドへ値を設定した上で
            fws_gui_util_style.apply_widget_theme(form_grid) を実行します（変更通知は発火しません）。
        Args:
            field_key: str - フォーム項目キー名。
            value: Any - 設定する値。
        Returns:
            None - 戻り値なし。
        """
        for form_grid in self._form_grids.values():
            if form_grid.has_field(field_key):
                form_grid.set_field_value(field_key, value)
                fws_gui_util_style.apply_widget_theme(form_grid)
                return
        raise KeyError(field_key)

    def get_custom_container(self, key: str) -> ttk.Frame:
        """
        Summary:
            指定フィールドキーに対応する custom 行のコンテナフレームを取得します。
        Description:
            保持する全フォームグリッドを検索し、該当キーを持つグリッドから custom コンテナフレームを返却します。
            該当キーが存在しない場合は KeyError を送出します。
        Args:
            key: str - 取得対象の custom フィールドキー名。
        Returns:
            ttk.Frame - custom 行の配置用コンテナフレーム。
        """
        for form_grid in self._form_grids.values():
            if form_grid.has_field(key):
                return form_grid.get_custom_container(key)
        raise KeyError(key)

    def sync_form_grid_geometry(self, block_key: str) -> None:
        """
        Summary:
            指定ブロックキーに対応するフォームグリッドのジオメトリを同期します。
        Description:
            _form_grids[block_key].sync_geometry() を呼び出します。
        Args:
            block_key: str - フォームブロック識別キー。
        Returns:
            None - 戻り値なし。
        """
        self._form_grids[block_key].sync_geometry()

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン情報変更等に連動するセクション内動的UI部品を最新状態へ更新します。
        Description:
            on_refresh_dynamic コールバックが設定されている場合に呼び出し、
            再構築されたUI要素の非活性状態とテーマを同期するため apply_disabled_states() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._on_refresh_dynamic is not None:
            self._on_refresh_dynamic()
            self.apply_disabled_states()
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            ブロック定義に従い各フォーム・テーブルグリッドを構築・配置します。
        Description:
            FwsTimelinePartGrid アダプタを介して各ブロックを生成・配置し、
            フォームブロックは非活性連動・テーマ追従のみ、テーブルブロックは加えて保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self._form_grids.clear()
        self._table_grids.clear()
        for spec in self._blocks:
            if isinstance(spec, FwsTimelineSectionFormBlockSpec):
                part_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
                    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
                ] = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
                    frm_content,
                    grid_factory=partial(
                        fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid,
                        fields=spec.fields,
                        title_text=spec.title_text,
                        initial_col_widths=spec.initial_col_widths,
                        min_col_widths=spec.min_col_widths,
                        has_action_col=spec.has_action_col,
                        on_field_change=partial(self._handle_field_change, spec.block_key),
                    ),
                    on_change=self._notify_change,
                    on_bind_select=self._item_context.on_bind_select,
                )
                part_form.build_ui()
                part_form.pack(fill=tk.X, expand=True, pady=(0, 4))
                # FormGrid の値は get_data() でセクション直下へフラット展開するため、保存キー空文字で非活性連動のみ登録する
                self._register_content_part("", part_form)
                self._form_grids[spec.block_key] = part_form.grid
            elif isinstance(spec, FwsTimelineSectionTableBlockSpec):
                part_table: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
                    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateTableGrid
                ] = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
                    frm_content,
                    grid_factory=partial(
                        fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateTableGrid,
                        columns=spec.columns,
                        title_text=spec.title_text,
                        add_button_text=spec.add_button_text,
                        allow_empty=spec.allow_empty,
                    ),
                    on_change=partial(self._handle_block_change, spec.block_key),
                    on_bind_select=self._item_context.on_bind_select,
                )
                part_table.build_ui()
                part_table.pack(fill=tk.X, expand=True, pady=(0, 4))
                self._register_content_part(spec.block_key, part_table)
                self._table_grids[spec.block_key] = part_table.grid
            else:
                raise TypeError(f"Unsupported block spec: {type(spec).__name__}")

    def _restore_extra_state(self, data: Any) -> None:
        """
        Summary:
            保存済みセクションデータから各フォームグリッドの入力値を復元します。
        Description:
            data が dict の場合、保持する全フォームグリッドへ set_form_data(data) を適用します。
        Args:
            data: Any - セクション状態データ。
        Returns:
            None - 戻り値なし。
        """
        if not isinstance(data, dict):
            return
        for form_grid in self._form_grids.values():
            form_grid.set_form_data(data)

    def _get_part_value(self, part_key: str) -> str:
        """
        Summary:
            メモ転記テンプレート内のプレースホルダーキーに対応する現在値を取得します。
        Description:
            各フォームグリッドから該当キーを検索し、一致すれば現在値を返却します。
            未該当時は基底クラスの _get_part_value() へ委譲します。
        Args:
            part_key: str - 参照対象パーツキー名。
        Returns:
            str - パーツ現在値文字列。
        """
        for form_grid in self._form_grids.values():
            if form_grid.has_field(part_key):
                val: Any = form_grid.get_field_value(part_key)
                return "" if val is None else str(val)
        return super()._get_part_value(part_key)

    def _handle_block_change(self, block_key: str) -> None:
        """
        Summary:
            ブロック入力・行操作変更時に連動更新を実行した上でセクション変更を1回通知します。
        Description:
            on_block_change が設定されていれば先に呼び出して連動フィールドを更新し、
            その後 _notify_change() を1回だけ発火して二重通知を防ぎます。
        Args:
            block_key: str - 変更が発生したブロック識別キー。
        Returns:
            None - 戻り値なし。
        """
        if self._on_block_change is not None:
            self._on_block_change(block_key)
        self._notify_change()

    def _handle_field_change(self, block_key: str, field_key: str) -> None:
        """
        Summary:
            フォーム項目変更時にフィールド別およびブロック単位の連動更新を実行します。
        Description:
            on_field_change が設定されていれば (block_key, field_key) を通知し、
            続けて on_block_change が設定されていれば block_key を通知します。
            この直後に FormGrid.notify_change() 経由で _notify_change() が1回だけ発火するため、
            ここでは二重通知を防ぐ目的で _notify_change() を呼び出しません。
        Args:
            block_key: str - 変更が発生したフォームブロック識別キー。
            field_key: str - 変更が発生したフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if self._on_field_change is not None:
            self._on_field_change(block_key, field_key)
        if self._on_block_change is not None:
            self._on_block_change(block_key)
        # この直後に FormGrid.notify_change() 経由で _notify_change() が1回発火するためここでは呼ばない
    #endregion


class FwsViewTimelineCardChatTemplateBase(ttk.Frame):
    """
    Summary:
        時系列タスクカード本体共通基底クラス。
    Description:
        ttk.Frame を継承し、FwsViewTimelineCardChatTemplateSectionBase サブクラスの集約管理、
        セクション別状態データの収集・復元（get_state_data）、動的部品の一斉更新（refresh_dynamic_parts）、
        および部分更新通知（_handle_section_change）を提供します。
    """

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
            基底 ttk.Frame を初期化し、カード全体状態辞書・項目コンテキストおよびセクション管理辞書を初期化します。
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
        # 外部の辞書参照と隔離し、編集中の中間状態が呼び出し元の元データを直接書き換えないようにする
        self._state_data: dict[str, Any] = copy.deepcopy(state_data)
        """dict[str, Any] - カード全体の状態データ辞書"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束"""
        self._sections: dict[str, FwsViewTimelineCardChatTemplateSectionBase] = {}
        """dict[str, FwsViewTimelineCardChatTemplateSectionBase] - セクションキー別セクションインスタンス辞書"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            カード本体のUIを構築・配置します。
        Description:
            各カードサブクラスでオーバーライドし、セクション群の構築・追加を行います。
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
            登録済み全セクションの最新値を収集して _state_data を同期した上でディープコピーを返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - カード全体の状態データ辞書。
        """
        for sec_key, section in self._sections.items():
            self._state_data[sec_key] = section.get_data()
        return copy.deepcopy(self._state_data)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン情報等に連動する全セクション内の動的UI部品を最新状態へ更新します。
        Description:
            登録されている全セクションの refresh_dynamic_parts() を順次呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for section in self._sections.values():
            section.refresh_dynamic_parts()

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            カード内全セクションへテーマ再適用を伝播します。
        Description:
            登録されている全セクションの refresh_theme(sync_layout=sync_layout) を順次呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        for section in self._sections.values():
            section.refresh_theme(sync_layout=sync_layout)
    #endregion

    #region Private Methods
    def _add_section(
        self,
        section: FwsViewTimelineCardChatTemplateSectionBase,
    ) -> FwsViewTimelineCardChatTemplateSectionBase:
        """
        Summary:
            セクションをカードへ構築・配置・登録し、保存済み状態を復元します。
        Description:
            section.build_ui() の実行と pady=(0, 6) での配置を行い、_sections へ登録した上で
            保存済み状態辞書から該当セクションのデータを set_data() で復元します。
        Args:
            section: FwsViewTimelineCardChatTemplateSectionBase - 追加対象のセクションインスタンス。
        Returns:
            FwsViewTimelineCardChatTemplateSectionBase - 登録済みのセクションインスタンス。
        """
        section.build_ui()
        section.pack(fill=tk.X, expand=True, pady=(0, 6))
        self._sections[section.section_key] = section
        section.set_data(self._state_data.get(section.section_key, {}))
        return section

    def _handle_section_change(self, section_key: str) -> None:
        """
        Summary:
            セクション変更時に状態辞書を更新し親コールバックへ通知します。
        Description:
            対象セクションの最新データを取得して _state_data[section_key] を更新し、
            _item_context.on_state_change へカード全体の状態辞書のコピーを通知します。
        Args:
            section_key: str - 変更されたセクションの識別キー。
        Returns:
            None - 戻り値なし。
        """
        self._state_data[section_key] = self._sections[section_key].get_data()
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
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_C0000_FALLBACK_TITLE_WITH_ID
            ).format(task_template_id=self._task_template_id)
            if self._task_template_id
            else fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_C0000_FALLBACK_TITLE
            )
        )
        self.lbl_fallback = ttk.Label(self, text=msg, anchor=tk.W)
        self.lbl_fallback.pack(fill=tk.X, padx=4, pady=4)
    #endregion
#endregion
