"""
Summary:
    手配受領（T0006）タスクカード本体モジュール。
Description:
    T0006「手配受領」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateTehaiStart）を定義し、
    汎用セクション（FwsViewTimelineCardChatTemplateGenericSection）および2列フォームグリッド
    （項目名 | 内容）を用いて手配開始報告（tehai_start）、手順書確認（manual_check）、および
    次のアクション指示（next_action）の3セクションを構築・集約管理します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from functools import partial
import tkinter as tk
from typing import Any, Literal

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
class FwsViewTimelineCardChatTemplateTehaiStart(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
):
    """
    Summary:
        手配受領（T0006）タスクカード本体クラス。
    Description:
        FwsViewTimelineCardChatTemplateBase を継承し、汎用セクション定義による
        手配開始報告（tehai_start）、手順書確認（manual_check）、および
        次のアクション指示（next_action）の3セクションを構築・集約管理します。
    """

    COL_INITIAL_WIDTHS: tuple[int, int] = (120, 240)
    """tuple[int, int] - 各セクション2列フォームグリッド共通の初期列幅（項目名幅, 内容幅）"""
    COL_MIN_WIDTHS: tuple[int, int] = (80, 120)
    """tuple[int, int] - 各セクション2列フォームグリッド共通の最小列幅（項目名最小幅, 内容最小幅）"""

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
            基底クラスを初期化し、各汎用セクションインスタンス参照属性を宣言します。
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
        self.sec_tehai_start: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 手配開始報告汎用セクション"""
        self.sec_manual_check: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 手順書確認汎用セクション"""
        self.sec_next_action: (
            fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection
        )
        """FwsViewTimelineCardChatTemplateGenericSection - 次のアクション指示汎用セクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            手配受領カードのUIを構築・配置します。
        Description:
            手配開始報告（tehai_start）、手順書確認（manual_check）、および次のアクション指示（next_action）の
            3つの汎用セクション（2列フォームグリッド構成）をこの順で構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sec_tehai_start = self._build_form_section(
            section_key="tehai_start",
            title_code=fws_const_chat_template.CODE_CONST_T0006_REPORT_TITLE,
            done_label_code=fws_const_chat_template.CODE_CONST_T0006_REPORT_DONE_LABEL,
            done_memo_template=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_REPORT_DONE_MEMO
            ),
            block_key="report_form",
            field_key="report_text",
            field_label_code=fws_const_chat_template.CODE_CONST_T0006_REPORT_ITEM_NAME,
            widget_type="entry",
            default_value=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_REPORT_CONTENT_TEXT
            ),
        )
        self.sec_manual_check = self._build_form_section(
            section_key="manual_check",
            title_code=fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_TITLE,
            done_label_code=fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_DONE_LABEL,
            done_memo_template=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_DONE_MEMO
            ),
            block_key="manual_check_form",
            field_key="manual_check_text",
            field_label_code=fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_ITEM_NAME,
            widget_type="text",
            height=4,
            # 保存済みキー未存在の初期構築時のみ生成し、手動編集・空クリア済みの復元内容を上書きしない
            default_value=(
                self._build_manual_check_text()
                if "manual_check_text" not in self._state_data.get("manual_check", {})
                else ""
            ),
        )
        self.sec_next_action = self._build_form_section(
            section_key="next_action",
            title_code=fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_TITLE,
            done_label_code=fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_DONE_LABEL,
            done_memo_template="{note_text}",
            block_key="next_action_form",
            field_key="note_text",
            field_label_code=fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_ITEM_NAME,
            widget_type="text",
            height=3,
            default_value=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0006_NEXT_ACTION_DEFAULT_NOTE
            ),
        )
    #endregion

    #region Private Methods
    def _build_form_section(
        self,
        section_key: str,
        title_code: str,
        done_label_code: str,
        done_memo_template: str,
        block_key: str,
        field_key: str,
        field_label_code: str,
        widget_type: Literal["entry", "text"],
        default_value: str,
        height: int = 3,
    ) -> fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection:
        """
        Summary:
            2列フォームグリッドを持つ汎用セクションを構築・配置・初期同期して返却します。
        Description:
            FwsTimelineSectionFormBlockSpec と FwsViewTimelineCardChatTemplateGenericSection を生成して
            _add_section() で構築・状態復元し、対象フィールドキーが保存状態に未存在の初期構築時は
            初期値を状態辞書へ同期します。
        Args:
            section_key: str - state_data 内のセクション識別キー。
            title_code: str - 見出し表示文言の画面定数コード。
            done_label_code: str - 完了チェックラベルの画面定数コード。
            done_memo_template: str - 完了チェックON時のメモ追記テンプレート。
            block_key: str - フォームブロック識別キー。
            field_key: str - フォーム項目キー名。
            field_label_code: str - 項目名表示文言の画面定数コード。
            widget_type: Literal["entry", "text"] - 入力ウィジェット種別。
            default_value: str - 対象キー未存在時の初期設定値。
            height: int - widget_type == "text" 時の初期表示行数（デフォルト 3）。
        Returns:
            FwsViewTimelineCardChatTemplateGenericSection - 構築済み汎用セクションインスタンス。
        """
        blocks: tuple[
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec,
            ...,
        ] = (
            fws_view_timeline_card_chat_template_base.FwsTimelineSectionFormBlockSpec(
                block_key=block_key,
                title_text="",
                fields=(
                    fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                        key=field_key,
                        label=fws_const_chat_template.get_code_const(field_label_code),
                        widget_type=widget_type,
                        height=height,
                        default_value=default_value,
                    ),
                ),
                initial_col_widths=self.COL_INITIAL_WIDTHS,
                min_col_widths=self.COL_MIN_WIDTHS,
            ),
        )
        section = fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateGenericSection(
            self,
            section_key=section_key,
            title=fws_const_chat_template.get_code_const(title_code),
            done_part_key="is_checked",
            done_label=fws_const_chat_template.get_code_const(done_label_code),
            done_memo_template=done_memo_template,
            blocks=blocks,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, section_key),
        )
        self._add_section(section)
        # 初回構築時は未編集のままでも保存データ・完了メモ参照へ初期値が渡るよう状態辞書を同期する
        if field_key not in self._state_data.get(section_key, {}):
            self._state_data[section_key] = section.get_data()
        return section

    def _build_manual_check_text(self) -> str:
        """
        Summary:
            左ペイン対象機器一覧の交換予定パーツから手順書確認テキストを組み立てます。
        Description:
            device_provider() の各機器の planned_parts 内 manual_file_name から
            空白除去後の非空文字列を出現順で重複排除し、1件以上あれば定型テンプレートへ埋め込み、
            0件の場合は空文字列を返却します。
        Args:
            なし
        Returns:
            str - 生成された手順書確認テキスト文字列。
        """
        # 複数機器間で重複する手順書ファイル名を出現順を維持したまま重複排除する
        manual_names: list[str] = list(
            dict.fromkeys(
                manual_name
                for device in self._item_context.providers.device_provider()
                for part in device.get("planned_parts", [])
                if (manual_name := part.get("manual_file_name", "").strip())
            )
        )
        if not manual_names:
            return ""
        return fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_T0006_MANUAL_CHECK_TEMPLATE
        ).format(manual_files="\n".join(manual_names))
    #endregion
#endregion
