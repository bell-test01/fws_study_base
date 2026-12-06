"""
Summary:
    事前ブリーフィング（T0014）タスクカード本体モジュール。
Description:
    T0014「事前ブリーフィング」タスクカード用の本体クラス（FwsViewTimelineCardChatTemplateOnsiteBriefing）、
    セクションクラス（FwsTimelineOnsiteBriefingSection）、および
    ブリーフィング明細ブロッククラス（FwsTimelineOnsiteBriefingBlock）を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.48.0.0
"""
#region imports
from __future__ import annotations

from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.tkinter.util import fws_util_lib_style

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
        FwsViewTimelineCardChatTemplateBase を継承し、事前ブリーフィングセクション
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
            基底クラスを初期化し、事前ブリーフィングセクション参照属性を宣言します。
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
        self.sec_onsite_briefing: FwsTimelineOnsiteBriefingSection
        """FwsTimelineOnsiteBriefingSection - 事前ブリーフィングセクション"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            事前ブリーフィングカードのUIを構築・配置します。
        Description:
            事前ブリーフィングセクション（onsite_briefing）を構築・登録・状態復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.sec_onsite_briefing = FwsTimelineOnsiteBriefingSection(
            self,
            item_context=self._item_context,
            on_change=partial(self._handle_section_change, "onsite_briefing"),
        )
        self._add_section(self.sec_onsite_briefing)
    #endregion


class FwsTimelineOnsiteBriefingSection(
    fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateSectionBase
):
    """
    Summary:
        事前ブリーフィング（T0014）セクションクラス。
    Description:
        FwsViewTimelineCardChatTemplateSectionBase を継承し、確認者入力欄、
        追加・削除・D&D対応のブリーフィングブロック配列（part_briefing_blocks）、
        ブリーフィング内容確認（内容生成ボタン・確認内容複数行テキスト）、
        および下端の完了報告メモ転記チェックを管理します。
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
            事前ブリーフィングセクションの共通定義で基底クラスを初期化し、
            固有UIパーツ参照属性を宣言します。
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
            section_key="onsite_briefing",
            title="事前ブリーフィング",
            done_part_key="is_briefing_done",
            done_label="事前ブリーフィングを完了した。",
            done_memo_template="[時刻] 確認者:{confirmer}\n{briefing_confirm_text}",
            item_context=item_context,
            on_change=on_change,
            **kwargs,
        )
        self.part_confirmer: fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry - 確認者エントリーパーツ"""
        self.part_briefing_blocks: fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList - ブリーフィング明細ブロックリストパーツ"""
        self.lbl_briefing_confirm: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - ブリーフィング内容確認見出しラベルパーツ"""
        self._frm_confirm_generate_bar: ttk.Frame
        """ttk.Frame - 内容生成ボタン配置バーフレーム"""
        self._btn_confirm_generate: ttk.Button
        """ttk.Button - 内容生成ボタン"""
        self.part_briefing_confirm_text: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - ブリーフィング内容確認テキストパーツ"""
    #endregion

    #region Private Methods
    def _build_content(self, frm_content: ttk.Frame) -> None:
        """
        Summary:
            事前ブリーフィングセクションの中段コンテンツ領域を構築・配置します。
        Description:
            確認者エントリー（confirmer）、ブリーフィング明細ブロック配列（briefing_blocks）、
            および「・ブリーフィング内容確認」見出し・内容生成ボタン・ブリーフィング確認内容テキスト
            （briefing_confirm_text）を構築・配置し、非活性連動と状態保存対象へ登録します。
        Args:
            frm_content: ttk.Frame - インデント済み中段コンテンツ配置フレーム。
        Returns:
            None - 戻り値なし。
        """
        self.part_confirmer = fws_view_timeline_card_chat_template_parts.FwsTimelinePartEntry(
            frm_content,
            on_change=self._notify_change,
            label="確認者:",
        )
        self.part_confirmer.build_ui()
        self.part_confirmer.pack(fill=tk.X, expand=True, pady=(0, 4))
        self._register_content_part("confirmer", self.part_confirmer)

        self.part_briefing_blocks = fws_view_timeline_card_chat_template_parts.FwsTimelinePartBlockList(
            frm_content,
            on_change=self._notify_change,
            on_bind_select=self._item_context.on_bind_select,
            block_factory=self._create_briefing_block,
            allow_empty=False,
        )
        self.part_briefing_blocks.build_ui()
        self.part_briefing_blocks.pack(fill=tk.X, expand=True, pady=(2, 4))
        self._register_content_part("briefing_blocks", self.part_briefing_blocks)

        self.lbl_briefing_confirm = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            frm_content,
            label="・ブリーフィング内容確認",
        )
        self.lbl_briefing_confirm.build_ui()
        self.lbl_briefing_confirm.pack(fill=tk.X, pady=(2, 1))
        self._register_content_part("", self.lbl_briefing_confirm)

        self._frm_confirm_generate_bar = ttk.Frame(frm_content)
        self._frm_confirm_generate_bar.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(2, 2))
        self._btn_confirm_generate = ttk.Button(
            self._frm_confirm_generate_bar,
            text="内容生成",
            command=self._on_confirm_generate_click,
        )
        self._btn_confirm_generate.pack(side=tk.LEFT)

        self.part_briefing_confirm_text = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            frm_content,
            on_change=self._notify_change,
            height=4,
        )
        self.part_briefing_confirm_text.build_ui()
        self.part_briefing_confirm_text.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_content_part("briefing_confirm_text", self.part_briefing_confirm_text)

    def _create_briefing_block(
        self,
        block_data: dict[str, Any],
    ) -> FwsTimelineOnsiteBriefingBlock:
        """
        Summary:
            ブロックデータ辞書から FwsTimelineOnsiteBriefingBlock を生成します。
        Description:
            part_briefing_blocks.frm_blocks を親として、初期データおよび part_briefing_blocks の
            削除・D&Dコールバックを引き継いだブリーフィング明細ブロックを生成し返却します。
        Args:
            block_data: dict[str, Any] - ブリーフィングブロック初期データ辞書。
        Returns:
            FwsTimelineOnsiteBriefingBlock - 生成されたブリーフィング明細ブロックインスタンス。
        """
        return FwsTimelineOnsiteBriefingBlock(
            self.part_briefing_blocks.frm_blocks,
            block_data=block_data,
            on_change=self._notify_change,
            on_delete=self.part_briefing_blocks.delete_block,
            on_drag_press=self.part_briefing_blocks.on_block_drag_press,
            on_drag_motion=self.part_briefing_blocks.on_block_drag_motion,
            on_drag_release=self.part_briefing_blocks.on_block_drag_release,
            on_bind_select=self._item_context.on_bind_select,
        )

    def _on_confirm_generate_click(self) -> None:
        """
        Summary:
            内容生成ボタン押下時にブリーフィング確認内容テキストを上書き生成・保存します。
        Description:
            _build_briefing_confirm_text() で組み立てた文面を part_briefing_confirm_text へ設定し、
            テーマを再適用した上で _notify_change() により即時保存を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        confirm_text: str = self._build_briefing_confirm_text()
        self.part_briefing_confirm_text.set_data(confirm_text)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _build_briefing_confirm_text(self) -> str:
        """
        Summary:
            ブリーフィング明細ブロック一覧から確認内容テキスト用の整形済み複数行文字列を生成します。
        Description:
            part_briefing_blocks の各ブロックを走査し、work_content_input が空白除去後非空であればそのまま追加し、
            work_detail_input が空白除去後非空であれば各行先頭に全角スペース「　」を1文字付与して追加した上で
            改行連結します。
        Args:
            なし
        Returns:
            str - 整形済み確認内容テキスト文字列（全ブロック空時は空文字列）。
        """
        lines: list[str] = []
        for block_data in self.part_briefing_blocks.get_data():
            work_content: str = block_data["work_content_input"]
            work_detail: str = block_data["work_detail_input"]
            if work_content.strip():
                lines.append(work_content.replace("\r\n", "\n"))
            if work_detail.strip():
                for line in work_detail.replace("\r\n", "\n").split("\n"):
                    lines.append(f"　{line}")
        return "\n".join(lines)
    #endregion


class FwsTimelineOnsiteBriefingBlock(
    fws_view_timeline_card_chat_template_parts._FwsTimelineDraggableBlockBase
):
    """
    Summary:
        事前ブリーフィング（T0014）の1ブリーフィング明細ブロッククラス。
    Description:
        _FwsTimelineDraggableBlockBase を継承したボーダー付きフレームとして、
        「⠿」D&D・削除ヘッダ（ブリーフィング #1〜）、「・作業内容入力」および「・作業詳細入力」の
        見出しラベル・リサイズグリップ付き複数行テキスト入力欄を管理します。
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
            ドラッグヘッダ付き枠付きフレームを初期化し、初期データおよび各UIパーツ参照属性を宣言します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_data: dict[str, Any] - ブロック初期状態辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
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
            title_prefix="ブリーフィング #",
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
        self.lbl_work_content_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業内容入力見出しラベル"""
        self.part_work_content_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業内容入力テキスト"""
        self.lbl_work_detail_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel - 作業詳細入力見出しラベル"""
        self.part_work_detail_input: fws_view_timeline_card_chat_template_parts.FwsTimelinePartText
        """fws_view_timeline_card_chat_template_parts.FwsTimelinePartText - 作業詳細入力テキスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            ブリーフィング明細ブロック内のUIを構築・配置し、初期データを適用します。
        Description:
            ドラッグ＆削除ヘッダ、「・作業内容入力」見出しとインデント済み複数行テキスト、
            「・作業詳細入力」見出しとインデント済み複数行テキストを構築・登録し、初期データを復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        self.lbl_work_content_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業内容入力",
        )
        self.lbl_work_content_input.build_ui()
        self.lbl_work_content_input.pack(fill=tk.X, pady=(2, 1))

        self.part_work_content_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=3,
        )
        self.part_work_content_input.build_ui()
        self.part_work_content_input.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 4),
        )
        self._register_part("work_content_input", self.part_work_content_input)

        self.lbl_work_detail_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartLabel(
            self,
            label="・作業詳細入力",
        )
        self.lbl_work_detail_input.build_ui()
        self.lbl_work_detail_input.pack(fill=tk.X, pady=(2, 1))

        self.part_work_detail_input = fws_view_timeline_card_chat_template_parts.FwsTimelinePartText(
            self,
            on_change=self.on_change,
            height=3,
        )
        self.part_work_detail_input.build_ui()
        self.part_work_detail_input.pack(
            fill=tk.X,
            expand=True,
            padx=(self.INDENT_PX, 0),
            pady=(0, 2),
        )
        self._register_part("work_detail_input", self.part_work_detail_input)

        self.set_data(self._initial_block_data)

    def clear_values(self) -> None:
        """
        Summary:
            ブリーフィング明細ブロック内の入力値をすべて空文字へクリアします。
        Description:
            最後の1件削除時に呼び出され、作業内容入力および作業詳細入力を空文字へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.part_work_content_input.set_data("")
        self.part_work_detail_input.set_data("")

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ブリーフィング明細ブロック内の全パーツ・見出しラベルおよびヘッダの活性/非活性を切り替えます。
        Description:
            基底クラスの set_disabled() によるパーツ切替後、見出しラベル（lbl_work_content_input,
            lbl_work_detail_input）とヘッダの非活性連動を行い、現在テーマを再適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = bool(is_disabled)
        super().set_disabled(is_disabled)
        self.lbl_work_content_input.set_disabled(is_disabled)
        self.lbl_work_detail_input.set_disabled(is_disabled)
        self._set_header_disabled(self._is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _format_block_title(self, index: int) -> str:
        """
        Summary:
            0始まり連番に対応するブリーフィングブロック見出し文字列（ブリーフィング #1〜）を整形します。
        Description:
            "ブリーフィング #" と 1始まり番号を連結した文字列を返却します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            str - 整形済みブリーフィングブロック見出し文字列。
        """
        return f"{self._title_prefix}{index + 1}"
    #endregion
#endregion
