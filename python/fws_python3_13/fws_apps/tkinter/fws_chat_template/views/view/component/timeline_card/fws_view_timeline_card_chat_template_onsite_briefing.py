"""
Summary:
    事前ブリーフィング（T0014）タスクカードモジュール。
Description:
    確認者入力・複数行詳細対応のブリーフィング明細動的リスト（allow_empty=False、並替・削除対応）・
    自動再生成される確認内容テキスト欄を備えたカードコンポーネントを提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_checklist_section,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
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
        確認者 Entry、並替・削除対応のブリーフィング明細行リスト（初期1行・最後の1件は値クリア）、
        および明細変更に連動して自動再生成される確認内容テキスト欄を管理します。
    Example:
        card = FwsViewTimelineCardChatTemplateOnsiteBriefing(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateOnsiteBriefing object>
    """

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
            事前ブリーフィングカードを初期化してUI構築と状態復元を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateOnsiteBriefing(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateOnsiteBriefing object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._briefing_rows: list[_FwsBriefingDetailRow] = []
        """list[_FwsBriefingDetailRow] - ブリーフィング明細行リスト"""
        self._sec_briefing: fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection
        """FwsViewComponentChatTemplateChecklistSection - 事前ブリーフィングセクション"""
        self._ent_confirmer: ttk.Entry
        """ttk.Entry - 確認者入力欄"""
        self._frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置コンテナ"""
        self._btn_add_row: ttk.Button
        """ttk.Button - 明細行追加ボタン"""
        self._txt_confirm: fws_view_component_chat_template_checklist_section.FwsCopyableTextField
        """FwsCopyableTextField - 確認内容コピー付きテキスト欄"""

        self._create_widgets()
        self._bind_events()
        self._restore_state()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            事前ブリーフィングセクション配下の確認者・明細リスト・確認内容欄を生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sec_briefing = fws_view_component_chat_template_checklist_section.FwsViewComponentChatTemplateChecklistSection(
            self,
            title=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_TITLE
            ),
            done_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_DONE_LABEL
            ),
            skip_label=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_C0000_SKIP_CHECK_LABEL
            ),
            on_skip_change=self._on_skip_change,
            on_done_change=self._on_done_change,
        )
        self._sec_briefing.grid(row=0, column=0, sticky=tk.EW)

        frm_content: ttk.Frame = self._sec_briefing.frm_content
        frm_confirmer: ttk.Frame = ttk.Frame(frm_content)
        frm_confirmer.columnconfigure(1, weight=1)
        frm_confirmer.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))
        lbl_confirmer: ttk.Label = ttk.Label(
            frm_confirmer,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_CONFIRMER_LABEL
            ),
        )
        lbl_confirmer.grid(row=0, column=0, sticky=tk.W, padx=(0, 8))
        self._ent_confirmer = ttk.Entry(frm_confirmer, width=1)
        self._ent_confirmer.grid(row=0, column=1, sticky=tk.EW)

        frm_detail_header: ttk.Frame = ttk.Frame(frm_content)
        frm_detail_header.columnconfigure(0, weight=1)
        frm_detail_header.grid(row=1, column=0, sticky=tk.EW, pady=(0, 2))
        lbl_detail: ttk.Label = ttk.Label(
            frm_detail_header,
            text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_DETAIL_HEADING
            ),
        )
        lbl_detail.grid(row=0, column=0, sticky=tk.W)
        self._btn_add_row = ttk.Button(frm_detail_header, text="＋行追加")
        self._btn_add_row.grid(row=0, column=1, sticky=tk.E)

        self._frm_rows = ttk.Frame(frm_content)
        self._frm_rows.columnconfigure(0, weight=1)
        self._frm_rows.grid(row=2, column=0, sticky=tk.EW, pady=(0, 6))

        self._txt_confirm = fws_view_component_chat_template_checklist_section.FwsCopyableTextField(
            frm_content,
            label_text=fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_CONFIRM_ITEM_LABEL
            ),
            height=5,
        )
        self._txt_confirm.grid(row=3, column=0, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            確認者・行追加ボタン・確認内容欄のイベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_confirmer.bind("<FocusOut>", self._on_confirmer_change, add="+")
        self._ent_confirmer.bind("<Return>", self._on_confirmer_change, add="+")
        self._btn_add_row.configure(command=self._on_add_row_click)
        self._txt_confirm.bind_text_change(self._on_confirm_text_change)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            事前ブリーフィングセクションの現在状態を v1 互換辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 事前ブリーフィングカードの状態辞書。
        Example:
            state = card.get_state_data()
            # -> {'onsite_briefing': {...}}
        """
        return {
            "onsite_briefing": {
                "is_skipped": self._sec_briefing.is_skipped(),
                "is_briefing_done": self._sec_briefing.is_done(),
                "confirmer": self._ent_confirmer.get().strip(),
                "briefing_blocks": [row.get_data() for row in self._briefing_rows],
                "briefing_confirm_text": self._txt_confirm.get_text(),
            }
        }

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            事前ブリーフィングセクション全体のロック状態を切り替えます。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        self._sec_briefing.set_section_disabled(is_disabled)
    #endregion

    #region Private Methods
    def _restore_state(self) -> None:
        """
        Summary:
            保存済み状態データから確認者・明細行・確認内容を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_restoring = True
        try:
            raw: Any = self._state_data.get("onsite_briefing", {})
            section_data: dict[str, Any] = raw if isinstance(raw, dict) else {}
            self._ent_confirmer.delete(0, tk.END)
            self._ent_confirmer.insert(0, str(section_data.get("confirmer", "")))

            raw_blocks: Any = section_data.get("briefing_blocks", [])
            block_list: list[dict[str, Any]] = (
                [item for item in raw_blocks if isinstance(item, dict)]
                if isinstance(raw_blocks, list)
                else []
            )
            # allow_empty=False のため0件時は初期1行の空行を作成する
            if not block_list:
                block_list = [{"work_content_input": "", "work_detail_input": ""}]
            for block_data in block_list:
                self._append_detail_row(block_data)
            self._relayout_rows()

            confirm_text: str = (
                str(section_data["briefing_confirm_text"])
                if "briefing_confirm_text" in section_data
                else self._build_briefing_confirm_text()
            )
            self._txt_confirm.set_text(confirm_text)
            self._sec_briefing.set_skipped(bool(section_data.get("is_skipped", False)))
            self._sec_briefing.set_done(bool(section_data.get("is_briefing_done", False)))
        finally:
            self._is_restoring = False

    def _append_detail_row(self, row_data: dict[str, Any]) -> None:
        """
        Summary:
            明細行オブジェクトを生成して末尾へ追加します。
        Args:
            row_data: dict[str, Any] - 初期表示データ辞書。
        Returns:
            None - 戻り値なし。
        """
        row_obj = _FwsBriefingDetailRow(
            self._frm_rows,
            row_data=row_data,
            on_change=self._on_detail_rows_change,
            on_move_up=self._on_move_row_up,
            on_move_down=self._on_move_row_down,
            on_delete=self._on_delete_row,
        )
        self._briefing_rows.append(row_obj)

    def _relayout_rows(self) -> None:
        """
        Summary:
            明細行の grid 順序および行番号ラベルを再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, row_obj in enumerate(self._briefing_rows):
            row_obj.set_index(idx)
            row_obj.grid(row=idx, column=0, sticky=tk.EW, pady=(0, 4))

    def _build_briefing_confirm_text(self) -> str:
        """
        Summary:
            ブリーフィング明細行一覧から確認内容テキストを生成します。
        Description:
            作業詳細が非空の場合は CRLF を正規化した上で全行先頭に全角スペース「　」を付与します。
        Args:
            なし
        Returns:
            str - 整形済み確認内容テキスト。
        """
        lines: list[str] = []
        for row_obj in self._briefing_rows:
            row_data: dict[str, str] = row_obj.get_data()
            work_content: str = row_data["work_content_input"]
            work_detail: str = row_data["work_detail_input"]
            if work_content.strip():
                lines.append(work_content.replace("\r\n", "\n"))
            if work_detail.strip():
                for line in work_detail.replace("\r\n", "\n").split("\n"):
                    lines.append(f"　{line}")
        return "\n".join(lines)

    def _on_add_row_click(self) -> None:
        """
        Summary:
            明細行を1行追加し、確認内容再生成と状態保存通知を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._append_detail_row({"work_content_input": "", "work_detail_input": ""})
        self._relayout_rows()
        fws_gui_util_style.apply_widget_theme(self._frm_rows)
        self._on_detail_rows_change()

    def _on_move_row_up(self, target_row: "_FwsBriefingDetailRow") -> None:
        """
        Summary:
            指定明細行を1つ上へ移動して再採番・確認内容再生成を行います。
        Args:
            target_row: _FwsBriefingDetailRow - 移動対象の行オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        idx: int = self._briefing_rows.index(target_row)
        if idx <= 0:
            return
        self._briefing_rows[idx - 1], self._briefing_rows[idx] = (
            self._briefing_rows[idx],
            self._briefing_rows[idx - 1],
        )
        self._relayout_rows()
        self._on_detail_rows_change()

    def _on_move_row_down(self, target_row: "_FwsBriefingDetailRow") -> None:
        """
        Summary:
            指定明細行を1つ下へ移動して再採番・確認内容再生成を行います。
        Args:
            target_row: _FwsBriefingDetailRow - 移動対象の行オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        idx: int = self._briefing_rows.index(target_row)
        if idx >= len(self._briefing_rows) - 1:
            return
        self._briefing_rows[idx + 1], self._briefing_rows[idx] = (
            self._briefing_rows[idx],
            self._briefing_rows[idx + 1],
        )
        self._relayout_rows()
        self._on_detail_rows_change()

    def _on_delete_row(self, target_row: "_FwsBriefingDetailRow") -> None:
        """
        Summary:
            指定明細行を削除します（最後の1件は破棄せず値クリア）。
        Args:
            target_row: _FwsBriefingDetailRow - 削除対象の行オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if len(self._briefing_rows) <= 1:
            target_row.clear_values()
        else:
            self._briefing_rows.remove(target_row)
            target_row.destroy()
            self._relayout_rows()
        self._on_detail_rows_change()

    def _on_detail_rows_change(self) -> None:
        """
        Summary:
            明細行変更時に確認内容テキストを自動再生成して状態通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_restoring:
            return
        self._txt_confirm.set_text(self._build_briefing_confirm_text())
        self._notify_state_change()

    def _on_confirmer_change(self, _event: Any = None) -> None:
        """
        Summary:
            確認者入力確定時に状態変更を通知します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_confirm_text_change(self) -> None:
        """
        Summary:
            確認内容テキストの手動編集確定時に状態変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_skip_change(self, _skipped: bool) -> None:
        """
        Summary:
            スキップ状態切替時に状態変更を通知します。
        Args:
            _skipped: bool - スキップ状態（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()

    def _on_done_change(self, done: bool) -> None:
        """
        Summary:
            完了チェック変更時に状態通知と完了メモ追記を実行します。
        Args:
            done: bool - 完了 ON の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._notify_state_change()
        if not done or self._is_restoring:
            return
        self._append_done_memo(
            fws_const_chat_template.get_code_const(
                fws_const_chat_template.CODE_CONST_T0014_DONE_MEMO
            ).format(
                confirmer=self._ent_confirmer.get().strip(),
                briefing_confirm_text=self._txt_confirm.get_text(),
            )
        )
    #endregion


class _FwsBriefingDetailRow(ttk.Frame):
    """
    Summary:
        事前ブリーフィング明細の1行分入力・並替・削除を担う内部行クラス。
    Description:
        行番号・上下移動・削除ボタンを備えたヘッダ行と、作業内容 Entry・作業詳細 FwsTextScrolled を配置します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        row_data: dict[str, Any],
        on_change: Callable[[], None],
        on_move_up: Callable[["_FwsBriefingDetailRow"], None],
        on_move_down: Callable[["_FwsBriefingDetailRow"], None],
        on_delete: Callable[["_FwsBriefingDetailRow"], None],
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ブリーフィング明細行を生成・初期化します。
        Args:
            parent: tk.Misc - 配置先の親フレーム。
            row_data: dict[str, Any] - 初期表示値辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_move_up: Callable - 上移動コールバック。
            on_move_down: Callable - 下移動コールバック。
            on_delete: Callable - 削除コールバック。
            style: str - 外枠フレームスタイル。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は (6, 4)。
            **kwargs: Any - ttk.Frame 透過オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 変更通知コールバック"""
        self._on_move_up: Callable[["_FwsBriefingDetailRow"], None] = on_move_up
        """Callable - 上移動コールバック"""
        self._on_move_down: Callable[["_FwsBriefingDetailRow"], None] = on_move_down
        """Callable - 下移動コールバック"""
        self._on_delete: Callable[["_FwsBriefingDetailRow"], None] = on_delete
        """Callable - 削除コールバック"""
        self._lbl_index: ttk.Label
        """ttk.Label - 行番号表示ラベル"""
        self._ent_content: ttk.Entry
        """ttk.Entry - 作業内容入力欄"""
        self._txt_detail: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 作業詳細複数行入力欄"""
        self._btn_up: ttk.Button
        """ttk.Button - 上移動ボタン"""
        self._btn_down: ttk.Button
        """ttk.Button - 下移動ボタン"""
        self._btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""

        self._create_widgets()
        self._bind_events()
        self._set_data(row_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            明細行の操作ヘッダおよび入力ウィジェットを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.columnconfigure(0, weight=1)
        frm_header.grid(row=0, column=0, columnspan=2, sticky=tk.EW, pady=(0, 2))
        self._lbl_index = ttk.Label(frm_header, text="1.")
        self._lbl_index.grid(row=0, column=0, sticky=tk.W)
        self._btn_up = ttk.Button(frm_header, text="↑", width=3)
        self._btn_up.grid(row=0, column=1, padx=(2, 0))
        self._btn_down = ttk.Button(frm_header, text="↓", width=3)
        self._btn_down.grid(row=0, column=2, padx=(2, 0))
        self._btn_delete = ttk.Button(frm_header, text="削除", width=5)
        self._btn_delete.grid(row=0, column=3, padx=(4, 0))

        lbl_content: ttk.Label = ttk.Label(self, text="作業内容")
        lbl_content.grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(0, 2))
        self._ent_content = ttk.Entry(self, width=1)
        self._ent_content.grid(row=1, column=1, sticky=tk.EW, pady=(0, 2))

        lbl_detail: ttk.Label = ttk.Label(self, text="作業詳細")
        lbl_detail.grid(row=2, column=0, sticky=tk.NW, padx=(0, 8))
        self._txt_detail = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            height=2,
            wrap=tk.WORD,
        )
        self._txt_detail.grid(row=2, column=1, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            各ボタンおよび入力ウィジェットの変更通知イベントを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._btn_up.configure(command=functools.partial(self._on_move_up, self))
        self._btn_down.configure(command=functools.partial(self._on_move_down, self))
        self._btn_delete.configure(command=functools.partial(self._on_delete, self))
        self._ent_content.bind("<FocusOut>", self._on_field_focus_out, add="+")
        self._ent_content.bind("<Return>", self._on_field_focus_out, add="+")
        self._txt_detail.text_widget.bind("<FocusOut>", self._on_field_focus_out, add="+")
    #endregion

    #region Public Methods
    def set_index(self, index: int) -> None:
        """
        Summary:
            行番号ラベルを更新します。
        Args:
            index: int - 0始まり行番号。
        Returns:
            None - 戻り値なし。
        """
        self._lbl_index.configure(text=f"{index + 1}.")

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の現在入力値を辞書で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - work_content_input と work_detail_input の辞書。
        """
        return {
            "work_content_input": self._ent_content.get().strip(),
            "work_detail_input": str(self._txt_detail.get("1.0", "end-1c")),
        }

    def clear_values(self) -> None:
        """
        Summary:
            作業内容および作業詳細の入力値を空へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_content.delete(0, tk.END)
        self._txt_detail.delete("1.0", tk.END)
    #endregion

    #region Private Methods
    def _set_data(self, row_data: dict[str, Any]) -> None:
        """
        Summary:
            指定辞書から作業内容と作業詳細を復元します。
        Args:
            row_data: dict[str, Any] - 復元データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self._ent_content.delete(0, tk.END)
        self._ent_content.insert(0, str(row_data.get("work_content_input", "")))
        self._txt_detail.delete("1.0", tk.END)
        detail_text: str = str(row_data.get("work_detail_input", ""))
        if detail_text:
            self._txt_detail.insert("1.0", detail_text)

    def _on_field_focus_out(self, _event: Any = None) -> None:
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
#endregion
