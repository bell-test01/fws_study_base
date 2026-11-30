"""
Summary:
    現地対応_v2（T0013）タスクカード本体モジュール。
Description:
    T0013「現地対応_v2」タスクカード用の本体クラスを定義します。
    事前準備セクション（見出しスキップ、事前LED確認要否チェック、連動表示される複数行ホスト名・機種名選択テーブル、
    作業内容生成ボタン、生成された現行機確認・予備機確認ブロック群、および報告内容生成ボタン・報告テキスト）を
    構築・状態管理します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.tkinter.util import fws_util_lib_style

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
        FwsViewTimelineCardChatTemplateBase を継承した段階開発用のカード本体クラスです。
        事前準備（onsite_prep）セクションの見出しスキップ、事前LED確認要否チェックボックス、
        連動表示される事前LED確認対象機器テーブル、作業内容生成ボタン、現行機・予備機確認ブロック群、
        および報告内容生成ボタン・報告テキストエリアを構築・状態管理します。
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
            基底クラスを初期化し、状態データ辞書・項目コンテキストおよび動的部品参照を保持します。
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
        self._is_prep_generated: bool = False
        """bool - 事前準備作業内容生成済みフラグ"""
        self._is_led_generated: bool = False
        """bool - LED確認箇所生成済みフラグ"""
        self._frm_entry_report_bar: ttk.Frame
        """ttk.Frame - 入局連絡報告内容生成ボタン配置バーフレーム"""
        self._btn_entry_report_generate: ttk.Button
        """ttk.Button - 入局連絡報告内容生成ボタン"""
        self.part_entry_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 入局連絡報告内容テキストパーツ"""
        self.chk_entry_report_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 入局連絡報告完了メモ転記チェックボックス"""
        self._frm_prep_generate_bar: ttk.Frame
        """ttk.Frame - 事前準備作業内容生成ボタン配置バーフレーム"""
        self._btn_prep_generate: ttk.Button
        """ttk.Button - 事前準備作業内容生成ボタン"""
        self._frm_prep_generated: ttk.Frame
        """ttk.Frame - 事前準備生成後表示エリアコンテナフレーム"""
        self.part_prep_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList - 生成済み機器明細ブロックリスト"""
        self.part_prep_spares: fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList - 生成済み予備品明細ブロックリスト"""
        self._frm_prep_report_bar: ttk.Frame
        """ttk.Frame - 対象機器情報の報告内容生成ボタン配置バーフレーム"""
        self._btn_prep_report_generate: ttk.Button
        """ttk.Button - 対象機器情報の報告内容生成ボタン"""
        self._frm_prep_report: ttk.Frame
        """ttk.Frame - 対象機器情報の報告内容テキスト表示エリアコンテナフレーム"""
        self.part_prep_report_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 事前準備報告内容テキストパーツ"""
        self.chk_prep_report_done: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 事前準備報告完了メモ転記チェックボックス"""
        self._frm_prep_led_area: ttk.Frame
        """ttk.Frame - 事前LED確認エリアコンテナフレーム"""
        self.tbl_led_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedDeviceTable
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedDeviceTable - 事前LED確認対象機器複数行テーブル"""
        self._frm_led_generate_bar: ttk.Frame
        """ttk.Frame - LED確認箇所生成ボタン配置バーフレーム"""
        self._btn_led_generate: ttk.Button
        """ttk.Button - LED確認箇所生成ボタン"""
        self._frm_led_generated: ttk.Frame
        """ttk.Frame - LED確認箇所生成後表示エリアコンテナフレーム"""
        self.part_led_check_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList - 生成済みLED確認箇所ブロックリスト"""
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
    def build_ui(self) -> None:
        """
        Summary:
            現地対応_v2カードのUIを構築・配置します。
        Description:
            入局連絡セクション（onsite_entry）および事前準備セクション（onsite_prep）を
            この順で構築・配置し、保存済み状態の復元と表示連動を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_onsite_entry_section()
        self._build_onsite_prep_section()

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン機器情報変更時にホスト名候補・機種名表示・チェックシート表示を最新化します。
        Description:
            tbl_led_devices の refresh_from_devices() と part_led_check_devices の refresh_checksheets() を
            呼び出して表示を同期し、現在テーマを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.tbl_led_devices.refresh_from_devices()
        self.part_led_check_devices.refresh_checksheets()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _build_onsite_entry_section(self) -> None:
        """
        Summary:
            入局連絡セクション（onsite_entry）を構築・配置します。
        Description:
            「入局連絡」見出しスキップ、「宿舎前到着した？」チェックボックス、「入局した？」チェックボックス、
            「報告内容生成:入局連絡」ボタン、報告内容複数行テキスト、および「入局連絡報告を完了した。」メモ転記
            チェックボックスを配置し、保存済み状態復元およびスキップ連動を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_entry: str = "onsite_entry"
        frm_sec: ttk.Frame = self._create_section(sec_entry)
        self._add_header_skip(sec_entry, "is_skip", "入局連絡")
        self._add_checkbox(sec_entry, "arrived_lodging", "宿舎前到着した？")
        self._add_checkbox(sec_entry, "entered_building", "入局した？")

        self._frm_entry_report_bar = ttk.Frame(frm_sec)
        self._frm_entry_report_bar.pack(fill=tk.X, padx=(30, 0), pady=(2, 2))
        self._btn_entry_report_generate = ttk.Button(
            self._frm_entry_report_bar,
            text="報告内容生成:入局連絡",
            command=self._on_entry_report_generate_click,
        )
        self._btn_entry_report_generate.pack(side=tk.LEFT)

        self.part_entry_report_text = self._add_text(
            sec_entry,
            "entry_report_text",
            default_value="",
            height=4,
        )
        self.chk_entry_report_done = self._add_checkbox(  # type: ignore[assignment]
            sec_entry,
            "is_entry_report_done",
            "入局連絡報告を完了した。",
            memo_template="[時刻] 入局完了",
        )
        self._finalize_section(sec_entry)

    def _build_onsite_prep_section(self) -> None:
        """
        Summary:
            事前準備セクション（onsite_prep）を構築・配置します。
        Description:
            「事前準備」見出しスキップ、「事前LED確認が必要？」チェックボックス、「作業内容生成」ボタン、
            生成済み現行機・予備機確認ブロック群、「報告内容生成:対象機器情報」ボタン・報告内容テキスト、
            事前LED確認エリア（ホスト名・機種名テーブル、LED確認箇所生成ボタン、LED確認箇所ブロック群、
            「報告内容生成:LED情報」ボタン・報告内容テキスト）、および「事前準備報告を完了した」チェックボックスを
            配置し、保存済み状態の復元と表示連動を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_prep: str = "onsite_prep"
        frm_sec: ttk.Frame = self._create_section(sec_prep)
        self._add_header_skip(sec_prep, "is_skip", "事前準備")
        self._add_checkbox(sec_prep, "need_led", "事前LED確認が必要？")

        self._frm_prep_generate_bar = ttk.Frame(frm_sec)
        self._frm_prep_generate_bar.pack(fill=tk.X, padx=(15, 0), pady=(2, 2))
        self._btn_prep_generate = ttk.Button(
            self._frm_prep_generate_bar,
            text="作業内容生成",
            command=self._on_prep_generate_click,
        )
        self._btn_prep_generate.pack(side=tk.LEFT)

        self._frm_prep_generated = ttk.Frame(frm_sec)
        self._add_label(
            sec_prep,
            "・現行機確認",
            container=self._frm_prep_generated,
        )
        self.part_prep_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepDeviceList(
            self._frm_prep_generated,
            on_change=partial(self._handle_section_change, sec_prep),
            on_bind_select=self._item_context.on_bind_select,
        )
        self._add_custom_part(
            sec_prep,
            "prep_device_list",
            "prep_devices",
            self.part_prep_devices,
            indent=1,
            is_sub_container=True,
        )
        self._add_label(
            sec_prep,
            "・予備機確認",
            container=self._frm_prep_generated,
        )
        self.part_prep_spares = fws_view_timeline_card_chat_template_parts.FwsTimelinePartPrepSpareList(
            self._frm_prep_generated,
            on_change=partial(self._handle_section_change, sec_prep),
            on_bind_select=self._item_context.on_bind_select,
        )
        self._add_custom_part(
            sec_prep,
            "prep_device_list",
            "prep_spares",
            self.part_prep_spares,
            indent=1,
            is_sub_container=True,
        )

        self._frm_prep_report_bar = ttk.Frame(self._frm_prep_generated)
        self._frm_prep_report_bar.pack(fill=tk.X, padx=(15, 0), pady=(2, 2))
        self._btn_prep_report_generate = ttk.Button(
            self._frm_prep_report_bar,
            text="報告内容生成:対象機器情報",
            command=self._on_prep_report_generate_click,
        )
        self._btn_prep_report_generate.pack(side=tk.LEFT)

        self._frm_prep_report = ttk.Frame(self._frm_prep_generated)
        self._frm_prep_report.pack(fill=tk.X, padx=0, pady=(2, 4))
        self.part_prep_report_text = self._add_text(
            sec_prep,
            "prep_report_text",
            default_value="",
            height=12,
            indent=1,
            container=self._frm_prep_report,
        )

        self._frm_prep_led_area = ttk.Frame(self._frm_prep_generated)
        self._add_label(
            sec_prep,
            "・LED確認",
            container=self._frm_prep_led_area,
        )
        self.tbl_led_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedDeviceTable(
            self._frm_prep_led_area,
            device_provider=self._item_context.providers.device_provider,
            on_change=partial(self._handle_section_change, sec_prep),
            on_bind_select=self._item_context.on_bind_select,
        )
        self._add_custom_part(
            sec_prep,
            "led_device_table",
            "led_devices",
            self.tbl_led_devices,
            indent=1,
            is_sub_container=True,
        )

        self._frm_led_generate_bar = ttk.Frame(self._frm_prep_led_area)
        self._frm_led_generate_bar.pack(fill=tk.X, padx=(15, 0), pady=(2, 2))
        self._btn_led_generate = ttk.Button(
            self._frm_led_generate_bar,
            text="LED確認箇所生成",
            command=self._on_led_generate_click,
        )
        self._btn_led_generate.pack(side=tk.LEFT)

        self._frm_led_generated = ttk.Frame(self._frm_prep_led_area)
        self.part_led_check_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLedCheckDeviceList(
            self._frm_led_generated,
            on_change=partial(self._handle_section_change, sec_prep),
            on_bind_select=self._item_context.on_bind_select,
            on_folder_click=self._item_context.providers.on_folder_click,
            on_file_double_click=self._item_context.providers.on_file_double_click,
            checksheet_path_resolver=fws_const_chat_template.resolve_checksheet_folder_path,
        )
        self._add_custom_part(
            sec_prep,
            "prep_device_list",
            "led_check_devices",
            self.part_led_check_devices,
            indent=1,
            is_sub_container=True,
        )

        self._frm_led_report_bar = ttk.Frame(self._frm_led_generated)
        self._frm_led_report_bar.pack(fill=tk.X, padx=(15, 0), pady=(4, 2))
        self._btn_led_report_generate = ttk.Button(
            self._frm_led_report_bar,
            text="報告内容生成:LED情報",
            command=self._on_led_report_generate_click,
        )
        self._btn_led_report_generate.pack(side=tk.LEFT)

        self._frm_led_report = ttk.Frame(self._frm_led_generated)
        self._frm_led_report.pack(fill=tk.X, padx=0, pady=(2, 4))
        self.part_led_report_text = self._add_text(
            sec_prep,
            "led_report_text",
            default_value="",
            height=10,
            indent=1,
            container=self._frm_led_report,
        )

        self.chk_prep_report_done = self._add_checkbox(  # type: ignore[assignment]
            sec_prep,
            "is_prep_report_done",
            "事前準備報告を完了した",
            memo_template="[時刻] 事前準備完了",
            indent=0,
            container=self._frm_prep_generated,
        )

        self._finalize_section(sec_prep)
    #endregion
    def _collect_section_data(self, section_key: str) -> dict[str, Any]:
        """
        Summary:
            指定セクションの登録パーツ値および生成状態フラグを収集します。
        Description:
            基底クラスによる全登録パーツ値収集に加え、onsite_prep セクションでは
            is_generated および is_led_generated フラグをセクション状態辞書へ含めます。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            dict[str, Any] - 収集したセクション状態データ辞書。
        """
        data: dict[str, Any] = super()._collect_section_data(section_key)
        if section_key == "onsite_prep":
            data["is_generated"] = self._is_prep_generated
            data["is_led_generated"] = self._is_led_generated
        return data

    def _finalize_section(self, section_key: str) -> None:
        """
        Summary:
            セクションの保存済み状態復元に加え、各種生成後エリアの表示状態を同期します。
        Description:
            基底クラスの _finalize_section() 実行後、各種生成フラグおよび need_led の状態に合わせて
            生成済み機器・予備品エリアおよび事前LED確認エリアの表示／非表示を同期します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        super()._finalize_section(section_key)
        if section_key == "onsite_prep":
            section_state: Any = self._state_data.get(section_key)
            state_dict: dict[str, Any] = section_state if isinstance(section_state, dict) else {}
            self._is_prep_generated = bool(state_dict.get("is_generated", False))
            self._is_led_generated = bool(state_dict.get("is_led_generated", False))
            if (
                self._is_prep_generated
                and self._section_parts[section_key]["need_led"].get_data()
                and not self.tbl_led_devices.rows
            ):
                self.tbl_led_devices.add_row(notify=False)
            self._sync_prep_visibility()
            self._sync_prep_led_visibility()
            self._sync_led_generated_visibility()
            fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])

    def _apply_section_skip_states(self, section_key: str) -> None:
        """
        Summary:
            セクション内の登録パーツおよび生成ボタン群のスキップ活性/非活性を同期します。
        Description:
            基底クラスの _apply_section_skip_states() を実行した後、
            onsite_entry および onsite_prep 内の生成ボタン群をスキップ状態に合わせて
            disabled / normal へ切り替え、テーマを再適用します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        super()._apply_section_skip_states(section_key)
        if section_key == "onsite_entry":
            is_disabled: bool = bool(self._section_parts[section_key]["is_skip"].get_data())
            state_val: str = "disabled" if is_disabled else "normal"
            self._btn_entry_report_generate.configure(state=state_val)
            fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])
        elif section_key == "onsite_prep":
            is_disabled = bool(self._section_parts[section_key]["is_skip"].get_data())
            state_val = "disabled" if is_disabled else "normal"
            self._btn_prep_generate.configure(state=state_val)
            self._btn_prep_report_generate.configure(state=state_val)
            self._btn_led_generate.configure(state=state_val)
            self._btn_led_report_generate.configure(state=state_val)
            fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])

    def _handle_section_change(self, section_key: str) -> None:
        """
        Summary:
            セクション入力変更時に事前LED確認エリアの表示切替を同期した上で状態変更通知を発火します。
        Description:
            onsite_prep の need_led 状態と事前LED確認エリア表示状態に差分がある場合、
            生成済みであれば初回ON時に1行追加した上でエリア表示／非表示およびテーマを切り替えてから基底通知を実行します。
        Args:
            section_key: str - 変更されたセクションの識別キー。
        Returns:
            None - 戻り値なし。
        """
        if section_key == "onsite_prep":
            want_visible: bool = bool(
                self._is_prep_generated
                and self._section_parts["onsite_prep"]["need_led"].get_data()
            )
            is_visible: bool = self._frm_prep_led_area.winfo_manager() != ""
            if want_visible != is_visible:
                if want_visible and not self.tbl_led_devices.rows:
                    self.tbl_led_devices.add_row(notify=False)
                self._sync_prep_led_visibility()
                fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        super()._handle_section_change(section_key)

    def _sync_prep_visibility(self) -> None:
        """
        Summary:
            事前準備生成済みフラグに応じて生成後エリアの表示状態を同期します。
        Description:
            _is_prep_generated が True の場合は作業内容生成バーの直下に生成済み機器・予備品エリアを配置表示し、
            False の場合は非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_prep_generated:
            self._frm_prep_generated.pack(
                fill=tk.X,
                padx=(15, 0),
                pady=(2, 4),
            )
        else:
            self._frm_prep_generated.pack_forget()

    def _sync_prep_led_visibility(self) -> None:
        """
        Summary:
            生成済み状態および事前LED確認要否チェック状態に応じてLED確認エリアの表示を同期します。
        Description:
            _is_prep_generated と need_led がともに True の場合は対象機器情報の報告内容テキストの直下
            （事前準備報告完了チェックボックスの前）にLED確認エリアを配置表示し、それ以外の場合は非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        need_led: bool = bool(self._section_parts["onsite_prep"]["need_led"].get_data())
        if self._is_prep_generated and need_led:
            self._frm_prep_led_area.pack(
                after=self._frm_prep_report,
                fill=tk.X,
                padx=0,
                pady=(2, 4),
            )
        else:
            self._frm_prep_led_area.pack_forget()

    def _sync_led_generated_visibility(self) -> None:
        """
        Summary:
            LED確認箇所生成済みフラグに応じてLED確認箇所ブロックエリアの表示状態を同期します。
        Description:
            _is_led_generated が True の場合はLED確認箇所生成バー直下に配置表示し、False の場合は非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_led_generated:
            self._frm_led_generated.pack(
                after=self._frm_led_generate_bar,
                fill=tk.X,
                padx=0,
                pady=(2, 4),
            )
        else:
            self._frm_led_generated.pack_forget()

    def _on_prep_generate_click(self) -> None:
        """
        Summary:
            事前準備の作業内容生成ボタン押下時の機器・予備品明細ブロック生成・保存処理を行います。
        Description:
            左ペイン機器情報（device_provider）およびオンサイト報告予備品（onsite_spare_provider）の並び順に従い、
            現行機確認ブロック群と予備機確認ブロック群を再構築して表示・テーマ反映・即時DBオートセーブを実行します。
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
                "planned_parts": [
                    {
                        "part_name": str(part.get("part_name", "")).strip(),
                        "serial_number": str(part.get("serial_number", "")).strip(),
                    }
                    for part in device.get("planned_parts", [])
                    if isinstance(part, dict)
                ],
            }
            for device in devices
            if isinstance(device, dict)
        ]

        spares: list[dict[str, str]] = self._item_context.providers.onsite_spare_provider()
        prep_spares: list[dict[str, str]] = [
            {
                "rm_number": str(spare.get("rm_number", "")).strip(),
                "model_name": str(spare.get("model_name", "")).strip(),
                "serial_number": str(spare.get("serial_number", "")).strip(),
            }
            for spare in spares
            if isinstance(spare, dict)
        ]

        self._is_prep_generated = True
        self.part_prep_devices.set_data(prep_devices)
        self.part_prep_spares.set_data(prep_spares)
        if self._section_parts["onsite_prep"]["need_led"].get_data() and not self.tbl_led_devices.rows:
            self.tbl_led_devices.add_row(notify=False)
        self._sync_prep_visibility()
        self._sync_prep_led_visibility()
        self._sync_led_generated_visibility()
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        self._handle_section_change("onsite_prep")

    def _on_prep_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:対象機器情報ボタン押下時に現行機・予備機確認結果テキストを上書き生成・保存します。
        Description:
            part_prep_devices および part_prep_spares の現在入力値から丸数字付きの報告文面を組み立てて
            part_prep_report_text を上書きし、テーマ反映・即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_prep_report_text()
        self.part_prep_report_text.set_data(report_text)
        self._sync_prep_led_visibility()
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        self._handle_section_change("onsite_prep")

    def _on_led_generate_click(self) -> None:
        """
        Summary:
            LED確認箇所生成ボタン押下時にLED確認対象機器テーブルの行ごとにLED確認箇所ブロックを生成・保存します。
        Description:
            tbl_led_devices の各行（ホスト名・機種名）と機種名埋め込み済みチェックシートフォルダパスを用いて
            part_led_check_devices のブロック群を再構築し、表示・テーマ反映・即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        led_devices: list[dict[str, str]] = self.tbl_led_devices.get_data()
        led_blocks: list[dict[str, Any]] = [
            {
                "hostname": str(row.get("hostname", "")).strip(),
                "model_name": str(row.get("model_name", "")).strip(),
                "checksheet_path": fws_const_chat_template.resolve_checksheet_folder_path(
                    str(row.get("model_name", "")).strip()
                ),
            }
            for row in led_devices
        ]
        self._is_led_generated = True
        self.part_led_check_devices.set_data(led_blocks)
        self._sync_led_generated_visibility()
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        self._handle_section_change("onsite_prep")

    def _on_led_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:LED情報ボタン押下時にLED確認結果テキストを上書き生成・保存します。
        Description:
            part_led_check_devices の各機器ブロックとLED確認明細行からLED報告文面を組み立てて
            part_led_report_text を上書きし、テーマ再適用および即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_led_report_text()
        self.part_led_report_text.set_data(report_text)
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        self._handle_section_change("onsite_prep")

    def _format_circled_index(self, index: int) -> str:
        """
        Summary:
            0始まりの連番を丸数字（①, ②...）表記へ変換します。
        Description:
            0〜19（1〜20）は Unicode 丸数字（①〜⑳）を返却し、20以上は "(N)" 形式で返却します。
        Args:
            index: int - 0始まり連番インデックス。
        Returns:
            str - 丸数字または括弧付き番号文字列。
        """
        if 0 <= index < 20:
            return chr(0x2460 + index)
        return f"({index + 1})"

    def _format_numbered_values(self, items: list[tuple[str, str]]) -> str:
        """
        Summary:
            (番号記号, 値) ペア列を全角スペースインデント付きの1行へ整形します。
        Description:
            各要素を "{mark}{value}" 形式で半角スペース連結し、先頭に全角スペースを付与して返却します。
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
            事前LED確認要否チェック状態に応じて先頭の一文を切り替え、
            ラック・ホスト名・筐体シリアル・パーツ種別ごとのパーツシリアル、および
            予備品の背番号・シリアルを丸数字付きで整形して返却します。
        Args:
            なし
        Returns:
            str - 整形済み事前準備報告テキスト。
        """
        need_led: bool = bool(self._section_parts["onsite_prep"]["need_led"].get_data())
        intro_line: str = (
            "事前準備を報告します。引き続きLEDの確認を実施します。"
            if need_led
            else "事前準備を報告します。"
        )
        prep_devices: list[dict[str, Any]] = self.part_prep_devices.get_data()
        prep_spares: list[dict[str, Any]] = self.part_prep_spares.get_data()

        racks: list[tuple[str, str]] = []
        hostnames: list[tuple[str, str]] = []
        serials: list[tuple[str, str]] = []
        parts_by_name: dict[str, list[tuple[str, str]]] = {}

        for idx, device in enumerate(prep_devices):
            mark: str = self._format_circled_index(idx)
            racks.append((mark, str(device.get("rack_name", "")).strip()))
            hostnames.append((mark, str(device.get("hostname", "")).strip()))
            serials.append((mark, str(device.get("serial_number", "")).strip()))
            for part in device.get("planned_parts", []):
                if not isinstance(part, dict):
                    continue
                part_name: str = str(part.get("part_name", "")).strip() or "パーツ"
                part_serial: str = str(part.get("serial_number", "")).strip()
                parts_by_name.setdefault(part_name, []).append((mark, part_serial))

        spare_rms: list[tuple[str, str]] = []
        spare_serials: list[tuple[str, str]] = []
        for idx, spare in enumerate(prep_spares):
            mark = self._format_circled_index(idx)
            spare_rms.append((mark, str(spare.get("rm_number", "")).strip()))
            spare_serials.append((mark, str(spare.get("serial_number", "")).strip()))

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
        lines.append("パーツシリアル:")
        for part_name, entries in parts_by_name.items():
            entries_str: str = " ".join(f"{mark}{val}" for mark, val in entries)
            lines.append(f"　{part_name} {entries_str}")

        lines.extend([
            "・予備機確認結果",
            "背番号:",
        ])
        if spare_rms:
            lines.append(self._format_numbered_values(spare_rms))
        lines.append("シリアル")
        if spare_serials:
            lines.append(self._format_numbered_values(spare_serials))

        return "\n".join(lines)

    def _build_led_report_text(self) -> str:
        """
        Summary:
            LED確認箇所ブロック群の現在値からLED情報報告テキストを組み立てます。
        Description:
            part_led_check_devices の各機器について「ホスト:」「　①{ホスト名}」「LED状態」を出力し、
            開始Noまたは終了Noのいずれかが入力されている明細行を対象として
            「　{番号表記} {LED名称}  {状態}」形式で整形して返却します。
            開始No・終了Noの両方が空の行は除外し、片方でも入力があれば他項目が空欄でも出力します。
        Args:
            なし
        Returns:
            str - 整形済みLED情報報告テキスト。
        """
        led_devices: list[dict[str, Any]] = self.part_led_check_devices.get_data()
        lines: list[str] = []

        for idx, device in enumerate(led_devices):
            hostname: str = str(device.get("hostname", "")).strip()
            mark: str = self._format_circled_index(idx)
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

    def _on_entry_report_generate_click(self) -> None:
        """
        Summary:
            報告内容生成:入局連絡ボタン押下時に入局連絡報告テキストを上書き生成・保存します。
        Description:
            宿舎前到着・入局チェック状態と左ペイン現在ビル名から入局連絡文面を組み立てて
            part_entry_report_text を上書きし、テーマ再適用および即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        report_text: str = self._build_entry_report_text()
        self.part_entry_report_text.set_data(report_text)
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_entry"])
        self._handle_section_change("onsite_entry")

    def _build_entry_report_text(self) -> str:
        """
        Summary:
            宿舎前到着・入局チェック状態と左ペインビル名から入局連絡報告テキストを組み立てます。
        Description:
            宿舎前到着のみ・入局のみ・両方チェックの3パターンに応じて見出しと本文を生成し、
            両方未チェック時は空文字列を返却します。
        Args:
            なし
        Returns:
            str - 整形済み入局連絡報告テキスト。
        """
        arrived_lodging: bool = bool(self._section_parts["onsite_entry"]["arrived_lodging"].get_data())
        entered_building: bool = bool(self._section_parts["onsite_entry"]["entered_building"].get_data())
        building_name: str = self._item_context.providers.building_name_provider().strip()

        if arrived_lodging and entered_building:
            return f"【宿舎前到着/入局完了】\n{building_name}に入局しました。"
        if arrived_lodging:
            return f"【宿舎前到着】\n{building_name}の宿舎前に到着しました。"
        if entered_building:
            return f"【入局完了】\n{building_name}に入局しました。"
        return ""
    #endregion
#endregion
