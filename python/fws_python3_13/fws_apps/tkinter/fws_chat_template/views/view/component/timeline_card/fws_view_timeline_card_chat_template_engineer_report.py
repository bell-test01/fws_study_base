"""
Summary:
    保守員報告（T0007）タスクカード本体モジュール。
Description:
    T0007「保守員報告」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateEngineerReport）を定義し、
    汎用セクション（FwsViewTimelineCardChatTemplateGenericSection）および2列フォームグリッド
    （項目名 | 内容）を用いて作業ビルはDC？チェックおよび保守員報告内容テキストの生成・更新・状態管理を行います。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from collections.abc import Iterable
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
class FwsViewTimelineCardChatTemplateEngineerReport(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        保守員報告（T0007）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承し、汎用セクション定義による
        保守員報告内容（engineer_report）セクションを構築・集約管理します。
    """

    COL_INITIAL_WIDTHS: tuple[int, int] = (100, 260)
    """tuple[int, int] - 2列フォームグリッドの初期列幅（項目名幅, 内容幅）"""
    COL_MIN_WIDTHS: tuple[int, int] = (80, 120)
    """tuple[int, int] - 2列フォームグリッドの最小列幅（項目名最小幅, 内容最小幅）"""
    CONTINUATION_INDENT: str = "\u3000\u3000 "
    """str - 氏名・電話の2件目以降に付与する字下げ文字列（全角スペース2個＋半角スペース1個）"""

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
            基底クラスを初期化し、保守員報告汎用セクション参照属性を宣言します。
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
        self.sec_engineer_report: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 保守員報告汎用セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            保守員報告カードのUIを構築・配置します。
        Description:
            作業ビルはDC？チェック（is_dc_building）および報告内容（report_text）からなる
            2列フォームグリッドを含む汎用セクション（engineer_report）を構築・登録・状態復元し、
            report_text 未存在の初期構築時のみ左ペイン保守員情報から報告文を初期生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key="engineer_report_form",
                title_text="",
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="is_dc_building",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0007_FIELD_CHECK
                        ),
                        widget_type="check",
                        check_text=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0007_CHK_DC_BUILDING
                        ),
                        default_value=False,
                    ),
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key="report_text",
                        label=fws_const_chat_template.get_code_const(
                            fws_const_chat_template.CODE_CONST_T0007_FIELD_REPORT
                        ),
                        widget_type="text",
                        height=8,
                        default_value="",
                    ),
                ),
                initial_col_widths=self.COL_INITIAL_WIDTHS,
                min_col_widths=self.COL_MIN_WIDTHS,
            ),
        )
        self.sec_engineer_report = (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
                self,
                section_key="engineer_report",
                title=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0007_REPORT_TITLE
                ),
                done_part_key="is_checked",
                done_label=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0007_REPORT_DONE_LABEL
                ),
                done_memo_template=fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0007_REPORT_DONE_MEMO
                ),
                blocks=blocks,
                item_context=self._item_context,
                on_change=partial(self._handle_section_change, "engineer_report"),
                on_field_change=self._on_section_field_change,
            )
        )
        self._add_section(self.sec_engineer_report)
        # report_text 未保存の初回構築時のみ左ペイン情報から初期文面を生成し、保存済み（手動編集含む）は保護する
        if "report_text" not in self._state_data.get("engineer_report", {}):
            is_dc_building: bool = self.sec_engineer_report.get_data()["is_dc_building"]
            self.sec_engineer_report.set_field_value(
                "report_text",
                self._build_report_text(is_dc_building),
            )
            self._state_data["engineer_report"] = self.sec_engineer_report.get_data()
    #endregion

    #region Private Methods
    def _on_section_field_change(self, _block_key: str, field_key: str) -> None:
        """
        Summary:
            作業ビルはDC？チェック変更時に報告内容テキストを強制再生成して反映します。
        Description:
            field_key == "is_dc_building" の場合のみ現在のチェック状態に応じて _build_report_text() を生成し、
            sec_engineer_report の report_text フィールドへ強制上書きします。
        Args:
            _block_key: str - 変更が発生したブロック識別キー（未使用）。
            field_key: str - 変更が発生したフィールドキー名。
        Returns:
            None - 戻り値なし。
        """
        if field_key != "is_dc_building":
            return
        # DCビル切替時は報告フォーマット自体が変わるため、現在情報から報告文を強制再生成する
        is_dc_building: bool = self.sec_engineer_report.get_data()["is_dc_building"]
        self.sec_engineer_report.set_field_value(
            "report_text",
            self._build_report_text(is_dc_building),
        )

    def _build_report_text(self, is_dc_building: bool) -> str:
        """
        Summary:
            左ペイン保守員情報および作業ビルDC判定に応じた報告内容テキストを生成します。
        Description:
            onsite_engineer_provider() から取得した所属・保守員・電話・到着予定日時をもとに、
            DCビル時は添付ファイル参照案内書式、非DC時は全所属・全保守員・全電話・到着予定日時を展開した
            報告文面を生成します。未入力項目は省略せず空文字のまま出力します。
        Args:
            is_dc_building: bool - 作業ビルがDCの場合は True。
        Returns:
            str - 生成された報告内容テキスト文字列。
        """
        engineer_data: dict[str, Any] = self._item_context.providers.onsite_engineer_provider()
        scheduled_arrival_at: str = engineer_data["scheduled_arrival_at"]
        lines: list[str] = [
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_HEADER
            ),
        ]
        if is_dc_building:
            lines.append(
                fws_const_chat_template.get_code_const(
                    fws_const_chat_template.CODE_CONST_T0007_REPORT_DC_NOTICE
                )
            )
        else:
            aff_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_AFFILIATION_LINE
            )
            mem_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_MEMBER_LINE
            )
            phone_tmpl: str = fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0007_REPORT_PHONE_LINE
            )
            for affiliation in engineer_data["affiliations"]:
                lines.append(
                    aff_tmpl.format(affiliation_name=affiliation["affiliation_name"])
                )
                self._append_continued_lines(lines, mem_tmpl, affiliation["members"])
            self._append_continued_lines(
                lines,
                phone_tmpl,
                ({"phone_number": phone_number} for phone_number in engineer_data["phone_numbers"]),
            )

        arrival_tmpl: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0007_REPORT_ARRIVAL_LINE
        )
        lines.append(arrival_tmpl.format(scheduled_arrival_at=scheduled_arrival_at))
        return "\n".join(lines)

    def _append_continued_lines(
        self,
        lines: list[str],
        line_template: str,
        params_list: Iterable[dict[str, Any]],
    ) -> None:
        """
        Summary:
            先頭行のみラベルを付与し、2件目以降を字下げして報告行リストへ追加します。
        Description:
            line_template のコロン（":"）より後ろの本文テンプレートを抽出し、
            1件目は line_template そのまま、2件目以降は CONTINUATION_INDENT を先頭に付与した書式で
            params_list の各要素を展開して lines へ追加します。
        Args:
            lines: list[str] - 追加先の報告行リスト。
            line_template: str - "ラベル:{プレースホルダー}" 形式の行テンプレート文字列。
            params_list: Iterable[dict[str, Any]] - 各行へ展開するパラメータ辞書の反復可能オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        # 2件目以降はコロン以前の項目ラベルを除いた本文部分に全角字下げを付与して縦位置を揃える
        body_template: str = line_template.partition(":")[2]
        for idx, params in enumerate(params_list):
            tmpl: str = line_template if idx == 0 else f"{self.CONTINUATION_INDENT}{body_template}"
            lines.append(tmpl.format(**params))
    #endregion
#endregion
