"""
Summary:
    現地対応_v2（T0013）タスクカード本体モジュール。
Description:
    T0013「現地対応_v2」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateOnsiteV2）および
    各セクションクラス（入局連絡・事前打ち合わせ・事前準備・作業開始・作業完了・作業工程ブロック）を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.47.0.0
"""
#region imports
from __future__ import annotations

from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.common import fws_process_util
from fws_lib.tkinter.util import fws_util_lib_style
from fws_lib.tkinter.views.view.component import fws_view_component_lib_hyperlink

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region classes
class FwsViewTimelineCardChatTemplateOnsiteV2(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応_v2（T0013）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承し、入局連絡（onsite_entry）、
        事前打ち合わせ（onsite_pre_meeting）、事前準備（onsite_prep）、
        作業開始（onsite_work）、作業完了（onsite_complete）の5セクションを構築・集約管理します。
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
            基底クラスを初期化し、各セクションインスタンス参照属性を宣言します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            state_data: dict[str, Any] - カード全体の状態データ辞書。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, state_data=state_data, item_context=item_context, **kwargs)
        self.sec_entry: FwsTimelineOnsiteV2EntrySection
        """FwsTimelineOnsiteV2EntrySection - 入局連絡セクション"""
        self.sec_pre_meeting: FwsTimelineOnsiteV2PreMeetingSection
        """FwsTimelineOnsiteV2PreMeetingSection - 事前打ち合わせセクション"""
        self.sec_prep: FwsTimelineOnsiteV2PrepSection
        """FwsTimelineOnsiteV2PrepSection - 事前準備セクション"""
        self.sec_work: FwsTimelineOnsiteV2WorkSection
        """FwsTimelineOnsiteV2WorkSection - 作業開始セクション"""
        self.sec_complete: FwsTimelineOnsiteV2CompleteSection
        """FwsTimelineOnsiteV2CompleteSection - 作業完了セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            現地対応_v2カードのUIを構築・配置します。
        Description:
            入局連絡セクション（onsite_entry）、事前打ち合わせセクション（onsite_pre_meeting）、
            事前準備セクション（onsite_prep）、作業開始セクション（onsite_work）、
            および作業完了セクション（onsite_complete）をこの順で構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sec_entry = FwsTimelineOnsiteV2EntrySection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_entry"),
        )
        self._add_section(self.sec_entry)

        self.sec_pre_meeting = FwsTimelineOnsiteV2PreMeetingSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_pre_meeting"),
        )
        self._add_section(self.sec_pre_meeting)

        self.sec_prep = FwsTimelineOnsiteV2PrepSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_prep"),
        )
        self._add_section(self.sec_prep)

        self.sec_work = FwsTimelineOnsiteV2WorkSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_work"),
        )
        self._add_section(self.sec_work)

        self.sec_complete = FwsTimelineOnsiteV2CompleteSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_complete"),
        )
        self._add_section(self.sec_complete)
    #endregion


class FwsTimelineOnsiteV2EntrySection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応_v2（T0013）入局連絡セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、宿舎前到着・入局チェック、
        「報告内容生成:入局連絡」ボタン、報告内容複数行テキスト、および下端の入局連絡報告完了チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            入局連絡セクションの共通定義で基底クラスを初期化し、固有ウィジェット参照属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="onsite_entry",
            title="入局連絡",
            done_part_key="is_entry_report_done",
            done_label="入局連絡報告を完了した。",
            done_memo_template="[時刻] 入局完了",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.chk_arrived_lodging: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 宿舎前到着チェックボックス"""
        self.chk_entered_building: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 入局チェックボックス"""
        self._frm_entry_report_bar: ttk.Frame
        """ttk.Frame - 入局連絡報告内容生成ボタン配置バーフレーム"""
        self._btn_entry_report_generate: ttk.Button
        """ttk.Button - 入局連絡報告内容生成ボタン"""
        self.part_entry_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 入局連絡報告内容テキストパーツ"""
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            入局連絡セクションの中段コンテンツ領域を構築・配置します。
        Description:
            宿舎前到着・入局のチェックボックス、「報告内容生成:入局連絡」ボタン、および
            入局連絡報告テキストパーツを生成・配置し、非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.chk_arrived_lodging = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="宿舎前到着した？",
            on_change=self._notify_change,
        )
        self.chk_arrived_lodging.build_ui()
        self.chk_arrived_lodging.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("arrived_lodging", self.chk_arrived_lodging)

        self.chk_entered_building = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="入局した？",
            on_change=self._notify_change,
        )
        self.chk_entered_building.build_ui()
        self.chk_entered_building.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("entered_building", self.chk_entered_building)

        self._frm_entry_report_bar = ttk.Frame(frm_content)
        self._frm_entry_report_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._btn_entry_report_generate = ttk.Button(
            self._frm_entry_report_bar,
            text="報告内容生成:入局連絡",
            command=self._on_entry_report_generate_click,
        )
        self._btn_entry_report_generate.pack(side=tk.LEFT)

        self.part_entry_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=4,
        )
        self.part_entry_report_text.build_ui()
        self.part_entry_report_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("entry_report_text", self.part_entry_report_text)

    def _on_entry_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:入局連絡ボタン押下時に入局連絡報告テキストを上書き生成・保存します。
        Description:
            _build_entry_report_text() で組み立てた文面を part_entry_report_text へ設定し、
            テーマを再適用した上で _notify_change() により即時保存を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_entry_report_text()
        self.part_entry_report_text.set_data(report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _build_entry_report_text(self) -> str:
        """
        Summary:
            宿舎前到着・入局チェック状態と左ペインビル名から入局連絡報告テキストを組み立てます。
        Description:
            chk_arrived_lodging・chk_entered_building のチェック状態と building_name_provider() の取得結果から
            3パターンの入局連絡定型文を生成し、両方未チェック時は空文字列を返却します。
        Args:
            なし
        Returns:
            str - 整形済み入局連絡報告テキスト。
        """
        arrived_lodging: bool = bool(self.chk_arrived_lodging.get_data())
        entered_building: bool = bool(self.chk_entered_building.get_data())
        building_name: str = self._item_context.providers.building_name_provider().strip()

        if arrived_lodging and entered_building:
            return f"【宿舎前到着/入局完了】\n{building_name}に入局しました。"
        if arrived_lodging:
            return f"【宿舎前到着】\n{building_name}の宿舎前に到着しました。"
        if entered_building:
            return f"【入局完了】\n{building_name}に入局しました。"
        return ""
    #endregion


class FwsTimelineOnsiteV2PreMeetingSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応_v2（T0013）事前打ち合わせセクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、入局者変更有無、当日工程確認、
        マーキング／マスキング完了の各チェック項目、行動注意事項確認（URL・N/O・共有完了チェック）、
        機種注意事項（対象機種別画像一覧・確認完了チェック）、および下端の事前打ち合わせ完了チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            事前打ち合わせセクションの共通定義で基底クラスを初期化し、固有チェックボックス・
            行動注意事項確認・機種注意事項確認の各UIパーツ参照属性および保持リストを宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="onsite_pre_meeting",
            title="事前打ち合わせ",
            done_part_key="is_pre_meeting_done",
            done_label="事前打ち合わせを完了した。",
            done_memo_template="",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self._is_content_disabled: bool = False
        """bool - 中段コンテンツの非活性状態フラグ"""
        self._device_note_photos: list[tk.PhotoImage] = []
        """list[tk.PhotoImage] - GC防止用の機種注意事項画像オブジェクト保持リスト"""
        self.chk_no_entrant_change: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 入局者変更無し確認チェックボックス"""
        self.chk_confirmed_schedule: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 当日工程確認チェックボックス"""
        self.chk_marking_masking_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - マーキング／マスキング完了確認チェックボックス"""
        self.lbl_behavior_notice: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 行動注意事項確認見出しラベルパーツ"""
        self.lnk_behavior_notice: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 行動注意事項URLハイパーリンク"""
        self.part_behavior_notice_n: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 行動注意事項 N: 入力テキストパーツ"""
        self.part_behavior_notice_o: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 行動注意事項 O: 入力テキストパーツ"""
        self.chk_behavior_notice_shared: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 行動注意事項共有完了チェックボックス"""
        self.lbl_device_notes: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 機種注意事項見出しラベルパーツ"""
        self._frm_device_notes_area: ttk.Frame
        """ttk.Frame - 機種別注意事項画像表示コンテナフレーム"""
        self.chk_device_notes_confirmed: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 機種注意事項確認完了チェックボックス"""
    #endregion

    #region Public Methods
    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン機器情報変更時に機種注意事項画像一覧表示を最新化します。
        Description:
            _rebuild_device_notes() で左ペイン最新機種に基づく注意事項画像を再構築し、
            apply_disabled_states() でロック状態および現在テーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._rebuild_device_notes()
        self.apply_disabled_states()
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            事前打ち合わせセクションの中段コンテンツ領域を構築・配置します。
        Description:
            入局者変更有無・当日工程確認・マーキング／マスキング完了のチェックボックス、
            行動注意事項確認（URLハイパーリンク・N/O複数行テキスト・共有完了チェック）、および
            機種注意事項（機種別画像表示領域・確認完了チェック）を順に生成・配置し、
            非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.chk_no_entrant_change = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="入局者の変更は無し？",
            on_change=self._notify_change,
        )
        self.chk_no_entrant_change.build_ui()
        self.chk_no_entrant_change.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("no_entrant_change", self.chk_no_entrant_change)

        self.chk_confirmed_schedule = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="今日の工程の確認をした？",
            on_change=self._notify_change,
        )
        self.chk_confirmed_schedule.build_ui()
        self.chk_confirmed_schedule.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("confirmed_schedule", self.chk_confirmed_schedule)

        self.chk_marking_masking_done = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="マーキング/マスキングは完了している？",
            on_change=self._notify_change,
        )
        self.chk_marking_masking_done.build_ui()
        self.chk_marking_masking_done.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("marking_masking_done", self.chk_marking_masking_done)

        self.lbl_behavior_notice = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・行動注意事項確認",
        )
        self.lbl_behavior_notice.build_ui()
        self.lbl_behavior_notice.pack(fill=tk.X, pady=(4, 1))
        self._register_content_part("", self.lbl_behavior_notice)

        self.lnk_behavior_notice = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            frm_content,
            url=fws_const_chat_template.ONSITE_BEHAVIOR_NOTICE_URL,
            width=1,
        )
        self.lnk_behavior_notice.set_callbacks(self._on_behavior_notice_link_click)
        self.lnk_behavior_notice.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )

        self.part_behavior_notice_n = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=3,
            label="N:",
        )
        self.part_behavior_notice_n.build_ui()
        self.part_behavior_notice_n.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("behavior_notice_n", self.part_behavior_notice_n)

        self.part_behavior_notice_o = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=3,
            label="O:",
        )
        self.part_behavior_notice_o.build_ui()
        self.part_behavior_notice_o.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("behavior_notice_o", self.part_behavior_notice_o)

        self.chk_behavior_notice_shared = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="行動注意事項の共有を完了した。",
            on_change=self._notify_change,
        )
        self.chk_behavior_notice_shared.build_ui()
        self.chk_behavior_notice_shared.pack(anchor=tk.W, pady=(0, 4))
        self._register_content_part("behavior_notice_shared", self.chk_behavior_notice_shared)

        self.lbl_device_notes = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・機種注意事項",
        )
        self.lbl_device_notes.build_ui()
        self.lbl_device_notes.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_device_notes)

        self._frm_device_notes_area = ttk.Frame(frm_content)
        self._frm_device_notes_area.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._rebuild_device_notes()

        self.chk_device_notes_confirmed = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="機種注意事項の確認を完了した。",
            on_change=self._notify_change,
        )
        self.chk_device_notes_confirmed.build_ui()
        self.chk_device_notes_confirmed.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("device_notes_confirmed", self.chk_device_notes_confirmed)

    def _set_content_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            中段コンテンツ領域の非活性状態を記録した上で配下パーツ・ウィジェットへ適用します。
        Description:
            _is_content_disabled を更新して行動注意事項ハイパーリンクのクリック抑止判定に反映し、
            基底クラスの _set_content_disabled() を呼び出します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_content_disabled = bool(is_disabled)
        super()._set_content_disabled(is_disabled)

    def _on_behavior_notice_link_click(self, target_url: str) -> None:
        """
        Summary:
            行動注意事項URLハイパーリンククリック時にブラウザでURLを開きます。
        Description:
            中段コンテンツが非活性中またはURLが空文字の場合は処理をスキップし、
            活性時のみ fws_process_util.open_url() で既定ブラウザを起動します。
        Args:
            target_url: str - クリックされた遷移先URL文字列。
        Returns:
            None - 戻り値なし。
        """
        if self._is_content_disabled or not target_url:
            return
        fws_process_util.open_url(target_url)

    def _get_unique_device_models(self) -> list[str]:
        """
        Summary:
            左ペイン機器一覧から重複を除いた非空機種名リストを出現順で取得します。
        Description:
            device_provider() の返却リストを走査し、model_name の前後空白を除去して
            非空文字列のみを出現順で重複除去して返却します。
        Args:
            なし
        Returns:
            list[str] - 重複除去済みの機種名リスト。
        """
        models: list[str] = []
        seen: set[str] = set()
        for device in self._item_context.providers.device_provider():
            if not isinstance(device, dict):
                continue
            model_name: str = str(device.get("model_name", "")).strip()
            if model_name and model_name not in seen:
                seen.add(model_name)
                models.append(model_name)
        return models

    def _rebuild_device_notes(self) -> None:
        """
        Summary:
            左ペイン機種一覧に対応する機種注意事項画像表示領域を再構築します。
        Description:
            既存画像キャッシュ・子ウィジェットを破棄し、対象機種が0件の場合は「注意事項無し」を表示します。
            1件以上の場合は機種ごとに見出しラベルとインデント付きフレームを生成し、
            device_note_images_provider で取得した画像を tk.PhotoImage で読み込んで
            拡張子無しファイル名ラベルと画像ラベルを縦並びで配置（0件または読込不可時は「注意事項無し」表示）し、
            末尾で on_bind_select によりカード選択イベントを再帰バインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._device_note_photos.clear()
        for child in self._frm_device_notes_area.winfo_children():
            child.destroy()

        models: list[str] = self._get_unique_device_models()
        if not models:
            lbl_empty: ttk.Label = ttk.Label(
                self._frm_device_notes_area,
                text="注意事項無し",
                anchor=tk.W,
            )
            lbl_empty.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
            self._item_context.on_bind_select(self._frm_device_notes_area)
            return

        for model_name in models:
            lbl_model: ttk.Label = ttk.Label(
                self._frm_device_notes_area,
                text=f"[{model_name}]",
                anchor=tk.W,
            )
            lbl_model.pack(fill=tk.X, anchor=tk.W, pady=(2, 1))

            frm_model_notes: ttk.Frame = ttk.Frame(self._frm_device_notes_area)
            frm_model_notes.pack(
                fill=tk.X,
                expand=True,
                padx=(self.INDENT_PX, 0),
                pady=(0, 4),
            )

            image_items: list[dict[str, str]] = (
                self._item_context.providers.device_note_images_provider(model_name)
            )
            loaded_items: list[tuple[str, tk.PhotoImage]] = []
            for item in image_items:
                image_path: str = item.get("path", "")
                note_name: str = item.get("name", "")
                if not image_path:
                    continue
                try:
                    photo: tk.PhotoImage = tk.PhotoImage(file=image_path)
                except (tk.TclError, OSError):
                    continue
                loaded_items.append((note_name, photo))

            if not loaded_items:
                lbl_none: ttk.Label = ttk.Label(
                    frm_model_notes,
                    text="注意事項無し",
                    anchor=tk.W,
                )
                lbl_none.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
                continue

            for note_name, photo in loaded_items:
                self._device_note_photos.append(photo)
                lbl_img_name: ttk.Label = ttk.Label(
                    frm_model_notes,
                    text=note_name,
                    anchor=tk.W,
                )
                lbl_img_name.pack(fill=tk.X, anchor=tk.W, pady=(2, 1))
                lbl_img: ttk.Label = ttk.Label(
                    frm_model_notes,
                    image=photo,
                    anchor=tk.W,
                )
                lbl_img.pack(anchor=tk.W, pady=(0, 4))

        self._item_context.on_bind_select(self._frm_device_notes_area)
    #endregion


class FwsTimelineOnsiteV2PrepSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応_v2（T0013）事前準備セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、事前LED確認要否チェック、現行機確認内容生成ボタン、
        常時表示の現行機・予備機確認ブロック群および対象機器情報報告生成エリア、
        チェック連動で即座に表示される事前LED確認エリア（LED確認箇所生成ボタン、編集・D&D対応の
        LED対象機器ブロック群、LED情報報告生成）、および下端の事前準備報告完了チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            事前準備セクションの共通定義で基底クラスを初期化し、固有ウィジェット属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="onsite_prep",
            title="事前準備",
            done_part_key="is_prep_report_done",
            done_label="事前準備報告を完了した",
            done_memo_template="[時刻] 事前準備完了",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.chk_need_led: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 事前LED確認要否チェックボックス"""
        self._frm_prep_generate_bar: ttk.Frame
        """ttk.Frame - 現行機確認内容生成ボタン配置バーフレーム"""
        self._btn_prep_generate: ttk.Button
        """ttk.Button - 現行機確認内容生成ボタン"""
        self.lbl_current_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 現行機確認見出しラベルパーツ"""
        self.part_prep_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList - 現行機確認明細ブロックリスト"""
        self.lbl_spare_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 予備機確認見出しラベルパーツ"""
        self.part_prep_spares: fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList - 予備機確認明細ブロックリスト"""
        self._frm_prep_report_bar: ttk.Frame
        """ttk.Frame - 対象機器情報の報告内容生成ボタン配置バーフレーム"""
        self._btn_prep_report_generate: ttk.Button
        """ttk.Button - 対象機器情報の報告内容生成ボタン"""
        self._frm_prep_report: ttk.Frame
        """ttk.Frame - 対象機器情報の報告内容テキスト表示エリアコンテナフレーム"""
        self.part_prep_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 事前準備報告内容テキストパーツ"""
        self._frm_prep_led_area: ttk.Frame
        """ttk.Frame - 事前LED確認エリアコンテナフレーム"""
        self.lbl_led_check: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - LED確認見出しラベルパーツ"""
        self._frm_led_generate_bar: ttk.Frame
        """ttk.Frame - LED確認箇所生成ボタン配置バーフレーム"""
        self._btn_led_generate: ttk.Button
        """ttk.Button - LED確認箇所生成ボタン"""
        self.part_led_check_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList - LED確認箇所ブロックリスト"""
        self._frm_led_report_bar: ttk.Frame
        """ttk.Frame - LED情報報告内容生成ボタン配置バーフレーム"""
        self._btn_led_report_generate: ttk.Button
        """ttk.Button - LED情報報告内容生成ボタン"""
        self._frm_led_report: ttk.Frame
        """ttk.Frame - LED情報報告内容テキスト表示エリアコンテナフレーム"""
        self.part_led_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - LED情報報告内容テキストパーツ"""
    #endregion

    #region Public Methods
    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン機器情報変更時にホスト名候補・背番号候補・チェックシート表示を最新化します。
        Description:
            part_prep_devices / part_prep_spares / part_led_check_devices の候補一覧および
            チェックシート表示を同期し、現在テーマを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_prep_devices.refresh_candidates()
        self.part_prep_spares.refresh_candidates()
        self.part_led_check_devices.refresh_candidates()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            事前準備セクションの中段コンテンツ領域を構築・配置します。
        Description:
            frm_content 直下へ事前LED確認要否チェック、「・現行機確認」見出し配下へインデント付きで
            現行機確認内容生成ボタンと現行機確認リスト、続いて常時表示される予備機確認リスト・
            対象機器情報報告生成ボタン・テキスト、および chk_need_led に連動して一括表示される
            事前LED確認エリア（LED確認箇所生成ボタン、LED対象機器ブロックリスト、
            LED情報報告生成ボタン・テキスト）を構築・登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.chk_need_led = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            frm_content,
            text="事前LED確認が必要？",
            on_change=self._on_need_led_change,
        )
        self.chk_need_led.build_ui()
        self.chk_need_led.pack(anchor=tk.W, pady=(0, 2))
        self._register_content_part("need_led", self.chk_need_led)

        self.lbl_current_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・現行機確認",
        )
        self.lbl_current_devices.build_ui()
        self.lbl_current_devices.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_current_devices)

        self._frm_prep_generate_bar = ttk.Frame(frm_content)
        self._frm_prep_generate_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._btn_prep_generate = ttk.Button(
            self._frm_prep_generate_bar,
            text="現行機確認内容生成",
            command=self._on_prep_generate_click,
        )
        self._btn_prep_generate.pack(side=tk.LEFT)

        self.part_prep_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList(
            frm_content,
            device_provider=self._item_context.providers.device_provider,
            on_change=self._notify_change,
            on_bind_select=self._item_context.on_bind_select,
        )
        self.part_prep_devices.build_ui()
        self.part_prep_devices.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 4))
        self._register_content_part("prep_devices", self.part_prep_devices)

        self.lbl_spare_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・予備機確認",
        )
        self.lbl_spare_devices.build_ui()
        self.lbl_spare_devices.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_spare_devices)

        self.part_prep_spares = fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList(
            frm_content,
            onsite_spare_provider=self._item_context.providers.onsite_spare_provider,
            on_change=self._notify_change,
            on_bind_select=self._item_context.on_bind_select,
        )
        self.part_prep_spares.build_ui()
        self.part_prep_spares.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 4))
        self._register_content_part("prep_spares", self.part_prep_spares)

        self._frm_prep_report_bar = ttk.Frame(frm_content)
        self._frm_prep_report_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._btn_prep_report_generate = ttk.Button(
            self._frm_prep_report_bar,
            text="報告内容生成:対象機器情報",
            command=self._on_prep_report_generate_click,
        )
        self._btn_prep_report_generate.pack(side=tk.LEFT)

        self._frm_prep_report = ttk.Frame(frm_content)
        self._frm_prep_report.pack(fill=tk.X, padx=0, pady=(2, 4))
        self.part_prep_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self._frm_prep_report,
            on_change=self._notify_change,
            height=12,
        )
        self.part_prep_report_text.build_ui()
        self.part_prep_report_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("prep_report_text", self.part_prep_report_text)

        self._frm_prep_led_area = ttk.Frame(frm_content)
        self.lbl_led_check = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self._frm_prep_led_area,
            label="・LED確認",
        )
        self.lbl_led_check.build_ui()
        self.lbl_led_check.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_led_check)

        self._frm_led_generate_bar = ttk.Frame(self._frm_prep_led_area)
        self._frm_led_generate_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._btn_led_generate = ttk.Button(
            self._frm_led_generate_bar,
            text="LED確認箇所生成",
            command=self._on_led_generate_click,
        )
        self._btn_led_generate.pack(side=tk.LEFT)

        self.part_led_check_devices = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList(
                self._frm_prep_led_area,
                device_provider=self._item_context.providers.device_provider,
                on_change=self._notify_change,
                on_bind_select=self._item_context.on_bind_select,
                on_folder_click=self._item_context.providers.on_folder_click,
                on_file_double_click=self._item_context.providers.on_file_double_click,
                checksheet_path_resolver=self._item_context.providers.checksheet_path_resolver,
            )
        )
        self.part_led_check_devices.build_ui()
        self.part_led_check_devices.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 4))
        self._register_content_part("led_check_devices", self.part_led_check_devices)

        self._frm_led_report_bar = ttk.Frame(self._frm_prep_led_area)
        self._frm_led_report_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(4, 2))
        self._btn_led_report_generate = ttk.Button(
            self._frm_led_report_bar,
            text="報告内容生成:LED情報",
            command=self._on_led_report_generate_click,
        )
        self._btn_led_report_generate.pack(side=tk.LEFT)

        self._frm_led_report = ttk.Frame(self._frm_prep_led_area)
        self._frm_led_report.pack(fill=tk.X, padx=0, pady=(2, 4))
        self.part_led_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self._frm_led_report,
            on_change=self._notify_change,
            height=10,
        )
        self.part_led_report_text.build_ui()
        self.part_led_report_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("led_report_text", self.part_led_report_text)

    def _restore_extra_state(self, data: Any) -> None:
        """
        Summary:
            事前準備セクションのLED確認エリア表示状態を復元データに合わせて同期します。
        Description:
            chk_need_led のチェック状態に応じて事前LED確認エリアの表示・非表示を同期します。
        Args:
            data: Any - セクション状態辞書（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._sync_prep_led_visibility()

    def _on_need_led_change(self) -> None:
        """
        Summary:
            事前LED確認要否チェック変更時にLED確認エリア表示を即座に同期し変更通知を発火します。
        Description:
            chk_need_led のチェック状態に応じて事前LED確認エリア全体の表示・非表示を即座に切り替え、
            テーマを再適用した上で _notify_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        want_visible: bool = bool(self.chk_need_led.get_data())
        is_visible: bool = self._frm_prep_led_area.winfo_manager() != ""
        if want_visible != is_visible:
            self._sync_prep_led_visibility()
            fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _sync_prep_led_visibility(self) -> None:
        """
        Summary:
            事前LED確認要否チェック状態に応じてLED確認エリアの表示を同期します。
        Description:
            chk_need_led が True の場合は対象機器情報報告テキスト直下に _frm_prep_led_area を配置表示し、
            False の場合は pack_forget() で非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.chk_need_led.get_data():
            self._frm_prep_led_area.pack(
                after=self._frm_prep_report,
                fill=tk.X,
                padx=0,
                pady=(2, 4),
            )
        else:
            self._frm_prep_led_area.pack_forget()

    def _on_prep_generate_click(self) -> None:
        """
        Summary:
            事前準備の現行機確認内容生成ボタン押下時の現行機・予備機確認明細ブロック生成・保存処理を行います。
        Description:
            device_provider および onsite_spare_provider から最新データを取得して常時表示中の現行機・予備機確認リストへ
            明細ブロックを再構築し、テーマ適用および即時保存通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        devices: list[dict[str, Any]] = self._item_context.providers.device_provider()
        prep_devices: list[dict[str, Any]] = [
            {
                "hostname": str(device.get("hostname", "")).strip(),
                "model_name": str(device.get("model_name", "")).strip(),
                "rack_name": str(device.get("rack_name", "")).strip(),
                "serial_number": str(device.get("serial_number", "")).strip(),
                "planned_parts": (
                    fws_view_timeline_card_chat_template_parts.filter_valid_planned_parts(
                        device.get("planned_parts"),
                    )
                ),
            }
            for device in devices
            if isinstance(device, dict)
        ]

        spares: list[dict[str, str]] = self._item_context.providers.onsite_spare_provider()
        prep_spares: list[dict[str, str]] = (
            fws_view_timeline_card_chat_template_parts.filter_valid_prep_spares(spares)
        )

        self.part_prep_devices.set_data(prep_devices)
        self.part_prep_spares.set_data(prep_spares)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _on_prep_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:対象機器情報ボタン押下時に現行機・予備機確認結果テキストを上書き生成・保存します。
        Description:
            _build_prep_report_text() で組み立てた文面を part_prep_report_text へ設定し、
            テーマ適用・即時保存通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_prep_report_text()
        self.part_prep_report_text.set_data(report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _on_led_generate_click(self) -> None:
        """
        Summary:
            LED確認箇所生成ボタン押下時に現行機確認ブロック群の順番・内容からLED確認箇所ブロックを生成・保存します。
        Description:
            part_prep_devices.get_data() から現行機①、現行機②、… の順にホスト名と機種名を取得し、
            機種名から解決したチェックシートパスを添えて part_led_check_devices.set_data() で置き換え補完し、
            テーマ適用および即時保存通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        prep_devices: list[dict[str, Any]] = self.part_prep_devices.get_data()
        led_blocks: list[dict[str, Any]] = []
        for device in prep_devices:
            hostname: str = str(device.get("hostname", "")).strip()
            model_name: str = str(device.get("model_name", "")).strip()
            led_blocks.append(
                {
                    "hostname": hostname,
                    "model_name": model_name,
                    "checksheet_path": self._item_context.providers.checksheet_path_resolver(
                        model_name
                    ),
                }
            )
        self.part_led_check_devices.set_data(led_blocks)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _on_led_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:LED情報ボタン押下時にLED確認結果テキストを上書き生成・保存します。
        Description:
            _build_led_report_text() で組み立てた文面を part_led_report_text へ設定し、
            テーマ適用および即時保存通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_led_report_text()
        self.part_led_report_text.set_data(report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _format_numbered_values(self, items: list[tuple[str, str]]) -> str:
        """
        Summary:
            (番号記号, 値) ペア列を全角スペースインデント付きの1行へ整形します。
        Description:
            各ペアを "{mark}{value}" 形式で半角スペース連結し、先頭に全角スペースを付与して返却します。
        Args:
            items: list[tuple[str, str]] - (丸数字等, 値文字列) のタプルリスト。
        Returns:
            str - 整形済み行文字列（空の場合は空文字）。
        """
        if not items:
            return ""
        return "　" + " ".join(f"{mark}{val}" for mark, val in items)

    def _build_prep_report_text(self) -> str:
        """
        Summary:
            現行機・予備機確認ブロックの現在値から事前準備報告テキストを組み立てます。
        Description:
            事前LED確認要否チェックに応じた冒頭文と、現行機（ラック・ホスト名・筐体シリアル・
            パーツ別シリアル）および予備機（背番号・シリアル）を丸数字付きで整形して返却します。
        Args:
            なし
        Returns:
            str - 整形済み事前準備報告テキスト。
        """
        need_led: bool = bool(self.chk_need_led.get_data())
        intro_line: str = (
            "事前準備を報告します。引き続きLEDの確認を実施します。"
            if need_led
            else "事前準備を報告します。"
        )
        prep_devices: list[dict[str, Any]] = self.part_prep_devices.get_data()
        prep_spares: list[dict[str, str]] = (
            fws_view_timeline_card_chat_template_parts.filter_valid_prep_spares(
                self.part_prep_spares.get_data(),
            )
        )

        racks: list[tuple[str, str]] = []
        hostnames: list[tuple[str, str]] = []
        serials: list[tuple[str, str]] = []
        parts_by_name: dict[str, list[tuple[str, str]]] = {}

        for idx, device in enumerate(prep_devices):
            mark: str = fws_view_timeline_card_chat_template_parts.format_circled_index(idx)
            racks.append((mark, str(device.get("rack_name", "")).strip()))
            hostnames.append((mark, str(device.get("hostname", "")).strip()))
            serials.append((mark, str(device.get("serial_number", "")).strip()))
            for part in fws_view_timeline_card_chat_template_parts.filter_valid_planned_parts(
                device.get("planned_parts"),
            ):
                part_name: str = part["part_name"] or "パーツ"
                part_serial: str = part["serial_number"]
                parts_by_name.setdefault(part_name, []).append((mark, part_serial))

        spare_rms: list[tuple[str, str]] = []
        spare_serials: list[tuple[str, str]] = []
        for idx, spare in enumerate(prep_spares):
            mark = fws_view_timeline_card_chat_template_parts.format_circled_index(idx)
            spare_rms.append((mark, spare["rm_number"]))
            spare_serials.append((mark, spare["serial_number"]))

        lines: list[str] = [
            intro_line,
            "・現行機確認結果",
            "ラック:",
        ]
        if racks:
            lines.append(self._format_numbered_values(racks))
        lines.append("ホスト名:")
        if hostnames:
            lines.append(self._format_numbered_values(hostnames))
        lines.append("筐体シリアル:")
        if serials:
            lines.append(self._format_numbered_values(serials))
        if parts_by_name:
            lines.append("パーツシリアル:")
            for part_name, entries in parts_by_name.items():
                entries_str: str = " ".join(f"{mark}{val}" for mark, val in entries)
                lines.append(f"　{part_name} {entries_str}")

        if prep_spares:
            lines.extend([
                "・予備機確認結果",
                "背番号:",
                self._format_numbered_values(spare_rms),
                "シリアル",
                self._format_numbered_values(spare_serials),
            ])

        return "\n".join(lines)

    def _build_led_report_text(self) -> str:
        """
        Summary:
            LED確認箇所ブロック群の現在値からLED情報報告テキストを組み立てます。
        Description:
            part_led_check_devices の各機器についてホスト名とLED明細行（開始No〜終了No・名称・状態）を
            抽出し、番号が空の行を除外して整形済みテキストを返却します。
        Args:
            なし
        Returns:
            str - 整形済みLED情報報告テキスト。
        """
        led_devices: list[dict[str, Any]] = self.part_led_check_devices.get_data()
        lines: list[str] = []

        for idx, device in enumerate(led_devices):
            hostname: str = str(device.get("hostname", "")).strip()
            mark: str = fws_view_timeline_card_chat_template_parts.format_circled_index(idx)
            lines.append("ホスト:")
            lines.append(f"　{mark}{hostname}")
            lines.append("LED状態")

            raw_rows: Any = device.get("led_rows", [])
            if not isinstance(raw_rows, list):
                continue
            for row in raw_rows:
                if not isinstance(row, dict):
                    continue
                start_no: str = str(row.get("start_no", "")).strip()
                end_no: str = str(row.get("end_no", "")).strip()
                if not start_no and not end_no:
                    continue
                if start_no and end_no:
                    no_part: str = f"{start_no}~{end_no}"
                else:
                    no_part = start_no or end_no
                led_name: str = str(row.get("led_name", "")).strip()
                led_status: str = str(row.get("led_status", "")).strip()
                lines.append(f"　{no_part} {led_name}  {led_status}".rstrip())

        return "\n".join(lines)
    #endregion


class FwsTimelineOnsiteV2WorkSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応_v2（T0013）作業開始セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、行追加・削除・D&D並び替え対応の
        作業工程ブロックリスト（part_work_blocks）、および下端の全行程作業完了報告チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            作業開始セクションの共通定義で基底クラスを初期化し、固有ウィジェット参照属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="onsite_work",
            title="作業開始",
            done_part_key="is_all_work_done",
            done_label="全行程の作業完了を報告した。",
            done_memo_template="[時刻] 全行程完了",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.part_work_blocks: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList - 作業開始工程ブロックリストパーツ"""
    #endregion

    #region Public Methods
    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン予備品情報変更時に各作業ブロックの交換パーツ背番号候補一覧を最新化します。
        Description:
            part_work_blocks 配下の各 FwsTimelineOnsiteV2WorkBlock に対して refresh_candidates() を
            呼び出し、現在テーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in self.part_work_blocks.blocks:
            if isinstance(block, FwsTimelineOnsiteV2WorkBlock):
                block.refresh_candidates()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            作業開始セクションの中段コンテンツ領域を構築・配置します。
        Description:
            作業工程ブロック配列パーツ（part_work_blocks）を frm_content 配下へ配置し、
            非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.part_work_blocks = fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList(
            frm_content,
            on_change=self._notify_change,
            on_bind_select=self._item_context.on_bind_select,
            block_factory=self._create_work_block,
        )
        self.part_work_blocks.build_ui()
        self.part_work_blocks.pack(fill=tk.X, pady=(2, 4))
        self._register_content_part("work_blocks", self.part_work_blocks)

    def _create_work_block(
        self,
        block_data: dict[str, Any],
    ) -> FwsTimelineOnsiteV2WorkBlock:
        """
        Summary:
            作業工程データ辞書から FwsTimelineOnsiteV2WorkBlock を生成します。
        Description:
            part_work_blocks.frm_blocks を親として、初期データおよび part_work_blocks の
            削除・D&Dコールバックを引き継いだ作業工程ブロックを生成し返却します。
        Args:
            block_data: dict[str, Any] - 工程ブロック初期データ辞書。
        Returns:
            FwsTimelineOnsiteV2WorkBlock - 生成された作業工程ブロックインスタンス。
        """
        return FwsTimelineOnsiteV2WorkBlock(
            self.part_work_blocks.frm_blocks,
            block_data=block_data,
            on_change=self._notify_change,
            item_context=self._item_context,
            on_delete=self.part_work_blocks.delete_block,
            on_drag_press=self.part_work_blocks.on_block_drag_press,
            on_drag_motion=self.part_work_blocks.on_block_drag_motion,
            on_drag_release=self.part_work_blocks.on_block_drag_release,
            on_bind_select=self._item_context.on_bind_select,
        )
    #endregion


class FwsTimelineOnsiteV2CompleteSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応_v2（T0013）作業完了セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、対応結果受領内容テキスト、
        退局指示報告テキスト、および下端の退局報告完了チェックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            作業完了セクションの共通定義で基底クラスを初期化し、固有ウィジェット参照属性を宣言します。
        Args:
            master: tk.Widget - 親ウィジェット。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよびコールバック束。
            on_change: Callable[[], None] - セクション変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            section_key="onsite_complete",
            title="作業完了",
            done_part_key="is_leaving_report_done",
            done_label="退局報告を完了した。",
            done_memo_template="[時刻] 退局完了",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.lbl_result_received: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 対応結果受領内容見出しラベル"""
        self.part_result_received_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 対応結果受領内容テキストパーツ"""
        self.lbl_leaving_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 退局指示報告見出しラベル"""
        self.part_leaving_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 退局指示報告テキストパーツ"""
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            作業完了セクションの中段コンテンツ領域を構築・配置します。
        Description:
            対応結果受領内容ラベル・テキストおよび退局指示報告ラベル・テキストを
            frm_content 配下へ配置し、非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.lbl_result_received = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・対応結果受領内容",
        )
        self.lbl_result_received.build_ui()
        self.lbl_result_received.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_result_received)

        self.part_result_received_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=4,
        )
        self.part_result_received_text.build_ui()
        self.part_result_received_text.pack(fill=tk.X, expand=True, pady=(0, 4))
        self._register_content_part("result_received_text", self.part_result_received_text)

        self.lbl_leaving_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・退局指示報告",
        )
        self.lbl_leaving_report.build_ui()
        self.lbl_leaving_report.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_leaving_report)

        self.part_leaving_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=4,
        )
        self.part_leaving_report_text.build_ui()
        self.part_leaving_report_text.set_data("退局しました。")
        self.part_leaving_report_text.pack(fill=tk.X, expand=True, pady=(0, 4))
        self._register_content_part("leaving_report_text", self.part_leaving_report_text)
    #endregion


class FwsTimelineOnsiteV2WorkBlock(fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase):
    """
    Summary:
        現地対応_v2（T0013）作業開始セクションの1作業工程ブロッククラス。
    Description:
        _FwsTimelineDraggableBlockBase を継承したボーダー付きフレームとして、
        「⠿」D&D・削除ヘッダ（作業 #1〜）、「・作業種類選択」見出しラベルと配下の作業種別コンボ、
        「・作業内容入力」見出しラベルと配下の作業内容入力・枝番要否・2段インデントの枝番入力・
        各種抜去要否（ヒューズ／電源ケーブル／通信ケーブル）・パーツ交換要否、
        1段インデントで工程外作業選択時のみ表示される作業内容確認エリア（「・作業内容確認」見出しラベル・
        作業内容確認用報告文生成ボタン・作業内容確認報告テキスト・作業内容確認完了チェック）、
        「・作業開始報告」見出しラベルと配下の作業開始用報告文生成ボタン・作業開始報告テキスト・作業開始報告完了チェック、
        各種抜去連動の作業開始報告エリア、パーツ交換確認リストエリア、
        「・作業完了報告」見出しラベルと配下の作業完了用報告文生成ボタン・作業完了報告テキスト・
        および最下部の作業完了報告完了チェックを管理します。
    """

    INDENT_PX: int = (
        fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase.INDENT_PX
    )
    """int - ブロック内インデント幅（px）"""
    WORK_TYPE_NORMAL: str = "通常作業"
    """str - 作業種別（通常作業）"""
    WORK_TYPE_EXTRA: str = "工程外作業"
    """str - 作業種別（工程外作業）"""
    WORK_TYPES: tuple[str, ...] = (WORK_TYPE_NORMAL, WORK_TYPE_EXTRA)
    """tuple[str, ...] - 作業種別コンボボックス選択肢"""
    REMOVAL_START_SPECS: tuple[tuple[str, str, str, str], ...] = (
        ("need_fuse", "ヒューズ", "fuse_start_report_text", "is_fuse_start_done"),
        ("need_power_cable", "電源ケーブル", "power_cable_start_report_text", "is_power_cable_start_done"),
        ("need_comm_cable", "通信ケーブル", "comm_cable_start_report_text", "is_comm_cable_start_done"),
    )
    """tuple[tuple[str, str, str, str], ...] - 各種抜去連動開始報告定義（要否キー, 種別名, 開始報告テキストキー, 開始報告完了キー）"""

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_data: dict[str, Any],
        on_change: Callable[[], None],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_delete: Callable[[fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase], None],
        on_drag_press: Callable[[fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase, Any], None],
        on_drag_motion: Callable[[fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase, Any], None],
        on_drag_release: Callable[[fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase, Any], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ドラッグヘッダ付き枠付きフレームを初期化し、初期データ・コンテキスト・各UIパーツ参照属性を初期化します。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_data: dict[str, Any] - ブロック初期状態辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部コンテキスト。
            on_delete: Callable[[_FwsTimelineDraggableBlockBase], None] - ブロック削除時コールバック。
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
            title_prefix="作業 #",
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._initial_block_data: dict[str, Any] = dict(block_data)
        """dict[str, Any] - 初期復元用ブロックデータ辞書"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - カードアイテムコンテキスト"""
        self.lbl_work_type: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業種類選択見出しラベル"""
        self.part_work_type: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo - 作業種別コンボボックス"""
        self.lbl_work_content_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業内容入力見出しラベル"""
        self.part_work_content_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業内容入力テキスト"""
        self.chk_has_branch_no: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 作業枝番有無チェック"""
        self.part_branch_numbers: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業枝番入力テキスト"""
        self._removal_widgets: dict[
            str,
            tuple[
                fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck,
                ttk.Frame,
                fws_view_timeline_card_chat_template_parts.FwsTimelinePartText,
                fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck,
                str,
            ],
        ] = {}
        """dict[str, tuple[FwsTimelinePartCheck, ttk.Frame, FwsTimelinePartText, FwsTimelinePartCheck, str]] - 各種抜去要否・連動開始報告ウィジェット管理辞書"""
        self.chk_need_parts: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - パーツ交換要否チェックボックス"""
        self._frm_extra_work_confirm_area: ttk.Frame
        """ttk.Frame - 工程外作業時作業内容確認エリアコンテナフレーム"""
        self.lbl_work_confirm_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業内容確認見出しラベル"""
        self._frm_work_confirm_report_bar: ttk.Frame
        """ttk.Frame - 作業内容確認用報告文生成ボタンバーフレーム"""
        self.btn_work_confirm_report_generate: ttk.Button
        """ttk.Button - 作業内容確認用報告文生成ボタン"""
        self.part_work_confirm_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業内容確認報告テキスト"""
        self.chk_work_confirm_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck - 作業内容確認完了チェック"""
        self.lbl_work_start_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業開始報告見出しラベル"""
        self._frm_work_start_report_bar: ttk.Frame
        """ttk.Frame - 作業開始用報告文生成ボタンバーフレーム"""
        self.btn_work_start_report_generate: ttk.Button
        """ttk.Button - 作業開始用報告文生成ボタン"""
        self.part_work_start_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業開始報告テキスト"""
        self.chk_work_start_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 作業開始報告完了チェック"""
        self._frm_parts_replace_area: ttk.Frame
        """ttk.Frame - パーツ交換確認エリアコンテナフレーム"""
        self.part_replace_parts: fws_view_timeline_card_chat_template_parts.FwsTimelinePartWorkReplaceList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartWorkReplaceList - 交換パーツ確認ブロックリスト"""
        self.lbl_work_end_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業完了報告見出しラベル"""
        self._frm_work_end_report_bar: ttk.Frame
        """ttk.Frame - 作業完了用報告文生成ボタンバーフレーム"""
        self.btn_work_end_report_generate: ttk.Button
        """ttk.Button - 作業完了用報告文生成ボタン"""
        self.part_work_end_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業完了報告テキスト"""
        self.chk_work_end_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 作業完了報告完了チェック"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            作業工程ブロック内のUIを構築・配置し、初期データを適用します。
        Description:
            ドラッグ＆削除ヘッダ直下に「・作業種類選択」見出しラベルを左0px配置し、
            1段インデントで作業種別コンボを配置します。続いて「・作業内容入力」見出しラベルを左0px配置し、
            1段インデントで作業内容入力・作業枝番有無チェック（作業枝番入力は2段インデント）・
            ヒューズ／電源ケーブル／通信ケーブル抜去要否チェック・パーツ交換要否チェックを配置します。
            続いて1段インデントで工程外作業時の作業内容確認エリア（内包見出し「・作業内容確認」・
            報告文生成ボタン・確認報告テキスト・確認完了チェック）、
            「・作業開始報告」見出しラベル・作業開始用報告文生成ボタン・開始報告テキスト・開始報告完了チェック、
            各種抜去連動の作業開始報告エリア、パーツ交換確認リストエリア、
            および「・作業完了報告」見出しラベル・作業完了用報告文生成ボタン・完了報告テキスト・
            完了報告完了チェックを構築・登録し、初期データを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        self.lbl_work_type = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業種類選択",
        )
        self.lbl_work_type.build_ui()
        self.lbl_work_type.pack(fill=tk.X, pady=(2, 1))

        self.part_work_type = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo(
            self,
            on_change=self.on_change,
            postcommand=self._on_work_type_postcommand,
            on_select=self._on_work_type_selected,
            is_readonly=True,
        )
        self.part_work_type.build_ui()
        self.part_work_type.set_values(list(self.WORK_TYPES))
        self.part_work_type.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(0, 4))
        self._register_part("work_type", self.part_work_type)

        self.lbl_work_content_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業内容入力",
        )
        self.lbl_work_content_input.build_ui()
        self.lbl_work_content_input.pack(fill=tk.X, pady=(2, 1))

        self.part_work_content_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=4,
        )
        self.part_work_content_input.build_ui()
        self.part_work_content_input.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_part("work_content_input", self.part_work_content_input)

        self.chk_has_branch_no = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            self,
            text="作業枝番が存在する？",
            on_change=self._on_branch_check_change,
        )
        self.chk_has_branch_no.build_ui()
        self.chk_has_branch_no.pack(anchor=tk.W, padx=(self.INDENT_PX, 0), pady=(0, 2))
        self._register_part("has_branch_no", self.chk_has_branch_no)

        self.part_branch_numbers = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=3,
        )
        self.part_branch_numbers.build_ui()
        self.part_branch_numbers.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX * 2, 0),
            pady=(0, 4),
        )
        self._register_part("branch_numbers_text", self.part_branch_numbers)

        for need_key, item_label, report_key, done_key in self.REMOVAL_START_SPECS:
            chk_need = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
                self,
                text=f"{item_label}抜去が必要？",
                on_change=self._on_removal_need_change,
            )
            chk_need.build_ui()
            chk_need.pack(anchor=tk.W, padx=(self.INDENT_PX, 0), pady=(0, 2))
            self._register_part(need_key, chk_need)

            frm_area = ttk.Frame(self)
            default_text: str = f"{item_label}の読み合わせ完了\n抜去作業に移ります。"
            part_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
                frm_area,
                on_change=self.on_change,
                height=3,
            )
            part_report.build_ui()
            part_report.set_data(default_text)
            part_report.pack(fill=tk.X, expand=True, pady=(0, 2))
            self._register_part(report_key, part_report)

            chk_done = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
                frm_area,
                text=f"{item_label}抜去作業開始報告を完了した。",
                on_change=self.on_change,
            )
            chk_done.build_ui()
            chk_done.pack(anchor=tk.W, pady=(0, 2))
            self._register_part(done_key, chk_done)

            self._removal_widgets[need_key] = (
                chk_need,
                frm_area,
                part_report,
                chk_done,
                default_text,
            )

        self.chk_need_parts = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            self,
            text="パーツ交換が必要？",
            on_change=self._on_removal_need_change,
        )
        self.chk_need_parts.build_ui()
        self.chk_need_parts.pack(anchor=tk.W, padx=(self.INDENT_PX, 0), pady=(0, 2))
        self._register_part("need_parts", self.chk_need_parts)

        self._frm_extra_work_confirm_area = ttk.Frame(self)
        self.lbl_work_confirm_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self._frm_extra_work_confirm_area,
            label="・作業内容確認",
        )
        self.lbl_work_confirm_report.build_ui()
        self.lbl_work_confirm_report.pack(fill=tk.X, pady=(2, 1))

        self._frm_work_confirm_report_bar = ttk.Frame(self._frm_extra_work_confirm_area)
        self._frm_work_confirm_report_bar.pack(fill=tk.X, pady=(0, 2))
        self.btn_work_confirm_report_generate = ttk.Button(
            self._frm_work_confirm_report_bar,
            text="報告文生成",
            command=self._on_work_confirm_report_generate_click,
        )
        self.btn_work_confirm_report_generate.pack(side=tk.LEFT)

        self.part_work_confirm_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self._frm_extra_work_confirm_area,
            on_change=self.on_change,
            height=4,
        )
        self.part_work_confirm_report_text.build_ui()
        self.part_work_confirm_report_text.pack(fill=tk.X, expand=True, pady=(0, 2))
        self._register_part("work_confirm_report_text", self.part_work_confirm_report_text)

        self.chk_work_confirm_done = fws_view_timeline_card_chat_template_parts.FwsTimelinePartCheck(
            self._frm_extra_work_confirm_area,
            text="作業内容確認を完了した。",
            on_change=self.on_change,
        )
        self.chk_work_confirm_done.build_ui()
        self.chk_work_confirm_done.pack(anchor=tk.W, pady=(0, 2))
        self._register_part("is_work_confirm_done", self.chk_work_confirm_done)

        self.lbl_work_start_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業開始報告",
        )
        self.lbl_work_start_report.build_ui()
        self.lbl_work_start_report.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 1))

        self._frm_work_start_report_bar = ttk.Frame(self)
        self._frm_work_start_report_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self.btn_work_start_report_generate = ttk.Button(
            self._frm_work_start_report_bar,
            text="報告文生成",
            command=self._on_work_start_report_generate_click,
        )
        self.btn_work_start_report_generate.pack(side=tk.LEFT)

        self.part_work_start_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=4,
        )
        self.part_work_start_report_text.build_ui()
        self.part_work_start_report_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 2),
        )
        self._register_part("work_start_report_text", self.part_work_start_report_text)

        self.chk_work_start_done = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
            self,
            text="作業開始報告を完了した。",
            memo_template="[時刻] {work_content_input}の開始報告実施",
            part_value_getter=self._get_part_value,
            on_memo_append=self._item_context.on_memo_append,
            on_change=self.on_change,
        )
        self.chk_work_start_done.build_ui()
        self.chk_work_start_done.pack(anchor=tk.W, padx=(self.INDENT_PX, 0), pady=(0, 2))
        self._register_part("is_work_start_done", self.chk_work_start_done)

        self._frm_parts_replace_area = ttk.Frame(self)
        self.part_replace_parts = fws_view_timeline_card_chat_template_parts.FwsTimelinePartWorkReplaceList(
            self._frm_parts_replace_area,
            onsite_spare_provider=self._item_context.providers.onsite_spare_provider,
            on_change=self.on_change,
            on_bind_select=self._on_bind_select,
        )
        self.part_replace_parts.build_ui()
        self.part_replace_parts.pack(fill=tk.X, expand=True)
        self._register_part("replace_parts", self.part_replace_parts)

        self.lbl_work_end_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業完了報告",
        )
        self.lbl_work_end_report.build_ui()
        self.lbl_work_end_report.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 1))

        self._frm_work_end_report_bar = ttk.Frame(self)
        self._frm_work_end_report_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self.btn_work_end_report_generate = ttk.Button(
            self._frm_work_end_report_bar,
            text="報告文生成",
            command=self._on_work_end_report_generate_click,
        )
        self.btn_work_end_report_generate.pack(side=tk.LEFT)

        self.part_work_end_report_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=4,
        )
        self.part_work_end_report_text.build_ui()
        self.part_work_end_report_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 2),
        )
        self._register_part("work_end_report_text", self.part_work_end_report_text)

        self.chk_work_end_done = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
            self,
            text="作業完了報告を完了した。",
            memo_template="[時刻] {work_content_input}の完了報告実施",
            part_value_getter=self._get_part_value,
            on_memo_append=self._item_context.on_memo_append,
            on_change=self.on_change,
        )
        self.chk_work_end_done.build_ui()
        self.chk_work_end_done.pack(anchor=tk.W, padx=(self.INDENT_PX, 0), pady=(2, 0))
        self._register_part("is_work_end_done", self.chk_work_end_done)

        self.set_data(self._initial_block_data)

    def refresh_candidates(self) -> None:
        """
        Summary:
            交換パーツ確認ブロックリストの背番号候補一覧を最新状態へ更新します。
        Description:
            part_replace_parts の refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_replace_parts.refresh_candidates()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            工程ブロック内の全入力値を辞書形式で取得します。
        Description:
            基底クラスの get_data() の結果をそのまま返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 工程ブロック状態辞書。
        """
        return super().get_data()

    def set_data(self, data: Any) -> None:
        """
        Summary:
            保存済み辞書データから工程ブロック内の全入力値および表示・活性状態を復元します。
        Description:
            基底クラスの set_data() で各登録パーツへ値を反映した後、
            工程外作業時作業内容確認エリア・各種抜去作業開始報告エリア・パーツ交換確認エリアの
            表示状態と作業枝番テキストの活性状態を同期します。
        Args:
            data: Any - 工程ブロック状態辞書。
        Returns:
            None - 戻り値なし。
        """
        super().set_data(data)
        self._sync_conditional_areas()
        self._sync_branch_state()

    def clear_values(self) -> None:
        """
        Summary:
            工程ブロック内の全登録パーツを初期値へクリアします。
        Description:
            最後の1件削除時に呼び出され、各入力項目を初期値（各種抜去作業開始報告は定型文、
            交換パーツリストは空の1件）へ戻した上で条件付き表示エリアと作業枝番テキストの活性状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_work_type.set_data("")
        self.part_work_content_input.set_data("")
        self.chk_has_branch_no.set_data(False)
        self.part_branch_numbers.set_data("")
        for chk_need, _, part_report, chk_done, default_text in self._removal_widgets.values():
            chk_need.set_data(False)
            part_report.set_data(default_text)
            chk_done.set_data(False)
        self.chk_need_parts.set_data(False)
        self.part_replace_parts.set_data([])
        self.part_work_confirm_report_text.set_data("")
        self.chk_work_confirm_done.set_data(False)
        self.part_work_start_report_text.set_data("")
        self.chk_work_start_done.set_data(False)
        self.part_work_end_report_text.set_data("")
        self.chk_work_end_done.set_data(False)
        self._sync_conditional_areas()
        self._sync_branch_state()

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            工程ブロック内の全パーツ・見出しラベル・操作ボタン・ヘッダおよび作業枝番テキストの活性/非活性を切り替えます。
        Description:
            基底クラスの set_disabled() によるパーツ切替後、未登録見出しラベル
            （lbl_work_type / lbl_work_content_input / lbl_work_confirm_report /
            lbl_work_start_report / lbl_work_end_report）の
            非活性連動とヘッダ状態同期を行い、_sync_branch_state() により枝番チェックに応じた
            作業枝番テキストの活性状態を維持した上でテーマを適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)
        super().set_disabled(is_disabled)
        self.lbl_work_type.set_disabled(is_disabled)
        self.lbl_work_content_input.set_disabled(is_disabled)
        self.lbl_work_confirm_report.set_disabled(is_disabled)
        self.lbl_work_start_report.set_disabled(is_disabled)
        self.lbl_work_end_report.set_disabled(is_disabled)
        self._set_header_disabled(self._is_disabled)
        self._sync_branch_state()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _format_block_title(self, index: int) -> str:
        """
        Summary:
            0始まり連番に対応する作業ブロック見出し文字列（作業 #1〜）を整形します。
        Description:
            "作業 #" と 1始まり番号を連結した文字列を返却します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            str - 整形済み作業ブロック見出し文字列。
        """
        return f"{self._title_prefix}{index + 1}"

    def _get_part_value(self, part_key: str) -> str:
        """
        Summary:
            メモテンプレート展開用のブロック内パーツ現在値を取得します。
        Description:
            _parts 辞書から part_key に対応するパーツを取得し、get_data() の文字列化結果を返却します。
        Args:
            part_key: str - 参照対象パーツキー名。
        Returns:
            str - 対象パーツ現在値文字列（未該当時は空文字）。
        """
        part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase | None = self._parts.get(part_key)
        if part is None:
            return ""
        val: Any = part.get_data()
        return "" if val is None else str(val)

    def _on_work_type_postcommand(self) -> None:
        """
        Summary:
            作業種別コンボボックス展開前に選択肢を再設定します。
        Description:
            作業種別の固定選択肢（WORK_TYPES）を part_work_type へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_work_type.set_values(list(self.WORK_TYPES))

    def _on_work_type_selected(self, _event: Any = None) -> None:
        """
        Summary:
            作業種別選択確定時に作業内容確認エリアの表示を同期し変更通知を発火します。
        Description:
            作業種別が工程外作業か否かの状態と _frm_extra_work_confirm_area の表示状態を比較し、
            変化がある場合は _sync_conditional_areas() とテーマ再適用を実行した上で on_change() を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        want_visible: bool = self.part_work_type.get_data() == self.WORK_TYPE_EXTRA
        is_visible: bool = self._frm_extra_work_confirm_area.winfo_manager() != ""
        if want_visible != is_visible:
            self._sync_conditional_areas()
            fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _on_branch_check_change(self) -> None:
        """
        Summary:
            「作業枝番が存在する？」チェック状態変更時に枝番テキストの活性を切り替え変更通知します。
        Description:
            _sync_branch_state() で枝番テキストの活性状態を更新してテーマを適用し、on_change() を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sync_branch_state()
        fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _on_removal_need_change(self) -> None:
        """
        Summary:
            各種抜去要否およびパーツ交換要否チェック変更時に条件付き表示エリアを同期し変更通知を発火します。
        Description:
            _removal_widgets および chk_need_parts の各チェック状態と実際の表示状態を比較し、
            表示要否に変化がある場合は _sync_conditional_areas() とテーマ再適用を実行した上で on_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        has_visibility_change: bool = any(
            bool(chk_need.get_data()) != (frm_area.winfo_manager() != "")
            for chk_need, frm_area, _, _, _ in self._removal_widgets.values()
        ) or (
            bool(self.chk_need_parts.get_data())
            != (self._frm_parts_replace_area.winfo_manager() != "")
        )
        if has_visibility_change:
            self._sync_conditional_areas()
            fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _on_work_confirm_report_generate_click(self) -> None:
        """
        Summary:
            作業内容確認用報告文生成ボタン押下時に作業内容確認報告テキストのみを上書き生成・保存します。
        Description:
            _build_work_report_text() で作業内容確認文面を組み立てて part_work_confirm_report_text のみへ設定し、
            テーマを適用して on_change() を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        confirm_report_text: str = self._build_work_report_text(
            header="【作業内容確認】",
            first_suffix="を開始します。",
            branch_header="以下枝番作業を順次実施していきます。",
        )
        self.part_work_confirm_report_text.set_data(confirm_report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _on_work_start_report_generate_click(self) -> None:
        """
        Summary:
            作業開始用報告文生成ボタン押下時に作業開始報告テキストのみを上書き生成・保存します。
        Description:
            _build_work_report_text() で開始報告文面を組み立てて part_work_start_report_text のみへ設定し、
            テーマを適用して on_change() を通知します（part_work_end_report_text には触れません）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        start_report_text: str = self._build_work_report_text(
            header="【作業開始報告】",
            first_suffix="を開始します。",
            branch_header="以下枝番作業を順次実施していきます。",
        )
        self.part_work_start_report_text.set_data(start_report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _on_work_end_report_generate_click(self) -> None:
        """
        Summary:
            作業完了用報告文生成ボタン押下時に作業完了報告テキストのみを上書き生成・保存します。
        Description:
            _build_work_end_report_text() で完了報告文面（パーツ交換あり時は交換パーツ情報付き）を
            組み立てて part_work_end_report_text のみへ設定し、テーマを適用して on_change() を通知します
            （part_work_start_report_text には触れません）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        end_report_text: str = self._build_work_end_report_text()
        self.part_work_end_report_text.set_data(end_report_text)
        fws_util_lib_style.apply_widget_theme(self)
        self.on_change()

    def _build_work_end_report_text(self) -> str:
        """
        Summary:
            作業内容・枝番およびパーツ交換確認内容から作業完了報告テキストを組み立てます。
        Description:
            基本完了文を先頭に配置し、chk_need_parts が True の場合は「以下、交換したパーツ情報の報告です。」と
            part_replace_parts の各パーツ明細を空行1行区切りで連結して返却します。
        Args:
            なし
        Returns:
            str - 整形済み作業完了報告テキスト。
        """
        base_report_text: str = self._build_work_report_text(
            header="【作業完了報告】",
            first_suffix="を完了しました。",
            branch_header="以下枝番作業を順次実施しました。",
        )
        if not self.chk_need_parts.get_data():
            return base_report_text

        sections: list[str] = [base_report_text, "以下、交換したパーツ情報の報告です。"]
        for item in self.part_replace_parts.get_data():
            spare_rm: str = str(item.get("spare_rm_number", "")).strip()
            spare_model: str = str(item.get("spare_model_name", "")).strip()
            spare_serial: str = str(item.get("spare_serial_number", "")).strip()
            removed_model: str = str(item.get("removed_model_name", "")).strip()
            removed_serial: str = str(item.get("removed_serial_number", "")).strip()
            assumed_rm: str = str(item.get("assumed_rm_number", "")).strip()
            sections.append(
                f"・予備品:{spare_rm}:{spare_model}:{spare_serial}(現在搭載品)\n"
                f"・抜去品:不明:{removed_model}:{removed_serial}(現在搭載品)\n"
                "\n"
                f"抜去品の型番または品名:{removed_model}なので、{assumed_rm}かと想定します。ご確認をお願いします。"
            )
        return "\n\n".join(sections)

    def _build_work_report_text(self, header: str, first_suffix: str, branch_header: str) -> str:
        """
        Summary:
            見出し、作業内容入力および作業枝番チェック・入力値から報告テキストを組み立てます。
        Description:
            1行目に header、2行目に作業内容入力文と first_suffix を連結した文字列を設定し、
            枝番有無チェックが ON の場合は branch_header および非空の枝番入力テキストを改行連結して返却します。
        Args:
            header: str - 1行目に出力する報告種別見出し文字列。
            first_suffix: str - 作業内容末尾へ連結する文言。
            branch_header: str - 枝番有無チェック ON 時に付与する案内文。
        Returns:
            str - 整形済み報告テキスト。
        """
        work_content: str = self.part_work_content_input.get_data()
        lines: list[str] = [header, f"{work_content}{first_suffix}"]
        if self.chk_has_branch_no.get_data():
            lines.append(branch_header)
            branch_text: str = self.part_branch_numbers.get_data()
            if branch_text:
                lines.append(branch_text)
        return "\n".join(lines)

    def _sync_conditional_areas(self) -> None:
        """
        Summary:
            作業種別・各種抜去要否およびパーツ交換要否に応じて条件付き表示エリアの表示順および表示状態を同期します。
        Description:
            作業種別が工程外作業の場合のみ chk_need_parts 直下（lbl_work_start_report 直前）に
            作業内容確認エリアを配置表示し、それ以外の場合は非表示にします。続いて chk_work_start_done 直下から
            REMOVAL_START_SPECS の定義順（ヒューズ ➔ 電源ケーブル ➔ 通信ケーブル）で連動開始報告エリアを配置し、
            その直後にパーツ交換確認エリア（_frm_parts_replace_area）を左インデント付きで配置表示または非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.part_work_type.get_data() == self.WORK_TYPE_EXTRA:
            self._frm_extra_work_confirm_area.pack(
                after=self.chk_need_parts,
                fill=tk.X,
                padx=(self.INDENT_PX, 0),
                pady=(2, 2),
            )
        else:
            self._frm_extra_work_confirm_area.pack_forget()

        after_widget: tk.Widget = self.chk_work_start_done
        for need_key, _, _, _ in self.REMOVAL_START_SPECS:
            chk_need, frm_area, _, _, _ = self._removal_widgets[need_key]
            if chk_need.get_data():
                frm_area.pack(
                    after=after_widget,
                    fill=tk.X,
                    padx=(self.INDENT_PX, 0),
                    pady=(2, 2),
                )
                after_widget = frm_area
            else:
                frm_area.pack_forget()

        if self.chk_need_parts.get_data():
            self._frm_parts_replace_area.pack(
                after=after_widget,
                fill=tk.X,
                padx=(self.INDENT_PX, 0),
                pady=(2, 2),
            )
        else:
            self._frm_parts_replace_area.pack_forget()

    def _sync_branch_state(self) -> None:
        """
        Summary:
            ブロック非活性状態および作業枝番有無チェックに応じて枝番入力テキストの活性状態を同期します。
        Description:
            ブロック全体が非活性または枝番チェックが OFF の場合は part_branch_numbers を非活性にし、
            それ以外の場合は活性化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        has_branch: bool = self.chk_has_branch_no.get_data()
        self.part_branch_numbers.set_disabled(self._is_disabled or not has_branch)
    #endregion
#endregion
