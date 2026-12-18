"""
Summary:
    事前ブリーフィング（T0014）タスクカード本体モジュール。
Description:
    T0014「事前ブリーフィング」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateOnsiteBriefing）
    1クラスのみを定義し、汎用セクション（FwsViewTimelineCardChatTemplateGenericSection）および
    宣言型ブロック定義を用いて「確認者 ➔ ブリーフィング明細 ➔ ブリーフィング内容確認」の
    構築・明細変更時自動反映・状態保存互換を一元管理します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from functools import partial
import tkinter as tk
from typing import Any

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
class FwsViewTimelineCardChatTemplateOnsiteBriefing(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        事前ブリーフィング（T0014）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承し、宣言的定義による汎用セクション
        （onsite_briefing）を構築・集約管理します。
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
            基底クラスを初期化し、事前ブリーフィング汎用セクション参照属性を宣言します。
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
        self.sec_onsite_briefing: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 事前ブリーフィング汎用セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            事前ブリーフィングカードのUIを構築・配置します。
        Description:
            確認者フォーム・ブリーフィング明細テーブル・ブリーフィング内容確認フォームの3ブロックからなる
            汎用セクション（onsite_briefing）を構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec
            | fws_view_timeline_card_chat_template_base.FwsTimelineSectionTableBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="confirmer_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_CONFIRMER_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="confirmer",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0014_CONFIRMER_LABEL
                        ),
                        widget_type="entry",
                    ),
                ),
                initial_col_widths=fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS,
                min_col_widths=fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS,
            ),
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionTableBlockSpec(
                block_key="briefing_blocks",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_DETAIL_HEADING
                ),
                columns=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec(
                        kind="handle",
                        title="",
                        initial_width=fws_const_chat_template.GRID_COL_WIDTH_HANDLE,
                        min_width=fws_const_chat_template.GRID_COL_MIN_WIDTH_HANDLE,
                        weight=0,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec(
                        kind="no",
                        title="No",
                        initial_width=fws_const_chat_template.GRID_COL_WIDTH_NO,
                        min_width=fws_const_chat_template.GRID_COL_MIN_WIDTH_NO,
                        weight=0,
                        center_header=True,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec(
                        kind="text",
                        key="work_content_input",
                        title="作業内容入力",
                        initial_width=140,
                        min_width=80,
                        weight=1,
                        height=3,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec(
                        kind="text",
                        key="work_detail_input",
                        title="作業詳細入力",
                        initial_width=140,
                        min_width=80,
                        weight=1,
                        height=3,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateTableColumnSpec(
                        kind="delete",
                        title="操作",
                        initial_width=fws_const_chat_template.GRID_COL_WIDTH_DELETE,
                        min_width=fws_const_chat_template.GRID_COL_MIN_WIDTH_DELETE,
                        weight=0,
                        center_header=True,
                    ),
                ),
                allow_empty=False,
                add_button_text="行追加",
            ),
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="confirm_form",
                title_text=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_CONFIRM_HEADING
                ),
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="briefing_confirm_text",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0014_CONFIRM_ITEM_LABEL
                        ),
                        widget_type="text",
                        height=4,
                    ),
                ),
                initial_col_widths=fws_const_chat_template.GRID_FORM_INITIAL_COL_WIDTHS,
                min_col_widths=fws_const_chat_template.GRID_FORM_MIN_COL_WIDTHS,
            ),
        )
        self.sec_onsite_briefing = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
                self,
                section_key="onsite_briefing",
                title=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_TITLE
                ),
                done_part_key="is_briefing_done",
                done_label=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_DONE_LABEL
                ),
                done_memo_template=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0014_DONE_MEMO
                ),
                blocks=blocks,
                item_context=self._item_context,
                on_change=partial(self._handle_section_change, "onsite_briefing"),
                on_block_change=self._on_section_block_change,
            )
        )
        self._add_section(self.sec_onsite_briefing)
    #endregion

    #region Private Methods
    def _on_section_block_change(self, block_key: str) -> None:
        """
        Summary:
            ブリーフィング明細変更時に確認内容テキストを自動再生成・上書き反映します。
        Description:
            block_key == "briefing_blocks" の場合のみ _build_briefing_confirm_text() で整形文面を生成し、
            sec_onsite_briefing の briefing_confirm_text フィールドへ設定します。
        Args:
            block_key: str - 変更が発生したブロック識別キー。
        Returns:
            None - 戻り値なし。
        """
        # 明細テーブル変更時のみ確認内容テキストを再生成し、確認テキスト自身の手動編集は上書きしない
        if block_key != "briefing_blocks":
            return
        confirm_text: str = self._build_briefing_confirm_text()
        self.sec_onsite_briefing.set_field_value("briefing_confirm_text", confirm_text)

    def _build_briefing_confirm_text(self) -> str:
        """
        Summary:
            ブリーフィング明細行一覧から確認内容テキスト用の整形済み複数行文字列を生成します。
        Description:
            briefing_blocks の各明細行を走査し、work_content_input が空白除去後非空であればそのまま追加し、
            work_detail_input が空白除去後非空であれば各行先頭に全角スペース「　」を1文字付与して追加した上で
            改行連結します。
        Args:
            なし
        Returns:
            str - 整形済み確認内容テキスト文字列（全明細行空時は空文字列）。
        """
        lines: list[str] = []
        for row_data in self.sec_onsite_briefing.get_table_data("briefing_blocks"):
            work_content: str = row_data["work_content_input"]
            work_detail: str = row_data["work_detail_input"]
            if work_content.strip():
                lines.append(work_content.replace("\r\n", "\n"))
            # 詳細側は複数行入力を想定し、CRLF正規化後に全行へ全角スペース1文字のインデントを付与する
            if work_detail.strip():
                for line in work_detail.replace("\r\n", "\n").split("\n"):
                    lines.append(f"　{line}")
        return "\n".join(lines)
    #endregion
#endregion
