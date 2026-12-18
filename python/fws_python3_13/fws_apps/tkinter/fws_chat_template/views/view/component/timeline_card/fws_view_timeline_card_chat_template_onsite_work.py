"""
Summary:
    現地対応(作業)（T0015）タスクカード本体モジュール。
Description:
    T0015「現地対応(作業)」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateOnsiteWork）、
    作業開始セクション・作業工程ブロッククラス（FormGrid＋2階層交換パーツグリッド構成）、
    および汎用セクション定義による作業完了セクションを定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, cast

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
class FwsViewTimelineCardChatTemplateOnsiteWork(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        現地対応(作業)（T0015）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承し、作業開始（onsite_work）および
        作業完了（onsite_complete）の2セクションを構築・集約管理します。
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
        self.sec_work: FwsTimelineOnsiteWorkSection
        """FwsTimelineOnsiteWorkSection - 作業開始セクション"""
        self.sec_complete: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 作業完了汎用セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            現地対応(作業)カードのUIを構築・配置します。
        Description:
            作業開始セクション（onsite_work）および宣言的定義による作業完了汎用セクション
            （onsite_complete）をこの順で構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sec_work = FwsTimelineOnsiteWorkSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_work"),
        )
        self._add_section(self.sec_work)

        complete_blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="complete_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_FORM_TITLE
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="result_received_text",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_RESULT_HEADING
                        ),
                        widget_type="text",
                        height=4,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="result_summary",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_FIELD_RESULT
                        ),
                        widget_type="entry",
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="leaving_report_text",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_LEAVING_HEADING
                        ),
                        widget_type="text",
                        height=4,
                        default_value=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_COMPLETE_LEAVING_DEFAULT
                        ),
                    ),
                ),
                initial_col_widths=(112, 204),
                min_col_widths=(88, 120),
            ),
        )
        self.sec_complete = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
                self,
                section_key="onsite_complete",
                title=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_TITLE
                ),
                done_part_key="is_leaving_report_done",
                done_label=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_LABEL
                ),
                done_memo_template=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_MEMO
                ),
                blocks=complete_blocks,
                item_context=self._item_context,
                on_change=partial(self._handle_section_change, "onsite_complete"),
                done_prepend_memo_template=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_COMPLETE_DONE_PREPEND_MEMO
                ),
            )
        )
        self._add_section(self.sec_complete)
    #endregion


class FwsTimelineOnsiteWorkSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        現地対応(作業)（T0015）作業開始セクションクラス。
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
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_TITLE
            ),
            done_part_key="is_all_work_done",
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_DONE_LABEL
            ),
            done_memo_template="",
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
            part_work_blocks 配下の各 FwsTimelineOnsiteWorkBlock に対して refresh_candidates() を
            呼び出し、現在テーマを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for block in self.part_work_blocks.blocks:
            cast(FwsTimelineOnsiteWorkBlock, block).refresh_candidates()
        fws_gui_util_style.apply_widget_theme(self)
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
            add_button_text="工程追加",
        )
        self.part_work_blocks.build_ui()
        self.part_work_blocks.pack(fill=tk.X, pady=(2, 4))
        self._register_content_part("work_blocks", self.part_work_blocks)

    def _create_work_block(
        self,
        block_data: dict[str, Any],
    ) -> FwsTimelineOnsiteWorkBlock:
        """
        Summary:
            作業工程データ辞書から FwsTimelineOnsiteWorkBlock を生成します。
        Description:
            part_work_blocks.frm_blocks を親として、初期データおよび part_work_blocks の
            削除・D&Dコールバックを引き継いだ作業工程ブロックを生成し返却します。
        Args:
            block_data: dict[str, Any] - 工程ブロック初期データ辞書。
        Returns:
            FwsTimelineOnsiteWorkBlock - 生成された作業工程ブロックインスタンス。
        """
        return FwsTimelineOnsiteWorkBlock(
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


class FwsTimelineOnsiteWorkBlock(fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase):
    """
    Summary:
        現地対応(作業)（T0015）作業開始セクションの1作業工程ブロッククラス。
    Description:
        _FwsTimelineDraggableBlockBase を継承したボーダー付きフレームとして、
        「⠿」D&D・削除ヘッダ（作業 #1〜）、作業種類選択・作業内容入力・作業内容確認（工程外作業時のみ）・
        作業開始報告・各種抜去作業開始報告（ヒューズ／電源ケーブル／通信ケーブル）・作業完了報告の各 FormGrid、
        および2階層の交換パーツ一覧グリッド（FwsTimelineWorkReplacePartGrid）を管理します。
        報告文3項目は入力変更に応じて自動更新しつつ手動編集内容を保護します。
    """

    INDENT_PX: int = (
        fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase.INDENT_PX
    )
    """int - ブロック内インデント幅（px）"""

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
            ドラッグヘッダ付き枠付きフレームを初期化し、初期データ・コンテキスト・
            自動報告文保護用キャッシュおよび各グリッドパーツ参照属性を初期化します。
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
            title_prefix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_BLOCK_TITLE_PREFIX
            ),
            on_change=on_change,
            on_delete=on_delete,
            on_drag_press=on_drag_press,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            on_bind_select=on_bind_select,
            **kwargs,
        )
        self._work_type_normal: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_TYPE_NORMAL
        )
        """str - 作業種別（通常作業）"""
        self._work_type_extra: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_TYPE_EXTRA
        )
        """str - 作業種別（工程外作業）"""
        self._work_types: tuple[str, ...] = (self._work_type_normal, self._work_type_extra)
        """tuple[str, ...] - 作業種別コンボボックス選択肢"""
        self._removal_start_specs: tuple[tuple[str, str, str, str], ...] = (
            (
                "need_fuse",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_FUSE
                ),
                "fuse_start_report_text",
                "is_fuse_start_done",
            ),
            (
                "need_power_cable",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_POWER_CABLE
                ),
                "power_cable_start_report_text",
                "is_power_cable_start_done",
            ),
            (
                "need_comm_cable",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_COMM_CABLE
                ),
                "comm_cable_start_report_text",
                "is_comm_cable_start_done",
            ),
        )
        """tuple[tuple[str, str, str, str], ...] - 各種抜去連動開始報告定義（要否キー, 種別名, 開始報告テキストキー, 開始報告完了キー）"""
        need_removal_tpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_NEED_REMOVAL
        )
        self._confirm_check_specs: tuple[tuple[str, str], ...] = (
            *(
                (need_key, need_removal_tpl.format(item_label=item_label))
                for need_key, item_label, _, _ in self._removal_start_specs
            ),
            (
                "need_parts",
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_NEED_PARTS
                ),
            ),
        )
        """tuple[tuple[str, str], ...] - 確認事項チェック定義（保存キー, 表示文言）"""
        self._confirm_checks_container: ttk.Frame
        """ttk.Frame - 作業内容入力フォームの確認事項カスタムコンテナフレーム"""
        self._confirm_check_vars: dict[str, tk.BooleanVar] = {}
        """dict[str, tk.BooleanVar] - 確認事項4チェックのBooleanVar辞書"""
        self._confirm_check_buttons: dict[str, ttk.Checkbutton] = {}
        """dict[str, ttk.Checkbutton] - 確認事項4チェックのCheckbutton辞書"""
        self._initial_block_data: dict[str, Any] = dict(block_data)
        """dict[str, Any] - 初期復元用ブロックデータ辞書"""
        self._item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = item_context
        """fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext - カードアイテムコンテキスト"""
        self._last_auto_confirm_report: str | None = ""
        """str | None - 前回自動生成した作業内容確認報告文（手動編集時は None）"""
        self._last_auto_start_report: str | None = ""
        """str | None - 前回自動生成した作業開始報告文（手動編集時は None）"""
        self._last_auto_end_report: str | None = ""
        """str | None - 前回自動生成した作業完了報告文（手動編集時は None）"""
        self._form_parts: list[
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
                fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
            ]
        ] = []
        """list[FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid]] - ブロック内フォームグリッド一覧"""
        self.part_work_type_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 作業種類選択フォームグリッド"""
        self.part_work_content_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 作業内容入力フォームグリッド"""
        self._frm_extra_work_confirm_area: ttk.Frame
        """ttk.Frame - 工程外作業時作業内容確認エリアコンテナフレーム"""
        self.part_work_confirm_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 作業内容確認フォームグリッド"""
        self.part_work_start_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 作業開始報告フォームグリッド"""
        self._removal_widgets: dict[
            str,
            tuple[
                ttk.Frame,
                fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
                    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
                ],
            ],
        ] = {}
        """dict[str, tuple[ttk.Frame, FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid]]] - 各種抜去連動開始報告フォーム管理辞書"""
        self._frm_parts_replace_area: ttk.Frame
        """ttk.Frame - パーツ交換確認エリアコンテナフレーム"""
        self.part_replace_parts: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_timeline_card_chat_template_parts.FwsTimelineWorkReplacePartGrid
        ]
        """FwsTimelinePartGrid[FwsTimelineWorkReplacePartGrid] - 交換パーツ一覧2階層グリッド"""
        self.part_work_end_form: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ]
        """FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 作業完了報告フォームグリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            作業工程ブロック内のUIを構築・配置し、初期データを適用します。
        Description:
            ドラッグ＆削除ヘッダ直下に、batch_geometry_sync() によるバッチ保護下で
            作業種類選択・作業内容入力の各 FormGrid を配置し、
            工程外作業時用作業内容確認エリア、作業開始報告 FormGrid、各種抜去作業開始報告エリア、
            交換パーツ2階層グリッドエリア、および作業完了報告 FormGrid を構築して初期データを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._form_parts.clear()
        self._removal_widgets.clear()
        self._confirm_check_vars.clear()
        self._confirm_check_buttons.clear()
        self._build_drag_header()

        confirm_item_label: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_CONFIRM_ITEM
        )

        # 複数FormGridの連続構築・初期値復元中に無駄なレイアウト再計算が連鎖しないよう一括保護する
        with fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase.batch_geometry_sync():
            self.part_work_type_form = self._create_form_grid_part(
                self,
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_TYPE_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="work_type",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_WORK_TYPE
                        ),
                        widget_type="combo",
                        combo_values=self._work_types,
                        combo_readonly=True,
                        default_value=self._work_type_normal,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="is_final_step",
                        label=confirm_item_label,
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_FINAL_STEP
                        ),
                        default_value=False,
                    ),
                ),
                on_change=self.on_change,
                on_field_change=self._on_work_type_field_change,
            )
            self.part_work_type_form.pack(fill=tk.X, expand=True, pady=(2, 2))

            content_fields: tuple[fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec, ...] = (
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="work_content_input",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_WORK_CONTENT
                    ),
                    widget_type="text",
                    height=4,
                ),
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="has_branch_no",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_HAS_BRANCH
                    ),
                    widget_type="check",
                    check_text=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_HAS_BRANCH
                    ),
                    default_value=False,
                ),
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="branch_numbers_text",
                    label=fws_const_chat_template.get_code_const(
                        fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_BRANCH_DETAIL
                    ),
                    widget_type="text",
                    height=3,
                ),
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="work_confirm_checks",
                    label=confirm_item_label,
                    widget_type="custom",
                    on_custom_build=self._build_confirm_checks_in_container,
                ),
            )
            self.part_work_content_form = self._create_form_grid_part(
                self,
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_CONTENT_HEADING
                ),
                fields=content_fields,
                on_change=self.on_change,
                on_field_change=self._on_content_field_change,
                initial_col_widths=(112, 220),
                min_col_widths=(88, 120),
            )
            self._sync_confirm_check_styles()
            self.part_work_content_form.pack(fill=tk.X, expand=True, pady=(2, 2))

            report_label: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_REPORT_TEXT
            )
            complete_done_label: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_COMPLETE_DONE
            )

            self._frm_extra_work_confirm_area = ttk.Frame(self)
            self.part_work_confirm_form = self._create_form_grid_part(
                self._frm_extra_work_confirm_area,
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_CONFIRM_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="work_confirm_report_text",
                        label=report_label,
                        widget_type="text",
                        height=4,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="is_work_confirm_done",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_FIELD_CONFIRM_DONE
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_CONFIRM_DONE
                        ),
                        default_value=False,
                    ),
                ),
                on_change=self.on_change,
            )
            self.part_work_confirm_form.pack(fill=tk.X, expand=True)

            self.part_work_start_form = self._create_form_grid_part(
                self,
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_START_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="work_start_report_text",
                        label=report_label,
                        widget_type="text",
                        height=4,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="is_work_start_done",
                        label=complete_done_label,
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_START_DONE
                        ),
                        default_value=False,
                    ),
                ),
                on_change=self.on_change,
                on_field_change=self._on_start_field_change,
            )
            self.part_work_start_form.pack(fill=tk.X, expand=True, padx=(self.INDENT_PX, 0), pady=(2, 2))

            removal_grid_tpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_GRID_TITLE
            )
            removal_default_tpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_REMOVAL_DEFAULT_TEXT
            )
            removal_done_tpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_REMOVAL_DONE
            )
            for need_key, item_label, report_key, done_key in self._removal_start_specs:
                frm_area: ttk.Frame = ttk.Frame(self)
                part_removal_form = self._create_form_grid_part(
                    frm_area,
                    title_text=removal_grid_tpl.format(item_label=item_label),
                    fields=(
                        fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                            key=report_key,
                            label=report_label,
                            widget_type="text",
                            height=3,
                            default_value=removal_default_tpl.format(item_label=item_label),
                        ),
                        fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                            key=done_key,
                            label=complete_done_label,
                            widget_type="check",
                            check_text=removal_done_tpl.format(item_label=item_label),
                            default_value=False,
                        ),
                    ),
                    on_change=self.on_change,
                )
                part_removal_form.pack(fill=tk.X, expand=True)
                self._removal_widgets[need_key] = (frm_area, part_removal_form)

            self._frm_parts_replace_area = ttk.Frame(self)
            self.part_replace_parts = fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid(
                self._frm_parts_replace_area,
                grid_factory=partial(
                    fws_view_timeline_card_chat_template_parts.FwsTimelineWorkReplacePartGrid,
                    onsite_spare_provider=self._item_context.providers.onsite_spare_provider,
                ),
                on_change=self._on_replace_parts_change,
                on_bind_select=self._on_bind_select,
            )
            self.part_replace_parts.build_ui()
            self.part_replace_parts.pack(fill=tk.X, expand=True)
            self._register_part("replace_parts", self.part_replace_parts)

            self.part_work_end_form = self._create_form_grid_part(
                self,
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_END_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="work_end_report_text",
                        label=report_label,
                        widget_type="text",
                        height=5,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="is_work_end_done",
                        label=complete_done_label,
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0015_WORK_CHK_END_DONE
                        ),
                        default_value=False,
                    ),
                ),
                on_change=self.on_change,
                on_field_change=self._on_end_field_change,
            )
            self.part_work_end_form.pack(fill=tk.X, expand=True, padx=(self.INDENT_PX, 0), pady=(2, 2))

            self.set_data(self._initial_block_data)

    def refresh_candidates(self) -> None:
        """
        Summary:
            交換パーツ一覧グリッドの背番号候補一覧を最新状態へ更新します。
        Description:
            part_replace_parts.grid の refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_replace_parts.grid.refresh_candidates()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            工程ブロック内の全入力値を辞書形式で取得します。
        Description:
            全 FormGrid のフォーム値・確認事項4チェック値および replace_parts の2階層グリッドデータを
            フラット辞書へ統合して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 工程ブロック状態辞書。
        """
        data: dict[str, Any] = {}
        for form_part in self._form_parts:
            data.update(form_part.grid.get_form_data())
        for need_key, chk_var in self._confirm_check_vars.items():
            data[need_key] = bool(chk_var.get())
        data["replace_parts"] = self.part_replace_parts.get_data()
        return data

    def set_data(self, data: Any) -> None:
        """
        Summary:
            保存済み辞書データから工程ブロック内の全入力値・表示・活性状態および自動生成保護状態を復元します。
        Description:
            data が dict の場合は全 FormGrid・確認事項4チェックおよび交換パーツグリッドへ値を反映し、
            非 dict 時は初期値へクリアします。
            その後条件付き表示エリアと枝番活性状態を同期し、need_parts=True かつ交換パーツ0件時は初期1行を追加し、
            保存済み報告文の自動生成一致判定から _last_auto_* を設定します。
        Args:
            data: Any - 工程ブロック状態辞書。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(data, dict):
            for form_part in self._form_parts:
                form_part.grid.set_form_data(data)
            for need_key, chk_var in self._confirm_check_vars.items():
                chk_var.set(bool(data.get(need_key, False)))
            raw_replace: Any = data.get("replace_parts", [])
            self.part_replace_parts.set_data(raw_replace if isinstance(raw_replace, list) else [])
        else:
            for form_part in self._form_parts:
                form_part.grid.clear_rows()
            for chk_var in self._confirm_check_vars.values():
                chk_var.set(False)
            self.part_replace_parts.set_data([])

        self._sync_conditional_areas()
        # パーツ交換要ONかつ明細0件のときは、入力を即開始できるよう初期1行を自動補完する
        if self._get_need_parts() and len(self.part_replace_parts.grid.rows) == 0:
            self.part_replace_parts.grid.add_row()
        self._sync_branch_state()
        # 復元直後の各報告文と想定生成値を照合し、手動編集保護キャッシュの初期状態を判定する
        self._sync_last_auto_reports_from_state()

    def clear_values(self) -> None:
        """
        Summary:
            工程ブロック内の全入力項目を初期値へクリアします。
        Description:
            最後の1件削除時に呼び出され、全 FormGrid・確認事項4チェックおよび交換パーツグリッドを初期値へ戻し、
            自動報告文キャッシュ・条件付き表示エリア・作業枝番テキストの活性状態を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for form_part in self._form_parts:
            form_part.grid.clear_rows()
        for chk_var in self._confirm_check_vars.values():
            chk_var.set(False)
        self.part_replace_parts.set_data([])
        self._last_auto_confirm_report = ""
        self._last_auto_start_report = ""
        self._last_auto_end_report = ""
        self._sync_conditional_areas()
        self._sync_branch_state()

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            工程ブロック内の全グリッド・ヘッダおよび作業枝番テキストの活性/非活性を切り替えます。
        Description:
            ヘッダ操作、全 FormGrid（確認事項カスタム行のチェックボタン含む）および交換パーツグリッドへ
            活性状態を伝播し、_sync_branch_state() で枝番チェックに応じた活性状態を維持した上でテーマを適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)
        self._set_header_disabled(self._is_disabled)
        for form_part in self._form_parts:
            form_part.set_disabled(self._is_disabled)
        self.part_replace_parts.set_disabled(self._is_disabled)
        self._sync_branch_state()
        fws_gui_util_style.apply_widget_theme(self)

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            工程ブロック内の全グリッドへテーマ再適用とジオメトリ同期を伝播します。
        Description:
            全 FormGrid および交換パーツグリッドの refresh_theme(sync_layout=sync_layout) を呼び出し、
            確認事項カスタムチェックボタンのストライプスタイルを同期します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        for form_part in self._form_parts:
            form_part.refresh_theme(sync_layout=sync_layout)
        self._sync_confirm_check_styles()
        self.part_replace_parts.refresh_theme(sync_layout=sync_layout)
    #endregion

    #region Private Methods
    def _create_form_grid_part(
        self,
        parent: tk.Widget,
        fields: tuple[fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec, ...],
        on_change: Callable[[], None],
        title_text: str = "",
        on_field_change: Callable[[str], None] | None = None,
        initial_col_widths: tuple[int, ...] = (92, 240),
        min_col_widths: tuple[int, ...] = (72, 120),
    ) -> fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
        fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
    ]:
        """
        Summary:
            統一構成の FormGrid パーツを生成・構築して _form_parts へ登録します。
        Description:
            指定された見出し・列幅・フィールド定義・フィールド変更コールバックで
            FwsViewComponentChatTemplateFormGrid をラップした FwsTimelinePartGrid を構築し、
            _form_parts リストへ追加した上で返却します。
        Args:
            parent: tk.Widget - 配置先親ウィジェット。
            fields: tuple[FwsChatTemplateFormFieldSpec, ...] - フォーム行定義タプル。
            on_change: Callable[[], None] - 入力変更時コールバック。
            title_text: str - グリッド見出し文字列（省略時は空文字）。
            on_field_change: Callable[[str], None] | None - フィールド単位変更通知コールバック（省略時は None）。
            initial_col_widths: tuple[int, ...] - 初期列幅タプル（デフォルト (92, 240)）。
            min_col_widths: tuple[int, ...] - 最小列幅タプル（デフォルト (72, 120)）。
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
                initial_col_widths=initial_col_widths,
                min_col_widths=min_col_widths,
                on_field_change=on_field_change,
            ),
            on_change=on_change,
            on_bind_select=self._on_bind_select,
        )
        part_form.build_ui()
        self._form_parts.append(part_form)
        return part_form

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

    def _is_extra_work(self) -> bool:
        """
        Summary:
            現在の作業種別が「工程外作業」であるかを判定します。
        Description:
            part_work_type_form の work_type 値が _work_type_extra と一致するかを返却します。
        Args:
            なし
        Returns:
            bool - 工程外作業選択時は True。
        """
        return str(self.part_work_type_form.grid.get_field_value("work_type")) == self._work_type_extra

    def _build_confirm_checks_in_container(self, frm_container: ttk.Frame) -> None:
        """
        Summary:
            作業内容入力グリッドの確認事項カスタムセル内へ4つのチェックボタンを縦1列で配置します。
        Description:
            _confirm_check_specs の定義順（need_fuse, need_power_cable, need_comm_cable, need_parts）で
            tk.BooleanVar と ttk.Checkbutton を生成して縦1列に配置し、カード選択バインドを行います。
        Args:
            frm_container: ttk.Frame - 配置先の custom コンテナフレーム。
        Returns:
            None - 戻り値なし。
        """
        self._confirm_checks_container = frm_container

        for need_key, check_text in self._confirm_check_specs:
            chk_var: tk.BooleanVar = tk.BooleanVar(value=False)
            chk_widget: ttk.Checkbutton = ttk.Checkbutton(
                frm_container,
                text=check_text,
                variable=chk_var,
                command=partial(self._on_confirm_check_click, need_key),
                style="TargetDeviceGridCellEven.TCheckbutton",
            )
            chk_widget.pack(anchor=tk.W, fill=tk.X, pady=1)
            self._confirm_check_vars[need_key] = chk_var
            self._confirm_check_buttons[need_key] = chk_widget

        self._item_context.on_bind_select(frm_container)

    def _sync_confirm_check_styles(self) -> None:
        """
        Summary:
            確認事項4チェックボタンの背景スタイルを親 custom コンテナのストライプスタイルと同期します。
        Description:
            _confirm_checks_container の現在スタイル（Even / Odd）に応じて
            TargetDeviceGridCellEven/Odd.TCheckbutton を各チェックボタンへ適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        container_style: str = str(self._confirm_checks_container.cget("style"))
        check_style: str = (
            "TargetDeviceGridCellOdd.TCheckbutton"
            if container_style == "TargetDeviceGridCellOdd.TFrame"
            else "TargetDeviceGridCellEven.TCheckbutton"
        )
        for chk_button in self._confirm_check_buttons.values():
            chk_button.configure(style=check_style)

    def _on_confirm_check_click(self, need_key: str) -> None:
        """
        Summary:
            確認事項カスタム行のチェックボックス押下時に連動表示更新と上位変更通知を実行します。
        Description:
            _on_content_field_change(need_key) で抜去作業開始報告エリアや交換パーツグリッドの表示・
            完了報告文を更新した上で、on_change() を呼び出します。
        Args:
            need_key: str - 押下された確認事項キー名。
        Returns:
            None - 戻り値なし。
        """
        self._on_content_field_change(need_key)
        self.on_change()

    def _get_confirm_check_value(self, need_key: str) -> bool:
        """
        Summary:
            確認事項カスタム行に配置された指定キーのチェック状態を返却します。
        Description:
            _confirm_check_vars から need_key に対応する BooleanVar 値を取得し bool で返却します。
        Args:
            need_key: str - 確認事項チェックキー名。
        Returns:
            bool - チェック状態。
        """
        return bool(self._confirm_check_vars[need_key].get())

    def _get_need_parts(self) -> bool:
        """
        Summary:
            現在のパーツ交換要否チェック状態を返却します。
        Description:
            確認事項カスタム行の need_parts 値を bool で返却します。
        Args:
            なし
        Returns:
            bool - パーツ交換要否チェックが ON の場合は True。
        """
        return self._get_confirm_check_value("need_parts")

    def _get_is_final_step(self) -> bool:
        """
        Summary:
            現在の最終工程チェック状態を返却します。
        Description:
            part_work_type_form の is_final_step 値を bool で返却します。
        Args:
            なし
        Returns:
            bool - 最終工程チェックが ON の場合は True。
        """
        return bool(self.part_work_type_form.grid.get_field_value("is_final_step"))

    def _get_work_end_header(self) -> str:
        """
        Summary:
            最終工程チェック状態に応じた作業完了報告見出し文字列を返却します。
        Description:
            基本見出し（T0015_030）に対して、is_final_step が True の場合は
            現地最終作業完了見出し（T0015_062）を連結して返却します。
        Args:
            なし
        Returns:
            str - 作業完了報告見出し文字列。
        """
        base_header: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_REPORT_HEADER
        )
        if self._get_is_final_step():
            final_suffix: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX
            )
            return f"{base_header}{final_suffix}"
        return base_header

    def _is_basic_input_empty(self) -> bool:
        """
        Summary:
            作業内容および作業枝番有無が未入力初期状態であるかを判定します。
        Description:
            work_content_input が空文字かつ has_branch_no が False の場合に True を返却します。
        Args:
            なし
        Returns:
            bool - 未入力初期状態の場合は True。
        """
        work_content: str = str(
            self.part_work_content_form.grid.get_field_value("work_content_input")
        )
        has_branch: bool = bool(
            self.part_work_content_form.grid.get_field_value("has_branch_no")
        )
        return work_content == "" and not has_branch

    def _get_field_value_text(self, field_key: str) -> str:
        """
        Summary:
            メモテンプレート展開用にブロック内の指定フィールド現在値を文字列で取得します。
        Description:
            確認事項チェックまたは全 FormGrid から field_key を保持する対象を検索し、
            現在値を文字列化して返却します。該当なし時は空文字を返却します。
        Args:
            field_key: str - 参照対象フィールドキー名。
        Returns:
            str - 対象フィールド現在値文字列。
        """
        if field_key in self._confirm_check_vars:
            return str(self._get_confirm_check_value(field_key))
        for form_part in self._form_parts:
            if form_part.grid.has_field(field_key):
                return str(form_part.grid.get_field_value(field_key))
        return ""

    def _append_done_memo(self, memo_template: str) -> None:
        """
        Summary:
            完了チェックON時のメモテンプレートを展開して親カードメモへ追記します。
        Description:
            共通関数 apply_resolved_memo() へテンプレート・フィールド値取得メソッド・
            メモ追記コールバックを渡して展開・追記を実行します。
        Args:
            memo_template: str - メモ転記テンプレート文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_view_timeline_card_chat_template_parts.apply_resolved_memo(
            memo_template=memo_template,
            part_value_getter=self._get_field_value_text,
            on_memo_apply=self._item_context.on_memo_append,
        )

    def _on_work_type_field_change(self, field_key: str) -> None:
        """
        Summary:
            作業種類選択フォーム変更時に確認エリア表示切替・最終工程見出し同期および報告文更新を行います。
        Description:
            is_final_step 変更時は自動生成状態であれば作業完了報告文を再生成し、
            手動編集済みの場合は2行目以降を保護して1行目のみ見出し表記を同期します。
            work_type 変更時は工程外作業用確認エリアの表示状態を同期し、
            必要に応じてテーマ再適用した上で自動報告文更新判定を実行します。
        Args:
            field_key: str - 変更されたフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if field_key == "is_final_step":
            current_text: str = str(
                self.part_work_end_form.grid.get_field_value("work_end_report_text")
            )
            # 未編集状態なら全文再生成、手動編集済みなら2行目以降を壊さず1行目見出しのみ同期する
            if current_text == "" or current_text == self._last_auto_end_report:
                self._refresh_auto_reports(
                    update_confirm=False,
                    update_start=False,
                    update_end=True,
                )
            else:
                self._apply_final_step_to_first_line(current_text)
            return

        if field_key != "work_type":
            return
        want_visible: bool = self._is_extra_work()
        is_visible: bool = self._frm_extra_work_confirm_area.winfo_manager() != ""
        if want_visible != is_visible:
            self._sync_conditional_areas()
            fws_gui_util_style.apply_widget_theme(self)
        self._refresh_auto_reports(
            update_confirm=want_visible,
            update_start=True,
            update_end=True,
        )

    def _on_content_field_change(self, field_key: str) -> None:
        """
        Summary:
            作業内容入力フォームの各項目変更時に連動表示・活性制御・自動報告文更新を行います。
        Description:
            has_branch_no 変更時は枝番詳細の活性状態と報告文を更新し、
            work_content_input / branch_numbers_text 変更時は報告文を更新し、
            抜去要否・need_parts 変更時は条件付き表示エリア同期・初期行補完・完了報告文更新を行います。
        Args:
            field_key: str - 変更されたフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if field_key == "has_branch_no":
            self._sync_branch_state()
            self._refresh_auto_reports(
                update_confirm=self._is_extra_work(),
                update_start=True,
                update_end=True,
            )
            return

        if field_key in ("work_content_input", "branch_numbers_text"):
            self._refresh_auto_reports(
                update_confirm=self._is_extra_work(),
                update_start=True,
                update_end=True,
            )
            return

        if field_key in ("need_fuse", "need_power_cable", "need_comm_cable", "need_parts"):
            self._sync_conditional_areas()
            fws_gui_util_style.apply_widget_theme(self)

            if field_key == "need_parts":
                if self._get_need_parts() and not self.part_replace_parts.grid.rows:
                    self.part_replace_parts.grid.add_row()
                self._refresh_auto_reports(
                    update_confirm=False,
                    update_start=False,
                    update_end=True,
                )

    def _on_start_field_change(self, field_key: str) -> None:
        """
        Summary:
            作業開始報告フォーム変更時に開始報告完了メモ追記を処理します。
        Description:
            is_work_start_done が True に変更された場合のみ T0015_022 テンプレートでメモへ追記します。
        Args:
            field_key: str - 変更されたフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if field_key == "is_work_start_done" and bool(
            self.part_work_start_form.grid.get_field_value("is_work_start_done")
        ):
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_START_DONE_MEMO
                )
            )

    def _on_end_field_change(self, field_key: str) -> None:
        """
        Summary:
            作業完了報告フォーム変更時に完了報告メモ追記を処理します。
        Description:
            is_work_end_done が True に変更された場合のみ T0015_025 テンプレートでメモへ追記します。
        Args:
            field_key: str - 変更されたフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if field_key == "is_work_end_done" and bool(
            self.part_work_end_form.grid.get_field_value("is_work_end_done")
        ):
            self._append_done_memo(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0015_WORK_END_DONE_MEMO
                )
            )

    def _apply_final_step_to_first_line(self, current_text: str) -> None:
        """
        Summary:
            手動編集済みの作業完了報告テキストに対して1行目の現地最終作業完了見出しのみを同期します。
        Description:
            2行目以降のテキスト内容を保護したまま、is_final_step の状態に応じて1行目へ
            T0015_062（【現地最終作業完了】）を付与または除去し、変化がある場合のみ画面値を更新します。
        Args:
            current_text: str - 現在の作業完了報告テキスト全文。
        Returns:
            None - 戻り値なし。
        """
        base_header: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_REPORT_HEADER
        )
        final_suffix: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_FINAL_HEADER_SUFFIX
        )
        lines: list[str] = current_text.split("\n")
        first_line: str = lines[0]
        if self._get_is_final_step():
            if final_suffix not in first_line:
                if base_header in first_line:
                    first_line = first_line.replace(
                        base_header,
                        f"{base_header}{final_suffix}",
                        1,
                    )
                else:
                    first_line = f"{first_line}{final_suffix}"
        else:
            first_line = first_line.replace(final_suffix, "")

        if first_line != lines[0]:
            lines[0] = first_line
            updated_text: str = "\n".join(lines)
            self.part_work_end_form.grid.set_field_value(
                "work_end_report_text",
                updated_text,
            )
            fws_gui_util_style.apply_widget_theme(self.part_work_end_form)

    def _on_replace_parts_change(self) -> None:
        """
        Summary:
            交換パーツ2階層グリッド編集時に作業完了報告文の自動更新判定を行い上位へ変更通知します。
        Description:
            作業完了報告文の保護付き自動更新を実行した後、on_change() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._refresh_auto_reports(
            update_confirm=False,
            update_start=False,
            update_end=True,
        )
        self.on_change()

    def _get_expected_confirm_report_text(self) -> str:
        """
        Summary:
            現在入力に対する作業内容確認報告文の想定生成文字列を返却します。
        Description:
            工程外作業以外または基本未入力初期状態時は空文字を、それ以外は確認報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定確認報告テキスト。
        """
        if not self._is_extra_work() or self._is_basic_input_empty():
            return ""
        return self._build_work_report_text(
            header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_CONFIRM_REPORT_HEADER
            ),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_BRANCH_HEADER
            ),
        )

    def _get_expected_start_report_text(self) -> str:
        """
        Summary:
            現在入力に対する作業開始報告文の想定生成文字列を返却します。
        Description:
            基本未入力初期状態時は空文字を、それ以外は開始報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定開始報告テキスト。
        """
        if self._is_basic_input_empty():
            return ""
        return self._build_work_report_text(
            header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_REPORT_HEADER
            ),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_START_BRANCH_HEADER
            ),
        )

    def _get_expected_end_report_text(self) -> str:
        """
        Summary:
            現在入力に対する作業完了報告文の想定生成文字列を返却します。
        Description:
            基本未入力初期状態かつパーツ交換不要時は空文字を、それ以外は完了報告文を返却します。
        Args:
            なし
        Returns:
            str - 想定完了報告テキスト。
        """
        if self._is_basic_input_empty() and not self._get_need_parts():
            return ""
        return self._build_work_end_report_text()

    def _apply_auto_report_text(
        self,
        form_part: fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
            fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        ],
        field_key: str,
        generated_text: str,
        last_auto_attr: str,
    ) -> None:
        """
        Summary:
            手動編集保護ルールに従って報告テキスト欄へ自動生成文を適用します。
        Description:
            現在テキストが空文字または前回自動生成値（getattr(self, last_auto_attr)）と一致する場合のみ
            generated_text で上書きして last_auto_attr を更新します。手動編集済みテキストは上書きせず保護します。
        Args:
            form_part: FwsTimelinePartGrid[FwsViewComponentChatTemplateFormGrid] - 対象フォームグリッドパーツ。
            field_key: str - 報告テキストのフィールドキー名。
            generated_text: str - 新しく生成された報告文文字列。
            last_auto_attr: str - 前回自動生成文字列を保持するインスタンス属性名。
        Returns:
            None - 戻り値なし。
        """
        current_text: str = str(form_part.grid.get_field_value(field_key))
        last_auto: str | None = getattr(self, last_auto_attr)
        # 空欄または前回自動生成値から変わっていない場合のみ上書きし、手動編集済み（不一致／None）は保護する
        if current_text == "" or current_text == last_auto:
            if current_text != generated_text:
                form_part.grid.set_field_value(field_key, generated_text)
                fws_gui_util_style.apply_widget_theme(form_part)
            setattr(self, last_auto_attr, generated_text)

    def _refresh_auto_reports(
        self,
        update_confirm: bool,
        update_start: bool,
        update_end: bool,
    ) -> None:
        """
        Summary:
            指定フラグに応じて対象報告文の保護付き自動更新を実行します。
        Description:
            update_confirm / update_start / update_end が True の項目について
            想定生成文字列を算出し、_apply_auto_report_text() で上書き可否を判定して更新します。
        Args:
            update_confirm: bool - 作業内容確認報告を更新判定する場合は True。
            update_start: bool - 作業開始報告を更新判定する場合は True。
            update_end: bool - 作業完了報告を更新判定する場合は True。
        Returns:
            None - 戻り値なし。
        """
        if update_confirm:
            self._apply_auto_report_text(
                self.part_work_confirm_form,
                "work_confirm_report_text",
                self._get_expected_confirm_report_text(),
                "_last_auto_confirm_report",
            )
        if update_start:
            self._apply_auto_report_text(
                self.part_work_start_form,
                "work_start_report_text",
                self._get_expected_start_report_text(),
                "_last_auto_start_report",
            )
        if update_end:
            self._apply_auto_report_text(
                self.part_work_end_form,
                "work_end_report_text",
                self._get_expected_end_report_text(),
                "_last_auto_end_report",
            )

    def _sync_last_auto_reports_from_state(self) -> None:
        """
        Summary:
            set_data() 復元直後の報告テキスト状態から自動生成保護キャッシュを初期化します。
        Description:
            各報告テキストの保存値が空または現在の想定生成文字列と一致する場合はその文字列を保持し、
            手動カスタマイズ済み文字列の場合は None（手動保護状態）を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        targets: tuple[
            tuple[
                fws_view_timeline_card_chat_template_parts.FwsTimelinePartGrid[
                    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
                ],
                str,
                str,
                str,
            ],
            ...,
        ] = (
            (
                self.part_work_confirm_form,
                "work_confirm_report_text",
                self._get_expected_confirm_report_text(),
                "_last_auto_confirm_report",
            ),
            (
                self.part_work_start_form,
                "work_start_report_text",
                self._get_expected_start_report_text(),
                "_last_auto_start_report",
            ),
            (
                self.part_work_end_form,
                "work_end_report_text",
                self._get_expected_end_report_text(),
                "_last_auto_end_report",
            ),
        )
        for form_part, field_key, expected_text, attr_name in targets:
            saved_text: str = str(form_part.grid.get_field_value(field_key))
            # 保存値が想定自動生成文と異なる場合は手動編集済みとみなし None を設定して自動上書きを抑止する
            if saved_text == "" or saved_text == expected_text:
                setattr(self, attr_name, saved_text)
            else:
                setattr(self, attr_name, None)

    def _build_work_end_report_text(self) -> str:
        """
        Summary:
            作業内容・枝番およびパーツ交換確認内容から作業完了報告テキストを組み立てます。
        Description:
            _get_work_end_header() で取得した見出しによる基本完了文を先頭に配置し、
            need_parts が True かつ交換パーツ明細が存在する場合は「以下、交換したパーツ情報の報告です。」と
            各抜去品明細（新2階層 removed_parts および旧フラット形式双方に対応）を親予備品情報と組にして
            T0015_034 展開し、空行1行区切りで連結します。
        Args:
            なし
        Returns:
            str - 整形済み作業完了報告テキスト。
        """
        base_report_text: str = self._build_work_report_text(
            header=self._get_work_end_header(),
            first_suffix=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_SUFFIX
            ),
            branch_header=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_BRANCH_HEADER
            ),
        )
        if not self._get_need_parts():
            return base_report_text

        part_template: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0015_WORK_END_PART_TEMPLATE
        )
        part_sections: list[str] = []
        for item in self.part_replace_parts.get_data():
            spare_rm: str = str(item.get("spare_rm_number", "")).strip()
            spare_model: str = str(item.get("spare_model_name", "")).strip()
            spare_serial: str = str(item.get("spare_serial_number", "")).strip()
            raw_removed: Any = item.get("removed_parts")
            # 新2階層形式（removed_parts リスト）と旧フラット形式（親辞書直下キー）の双方を展開可能にする
            removed_items: list[dict[str, Any]] = (
                [r for r in raw_removed if isinstance(r, dict)]
                if isinstance(raw_removed, list)
                else [item]
            )
            for removed in removed_items:
                part_sections.append(
                    part_template.format(
                        spare_rm=spare_rm,
                        spare_model=spare_model,
                        spare_serial=spare_serial,
                        removed_model=str(removed.get("removed_model_name", "")).strip(),
                        removed_serial=str(removed.get("removed_serial_number", "")).strip(),
                        assumed_rm=str(removed.get("assumed_rm_number", "")).strip(),
                    )
                )

        if not part_sections:
            return base_report_text

        sections: list[str] = [
            base_report_text,
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0015_WORK_END_PARTS_INTRO
            ),
            *part_sections,
        ]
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
        work_content: str = str(
            self.part_work_content_form.grid.get_field_value("work_content_input")
        )
        lines: list[str] = [header, f"{work_content}{first_suffix}"]
        if bool(self.part_work_content_form.grid.get_field_value("has_branch_no")):
            lines.append(branch_header)
            branch_text: str = str(
                self.part_work_content_form.grid.get_field_value("branch_numbers_text")
            )
            if branch_text:
                lines.append(branch_text)
        return "\n".join(lines)

    def _sync_conditional_areas(self) -> None:
        """
        Summary:
            作業種別・各種抜去要否およびパーツ交換要否に応じて条件付き表示エリアの表示順および表示状態を同期します。
        Description:
            作業種別が工程外作業の場合のみ part_work_content_form 直下（part_work_start_form 直前）に
            作業内容確認エリアを配置表示し、それ以外の場合は非表示にします。続いて part_work_start_form 直下から
            _removal_start_specs の定義順（ヒューズ ➔ 電源ケーブル ➔ 通信ケーブル）で連動開始報告エリアを配置し、
            その直後にパーツ交換確認エリア（_frm_parts_replace_area）を左インデント付きで配置表示または非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_extra_work():
            self._frm_extra_work_confirm_area.pack(
                after=self.part_work_content_form,
                fill=tk.X,
                padx=(self.INDENT_PX, 0),
                pady=(2, 2),
            )
        else:
            self._frm_extra_work_confirm_area.pack_forget()

        # pack(after=...) を直前の表示ウィジェットへ連鎖させ、チェック切替順に関わらず表示順序を固定する
        after_widget: tk.Widget = self.part_work_start_form
        for need_key, _, _, _ in self._removal_start_specs:
            frm_area, _ = self._removal_widgets[need_key]
            if self._get_confirm_check_value(need_key):
                frm_area.pack(
                    after=after_widget,
                    fill=tk.X,
                    padx=(self.INDENT_PX, 0),
                    pady=(2, 2),
                )
                after_widget = frm_area
            else:
                frm_area.pack_forget()

        if self._get_need_parts():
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
            ブロック非活性状態および作業枝番有無チェックに応じて枝番詳細テキストの活性状態を同期します。
        Description:
            ブロック全体が非活性または枝番チェックが OFF の場合は branch_numbers_text を非活性にし、
            それ以外の場合は活性化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        has_branch: bool = bool(
            self.part_work_content_form.grid.get_field_value("has_branch_no")
        )
        self.part_work_content_form.grid.set_field_disabled(
            "branch_numbers_text",
            self._is_disabled or not has_branch,
        )
    #endregion
#endregion
