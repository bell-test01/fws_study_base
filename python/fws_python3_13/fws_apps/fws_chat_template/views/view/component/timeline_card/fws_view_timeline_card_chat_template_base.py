"""
Summary:
    時系列タスクカード本体基底クラスおよびセクション基底クラスモジュール。
Description:
    セクション単位の見出しスキップ・階層インデントコンテンツ・完了ロックチェックを統一管理する
    FwsViewTimelineCardChatTemplateSectionBase、セクション集約型カード本体基底クラス
    FwsViewTimelineCardChatTemplateBase、および未定義タスクテンプレートID用のフォールバッククラス
    FwsViewTimelineCardChatTemplateFallback を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
import copy
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.tkinter.util import fws_util_lib_style

from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_parts,
)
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
            done_memo_template: str - 下端完了チェックON時のメモ転記テンプレート。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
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
        """str - 下端完了チェックON時のメモ転記テンプレート"""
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
            on_change=self._on_done_change,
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
        self.part_header_skip.set_disabled(False)
        self.part_done_check.set_disabled(is_skipped)
        self._set_content_disabled(is_content_disabled)
        fws_util_lib_style.apply_widget_theme(self)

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
            self.part_header_skip.set_disabled(False)
            self.part_done_check.set_disabled(True)
            self._set_content_disabled(True)
            fws_util_lib_style.apply_widget_theme(self)
            return
        self.apply_disabled_states()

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
            _parts に対象キーのパーツが存在する場合は get_data() の文字列化結果を返却し、
            未存在時は空文字列を返却します。
        Args:
            part_key: str - 参照対象パーツキー名。
        Returns:
            str - パーツ現在値文字列。
        """
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase | None = (
            self._parts.get(part_key)
        )
        if part is None:
            return ""
        val: Any = part.get_data()
        return "" if val is None else str(val)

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
            f"未定義のタスクテンプレートです ({self._task_template_id})"
            if self._task_template_id
            else "未定義のタスクテンプレートです"
        )
        self.lbl_fallback = ttk.Label(self, text=msg, anchor=tk.W)
        self.lbl_fallback.pack(fill=tk.X, padx=4, pady=4)
    #endregion
#endregion
