"""
Summary:
    現地対応(準備)（T0013）タスクカード本体モジュール。
Description:
    T0013「現地対応(準備)」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateOnsitePrep）、
    汎用セクション定義による入局連絡（onsite_entry）・事前打ち合わせ（onsite_pre_meeting）セクション、
    および個別セクションクラス（事前準備）を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_style

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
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
        FwsViewTimelineCardChatTemplateBase を継承し、入局連絡（onsite_entry：チェック変更連動で
        報告内容を自動生成し手動編集内容も保持）、事前打ち合わせ（onsite_pre_meeting）、
        事前準備（onsite_prep）の3セクションを構築・集約管理します。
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
        self._device_note_photos: list[tk.PhotoImage] = []
        """list[tk.PhotoImage] - GC防止用の機種注意事項画像オブジェクト保持リスト"""
        self.sec_entry: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 入局連絡汎用セクション"""
        self.sec_pre_meeting: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 事前打ち合わせ汎用セクション"""
        self.sec_prep: FwsTimelineOnsitePrepSection
        """FwsTimelineOnsitePrepSection - 事前準備セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            現地対応(準備)カードのUIを構築・配置します。
        Description:
            宣言的定義による入局連絡汎用セクション（onsite_entry）および事前打ち合わせ汎用セクション
            （onsite_pre_meeting：3つの2列FormGrid構成）、ならびに事前準備セクション（onsite_prep）を
            この順で構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        entry_blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="entry_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_ENTRY_FORM_TITLE
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="arrived_lodging",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_ENTRY_FIELD_ARRIVED
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_ENTRY_CHK_ARRIVED
                        ),
                        default_value=False,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="entered_building",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_ENTRY_FIELD_ENTERED
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_ENTRY_CHK_ENTERED
                        ),
                        default_value=False,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="entry_report_text",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_ENTRY_FIELD_REPORT
                        ),
                        widget_type="text",
                        height=4,
                    ),
                ),
                initial_col_widths=(92, 240),
                min_col_widths=(72, 120),
            ),
        )
        self.sec_entry = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
                self,
                section_key="onsite_entry",
                title=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_ENTRY_TITLE
                ),
                done_part_key="is_entry_report_done",
                done_label=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_ENTRY_DONE_LABEL
                ),
                done_memo_template=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_ENTRY_DONE_MEMO
                ),
                blocks=entry_blocks,
                item_context=self._item_context,
                on_change=partial(self._handle_section_change, "onsite_entry"),
                on_field_change=self._on_entry_field_change,
            )
        )
        self._add_section(self.sec_entry)

        pre_meeting_blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="pre_meeting_basic_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BASIC_TITLE
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="no_entrant_change",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_NO_CHANGE
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_NO_CHANGE
                        ),
                        default_value=False,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="confirmed_schedule",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_SCHEDULE
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_SCHEDULE
                        ),
                        default_value=False,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="marking_masking_done",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_MARKING
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_MARKING
                        ),
                        default_value=False,
                    ),
                ),
                initial_col_widths=(92, 240),
                min_col_widths=(72, 120),
            ),
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="behavior_notice_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="behavior_notice_url",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_REF_URL
                        ),
                        widget_type="hyperlink",
                        url=fws_const_chat_template.ONSITE_BEHAVIOR_NOTICE_URL,
                        on_link_click=fws_process.open_url,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="behavior_notice_n",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_N_LABEL
                        ),
                        widget_type="text",
                        height=3,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="behavior_notice_o",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_BEHAVIOR_O_LABEL
                        ),
                        widget_type="text",
                        height=3,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="behavior_notice_shared",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_BEHAVIOR_SHARED
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_BEHAVIOR_SHARED
                        ),
                        default_value=False,
                    ),
                ),
                initial_col_widths=(92, 240),
                min_col_widths=(72, 120),
            ),
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="device_notes_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="device_notes_area",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_DEVICE_NOTES
                        ),
                        widget_type="custom",
                        on_custom_build=self._build_device_notes_in_container,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="device_notes_confirmed",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_FIELD_NOTES_CONFIRMED
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_CHK_DEVICE_NOTES
                        ),
                        default_value=False,
                    ),
                ),
                initial_col_widths=(92, 240),
                min_col_widths=(72, 120),
            ),
        )
        self.sec_pre_meeting = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
                self,
                section_key="onsite_pre_meeting",
                title=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_TITLE
                ),
                done_part_key="is_pre_meeting_done",
                done_label=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DONE_LABEL
                ),
                done_memo_template="",
                blocks=pre_meeting_blocks,
                item_context=self._item_context,
                on_change=partial(self._handle_section_change, "onsite_pre_meeting"),
                on_refresh_dynamic=self._on_pre_meeting_refresh_dynamic,
            )
        )
        self._add_section(self.sec_pre_meeting)

        self.sec_prep = FwsTimelineOnsitePrepSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_prep"),
        )
        self._add_section(self.sec_prep)
    #endregion

    #region Private Methods
    def _on_entry_field_change(self, block_key: str, field_key: str) -> None:
        """
        Summary:
            宿舎前到着・入局チェック変更時に入局連絡報告テキストを自動生成・上書き反映します。
        Description:
            block_key == "entry_form" かつ field_key が arrived_lodging / entered_building の場合のみ
            _build_entry_report_text() で組み立てた文面を sec_entry の entry_report_text へ設定します。
            entry_report_text 自体の手動編集時は上書きせず保持し、直後の変更通知でまとめて保存されます。
        Args:
            block_key: str - 変更が発生したフォームブロック識別キー。
            field_key: str - 変更が発生したフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        # 到着・入局チェック変更時のみ定型文を再生成し、entry_report_text 自体の手動編集は上書きしない
        if block_key != "entry_form" or field_key not in ("arrived_lodging", "entered_building"):
            return
        report_text: str = self._build_entry_report_text()
        self.sec_entry.set_field_value("entry_report_text", report_text)

    def _build_entry_report_text(self) -> str:
        """
        Summary:
            宿舎前到着・入局チェック状態と左ペインビル名から入局連絡報告テキストを組み立てます。
        Description:
            sec_entry の arrived_lodging・entered_building のチェック状態と
            building_name_provider() の取得結果から3パターンの入局連絡定型文を生成し、
            両方未チェック時は空文字列を返却します。
        Args:
            なし
        Returns:
            str - 整形済み入局連絡報告テキスト。
        """
        entry_data: dict[str, Any] = self.sec_entry.get_data()
        arrived_lodging: bool = bool(entry_data["arrived_lodging"])
        entered_building: bool = bool(entry_data["entered_building"])
        building_name: str = self._item_context.providers.building_name_provider().strip()

        if arrived_lodging and entered_building:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_BOTH
            ).format(building_name=building_name)
        if arrived_lodging:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_ARRIVED
            ).format(building_name=building_name)
        if entered_building:
            return fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_ENTRY_REPORT_ENTERED
            ).format(building_name=building_name)
        return ""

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

    def _build_device_notes_in_container(self, frm_container: ttk.Frame) -> None:
        """
        Summary:
            フォームグリッドの custom コンテナ内へ左ペイン機種別の注意事項画像一覧を構築します。
        Description:
            既存画像キャッシュおよびコンテナ内子ウィジェットを破棄した上で、対象機種が0件の場合は
            「注意事項無し」を表示し、1件以上の場合は機種別見出し・拡張子無しファイル名・tk.PhotoImage 画像を
            TargetDeviceGridCellEven.TFrame / TargetDeviceGridCellEven.TLabel スタイル付きで縦並び配置します。
            末尾で on_bind_select によりカード選択イベントを再帰バインドします。
        Args:
            frm_container: ttk.Frame - 機種注意事項画像配置先の custom コンテナフレーム。
        Returns:
            None - 戻り値なし。
        """
        # 再描画時の画像GC回収を防ぐため保持リストを初期化してから子ウィジェットを破棄する
        self._device_note_photos.clear()
        for child in frm_container.winfo_children():
            child.destroy()

        none_text: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PRE_MEETING_DEVICE_NOTES_NONE
        )
        models: list[str] = self._get_unique_device_models()
        if not models:
            lbl_empty: ttk.Label = ttk.Label(
                frm_container,
                text=none_text,
                style="TargetDeviceGridCellEven.TLabel",
                anchor=tk.W,
            )
            lbl_empty.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
            self._item_context.on_bind_select(frm_container)
            return

        indent_px: int = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase.INDENT_PX
        )
        for model_name in models:
            lbl_model: ttk.Label = ttk.Label(
                frm_container,
                text=f"[{model_name}]",
                style="TargetDeviceGridCellEven.TLabel",
                anchor=tk.W,
            )
            lbl_model.pack(fill=tk.X, anchor=tk.W, pady=(2, 1))

            frm_model_notes: ttk.Frame = ttk.Frame(
                frm_container,
                style="TargetDeviceGridCellEven.TFrame",
            )
            frm_model_notes.pack(
                fill=tk.X,
                expand=True,
                padx=(indent_px, 0),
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
                    # 破損ファイルや未サポート形式でも他機種の注意事項表示を継続するためスキップする
                    continue
                loaded_items.append((note_name, photo))

            if not loaded_items:
                lbl_none: ttk.Label = ttk.Label(
                    frm_model_notes,
                    text=none_text,
                    style="TargetDeviceGridCellEven.TLabel",
                    anchor=tk.W,
                )
                lbl_none.pack(fill=tk.X, anchor=tk.W, pady=(0, 2))
                continue

            for note_name, photo in loaded_items:
                # Tk が参照カウントを持たないため Python 側リストへ保持して画像消失を防ぐ
                self._device_note_photos.append(photo)
                lbl_img_name: ttk.Label = ttk.Label(
                    frm_model_notes,
                    text=note_name,
                    style="TargetDeviceGridCellEven.TLabel",
                    anchor=tk.W,
                )
                lbl_img_name.pack(fill=tk.X, anchor=tk.W, pady=(2, 1))
                lbl_img: ttk.Label = ttk.Label(
                    frm_model_notes,
                    image=photo,
                    style="TargetDeviceGridCellEven.TLabel",
                    anchor=tk.W,
                )
                lbl_img.pack(anchor=tk.W, pady=(0, 4))

        self._item_context.on_bind_select(frm_container)

    def _on_pre_meeting_refresh_dynamic(self) -> None:
        """
        Summary:
            左ペイン機器情報変更時に事前打ち合わせセクションの機種注意事項表示を最新化します。
        Description:
            sec_pre_meeting の device_notes_area コンテナを再構築し、device_notes_form グリッドの
            ジオメトリを同期します（直後に GenericSection.refresh_dynamic_parts() が活性/非活性状態を反映します）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_container: ttk.Frame = self.sec_pre_meeting.get_custom_container("device_notes_area")
        self._build_device_notes_in_container(frm_container)
        # 機種増減で custom セル高さが変わるため、再構築直後にグリッド側の行高ジオメトリを再同期する
        self.sec_pre_meeting.sync_form_grid_geometry("device_notes_form")
    #endregion


class FwsTimelineOnsitePrepSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応(準備)（T0013）事前準備セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、事前LED確認要否チェック・
        現行機確認取込ボタン・対象機器報告テキスト・LED確認箇所取込ボタン・LED情報報告テキストを
        それぞれ FormGrid として統一配置し、現行機・予備機確認グリッド群およびLED確認箇所グリッドの
        変更／取込に連動した報告文自動生成（手動微編集内容も保持）と下端の事前準備報告完了チェックを管理します。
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
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_TITLE
            ),
            done_part_key="is_prep_report_done",
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_DONE_LABEL
            ),
            done_memo_template=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_DONE_MEMO
            ),
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.part_prep_top_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 事前LED確認要否チェックフォームグリッドパーツ"""
        self.lbl_current_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 現行機確認見出しラベルパーツ"""
        self.part_prep_import_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 現行機確認取込ボタンフォームグリッドパーツ"""
        self.part_prep_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_timeline_card_chat_template_parts.FwsTimelinePrepDeviceGrid
        ]
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[FwsTimelinePrepDeviceGrid] - 現行機確認グリッドパーツ"""
        self.part_prep_spares: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_timeline_card_chat_template_parts.FwsTimelinePrepSpareGrid
        ]
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[FwsTimelinePrepSpareGrid] - 予備機確認グリッドパーツ"""
        self.part_prep_report_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 対象機器報告テキストフォームグリッドパーツ"""
        self._frm_prep_led_area: ttk.Frame
        """ttk.Frame - 事前LED確認エリアコンテナフレーム"""
        self.lbl_led_check: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - LED確認見出しラベルパーツ"""
        self.part_led_import_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - LED確認箇所取込ボタンフォームグリッドパーツ"""
        self.part_led_check_devices: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_timeline_card_chat_template_parts.FwsTimelineLedCheckDeviceGrid
        ]
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[FwsTimelineLedCheckDeviceGrid] - LED確認箇所グリッドパーツ"""
        self.part_led_report_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - LED情報報告テキストフォームグリッドパーツ"""
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            事前準備セクション全体の状態データ辞書をFormGrid値込みで取得します。
        Description:
            基底クラスの get_data() に加え、part_prep_top_form / part_prep_report_form /
            part_led_report_form の各 FormGrid データをセクション直下キーとしてマージ返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - セクション状態辞書。
        """
        data: dict[str, Any] = super().get_data()
        data.update(self.part_prep_top_form.grid.get_form_data())
        data.update(self.part_prep_report_form.grid.get_form_data())
        data.update(self.part_led_report_form.grid.get_form_data())
        return data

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
        self.part_prep_devices.grid.refresh_candidates()
        self.part_prep_spares.grid.refresh_candidates()
        self.part_led_check_devices.grid.refresh_candidates()
        fws_gui_util_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _create_form_grid_part(
        self,
        parent: ttk.Frame,
        fields: tuple[fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec, ...],
        on_change: Callable[[], None],
        title_text: str = "",
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
        fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
    ]:
        """
        Summary:
            統一列幅設定の FormGrid パーツを生成・構築します。
        Description:
            initial_col_widths=(92, 240)・min_col_widths=(72, 120) および指定見出し文字列で
            FwsViewComponentChatTemplateFormGrid をラップした FwsTimelinePartGrid を構築し返却します。
        Args:
            parent: ttk.Frame - 配置先親フレーム。
            fields: tuple[FwsChatTemplateFormFieldSpec, ...] - フォーム行定義タプル。
            on_change: Callable[[], None] - 入力変更時コールバック。
            title_text: str - グリッド見出し文字列（省略時は空文字）。
        Returns:
            FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 構築済みフォームグリッドパーツ。
        """
        part_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ] = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
            parent,
            grid_factory=partial(
                fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid,
                fields=fields,
                title_text=title_text,
                initial_col_widths=(92, 240),
                min_col_widths=(72, 120),
            ),
            on_change=on_change,
            on_bind_select=self._item_context.on_bind_select,
        )
        part_form.build_ui()
        return part_form

    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            事前準備セクションの中段コンテンツ領域を構築・配置します。
        Description:
            frm_content 直下へ事前LED確認要否 FormGrid、「・現行機確認」見出し配下へ
            現行機確認取込 FormGrid・現行機確認グリッド・予備機確認グリッド・対象機器報告 FormGrid、
            および need_led に連動して一括表示される事前LED確認エリア（LED確認箇所取込 FormGrid・
            LED確認箇所グリッド・LED情報報告 FormGrid）を構築・登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.part_prep_top_form = self._create_form_grid_part(
            frm_content,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="need_led",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_NEED_LED
                    ),
                    widget_type="check",
                    check_text=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_CHK_NEED_LED
                    ),
                    default_value=False,
                ),
            ),
            on_change=self._on_need_led_change,
            title_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_NEED_LED_TITLE
            ),
        )
        self.part_prep_top_form.pack(fill=tk.X, expand=True, pady=(0, 4))
        self._register_content_part("", self.part_prep_top_form)

        self.lbl_current_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_CURRENT_HEADING
            ),
        )
        self.lbl_current_devices.build_ui()
        self.lbl_current_devices.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_current_devices)

        self.part_prep_import_form = self._create_form_grid_part(
            frm_content,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="prep_import",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_IMPORT_CURRENT
                    ),
                    widget_type="button",
                    button_text=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_BTN_GENERATE
                    ),
                    on_button_click=self._on_prep_generate_click,
                ),
            ),
            on_change=self._notify_change,
        )
        self.part_prep_import_form.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._register_content_part("", self.part_prep_import_form)

        self.part_prep_devices = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
            frm_content,
            grid_factory=partial(
                fws_view_timeline_card_chat_template_parts.FwsTimelinePrepDeviceGrid,
                device_provider=self._item_context.providers.device_provider,
            ),
            on_change=self._on_prep_devices_or_spares_change,
            on_bind_select=self._item_context.on_bind_select,
        )
        self.part_prep_devices.build_ui()
        self.part_prep_devices.pack(fill=tk.X, expand=True, padx=(self.INDENT_PX, 0), pady=(2, 4))
        self._register_content_part("prep_devices", self.part_prep_devices)

        self.part_prep_spares = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
            frm_content,
            grid_factory=partial(
                fws_view_timeline_card_chat_template_parts.FwsTimelinePrepSpareGrid,
                onsite_spare_provider=self._item_context.providers.onsite_spare_provider,
            ),
            on_change=self._on_prep_devices_or_spares_change,
            on_bind_select=self._item_context.on_bind_select,
        )
        self.part_prep_spares.build_ui()
        self.part_prep_spares.pack(fill=tk.X, expand=True, pady=(2, 4))
        self._register_content_part("prep_spares", self.part_prep_spares)

        self.part_prep_report_form = self._create_form_grid_part(
            frm_content,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="prep_report_text",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_REPORT_DEVICE
                    ),
                    widget_type="text",
                    height=12,
                ),
            ),
            on_change=self._notify_change,
        )
        self.part_prep_report_form.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._register_content_part("", self.part_prep_report_form)

        self._frm_prep_led_area = ttk.Frame(frm_content)
        self.lbl_led_check = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self._frm_prep_led_area,
            label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_LED_HEADING
            ),
        )
        self.lbl_led_check.build_ui()
        self.lbl_led_check.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_led_check)

        self.part_led_import_form = self._create_form_grid_part(
            self._frm_prep_led_area,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="led_import",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_IMPORT_LED
                    ),
                    widget_type="button",
                    button_text=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_BTN_LED_GENERATE
                    ),
                    on_button_click=self._on_led_generate_click,
                ),
            ),
            on_change=self._notify_change,
        )
        self.part_led_import_form.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._register_content_part("", self.part_led_import_form)

        self.part_led_check_devices = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
                self._frm_prep_led_area,
                grid_factory=partial(
                    fws_view_timeline_card_chat_template_parts.FwsTimelineLedCheckDeviceGrid,
                    device_provider=self._item_context.providers.device_provider,
                    on_folder_click=self._item_context.providers.on_folder_click,
                    on_file_double_click=self._item_context.providers.on_file_double_click,
                    checksheet_path_resolver=self._item_context.providers.checksheet_path_resolver,
                ),
                on_change=self._on_led_devices_change,
                on_bind_select=self._item_context.on_bind_select,
            )
        )
        self.part_led_check_devices.build_ui()
        self.part_led_check_devices.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._register_content_part("led_check_devices", self.part_led_check_devices)

        self.part_led_report_form = self._create_form_grid_part(
            self._frm_prep_led_area,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="led_report_text",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0013_PREP_FIELD_REPORT_LED
                    ),
                    widget_type="text",
                    height=10,
                ),
            ),
            on_change=self._notify_change,
        )
        self.part_led_report_form.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(2, 4),
        )
        self._register_content_part("", self.part_led_report_form)

    def _restore_extra_state(self, data: Any) -> None:
        """
        Summary:
            事前準備セクションのFormGrid値およびLED確認エリア表示状態を復元データに合わせて同期します。
        Description:
            data が dict の場合は part_prep_top_form / part_prep_report_form / part_led_report_form へ
            保存済み値をそのまま復元し（自動再生成は走らせず手動微編集内容を保持）、
            need_led の状態に応じて事前LED確認エリアの表示・非表示を同期します。
        Args:
            data: Any - セクション状態データ。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(data, dict):
            # 復元時は自動再生成を走らせず、保存済みの報告文（手動微編集内容含む）をそのまま復元する
            self.part_prep_top_form.grid.set_form_data(data)
            self.part_prep_report_form.grid.set_form_data(data)
            self.part_led_report_form.grid.set_form_data(data)
        self._sync_prep_led_visibility()

    def _get_part_value(self, part_key: str) -> str:
        """
        Summary:
            メモ転記テンプレート内のプレースホルダーキーに対応する現在値を取得します。
        Description:
            各 FormGrid（part_prep_top_form / part_prep_report_form / part_led_report_form）から
            該当キーを検索し、一致すれば現在値を返却します。未該当時は基底クラスへ委譲します。
        Args:
            part_key: str - 参照対象パーツキー名。
        Returns:
            str - パーツ現在値文字列。
        """
        for part_form in (
            self.part_prep_top_form,
            self.part_prep_report_form,
            self.part_led_report_form,
        ):
            if part_form.grid.has_field(part_key):
                val: Any = part_form.grid.get_field_value(part_key)
                return "" if val is None else str(val)
        return super()._get_part_value(part_key)

    def _refresh_prep_report_text(self) -> None:
        """
        Summary:
            現行機・予備機確認グリッドおよびLED確認要否の現在値から対象機器報告テキストを再生成します。
        Description:
            _build_prep_report_text() で組み立てた文面を part_prep_report_form の prep_report_text へ
            設定し、テーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_prep_report_form.grid.set_field_value(
            "prep_report_text",
            self._build_prep_report_text(),
        )
        fws_gui_util_style.apply_widget_theme(self.part_prep_report_form)

    def _refresh_led_report_text(self) -> None:
        """
        Summary:
            LED確認箇所グリッドの現在値からLED情報報告テキストを再生成します。
        Description:
            _build_led_report_text() で組み立てた文面を part_led_report_form の led_report_text へ
            設定し、テーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_led_report_form.grid.set_field_value(
            "led_report_text",
            self._build_led_report_text(),
        )
        fws_gui_util_style.apply_widget_theme(self.part_led_report_form)

    def _on_need_led_change(self) -> None:
        """
        Summary:
            事前LED確認要否チェック変更時にLED確認エリア表示と対象機器報告テキストを同期し通知します。
        Description:
            need_led の状態変化に応じて事前LED確認エリアの表示・非表示を切り替えた上で
            _refresh_prep_report_text() で冒頭文を更新し、表示状態が変化した場合は全体へテーマを再適用して
            _notify_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        want_visible: bool = bool(self.part_prep_top_form.grid.get_field_value("need_led"))
        is_visible: bool = self._frm_prep_led_area.winfo_manager() != ""
        # 表示切替が発生した場合のみパック配置と全体テーマを再適用して不要な再描画負荷を抑える
        if want_visible != is_visible:
            self._sync_prep_led_visibility()
        self._refresh_prep_report_text()
        if want_visible != is_visible:
            fws_gui_util_style.apply_widget_theme(self)
        self._notify_change()

    def _sync_prep_led_visibility(self) -> None:
        """
        Summary:
            事前LED確認要否チェック状態に応じてLED確認エリアの表示を同期します。
        Description:
            need_led が True の場合は part_prep_report_form 直下に _frm_prep_led_area を配置表示し、
            False の場合は pack_forget() で非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if bool(self.part_prep_top_form.grid.get_field_value("need_led")):
            self._frm_prep_led_area.pack(
                after=self.part_prep_report_form,
                fill=tk.X,
                padx=0,
                pady=(2, 4),
            )
        else:
            self._frm_prep_led_area.pack_forget()

    def _on_prep_devices_or_spares_change(self) -> None:
        """
        Summary:
            現行機確認または予備機確認グリッド編集時に対象機器報告テキストを自動再生成し保存通知します。
        Description:
            _refresh_prep_report_text() で報告文を更新した上で _notify_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._refresh_prep_report_text()
        self._notify_change()

    def _on_prep_generate_click(self) -> None:
        """
        Summary:
            事前準備の現行機確認内容取込ボタン押下時に現行機・予備機グリッドを取り込み報告文を自動生成します。
        Description:
            device_provider および onsite_spare_provider から最新データを取得して現行機・予備機確認グリッドへ
            明細行を再構築し、_refresh_prep_report_text() で対象機器報告テキストを再生成した上で
            テーマ適用および即時保存通知を実行します。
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
                "parts": (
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
        self._refresh_prep_report_text()
        fws_gui_util_style.apply_widget_theme(self)
        self._notify_change()

    def _on_led_devices_change(self) -> None:
        """
        Summary:
            LED確認箇所グリッド編集時にLED情報報告テキストを自動再生成し保存通知します。
        Description:
            _refresh_led_report_text() でLED情報報告文を更新した上で _notify_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._refresh_led_report_text()
        self._notify_change()

    def _on_led_generate_click(self) -> None:
        """
        Summary:
            LED確認箇所取込ボタン押下時に現行機確認グリッドからLED確認箇所を取り込み報告文を自動生成します。
        Description:
            part_prep_devices.get_data() から先頭行順にホスト名と機種名を取得し、
            機種名から解決したチェックシートパスを添えて part_led_check_devices.set_data() で置き換え補完し、
            _refresh_led_report_text() でLED情報報告テキストを再生成した上でテーマ適用および即時保存通知を実行します。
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
        self._refresh_led_report_text()
        fws_gui_util_style.apply_widget_theme(self)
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
            現行機・予備機確認グリッドの現在値から事前準備報告テキストを組み立てます。
        Description:
            事前LED確認要否チェックに応じた冒頭文と、現行機（ラック・ホスト名・筐体シリアル・
            パーツ別シリアル）および予備機（背番号・シリアル）を丸数字付きで整形して返却します。
        Args:
            なし
        Returns:
            str - 整形済み事前準備報告テキスト。
        """
        need_led: bool = bool(self.part_prep_top_form.grid.get_field_value("need_led"))
        intro_line: str = (
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_INTRO_LED
            )
            if need_led
            else fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_INTRO_NO_LED
            )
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
        part_fallback_name: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_REPORT_PART_FALLBACK
        )

        for idx, device in enumerate(prep_devices):
            # 機器ごとに丸数字を割り当て、パーツ別シリアルをパーツ名単位でグルーピングする
            mark: str = fws_view_timeline_card_chat_template_parts.format_circled_index(idx)
            racks.append((mark, str(device.get("rack_name", "")).strip()))
            hostnames.append((mark, str(device.get("hostname", "")).strip()))
            serials.append((mark, str(device.get("serial_number", "")).strip()))
            for part in fws_view_timeline_card_chat_template_parts.filter_valid_planned_parts(
                device.get("parts"),
            ):
                part_name: str = part["part_name"] or part_fallback_name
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

        if prep_spares:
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
            LED確認箇所グリッドの現在値からLED情報報告テキストを組み立てます。
        Description:
            part_led_check_devices の各機器についてホスト名とLED明細行（開始No〜終了No・名称・状態）を
            抽出し、番号が空の行を除外して整形済みテキストを返却します。
        Args:
            なし
        Returns:
            str - 整形済みLED情報報告テキスト。
        """
        led_devices: list[dict[str, Any]] = self.part_led_check_devices.get_data()
        host_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_LED_REPORT_HOST_LABEL
        )
        status_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0013_PREP_LED_REPORT_STATUS_LABEL
        )
        lines: list[str] = []

        for idx, device in enumerate(led_devices):
            hostname: str = str(device.get("hostname", "")).strip()
            mark: str = fws_view_timeline_card_chat_template_parts.format_circled_index(idx)
            lines.append(host_label)
            lines.append(f"　{mark}{hostname}")
            lines.append(status_label)

            raw_rows: Any = device.get("led_rows", [])
            if not isinstance(raw_rows, list):
                continue
            for row in raw_rows:
                if not isinstance(row, dict):
                    continue
                start_no: str = str(row.get("start_no", "")).strip()
                end_no: str = str(row.get("end_no", "")).strip()
                # 開始No・終了Noの双方が未入力の空行は報告対象外として除外する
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
#endregion
