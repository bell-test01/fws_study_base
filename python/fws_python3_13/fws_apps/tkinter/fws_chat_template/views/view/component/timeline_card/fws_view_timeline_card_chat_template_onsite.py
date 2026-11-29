"""
Summary:
    現地対応（T0008）タスクカード本体および作業ブロック明細コンポーネントモジュール。
Description:
    T0008「現地対応」タスクカード本体 FwsViewTimelineCardChatTemplateOnsite
    （事前準備・作業開始・退局指示の3セクション構築・状態管理・動的更新）と、
    動的追加・削除・再帰ネストに対応した生成済み作業ブロック明細 FwsTimelineOnsiteWorkBlock を提供します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.tkinter.util import fws_util_lib_style

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
)
#endregion


#region classes
class FwsViewTimelineCardChatTemplateOnsite(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応（T0008）タスクカード本体クラス。
    Description:
        事前準備（onsite_prep）、作業開始（onsite_work）、および退局指示（teikyoku_note）の
        3セクションをフラットな状態構造で直接構築・状態管理し、スキップ連動非活性化、
        作業ブロック生成（FwsTimelineOnsiteWorkBlock）、および左ペイン変更時の動的リフレッシュに対応します。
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
            基底クラスを初期化し、事前準備・作業開始セクションで動的操作が必要なウィジェットおよび状態を宣言します。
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
        self._prep_generated_need_led: bool = False
        """bool - 事前準備生成時点で確定した事前LED確認有効フラグ"""
        self._btn_prep_generate: ttk.Button
        """ttk.Button - 事前準備作業内容生成ボタン"""
        self._frm_prep_generated: ttk.Frame
        """ttk.Frame - 事前準備生成後表示エリアコンテナフレーム"""
        self._frm_prep_led_area: ttk.Frame
        """ttk.Frame - 事前準備LED確認用エリアコンテナフレーム"""
        self.pnl_prep_checksheet: fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel - 事前準備チェックシート参照パネル"""
        self._frm_part_swap_inputs: ttk.Frame
        """ttk.Frame - パーツ交換入力エリアフレーム"""
        self._part_before_model: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo - 交換前型番選択パーツ"""
        self._part_after_model: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo - 交換後型番選択パーツ"""
        self._frm_work_generate_bar: ttk.Frame
        """ttk.Frame - 作業開始作業内容生成ボタン配置バーフレーム"""
        self._btn_work_generate: ttk.Button
        """ttk.Button - 作業開始作業内容生成ボタン"""
        self.part_blocks: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList - 生成済み作業ブロック一覧コンテナパーツ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            現地対応カードのUIを構築・配置します。
        Description:
            onsite_prep、onsite_work、teikyoku_note の3セクションを他カードと同一のセクション構築フローで
            直接構築し、保存済み状態復元およびスキップ連動を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_onsite_prep_section()
        self._build_onsite_work_section()
        self._build_teikyoku_note_section()

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            事前準備および生成済み作業ブロック内のチェックシート表示を最新機器情報で更新します。
        Description:
            左ペインの機器・予備品情報更新に連動し、表示中の事前準備チェックシートパネルおよび
            part_blocks 配下の全 FwsTimelineOnsiteWorkBlock を再検索更新してテーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_prep_generated and self._prep_generated_need_led:
            self.pnl_prep_checksheet.refresh_from_devices(self._item_context.providers.device_provider())
        for block in self.part_blocks.blocks:
            if isinstance(block, FwsTimelineOnsiteWorkBlock):
                block.refresh_dynamic_parts()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _build_onsite_prep_section(self) -> None:
        """
        Summary:
            事前準備セクション（onsite_prep）を構築・配置します。
        Description:
            見出しスキップ、1行目「事前LED確認が必要？」チェック、2行目「作業内容生成」ボタン、
            生成後表示エリア（事前準備テキスト・LED確認エリア・チェックシートパネル・LED確認テキスト）、
            および事前準備報告完了チェックを Base の _add_*() で統一構築・復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_prep: str = "onsite_prep"
        frm_sec: ttk.Frame = self._create_section(sec_prep)
        self._add_header_skip(sec_prep, "is_skip", "事前準備")

        self._add_checkbox(sec_prep, "need_led", "事前LED確認が必要？")

        frm_prep_generate_bar: ttk.Frame = ttk.Frame(frm_sec)
        frm_prep_generate_bar.pack(fill=tk.X, padx=(15, 0), pady=(2, 2))
        self._btn_prep_generate = ttk.Button(
            frm_prep_generate_bar,
            text="作業内容生成",
            command=self._on_prep_generate_click,
        )
        self._btn_prep_generate.pack(side=tk.RIGHT)

        self._frm_prep_generated = ttk.Frame(frm_sec)
        self._add_text(
            sec_prep,
            "prep_text",
            default_value="",
            height=4,
            container=self._frm_prep_generated,
        )

        self._frm_prep_led_area = ttk.Frame(self._frm_prep_generated)
        self.pnl_prep_checksheet = fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel(
            self._frm_prep_led_area,
            device_docs_provider=self._item_context.providers.device_docs_provider,
            on_folder_click=self._item_context.providers.on_folder_click,
            on_file_double_click=self._item_context.providers.on_file_double_click,
        )
        self._add_custom_part(
            sec_prep,
            "checksheet_panel",
            "",
            self.pnl_prep_checksheet,
            is_sub_container=True,
        )
        self._add_text(
            sec_prep,
            "led_text",
            default_value="",
            height=4,
            container=self._frm_prep_led_area,
        )

        self._add_checkbox(
            sec_prep,
            "is_checked",
            "事前準備報告を実施した。",
            memo_template="[時刻] 事前準備報告実施",
        )
        self._finalize_section(sec_prep)

    def _build_onsite_work_section(self) -> None:
        """
        Summary:
            作業開始セクション（onsite_work）を構築・配置します。
        Description:
            見出しスキップ、作業指示テキスト、5種の要否チェック、パーツ交換入力エリア（初期非表示、
            見出し幅統一コンボ・エントリー）、作業内容生成ボタン、生成済み作業ブロック配列、および
            作業完了チェックを Base の _add_*() で統一構築・復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_work: str = "onsite_work"
        frm_sec: ttk.Frame = self._create_section(
            sec_work,
            entry_labels=["交換前 型番:", "シリアル:", "交換後 型番:", "シリアル:"],
        )
        on_work_change: Callable[[], None] = partial(self._handle_section_change, sec_work)
        self._add_header_skip(sec_work, "is_skip", "作業開始")

        self._add_text(sec_work, "instruction", label="作業指示入力:", height=3)
        self._add_checkbox(sec_work, "need_fuse", "ヒューズの抜去が必要？")
        self._add_checkbox(sec_work, "need_power_cable", "電源ケーブルの抜去が必要？")
        self._add_checkbox(sec_work, "need_comm_cable", "通信ケーブルの抜去が必要?")
        self._add_checkbox(sec_work, "need_led", "LED状態の確認が必要?")
        self._add_checkbox(sec_work, "need_part_swap", "パーツ交換が必要?")

        self._frm_part_swap_inputs = ttk.Frame(frm_sec)
        self._part_before_model = self._add_combo(
            sec_work,
            "before_model",
            postcommand=partial(self._on_model_postcommand, False),
            on_select=partial(self._on_model_selected, False),
            label="交換前 型番:",
            container=self._frm_part_swap_inputs,
        )
        self._add_entry(
            sec_work,
            "before_serial",
            label="シリアル:",
            container=self._frm_part_swap_inputs,
        )
        self._part_after_model = self._add_combo(
            sec_work,
            "after_model",
            postcommand=partial(self._on_model_postcommand, True),
            on_select=partial(self._on_model_selected, True),
            label="交換後 型番:",
            container=self._frm_part_swap_inputs,
        )
        self._add_entry(
            sec_work,
            "after_serial",
            label="シリアル:",
            container=self._frm_part_swap_inputs,
        )

        self._frm_work_generate_bar = ttk.Frame(frm_sec)
        self._frm_work_generate_bar.pack(fill=tk.X, padx=(15, 0), pady=(2, 4))
        self._btn_work_generate = ttk.Button(
            self._frm_work_generate_bar,
            text="作業内容生成",
            command=self._on_work_generate_click,
        )
        self._btn_work_generate.pack(side=tk.RIGHT)

        self.part_blocks = fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList(
            frm_sec,
            on_change=on_work_change,
            block_factory=self._create_work_block,
            on_bind_select=self._item_context.on_bind_select,
        )
        self._add_custom_part(sec_work, "block_list", "blocks", self.part_blocks)

        self._add_checkbox(
            sec_work,
            "is_checked",
            "作業工程が全て完了した。",
            memo_template="[時刻] 作業工程完了",
        )
        self._finalize_section(sec_work)

    def _build_teikyoku_note_section(self) -> None:
        """
        Summary:
            退局指示セクション（teikyoku_note）を構築・配置します。
        Description:
            見出しスキップ、現地からの指摘テキスト入力欄、および退局指示完了チェックを構築・復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        sec_teikyoku: str = "teikyoku_note"
        self._create_section(sec_teikyoku)
        self._add_header_skip(sec_teikyoku, "is_skip", "退局指示")
        self._add_label(sec_teikyoku, "現地からの指摘")
        self._add_text(sec_teikyoku, "note_text", default_value="", height=3)
        self._add_checkbox(
            sec_teikyoku,
            "is_checked",
            "退局指示を実施した。",
            memo_template="[時刻] 退局指示実施",
        )
        self._finalize_section(sec_teikyoku)

    def _collect_section_data(self, section_key: str) -> dict[str, Any]:
        """
        Summary:
            指定セクションの登録パーツ値および追加状態フラグを収集します。
        Description:
            基底クラスによる全登録パーツ値収集に加え、onsite_prep セクションでは
            is_generated および generated_need_led をセクション状態辞書へ含めます。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            dict[str, Any] - 収集したセクション状態データ辞書。
        """
        data: dict[str, Any] = super()._collect_section_data(section_key)
        if section_key == "onsite_prep":
            data["is_generated"] = self._is_prep_generated
            data["generated_need_led"] = self._prep_generated_need_led
        return data

    def _finalize_section(self, section_key: str) -> None:
        """
        Summary:
            セクションの保存済み状態復元に加え、現地対応固有の動的表示領域を同期します。
        Description:
            基底クラスの _finalize_section() によるパーツ復元・スキップ連動を実行した後、
            onsite_prep では生成済みフラグの復元・生成エリア表示・チェックシート検索を同期し、
            onsite_work ではパーツ交換入力エリアの表示状態を同期してテーマを適用します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        super()._finalize_section(section_key)
        section_state: Any = self._state_data.get(section_key)
        if section_key == "onsite_prep":
            state_dict: dict[str, Any] = section_state if isinstance(section_state, dict) else {}
            self._is_prep_generated = bool(state_dict.get("is_generated", False))
            self._prep_generated_need_led = bool(state_dict.get("generated_need_led", False))
            self._sync_prep_visibility()
            fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])
        elif section_key == "onsite_work":
            self._sync_part_swap_visibility()
            fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])

    def _apply_section_skip_states(self, section_key: str) -> None:
        """
        Summary:
            セクション内の登録パーツおよび独自配置ボタンのスキップ活性/非活性を同期します。
        Description:
            基底クラスの _apply_section_skip_states() を実行した後、
            onsite_prep および onsite_work の作業内容生成ボタンをスキップ状態に合わせて
            disabled / normal へ切り替え、テーマを再適用します。
        Args:
            section_key: str - セクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        super()._apply_section_skip_states(section_key)
        is_disabled: bool = bool(self._section_parts[section_key]["is_skip"].get_data())
        state_val: str = "disabled" if is_disabled else "normal"
        if section_key == "onsite_prep":
            self._btn_prep_generate.configure(state=state_val)
        elif section_key == "onsite_work":
            self._btn_work_generate.configure(state=state_val)
        fws_util_lib_style.apply_widget_theme(self._section_frames[section_key])

    def _handle_section_change(self, section_key: str) -> None:
        """
        Summary:
            セクション入力変更時に現地対応固有の表示切替を同期した上で状態変更通知を発火します。
        Description:
            onsite_work セクション変更時に need_part_swap の状態とパーツ交換入力エリアの表示状態に
            差分がある場合のみ pack / pack_forget およびテーマ再適用を行い、基底クラスの通知を実行します。
        Args:
            section_key: str - 変更されたセクションの識別キー。
        Returns:
            None - 戻り値なし。
        """
        if section_key == "onsite_work":
            want_visible: bool = bool(self._section_parts["onsite_work"]["need_part_swap"].get_data())
            is_visible: bool = self._frm_part_swap_inputs.winfo_manager() != ""
            if want_visible != is_visible:
                self._sync_part_swap_visibility()
                fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_work"])
        super()._handle_section_change(section_key)

    def _sync_prep_visibility(self) -> None:
        """
        Summary:
            事前準備生成済みフラグおよびLED確認フラグに応じて生成後エリアの表示を同期します。
        Description:
            _is_prep_generated が True の場合は事前準備報告チェック直前に生成エリアを配置し、
            _prep_generated_need_led が True の場合はチェックシート参照パネルを再検索してLED確認エリアを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_prep_generated:
            self._frm_prep_generated.pack(
                fill=tk.X,
                padx=(30, 0),
                pady=(2, 4),
                before=self._section_parts["onsite_prep"]["is_checked"],
            )
            if self._prep_generated_need_led:
                self._frm_prep_led_area.pack(fill=tk.X, pady=(4, 0))
                self.pnl_prep_checksheet.refresh_from_devices(self._item_context.providers.device_provider())
            else:
                self._frm_prep_led_area.pack_forget()
        else:
            self._frm_prep_generated.pack_forget()
            self._frm_prep_led_area.pack_forget()

    def _on_prep_generate_click(self) -> None:
        """
        Summary:
            事前準備の作業内容生成ボタン押下時の生成・表示切替・保存処理を行います。
        Description:
            左ペイン機器情報からラック・ホスト名・シリアル一覧を整形して事前準備テキストへ上書き設定し、
            事前LED確認が有効な場合はチェックシート検索更新とLEDテキスト初期値設定を行います。
            テーマ適用後、即時DBオートセーブを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        devices: list[dict[str, Any]] = self._item_context.providers.device_provider()
        racks: list[str] = [str(d.get("rack_name", "")).strip() for d in devices if str(d.get("rack_name", "")).strip()]
        hostnames: list[str] = [str(d.get("hostname", "")).strip() for d in devices if str(d.get("hostname", "")).strip()]
        serials: list[str] = [str(d.get("serial_number", "")).strip() for d in devices if str(d.get("serial_number", "")).strip()]

        prep_text: str = (
            "事前準備を実施します。\n"
            f"ラック：{' / '.join(racks)}\n"
            f"ホスト名：{' / '.join(hostnames)}\n"
            f"シリアル：{' / '.join(serials)}"
        )

        prep_parts: dict[str, fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase] = (
            self._section_parts["onsite_prep"]
        )
        self._is_prep_generated = True
        self._prep_generated_need_led = bool(prep_parts["need_led"].get_data())

        prep_parts["prep_text"].set_data(prep_text)
        prep_parts["led_text"].set_data(prep_text if self._prep_generated_need_led else "")
        self._sync_prep_visibility()

        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_prep"])
        self._handle_section_change("onsite_prep")

    def _sync_part_swap_visibility(self) -> None:
        """
        Summary:
            パーツ交換要否チェック状態に応じてパーツ交換入力エリアの表示状態を同期します。
        Description:
            need_part_swap が True の場合は作業内容生成バー直前に配置し、False の場合は非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._section_parts["onsite_work"]["need_part_swap"].get_data():
            self._frm_part_swap_inputs.pack(
                before=self._frm_work_generate_bar,
                fill=tk.X,
                padx=(30, 0),
                pady=(2, 2),
            )
        else:
            self._frm_part_swap_inputs.pack_forget()

    def _get_model_sources(self, is_after: bool) -> list[tuple[Sequence[Mapping[str, Any]], str]]:
        """
        Summary:
            交換前/交換後に応じた型番・シリアル検索ソース一覧を取得します。
        Description:
            交換前は機器情報・交換予定パーツ、交換後はオンサイト報告予備品・交換予定パーツ・機器情報の順で返却します。
        Args:
            is_after: bool - 交換後コンボボックス対象の場合は True、交換前の場合は False。
        Returns:
            list[tuple[Sequence[Mapping[str, Any]], str]] - レコードリストと照合キー名のペア一覧。
        """
        providers: fws_view_timeline_card_chat_template_parts.FwsTimelinePartProviders = (
            self._item_context.providers
        )
        if is_after:
            return [
                (providers.onsite_spare_provider(), "model_name"),
                (providers.planned_part_provider(), "part_name"),
                (providers.device_provider(), "model_name"),
            ]
        return [
            (providers.device_provider(), "model_name"),
            (providers.planned_part_provider(), "part_name"),
        ]

    def _collect_unique_values(self, sources: list[tuple[Sequence[Mapping[str, Any]], str]]) -> list[str]:
        """
        Summary:
            複数ソースの辞書リストから指定キーの非空文字列を出現順で重複除去して収集します。
        Description:
            (レコードリスト, 抽出キー) のペア群を順に走査し、空文字を除外した一意の候補リストを返却します。
        Args:
            sources: list[tuple[Sequence[Mapping[str, Any]], str]] - レコードリストとキー名のペア一覧。
        Returns:
            list[str] - 重複除去された候補文字列リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for records, key in sources:
            for record in records:
                val: str = str(record.get(key, "")).strip()
                if val and val not in seen:
                    seen.add(val)
                    candidates.append(val)
        return candidates

    def _find_serial_by_model(self, model_name: str, sources: list[tuple[Sequence[Mapping[str, Any]], str]]) -> str:
        """
        Summary:
            複数ソースから型番・パーツ名に一致するレコードのシリアル番号を検索します。
        Description:
            指定された model_name と一致し、かつ非空の serial_number を持つ最初のレコードからシリアル文字列を返却します。
        Args:
            model_name: str - 検索対象の型番またはパーツ名。
            sources: list[tuple[Sequence[Mapping[str, Any]], str]] - レコードリストと照合キー名のペア一覧。
        Returns:
            str - 一致したシリアル番号文字列（未検出時は空文字）。
        """
        if not model_name:
            return ""
        for records, key in sources:
            for record in records:
                if str(record.get(key, "")).strip() == model_name:
                    serial_val: str = str(record.get("serial_number", "")).strip()
                    if serial_val:
                        return serial_val
        return ""

    def _on_model_postcommand(self, is_after: bool) -> None:
        """
        Summary:
            交換前または交換後型番コンボボックス展開時に候補一覧を更新します。
        Description:
            対象側のデータソースから一意候補リストを構築してコンボボックスの values を更新します。
        Args:
            is_after: bool - 交換後コンボボックス対象の場合は True、交換前の場合は False。
        Returns:
            None - 戻り値なし。
        """
        target_combo: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo = (
            self._part_after_model if is_after else self._part_before_model
        )
        candidates: list[str] = self._collect_unique_values(self._get_model_sources(is_after))
        target_combo.set_values(candidates)

    def _on_model_selected(self, is_after: bool, _event: Any = None) -> None:
        """
        Summary:
            交換前または交換後型番選択時のシリアル番号自動補完および保存処理を行います。
        Description:
            選択された型番に対応する serial_number を検索して対応シリアル入力欄へ補完し、
            状態変更通知を発火します。
        Args:
            is_after: bool - 交換後コンボボックス対象の場合は True、交換前の場合は False。
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        target_combo: fws_view_timeline_card_chat_template_parts.FwsTimelinePartCombo = (
            self._part_after_model if is_after else self._part_before_model
        )
        serial_key: str = "after_serial" if is_after else "before_serial"
        selected_model: str = target_combo.get_data()
        serial_val: str = self._find_serial_by_model(selected_model, self._get_model_sources(is_after))
        if serial_val:
            self._section_parts["onsite_work"][serial_key].set_data(serial_val)
        self._handle_section_change("onsite_work")

    def _create_work_block(
        self,
        block_data: dict[str, Any],
        block_index: int,
    ) -> FwsTimelineOnsiteWorkBlock:
        """
        Summary:
            作業ブロック明細インスタンスを生成します。
        Description:
            FwsTimelinePartBlockList から呼び出され、項目コンテキストを引き継いで
            FwsTimelineOnsiteWorkBlock を生成して返却します。
        Args:
            block_data: dict[str, Any] - 作業ブロック初期データ辞書。
            block_index: int - 1始まりブロック番号。
        Returns:
            FwsTimelineOnsiteWorkBlock - 生成された作業ブロックインスタンス。
        """
        return FwsTimelineOnsiteWorkBlock(
            self.part_blocks.frm_blocks,
            block_index=block_index,
            block_data=block_data,
            on_change=partial(self._handle_section_change, "onsite_work"),
            item_context=self._item_context,
            on_delete=self.part_blocks.delete_block,
        )

    def _on_work_generate_click(self) -> None:
        """
        Summary:
            作業開始の作業内容生成ボタン押下時に新規作業ブロックを生成・追加します。
        Description:
            現在のフォーム入力値スナップショットからブロック用データ辞書を構築し、
            FwsTimelineOnsiteWorkBlock を末尾追加してテーマ適用および即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        work_parts: dict[str, fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase] = (
            self._section_parts["onsite_work"]
        )
        instruction: str = str(work_parts["instruction"].get_data())
        need_fuse: bool = bool(work_parts["need_fuse"].get_data())
        need_power_cable: bool = bool(work_parts["need_power_cable"].get_data())
        need_comm_cable: bool = bool(work_parts["need_comm_cable"].get_data())
        need_led: bool = bool(work_parts["need_led"].get_data())
        need_part_swap: bool = bool(work_parts["need_part_swap"].get_data())
        before_model: str = str(work_parts["before_model"].get_data())
        before_serial: str = str(work_parts["before_serial"].get_data())
        after_model: str = str(work_parts["after_model"].get_data())
        after_serial: str = str(work_parts["after_serial"].get_data())

        start_text: str = f"{instruction}\n開始します" if instruction else "開始します"
        led_text: str = (
            f"・交換前パーツ\n　{before_model}/{before_serial}\n・交換後パーツ\n　{after_model}/{after_serial}"
            if need_part_swap
            else ""
        )
        end_base: str = f"{instruction}\n終了します" if instruction else "終了します"
        end_text: str = (
            f"{end_base}\n変更前パーツ{before_model}/{before_serial}\n変更後パーツ{after_model}/{after_serial}"
            if need_part_swap
            else end_base
        )

        block_data: dict[str, Any] = {
            "need_fuse": need_fuse,
            "need_power_cable": need_power_cable,
            "need_comm_cable": need_comm_cable,
            "need_led": need_led,
            "start_text": start_text,
            "start_reported": False,
            "fuse_text": "ヒューズ抜去開始" if need_fuse else "",
            "power_cable_text": "電源ケーブル抜去開始" if need_power_cable else "",
            "comm_cable_text": "通信ケーブル抜去開始" if need_comm_cable else "",
            "led_text": led_text,
            "end_text": end_text,
            "end_reported": False,
        }

        self.part_blocks.add_block(block_data)
        fws_util_lib_style.apply_widget_theme(self._section_frames["onsite_work"])
        self._handle_section_change("onsite_work")
    #endregion


class FwsTimelineOnsiteWorkBlock(fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase):
    """
    Summary:
        現地対応「作業開始」生成済み作業ブロック明細クラス。
    Description:
        FwsTimelinePartBase を継承し、生成スナップショットに基づく作業開始テキスト、抜去工程エントリー群、
        LED確認用チェックシート参照パネル・テキスト、作業終了テキスト、各種連絡チェックボックス、
        再帰ネスト用子ブロック配列（sub_blocks）、および個別削除機能を提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_index: int,
        block_data: dict[str, Any],
        on_change: Callable[[], None],
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext,
        on_delete: Callable[[fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、ブロック番号・初期データ・項目コンテキスト・削除コールバックを保持します。
            ウィジェットおよびチェックシートパネルの生成・配置と初期データ適用は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_index: int - 作業ブロック番号（1始まり）。
            block_data: dict[str, Any] - ブロック初期データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよび項目コールバック束。
            on_delete: Callable[[fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase], None] - ブロック削除要求コールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, on_change=on_change, style="Border.TFrame", padding=6, **kwargs)

        self._block_index: int = block_index
        """int - 作業ブロック番号（1始まり）"""
        self._initial_block_data: dict[str, Any] = dict(block_data)
        """dict[str, Any] - ブロック初期データ辞書"""
        self._need_fuse: bool = bool(block_data.get("need_fuse", False))
        """bool - ヒューズ抜去項目表示フラグ"""
        self._need_power_cable: bool = bool(block_data.get("need_power_cable", False))
        """bool - 電源ケーブル抜去項目表示フラグ"""
        self._need_comm_cable: bool = bool(block_data.get("need_comm_cable", False))
        """bool - 通信ケーブル抜去項目表示フラグ"""
        self._need_led: bool = bool(block_data.get("need_led", False))
        """bool - LED状態確認項目表示フラグ"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - 外部プロバイダおよび項目コールバック束"""
        self._on_delete: Callable[[fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase], None] = on_delete
        """Callable[[fws_view_timeline_card_chat_template_parts.FwsTimelinePartBase], None] - ブロック削除要求コールバック"""

        self.lbl_block_title: ttk.Label
        """ttk.Label - ブロック見出しラベル"""
        self.btn_delete: ttk.Button
        """ttk.Button - ブロック削除ボタン"""
        self.part_start: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業開始テキスト入力パーツ"""
        self.part_start_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 作業開始連絡チェックパーツ"""
        self.part_fuse: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None = None
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None - ヒューズ抜去開始入力パーツ"""
        self.part_power_cable: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None = None
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None - 電源ケーブル抜去開始入力パーツ"""
        self.part_comm_cable: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None = None
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry | None - 通信ケーブル抜去開始入力パーツ"""
        self.pnl_checksheet: fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel | None = None
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel | None - 共通チェックシート参照パネル"""
        self.part_led: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText | None = None
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText | None - LED確認テキスト入力パーツ"""
        self.part_end: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業終了テキスト入力パーツ"""
        self.part_end_report: fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck - 作業完了連絡チェックパーツ"""
        self.part_sub_blocks: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList - 再帰ネスト用子ブロック配列コンテナ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            作業ブロック内のUIを構築・配置し、初期データを適用します。
        Description:
            見出し・削除ボタン、開始テキスト＋連絡チェック、有効オプションに応じた抜去開始欄・
            チェックシートパネル＋LEDテキスト、終了テキスト＋完了連絡チェック、および
            再帰ネスト用 sub_blocks コンテナを順に構築・配置して _parts へ登録し、初期データを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.pack(fill=tk.X, pady=(0, 4))

        self.lbl_block_title = ttk.Label(frm_header, text=f"作業ブロック #{self._block_index}")
        self.lbl_block_title.pack(side=tk.LEFT)

        self.btn_delete = ttk.Button(
            frm_header,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )
        self.btn_delete.pack(side=tk.RIGHT)

        self.part_start = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=3,
        )
        self.part_start.build_ui()
        self.part_start.pack(fill=tk.X, expand=True, pady=(0, 2))
        self._register_part("start_text", self.part_start)

        self.part_start_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
            self,
            text="作業開始連絡を実施した。",
            memo_template=f"[時刻] {fws_const_chat_template.get_message(fws_const_chat_template.MSG_MEMO_START_REPORT)}",
            part_value_getter=self._get_empty_part_value,
            on_memo_append=self._item_context.on_memo_append,
            on_change=self.on_change,
        )
        self.part_start_report.build_ui()
        self.part_start_report.pack(anchor=tk.W, pady=(0, 4))
        self._register_part("start_reported", self.part_start_report)

        for is_enabled, attr_name, part_key in (
            (self._need_fuse, "part_fuse", "fuse_text"),
            (self._need_power_cable, "part_power_cable", "power_cable_text"),
            (self._need_comm_cable, "part_comm_cable", "comm_cable_text"),
        ):
            if is_enabled:
                entry_part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry = (
                    fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry(
                        self,
                        on_change=self.on_change,
                    )
                )
                entry_part.build_ui()
                entry_part.pack(fill=tk.X, expand=True, pady=2)
                self._register_part(part_key, entry_part)
                setattr(self, attr_name, entry_part)

        if self._need_led:
            self.pnl_checksheet = fws_view_timeline_card_chat_template_parts.FwsTimelinePartChecksheetPanel(
                self,
                device_docs_provider=self._item_context.providers.device_docs_provider,
                on_folder_click=self._item_context.providers.on_folder_click,
                on_file_double_click=self._item_context.providers.on_file_double_click,
            )
            self.pnl_checksheet.build_ui()
            self.pnl_checksheet.pack(fill=tk.X, pady=(4, 4))
            self.pnl_checksheet.refresh_from_devices(self._item_context.providers.device_provider())

            self.part_led = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
                self,
                on_change=self.on_change,
                height=4,
            )
            self.part_led.build_ui()
            self.part_led.pack(fill=tk.X, expand=True, pady=(0, 4))
            self._register_part("led_text", self.part_led)

        self.part_end = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=4,
        )
        self.part_end.build_ui()
        self.part_end.pack(fill=tk.X, expand=True, pady=(0, 2))
        self._register_part("end_text", self.part_end)

        self.part_end_report = fws_view_timeline_card_chat_template_parts.FwsTimelinePartMemoCheck(
            self,
            text="作業完了連絡を実施した。",
            memo_template=f"[時刻] {fws_const_chat_template.get_message(fws_const_chat_template.MSG_MEMO_END_REPORT)}",
            part_value_getter=self._get_empty_part_value,
            on_memo_append=self._item_context.on_memo_append,
            on_change=self.on_change,
        )
        self.part_end_report.build_ui()
        self.part_end_report.pack(anchor=tk.W)
        self._register_part("end_reported", self.part_end_report)

        self.part_sub_blocks = fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList(
            self,
            on_change=self.on_change,
            block_factory=self._create_sub_block,
            on_bind_select=self._item_context.on_bind_select,
        )
        self.part_sub_blocks.build_ui()
        self.part_sub_blocks.pack(fill=tk.X)
        self._register_part("sub_blocks", self.part_sub_blocks)

        self.set_data(self._initial_block_data)

    def set_block_index(self, block_index: int) -> None:
        """
        Summary:
            作業ブロックの見出し番号を更新します。
        Description:
            他ブロックの削除に伴う番号振り直し時にラベル表示を最新の1始まり番号へ更新します。
        Args:
            block_index: int - 更新後のブロック番号（1始まり）。
        Returns:
            None - 戻り値なし。
        """
        self.lbl_block_title.configure(text=f"作業ブロック #{block_index}")

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            作業ブロック内の入力データおよび状態を辞書形式で取得します。
        Description:
            表示フラグ、開始・終了テキスト、各連絡チェック状態、抜去開始欄、LED確認テキスト、
            および非空の sub_blocks を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - ブロックデータ辞書。
        """
        data: dict[str, Any] = super().get_data()
        sub_blocks_data: list[dict[str, Any]] = data.get("sub_blocks", [])
        result: dict[str, Any] = {
            "need_fuse": self._need_fuse,
            "need_power_cable": self._need_power_cable,
            "need_comm_cable": self._need_comm_cable,
            "need_led": self._need_led,
            "start_text": data.get("start_text", ""),
            "start_reported": data.get("start_reported", False),
            "fuse_text": data.get("fuse_text", ""),
            "power_cable_text": data.get("power_cable_text", ""),
            "comm_cable_text": data.get("comm_cable_text", ""),
            "led_text": data.get("led_text", ""),
            "end_text": data.get("end_text", ""),
            "end_reported": data.get("end_reported", False),
        }
        if sub_blocks_data:
            result["sub_blocks"] = sub_blocks_data
        return result

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            作業ブロック配下パーツおよびチェックシート参照パネルの活性/非活性を切り替えます。
        Description:
            基底クラスの非活性切替を実行した上で、LED確認用チェックシートパネルが存在する場合は連動させます。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        if self.pnl_checksheet is not None:
            self.pnl_checksheet.set_disabled(is_disabled)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            ブロック内および子作業ブロック内のチェックシート表示を最新機器情報で更新します。
        Description:
            pnl_checksheet が存在する場合は再検索更新し、sub_blocks 配下の子ブロックにも再帰伝播します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.pnl_checksheet is not None:
            self.pnl_checksheet.refresh_from_devices(self._item_context.providers.device_provider())
        for sub_block in self.part_sub_blocks.blocks:
            if isinstance(sub_block, FwsTimelineOnsiteWorkBlock):
                sub_block.refresh_dynamic_parts()
    #endregion

    #region Private Methods
    def _create_sub_block(
        self,
        sub_data: dict[str, Any],
        sub_index: int,
    ) -> FwsTimelineOnsiteWorkBlock:
        """
        Summary:
            再帰ネスト用の子作業ブロックインスタンスを生成します。
        Description:
            FwsTimelinePartBlockList から呼び出され、項目コンテキストを引き継いだ
            子 FwsTimelineOnsiteWorkBlock を生成して返却します。
        Args:
            sub_data: dict[str, Any] - 子作業ブロックの初期データ辞書。
            sub_index: int - 1始まり子ブロック番号。
        Returns:
            FwsTimelineOnsiteWorkBlock - 生成された子作業ブロックインスタンス。
        """
        return FwsTimelineOnsiteWorkBlock(
            self.part_sub_blocks.frm_blocks,
            block_index=sub_index,
            block_data=sub_data,
            on_change=self.on_change,
            item_context=self._item_context,
            on_delete=self.part_sub_blocks.delete_block,
        )

    def _get_empty_part_value(self, _part_key: str) -> str:
        """
        Summary:
            メモテンプレート展開用の空文字列を返却します。
        Description:
            FwsTimelinePartMemoCheck の part_value_getter 契約を満たす固定空文字返却メソッドです。
        Args:
            _part_key: str - パーツキー名（未使用）。
        Returns:
            str - 空文字列。
        """
        return ""

    def _on_delete_click(self) -> None:
        """
        Summary:
            ブロック削除ボタン押下時の通知処理を行います。
        Description:
            設定されている _on_delete コールバックへ自身を渡して削除を要求します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_delete(self)
    #endregion
#endregion
