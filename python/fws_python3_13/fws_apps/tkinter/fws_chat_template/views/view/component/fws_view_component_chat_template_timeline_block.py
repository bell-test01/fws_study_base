"""
Summary:
    時系列ブロックおよびタスクカードコンポーネントモジュール。
Description:
    タスクカード群およびソートツールバーを統括管理する自律型コンテナ FwsViewComponentChatTemplateTimelineBlock と、
    時系列タスクカード FwsViewComponentChatTemplateTimelineCard を定義します。
    また、各チェック項目に動的配置される補足UI（FwsTimelineExtraUiBase, FwsTimelineExtraUiOnsiteCall,
    FwsTimelineExtraUiTextOnly, FwsTimelineExtraUiHostCombo, FwsTimelineExtraUiTextTransform,
    FwsTimelineExtraUiDynamicSelector, FwsTimelineExtraUiDeviceSwap, FwsTimelineExtraUiReadonlyEntry,
    FwsTimelineExtraUiTemplateText, FwsTimelineExtraUiOnsitePrep, FwsTimelineExtraUiOnsiteWork,
    FwsTimelineOnsiteWorkBlock）および共通チェックシート参照パネル FwsTimelineChecksheetDocsPanel を同居集約して提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from datetime import datetime
from functools import partial
import json
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable
import weakref

from fws_lib.tkinter.util import (
    fws_util_lib_style,
    fws_util_lib_tkinter,
)
from fws_lib.tkinter.views.view.component import (
    fws_view_component_lib_accordion_block,
    fws_view_component_lib_hyperlink,
    fws_view_component_lib_resize_grip,
    fws_view_component_lib_scrollable_frame,
    fws_view_component_lib_scrolled_text,
)

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

#region classes
class FwsViewComponentChatTemplateTimelineBlock(ttk.Frame):
    """
    Summary:
        時系列ブロック親コンポーネントクラス。
    Description:
        ttk.Frame を継承し、上部並び替えツールバー、スクロールフレーム、
        プレースホルダーラベル、および時系列タスクカード群（FwsViewComponentChatTemplateTimelineCard）の生成・追加・削除・データ集約を自律統括します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、ツールバー、スクロール枠、プレースホルダーを生成・配置します。
        Args:
            parent: tk.Widget - 親ウィジェット。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)

        self.cards: list[FwsViewComponentChatTemplateTimelineCard] = []
        """list[FwsViewComponentChatTemplateTimelineCard] - 内包する時系列タスクカード保持リスト"""
        self.selected_card: FwsViewComponentChatTemplateTimelineCard | None = None
        """FwsViewComponentChatTemplateTimelineCard | None - 現在選択中の時系列タスクカード"""
        self.frm_sort_bar: ttk.Frame
        """ttk.Frame - 上部並び替えツールバーフレーム"""
        self.lbl_sort_order: ttk.Label
        """ttk.Label - 並び替えラベル"""
        self.cmb_sort_order: ttk.Combobox
        """ttk.Combobox - 並び替え選択コンボボックス"""
        self.btn_refresh_sort: ttk.Button
        """ttk.Button - ソートリフレッシュボタン"""
        self.scr_timeline: fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame
        """fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame - 時系列タスクカード表示用スクロールフレーム"""
        self.lbl_placeholder: ttk.Label
        """ttk.Label - タスクカード未追加時のプレースホルダーラベル"""
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - ドラッグ＆ドロップ挿入位置インジケータ"""
        self._drag_card: FwsViewComponentChatTemplateTimelineCard | None = None
        """FwsViewComponentChatTemplateTimelineCard | None - ドラッグ中の対象カード"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._is_dragging: bool = False
        """bool - ドラッグ移動中フラグ"""
        self._drag_target_index: int = -1
        """int - ドラッグ中の挿入予定ギャップインデックス"""
        self._on_refresh_sort: Callable[[], None]
        """Callable[[], None] - ソートリフレッシュボタン押下時コールバック"""
        self._on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード削除時コールバック"""
        self._on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - チェック状態変更時コールバック"""
        self._on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - スキップ状態変更時コールバック"""
        self._on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None] - 補足UI変更時コールバック"""
        self._on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック"""
        self._on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了状態変更時コールバック"""
        self._on_reorder: Callable[[list[int]], None]
        """Callable[[list[int]], None] - カード並び替え完了時コールバック"""
        self._device_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数"""
        self._planned_part_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数"""
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
        self._device_docs_provider: Callable[[str], dict[str, Any]]
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None]
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None]
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""

        self._init_layout()

    def _init_layout(self) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            上部ソートバー、スクロールフレーム、ドロップインジケータ、および初期プレースホルダーラベルを配置し、
            空白領域クリックでの選択解除イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. 上部ツールバー（ソートバー）
        self.frm_sort_bar = ttk.Frame(self)
        self.frm_sort_bar.pack(side=tk.TOP, fill=tk.X, pady=(0, 5))

        self.lbl_sort_order = ttk.Label(self.frm_sort_bar, text="並び替え:")
        self.lbl_sort_order.pack(side=tk.LEFT, padx=(0, 5))

        self.cmb_sort_order = ttk.Combobox(
            self.frm_sort_bar,
            state="readonly",
            values=[
                fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL,
                fws_const_chat_template.TIMELINE_SORT_ORDER_CATEGORY,
            ],
            width=12,
        )
        self.cmb_sort_order.set(fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL)
        self.cmb_sort_order.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_refresh_sort = ttk.Button(self.frm_sort_bar, text="リフレッシュ", width=10, command=self._on_refresh_sort_click)
        self.btn_refresh_sort.pack(side=tk.LEFT)

        # 2. スクロール可能フレーム
        self.scr_timeline = fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame(self)
        self.scr_timeline.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.scr_timeline.bind_background_click(self._on_background_click)

        # 3. プレースホルダーラベルおよびドロップ位置インジケータ
        self.lbl_placeholder = ttk.Label(
            self.scr_timeline.content_frame,
            text="（時系列タスクカード表示領域: メニューダブルクリックでここに追加されます）",
        )
        self.lbl_placeholder.pack(anchor=tk.NW, padx=10, pady=10)
        self.lbl_placeholder.bind("<ButtonPress-1>", self._on_background_click, add="+")

        self._frm_drop_indicator = tk.Frame(
            self.scr_timeline.content_frame,
            height=3,
            background=self._get_accent_color(),
        )
    #endregion

    #region Public Methods
    def set_callbacks(
        self,
        on_refresh_sort: Callable[[], None],
        on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None],
        on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None],
        on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None],
        on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None],
        on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_reorder: Callable[[list[int]], None],
        device_provider: Callable[[], list[dict[str, str]]],
        planned_part_provider: Callable[[], list[dict[str, str]]],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
    ) -> None:
        """
        Summary:
            時系列ブロックおよび配下カードの各種コールバック・プロバイダを設定します。
        Description:
            リフレッシュボタン押下時コールバック、カード内イベント用コールバック群、
            並び替え完了時コールバック、および補足UI用の各種プロバイダ・起動コールバックをブロック単位で一括登録します。
        Args:
            on_refresh_sort: Callable[[], None] - ソートリフレッシュ押下時コールバック。
            on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード削除時コールバック。
            on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - チェック変更時コールバック。
            on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - スキップ状態変更時コールバック。
            on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None] - 補足UI変更時コールバック。
            on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック。
            on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了変更時コールバック。
            on_reorder: Callable[[list[int]], None] - カード並び替え完了時コールバック。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数。
            planned_part_provider: Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._on_refresh_sort = on_refresh_sort
        self._on_delete = on_delete
        self._on_check_change = on_check_change
        self._on_skip_change = on_skip_change
        self._on_extra_change = on_extra_change
        self._on_memo_change = on_memo_change
        self._on_complete_change = on_complete_change
        self._on_reorder = on_reorder
        self._device_provider = device_provider
        self._planned_part_provider = planned_part_provider
        self._onsite_spare_provider = onsite_spare_provider
        self._device_docs_provider = device_docs_provider
        self._on_folder_click = on_folder_click
        self._on_file_double_click = on_file_double_click

    def add_card(
        self,
        task_time: str,
        category_name: str,
        task_name: str,
        task_template_id: str = "",
        item_number: int = 0,
        checklist_items: list[dict[str, Any]] | None = None,
        memo: str = "",
        insert_after_card: FwsViewComponentChatTemplateTimelineCard | None = None,
    ) -> FwsViewComponentChatTemplateTimelineCard:
        """
        Summary:
            時系列タスクカードを生成・追加します。
        Description:
            FwsViewComponentChatTemplateTimelineCard インスタンスを生成してスクロール枠内に pack 配置し、
            set_callbacks で登録された各種コールバックおよび device_provider を自動引き継ぎします。
            insert_after_card が cards に含まれる場合はその直後位置に中間挿入し、それ以外は末尾に追加します。
            追加後は新規カードを選択状態にし、末尾追加時は最下部へ、中間挿入時は挿入カードが見えるようスクロール調整します。
        Args:
            task_time: str - 作業時刻（例: "14:30"）。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_template_id: str - タスクテンプレートID（例: "T0001"）。
            item_number: int - タスク連番（デフォルト: 0）。
            checklist_items: list[dict[str, Any]] | None - チェックリスト初期項目リスト。
            memo: str - 初期メモ文字列。
            insert_after_card: FwsViewComponentChatTemplateTimelineCard | None - 挿入基準となる直前カード（末尾追加時は None）。
        Returns:
            FwsViewComponentChatTemplateTimelineCard - 生成された時系列タスクカードインスタンス。
        """
        card: FwsViewComponentChatTemplateTimelineCard = FwsViewComponentChatTemplateTimelineCard(
            master=self.scr_timeline.content_frame,
            task_time=task_time,
            category_name=category_name,
            task_name=task_name,
            task_template_id=task_template_id,
            item_number=item_number,
            checklist_items=checklist_items,
            memo=memo,
            on_delete=self._on_delete,
            on_check_change=self._on_check_change,
            on_skip_change=self._on_skip_change,
            on_extra_change=self._on_extra_change,
            on_memo_change=self._on_memo_change,
            on_complete_change=self._on_complete_change,
            on_select=self.select_card,
            on_drag_press=self._on_card_drag_press,
            on_drag_motion=self._on_card_drag_motion,
            on_drag_release=self._on_card_drag_release,
            device_provider=self._device_provider,
            planned_part_provider=self._planned_part_provider,
            onsite_spare_provider=self._onsite_spare_provider,
            device_docs_provider=self._device_docs_provider,
            on_folder_click=self._on_folder_click,
            on_file_double_click=self._on_file_double_click,
        )
        card.bind("<Destroy>", partial(self._on_card_destroyed, card))

        is_inserted: bool = False
        if insert_after_card is not None and insert_after_card in self.cards:
            insert_pos: int = self.cards.index(insert_after_card) + 1
            if insert_pos < len(self.cards):
                card.pack(side=tk.TOP, fill=tk.X, padx=5, pady=3, before=self.cards[insert_pos])
            else:
                card.pack(side=tk.TOP, fill=tk.X, padx=5, pady=3)
            self.cards.insert(insert_pos, card)
            is_inserted = True
        else:
            card.pack(side=tk.TOP, fill=tk.X, padx=5, pady=3)
            self.cards.append(card)

        fws_util_lib_style.apply_widget_theme(card)
        self.lbl_placeholder.pack_forget()
        self.select_card(card)
        self.update_idletasks()
        if is_inserted:
            self._scroll_card_into_view(card)
        else:
            self.scr_timeline.yview_moveto(1.0)
        return card

    def clear_cards(self) -> None:
        """
        Summary:
            全タスクカードを破棄・クリアします。
        Description:
            選択状態およびドラッグ状態をリセットし、保持している全 FwsViewComponentChatTemplateTimelineCard の
            delete メソッドを呼び出して破棄し、カード管理リストを空にしてプレースホルダーを再表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.selected_card = None
        self._reset_drag_state()
        for card in list(self.cards):
            card.delete()
        self.cards.clear()
        self.lbl_placeholder.pack(anchor=tk.NW, padx=10, pady=10)

    def set_cards_data(
        self,
        cards_data: list[dict[str, Any]],
    ) -> None:
        """
        Summary:
            時系列タスクカードデータを一括設定・復元します。
        Description:
            現在のカードをクリアした上で、渡されたカードデータリストを基にカードを再生成します。
            各カードの完了状態（is_completed）も正しく復元し、選択解除してスクロール位置を先頭に戻します。
        Args:
            cards_data: list[dict[str, Any]] - 設定するカードデータの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_cards()
        for item in cards_data:
            card: FwsViewComponentChatTemplateTimelineCard = self.add_card(
                task_time=str(item.get("task_time", "")),
                category_name=str(item.get("category_name", "")),
                task_name=str(item.get("task_name", "")),
                task_template_id=str(item.get("task_template_id", "")),
                item_number=int(item.get("item_number", 0)),
                checklist_items=item.get("check_items", []),
                memo=str(item.get("memo", "")),
            )
            if item.get("is_completed", False):
                card.set_completed(True)
        self.select_card(None)
        self.scr_timeline.yview_moveto(0.0)

    def select_card(self, card: FwsViewComponentChatTemplateTimelineCard | None) -> None:
        """
        Summary:
            指定カードを選択状態（または None で選択解除）に設定します。
        Description:
            selected_card を更新し、全カードの選択枠スタイルを同期します。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard | None - 選択対象カード（選択解除時は None）。
        Returns:
            None - 戻り値なし。
        """
        self.selected_card = card
        for current_card in self.cards:
            current_card.set_selected(current_card is card)

    def refresh_selection_style(self) -> None:
        """
        Summary:
            全カードの選択枠スタイルおよびドロップインジケータ色を現在テーマへ再適用します。
        Description:
            ダークモード／ライトモード切替後に呼び出され、選択中カードのアクセント枠色および
            ドロップ位置インジケータ色を現在のパレットに追従させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        for card in self.cards:
            card.refresh_selection_style()

    def get_ordered_item_numbers(self) -> list[int]:
        """
        Summary:
            現在の画面表示順でタスク連番（item_number）のリストを取得します。
        Description:
            保持している cards リストの並び順に従い、各カードの item_number をリスト化して返却します。
        Args:
            なし
        Returns:
            list[int] - 現在の表示順通りの item_number リスト。
        """
        return [card.item_number for card in self.cards]

    def get_sort_order(self) -> str:
        """
        Summary:
            現在選択されている並び替え種別を取得します。
        Description:
            並び替えコンボボックスで選択されている文字列を返却します。
        Args:
            なし
        Returns:
            str - 選択中の並び替え種別文字列。
        """
        return self.cmb_sort_order.get()

    def flush_focus(self) -> None:
        """
        Summary:
            時系列カード領域内の入力中ウィジェットのフォーカスを確定させます。
        Description:
            時系列カード領域（scr_timeline）配下にフォーカスがある場合のみ、
            リフレッシュボタンへフォーカスを移動し、イベントキューを処理して
            入力中メモや補足UIの FocusOut 自動保存を確定させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        focused: tk.Misc | None = self.focus_get()
        if focused is not None and str(focused).startswith(f"{self.scr_timeline}."):
            self.btn_refresh_sort.focus_set()
            self.update()
    #endregion

    #region Private Methods
    def _get_accent_color(self) -> str:
        """
        Summary:
            現在テーマに応じたアクセントカラーコードを取得します。
        Description:
            is_dark_mode() に応じて DARK_PALETTE または LIGHT_PALETTE の accent_bg を返却します。
        Args:
            なし
        Returns:
            str - アクセント背景カラーコード。
        """
        palette: dict[str, str] = (
            fws_util_lib_style.DARK_PALETTE
            if fws_util_lib_style.is_dark_mode()
            else fws_util_lib_style.LIGHT_PALETTE
        )
        return palette["accent_bg"]

    def _on_background_click(self, event: Any) -> None:
        """
        Summary:
            空白領域クリック時にカード選択を解除します。
        Description:
            スクロールフレームの背景またはプレースホルダー押下時に select_card(None) を実行します。
        Args:
            event: Any - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.select_card(None)

    def _scroll_card_into_view(self, card: FwsViewComponentChatTemplateTimelineCard) -> None:
        """
        Summary:
            指定カードがスクロール表示範囲外にある場合のみ見える位置へスクロール調整します。
        Description:
            content_frame 全体高さと Canvas 表示高さおよび現在のスクロール範囲を比較し、
            挿入したカードが上端または下端に見切れている場合のみ yview_moveto で表示範囲内へ収めます。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard - 表示対象カードインスタンス。
        Returns:
            None - 戻り値なし。
        """
        content_height: int = self.scr_timeline.content_frame.winfo_height()
        canvas_height: int = self.scr_timeline.winfo_height()
        if content_height <= canvas_height or content_height <= 1:
            return
        top_fraction, bottom_fraction = self.scr_timeline.yview()
        view_top: float = float(top_fraction) * content_height
        view_bottom: float = float(bottom_fraction) * content_height
        card_top: int = card.winfo_y()
        card_bottom: int = card_top + card.winfo_height()
        if card_top < view_top:
            self.scr_timeline.yview_moveto(card_top / content_height)
        elif card_bottom > view_bottom:
            self.scr_timeline.yview_moveto(max(0.0, (card_bottom - canvas_height) / content_height))

    def _on_card_drag_press(self, card: FwsViewComponentChatTemplateTimelineCard, event: Any) -> None:
        """
        Summary:
            カードヘッダー押下時にドラッグ開始準備を行います。
        Description:
            ドラッグ対象カードおよび開始Y座標を記録し、移動しきい値判定前の初期状態を設定します。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard - 押下されたカードインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        self._drag_card = card
        self._drag_start_y = int(event.y_root)
        self._is_dragging = False
        self._drag_target_index = -1

    def _on_card_drag_motion(self, card: FwsViewComponentChatTemplateTimelineCard, event: Any) -> None:
        """
        Summary:
            カードドラッグ中の挿入位置計算、スクロール追従、およびインジケータ更新を行います。
        Description:
            開始Y座標から5px以上移動した時点でドラッグ開始とみなし、スクロール枠上下端25px以内での
            自動スクロール追従、各カード中央Y座標に基づく挿入ギャップ算出、およびドロップインジケータ表示を行います。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard - ドラッグ中のカードインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_card is not card:
            return
        y_root: int = int(event.y_root)
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y) < 5:
                return
            self._is_dragging = True
            self.configure(cursor="fleur")

        scr_top: int = self.scr_timeline.winfo_rooty()
        scr_bottom: int = scr_top + self.scr_timeline.winfo_height()
        top_frac, bottom_frac = self.scr_timeline.yview()
        scrolled: bool = False
        if y_root < scr_top + 25 and float(top_frac) > 0.0:
            self.scr_timeline.yview("scroll", -1, "units")
            scrolled = True
        elif y_root > scr_bottom - 25 and float(bottom_frac) < 1.0:
            self.scr_timeline.yview("scroll", 1, "units")
            scrolled = True
        if scrolled:
            self.update_idletasks()

        target_index: int = self._calc_drop_index(y_root)
        if target_index != self._drag_target_index:
            self._drag_target_index = target_index
            self._show_drop_indicator(target_index)

    def _on_card_drag_release(self, card: FwsViewComponentChatTemplateTimelineCard, event: Any) -> None:
        """
        Summary:
            カードドロップ時に並び替え確定およびコールバック通知を行います。
        Description:
            インジケータ非表示およびカーソル復帰を行い、ドラッグ移動により位置が変化した場合のみ
            cards リストを更新して全カードを再配置し、_on_reorder コールバックを呼び出します。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard - ドロップされたカードインスタンス。
            event: Any - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_card is not card:
            return
        was_dragging: bool = self._is_dragging
        target_index: int = self._drag_target_index
        self._reset_drag_state()
        if not was_dragging or target_index < 0 or card not in self.cards:
            return

        old_index: int = self.cards.index(card)
        new_index: int = target_index - 1 if target_index > old_index else target_index
        if new_index == old_index:
            return

        self.cards.pop(old_index)
        self.cards.insert(new_index, card)
        self._repack_cards()
        self._on_reorder(self.get_ordered_item_numbers())

    def _calc_drop_index(self, y_root: int) -> int:
        """
        Summary:
            カーソルY座標からカード間の挿入ギャップインデックスを算出します。
        Description:
            各カードの中央Y座標（winfo_rooty() + winfo_height() // 2）と y_root を比較し、
            0〜len(cards) の挿入インデックスを返却します。
        Args:
            y_root: int - カーソルのスクリーンY座標。
        Returns:
            int - 挿入ギャップインデックス（0〜len(cards)）。
        """
        for idx, current_card in enumerate(self.cards):
            center_y: int = current_card.winfo_rooty() + (current_card.winfo_height() // 2)
            if y_root < center_y:
                return idx
        return len(self.cards)

    def _show_drop_indicator(self, target_index: int) -> None:
        """
        Summary:
            ドロップ位置インジケータを指定ギャップ位置に表示します。
        Description:
            現在テーマのアクセント色を背景に設定し、target_index に応じた位置へ pack 配置します。
        Args:
            target_index: int - 挿入ギャップインデックス（0〜len(cards)）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        self._frm_drop_indicator.pack_forget()
        if target_index < len(self.cards):
            self._frm_drop_indicator.pack(
                side=tk.TOP,
                fill=tk.X,
                padx=5,
                pady=1,
                before=self.cards[target_index],
            )
        else:
            self._frm_drop_indicator.pack(side=tk.TOP, fill=tk.X, padx=5, pady=1)

    def _reset_drag_state(self) -> None:
        """
        Summary:
            ドラッグ＆ドロップに関する内部状態および表示を初期化します。
        Description:
            ドロップ位置インジケータを非表示にし、カーソルを標準状態に戻した上でドラッグ状態変数をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_card = None
        self._drag_start_y = 0
        self._is_dragging = False
        self._drag_target_index = -1
        try:
            if self._frm_drop_indicator.winfo_exists():
                self._frm_drop_indicator.pack_forget()
            if self.winfo_exists():
                self.configure(cursor="")
        except tk.TclError:
            pass

    def _repack_cards(self) -> None:
        """
        Summary:
            cards リストの順序通りに全タスクカードを再配置します。
        Description:
            全カードの pack を解除した上で cards リスト順に再 pack し、レイアウトを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for current_card in self.cards:
            current_card.pack_forget()
        for current_card in self.cards:
            current_card.pack(side=tk.TOP, fill=tk.X, padx=5, pady=3)
        self.update_idletasks()

    def _on_refresh_sort_click(self) -> None:
        """
        Summary:
            ソートリフレッシュボタン押下時の内部ラッパー処理を行います。
        Description:
            登録されている _on_refresh_sort コールバックを呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_refresh_sort()

    def _on_card_destroyed(self, card: FwsViewComponentChatTemplateTimelineCard, event: Any = None) -> None:
        """
        Summary:
            タスクカード破棄時の自律内部後処理を行います。
        Description:
            管理リストからカードを除外し、選択中・ドラッグ中のカードが破棄対象であれば状態をクリアします。
            残カード数が0件になった場合はプレースホルダーラベルを再表示します。
            ウィンドウ破棄中のエラーをガードします。
        Args:
            card: FwsViewComponentChatTemplateTimelineCard - 破棄されたタスクカードインスタンス。
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and event.widget is not card:
            return
        if card in self.cards:
            self.cards.remove(card)
        if self.selected_card is card:
            self.selected_card = None
        if self._drag_card is card:
            self._reset_drag_state()

        try:
            if not self.lbl_placeholder.winfo_exists():
                return
        except Exception:
            return

        if len(self.cards) == 0:
            self.lbl_placeholder.pack(anchor=tk.NW, padx=10, pady=10)
    #endregion


class FwsViewComponentChatTemplateTimelineCard(ttk.Frame):
    """
    Summary:
        時系列タスクカードコンポーネントクラス。
    Description:
        ttk.Frame を継承し、FwsViewComponentLibAccordionBlock を内包して開閉可能なヘッダー部（アクション領域に削除ボタン）、
        スクロール可能なチェックリストとメモの左右分割ボディ部、作業完了トグルボタンを含むフッター部、
        およびボディ全体伸縮用リサイズグリップを配置・自律制御します。
    """

    BODY_MIN_HEIGHT_PX: int = 80
    """int - ボディ領域の最小高さ（ピクセル）"""
    BODY_MAX_RESIZE_HEIGHT_PX: int = 1000
    """int - ボディ領域の上限高さ（ピクセル）"""

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        task_time: str,
        category_name: str,
        task_name: str,
        on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None],
        on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None],
        on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None],
        on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None],
        on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_select: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_drag_press: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None],
        on_drag_motion: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None],
        on_drag_release: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None],
        device_provider: Callable[[], list[dict[str, str]]],
        planned_part_provider: Callable[[], list[dict[str, str]]],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        task_template_id: str = "",
        item_number: int = 0,
        checklist_items: list[dict[str, Any]] | None = None,
        memo: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、内部に FwsViewComponentLibAccordionBlock を内包配置した上で、
            ドラッグハンドル、ヘッダーアクション部、詳細ペイン、フッター、リサイズグリップウィジェットを生成・配置します。
        Args:
            master: tk.Widget - 親ウィジェット。
            task_time: str - 作業時刻（例: "14:30"）。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 削除時コールバック。
            on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - チェック状態変更時コールバック。
            on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - スキップ状態変更時コールバック。
            on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None] - 補足UI変更時コールバック。
            on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック。
            on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了状態変更時コールバック。
            on_select: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード選択時コールバック。
            on_drag_press: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ開始時コールバック。
            on_drag_motion: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ移動時コールバック。
            on_drag_release: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドロップ時コールバック。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数。
            planned_part_provider: Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            task_template_id: str - タスクテンプレートID（例: "T0001"）。
            item_number: int - タスク連番（デフォルト: 0）。
            checklist_items: list[dict[str, Any]] | None - チェックリスト初期項目リスト。
            memo: str - 初期メモ文字列。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, padding=2, **kwargs)

        self.item_number: int = item_number
        """int - タスク連番"""
        self.task_time: str = task_time
        """str - 作業時刻文字列"""
        self.category_name: str = category_name
        """str - 作業分類名"""
        self.task_name: str = task_name
        """str - 作業項目名"""
        self.task_template_id: str = task_template_id
        """str - タスクテンプレートID"""
        self.is_completed: bool = False
        """bool - 作業完了状態フラグ"""
        self._is_selected: bool = False
        """bool - カード選択状態フラグ"""
        self.check_items: list[dict[str, Any]] = []
        """list[dict[str, Any]] - チェックリスト項目情報リスト"""
        self._is_sash_manual: bool = False
        """bool - ユーザーによるサッシュ手動調整済みフラグ"""
        self._select_bound_widgets: weakref.WeakSet[tk.Misc] = weakref.WeakSet()
        """weakref.WeakSet[tk.Misc] - カード選択イベントバインド済みウィジェット管理集合"""
        self.on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None] = on_delete
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 削除時通知コールバック"""
        self.on_check_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] = on_check_change
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - チェック状態変更時通知コールバック"""
        self.on_skip_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] = on_skip_change
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, bool], None] - スキップ状態変更時通知コールバック"""
        self.on_extra_change: Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None] = on_extra_change
        """Callable[[FwsViewComponentChatTemplateTimelineCard, int, dict[str, Any]], None] - 補足UI変更時通知コールバック"""
        self.on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] = on_memo_change
        """Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時通知コールバック"""
        self.on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None] = on_complete_change
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了状態変更時通知コールバック"""
        self.on_select: Callable[[FwsViewComponentChatTemplateTimelineCard], None] = on_select
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 選択時通知コールバック"""
        self.on_drag_press: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] = on_drag_press
        """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ押下時通知コールバック"""
        self.on_drag_motion: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] = on_drag_motion
        """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ移動時通知コールバック"""
        self.on_drag_release: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] = on_drag_release
        """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドロップ時通知コールバック"""
        self.device_provider: Callable[[], list[dict[str, str]]] = device_provider
        """Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数"""
        self.planned_part_provider: Callable[[], list[dict[str, str]]] = planned_part_provider
        """Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数"""
        self.onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
        self.device_docs_provider: Callable[[str], dict[str, Any]] = device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self.on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self.on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""

        self.blk_accordion: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - 内包アコーディオンブロックウィジェット"""
        self.lbl_drag_handle: ttk.Label
        """ttk.Label - ドラッグ並び替え用ハンドルラベル"""
        self.btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""
        self.frm_body: ttk.Frame
        """ttk.Frame - 左右分割ペインを内包し高さを制御するボディフレーム"""
        self.paned_body: ttk.PanedWindow
        """ttk.PanedWindow - 左右分割ペインウィンドウ"""
        self.scr_checklist: fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame
        """fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame - 左側チェックリスト用スクロールフレーム"""
        self.frm_checklist: ttk.Frame
        """ttk.Frame - 左側チェックリストフレーム"""
        self.frm_memo: ttk.Frame
        """ttk.Frame - 右側メモフレーム"""
        self.txt_memo: fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText
        """fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText - メモ入力用スクロールテキスト"""
        self.frm_footer: ttk.Frame
        """ttk.Frame - フッターフレーム"""
        self.btn_complete: ttk.Button
        """ttk.Button - 作業完了トグルボタン"""
        self.grp_body: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - ボディ領域用リサイズグリップ"""

        self._create_widgets(checklist_items, memo)

    def _create_widgets(
        self,
        checklist_items: list[dict[str, Any]] | None,
        memo: str,
    ) -> None:
        """
        Summary:
            タスクカード内の追加ウィジェットを生成し配置します。
        Description:
            内部に FwsViewComponentLibAccordionBlock を内包配置し、ヘッダーアクション部への削除ボタン配置、
            高さ制御可能なボディフレーム内への左右分割ペイン（スクロール対応チェックリスト・メモ）、
            最小高さ〜上限高さの範囲で左ペイン全要素を見切れず表示する初期高さ設定、
            フッター部（完了ボタン）、およびボディ用リサイズグリップを順に構築します。
        Args:
            checklist_items: list[dict[str, Any]] | None - チェックリスト初期項目リスト。
            memo: str - 初期メモ文字列。
        Returns:
            None - 戻り値なし。
        """
        # 1. 自身の直下に FwsViewComponentLibAccordionBlock を配置（内包）
        self.blk_accordion = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self,
            title=f"[{self.task_time}] {self.category_name} - {self.task_name}",
            is_expanded=True,
        )
        self.blk_accordion.pack(fill=tk.BOTH, expand=True)

        # ヘッダー左端（トグルボタンの前）にドラッグハンドルを配置しD&Dイベントをバインド
        self.lbl_drag_handle = ttk.Label(
            self.blk_accordion.frm_header,
            text="⠿",
            cursor="fleur",
        )
        self.lbl_drag_handle.pack(side=tk.LEFT, padx=(0, 3), before=self.blk_accordion.btn_toggle)
        for drag_widget in (
            self.lbl_drag_handle,
            self.blk_accordion.frm_header,
            self.blk_accordion.lbl_title,
        ):
            drag_widget.bind("<ButtonPress-1>", partial(self.on_drag_press, self), add="+")
            drag_widget.bind("<B1-Motion>", partial(self.on_drag_motion, self), add="+")
            drag_widget.bind("<ButtonRelease-1>", partial(self.on_drag_release, self), add="+")

        # 2. アコーディオンのヘッダー右側アクション領域に削除ボタンを配置
        self.btn_delete = ttk.Button(
            self.blk_accordion.frm_header_actions,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )
        self.btn_delete.pack(side=tk.RIGHT)

        # 3. アコーディオンのコンテンツコンテナ内に高さ制御用ボディフレームと左右分割ペインを配置
        self.frm_body = ttk.Frame(self.blk_accordion.container)
        self.frm_body.pack(side=tk.TOP, fill=tk.X)
        self.frm_body.pack_propagate(False)

        self.paned_body = ttk.PanedWindow(self.frm_body, orient=tk.HORIZONTAL)
        self.paned_body.pack(fill=tk.BOTH, expand=True)

        # 左ペイン: スクロール対応チェックリスト
        self.scr_checklist = fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame(
            self.paned_body,
        )
        self.frm_checklist = ttk.Frame(self.scr_checklist.content_frame, padding=5)
        self.frm_checklist.pack(fill=tk.X, expand=True)
        raw_items: list[dict[str, Any]] = checklist_items if checklist_items is not None else []
        for item in raw_items:
            title: str = str(item.get("title", ""))
            display_text: str = str(item.get("display_text", ""))
            append_text: str = str(item.get("append_text", ""))
            extra_builder: str = str(item.get("extra_builder", ""))
            extra_data_val: Any = item.get("extra_data", "")
            item_seq: int = int(item.get("item_seq", 1))
            var: tk.BooleanVar = tk.BooleanVar(value=bool(item.get("is_checked", False)))
            is_skip: bool = bool(item.get("is_skip", False))

            initial_extra_data: dict[str, Any] = {}
            if isinstance(extra_data_val, str) and extra_data_val.strip():
                try:
                    initial_extra_data = json.loads(extra_data_val)
                except Exception:
                    initial_extra_data = {}
            elif isinstance(extra_data_val, dict):
                initial_extra_data = extra_data_val

            extra_ui: FwsTimelineExtraUiBase | None = None
            var_skip: tk.BooleanVar | None = None
            chk_skip: ttk.Checkbutton | None = None

            if title:
                frm_title_row = ttk.Frame(self.frm_checklist)
                frm_title_row.pack(fill=tk.X, pady=(4, 1))

                lbl_title = ttk.Label(frm_title_row, text=f"・{title}")
                lbl_title.pack(side=tk.LEFT)

                var_skip = tk.BooleanVar(value=is_skip)
                chk_skip = ttk.Checkbutton(
                    frm_title_row,
                    text="スキップする。",
                    variable=var_skip,
                    command=partial(self._on_skip_toggle, item_seq, var_skip),
                )
                chk_skip.pack(side=tk.LEFT, padx=(10, 0))

                extra_ui = self._build_extra_ui(
                    extra_builder=extra_builder,
                    initial_extra_data=initial_extra_data,
                    item_seq=item_seq,
                    padx=(15, 0),
                    pady=(0, 2),
                )

                chk: ttk.Checkbutton = ttk.Checkbutton(
                    self.frm_checklist,
                    text=display_text,
                    variable=var,
                    command=partial(self._on_check_toggle, item_seq, var),
                )
                chk.pack(anchor=tk.W, padx=(15, 0), pady=(0, 2))
                chk_widget: tk.Widget = chk
            elif extra_builder == "device_swap":
                lbl_title = ttk.Label(self.frm_checklist, text=f"・ {display_text}")
                lbl_title.pack(anchor=tk.W, pady=2)

                ui_cls:FwsTimelineExtraUiBase = EXTRA_UI_REGISTRY[extra_builder]
                extra_ui = ui_cls(
                    self.frm_checklist,
                    initial_data=initial_extra_data,
                    on_change=partial(self._on_extra_ui_change, item_seq),
                    report_var=var,
                    on_report_toggle=partial(self._on_check_toggle, item_seq, var),
                    device_provider=self.device_provider,
                    planned_part_provider=self.planned_part_provider,
                    onsite_spare_provider=self.onsite_spare_provider,
                    device_docs_provider=self.device_docs_provider,
                    on_folder_click=self.on_folder_click,
                    on_file_double_click=self.on_file_double_click,
                    on_memo_append=self.append_memo_line,
                    on_bind_select=self._bind_select_recursive,
                )
                extra_ui.pack(fill=tk.X, padx=(10, 0), pady=(0, 4))
                chk_widget = lbl_title
            else:
                chk = ttk.Checkbutton(
                    self.frm_checklist,
                    text=display_text,
                    variable=var,
                )
                chk.configure(command=partial(self._on_check_toggle, item_seq, var))
                chk.pack(anchor=tk.W, pady=2)
                chk_widget = chk

                extra_ui = self._build_extra_ui(
                    extra_builder=extra_builder,
                    initial_extra_data=initial_extra_data,
                    item_seq=item_seq,
                    padx=(20, 0),
                    pady=(0, 4),
                )

            self.check_items.append(
                {
                    "checklist_template_id": str(item.get("checklist_template_id", "")),
                    "task_template_id": str(item.get("task_template_id", "")),
                    "item_seq": item_seq,
                    "title": title,
                    "display_text": display_text,
                    "append_text": append_text,
                    "extra_builder": extra_builder,
                    "extra_ui": extra_ui,
                    "var": var,
                    "chk_widget": chk_widget,
                    "is_skip": is_skip,
                    "var_skip": var_skip,
                    "chk_skip": chk_skip,
                }
            )
            if title and is_skip:
                self._apply_item_skip_state(item_seq, True)

        self.paned_body.add(self.scr_checklist, weight=1)

        # 右ペイン: メモ
        self.frm_memo = ttk.Frame(self.paned_body, padding=5)
        self.txt_memo = fws_view_component_lib_scrolled_text.FwsViewComponentLibScrolledText(
            self.frm_memo,
            width=1,
            height=6,
            wrap=tk.NONE,
        )
        self.txt_memo.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        if memo:
            self.txt_memo.insert("1.0", memo)
        self.txt_memo.bind("<FocusOut>", self._on_memo_focus_out)

        self.paned_body.add(self.frm_memo, weight=1)
        self.paned_body.bind("<Configure>", self._on_paned_body_configure)
        self.paned_body.bind("<B1-Motion>", self._on_paned_body_drag)

        # ボディ初期高さの算出・設定（左ペイン全要素が初期表示される自然高さを最小〜上限範囲に収める）
        self.frm_checklist.update_idletasks()
        self.frm_memo.update_idletasks()
        natural_height: int = max(self.frm_checklist.winfo_reqheight(), self.frm_memo.winfo_reqheight())
        initial_height: int = max(
            self.BODY_MIN_HEIGHT_PX,
            min(self.BODY_MAX_RESIZE_HEIGHT_PX, natural_height),
        )
        self.frm_body.configure(height=initial_height)

        # 4. フッターフレーム
        self.frm_footer = ttk.Frame(self.blk_accordion.container)
        self.frm_footer.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 0))

        self.btn_complete = ttk.Button(
            self.frm_footer,
            text="作業完了",
            command=self._on_toggle_complete,
        )
        self.btn_complete.pack(side=tk.RIGHT)

        # 5. リサイズグリップ（最下部）
        self.grp_body = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self.blk_accordion.container,
            target_widget=self.frm_body,
            min_lines=self.BODY_MIN_HEIGHT_PX,
            max_lines=self.BODY_MAX_RESIZE_HEIGHT_PX,
            line_height_px=1,
        )
        self.grp_body.pack(side=tk.TOP, fill=tk.X, pady=(2, 0))

        # 6. 削除ボタンを除く全子孫ウィジェットへ選択イベントを再帰バインド
        self._bind_select_recursive(self)
    #endregion

    #region Public Methods
    def set_selected(self, is_selected: bool) -> None:
        """
        Summary:
            カードの選択状態を設定し、選択枠スタイルを更新します。
        Description:
            内部フラグ _is_selected を更新し、refresh_selection_style を呼び出して外枠ハイライトを反映します。
        Args:
            is_selected: bool - 選択状態（True: 選択中、False: 非選択）。
        Returns:
            None - 戻り値なし。
        """
        self._is_selected = is_selected
        self.refresh_selection_style()

    def refresh_selection_style(self) -> None:
        """
        Summary:
            現在の選択状態およびテーマに応じた外枠スタイルを適用します。
        Description:
            選択時は fws_util_lib_style.is_dark_mode() に応じた accent_bg を
            SelectedTimelineCard.TFrame スタイルへ設定してカードへ適用し、非選択時は "TFrame" へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_selected:
            palette: dict[str, str] = (
                fws_util_lib_style.DARK_PALETTE
                if fws_util_lib_style.is_dark_mode()
                else fws_util_lib_style.LIGHT_PALETTE
            )
            ttk.Style().configure("SelectedTimelineCard.TFrame", background=palette["accent_bg"])
            self.configure(style="SelectedTimelineCard.TFrame")
        else:
            self.configure(style="TFrame")

    def delete(self) -> None:
        """
        Summary:
            カード自身を破棄します。
        Description:
            自身のウィジェット（内包するアコーディオンブロックを含む）を破棄（destroy）します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.destroy()

    def set_completed(self, is_completed: bool) -> None:
        """
        Summary:
            作業完了状態を設定し、ボタン表示を更新します。
        Description:
            完了フラグを指定された真偽値に更新し、ボタンの表示テキストを「作業完了解除」または「作業完了」に切り替えます。
            完了時はアコーディオンを自動で折りたたみ、解除時は自動で展開します。
        Args:
            is_completed: bool - 作業完了状態。
        Returns:
            None - 戻り値なし。
        """
        self.is_completed = is_completed
        self.btn_complete.configure(text="作業完了解除" if is_completed else "作業完了")
        if self.is_completed:
            if self.blk_accordion.is_expanded:
                self.blk_accordion.toggle()
        else:
            if not self.blk_accordion.is_expanded:
                self.blk_accordion.toggle()

    def get_check_item(self, item_seq: int) -> dict[str, Any] | None:
        """
        Summary:
            指定された連番のチェック項目情報を取得します。
        Description:
            保持している check_items リストから item_seq が一致する辞書を検索して返却します。
        Args:
            item_seq: int - チェック項目連番。
        Returns:
            dict[str, Any] | None - チェック項目情報辞書、未検出時はNone。
        """
        for item in self.check_items:
            if item["item_seq"] == item_seq:
                return item
        return None

    def get_formatted_append_text(self, item_seq: int, now_time_str: str) -> str:
        """
        Summary:
            チェック項目に対するメモ追記用整形文字列を取得します。
        Description:
            該当項目に補足UIが存在する場合はその format_memo_text を呼び出し、
            存在しない場合は "[HH:MM] append_text" 形式の文字列を生成して返却します。
        Args:
            item_seq: int - チェック項目連番。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        chk_info = self.get_check_item(item_seq)
        if not chk_info:
            return ""
        base_text: str = str(chk_info.get("append_text", ""))
        extra_ui = chk_info.get("extra_ui")
        if extra_ui is not None:
            return extra_ui.format_memo_text(base_text, now_time_str)
        return f"[{now_time_str}] {base_text}"

    def append_memo_text(self, append_line: str) -> str:
        """
        Summary:
            メモテキストエリアの末尾に整形文字列を自動追記します。
        Description:
            既存のメモ本文の末尾に改行を挟んで指定文字列を追記し、追記後のメモ全文を返却します。
        Args:
            append_line: str - 追記する文字列。
        Returns:
            str - 追記後のメモ本文全文。
        """
        current_memo: str = str(self.txt_memo.get("1.0", tk.END)).rstrip("\r\n")
        if current_memo:
            new_memo: str = f"{current_memo}\n{append_line}"
        else:
            new_memo = append_line
        self.txt_memo.delete("1.0", tk.END)
        self.txt_memo.insert("1.0", new_memo)
        return new_memo

    def append_memo_line(self, append_line: str) -> None:
        """
        Summary:
            メモ欄へ1行追記し、DBオートセーブ通知を発火します。
        Description:
            append_memo_text でメモ本文の末尾へ文字列を追記した後、
            on_memo_change コールバックを呼び出してDBへの即時保存を行います。
        Args:
            append_line: str - 追記する文字列。
        Returns:
            None - 戻り値なし。
        """
        new_memo: str = self.append_memo_text(append_line)
        self.on_memo_change(self, new_memo)
    #endregion

    #region Private Methods
    def _build_extra_ui(
        self,
        extra_builder: str,
        initial_extra_data: dict[str, Any],
        item_seq: int,
        padx: tuple[int, int],
        pady: tuple[int, int],
    ) -> FwsTimelineExtraUiBase | None:
        """
        Summary:
            補足UIを生成してチェックリストフレームへ配置します。
        Description:
            extra_builder がレジストリに存在する場合、対応する補足UIクラスを生成し、
            指定された余白で pack 配置してインスタンスを返却します。存在しない場合は None を返却します。
        Args:
            extra_builder: str - 補足UIビルダー識別子。
            initial_extra_data: dict[str, Any] - 補足UIの初期データ辞書。
            item_seq: int - チェック項目連番。
            padx: tuple[int, int] - 横方向余白。
            pady: tuple[int, int] - 縦方向余白。
        Returns:
            FwsTimelineExtraUiBase | None - 生成された補足UIインスタンス、対象外の場合は None。
        """
        if extra_builder not in EXTRA_UI_REGISTRY:
            return None
        ui_cls:FwsTimelineExtraUiBase = EXTRA_UI_REGISTRY[extra_builder]
        extra_ui: FwsTimelineExtraUiBase = ui_cls(
            self.frm_checklist,
            initial_data=initial_extra_data,
            on_change=partial(self._on_extra_ui_change, item_seq),
            device_provider=self.device_provider,
            planned_part_provider=self.planned_part_provider,
            onsite_spare_provider=self.onsite_spare_provider,
            device_docs_provider=self.device_docs_provider,
            on_folder_click=self.on_folder_click,
            on_file_double_click=self.on_file_double_click,
            on_memo_append=self.append_memo_line,
            on_bind_select=self._bind_select_recursive,
        )
        extra_ui.pack(fill=tk.X, padx=padx, pady=pady)
        return extra_ui

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時のイベント処理を行います。
        Description:
            設定されている削除コールバックを呼び出した上で、自身を破棄（delete）します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.on_delete(self)
        self.delete()

    def _on_check_toggle(self, item_seq: int, var: tk.BooleanVar) -> None:
        """
        Summary:
            チェックリスト項目のチェック状態トグル処理を行います。
        Description:
            チェック状態変更コールバックに自身、item_seq、およびチェック真偽値を渡して呼び出します。
        Args:
            item_seq: int - チェック項目連番。
            var: tk.BooleanVar - チェック状態変数。
        Returns:
            None - 戻り値なし。
        """
        self.on_check_change(self, item_seq, bool(var.get()))

    def _on_skip_toggle(self, item_seq: int, var_skip: tk.BooleanVar) -> None:
        """
        Summary:
            チェックリスト項目のスキップ状態トグル処理を行います。
        Description:
            スキップ状態に応じて配下ウィジェットの活性/非活性を切り替え、
            スキップ状態変更コールバックに自身、item_seq、およびスキップ真偽値を渡して呼び出します。
        Args:
            item_seq: int - チェック項目連番。
            var_skip: tk.BooleanVar - スキップ状態変数。
        Returns:
            None - 戻り値なし。
        """
        is_skip: bool = bool(var_skip.get())
        self._apply_item_skip_state(item_seq, is_skip)
        self.on_skip_change(self, item_seq, is_skip)

    def _apply_item_skip_state(self, item_seq: int, is_skip: bool) -> None:
        """
        Summary:
            指定チェック項目のスキップ状態に応じて配下ウィジェットの活性/非活性を切り替えます。
        Description:
            check_items から該当項目を取得し、実行確認チェックボタンおよび補足UIの活性/非活性を同期します。
        Args:
            item_seq: int - チェック項目連番。
            is_skip: bool - スキップ状態（True: 非活性、False: 活性）。
        Returns:
            None - 戻り値なし。
        """
        chk_info: dict[str, Any] | None = self.get_check_item(item_seq)
        if not chk_info:
            return
        chk_info["is_skip"] = is_skip
        chk_widget: Any = chk_info.get("chk_widget")
        if isinstance(chk_widget, ttk.Checkbutton):
            chk_widget.configure(state="disabled" if is_skip else "normal")
        extra_ui: Any = chk_info.get("extra_ui")
        if extra_ui is not None:
            extra_ui.set_disabled(is_skip)

    def _on_extra_ui_change(self, item_seq: int) -> None:
        """
        Summary:
            補足UI変更時のイベント処理を行います。
        Description:
            該当項目の補足UIからデータを取得し、on_extra_change コールバックを呼び出します。
        Args:
            item_seq: int - チェック項目連番。
        Returns:
            None - 戻り値なし。
        """
        chk_info = self.get_check_item(item_seq)
        if chk_info and chk_info.get("extra_ui"):
            data = chk_info["extra_ui"].get_data()
            self.on_extra_change(self, item_seq, data)

    def _on_memo_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            メモ入力欄フォーカスアウト時のイベント処理を行います。
        Description:
            メモ変更コールバックに自身および現在のメモ文字列を渡して呼び出します。
        Args:
            event: Any - イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        memo_text: str = str(self.txt_memo.get("1.0", tk.END)).rstrip("\r\n")
        self.on_memo_change(self, memo_text)

    def _on_toggle_complete(self) -> None:
        """
        Summary:
            作業完了トグル処理を行います。
        Description:
            自身の完了フラグを反転させてボタン表示を更新し、完了状態変更コールバックに自身を渡して呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.set_completed(not self.is_completed)
        self.on_complete_change(self)

    def _on_paned_body_configure(self, event: tk.Event) -> None:
        """
        Summary:
            左右分割ペインのリサイズイベント処理を行います。
        Description:
            ユーザーによるサッシュ手動調整前かつ有効な横幅が確定したタイミングで、
            左右ペインが均等幅（50:50）となるようサッシュ位置を中央に設定します。
        Args:
            event: tk.Event - TkinterのConfigureイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_sash_manual and event.width > 1:
            self.paned_body.sashpos(0, event.width // 2)

    def _on_paned_body_drag(self, event: tk.Event) -> None:
        """
        Summary:
            左右分割ペインのサッシュ手動ドラッグ検知処理を行います。
        Description:
            ユーザーがサッシュをドラッグした際に手動調整済みフラグを立て、
            以降のConfigureイベントでサッシュ位置が上書きされないようにします。
        Args:
            event: tk.Event - TkinterのB1-Motionイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._is_sash_manual = True

    def _bind_select_recursive(self, widget: tk.Misc) -> None:
        """
        Summary:
            カード内の全子孫ウィジェット（削除ボタンを除く）へ選択イベントを再帰バインドします。
        Description:
            btn_delete を除外した自身および全子孫ウィジェットに対し、未バインドの場合のみ
            <ButtonPress-1> を add="+" でバインドし、カード内のどこをクリックしてもカード選択が行われるようにします。
        Args:
            widget: tk.Misc - バインド対象ウィジェット。
        Returns:
            None - 戻り値なし。
        """
        if widget is self.btn_delete:
            return
        if widget not in self._select_bound_widgets:
            widget.bind("<ButtonPress-1>", self._on_widget_press, add="+")
            self._select_bound_widgets.add(widget)
        for child in widget.winfo_children():
            self._bind_select_recursive(child)

    def _on_widget_press(self, event: Any) -> None:
        """
        Summary:
            カード内ウィジェット押下時の選択通知処理を行います。
        Description:
            on_select コールバックへ自身を渡してカード選択状態に切り替えます。
        Args:
            event: Any - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.on_select(self)
    #endregion


class FwsTimelineExtraUiBase(ttk.Frame):
    """
    Summary:
        時系列チェックリスト補足UI基底クラス。
    Description:
        ttk.Frame を継承し、各補足入力UIの共通インターフェースおよびフォーカスアウト変更通知コールバックを管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        device_provider: Callable[[], list[dict[str, str]]],
        planned_part_provider: Callable[[], list[dict[str, str]]],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        on_memo_append: Callable[[str], None],
        on_bind_select: Callable[[tk.Misc], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、初期データ、変更通知コールバック、および各種プロバイダ・操作コールバックを保持します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - フォーカスアウト等の入力変更通知コールバック。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報レコード一覧取得プロバイダ関数。
            planned_part_provider: Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            on_memo_append: Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック関数。
            on_bind_select: Callable[[tk.Misc], None] - 動的生成ウィジェットへカード選択イベントを再帰バインドするコールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)
        self.on_change: Callable[[], None] = on_change
        """Callable[[], None] - 入力変更通知コールバック"""
        self.device_provider: Callable[[], list[dict[str, str]]] = device_provider
        """Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数"""
        self.planned_part_provider: Callable[[], list[dict[str, str]]] = planned_part_provider
        """Callable[[], list[dict[str, str]]] - 交換予定パーツ情報プロバイダ関数"""
        self.onsite_spare_provider: Callable[[], list[dict[str, str]]] = onsite_spare_provider
        """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
        self.device_docs_provider: Callable[[str], dict[str, Any]] = device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self.on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self.on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
        self.on_memo_append: Callable[[str], None] = on_memo_append
        """Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック関数"""
        self.on_bind_select: Callable[[tk.Misc], None] = on_bind_select
        """Callable[[tk.Misc], None] - 動的生成ウィジェット用カード選択イベントバインドコールバック"""
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            UIの入力データを辞書形式で取得します。
        Description:
            サブクラスでオーバーライドして各入力ウィジェットの値を辞書として返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {}

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データをUI入力欄に反映します。
        Description:
            サブクラスでオーバーライドして渡された辞書の値を各入力ウィジェットに設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        pass

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            サブクラスでオーバーライドして現在時刻、ベース文言および入力値に応じた整形文字列を返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        return f"[{now_time_str}] {base_text}"

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            補足UI配下ウィジェットの活性/非活性状態を一括設定します。
        Description:
            自身の子孫ウィジェットを再帰走査し、対象入力・操作ウィジェットの state を切り替えた上で、
            現在テーマの配色（tk.Text の非活性グレーアウト等）を再適用します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._set_widget_disabled_recursive(self, is_disabled)
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _set_widget_disabled_recursive(self, widget: tk.Misc, is_disabled: bool) -> None:
        """
        Summary:
            指定ウィジェット配下を再帰走査して活性/非活性状態を切り替えます。
        Description:
            FwsTimelineChecksheetDocsPanel は専用の set_disabled へ委譲して再帰を打ち切り、
            FwsViewComponentLibHyperlink は内部 _txt_link の常時 disabled 設計を保つため走査対象外とします。
            その他の対象ウィジェット種別（Entry, Combobox, Checkbutton, Button, Text, Label）の state を変更し、
            子ウィジェットへ再帰適用します。
        Args:
            widget: tk.Misc - 走査対象ウィジェット。
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(widget, FwsTimelineChecksheetDocsPanel):
            widget.set_disabled(is_disabled)
            return
        if isinstance(widget, fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink):
            return
        state_val: str = "disabled" if is_disabled else "normal"
        if isinstance(widget, (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Button, tk.Text, ttk.Label)):
            widget.configure(state=state_val)
        for child in widget.winfo_children():
            self._set_widget_disabled_recursive(child, is_disabled)

    def _notify_change(self, event: Any = None) -> None:
        """
        Summary:
            入力値変更（FocusOut等）を外部へ通知します。
        Description:
            設定されている on_change コールバックを呼び出します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.on_change()

    def _get_device_hostnames(self) -> list[str]:
        """
        Summary:
            機器情報プロバイダから一意なホスト名一覧を取得します。
        Description:
            device_provider から機器レコード一覧を取得し、空文字を除外した上で昇順ソート済みの一意リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 一意かつ昇順ソート済みのホスト名一覧。
        """
        records: list[dict[str, str]] = self.device_provider()
        return sorted(list(set(r.get("hostname", "") for r in records if r.get("hostname"))))
    #endregion


class FwsTimelineExtraUiOnsiteCall(FwsTimelineExtraUiBase):
    """
    Summary:
        「オンサイトへ電話連絡実施」専用補足入力UIクラス。
    Description:
        電話実施者、サービスセンタ、電話受領者のEntry入力欄および複数行連絡事項（Text）を提供し、
        値の取得・設定およびメモ追記用文字列の整形を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に各入力項目（実施者、連絡先、受領者、連絡事項）を配置し、
            FocusOutイベントをバインドして初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self.ent_operator: ttk.Entry
        """ttk.Entry - 電話実施者入力欄"""
        self.ent_center: ttk.Entry
        """ttk.Entry - 電話先サービスセンタ入力欄"""
        self.ent_receiver: ttk.Entry
        """ttk.Entry - 電話受領者入力欄"""
        self.txt_notes: tk.Text
        """tk.Text - 複数行連絡事項入力欄"""
        self.grp_notes: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 連絡事項入力欄用リサイズグリップ"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            実施者、連絡先、受領者のEntry、連絡事項のTextおよびその直下にリサイズグリップをgrid配置し、
            各入力ウィジェットに <FocusOut> イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_operator = ttk.Label(self, text="実施者:")
        lbl_operator.grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_operator = ttk.Entry(self, width=1)
        self.ent_operator.grid(row=0, column=1, sticky=tk.EW, pady=1)
        self.ent_operator.bind("<FocusOut>", self._notify_change)

        lbl_center = ttk.Label(self, text="連絡先:")
        lbl_center.grid(row=1, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_center = ttk.Entry(self, width=1)
        self.ent_center.grid(row=1, column=1, sticky=tk.EW, pady=1)
        self.ent_center.bind("<FocusOut>", self._notify_change)

        lbl_receiver = ttk.Label(self, text="受領者:")
        lbl_receiver.grid(row=2, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_receiver = ttk.Entry(self, width=1)
        self.ent_receiver.grid(row=2, column=1, sticky=tk.EW, pady=1)
        self.ent_receiver.bind("<FocusOut>", self._notify_change)

        lbl_notes = ttk.Label(self, text="連絡事項:")
        lbl_notes.grid(row=3, column=0, sticky=tk.NW, padx=(0, 4), pady=1)
        self.txt_notes = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self.txt_notes.grid(row=3, column=1, sticky=tk.EW, pady=1)
        self.txt_notes.bind("<FocusOut>", self._notify_change)
        self.grp_notes = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_notes,
        )
        self.grp_notes.grid(row=4, column=1, sticky=tk.EW, pady=(1, 0))
        self.columnconfigure(1, weight=1)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            実施者、連絡先、受領者、および連絡事項の各文字列を取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "operator": self.ent_operator.get().strip(),
            "center": self.ent_center.get().strip(),
            "receiver": self.ent_receiver.get().strip(),
            "notes": self.txt_notes.get("1.0", "end-1c").rstrip("\r\n"),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            渡された辞書から各項目の値を抽出し、EntryおよびTextへ設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.ent_operator.delete(0, tk.END)
        self.ent_operator.insert(0, str(data.get("operator", "")))
        self.ent_center.delete(0, tk.END)
        self.ent_center.insert(0, str(data.get("center", "")))
        self.ent_receiver.delete(0, tk.END)
        self.ent_receiver.insert(0, str(data.get("receiver", "")))
        self.txt_notes.delete("1.0", tk.END)
        notes = data.get("notes", "")
        if notes:
            self.txt_notes.insert("1.0", str(notes))

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            現在時刻付きベース文言、NOC/実施者 ⇒ 連絡先/受領者 行、および連絡事項（存在する場合）を改行結合して返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        data: dict[str, Any] = self.get_data()
        lines: list[str] = [f"[{now_time_str}] {base_text}"]
        lines.append(f"NOC/{data.get('operator', '')} ⇒ {data.get('center', '')}/{data.get('receiver', '')}")
        notes: str = data.get("notes", "")
        if notes:
            lines.append(notes)
        return "\n".join(lines)
    #endregion


class FwsTimelineExtraUiTextOnly(FwsTimelineExtraUiBase):
    """
    Summary:
        テキストのみ（複数行）の補足入力UIクラス。
    Description:
        複数行テキストエリア（任意のキャプションラベルおよび追記モード対応）を提供し、
        入力値の取得・設定およびメモ追記用文字列の整形を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に任意のキャプションラベルおよび複数行テキストエリアを配置し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書（text, label, append_mode）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self._label_text: str = ""
        """str - 上部キャプションラベル文字列"""
        self._append_mode: str = ""
        """str - メモ追記モード（"base": ベース文言のみ、空文字: 入力テキスト追記）"""
        self.lbl_caption: ttk.Label
        """ttk.Label - 上部キャプションラベル"""
        self.txt_content: tk.Text
        """tk.Text - 複数行テキスト入力エリア"""
        self.grp_content: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - テキスト入力エリア用リサイズグリップ"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            上部キャプションラベル、複数行Textウィジェットおよびその直下にリサイズグリップを生成して配置し、<FocusOut> イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_caption = ttk.Label(self, text="", anchor=tk.W)
        self.txt_content = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self.txt_content.pack(fill=tk.X, expand=True, pady=1)
        self.txt_content.bind("<FocusOut>", self._notify_change)
        self.grp_content = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_content,
        )
        self.grp_content.pack(fill=tk.X, pady=(1, 0))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            テキストエリアの全文字列、キャプション文字列、および追記モードを取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（text, label, append_mode）。
        """
        return {
            "text": self.txt_content.get("1.0", "end-1c").rstrip("\r\n"),
            "label": self._label_text,
            "append_mode": self._append_mode,
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            label が非空の場合は上部キャプションラベルを表示し、空の場合は非表示にします。
            また、append_mode および text の値を抽出して設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書（text, label, append_mode）。
        Returns:
            None - 戻り値なし。
        """
        self._label_text = str(data.get("label", ""))
        self._append_mode = str(data.get("append_mode", ""))
        if self._label_text:
            self.lbl_caption.configure(text=self._label_text)
            self.lbl_caption.pack(before=self.txt_content, anchor=tk.W, fill=tk.X, pady=(0, 1))
        else:
            self.lbl_caption.pack_forget()

        self.txt_content.delete("1.0", tk.END)
        text_val: Any = data.get("text", "")
        if text_val:
            self.txt_content.insert("1.0", str(text_val))

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            append_mode が "base" の場合は入力テキストを転記せず時刻付きベース文言のみを返却します。
            それ以外の場合は、テキストが存在すればベース文言の直下に改行して追記し、空であればベース文言のみを返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        if self._append_mode == "base":
            return f"[{now_time_str}] {base_text}"
        data: dict[str, Any] = self.get_data()
        text: str = str(data.get("text", ""))
        if text:
            return f"[{now_time_str}] {base_text}\n{text}"
        return f"[{now_time_str}] {base_text}"
    #endregion


class FwsTimelineExtraUiHostCombo(FwsTimelineExtraUiBase):
    """
    Summary:
        ホスト名選択コンボボックス補足UIクラス。
    Description:
        画面左ペインの機器テーブルに入力されているホスト名一覧をドロップダウン選択する補足UIを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        device_provider: Callable[[], list[dict[str, str]]],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            機器情報プロバイダ関数を基底クラスへ引き渡し、LabelとComboboxを配置して初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報レコード取得関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            initial_data=initial_data,
            on_change=on_change,
            device_provider=device_provider,
            padding=(15, 2, 0, 4),
            **kwargs,
        )

        self.cmb_host: ttk.Combobox
        """ttk.Combobox - ホスト名選択コンボボックス"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            LabelおよびComboboxウィジェットをgrid配置し、展開時イベントやFocusOutイベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_host = ttk.Label(self, text="ホスト名:")
        lbl_host.grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=1)

        self.cmb_host = ttk.Combobox(self, width=1, postcommand=self._on_post_command)
        self.cmb_host.grid(row=0, column=1, sticky=tk.EW, pady=1)
        self.cmb_host.bind("<FocusOut>", self._notify_change)
        self.cmb_host.bind("<<ComboboxSelected>>", self._notify_change)
        self.columnconfigure(1, weight=1)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            選択されたホスト名文字列を取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "hostname": self.cmb_host.get().strip(),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            渡された辞書から hostname の値を抽出し、Comboboxへ設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_host.set(str(data.get("hostname", "")))

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            ホスト名が選択されていれば対象ホスト情報を付加して返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        data: dict[str, Any] = self.get_data()
        hostname: str = str(data.get("hostname", ""))
        if hostname:
            return f"[{now_time_str}] {base_text} (対象ホスト: {hostname})"
        return f"[{now_time_str}] {base_text}"
    #endregion

    #region Private Methods
    def _on_post_command(self) -> None:
        """
        Summary:
            コンボボックス展開時の最新ホスト名一覧取得処理を行います。
        Description:
            保持している device_provider から最新ホスト名候補を一意かつソート済みで取得してコンボボックスへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: list[str] = self._get_device_hostnames()
        self.cmb_host.configure(values=candidates)
    #endregion


class FwsTimelineExtraUiTextTransform(FwsTimelineExtraUiBase):
    """
    Summary:
        テキスト連動加工補足UIクラス。
    Description:
        入力テキストをチェックボックス押下により連動加工（大文字化・プレフィックス付与）して出力する補足UIを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            入力Entry、加工チェックボックス、出力Entryを配置し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self.ent_source: ttk.Entry
        """ttk.Entry - 入力テキスト欄"""
        self.var_transform: tk.BooleanVar
        """tk.BooleanVar - 加工適用チェック状態変数"""
        self.chk_transform: ttk.Checkbutton
        """ttk.Checkbutton - 加工適用チェックボタン"""
        self.ent_target: ttk.Entry
        """ttk.Entry - 加工結果出力欄"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            入力Entry、連動加工用Checkbutton、加工結果Entryをgrid配置し、イベントを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_source = ttk.Label(self, text="入力テキスト:")
        lbl_source.grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_source = ttk.Entry(self, width=1)
        self.ent_source.grid(row=0, column=1, sticky=tk.EW, pady=1)
        self.ent_source.bind("<FocusOut>", self._on_source_focus_out)

        self.var_transform = tk.BooleanVar(value=False)
        self.chk_transform = ttk.Checkbutton(
            self,
            text="加工適用 (大文字化)",
            variable=self.var_transform,
            command=self._on_transform_toggle,
        )
        self.chk_transform.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=1)

        lbl_target = ttk.Label(self, text="加工結果:")
        lbl_target.grid(row=2, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_target = ttk.Entry(self, width=1)
        self.ent_target.grid(row=2, column=1, sticky=tk.EW, pady=1)
        self.ent_target.bind("<FocusOut>", self._notify_change)
        self.columnconfigure(1, weight=1)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            入力テキスト、加工フラグ、加工結果テキストを取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "source_text": self.ent_source.get().strip(),
            "is_transformed": bool(self.var_transform.get()),
            "target_text": self.ent_target.get().strip(),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            渡された辞書から各項目の値を抽出し、ウィジェットへ設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.ent_source.delete(0, tk.END)
        self.ent_source.insert(0, str(data.get("source_text", "")))
        self.var_transform.set(bool(data.get("is_transformed", False)))
        self.ent_target.delete(0, tk.END)
        self.ent_target.insert(0, str(data.get("target_text", "")))

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            加工結果テキストが存在する場合はベース文言の直下に改行して追記し返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        data: dict[str, Any] = self.get_data()
        target_text: str = str(data.get("target_text", ""))
        if target_text:
            return f"[{now_time_str}] {base_text}\n{target_text}"
        return f"[{now_time_str}] {base_text}"
    #endregion

    #region Private Methods
    def _on_transform_toggle(self) -> None:
        """
        Summary:
            加工適用チェックボックストグル時の連動処理を行います。
        Description:
            先頭で加工結果欄をクリアし、チェックONかつ入力テキストが存在する場合のみ大文字化して加工結果欄へ出力します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_target.delete(0, tk.END)
        src: str = self.ent_source.get().strip()
        if self.var_transform.get() and src:
            self.ent_target.insert(0, f"[PROCESSED] {src.upper()}")
        self._notify_change()

    def _on_source_focus_out(self, event: tk.Event | None = None) -> None:
        """
        Summary:
            入力テキストのフォーカス喪失時処理を行います。
        Description:
            加工トグル処理（_on_transform_toggle）を呼び出して加工結果を再計算・反映します。
        Args:
            event: tk.Event | None - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._on_transform_toggle()
    #endregion


class FwsTimelineExtraUiDynamicSelector(FwsTimelineExtraUiBase):
    """
    Summary:
        動的アイテム切替補足UIクラス。
    Description:
        コンボボックス・オプションチェックボックス・切替ボタンにより、コンテナ内のウィジェットを動的に切替・配置します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            モード選択・オプション部・動的ウィジェットコンテナを配置し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self.cmb_mode: ttk.Combobox
        """ttk.Combobox - モード選択コンボボックス"""
        self.var_opt1: tk.BooleanVar
        """tk.BooleanVar - オプション1チェック状態変数"""
        self.chk_opt1: ttk.Checkbutton
        """ttk.Checkbutton - オプション1チェックボタン"""
        self.var_opt2: tk.BooleanVar
        """tk.BooleanVar - タイムスタンプ付与チェック状態変数"""
        self.chk_opt2: ttk.Checkbutton
        """ttk.Checkbutton - タイムスタンプ付与チェックボタン"""
        self.btn_switch: ttk.Button
        """ttk.Button - アイテム切替・反映ボタン"""
        self.frm_dynamic_container: ttk.Frame
        """ttk.Frame - 動的ウィジェット配置用コンテナフレーム"""
        self._current_dynamic_widget: tk.Widget | None = None
        """tk.Widget | None - 現在生成されている動的ウィジェット"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            モードコンボ、オプションチェックボックス、切替ボタン、動的コンテナを配置し、初期UIを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_ctrl = ttk.Frame(self)
        frm_ctrl.pack(fill=tk.X, pady=1)

        lbl_mode = ttk.Label(frm_ctrl, text="モード:")
        lbl_mode.pack(side=tk.LEFT, padx=(0, 2))
        self.cmb_mode = ttk.Combobox(frm_ctrl, state="readonly", values=["モードA", "モードB", "モードC"], width=10)
        self.cmb_mode.set("モードA")
        self.cmb_mode.pack(side=tk.LEFT, padx=(0, 4))

        self.var_opt1 = tk.BooleanVar(value=False)
        self.chk_opt1 = ttk.Checkbutton(frm_ctrl, text="詳細オプション1", variable=self.var_opt1)
        self.chk_opt1.pack(side=tk.LEFT, padx=(0, 4))

        self.var_opt2 = tk.BooleanVar(value=False)
        self.chk_opt2 = ttk.Checkbutton(frm_ctrl, text="タイムスタンプ付与", variable=self.var_opt2)
        self.chk_opt2.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_switch = ttk.Button(frm_ctrl, text="アイテム切替 / 反映", width=16, command=self._on_switch_click)
        self.btn_switch.pack(side=tk.LEFT)

        self.frm_dynamic_container = ttk.Frame(self)
        self.frm_dynamic_container.pack(fill=tk.X, pady=(2, 0))

        self._switch_dynamic_ui()
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            モード、各オプション、動的ウィジェットの現在文字列を取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "mode": self.cmb_mode.get(),
            "opt1": bool(self.var_opt1.get()),
            "opt2": bool(self.var_opt2.get()),
            "dynamic_value": self._get_dynamic_value(),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            モード、各オプションを反映後、動的コンテナ内ウィジェットを再生成して値を設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        mode: str = str(data.get("mode", "モードA"))
        if mode in ["モードA", "モードB", "モードC"]:
            self.cmb_mode.set(mode)
        self.var_opt1.set(bool(data.get("opt1", False)))
        self.var_opt2.set(bool(data.get("opt2", False)))
        dyn_val: str = str(data.get("dynamic_value", ""))
        self._switch_dynamic_ui(initial_value=dyn_val)

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            モード、有効オプション名、および動的入力値をフォーマットした文字列を返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        mode: str = self.cmb_mode.get()
        dyn_val: str = self._get_dynamic_value()
        opts: list[str] = []
        if self.var_opt1.get():
            opts.append("オプション1")
        if self.var_opt2.get():
            opts.append("タイムスタンプ")
        opt_str: str = f" ({', '.join(opts)})" if opts else ""
        val_str: str = f" : {dyn_val}" if dyn_val else ""
        return f"[{now_time_str}] {base_text} [{mode}]{opt_str}{val_str}"

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            補足UI配下ウィジェットの活性/非活性状態を一括設定します。
        Description:
            基底クラスの非活性切替を実行した上で、モード選択コンボボックスの readonly 状態を維持します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        self.cmb_mode.configure(state="disabled" if is_disabled else "readonly")
    #endregion

    #region Private Methods
    def _on_switch_click(self) -> None:
        """
        Summary:
            アイテム切替・反映ボタン押下時の処理を行います。
        Description:
            コンテナ内ウィジェットを再生成し、変更通知を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._switch_dynamic_ui()
        self._notify_change()

    def _switch_dynamic_ui(self, initial_value: str = "") -> None:
        """
        Summary:
            動的ウィジェットの生成・切替を行います。
        Description:
            モード（A: Entry, B: Label, C: Text）およびタイムスタンプオプションに応じてウィジェットを再構築します。
        Args:
            initial_value: str - 初期設定文字列。
        Returns:
            None - 戻り値なし。
        """
        for child in self.frm_dynamic_container.winfo_children():
            child.destroy()

        mode: str = self.cmb_mode.get()
        has_timestamp: bool = bool(self.var_opt2.get())
        time_prefix: str = f"[{datetime.now().strftime('%H:%M')}] " if has_timestamp else ""

        if mode == "モードA":
            ent = ttk.Entry(self.frm_dynamic_container, width=1)
            ent.pack(fill=tk.X, expand=True, pady=1)
            if initial_value:
                ent.insert(0, initial_value)
            elif has_timestamp:
                ent.insert(0, time_prefix)
            ent.bind("<FocusOut>", self._notify_change)
            self._current_dynamic_widget = ent
        elif mode == "モードB":
            lbl_text: str = "【固定表示】モードB 稼働中"
            if has_timestamp:
                lbl_text = f"{time_prefix}{lbl_text}"
            lbl = ttk.Label(self.frm_dynamic_container, text=lbl_text)
            lbl.pack(anchor=tk.W, pady=1)
            self._current_dynamic_widget = lbl
        else:
            txt = tk.Text(self.frm_dynamic_container, height=2, width=1, undo=True, wrap=tk.NONE)
            txt.pack(fill=tk.X, expand=True, pady=1)
            if initial_value:
                txt.insert("1.0", initial_value)
            elif has_timestamp:
                txt.insert("1.0", time_prefix)
            txt.bind("<FocusOut>", self._notify_change)
            grp = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
                self.frm_dynamic_container,
                target_widget=txt,
            )
            grp.pack(fill=tk.X, pady=(1, 0))
            self._current_dynamic_widget = txt

        fws_util_lib_style.apply_widget_theme(self.frm_dynamic_container)
        self.on_bind_select(self.frm_dynamic_container)

    def _get_dynamic_value(self) -> str:
        """
        Summary:
            現在の動的ウィジェットから値を取得します。
        Description:
            Entry, Label, Text の種別に応じて文字列を取得して返却します。
        Args:
            なし
        Returns:
            str - 入力または表示文字列。
        """
        if isinstance(self._current_dynamic_widget, ttk.Entry):
            return self._current_dynamic_widget.get().strip()
        if isinstance(self._current_dynamic_widget, ttk.Label):
            return self._current_dynamic_widget.cget("text").strip()
        if isinstance(self._current_dynamic_widget, tk.Text):
            return self._current_dynamic_widget.get("1.0", "end-1c").rstrip("\r\n")
        return ""
    #endregion


class FwsTimelineExtraUiDeviceSwap(FwsTimelineExtraUiBase):
    """
    Summary:
        機器交換（抜去・搭載）補足入力UIクラス。
    Description:
        現場での機器交換作業において、抜去後および搭載のホスト名・型番・S/Nの入力・自動補完、
        報告用テキストの動的整形、スキップ切替、および親カードチェック状態と連動する報告実施チェックボタンを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        report_var: tk.BooleanVar,
        on_report_toggle: Callable[[], None],
        device_provider: Callable[[], list[dict[str, str]]],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            スキップ制御、抜去機器情報、搭載機器情報、報告用テキスト、報告実施チェックボックスを配置し、
            初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            report_var: tk.BooleanVar - 親カードのチェック状態変数。
            on_report_toggle: Callable[[], None] - 報告実施チェック押下時の親カード通知コールバック。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報取得関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            master,
            initial_data=initial_data,
            on_change=on_change,
            device_provider=device_provider,
            padding=(15, 2, 0, 4),
            **kwargs,
        )

        self.report_var: tk.BooleanVar = report_var
        """tk.BooleanVar - 報告実施チェック状態変数"""
        self.on_report_toggle: Callable[[], None] = on_report_toggle
        """Callable[[], None] - 報告実施トグル通知コールバック"""

        self.var_skip: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - スキップチェック状態変数"""
        self.chk_skip: ttk.Checkbutton
        """ttk.Checkbutton - 当該項目スキップチェックボタン"""
        self.cmb_remove_host: ttk.Combobox
        """ttk.Combobox - 抜去後ホスト名選択コンボボックス"""
        self.ent_remove_model: ttk.Entry
        """ttk.Entry - 抜去後型番入力欄"""
        self.ent_remove_serial: ttk.Entry
        """ttk.Entry - 抜去後S/N入力欄"""
        self.cmb_install_host: ttk.Combobox
        """ttk.Combobox - 搭載ホスト名選択コンボボックス"""
        self.ent_install_model: ttk.Entry
        """ttk.Entry - 搭載型番入力欄"""
        self.ent_install_serial: ttk.Entry
        """ttk.Entry - 搭載S/N入力欄"""
        self.txt_report: tk.Text
        """tk.Text - 報告用テキストエリア"""
        self.grp_report: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 報告用テキストエリア用リサイズグリップ"""
        self.chk_report: ttk.Checkbutton
        """ttk.Checkbutton - 報告実施チェックボタン"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            スキップチェック、抜去グループ、搭載グループ、報告テキスト、報告実施チェックをgrid配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. スキップ制御
        self.chk_skip = ttk.Checkbutton(
            self,
            text="当該項目をskipする",
            variable=self.var_skip,
            command=self._on_skip_toggle,
        )
        self.chk_skip.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 2))

        # 2. 抜去機器情報
        lbl_remove_host = ttk.Label(self, text="抜去後ホスト名:")
        lbl_remove_host.grid(row=1, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.cmb_remove_host = ttk.Combobox(self, width=1, postcommand=self._on_post_command)
        self.cmb_remove_host.grid(row=1, column=1, sticky=tk.EW, pady=1)
        self.cmb_remove_host.bind("<<ComboboxSelected>>", partial(self._on_host_selected, "remove"))
        self.cmb_remove_host.bind("<FocusOut>", self._on_field_focus_out)

        lbl_remove_model = ttk.Label(self, text="型番:")
        lbl_remove_model.grid(row=2, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_remove_model = ttk.Entry(self, width=1)
        self.ent_remove_model.grid(row=2, column=1, sticky=tk.EW, pady=1)
        self.ent_remove_model.bind("<FocusOut>", self._on_field_focus_out)

        lbl_remove_serial = ttk.Label(self, text="S/N:")
        lbl_remove_serial.grid(row=3, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_remove_serial = ttk.Entry(self, width=1)
        self.ent_remove_serial.grid(row=3, column=1, sticky=tk.EW, pady=1)
        self.ent_remove_serial.bind("<FocusOut>", self._on_field_focus_out)

        # 3. 搭載機器情報
        lbl_install_host = ttk.Label(self, text="搭載ホスト名:")
        lbl_install_host.grid(row=4, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.cmb_install_host = ttk.Combobox(self, width=1, postcommand=self._on_post_command)
        self.cmb_install_host.grid(row=4, column=1, sticky=tk.EW, pady=1)
        self.cmb_install_host.bind("<<ComboboxSelected>>", partial(self._on_host_selected, "install"))
        self.cmb_install_host.bind("<FocusOut>", self._on_field_focus_out)

        lbl_install_model = ttk.Label(self, text="型番:")
        lbl_install_model.grid(row=5, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_install_model = ttk.Entry(self, width=1)
        self.ent_install_model.grid(row=5, column=1, sticky=tk.EW, pady=1)
        self.ent_install_model.bind("<FocusOut>", self._on_field_focus_out)

        lbl_install_serial = ttk.Label(self, text="S/N:")
        lbl_install_serial.grid(row=6, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_install_serial = ttk.Entry(self, width=1)
        self.ent_install_serial.grid(row=6, column=1, sticky=tk.EW, pady=1)
        self.ent_install_serial.bind("<FocusOut>", self._on_field_focus_out)

        # 4. 報告用テキスト
        lbl_report = ttk.Label(self, text="報告用テキスト:")
        lbl_report.grid(row=7, column=0, sticky=tk.NW, padx=(0, 4), pady=1)
        self.txt_report = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self._apply_report_text_style(is_skip=False)
        self.txt_report.grid(row=7, column=1, sticky=tk.EW, pady=1)
        self.txt_report.bind("<FocusOut>", self._notify_change)
        self.grp_report = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_report,
        )
        self.grp_report.grid(row=8, column=1, sticky=tk.EW, pady=(1, 0))

        # 5. 報告実施チェック
        self.chk_report = ttk.Checkbutton(
            self,
            text="報告を実施",
            variable=self.report_var,
            command=self._on_report_toggle,
        )
        self.chk_report.grid(row=9, column=0, columnspan=2, sticky=tk.W, pady=(2, 0))
        self.columnconfigure(1, weight=1)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            スキップフラグ、抜去情報、搭載情報、報告テキストを取得して辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "is_skip": bool(self.var_skip.get()),
            "remove_host": self.cmb_remove_host.get().strip(),
            "remove_model": self.ent_remove_model.get().strip(),
            "remove_serial": self.ent_remove_serial.get().strip(),
            "install_host": self.cmb_install_host.get().strip(),
            "install_model": self.ent_install_model.get().strip(),
            "install_serial": self.ent_install_serial.get().strip(),
            "report_text": self.txt_report.get("1.0", "end-1c").rstrip("\r\n"),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            渡された辞書から各項目の値を抽出し、ウィジェットへ設定してスキップ状態を同期します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.var_skip.set(bool(data.get("is_skip", False)))
        self.cmb_remove_host.set(str(data.get("remove_host", "")))
        self.ent_remove_model.delete(0, tk.END)
        self.ent_remove_model.insert(0, str(data.get("remove_model", "")))
        self.ent_remove_serial.delete(0, tk.END)
        self.ent_remove_serial.insert(0, str(data.get("remove_serial", "")))
        self.cmb_install_host.set(str(data.get("install_host", "")))
        self.ent_install_model.delete(0, tk.END)
        self.ent_install_model.insert(0, str(data.get("install_model", "")))
        self.ent_install_serial.delete(0, tk.END)
        self.ent_install_serial.insert(0, str(data.get("install_serial", "")))

        self.txt_report.configure(state="normal")
        self.txt_report.delete("1.0", tk.END)
        report_text: Any = data.get("report_text", "")
        if report_text:
            self.txt_report.insert("1.0", str(report_text))

        self._on_skip_toggle()

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            現在時刻付きベース文言を返却します（親メモ欄に "[HH:MM] 工程終了" を追記）。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        return f"[{now_time_str}] {base_text}"
    #endregion

    #region Private Methods
    def _on_skip_toggle(self) -> None:
        """
        Summary:
            スキップチェックボックストグル時の連動処理を行います。
        Description:
            スキップ状態に応じて直下の全入力ウィジェットの活性/非活性状態および背景色・文字色を切り替え、変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_skip: bool = bool(self.var_skip.get())
        state_val: str = "disabled" if is_skip else "normal"
        self.cmb_remove_host.configure(state=state_val)
        self.ent_remove_model.configure(state=state_val)
        self.ent_remove_serial.configure(state=state_val)
        self.cmb_install_host.configure(state=state_val)
        self.ent_install_model.configure(state=state_val)
        self.ent_install_serial.configure(state=state_val)
        self._apply_report_text_style(is_skip)
        self.chk_report.configure(state=state_val)
        self._notify_change()

    def _on_post_command(self) -> None:
        """
        Summary:
            コンボボックス展開時の最新ホスト名一覧取得処理を行います。
        Description:
            基底クラスの _get_device_hostnames を通じて一意なホスト名候補を取得し、コンボボックスへ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        hostnames: list[str] = self._get_device_hostnames()
        self.cmb_remove_host.configure(values=hostnames)
        self.cmb_install_host.configure(values=hostnames)

    def _on_host_selected(self, target: str, event: Any = None) -> None:
        """
        Summary:
            ホスト名選択時の連動処理を行います。
        Description:
            選択されたホスト名に対応する機器レコードから型番およびS/Nを各Entryに自動補完し、報告用テキストを更新します。
        Args:
            target: str - 対象機器区分（"remove" または "install"）。
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        selected_host: str = (
            self.cmb_remove_host.get().strip() if target == "remove" else self.cmb_install_host.get().strip()
        )
        if selected_host:
            records = self.device_provider()
            for r in records:
                if r.get("hostname") == selected_host:
                    if target == "remove":
                        if r.get("model_name"):
                            self.ent_remove_model.delete(0, tk.END)
                            self.ent_remove_model.insert(0, r["model_name"])
                        if r.get("serial_number"):
                            self.ent_remove_serial.delete(0, tk.END)
                            self.ent_remove_serial.insert(0, r["serial_number"])
                    else:
                        if r.get("model_name"):
                            self.ent_install_model.delete(0, tk.END)
                            self.ent_install_model.insert(0, r["model_name"])
                        if r.get("serial_number"):
                            self.ent_install_serial.delete(0, tk.END)
                            self.ent_install_serial.insert(0, r["serial_number"])
                    break
        self._update_report_text()
        self._notify_change()

    def _on_field_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            入力フィールドフォーカス喪失時の処理を行います。
        Description:
            報告用テキストを自動整形・反映し、変更通知を発火します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._update_report_text()
        self._notify_change()

    def _update_report_text(self) -> None:
        """
        Summary:
            報告用テキストを各入力項目の値から自動整形して反映します。
        Description:
            {remove_host}/{remove_model}/{remove_serial}\n{install_host}/{install_model}/{install_serial}
            の形式で整形したテキストを txt_report に設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        rem_host: str = self.cmb_remove_host.get().strip()
        rem_model: str = self.ent_remove_model.get().strip()
        rem_serial: str = self.ent_remove_serial.get().strip()
        ins_host: str = self.cmb_install_host.get().strip()
        ins_model: str = self.ent_install_model.get().strip()
        ins_serial: str = self.ent_install_serial.get().strip()
        line1: str = f"{rem_host}/{rem_model}/{rem_serial}"
        line2: str = f"{ins_host}/{ins_model}/{ins_serial}"
        formatted_text: str = f"{line1}\n{line2}"

        is_skip: bool = bool(self.var_skip.get())
        if is_skip:
            self.txt_report.configure(state="normal")
        self.txt_report.delete("1.0", tk.END)
        self.txt_report.insert("1.0", formatted_text)
        self._apply_report_text_style(is_skip)

    def _apply_report_text_style(self, is_skip: bool) -> None:
        """
        Summary:
            報告用テキストエリアの活性状態およびカラーモードに応じた配色を適用します。
        Description:
            スキップ状態および現在カラーモードに応じて txt_report の state、background、foreground を一括設定します。
        Args:
            is_skip: bool - スキップ有効状態（True: 非活性、False: 活性）。
        Returns:
            None - 戻り値なし。
        """
        state_val: str = "disabled" if is_skip else "normal"
        text_bg, text_fg = fws_util_lib_style.get_text_colors(is_disabled=is_skip)
        self.txt_report.configure(state=state_val, background=text_bg, foreground=text_fg)

    def _on_report_toggle(self) -> None:
        """
        Summary:
            報告実施チェックボックストグル時の処理を行います。
        Description:
            設定されている on_report_toggle コールバックを呼び出し、親カードのチェック処理を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.on_report_toggle()
    #endregion


class FwsTimelineExtraUiReadonlyEntry(FwsTimelineExtraUiBase):
    """
    Summary:
        読み取り専用エントリー補足UIクラス。
    Description:
        任意のサブ見出しラベルと編集不可（選択・コピー可能）な1行エントリーを提供し、
        定型報告文の参照・コピーおよびメモ自動追記文言の生成を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に読み取り専用エントリーと任意のサブ見出しラベルを配置し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書（label, text）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(0, 2, 0, 4), **kwargs)

        self._label_text: str = ""
        """str - サブ見出しラベル文字列"""
        self._entry_text: str = ""
        """str - 読み取り専用エントリー表示文字列"""
        self.lbl_caption: ttk.Label
        """ttk.Label - サブ見出しラベル"""
        self.ent_readonly: ttk.Entry
        """ttk.Entry - 読み取り専用エントリー"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットを生成・配置します。
        Description:
            サブ見出しラベルおよび全幅の読み取り専用エントリーを生成して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_caption = ttk.Label(self, text="", anchor=tk.W)
        self.ent_readonly = ttk.Entry(self, width=1, state="readonly")
        self.ent_readonly.pack(fill=tk.X, expand=True, padx=(15,0) ,pady=1)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            保持データを辞書形式で取得します。
        Description:
            サブ見出し文字列およびエントリー表示文字列を辞書として返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 保持データ辞書（label, text）。
        """
        return {
            "label": self._label_text,
            "text": self._entry_text,
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データをウィジェットに反映します。
        Description:
            label および text を更新し、label が空でない場合のみサブ見出しラベルをエントリー直上に表示します。
            エントリーは一時的に normal にして文字列設定後 readonly へ戻します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書（label, text）。
        Returns:
            None - 戻り値なし。
        """
        self._label_text = str(data.get("label", ""))
        self._entry_text = str(data.get("text", ""))
        if self._label_text:
            self.lbl_caption.configure(text=self._label_text)
            self.lbl_caption.pack(before=self.ent_readonly, anchor=tk.W, fill=tk.X, pady=(0, 1))
        else:
            self.lbl_caption.pack_forget()

        self.ent_readonly.configure(state="normal")
        self.ent_readonly.delete(0, tk.END)
        self.ent_readonly.insert(0, self._entry_text)
        self.ent_readonly.configure(state="readonly")

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            現在時刻付きのベース文言文字列を生成して返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        return f"[{now_time_str}] {base_text}"

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            補足UI配下ウィジェットの活性/非活性状態を一括設定します。
        Description:
            基底クラスの非活性切替を実行した上で、活性復帰時は ent_readonly を編集可能な normal ではなく
            読み取り専用の readonly 状態へ戻します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        super().set_disabled(is_disabled)
        if not is_disabled:
            self.ent_readonly.configure(state="readonly")
    #endregion


class FwsTimelineExtraUiTemplateText(FwsTimelineExtraUiBase):
    """
    Summary:
        初期テンプレート付き複数行テキスト補足UIクラス。
    Description:
        初期テンプレート文字列を表示・編集可能な複数行テキストエリアとリサイズグリップを提供し、
        append_mode に応じてベース文言追記または入力文面そのまま転記を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に複数行テキストエリアとリサイズグリップを配置し、
            追記モード（append_mode）と初期テキストデータを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書（text, append_mode）。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self._append_mode: str = str(initial_data.get("append_mode", "base"))
        """str - メモ追記モード（"base": 時刻付きbase_text、"raw": 入力テキストそのまま）"""
        self.txt_content: tk.Text
        """tk.Text - 複数行テキスト入力エリア"""
        self.grp_content: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - テキスト入力エリア用リサイズグリップ"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            入力ウィジェットを生成・配置します。
        Description:
            複数行Textウィジェットとその直下にリサイズグリップを生成して配置し、<FocusOut> イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_content = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self.txt_content.pack(fill=tk.X, expand=True, pady=1)
        self.txt_content.bind("<FocusOut>", self._notify_change)
        self.grp_content = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_content,
        )
        self.grp_content.pack(fill=tk.X, pady=(1, 0))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            テキストエリアの全文字列および現在の append_mode を辞書として返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（text, append_mode）。
        """
        return {
            "text": self.txt_content.get("1.0", "end-1c").rstrip("\r\n"),
            "append_mode": self._append_mode,
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを入力ウィジェットに反映します。
        Description:
            append_mode を更新し、text の値を抽出して Text ウィジェットへ設定します。
        Args:
            data: dict[str, Any] - 設定対象データ辞書（text, append_mode）。
        Returns:
            None - 戻り値なし。
        """
        self._append_mode = str(data.get("append_mode", "base"))
        self.txt_content.delete("1.0", tk.END)
        text_val: Any = data.get("text", "")
        if text_val:
            self.txt_content.insert("1.0", str(text_val))

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            append_mode が "raw" の場合は時刻行を付与せず入力テキストをそのまま返却し、
            それ以外（"base"）の場合は現在時刻付きのベース文言文字列を返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        if self._append_mode == "raw":
            return self.txt_content.get("1.0", "end-1c").rstrip("\r\n")
        return f"[{now_time_str}] {base_text}"
    #endregion


class FwsTimelineExtraUiOnsitePrep(FwsTimelineExtraUiBase):
    """
    Summary:
        現地対応「事前準備」補足入力UIクラス。
    Description:
        事前LED確認チェックボックスおよび「作業内容生成」ボタンを提供し、
        左ペイン機器情報から事前準備テキストを生成・表示します。
        事前LED確認が有効な場合は共通チェックシート参照パネルおよびLED確認テキスト領域を追加表示し、
        入力状態の保存・復元およびテーマ追従を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に操作行および生成後エリアを配置し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self._is_generated: bool = False
        """bool - 作業内容生成済みフラグ"""
        self._generated_need_led: bool = False
        """bool - 生成時点で確定した事前LED確認有効フラグ"""
        self.var_need_led: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 事前LED確認要否チェック状態変数"""
        self.chk_need_led: ttk.Checkbutton
        """ttk.Checkbutton - 事前LED確認が必要？チェックボタン"""
        self.btn_generate: ttk.Button
        """ttk.Button - 作業内容生成ボタン"""
        self.frm_generated: ttk.Frame
        """ttk.Frame - 生成後表示エリアコンテナフレーム"""
        self.txt_prep_text: tk.Text
        """tk.Text - 事前準備テキスト入力エリア"""
        self.grp_prep_text: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 事前準備テキスト用リサイズグリップ"""
        self.frm_led_area: ttk.Frame
        """ttk.Frame - 事前LED確認用エリアコンテナフレーム"""
        self.pnl_checksheet: FwsTimelineChecksheetDocsPanel
        """FwsTimelineChecksheetDocsPanel - 共通チェックシート参照パネル"""
        self.txt_led_text: tk.Text
        """tk.Text - 事前LED確認テキスト入力エリア"""
        self.grp_led_text: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 事前LED確認テキスト用リサイズグリップ"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットを生成・配置します。
        Description:
            生成前操作行（事前LED確認チェック、作業内容生成ボタン）および
            生成後表示エリア（初期非表示）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_controls: ttk.Frame = ttk.Frame(self)
        frm_controls.pack(fill=tk.X, pady=(0, 2))

        self.chk_need_led = ttk.Checkbutton(
            frm_controls,
            text="事前LED確認が必要？",
            variable=self.var_need_led,
            command=self._notify_change,
        )
        self.chk_need_led.pack(side=tk.LEFT)

        self.btn_generate = ttk.Button(
            frm_controls,
            text="作業内容生成",
            command=self._on_generate_click,
        )
        self.btn_generate.pack(side=tk.RIGHT)

        self.frm_generated = ttk.Frame(self)

        self.txt_prep_text = tk.Text(self.frm_generated, height=4, width=1, wrap=tk.NONE, undo=True)
        self.txt_prep_text.pack(fill=tk.X, expand=True, pady=1)
        self.txt_prep_text.bind("<FocusOut>", self._notify_change)
        self.grp_prep_text = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self.frm_generated,
            target_widget=self.txt_prep_text,
        )
        self.grp_prep_text.pack(fill=tk.X, pady=(1, 2))

        self.frm_led_area = ttk.Frame(self.frm_generated)
        self.pnl_checksheet = FwsTimelineChecksheetDocsPanel(
            self.frm_led_area,
            device_docs_provider=self.device_docs_provider,
            on_folder_click=self.on_folder_click,
            on_file_double_click=self.on_file_double_click,
        )
        self.pnl_checksheet.pack(fill=tk.X, pady=(0, 4))

        self.txt_led_text = tk.Text(self.frm_led_area, height=4, width=1, wrap=tk.NONE, undo=True)
        self.txt_led_text.pack(fill=tk.X, expand=True, pady=1)
        self.txt_led_text.bind("<FocusOut>", self._notify_change)
        self.grp_led_text = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self.frm_led_area,
            target_widget=self.txt_led_text,
        )
        self.grp_led_text.pack(fill=tk.X, pady=(1, 0))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            入力データを辞書形式で取得します。
        Description:
            チェック状態、生成済みフラグ、生成時LEDフラグ、および各テキストエリアの内容を取得して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "need_led": bool(self.var_need_led.get()),
            "is_generated": self._is_generated,
            "generated_need_led": self._generated_need_led,
            "prep_text": self.txt_prep_text.get("1.0", "end-1c").rstrip("\r\n"),
            "led_text": self.txt_led_text.get("1.0", "end-1c").rstrip("\r\n"),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データをUI入力欄および表示状態に反映します。
        Description:
            各フラグおよびテキスト内容を復元し、is_generated / generated_need_led に応じて
            生成後エリア・LED確認エリアの表示切替およびチェックシート参照パネルの再検索を行います。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.var_need_led.set(bool(data.get("need_led", False)))
        self._is_generated = bool(data.get("is_generated", False))
        self._generated_need_led = bool(data.get("generated_need_led", False))

        self.txt_prep_text.delete("1.0", tk.END)
        prep_text: Any = data.get("prep_text", "")
        if prep_text:
            self.txt_prep_text.insert("1.0", str(prep_text))

        self.txt_led_text.delete("1.0", tk.END)
        led_text: Any = data.get("led_text", "")
        if led_text:
            self.txt_led_text.insert("1.0", str(led_text))

        if self._is_generated:
            self.frm_generated.pack(fill=tk.X, pady=(2, 0))
            if self._generated_need_led:
                self.frm_led_area.pack(fill=tk.X, pady=(4, 0))
                self.pnl_checksheet.refresh_from_devices(self.device_provider())
            else:
                self.frm_led_area.pack_forget()
        else:
            self.frm_generated.pack_forget()
            self.frm_led_area.pack_forget()

        fws_util_lib_style.apply_widget_theme(self)

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            現在時刻付きのベース文言文字列を生成して返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        return f"[{now_time_str}] {base_text}"
    #endregion

    #region Private Methods
    def _on_generate_click(self) -> None:
        """
        Summary:
            作業内容生成ボタン押下時の生成・表示切替・保存処理を行います。
        Description:
            左ペイン機器情報からラック・ホスト名・シリアル一覧を整形して事前準備テキストへ上書き設定し、
            事前LED確認が有効な場合はチェックシート検索更新とLEDテキスト初期値設定を行います。
            テーマ適用後、即時DBオートセーブを発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        devices: list[dict[str, str]] = self.device_provider()
        racks: list[str] = [str(d.get("rack_name", "")).strip() for d in devices if str(d.get("rack_name", "")).strip()]
        hostnames: list[str] = [str(d.get("hostname", "")).strip() for d in devices if str(d.get("hostname", "")).strip()]
        serials: list[str] = [str(d.get("serial_number", "")).strip() for d in devices if str(d.get("serial_number", "")).strip()]

        prep_text: str = (
            "事前準備を実施します。\n"
            f"ラック：{' / '.join(racks)}\n"
            f"ホスト名：{' / '.join(hostnames)}\n"
            f"シリアル：{' / '.join(serials)}"
        )

        self._is_generated = True
        self._generated_need_led = bool(self.var_need_led.get())

        self.txt_prep_text.delete("1.0", tk.END)
        self.txt_prep_text.insert("1.0", prep_text)
        self.frm_generated.pack(fill=tk.X, pady=(2, 0))

        if self._generated_need_led:
            self.frm_led_area.pack(fill=tk.X, pady=(4, 0))
            self.pnl_checksheet.refresh_from_devices(devices)
            self.txt_led_text.delete("1.0", tk.END)
            self.txt_led_text.insert("1.0", prep_text)
        else:
            self.frm_led_area.pack_forget()
            self.txt_led_text.delete("1.0", tk.END)

        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()
    #endregion


class FwsTimelineExtraUiOnsiteWork(FwsTimelineExtraUiBase):
    """
    Summary:
        現地対応「作業開始」補足入力UIクラス。
    Description:
        作業指示入力、各種作業オプションチェックボックス、パーツ交換情報入力欄、
        および「作業内容生成」ボタンによる FwsTimelineOnsiteWorkBlock 群の追加・削除・永続化を提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        initial_data: dict[str, Any],
        on_change: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            インデント付きフレーム内に生成フォームおよび生成ブロック一覧コンテナを構築し、初期データを反映します。
        Args:
            master: tk.Widget - 親ウィジェット。
            initial_data: dict[str, Any] - 初期入力データ辞書。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            **kwargs: Any - 基底クラスへ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, initial_data=initial_data, on_change=on_change, padding=(15, 2, 0, 4), **kwargs)

        self.blocks: list[FwsTimelineOnsiteWorkBlock] = []
        """list[FwsTimelineOnsiteWorkBlock] - 生成済み作業ブロック保持リスト"""
        self.txt_instruction: tk.Text
        """tk.Text - 作業指示入力テキストエリア"""
        self.grp_instruction: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 作業指示入力用リサイズグリップ"""
        self.var_need_fuse: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - ヒューズ抜去要否チェック状態変数"""
        self.chk_fuse: ttk.Checkbutton
        """ttk.Checkbutton - ヒューズの抜去が必要？チェックボタン"""
        self.var_need_power_cable: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 電源ケーブル抜去要否チェック状態変数"""
        self.chk_power_cable: ttk.Checkbutton
        """ttk.Checkbutton - 電源ケーブルの抜去が必要？チェックボタン"""
        self.var_need_comm_cable: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 通信ケーブル抜去要否チェック状態変数"""
        self.chk_comm_cable: ttk.Checkbutton
        """ttk.Checkbutton - 通信ケーブルの抜去が必要?チェックボタン"""
        self.var_need_led: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - LED状態確認要否チェック状態変数"""
        self.chk_led: ttk.Checkbutton
        """ttk.Checkbutton - LED状態の確認が必要?チェックボタン"""
        self.var_need_part_swap: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - パーツ交換要否チェック状態変数"""
        self.chk_part_swap: ttk.Checkbutton
        """ttk.Checkbutton - パーツ交換が必要?チェックボタン"""
        self.frm_part_swap_inputs: ttk.Frame
        """ttk.Frame - パーツ交換入力エリアフレーム"""
        self.cmb_before_model: ttk.Combobox
        """ttk.Combobox - 交換前型番コンボボックス"""
        self.ent_before_serial: ttk.Entry
        """ttk.Entry - 交換前シリアル入力欄"""
        self.cmb_after_model: ttk.Combobox
        """ttk.Combobox - 交換後型番コンボボックス"""
        self.ent_after_serial: ttk.Entry
        """ttk.Entry - 交換後シリアル入力欄"""
        self.frm_generate_bar: ttk.Frame
        """ttk.Frame - 作業内容生成ボタン配置バーフレーム"""
        self.btn_generate: ttk.Button
        """ttk.Button - 作業内容生成ボタン"""
        self.frm_blocks: ttk.Frame
        """ttk.Frame - 生成ブロック一覧配置コンテナフレーム"""

        self._create_widgets()
        if initial_data:
            self.set_data(initial_data)

    def _create_widgets(self) -> None:
        """
        Summary:
            生成フォームおよびブロック一覧コンテナを生成・配置します。
        Description:
            作業指示入力欄、5種類のオプションチェックボタン、パーツ交換入力欄（初期非表示）、
            作業内容生成ボタン、およびブロック配置フレームを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_instruction: ttk.Label = ttk.Label(self, text="作業指示入力:")
        lbl_instruction.pack(anchor=tk.W, pady=(0, 1))

        self.txt_instruction = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self.txt_instruction.pack(fill=tk.X, expand=True, pady=1)
        self.txt_instruction.bind("<FocusOut>", self._notify_change)
        self.grp_instruction = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_instruction,
        )
        self.grp_instruction.pack(fill=tk.X, pady=(1, 4))

        self.chk_fuse = ttk.Checkbutton(
            self,
            text="ヒューズの抜去が必要？",
            variable=self.var_need_fuse,
            command=self._notify_change,
        )
        self.chk_fuse.pack(anchor=tk.W, pady=1)

        self.chk_power_cable = ttk.Checkbutton(
            self,
            text="電源ケーブルの抜去が必要？",
            variable=self.var_need_power_cable,
            command=self._notify_change,
        )
        self.chk_power_cable.pack(anchor=tk.W, pady=1)

        self.chk_comm_cable = ttk.Checkbutton(
            self,
            text="通信ケーブルの抜去が必要?",
            variable=self.var_need_comm_cable,
            command=self._notify_change,
        )
        self.chk_comm_cable.pack(anchor=tk.W, pady=1)

        self.chk_led = ttk.Checkbutton(
            self,
            text="LED状態の確認が必要?",
            variable=self.var_need_led,
            command=self._notify_change,
        )
        self.chk_led.pack(anchor=tk.W, pady=1)

        self.chk_part_swap = ttk.Checkbutton(
            self,
            text="パーツ交換が必要?",
            variable=self.var_need_part_swap,
            command=self._on_part_swap_toggle,
        )
        self.chk_part_swap.pack(anchor=tk.W, pady=1)

        self.frm_part_swap_inputs = ttk.Frame(self, padding=(12, 2, 0, 2))
        self.frm_part_swap_inputs.columnconfigure(1, weight=1)

        lbl_before_model: ttk.Label = ttk.Label(self.frm_part_swap_inputs, text="交換前 型番:")
        lbl_before_model.grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.cmb_before_model = ttk.Combobox(
            self.frm_part_swap_inputs,
            width=1,
            postcommand=self._on_before_model_postcommand,
        )
        self.cmb_before_model.grid(row=0, column=1, sticky=tk.EW, pady=1)
        self.cmb_before_model.bind("<<ComboboxSelected>>", self._on_before_model_selected)
        self.cmb_before_model.bind("<FocusOut>", self._notify_change)

        lbl_before_serial: ttk.Label = ttk.Label(self.frm_part_swap_inputs, text="シリアル:")
        lbl_before_serial.grid(row=1, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_before_serial = ttk.Entry(self.frm_part_swap_inputs, width=1)
        self.ent_before_serial.grid(row=1, column=1, sticky=tk.EW, pady=1)
        self.ent_before_serial.bind("<FocusOut>", self._notify_change)

        lbl_after_model: ttk.Label = ttk.Label(self.frm_part_swap_inputs, text="交換後 型番:")
        lbl_after_model.grid(row=2, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.cmb_after_model = ttk.Combobox(
            self.frm_part_swap_inputs,
            width=1,
            postcommand=self._on_after_model_postcommand,
        )
        self.cmb_after_model.grid(row=2, column=1, sticky=tk.EW, pady=1)
        self.cmb_after_model.bind("<<ComboboxSelected>>", self._on_after_model_selected)
        self.cmb_after_model.bind("<FocusOut>", self._notify_change)

        lbl_after_serial: ttk.Label = ttk.Label(self.frm_part_swap_inputs, text="シリアル:")
        lbl_after_serial.grid(row=3, column=0, sticky=tk.W, padx=(0, 4), pady=1)
        self.ent_after_serial = ttk.Entry(self.frm_part_swap_inputs, width=1)
        self.ent_after_serial.grid(row=3, column=1, sticky=tk.EW, pady=1)
        self.ent_after_serial.bind("<FocusOut>", self._notify_change)

        self.frm_generate_bar = ttk.Frame(self)
        self.frm_generate_bar.pack(fill=tk.X, pady=(2, 4))
        self.btn_generate = ttk.Button(
            self.frm_generate_bar,
            text="作業内容生成",
            command=self._on_generate_click,
        )
        self.btn_generate.pack(side=tk.RIGHT)

        self.frm_blocks = ttk.Frame(self)
        self.frm_blocks.pack(fill=tk.X, pady=(2, 0))
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            フォーム入力値一式および生成済み作業ブロック群を辞書形式で取得します。
        Description:
            作業指示入力、各種チェック状態、パーツ交換入力欄、および各ブロックの get_data 結果を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書。
        """
        return {
            "instruction": self.txt_instruction.get("1.0", "end-1c").rstrip("\r\n"),
            "need_fuse": bool(self.var_need_fuse.get()),
            "need_power_cable": bool(self.var_need_power_cable.get()),
            "need_comm_cable": bool(self.var_need_comm_cable.get()),
            "need_led": bool(self.var_need_led.get()),
            "need_part_swap": bool(self.var_need_part_swap.get()),
            "before_model": self.cmb_before_model.get().strip(),
            "before_serial": self.ent_before_serial.get().strip(),
            "after_model": self.cmb_after_model.get().strip(),
            "after_serial": self.ent_after_serial.get().strip(),
            "blocks": [block.get_data() for block in self.blocks],
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            辞書データを生成フォームおよび生成済みブロック一覧へ反映します。
        Description:
            フォーム入力値およびパーツ交換入力エリアの表示状態を復元し、
            保存されていた blocks リストから FwsTimelineOnsiteWorkBlock を再構築します。
            復元時はメモ追記イベントを発火させません。
        Args:
            data: dict[str, Any] - 設定対象データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.txt_instruction.delete("1.0", tk.END)
        instruction: Any = data.get("instruction", "")
        if instruction:
            self.txt_instruction.insert("1.0", str(instruction))

        self.var_need_fuse.set(bool(data.get("need_fuse", False)))
        self.var_need_power_cable.set(bool(data.get("need_power_cable", False)))
        self.var_need_comm_cable.set(bool(data.get("need_comm_cable", False)))
        self.var_need_led.set(bool(data.get("need_led", False)))
        self.var_need_part_swap.set(bool(data.get("need_part_swap", False)))

        self.cmb_before_model.set(str(data.get("before_model", "")))
        self.ent_before_serial.delete(0, tk.END)
        self.ent_before_serial.insert(0, str(data.get("before_serial", "")))
        self.cmb_after_model.set(str(data.get("after_model", "")))
        self.ent_after_serial.delete(0, tk.END)
        self.ent_after_serial.insert(0, str(data.get("after_serial", "")))

        self._sync_part_swap_visibility()

        for block in list(self.blocks):
            block.destroy()
        self.blocks.clear()

        for block_data in data.get("blocks", []):
            self._append_block(block_data)

        if not self.blocks:
            self.frm_blocks.configure(height=1)

        fws_util_lib_style.apply_widget_theme(self)

    def format_memo_text(self, base_text: str, now_time_str: str) -> str:
        """
        Summary:
            メモ自動追記用の整形文字列を生成します。
        Description:
            現在時刻付きのベース文言文字列を生成して返却します。
        Args:
            base_text: str - ベースとなるappend_text。
            now_time_str: str - 現在時刻文字列（例: "14:30"）。
        Returns:
            str - メモ追記用整形文字列。
        """
        return f"[{now_time_str}] {base_text}"
    #endregion

    #region Private Methods
    def _on_part_swap_toggle(self) -> None:
        """
        Summary:
            パーツ交換チェックボックストグル時の表示切替および保存処理を行います。
        Description:
            パーツ交換入力エリアの表示/非表示を切り替え、テーマ再適用および変更通知を発火します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sync_part_swap_visibility()
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _sync_part_swap_visibility(self) -> None:
        """
        Summary:
            パーツ交換要否チェック状態に応じてパーツ交換入力エリアの表示状態を同期します。
        Description:
            var_need_part_swap が True の場合は作業内容生成バー直前に配置し、False の場合は非表示にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.var_need_part_swap.get():
            self.frm_part_swap_inputs.pack(before=self.frm_generate_bar, fill=tk.X, pady=(2, 2))
        else:
            self.frm_part_swap_inputs.pack_forget()

    def _collect_unique_values(self, sources: list[tuple[list[dict[str, str]], str]]) -> list[str]:
        """
        Summary:
            複数ソースの辞書リストから指定キーの非空文字列を出現順で重複除去して収集します。
        Description:
            (レコードリスト, 抽出キー) のペア群を順に走査し、空文字を除外した一意の候補リストを返却します。
        Args:
            sources: list[tuple[list[dict[str, str]], str]] - レコードリストとキー名のペア一覧。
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

    def _find_serial_by_model(self, model_name: str, sources: list[tuple[list[dict[str, str]], str]]) -> str:
        """
        Summary:
            複数ソースから型番・パーツ名に一致するレコードのシリアル番号を検索します。
        Description:
            指定された model_name と一致し、かつ非空の serial_number を持つ最初のレコードからシリアル文字列を返却します。
        Args:
            model_name: str - 検索対象の型番またはパーツ名。
            sources: list[tuple[list[dict[str, str]], str]] - レコードリストと照合キー名のペア一覧。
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

    def _on_before_model_postcommand(self) -> None:
        """
        Summary:
            交換前型番コンボボックス展開時に候補一覧を更新します。
        Description:
            機器情報（model_name）および交換予定パーツ（part_name）から一意候補リストを構築して設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: list[str] = self._collect_unique_values(
            [
                (self.device_provider(), "model_name"),
                (self.planned_part_provider(), "part_name"),
            ]
        )
        self.cmb_before_model.configure(values=candidates)

    def _on_before_model_selected(self, event: Any = None) -> None:
        """
        Summary:
            交換前型番選択時のシリアル番号自動補完および保存処理を行います。
        Description:
            選択された型番に対応する機器情報または交換予定パーツの serial_number を検索して
            ent_before_serial へ補完し、変更通知を発火します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        selected_model: str = self.cmb_before_model.get().strip()
        serial_val: str = self._find_serial_by_model(
            selected_model,
            [
                (self.device_provider(), "model_name"),
                (self.planned_part_provider(), "part_name"),
            ],
        )
        if serial_val:
            self.ent_before_serial.delete(0, tk.END)
            self.ent_before_serial.insert(0, serial_val)
        self._notify_change()

    def _on_after_model_postcommand(self) -> None:
        """
        Summary:
            交換後型番コンボボックス展開時に候補一覧を更新します。
        Description:
            オンサイト報告予備品（model_name）、交換予定パーツ（part_name）、および
            機器情報（model_name）から一意候補リストを構築して設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: list[str] = self._collect_unique_values(
            [
                (self.onsite_spare_provider(), "model_name"),
                (self.planned_part_provider(), "part_name"),
                (self.device_provider(), "model_name"),
            ]
        )
        self.cmb_after_model.configure(values=candidates)

    def _on_after_model_selected(self, event: Any = None) -> None:
        """
        Summary:
            交換後型番選択時のシリアル番号自動補完および保存処理を行います。
        Description:
            選択された型番に対応するオンサイト報告予備品、交換予定パーツ、または機器情報の
            serial_number を検索して ent_after_serial へ補完し、変更通知を発火します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        selected_model: str = self.cmb_after_model.get().strip()
        serial_val: str = self._find_serial_by_model(
            selected_model,
            [
                (self.onsite_spare_provider(), "model_name"),
                (self.planned_part_provider(), "part_name"),
                (self.device_provider(), "model_name"),
            ],
        )
        if serial_val:
            self.ent_after_serial.delete(0, tk.END)
            self.ent_after_serial.insert(0, serial_val)
        self._notify_change()

    def _on_generate_click(self) -> None:
        """
        Summary:
            作業内容生成ボタン押下時に新規作業ブロックを生成・追加します。
        Description:
            現在のフォーム入力値スナップショットからブロック用データ辞書を構築し、
            FwsTimelineOnsiteWorkBlock を末尾追加してテーマ適用および即時DBオートセーブを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        instruction: str = self.txt_instruction.get("1.0", "end-1c").rstrip("\r\n")
        need_fuse: bool = bool(self.var_need_fuse.get())
        need_power_cable: bool = bool(self.var_need_power_cable.get())
        need_comm_cable: bool = bool(self.var_need_comm_cable.get())
        need_led: bool = bool(self.var_need_led.get())
        need_part_swap: bool = bool(self.var_need_part_swap.get())
        before_model: str = self.cmb_before_model.get().strip()
        before_serial: str = self.ent_before_serial.get().strip()
        after_model: str = self.cmb_after_model.get().strip()
        after_serial: str = self.ent_after_serial.get().strip()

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

        self._append_block(block_data)
        fws_util_lib_style.apply_widget_theme(self)
        self._notify_change()

    def _append_block(self, block_data: dict[str, Any]) -> FwsTimelineOnsiteWorkBlock:
        """
        Summary:
            ブロックデータ辞書から FwsTimelineOnsiteWorkBlock を生成して末尾へ追加します。
        Description:
            連番を付与して作業ブロックインスタンスを生成し、frm_blocks へ pack 配置して blocks リストへ登録します。
        Args:
            block_data: dict[str, Any] - 作業ブロックの初期データ辞書。
        Returns:
            FwsTimelineOnsiteWorkBlock - 生成された作業ブロックインスタンス。
        """
        block_index: int = len(self.blocks) + 1
        block: FwsTimelineOnsiteWorkBlock = FwsTimelineOnsiteWorkBlock(
            self.frm_blocks,
            block_index=block_index,
            block_data=block_data,
            device_provider=self.device_provider,
            device_docs_provider=self.device_docs_provider,
            on_folder_click=self.on_folder_click,
            on_file_double_click=self.on_file_double_click,
            on_change=self.on_change,
            on_memo_append=self.on_memo_append,
            on_delete=self._on_block_delete,
        )
        block.pack(fill=tk.X, pady=(0, 4))
        self.on_bind_select(block)
        self.blocks.append(block)
        return block

    def _on_block_delete(self, block: FwsTimelineOnsiteWorkBlock) -> None:
        """
        Summary:
            作業ブロック削除時のリスト更新・連番振り直し・保存処理を行います。
        Description:
            対象ブロックを管理リストから除外して破棄し、残存ブロックの表示番号を振り直します。
            0件になった場合はコンテナ高さを縮小し、即時DBオートセーブを発火します。
        Args:
            block: FwsTimelineOnsiteWorkBlock - 削除対象の作業ブロックインスタンス。
        Returns:
            None - 戻り値なし。
        """
        if block in self.blocks:
            self.blocks.remove(block)
        block.destroy()
        for idx, current_block in enumerate(self.blocks, start=1):
            current_block.set_block_index(idx)
        if not self.blocks:
            self.frm_blocks.configure(height=1)
        self._notify_change()
    #endregion


class FwsTimelineOnsiteWorkBlock(ttk.Frame):
    """
    Summary:
        現地対応「作業開始」生成済み作業ブロック明細クラス。
    Description:
        ttk.Frame を継承し、生成スナップショットに基づく作業開始テキスト、抜去工程エントリー群、
        LED確認用チェックシート参照パネル・テキスト、作業終了テキスト、および各種連絡チェックボックスと
        個別削除機能を提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_index: int,
        block_data: dict[str, Any],
        device_provider: Callable[[], list[dict[str, str]]],
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        on_change: Callable[[], None],
        on_memo_append: Callable[[str], None],
        on_delete: Callable[[FwsTimelineOnsiteWorkBlock], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付き ttk.Frame を初期化し、生成スナップショットに応じた各ウィジェットを構築・配置します。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_index: int - 作業ブロック番号（1始まり）。
            block_data: dict[str, Any] - ブロック初期データ辞書。
            device_provider: Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            on_change: Callable[[], None] - 入力変更通知コールバック。
            on_memo_append: Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック関数。
            on_delete: Callable[[FwsTimelineOnsiteWorkBlock], None] - ブロック削除要求コールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, style="Border.TFrame", padding=6, **kwargs)

        self._need_fuse: bool = bool(block_data.get("need_fuse", False))
        """bool - ヒューズ抜去項目表示フラグ"""
        self._need_power_cable: bool = bool(block_data.get("need_power_cable", False))
        """bool - 電源ケーブル抜去項目表示フラグ"""
        self._need_comm_cable: bool = bool(block_data.get("need_comm_cable", False))
        """bool - 通信ケーブル抜去項目表示フラグ"""
        self._need_led: bool = bool(block_data.get("need_led", False))
        """bool - LED状態確認項目表示フラグ"""
        self._device_provider: Callable[[], list[dict[str, str]]] = device_provider
        """Callable[[], list[dict[str, str]]] - 機器情報プロバイダ関数"""
        self._device_docs_provider: Callable[[str], dict[str, Any]] = device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
        self._on_change: Callable[[], None] = on_change
        """Callable[[], None] - 入力変更通知コールバック"""
        self._on_memo_append: Callable[[str], None] = on_memo_append
        """Callable[[str], None] - 親カードメモ追記＋DBオートセーブコールバック"""
        self._on_delete: Callable[[FwsTimelineOnsiteWorkBlock], None] = on_delete
        """Callable[[FwsTimelineOnsiteWorkBlock], None] - ブロック削除要求コールバック"""

        self.lbl_block_title: ttk.Label
        """ttk.Label - ブロック見出しラベル"""
        self.btn_delete: ttk.Button
        """ttk.Button - ブロック削除ボタン"""
        self.txt_start: tk.Text
        """tk.Text - 作業開始テキスト入力エリア"""
        self.grp_start: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 作業開始テキスト用リサイズグリップ"""
        self.var_start_report: tk.BooleanVar = tk.BooleanVar(value=bool(block_data.get("start_reported", False)))
        """tk.BooleanVar - 作業開始連絡チェック状態変数"""
        self.chk_start_report: ttk.Checkbutton
        """ttk.Checkbutton - 作業開始連絡を実施した。チェックボタン"""
        self.ent_fuse: ttk.Entry | None = None
        """ttk.Entry | None - ヒューズ抜去開始入力欄"""
        self.ent_power_cable: ttk.Entry | None = None
        """ttk.Entry | None - 電源ケーブル抜去開始入力欄"""
        self.ent_comm_cable: ttk.Entry | None = None
        """ttk.Entry | None - 通信ケーブル抜去開始入力欄"""
        self.pnl_checksheet: FwsTimelineChecksheetDocsPanel | None = None
        """FwsTimelineChecksheetDocsPanel | None - 共通チェックシート参照パネル"""
        self.txt_led: tk.Text | None = None
        """tk.Text | None - LED確認テキスト入力エリア"""
        self.grp_led: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip | None = None
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip | None - LED確認テキスト用リサイズグリップ"""
        self.txt_end: tk.Text
        """tk.Text - 作業終了テキスト入力エリア"""
        self.grp_end: fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip
        """fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip - 作業終了テキスト用リサイズグリップ"""
        self.var_end_report: tk.BooleanVar = tk.BooleanVar(value=bool(block_data.get("end_reported", False)))
        """tk.BooleanVar - 作業完了連絡チェック状態変数"""
        self.chk_end_report: ttk.Checkbutton
        """ttk.Checkbutton - 作業完了連絡を実施した。チェックボタン"""

        self._create_widgets(block_index, block_data)

    def _create_widgets(self, block_index: int, block_data: dict[str, Any]) -> None:
        """
        Summary:
            作業ブロック内のウィジェットを生成・配置します。
        Description:
            見出し・削除ボタン、開始テキスト＋連絡チェック、有効オプションに応じた抜去開始欄・
            チェックシートパネル＋LEDテキスト、および終了テキスト＋完了連絡チェックを順に配置します。
        Args:
            block_index: int - 作業ブロック番号（1始まり）。
            block_data: dict[str, Any] - ブロック初期データ辞書。
        Returns:
            None - 戻り値なし。
        """
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.pack(fill=tk.X, pady=(0, 4))

        self.lbl_block_title = ttk.Label(frm_header, text=f"作業ブロック #{block_index}")
        self.lbl_block_title.pack(side=tk.LEFT)

        self.btn_delete = ttk.Button(
            frm_header,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )
        self.btn_delete.pack(side=tk.RIGHT)

        self.txt_start = tk.Text(self, height=3, width=1, wrap=tk.NONE, undo=True)
        self.txt_start.pack(fill=tk.X, expand=True, pady=1)
        start_text: Any = block_data.get("start_text", "")
        if start_text:
            self.txt_start.insert("1.0", str(start_text))
        self.txt_start.bind("<FocusOut>", self._notify_change)
        self.grp_start = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_start,
        )
        self.grp_start.pack(fill=tk.X, pady=(1, 2))

        self.chk_start_report = ttk.Checkbutton(
            self,
            text="作業開始連絡を実施した。",
            variable=self.var_start_report,
            command=self._on_start_report_toggle,
        )
        self.chk_start_report.pack(anchor=tk.W, pady=(0, 4))

        if self._need_fuse:
            self.ent_fuse = ttk.Entry(self, width=1)
            self.ent_fuse.insert(0, str(block_data.get("fuse_text", "")))
            self.ent_fuse.pack(fill=tk.X, expand=True, pady=2)
            self.ent_fuse.bind("<FocusOut>", self._notify_change)

        if self._need_power_cable:
            self.ent_power_cable = ttk.Entry(self, width=1)
            self.ent_power_cable.insert(0, str(block_data.get("power_cable_text", "")))
            self.ent_power_cable.pack(fill=tk.X, expand=True, pady=2)
            self.ent_power_cable.bind("<FocusOut>", self._notify_change)

        if self._need_comm_cable:
            self.ent_comm_cable = ttk.Entry(self, width=1)
            self.ent_comm_cable.insert(0, str(block_data.get("comm_cable_text", "")))
            self.ent_comm_cable.pack(fill=tk.X, expand=True, pady=2)
            self.ent_comm_cable.bind("<FocusOut>", self._notify_change)

        if self._need_led:
            self.pnl_checksheet = FwsTimelineChecksheetDocsPanel(
                self,
                device_docs_provider=self._device_docs_provider,
                on_folder_click=self._on_folder_click,
                on_file_double_click=self._on_file_double_click,
            )
            self.pnl_checksheet.pack(fill=tk.X, pady=(4, 4))
            self.pnl_checksheet.refresh_from_devices(self._device_provider())

            self.txt_led = tk.Text(self, height=4, width=1, wrap=tk.NONE, undo=True)
            self.txt_led.pack(fill=tk.X, expand=True, pady=1)
            led_text: Any = block_data.get("led_text", "")
            if led_text:
                self.txt_led.insert("1.0", str(led_text))
            self.txt_led.bind("<FocusOut>", self._notify_change)
            self.grp_led = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
                self,
                target_widget=self.txt_led,
            )
            self.grp_led.pack(fill=tk.X, pady=(1, 4))

        self.txt_end = tk.Text(self, height=4, width=1, wrap=tk.NONE, undo=True)
        self.txt_end.pack(fill=tk.X, expand=True, pady=1)
        end_text: Any = block_data.get("end_text", "")
        if end_text:
            self.txt_end.insert("1.0", str(end_text))
        self.txt_end.bind("<FocusOut>", self._notify_change)
        self.grp_end = fws_view_component_lib_resize_grip.FwsViewComponentLibResizeGrip(
            self,
            target_widget=self.txt_end,
        )
        self.grp_end.pack(fill=tk.X, pady=(1, 2))

        self.chk_end_report = ttk.Checkbutton(
            self,
            text="作業完了連絡を実施した。",
            variable=self.var_end_report,
            command=self._on_end_report_toggle,
        )
        self.chk_end_report.pack(anchor=tk.W)
    #endregion

    #region Public Methods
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
            表示フラグ、開始・終了テキスト、各連絡チェック状態、抜去開始欄、およびLED確認テキストを返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - ブロックデータ辞書。
        """
        return {
            "need_fuse": self._need_fuse,
            "need_power_cable": self._need_power_cable,
            "need_comm_cable": self._need_comm_cable,
            "need_led": self._need_led,
            "start_text": self.txt_start.get("1.0", "end-1c").rstrip("\r\n"),
            "start_reported": bool(self.var_start_report.get()),
            "fuse_text": self.ent_fuse.get().strip() if self.ent_fuse is not None else "",
            "power_cable_text": self.ent_power_cable.get().strip() if self.ent_power_cable is not None else "",
            "comm_cable_text": self.ent_comm_cable.get().strip() if self.ent_comm_cable is not None else "",
            "led_text": self.txt_led.get("1.0", "end-1c").rstrip("\r\n") if self.txt_led is not None else "",
            "end_text": self.txt_end.get("1.0", "end-1c").rstrip("\r\n"),
            "end_reported": bool(self.var_end_report.get()),
        }
    #endregion

    #region Private Methods
    def _notify_change(self, event: Any = None) -> None:
        """
        Summary:
            入力値変更を親コンポーネントへ通知します。
        Description:
            設定されている _on_change コールバックを呼び出します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._on_change()

    def _on_start_report_toggle(self) -> None:
        """
        Summary:
            作業開始連絡チェックボックストグル時の処理を行います。
        Description:
            True に切り替わった場合のみ親カードメモ欄へ工程開始連絡を追記し、状態変更を保存通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.var_start_report.get():
            self._on_memo_append(f"[{datetime.now().strftime('%H:%M')}] 工程開始連絡")
        self._on_change()

    def _on_end_report_toggle(self) -> None:
        """
        Summary:
            作業完了連絡チェックボックストグル時の処理を行います。
        Description:
            True に切り替わった場合のみ親カードメモ欄へ工程完了連絡を追記し、状態変更を保存通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.var_end_report.get():
            self._on_memo_append(f"[{datetime.now().strftime('%H:%M')}] 工程完了連絡")
        self._on_change()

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


class FwsTimelineChecksheetDocsPanel(ttk.Frame):
    """
    Summary:
        共通チェックシート参照パネルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、左ペイン機器情報の機種名群から合算検索したチェックシートフォルダリンク
        （FwsViewComponentLibHyperlink）およびチェックシートファイル一覧（2列Treeview＋縦横スクロールバー）を
        表示・操作する再利用可能な枠付きパネルを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付き ttk.Frame を初期化し、プロバイダ・コールバックを保持した上で
            チェックシートリンクおよびファイル一覧 Treeview を構築します。
        Args:
            master: tk.Widget - 親ウィジェット。
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, padding=4, style="Border.TFrame", **kwargs)
        self._device_docs_provider: Callable[[str], dict[str, Any]] = device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None] = on_file_double_click
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
        self._checksheet_dirs: list[str] = []
        """list[str] - 検索ヒットしたチェックシートフォルダパスリスト"""
        self._file_path_by_iid: dict[str, str] = {}
        """dict[str, str] - Treeview行IDと実ファイルパスの対応辞書"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self.lbl_checksheet_title: ttk.Label
        """ttk.Label - チェックシート項目ラベル"""
        self.txt_checksheet: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - チェックシートフォルダハイパーリンク"""
        self.lbl_files_title: ttk.Label
        """ttk.Label - チェックシートファイル項目ラベル"""
        self.trv_checksheet_files: ttk.Treeview
        """ttk.Treeview - チェックシートファイル一覧ツリービュー"""

        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            チェックシート参照パネル内のウィジェットを生成・配置します。
        Description:
            チェックシートリンクおよび縦横スクロールバー付き2列Treeviewを配置し、
            テーマ適用とダブルクリックイベントのバインドを行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(1, weight=1)

        self.lbl_checksheet_title = ttk.Label(self, text="チェックシート:")
        self.lbl_checksheet_title.grid(row=0, column=0, sticky="nw", padx=(0, 6), pady=(0, 4))
        self.txt_checksheet = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self,
            width=1,
        )
        self.txt_checksheet.set_callbacks(self._on_checksheet_link_click)
        self.txt_checksheet.grid(row=0, column=1, sticky="ew", pady=(0, 4))

        self.lbl_files_title = ttk.Label(self, text="チェックシートファイル:")
        self.lbl_files_title.grid(row=1, column=0, sticky="nw", padx=(0, 6), pady=0)

        frm_files: ttk.Frame = ttk.Frame(self)
        frm_files.grid(row=1, column=1, sticky="ew")
        frm_files.columnconfigure(0, weight=1)
        frm_files.rowconfigure(0, weight=1)

        self.trv_checksheet_files, scb_v, scb_h = fws_util_lib_tkinter.create_scrollable_treeview(frm_files)
        self.trv_checksheet_files.configure(
            columns=("file_name", "folder_name"),
            show="headings",
            height=4,
            selectmode="browse",
        )
        self.trv_checksheet_files.heading("file_name", text="ファイル名", anchor=tk.W)
        self.trv_checksheet_files.heading("folder_name", text="親フォルダ", anchor=tk.W)
        self.trv_checksheet_files.column("file_name", width=200, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.column("folder_name", width=160, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.grid(row=0, column=0, sticky="nsew")
        scb_v.grid(row=0, column=1, sticky="ns")
        scb_h.grid(row=1, column=0, sticky="ew")

        fws_util_lib_style.apply_widget_theme(self)
        self.trv_checksheet_files.bind("<Double-1>", self._on_file_tree_double_click)
    #endregion

    #region Public Methods
    def refresh_from_devices(self, devices: list[dict[str, str]]) -> None:
        """
        Summary:
            機器一覧の機種名群からチェックシートリンクとファイル一覧を合算更新します。
        Description:
            全機器レコードから空文字を除外し出現順を保ったまま重複除去した model_name ごとに
            device_docs_provider を呼び出し、checksheet_dirs および checksheet_files（file_path 重複除去）を
            合算してハイパーリンクと Treeview へ反映します。
        Args:
            devices: list[dict[str, str]] - 機器情報レコード辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        model_names: list[str] = []
        seen_models: set[str] = set()
        for device in devices:
            model_name: str = str(device.get("model_name", "")).strip()
            if model_name and model_name not in seen_models:
                seen_models.add(model_name)
                model_names.append(model_name)

        merged_dirs: list[str] = []
        seen_dirs: set[str] = set()
        merged_files: list[dict[str, str]] = []
        seen_files: set[str] = set()

        for model_name in model_names:
            docs: dict[str, Any] = self._device_docs_provider(model_name)
            for dir_path in docs.get("checksheet_dirs", []):
                dir_str: str = str(dir_path)
                if dir_str and dir_str not in seen_dirs:
                    seen_dirs.add(dir_str)
                    merged_dirs.append(dir_str)
            for file_item in docs.get("checksheet_files", []):
                file_path: str = str(file_item.get("file_path", ""))
                if file_path and file_path not in seen_files:
                    seen_files.add(file_path)
                    merged_files.append(file_item)

        self._checksheet_dirs = merged_dirs
        self._apply_folder_link(self._checksheet_dirs)
        self._populate_checksheet_files(merged_files)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            パネルの活性/非活性状態を切り替えます。
        Description:
            内部非活性フラグを更新し、ラベル表示の state を切り替えます。
            非活性時はリンククリックおよびファイル一覧ダブルクリック時の起動処理を抑止し、
            FwsViewComponentLibHyperlink 内部テキストの常時 disabled 状態は変更しません。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_disabled = is_disabled
        label_state: str = "disabled" if is_disabled else "normal"
        self.lbl_checksheet_title.configure(state=label_state)
        self.lbl_files_title.configure(state=label_state)
    #endregion

    #region Private Methods
    def _on_checksheet_link_click(self, _target: str) -> None:
        """
        Summary:
            チェックシートリンククリック時の通知処理を行います。
        Description:
            非活性状態でない場合、保持中の全チェックシートフォルダ候補パスおよび
            選択ダイアログ用タイトル・メッセージを上位コールバックへ通知します。
        Args:
            _target: str - リンクに設定された先頭パス文字列。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled:
            return
        self._on_folder_click(
            list(self._checksheet_dirs),
            "チェックシートフォルダの選択",
            "該当するチェックシートフォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _on_file_tree_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            チェックシートファイル一覧のダブルクリック時に対象ファイルパスを通知します。
        Description:
            非活性状態、ヘッダ行および余白領域を除外した上で、
            該当行の実ファイルパスを上位コールバックへ通知します。
        Args:
            event: tk.Event - ダブルクリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled:
            return
        region: str = self.trv_checksheet_files.identify_region(event.x, event.y)
        if region in ("heading", "separator", "nothing"):
            return
        clicked_iid: str = self.trv_checksheet_files.identify_row(event.y)
        if not clicked_iid:
            return
        file_path: str = self._file_path_by_iid.get(clicked_iid, "")
        if file_path:
            self._on_file_double_click(file_path)

    def _apply_folder_link(self, paths: list[str]) -> None:
        """
        Summary:
            候補フォルダパス数に応じてチェックシートハイパーリンク表示を更新します。
        Description:
            0件時は空表示・クリック無効、1件時はパス表示、2件以上は先頭パス＋他件数表示に設定します。
        Args:
            paths: list[str] - 候補フォルダパスの文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        if not paths:
            self.txt_checksheet.set_link("", "")
        elif len(paths) == 1:
            self.txt_checksheet.set_link(paths[0], paths[0])
        else:
            self.txt_checksheet.set_link(paths[0], f"{paths[0]} (他 {len(paths) - 1} 件)")

    def _populate_checksheet_files(self, checksheet_files: list[dict[str, str]]) -> None:
        """
        Summary:
            チェックシートファイル一覧Treeviewに検索結果を投入します。
        Description:
            既存行および行IDマップをクリアした上で、偶数・奇数行に応じたストライプタグ（even/odd）を付与して挿入します。
        Args:
            checksheet_files: list[dict[str, str]] - チェックシートファイル情報辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.trv_checksheet_files.delete(*self.trv_checksheet_files.get_children())
        self._file_path_by_iid.clear()

        for idx, item in enumerate(checksheet_files):
            row_tag: str = "even" if idx % 2 == 0 else "odd"
            iid: str = self.trv_checksheet_files.insert(
                "",
                tk.END,
                values=(item.get("file_name", ""), item.get("folder_name", "")),
                tags=(row_tag,),
            )
            self._file_path_by_iid[iid] = item.get("file_path", "")
    #endregion


# 補足UIクラスレジストリ辞書
EXTRA_UI_REGISTRY: dict[str, type[FwsTimelineExtraUiBase]] = {
    "onsite_call": FwsTimelineExtraUiOnsiteCall,
    "text_only": FwsTimelineExtraUiTextOnly,
    "host_combo": FwsTimelineExtraUiHostCombo,
    "text_transform": FwsTimelineExtraUiTextTransform,
    "dynamic_selector": FwsTimelineExtraUiDynamicSelector,
    "device_swap": FwsTimelineExtraUiDeviceSwap,
    "readonly_entry": FwsTimelineExtraUiReadonlyEntry,
    "template_text": FwsTimelineExtraUiTemplateText,
    "onsite_prep": FwsTimelineExtraUiOnsitePrep,
    "onsite_work": FwsTimelineExtraUiOnsiteWork,
}
#endregion
