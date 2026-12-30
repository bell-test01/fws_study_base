"""
Summary:
    現地対応(準備)（T0013）タスクカードモジュール。
Description:
    入局連絡（onsite_entry）・事前打ち合わせ（onsite_pre_meeting）・事前準備（onsite_prep）の
    3つのチェックリスト定型セクションを構築し、fws_lib の FwsHyperlink / FwsFolderFileList および
    FwsViewComponentChatTemplateImageGallery を活用して簡潔に実装します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_folder_file_list
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_checklist_section,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_image_gallery,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
)
#endregion

#region classes
class FwsViewTimelineCardChatTemplateOnsitePrep(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応(準備)（T0013）タスクカード本体クラス。
    Description:
        入局連絡の3パターン自動生成、事前打ち合わせのハイパーリンク＆機種注意事項ギャラリー、
        および事前準備の現行機／予備機／LED確認報告文自動生成を統括します。
    Example:
        card = FwsViewTimelineCardChatTemplateOnsitePrep(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateOnsitePrep object>
    """

    SCOPE_CHECKSHEET_FILES: str = "checksheet_files"
    """str - LEDチェックシートファイル一覧のイベントスコープ名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        state_data: dict[str, Any],
        card_context: fws_view_timeline_card_chat_template_base.FwsTimelineCardContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            現地対応(準備)カードを初期化して3セクション構築と状態復元を実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateOnsitePrep(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateOnsitePrep object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._is_externally_disabled: bool = False
        """bool - カード全体外部ロック状態"""

        # 入局連絡
        self._var_arrived_lodging: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 宿舎前到着チェック状態"""
        self._var_entered_building: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 入局完了チェック状態"""
        self._sec_entry: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 入局連絡セクション"""
        self._chk_arrived_lodging: ttk.Checkbutton
        """ttk.Checkbutton - 宿舎前到着チェックボタン"""
        self._chk_entered_building: ttk.Checkbutton
        """ttk.Checkbutton - 入局完了チェックボタン"""
        self._txt_entry_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 入局連絡報告内容欄"""

        # 事前打ち合わせ
        self._var_no_entrant_change: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 入局者変更無しチェック状態"""
        self._var_confirmed_schedule: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 当日工程確認チェック状態"""
        self._var_marking_masking_done: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - マーキング／マスキング完了チェック状態"""
        self._var_behavior_notice_shared: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 行動注意事項共有完了チェック状態"""
        self._var_device_notes_confirmed: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 機種注意事項確認完了チェック状態"""
        self._sec_pre_meeting: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 事前打ち合わせセクション"""
        self._chk_no_entrant_change: ttk.Checkbutton
        """ttk.Checkbutton - 入局者変更無しチェックボタン"""
        self._chk_confirmed_schedule: ttk.Checkbutton
        """ttk.Checkbutton - 当日工程確認チェックボタン"""
        self._chk_marking_masking_done: ttk.Checkbutton
        """ttk.Checkbutton - マーキング／マスキング完了チェックボタン"""
        self._txt_behavior_n: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 行動注意事項 N欄"""
        self._txt_behavior_o: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 行動注意事項 O欄"""
        self._chk_behavior_shared: ttk.Checkbutton
        """ttk.Checkbutton - 行動注意事項共有完了チェックボタン"""
        self._fws_view_component_chat_template_image_gallery_obj: fws_view_component_chat_template_image_gallery.FwsViewComponentChatTemplateImageGallery
        """FwsViewComponentChatTemplateImageGallery - 機種注意事項画像ギャラリー"""
        self._chk_device_notes_confirmed: ttk.Checkbutton
        """ttk.Checkbutton - 機種注意事項確認完了チェックボタン"""

        # 事前準備
        self._var_need_led: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 事前LED確認要否チェック状態"""
        self._prep_device_rows: list[_FwsPrepDeviceBlock] = []
        """list[_FwsPrepDeviceBlock] - 現行機確認ブロックリスト"""
        self._prep_spare_rows: list[_FwsPrepSpareRow] = []
        """list[_FwsPrepSpareRow] - 予備機確認行リスト"""
        self._led_device_blocks: list[_FwsLedDeviceBlock] = []
        """list[_FwsLedDeviceBlock] - LED確認機器ブロックリスト"""
        self._sec_prep: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 事前準備セクション"""
        self._chk_need_led: ttk.Checkbutton
        """ttk.Checkbutton - 事前LED確認要否チェックボタン"""
        self._btn_prep_generate: ttk.Button
        """ttk.Button - 現行機確認内容生成ボタン"""
        self._btn_add_prep_device: ttk.Button
        """ttk.Button - 現行機追加ボタン"""
        self._frm_prep_devices: ttk.Frame
        """ttk.Frame - 現行機確認ブロック配置フレーム"""
        self._btn_add_prep_spare: ttk.Button
        """ttk.Button - 予備機追加ボタン"""
        self._frm_prep_spares: ttk.Frame
        """ttk.Frame - 予備機確認行配置フレーム"""
        self._txt_prep_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 対象機器報告テキスト欄"""
        self._frm_led_area: ttk.Frame
        """ttk.Frame - LED確認表示切替コンテナ"""
        self._btn_led_generate: ttk.Button
        """ttk.Button - LED確認箇所生成ボタン"""
        self._frm_led_devices: ttk.Frame
        """ttk.Frame - LED確認機器ブロック配置フレーム"""
        self._txt_led_report: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - LED情報報告テキスト欄"""

        self._create_widgets()
        self._bind_events()
        self._restore_state()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            入局連絡・事前打ち合わせ・事前準備の3セクションを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        skip_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
        )
        self._create_entry_section(skip_label)
        self._create_pre_meeting_section(skip_label)
        self._create_prep_section(skip_label)

    def _create_entry_section(self, skip_label: str) -> None:
        """
        Summary:
            入局連絡セクション（onsite_entry）を生成配置します。
        Args:
            skip_label: str - スキップチェックラベル。
        Returns:
            None - 戻り値なし。
        """
        self._sec_entry = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=self._on_section_skip_change,
            on_done_change=self._on_entry_done_change,
        )
        self._sec_entry.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        frm: ttk.Frame = self._sec_entry.frm_content
        self._chk_arrived_lodging = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_CHK_ARRIVED
            ),
            variable=self._var_arrived_lodging,
        )
        self._chk_arrived_lodging.grid(row=0, column=0, sticky=tk.W, pady=(0, 2))
        self._chk_entered_building = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_CHK_ENTERED
            ),
            variable=self._var_entered_building,
        )
        self._chk_entered_building.grid(row=1, column=0, sticky=tk.W, pady=(0, 4))
        self._txt_entry_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            frm,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_FIELD_REPORT
            ),
            height=4,
        )
        self._txt_entry_report.grid(row=2, column=0, sticky=tk.EW)

    def _create_pre_meeting_section(self, skip_label: str) -> None:
        """
        Summary:
            事前打ち合わせセクション（onsite_pre_meeting）を生成配置します。
        Args:
            skip_label: str - スキップチェックラベル。
        Returns:
            None - 戻り値なし。
        """
        self._sec_pre_meeting = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=self._on_section_skip_change,
            on_done_change=self._on_pre_meeting_done_change,
        )
        self._sec_pre_meeting.grid(row=1, column=0, sticky=tk.EW, pady=(0, 6))

        frm: ttk.Frame = self._sec_pre_meeting.frm_content
        self._chk_no_entrant_change = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_NO_CHANGE
            ),
            variable=self._var_no_entrant_change,
        )
        self._chk_no_entrant_change.grid(row=0, column=0, sticky=tk.W, pady=(0, 2))
        self._chk_confirmed_schedule = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_SCHEDULE
            ),
            variable=self._var_confirmed_schedule,
        )
        self._chk_confirmed_schedule.grid(row=1, column=0, sticky=tk.W, pady=(0, 2))
        self._chk_marking_masking_done = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_MARKING
            ),
            variable=self._var_marking_masking_done,
        )
        self._chk_marking_masking_done.grid(row=2, column=0, sticky=tk.W, pady=(0, 6))

        lbl_behavior: ttk.Label = ttk.Label(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_HEADING
            ),
        )
        lbl_behavior.grid(row=3, column=0, sticky=tk.W, pady=(0, 2))

        frm_behavior: ttk.Frame = ttk.Frame(frm)
        frm_behavior.columnconfigure(1, weight=1)
        frm_behavior.grid(row=4, column=0, sticky=tk.EW, padx=(12, 0), pady=(0, 6))

        lbl_url: ttk.Label = ttk.Label(
            frm_behavior,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_REF_URL
            ),
        )
        lbl_url.grid(row=0, column=0, sticky=tk.W, padx=(0, 6), pady=(0, 2))
        wgt_link = fws_gui_wgt_hyperlink.FwsHyperlink(
            frm_behavior,
            url=fws_const_chat_template.ONSITE_BEHAVIOR_NOTICE_URL,
            width=1,
        )
        wgt_link.grid(row=0, column=1, sticky=tk.EW, pady=(0, 2))

        lbl_n: ttk.Label = ttk.Label(
            frm_behavior,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_N_LABEL
            ),
        )
        lbl_n.grid(row=1, column=0, sticky=tk.NW, padx=(0, 6), pady=(0, 2))
        self._txt_behavior_n = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_behavior,
            undo=True,
            height=3,
            wrap=tk.WORD,
        )
        self._txt_behavior_n.grid(row=1, column=1, sticky=tk.EW, pady=(0, 2))

        lbl_o: ttk.Label = ttk.Label(
            frm_behavior,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_O_LABEL
            ),
        )
        lbl_o.grid(row=2, column=0, sticky=tk.NW, padx=(0, 6), pady=(0, 2))
        self._txt_behavior_o = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_behavior,
            undo=True,
            height=3,
            wrap=tk.WORD,
        )
        self._txt_behavior_o.grid(row=2, column=1, sticky=tk.EW, pady=(0, 2))

        self._chk_behavior_shared = ttk.Checkbutton(
            frm_behavior,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_BEHAVIOR_SHARED
            ),
            variable=self._var_behavior_notice_shared,
        )
        self._chk_behavior_shared.grid(row=3, column=0, columnspan=2, sticky=tk.W)

        lbl_device_notes: ttk.Label = ttk.Label(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_HEADING
            ),
        )
        lbl_device_notes.grid(row=5, column=0, sticky=tk.W, pady=(0, 2))

        self._fws_view_component_chat_template_image_gallery_obj = (
            fws_view_component_chat_template_image_gallery.FwsViewComponentChatTemplateImageGallery(
                frm,
            )
        )
        self._fws_view_component_chat_template_image_gallery_obj.grid(
            row=6,
            column=0,
            sticky=tk.EW,
            padx=(12, 0),
            pady=(0, 2),
        )
        self._chk_device_notes_confirmed = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_DEVICE_NOTES
            ),
            variable=self._var_device_notes_confirmed,
        )
        self._chk_device_notes_confirmed.grid(row=7, column=0, sticky=tk.W, padx=(12, 0))

    def _create_prep_section(self, skip_label: str) -> None:
        """
        Summary:
            事前準備セクション（onsite_prep）を生成配置します。
        Args:
            skip_label: str - スキップチェックラベル。
        Returns:
            None - 戻り値なし。
        """
        self._sec_prep = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_DONE_LABEL
            ),
            skip_label=skip_label,
            on_skip_change=self._on_prep_lock_change,
            on_done_change=self._on_prep_done_change,
        )
        self._sec_prep.grid(row=2, column=0, sticky=tk.EW)

        frm: ttk.Frame = self._sec_prep.frm_content
        self._chk_need_led = ttk.Checkbutton(
            frm,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_CHK_NEED_LED
            ),
            variable=self._var_need_led,
        )
        self._chk_need_led.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))

        frm_current_bar: ttk.Frame = ttk.Frame(frm)
        frm_current_bar.columnconfigure(0, weight=1)
        frm_current_bar.grid(row=1, column=0, sticky=tk.EW, pady=(0, 2))
        lbl_current: ttk.Label = ttk.Label(
            frm_current_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_CURRENT_HEADING
            ),
        )
        lbl_current.grid(row=0, column=0, sticky=tk.W)
        self._btn_prep_generate = ttk.Button(
            frm_current_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_BTN_GENERATE
            ),
        )
        self._btn_prep_generate.grid(row=0, column=1, padx=(0, 4))
        self._btn_add_prep_device = ttk.Button(frm_current_bar, text="＋機器")
        self._btn_add_prep_device.grid(row=0, column=2)

        self._frm_prep_devices = ttk.Frame(frm)
        self._frm_prep_devices.columnconfigure(0, weight=1)
        self._frm_prep_devices.grid(row=2, column=0, sticky=tk.EW, pady=(0, 4))

        frm_spare_bar: ttk.Frame = ttk.Frame(frm)
        frm_spare_bar.columnconfigure(0, weight=1)
        frm_spare_bar.grid(row=3, column=0, sticky=tk.EW, pady=(0, 2))
        lbl_spare: ttk.Label = ttk.Label(
            frm_spare_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_SPARE_GRID_TITLE
            ),
        )
        lbl_spare.grid(row=0, column=0, sticky=tk.W)
        self._btn_add_prep_spare = ttk.Button(frm_spare_bar, text="＋予備機")
        self._btn_add_prep_spare.grid(row=0, column=1)

        self._frm_prep_spares = ttk.Frame(frm)
        self._frm_prep_spares.columnconfigure(0, weight=1)
        self._frm_prep_spares.grid(row=4, column=0, sticky=tk.EW, pady=(0, 4))

        self._txt_prep_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            frm,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_REPORT_DEVICE
            ),
            height=9,
        )
        self._txt_prep_report.grid(row=5, column=0, sticky=tk.EW, pady=(0, 6))

        # LED確認エリア（need_led ON 時のみ表示）
        self._frm_led_area = ttk.Frame(frm)
        self._frm_led_area.columnconfigure(0, weight=1)
        frm_led_bar: ttk.Frame = ttk.Frame(self._frm_led_area)
        frm_led_bar.columnconfigure(0, weight=1)
        frm_led_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))
        lbl_led: ttk.Label = ttk.Label(
            frm_led_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_LED_HEADING
            ),
        )
        lbl_led.grid(row=0, column=0, sticky=tk.W)
        self._btn_led_generate = ttk.Button(
            frm_led_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_BTN_LED_GENERATE
            ),
        )
        self._btn_led_generate.grid(row=0, column=1)

        self._frm_led_devices = ttk.Frame(self._frm_led_area)
        self._frm_led_devices.columnconfigure(0, weight=1)
        self._frm_led_devices.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))

        self._txt_led_report = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            self._frm_led_area,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_REPORT_LED
            ),
            height=8,
        )
        self._txt_led_report.grid(row=2, column=0, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            各セクションのチェック・ボタン・テキスト変更イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._chk_arrived_lodging.configure(command=self._on_entry_check_toggle)
        self._chk_entered_building.configure(command=self._on_entry_check_toggle)
        self._txt_entry_report.bind_text_change(self._on_input_change)

        for chk_widget in (
            self._chk_no_entrant_change,
            self._chk_confirmed_schedule,
            self._chk_marking_masking_done,
            self._chk_behavior_shared,
            self._chk_device_notes_confirmed,
        ):
            chk_widget.configure(command=self._on_input_change)
        self._txt_behavior_n.text_widget.bind("<FocusOut>", self._on_input_change, add="+")
        self._txt_behavior_o.text_widget.bind("<FocusOut>", self._on_input_change, add="+")

        self._chk_need_led.configure(command=self._on_need_led_toggle)
        self._btn_prep_generate.configure(command=self._on_prep_generate_click)
        self._btn_add_prep_device.configure(command=self._on_add_prep_device_click)
        self._btn_add_prep_spare.configure(command=self._on_add_prep_spare_click)
        self._txt_prep_report.bind_text_change(self._on_input_change)
        self._btn_led_generate.configure(command=self._on_led_generate_click)
        self._txt_led_report.bind_text_change(self._on_input_change)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            3セクション全体の現在状態を v1 互換辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 現地対応(準備)カードの状態辞書。
        Example:
            state = card.get_state_data()
            # -> {'onsite_entry': {...}, 'onsite_pre_meeting': {...}, 'onsite_prep': {...}}
        """
        return {
            "onsite_entry": {
                "is_skipped": self._sec_entry.is_skipped(),
                "is_entry_report_done": self._sec_entry.is_done(),
                "arrived_lodging": bool(self._var_arrived_lodging.get()),
                "entered_building": bool(self._var_entered_building.get()),
                "entry_report_text": self._txt_entry_report.get_text(),
            },
            "onsite_pre_meeting": {
                "is_skipped": self._sec_pre_meeting.is_skipped(),
                "is_pre_meeting_done": self._sec_pre_meeting.is_done(),
                "no_entrant_change": bool(self._var_no_entrant_change.get()),
                "confirmed_schedule": bool(self._var_confirmed_schedule.get()),
                "marking_masking_done": bool(self._var_marking_masking_done.get()),
                "behavior_notice_n": str(self._txt_behavior_n.get("1.0", "end-1c")),
                "behavior_notice_o": str(self._txt_behavior_o.get("1.0", "end-1c")),
                "behavior_notice_shared": bool(self._var_behavior_notice_shared.get()),
                "device_notes_confirmed": bool(self._var_device_notes_confirmed.get()),
            },
            "onsite_prep": {
                "is_skipped": self._sec_prep.is_skipped(),
                "is_prep_report_done": self._sec_prep.is_done(),
                "need_led": bool(self._var_need_led.get()),
                "prep_devices": [block.get_data() for block in self._prep_device_rows],
                "prep_spares": [row.get_data() for row in self._prep_spare_rows],
                "prep_report_text": self._txt_prep_report.get_text(),
                "led_check_devices": [block.get_data() for block in self._led_device_blocks],
                "led_report_text": self._txt_led_report.get_text(),
            },
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            3セクション全体および FwsFolderFileList のロック状態を一括同期します。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        self._is_externally_disabled = bool(is_disabled)
        self._sec_entry.set_section_disabled(self._is_externally_disabled)
        self._sec_pre_meeting.set_section_disabled(self._is_externally_disabled)
        self._sec_prep.set_section_disabled(self._is_externally_disabled)
        self._sync_folder_file_lists_disabled()

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン機種名一覧から機種注意事項画像ギャラリーを再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            card.refresh_dynamic_parts()
            # -> None
        """
        models: list[str] = list(
            dict.fromkeys(
                model_name
                for device in self._card_context.providers.device_provider()
                if (model_name := str(device.get("model_name", "")).strip())
            )
        )
        groups: list[tuple[str, list[dict[str, str]]]] = [
            (
                model_name,
                [
                    dict(item)
                    for item in self._card_context.providers.device_note_images_provider(
                        model_name
                    )
                ],
            )
            for model_name in models
        ]
        empty_text: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_NONE
        )
        self._fws_view_component_chat_template_image_gallery_obj.set_groups(
            groups,
            empty_text=empty_text,
        )
    #endregion

    #region Private Methods
    def _restore_state(self) -> None:
        """
        Summary:
            保存済み state_data から3セクションの全状態を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            # 1. 入局連絡
            entry_raw: Any = self._state_data.get("onsite_entry", {})
            entry: dict[str, Any] = entry_raw if isinstance(entry_raw, dict) else {}
            self._var_arrived_lodging.set(bool(entry.get("arrived_lodging", False)))
            self._var_entered_building.set(bool(entry.get("entered_building", False)))
            self._txt_entry_report.set_text(str(entry.get("entry_report_text", "")))
            self._sec_entry.set_skipped(bool(entry.get("is_skipped", False)))
            self._sec_entry.set_done(bool(entry.get("is_entry_report_done", False)))

            # 2. 事前打ち合わせ
            meeting_raw: Any = self._state_data.get("onsite_pre_meeting", {})
            meeting: dict[str, Any] = meeting_raw if isinstance(meeting_raw, dict) else {}
            self._var_no_entrant_change.set(bool(meeting.get("no_entrant_change", False)))
            self._var_confirmed_schedule.set(bool(meeting.get("confirmed_schedule", False)))
            self._var_marking_masking_done.set(bool(meeting.get("marking_masking_done", False)))
            self._txt_behavior_n.delete("1.0", tk.END)
            behavior_n: str = str(meeting.get("behavior_notice_n", ""))
            if behavior_n:
                self._txt_behavior_n.insert("1.0", behavior_n)
            self._txt_behavior_o.delete("1.0", tk.END)
            behavior_o: str = str(meeting.get("behavior_notice_o", ""))
            if behavior_o:
                self._txt_behavior_o.insert("1.0", behavior_o)
            self._var_behavior_notice_shared.set(bool(meeting.get("behavior_notice_shared", False)))
            self._var_device_notes_confirmed.set(bool(meeting.get("device_notes_confirmed", False)))
            self.refresh_dynamic_parts()
            self._sec_pre_meeting.set_skipped(bool(meeting.get("is_skipped", False)))
            self._sec_pre_meeting.set_done(bool(meeting.get("is_pre_meeting_done", False)))

            # 3. 事前準備
            prep_raw: Any = self._state_data.get("onsite_prep", {})
            prep: dict[str, Any] = prep_raw if isinstance(prep_raw, dict) else {}
            self._var_need_led.set(bool(prep.get("need_led", False)))
            raw_devices: Any = prep.get("prep_devices", [])
            self._rebuild_prep_devices(
                [item for item in raw_devices if isinstance(item, dict)]
                if isinstance(raw_devices, list)
                else []
            )
            raw_spares: Any = prep.get("prep_spares", [])
            self._rebuild_prep_spares(
                [item for item in raw_spares if isinstance(item, dict)]
                if isinstance(raw_spares, list)
                else []
            )
            self._txt_prep_report.set_text(str(prep.get("prep_report_text", "")))
            raw_led: Any = prep.get("led_check_devices", [])
            self._rebuild_led_devices(
                [item for item in raw_led if isinstance(item, dict)]
                if isinstance(raw_led, list)
                else []
            )
            self._txt_led_report.set_text(str(prep.get("led_report_text", "")))
            self._sync_led_visibility()
            self._sec_prep.set_skipped(bool(prep.get("is_skipped", False)))
            self._sec_prep.set_done(bool(prep.get("is_prep_report_done", False)))
            self._sync_folder_file_lists_disabled()
        finally:
            self._is_restoring = False

    def _sync_led_visibility(self) -> None:
        """
        Summary:
            事前LED確認要否チェックに応じて LED 確認エリアを表示・非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if bool(self._var_need_led.get()):
            self._frm_led_area.grid(row=6, column=0, sticky=tk.EW)
        else:
            self._frm_led_area.grid_forget()

    def _sync_folder_file_lists_disabled(self) -> None:
        """
        Summary:
            事前準備セクションのロック状態を各 FwsFolderFileList の内部状態へ同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_locked: bool = (
            self._is_externally_disabled
            or self._sec_prep.is_skipped()
            or self._sec_prep.is_done()
        )
        for block in self._led_device_blocks:
            block.set_file_list_disabled(is_locked)

    def _rebuild_prep_devices(self, items: list[dict[str, Any]]) -> None:
        """
        Summary:
            現行機確認ブロックリストを再構築します。
        Args:
            items: list[dict[str, Any]] - 復元する現行機データリスト。
        Returns:
            None - 戻り値なし。
        """
        for block in self._prep_device_rows:
            block.destroy()
        self._prep_device_rows.clear()
        for item in items:
            self._append_prep_device(item)
        self._relayout_prep_devices()

    def _append_prep_device(self, item: dict[str, Any]) -> None:
        """
        Summary:
            現行機確認ブロックを1件追加します。
        Args:
            item: dict[str, Any] - 現行機データ辞書。
        Returns:
            None - 戻り値なし。
        """
        block = _FwsPrepDeviceBlock(
            self._frm_prep_devices,
            data=item,
            on_change=self._on_prep_lists_change,
            on_delete=self._on_delete_prep_device,
        )
        self._prep_device_rows.append(block)

    def _relayout_prep_devices(self) -> None:
        """
        Summary:
            現行機確認ブロックの配置順と丸数字見出しを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, block in enumerate(self._prep_device_rows):
            block.set_index(idx)
            block.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 3))

    def _rebuild_prep_spares(self, items: list[dict[str, Any]]) -> None:
        """
        Summary:
            予備機確認行リストを再構築します。
        Args:
            items: list[dict[str, Any]] - 復元する予備機データリスト。
        Returns:
            None - 戻り値なし。
        """
        for row in self._prep_spare_rows:
            row.destroy()
        self._prep_spare_rows.clear()
        for item in items:
            self._append_prep_spare(item)
        self._relayout_prep_spares()

    def _append_prep_spare(self, item: dict[str, Any]) -> None:
        """
        Summary:
            予備機確認行を1件追加します。
        Args:
            item: dict[str, Any] - 予備機データ辞書。
        Returns:
            None - 戻り値なし。
        """
        row = _FwsPrepSpareRow(
            self._frm_prep_spares,
            data=item,
            on_change=self._on_prep_lists_change,
            on_delete=self._on_delete_prep_spare,
        )
        self._prep_spare_rows.append(row)

    def _relayout_prep_spares(self) -> None:
        """
        Summary:
            予備機確認行の配置順と丸数字ラベルを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row in enumerate(self._prep_spare_rows):
            row.set_index(idx)
            row.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 2))

    def _rebuild_led_devices(self, items: list[dict[str, Any]]) -> None:
        """
        Summary:
            LED確認機器ブロックリストを再構築します。
        Args:
            items: list[dict[str, Any]] - 復元するLED確認機器データリスト。
        Returns:
            None - 戻り値なし。
        """
        for block in self._led_device_blocks:
            block.destroy()
        self._led_device_blocks.clear()
        for idx, item in enumerate(items):
            block = _FwsLedDeviceBlock(
                self._frm_led_devices,
                data=item,
                index=idx,
                event_scope=self.SCOPE_CHECKSHEET_FILES,
                on_change=self._on_led_lists_change,
            )
            block.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 4))
            self._led_device_blocks.append(block)
        self._sync_folder_file_lists_disabled()

    def _build_entry_report_text(self) -> str:
        """
        Summary:
            宿舎前到着・入局チェック状態とビル名から入局連絡報告文を生成します。
        Args:
            なし
        Returns:
            str - 生成された入局連絡報告文（両方未チェック時は空文字）。
        """
        arrived: bool = bool(self._var_arrived_lodging.get())
        entered: bool = bool(self._var_entered_building.get())
        building_name: str = self._card_context.providers.building_name_provider().strip()
        if arrived and entered:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_BOTH
            ).format(building_name=building_name)
        if arrived:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_ARRIVED
            ).format(building_name=building_name)
        if entered:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_ENTERED
            ).format(building_name=building_name)
        return ""

    def _format_numbered_values(self, items: list[tuple[str, str]]) -> str:
        """
        Summary:
            (丸数字, 値) ペア列を全角スペースインデント付き1行へ整形します。
        Args:
            items: list[tuple[str, str]] - 丸数字と値のペアリスト。
        Returns:
            str - 整形済み文字列。
        """
        if not items:
            return ""
        return "　" + " ".join(f"{mark}{val}" for mark, val in items)

    def _build_prep_report_text(self) -> str:
        """
        Summary:
            現行機・予備機確認リストの現在値から v1 同形式の対象機器報告文を生成します。
        Args:
            なし
        Returns:
            str - 整形済み対象機器報告文。
        """
        intro_line: str = (
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_INTRO_LED
            )
            if bool(self._var_need_led.get())
            else fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_INTRO_NO_LED
            )
        )
        racks: list[tuple[str, str]] = []
        hostnames: list[tuple[str, str]] = []
        serials: list[tuple[str, str]] = []
        parts_by_name: dict[str, list[tuple[str, str]]] = {}
        part_fallback: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_PART_FALLBACK
        )

        for idx, block in enumerate(self._prep_device_rows):
            device: dict[str, Any] = block.get_data()
            mark: str = fws_view_timeline_card_chat_template_base.format_circled_index(idx)
            racks.append((mark, str(device["rack_name"]).strip()))
            hostnames.append((mark, str(device["hostname"]).strip()))
            serials.append((mark, str(device["serial_number"]).strip()))
            for part in device["parts"]:
                p_name: str = str(part.get("part_name", "")).strip()
                p_serial: str = str(part.get("serial_number", "")).strip()
                if not p_name and not p_serial:
                    continue
                parts_by_name.setdefault(p_name or part_fallback, []).append((mark, p_serial))

        valid_spares: list[dict[str, str]] = [
            data
            for row in self._prep_spare_rows
            if (data := row.get_data())["rm_number"] or data["serial_number"]
        ]
        spare_rms: list[tuple[str, str]] = []
        spare_serials: list[tuple[str, str]] = []
        for idx, spare in enumerate(valid_spares):
            mark = fws_view_timeline_card_chat_template_base.format_circled_index(idx)
            spare_rms.append((mark, spare["rm_number"]))
            spare_serials.append((mark, spare["serial_number"]))

        lines: list[str] = [
            intro_line,
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_CURRENT_HEADER
            ),
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_RACK_LABEL
            ),
        ]
        if racks:
            lines.append(self._format_numbered_values(racks))
        lines.append(
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_HOSTNAME_LABEL
            )
        )
        if hostnames:
            lines.append(self._format_numbered_values(hostnames))
        lines.append(
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_SERIAL_LABEL
            )
        )
        if serials:
            lines.append(self._format_numbered_values(serials))
        if parts_by_name:
            lines.append(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_PARTS_SERIAL_LABEL
                )
            )
            for part_name, entries in parts_by_name.items():
                entries_str: str = " ".join(f"{mark}{val}" for mark, val in entries)
                lines.append(f"　{part_name}:{entries_str}")

        if valid_spares:
            lines.extend([
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_SPARE_HEADER
                ),
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_SPARE_RM_LABEL
                ),
                self._format_numbered_values(spare_rms),
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_SPARE_SERIAL_LABEL
                ),
                self._format_numbered_values(spare_serials),
            ])
        return "\n".join(lines)

    def _build_led_report_text(self) -> str:
        """
        Summary:
            LED確認機器ブロックの現在値から v1 同形式のLED情報報告文を生成します。
        Args:
            なし
        Returns:
            str - 整形済みLED情報報告文。
        """
        host_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_LED_REPORT_HOST_LABEL
        )
        status_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_LED_REPORT_STATUS_LABEL
        )
        lines: list[str] = []
        for idx, block in enumerate(self._led_device_blocks):
            device: dict[str, Any] = block.get_data()
            mark: str = fws_view_timeline_card_chat_template_base.format_circled_index(idx)
            lines.append(host_label)
            lines.append(f"　{mark}{str(device['hostname']).strip()}")
            lines.append(status_label)
            for row in device["led_rows"]:
                start_no: str = str(row.get("start_no", "")).strip()
                end_no: str = str(row.get("end_no", "")).strip()
                if not start_no and not end_no:
                    continue
                no_part: str = f"{start_no}~{end_no}" if (start_no and end_no) else (start_no or end_no)
                led_name: str = str(row.get("led_name", "")).strip()
                led_status: str = str(row.get("led_status", "")).strip()
                lines.append(f"　{no_part} {led_name}  {led_status}".rstrip())
        return "\n".join(lines)

    def _on_entry_check_toggle(self) -> None:
        """
        Summary:
            宿舎前到着／入局チェック切替時に入局連絡報告文を再生成して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._txt_entry_report.set_text(self._build_entry_report_text())
        self._notify_state_change()

    def _on_entry_done_change(self, done: bool) -> None:
        """
        Summary:
            入局連絡完了チェック変更時に状態通知と完了メモ追記を実行します。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
        if done and not self._is_restoring:
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_ENTRY_DONE_MEMO
                )
            )

    def _on_pre_meeting_done_change(self, _done: bool) -> None:
        """
        Summary:
            事前打ち合わせ完了チェック変更時に状態変更を通知します（確認専用・メモ追記なし）。
        Args:
            _done: bool - 完了状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_need_led_toggle(self) -> None:
        """
        Summary:
            事前LED確認要否チェック切替時に表示切替と対象機器報告文再生成を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sync_led_visibility()
        self._txt_prep_report.set_text(self._build_prep_report_text())
        fws_gui_util_style.apply_widget_theme(self._sec_prep)
        self._sync_folder_file_lists_disabled()
        self._notify_state_change()

    def _on_prep_generate_click(self) -> None:
        """
        Summary:
            左ペインの機器・オンサイト予備品を取り込んで対象機器報告文を自動生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        devices: list[dict[str, Any]] = [
            {
                "rack_name": str(device.get("rack_name", "")).strip(),
                "hostname": str(device.get("hostname", "")).strip(),
                "model_name": str(device.get("model_name", "")).strip(),
                "serial_number": str(device.get("serial_number", "")).strip(),
                "parts": [
                    {
                        "part_name": str(part.get("part_name", "")).strip(),
                        "serial_number": str(part.get("serial_number", "")).strip(),
                    }
                    for part in device.get("planned_parts", [])
                    if str(part.get("part_name", "")).strip()
                    or str(part.get("serial_number", "")).strip()
                ],
            }
            for device in self._card_context.providers.device_provider()
        ]
        spares: list[dict[str, Any]] = [
            {
                "rm_number": str(spare.get("rm_number", "")).strip(),
                "serial_number": str(spare.get("serial_number", "")).strip(),
            }
            for spare in self._card_context.providers.onsite_spare_provider()
            if str(spare.get("rm_number", "")).strip()
            or str(spare.get("serial_number", "")).strip()
        ]
        self._rebuild_prep_devices(devices)
        self._rebuild_prep_spares(spares)
        self._txt_prep_report.set_text(self._build_prep_report_text())
        fws_gui_util_style.apply_widget_theme(self._sec_prep)
        self._notify_state_change()

    def _on_add_prep_device_click(self) -> None:
        """
        Summary:
            現行機確認ブロックを1件追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_prep_device(
            {"rack_name": "", "hostname": "", "model_name": "", "serial_number": "", "parts": []}
        )
        self._relayout_prep_devices()
        fws_gui_util_style.apply_widget_theme(self._frm_prep_devices)
        self._on_prep_lists_change()

    def _on_delete_prep_device(self, block: "_FwsPrepDeviceBlock") -> None:
        """
        Summary:
            指定の現行機確認ブロックを削除します。
        Args:
            block: _FwsPrepDeviceBlock - 削除対象ブロック。
        Returns:
            None - 戻り値なし。
        """
        self._prep_device_rows.remove(block)
        block.destroy()
        self._relayout_prep_devices()
        self._on_prep_lists_change()

    def _on_add_prep_spare_click(self) -> None:
        """
        Summary:
            予備機確認行を1件追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_prep_spare({"rm_number": "", "serial_number": ""})
        self._relayout_prep_spares()
        fws_gui_util_style.apply_widget_theme(self._frm_prep_spares)
        self._on_prep_lists_change()

    def _on_delete_prep_spare(self, row: "_FwsPrepSpareRow") -> None:
        """
        Summary:
            指定の予備機確認行を削除します。
        Args:
            row: _FwsPrepSpareRow - 削除対象行。
        Returns:
            None - 戻り値なし。
        """
        self._prep_spare_rows.remove(row)
        row.destroy()
        self._relayout_prep_spares()
        self._on_prep_lists_change()

    def _on_led_generate_click(self) -> None:
        """
        Summary:
            現行機確認リストから LED 確認箇所ブロックとチェックシートパスを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        led_items: list[dict[str, Any]] = []
        for block in self._prep_device_rows:
            device: dict[str, Any] = block.get_data()
            model_name: str = str(device["model_name"]).strip()
            led_items.append(
                {
                    "hostname": str(device["hostname"]).strip(),
                    "model_name": model_name,
                    "checksheet_path": self._card_context.providers.checksheet_path_resolver(
                        model_name
                    ),
                    "led_rows": [],
                }
            )
        self._rebuild_led_devices(led_items)
        self._txt_led_report.set_text(self._build_led_report_text())
        fws_gui_util_style.apply_widget_theme(self._frm_led_area)
        self._sync_folder_file_lists_disabled()
        self._notify_state_change()

    def _on_prep_lists_change(self) -> None:
        """
        Summary:
            現行機／予備機リスト編集時に対象機器報告文を再生成して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_restoring:
            return
        self._txt_prep_report.set_text(self._build_prep_report_text())
        self._notify_state_change()

    def _on_led_lists_change(self) -> None:
        """
        Summary:
            LED確認明細編集時にLED情報報告文を再生成して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_restoring:
            return
        self._txt_led_report.set_text(self._build_led_report_text())
        self._notify_state_change()

    def _on_prep_lock_change(self, _skipped: bool) -> None:
        """
        Summary:
            事前準備セクションのスキップ切替時にファイル一覧ロック状態を同期して通知します。
        Args:
            _skipped: bool - スキップ状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._sync_folder_file_lists_disabled()
        self._notify_state_change()

    def _on_prep_done_change(self, done: bool) -> None:
        """
        Summary:
            事前準備完了チェック変更時にロック同期・状態通知・メモ追記を実行します。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._sync_folder_file_lists_disabled()
        self._notify_state_change()
        if done and not self._is_restoring:
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PREP_DONE_MEMO
                )
            )

    def _on_section_skip_change(self, _skipped: bool) -> None:
        """
        Summary:
            スキップ状態切替時に状態変更を通知します。
        Args:
            _skipped: bool - スキップ状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_input_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力欄確定時にカード状態変更を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
    #endregion


class _FwsPrepDeviceBlock(ttk.Frame):
    """
    Summary:
        事前準備「現行機確認」の1機器分入力ブロッククラス。
    Description:
        ラック・ホスト名・機種名・筐体S/Nと、交換予定パーツ簡易行リストを保持します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsPrepDeviceBlock"], None],
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            現行機確認ブロックを初期化します。
        Args:
            parent: tk.Misc - 配置先の親フレーム。
            data: dict[str, Any] - 初期機器データ辞書。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            style: str - フレームスタイル。
            padding: Any - 内側余白。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsPrepDeviceBlock"], None] = on_delete
        """Callable - 削除コールバック"""
        self._part_rows: list[_FwsPrepPartRow] = []
        """list[_FwsPrepPartRow] - 交換予定パーツ行リスト"""
        self._lbl_title: ttk.Label
        """ttk.Label - 機器番号見出しラベル"""
        self._btn_delete: ttk.Button
        """ttk.Button - 機器削除ボタン"""
        self._ent_rack: ttk.Entry
        """ttk.Entry - ラック名入力欄"""
        self._ent_host: ttk.Entry
        """ttk.Entry - ホスト名入力欄"""
        self._ent_model: ttk.Entry
        """ttk.Entry - 機種名入力欄"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - 筐体S/N入力欄"""
        self._btn_add_part: ttk.Button
        """ttk.Button - パーツ行追加ボタン"""
        self._frm_parts: ttk.Frame
        """ttk.Frame - パーツ行配置コンテナ"""

        self._create_widgets()
        self._bind_events()
        self._set_data(data)

    def _create_widgets(self) -> None:
        """
        Summary:
            現行機基本属性入力欄と交換予定パーツ行コンテナを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.columnconfigure(0, weight=1)
        frm_header.grid(row=0, column=0, columnspan=4, sticky=tk.EW, pady=(0, 2))
        self._lbl_title = ttk.Label(frm_header, text="①")
        self._lbl_title.grid(row=0, column=0, sticky=tk.W)
        self._btn_delete = ttk.Button(frm_header, text="削除", width=5)
        self._btn_delete.grid(row=0, column=1)

        ttk.Label(self, text="ラック").grid(row=1, column=0, sticky=tk.W, padx=(0, 4))
        self._ent_rack = ttk.Entry(self, width=1)
        self._ent_rack.grid(row=1, column=1, sticky=tk.EW, padx=(0, 6), pady=(0, 2))
        ttk.Label(self, text="ホスト名").grid(row=1, column=2, sticky=tk.W, padx=(0, 4))
        self._ent_host = ttk.Entry(self, width=1)
        self._ent_host.grid(row=1, column=3, sticky=tk.EW, pady=(0, 2))

        ttk.Label(self, text="機種名").grid(row=2, column=0, sticky=tk.W, padx=(0, 4))
        self._ent_model = ttk.Entry(self, width=1)
        self._ent_model.grid(row=2, column=1, sticky=tk.EW, padx=(0, 6), pady=(0, 2))
        ttk.Label(self, text="筐体S/N").grid(row=2, column=2, sticky=tk.W, padx=(0, 4))
        self._ent_serial = ttk.Entry(self, width=1)
        self._ent_serial.grid(row=2, column=3, sticky=tk.EW, pady=(0, 2))

        frm_parts_header: ttk.Frame = ttk.Frame(self)
        frm_parts_header.columnconfigure(0, weight=1)
        frm_parts_header.grid(row=3, column=0, columnspan=4, sticky=tk.EW, pady=(2, 1))
        ttk.Label(frm_parts_header, text="交換予定パーツ").grid(row=0, column=0, sticky=tk.W)
        self._btn_add_part = ttk.Button(frm_parts_header, text="＋パーツ")
        self._btn_add_part.grid(row=0, column=1)

        self._frm_parts = ttk.Frame(self)
        self._frm_parts.columnconfigure(0, weight=1)
        self._frm_parts.grid(row=4, column=0, columnspan=4, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            削除・パーツ追加および各入力欄のイベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._btn_add_part.configure(command=self._on_add_part_click)
        for ent in (self._ent_rack, self._ent_host, self._ent_model, self._ent_serial):
            ent.bind("<FocusOut>", self._on_field_change, add="+")
            ent.bind("<Return>", self._on_field_change, add="+")
    #endregion

    #region Public Methods
    def set_index(self, index: int) -> None:
        """
        Summary:
            機器見出しの丸数字ラベルを更新します。
        Args:
            index: int - 0始まり連番。
        Returns:
            None - 戻り値なし。
        """
        self._lbl_title.configure(
            text=fws_view_timeline_card_chat_template_base.format_circled_index(index)
        )

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            現在入力値を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 現行機データ辞書。
        """
        return {
            "rack_name": self._ent_rack.get().strip(),
            "hostname": self._ent_host.get().strip(),
            "model_name": self._ent_model.get().strip(),
            "serial_number": self._ent_serial.get().strip(),
            "parts": [row.get_data() for row in self._part_rows],
        }
    #endregion

    #region Private Methods
    def _set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            初期辞書データを各入力欄とパーツ行へ反映します。
        Args:
            data: dict[str, Any] - 初期機器データ辞書。
        Returns:
            None - 戻り値なし。
        """
        for ent, key in (
            (self._ent_rack, "rack_name"),
            (self._ent_host, "hostname"),
            (self._ent_model, "model_name"),
            (self._ent_serial, "serial_number"),
        ):
            ent.delete(0, tk.END)
            ent.insert(0, str(data.get(key, "")))
        raw_parts: Any = data.get("parts", [])
        if isinstance(raw_parts, list):
            for part in raw_parts:
                if isinstance(part, dict):
                    self._append_part_row(part)
        self._relayout_parts()

    def _append_part_row(self, part_data: dict[str, Any]) -> None:
        """
        Summary:
            交換予定パーツ行を1件追加します。
        Args:
            part_data: dict[str, Any] - パーツデータ辞書。
        Returns:
            None - 戻り値なし。
        """
        row = _FwsPrepPartRow(
            self._frm_parts,
            data=part_data,
            on_change=self._on_change,
            on_delete=self._on_delete_part,
        )
        self._part_rows.append(row)

    def _relayout_parts(self) -> None:
        """
        Summary:
            パーツ行の配置を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row in enumerate(self._part_rows):
            row.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 1))

    def _on_add_part_click(self) -> None:
        """
        Summary:
            交換予定パーツ行を1件追加して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_part_row({"part_name": "", "serial_number": ""})
        self._relayout_parts()
        self._on_change()

    def _on_delete_part(self, row: "_FwsPrepPartRow") -> None:
        """
        Summary:
            指定のパーツ行を削除して通知します。
        Args:
            row: _FwsPrepPartRow - 削除対象行。
        Returns:
            None - 戻り値なし。
        """
        self._part_rows.remove(row)
        row.destroy()
        self._relayout_parts()
        self._on_change()

    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に親カードへ変更通知を行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsPrepPartRow(ttk.Frame):
    """
    Summary:
        現行機確認ブロック内の交換予定パーツ1行クラス。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsPrepPartRow"], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            パーツ行を初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - パーツ初期データ辞書。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsPrepPartRow"], None] = on_delete
        """Callable - 削除コールバック"""
        self._ent_part_name: ttk.Entry
        """ttk.Entry - パーツ名入力欄"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - パーツシリアル入力欄"""
        self._btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self.columnconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)
        ttk.Label(self, text="パーツ").grid(row=0, column=0, padx=(0, 3))
        self._ent_part_name = ttk.Entry(self, width=1)
        self._ent_part_name.grid(row=0, column=1, sticky=tk.EW, padx=(0, 4))
        ttk.Label(self, text="S/N").grid(row=0, column=2, padx=(0, 3))
        self._ent_serial = ttk.Entry(self, width=1)
        self._ent_serial.grid(row=0, column=3, sticky=tk.EW, padx=(0, 4))
        self._btn_delete = ttk.Button(self, text="削除", width=5)
        self._btn_delete.grid(row=0, column=4)

        self._ent_part_name.insert(0, str(data.get("part_name", "")))
        self._ent_serial.insert(0, str(data.get("serial_number", "")))
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._ent_part_name.bind("<FocusOut>", self._on_field_change, add="+")
        self._ent_serial.bind("<FocusOut>", self._on_field_change, add="+")
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, str]:
        """
        Summary:
            パーツ行の現在入力値を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - part_name と serial_number の辞書。
        """
        return {
            "part_name": self._ent_part_name.get().strip(),
            "serial_number": self._ent_serial.get().strip(),
        }
    #endregion

    #region Private Methods
    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に親へ変更通知を行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsPrepSpareRow(ttk.Frame):
    """
    Summary:
        事前準備「予備機確認」の1行クラス（背番号・シリアル・削除）。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsPrepSpareRow"], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            予備機確認行を初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - 予備機初期データ辞書。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsPrepSpareRow"], None] = on_delete
        """Callable - 削除コールバック"""
        self._lbl_index: ttk.Label
        """ttk.Label - 丸数字ラベル"""
        self._ent_rm: ttk.Entry
        """ttk.Entry - 背番号入力欄"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - シリアル入力欄"""
        self._btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self.columnconfigure(2, weight=1)
        self.columnconfigure(4, weight=1)
        self._lbl_index = ttk.Label(self, text="①", width=3)
        self._lbl_index.grid(row=0, column=0, sticky=tk.W)
        ttk.Label(self, text="背番号").grid(row=0, column=1, padx=(0, 3))
        self._ent_rm = ttk.Entry(self, width=1)
        self._ent_rm.grid(row=0, column=2, sticky=tk.EW, padx=(0, 4))
        ttk.Label(self, text="シリアル").grid(row=0, column=3, padx=(0, 3))
        self._ent_serial = ttk.Entry(self, width=1)
        self._ent_serial.grid(row=0, column=4, sticky=tk.EW, padx=(0, 4))
        self._btn_delete = ttk.Button(self, text="削除", width=5)
        self._btn_delete.grid(row=0, column=5)

        self._ent_rm.insert(0, str(data.get("rm_number", "")))
        self._ent_serial.insert(0, str(data.get("serial_number", "")))
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._ent_rm.bind("<FocusOut>", self._on_field_change, add="+")
        self._ent_serial.bind("<FocusOut>", self._on_field_change, add="+")
    #endregion

    #region Public Methods
    def set_index(self, index: int) -> None:
        """
        Summary:
            丸数字ラベルを更新します。
        Args:
            index: int - 0始まり連番。
        Returns:
            None - 戻り値なし。
        """
        self._lbl_index.configure(
            text=fws_view_timeline_card_chat_template_base.format_circled_index(index)
        )

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            予備機行の現在入力値を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - rm_number と serial_number の辞書。
        """
        return {
            "rm_number": self._ent_rm.get().strip(),
            "serial_number": self._ent_serial.get().strip(),
        }
    #endregion

    #region Private Methods
    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に親カードへ変更通知を行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsLedDeviceBlock(ttk.Frame):
    """
    Summary:
        LED確認箇所の1機器分ブロック（ホスト名・チェックシートファイル一覧・LED明細行）クラス。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        index: int,
        event_scope: str,
        on_change: Callable[[], None],
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            LED確認機器ブロックを初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - 初期データ辞書。
            index: int - 0始まり連番。
            event_scope: str - FwsFolderFileList へ付与するイベントスコープ名。
            on_change: Callable[[], None] - 変更通知コールバック。
            style: str - フレームスタイル。
            padding: Any - 内側余白。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._model_name: str = str(data.get("model_name", "")).strip()
        """str - 機種名"""
        self._checksheet_path: str = str(data.get("checksheet_path", "")).strip()
        """str - 解決済みチェックシートフォルダパス"""
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._led_rows: list[_FwsLedItemRow] = []
        """list[_FwsLedItemRow] - LED明細行リスト"""
        self._ent_hostname: ttk.Entry
        """ttk.Entry - ホスト名入力欄"""
        self._fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList
        """FwsFolderFileList - チェックシートフォルダ内ファイル一覧"""
        self._btn_add_row: ttk.Button
        """ttk.Button - LED明細行追加ボタン"""
        self._frm_rows: ttk.Frame
        """ttk.Frame - LED明細行配置コンテナ"""

        self.columnconfigure(1, weight=1)
        mark: str = fws_view_timeline_card_chat_template_base.format_circled_index(index)
        ttk.Label(self, text=f"{mark} ホスト名").grid(row=0, column=0, sticky=tk.W, padx=(0, 6))
        self._ent_hostname = ttk.Entry(self, width=1)
        self._ent_hostname.insert(0, str(data.get("hostname", "")))
        self._ent_hostname.grid(row=0, column=1, sticky=tk.EW, pady=(0, 2))
        self._ent_hostname.bind("<FocusOut>", self._on_field_change, add="+")

        ttk.Label(
            self,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_CHECKSHEET_LABEL
            ),
        ).grid(row=1, column=0, sticky=tk.NW, padx=(0, 6))
        self._fws_folder_file_list_obj = fws_gui_wgt_folder_file_list.FwsFolderFileList(
            self,
            folder_path=self._checksheet_path,
            height=3,
            event_scope=event_scope,
        )
        self._fws_folder_file_list_obj.grid(row=1, column=1, sticky=tk.EW, pady=(0, 3))

        frm_row_bar: ttk.Frame = ttk.Frame(self)
        frm_row_bar.columnconfigure(0, weight=1)
        frm_row_bar.grid(row=2, column=0, columnspan=2, sticky=tk.EW, pady=(0, 1))
        ttk.Label(
            frm_row_bar,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_LED_ITEM_GRID_TITLE
            ),
        ).grid(row=0, column=0, sticky=tk.W)
        self._btn_add_row = ttk.Button(frm_row_bar, text="＋行追加")
        self._btn_add_row.grid(row=0, column=1)
        self._btn_add_row.configure(command=self._on_add_row_click)

        self._frm_rows = ttk.Frame(self)
        self._frm_rows.columnconfigure(0, weight=1)
        self._frm_rows.grid(row=3, column=0, columnspan=2, sticky=tk.EW)

        raw_rows: Any = data.get("led_rows", [])
        if isinstance(raw_rows, list):
            for row_data in raw_rows:
                if isinstance(row_data, dict):
                    self._append_led_row(row_data)
        self._relayout_rows()
    #endregion

    #region Public Methods
    def set_file_list_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            チェックシートファイル一覧の活性・非活性状態を同期します。
        Args:
            is_disabled: bool - 非活性にする場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._fws_folder_file_list_obj.set_disabled(is_disabled)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            LED確認機器ブロックの現在データを返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - hostname/model_name/checksheet_path/led_rows を含む辞書。
        """
        return {
            "hostname": self._ent_hostname.get().strip(),
            "model_name": self._model_name,
            "checksheet_path": self._checksheet_path,
            "led_rows": [row.get_data() for row in self._led_rows],
        }
    #endregion

    #region Private Methods
    def _append_led_row(self, row_data: dict[str, Any]) -> None:
        """
        Summary:
            LED明細行を1件追加します。
        Args:
            row_data: dict[str, Any] - 初期行データ辞書。
        Returns:
            None - 戻り値なし。
        """
        row = _FwsLedItemRow(
            self._frm_rows,
            data=row_data,
            on_change=self._on_change,
            on_delete=self._on_delete_row,
        )
        self._led_rows.append(row)

    def _relayout_rows(self) -> None:
        """
        Summary:
            LED明細行の配置を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row in enumerate(self._led_rows):
            row.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 1))

    def _on_add_row_click(self) -> None:
        """
        Summary:
            LED明細行を1件追加して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_led_row({"start_no": "", "end_no": "", "led_name": "", "led_status": ""})
        self._relayout_rows()
        self._on_change()

    def _on_delete_row(self, row: "_FwsLedItemRow") -> None:
        """
        Summary:
            指定のLED明細行を削除して通知します。
        Args:
            row: _FwsLedItemRow - 削除対象行。
        Returns:
            None - 戻り値なし。
        """
        self._led_rows.remove(row)
        row.destroy()
        self._relayout_rows()
        self._on_change()

    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            ホスト名確定時に親へ変更通知を行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion


class _FwsLedItemRow(ttk.Frame):
    """
    Summary:
        LED確認明細の1行クラス（開始No・終了No・名称・状態・削除）。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        data: dict[str, Any],
        on_change: Callable[[], None],
        on_delete: Callable[["_FwsLedItemRow"], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            LED明細行を初期化します。
        Args:
            parent: tk.Misc - 親フレーム。
            data: dict[str, Any] - 初期行データ辞書。
            on_change: Callable[[], None] - 変更通知コールバック。
            on_delete: Callable - 削除コールバック。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_delete: Callable[["_FwsLedItemRow"], None] = on_delete
        """Callable - 削除コールバック"""
        self._ent_start: ttk.Entry
        """ttk.Entry - 開始No入力欄"""
        self._ent_end: ttk.Entry
        """ttk.Entry - 終了No入力欄"""
        self._ent_name: ttk.Entry
        """ttk.Entry - 名称入力欄"""
        self._ent_status: ttk.Entry
        """ttk.Entry - 状態入力欄"""
        self._btn_delete: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=2)
        self.columnconfigure(3, weight=2)
        self._ent_start = ttk.Entry(self, width=1)
        self._ent_end = ttk.Entry(self, width=1)
        self._ent_name = ttk.Entry(self, width=1)
        self._ent_status = ttk.Entry(self, width=1)
        self._btn_delete = ttk.Button(self, text="削除", width=5)
        self._ent_start.grid(row=0, column=0, sticky=tk.EW, padx=(0, 2))
        self._ent_end.grid(row=0, column=1, sticky=tk.EW, padx=(0, 2))
        self._ent_name.grid(row=0, column=2, sticky=tk.EW, padx=(0, 2))
        self._ent_status.grid(row=0, column=3, sticky=tk.EW, padx=(0, 2))
        self._btn_delete.grid(row=0, column=4)

        for ent, key in (
            (self._ent_start, "start_no"),
            (self._ent_end, "end_no"),
            (self._ent_name, "led_name"),
            (self._ent_status, "led_status"),
        ):
            ent.insert(0, str(data.get(key, "")))
            ent.bind("<FocusOut>", self._on_field_change, add="+")
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, str]:
        """
        Summary:
            LED明細行の現在入力値を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - start_no/end_no/led_name/led_status を含む辞書。
        """
        return {
            "start_no": self._ent_start.get().strip(),
            "end_no": self._ent_end.get().strip(),
            "led_name": self._ent_name.get().strip(),
            "led_status": self._ent_status.get().strip(),
        }
    #endregion

    #region Private Methods
    def _on_field_change(self, _event: Any = None) -> None:
        """
        Summary:
            入力確定時に親へ変更通知を行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()
    #endregion
#endregion
