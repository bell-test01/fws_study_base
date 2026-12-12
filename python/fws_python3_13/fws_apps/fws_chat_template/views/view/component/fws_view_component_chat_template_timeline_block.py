"""
Summary:
    時系列ブロックおよびタスクカードコンポーネントモジュール。
Description:
    タスクカード群を統括管理する自律型コンテナ FwsViewComponentChatTemplateTimelineBlock、
    カード用イベントコールバック束 FwsTimelineCardCallbacks、および
    時系列タスクカード FwsViewComponentChatTemplateTimelineCard を定義します。
    生成連鎖: TimelineBlock.add_card ➔ TimelineCard.build_ui ➔ create_timeline_card_body ➔ 各カード.build_ui
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.0
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any
import weakref

from fws_lib.common import fws_string_util
from fws_lib.tkinter.util import fws_util_lib_style
from fws_lib.tkinter.views.view.component import (
    fws_view_component_lib_accordion_block,
    fws_view_component_lib_resize_grip,
    fws_view_component_lib_scrollable_frame,
    fws_view_component_lib_scrolled_text,
)

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_parts,
    fws_view_timeline_card_chat_template_registry,
)
#endregion


#region dataclasses
@dataclass(frozen=True)
class FwsTimelineCardCallbacks:
    """
    Summary:
        時系列タスクカード用コールバック束ねデータクラス。
    Description:
        FwsViewComponentChatTemplateTimelineBlock から FwsViewComponentChatTemplateTimelineCard へ引き継ぐ
        各種イベントコールバック群を不変データクラスとして集約します。
    """

    on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード削除時コールバック"""
    on_state_change: Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None] - カード状態変更時コールバック"""
    on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック"""
    on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 作業完了状態変更時コールバック"""
    on_select: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード選択時コールバック"""
    on_drag_press: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ押下時コールバック"""
    on_drag_motion: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドラッグ移動時コールバック"""
    on_drag_release: Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None]
    """Callable[[FwsViewComponentChatTemplateTimelineCard, Any], None] - ドロップ時コールバック"""
#endregion


#region classes
class FwsViewComponentChatTemplateTimelineBlock(ttk.Frame):
    """
    Summary:
        時系列ブロック親コンポーネントクラス。
    Description:
        ttk.Frame を継承し、スクロールフレーム、プレースホルダーラベル、および
        時系列タスクカード群（FwsViewComponentChatTemplateTimelineCard）の生成・追加・削除・データ集約を自律統括します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame の初期化および内部属性・変数宣言を行います。
            ウィジェットの生成・配置は build_ui() で行います。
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
        self._on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード削除時コールバック"""
        self._on_state_change: Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None] - カード状態変更時コールバック"""
        self._on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック"""
        self._on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None]
        """Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了状態変更時コールバック"""
        self._on_reorder: Callable[[list[int]], None]
        """Callable[[list[int]], None] - カード並び替え完了時コールバック"""
        self._device_provider: Callable[[], list[dict[str, Any]]]
        """Callable[[], list[dict[str, Any]]] - 機器情報プロバイダ関数"""
        self._onsite_spare_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数"""
        self._onsite_engineer_provider: Callable[[], dict[str, Any]]
        """Callable[[], dict[str, Any]] - オンサイト報告保守員情報プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None]
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None]
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""
        self._building_name_provider: Callable[[], str]
        """Callable[[], str] - 左ペイン現在ビル名取得プロバイダ関数"""
        self._ticket_keys_provider: Callable[[], tuple[str, str, str]]
        """Callable[[], tuple[str, str, str]] - 左ペイン現在チケット複合キー取得プロバイダ関数"""
        self._checksheet_path_resolver: Callable[[str], str]
        """Callable[[str], str] - 機種名からチェックシートフォルダパスを解決する関数"""
        self._device_note_images_provider: Callable[[str], list[dict[str, str]]]
        """Callable[[str], list[dict[str, str]]] - 機種名から機種注意事項画像一覧を取得する関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            時系列ブロックのUIを構築・配置します。
        Description:
            スクロールフレーム、ドロップインジケータ、および初期プレースホルダーラベルを配置し、
            空白領域クリックでの選択解除イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. スクロール可能フレーム
        self.scr_timeline = fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame(self)
        self.scr_timeline.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.scr_timeline.bind_background_click(self._on_background_click)

        # 2. プレースホルダーラベルおよびドロップ位置インジケータ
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

    def set_callbacks(
        self,
        on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_state_change: Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None],
        on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None],
        on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None],
        on_reorder: Callable[[list[int]], None],
        device_provider: Callable[[], list[dict[str, Any]]],
        onsite_spare_provider: Callable[[], list[dict[str, str]]],
        onsite_engineer_provider: Callable[[], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
        building_name_provider: Callable[[], str],
        ticket_keys_provider: Callable[[], tuple[str, str, str]],
        checksheet_path_resolver: Callable[[str], str],
        device_note_images_provider: Callable[[str], list[dict[str, str]]],
    ) -> None:
        """
        Summary:
            時系列ブロックおよび配下カードの各種コールバック・プロバイダを設定します。
        Description:
            カード内イベント用コールバック群、並び替え完了時コールバック、および
            補足UI用の各種プロバイダ・起動コールバックをブロック単位で一括登録します。
        Args:
            on_delete: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - カード削除時コールバック。
            on_state_change: Callable[[FwsViewComponentChatTemplateTimelineCard, dict[str, Any]], None] - カード状態変更時コールバック。
            on_memo_change: Callable[[FwsViewComponentChatTemplateTimelineCard, str], None] - メモ変更時コールバック。
            on_complete_change: Callable[[FwsViewComponentChatTemplateTimelineCard], None] - 完了変更時コールバック。
            on_reorder: Callable[[list[int]], None] - カード並び替え完了時コールバック。
            device_provider: Callable[[], list[dict[str, Any]]] - 機器情報プロバイダ関数。
            onsite_spare_provider: Callable[[], list[dict[str, str]]] - オンサイト報告予備品情報プロバイダ関数。
            onsite_engineer_provider: Callable[[], dict[str, Any]] - オンサイト報告保守員情報プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
            building_name_provider: Callable[[], str] - 左ペイン現在ビル名取得プロバイダ関数。
            ticket_keys_provider: Callable[[], tuple[str, str, str]] - 左ペイン現在チケット複合キー取得プロバイダ関数。
            checksheet_path_resolver: Callable[[str], str] - 機種名からチェックシートフォルダパスを解決する関数。
            device_note_images_provider: Callable[[str], list[dict[str, str]]] - 機種注意事項画像一覧プロバイダ関数。
        Returns:
            None - 戻り値なし。
        """
        self._on_delete = on_delete
        self._on_state_change = on_state_change
        self._on_memo_change = on_memo_change
        self._on_complete_change = on_complete_change
        self._on_reorder = on_reorder
        self._device_provider = device_provider
        self._onsite_spare_provider = onsite_spare_provider
        self._onsite_engineer_provider = onsite_engineer_provider
        self._on_folder_click = on_folder_click
        self._on_file_double_click = on_file_double_click
        self._building_name_provider = building_name_provider
        self._ticket_keys_provider = ticket_keys_provider
        self._checksheet_path_resolver = checksheet_path_resolver
        self._device_note_images_provider = device_note_images_provider

    def add_card(
        self,
        task_time: str,
        category_name: str,
        task_name: str,
        task_template_id: str = "",
        item_number: int = 0,
        state_data: dict[str, Any] | None = None,
        memo: str = "",
        insert_after_card: FwsViewComponentChatTemplateTimelineCard | None = None,
    ) -> FwsViewComponentChatTemplateTimelineCard:
        """
        Summary:
            時系列タスクカードを生成・追加します。
        Description:
            _append_card() でカード生成・配置およびテーマ配色適用（sync_layout=False）を行った上で、
            新規カードを選択状態にし、末尾追加時は最下部へ、中間挿入時は挿入カードが見えるようスクロール調整します。
        Args:
            task_time: str - 作業時刻（例: "14:30"）。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_template_id: str - タスクテンプレートID（例: "T0013"）。
            item_number: int - タスク連番（デフォルト: 0）。
            state_data: dict[str, Any] | None - タスク状態データ辞書。
            memo: str - 初期メモ文字列。
            insert_after_card: FwsViewComponentChatTemplateTimelineCard | None - 挿入基準となる直前カード（末尾追加時は None）。
        Returns:
            FwsViewComponentChatTemplateTimelineCard - 生成された時系列タスクカードインスタンス。
        """
        card, is_inserted = self._append_card(
            task_time=task_time,
            category_name=category_name,
            task_name=task_name,
            task_template_id=task_template_id,
            item_number=item_number,
            state_data=state_data,
            memo=memo,
            insert_after_card=insert_after_card,
        )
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
            現在のカードをクリアした上で、渡されたカードデータリストを基に _append_card() で
            全カードを一括構築し、完了状態（is_completed）を復元した後、最後に1回だけ
            選択解除・レイアウト確定（update_idletasks）・先頭スクロールを実行します。
        Args:
            cards_data: list[dict[str, Any]] - 設定するカードデータの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_cards()
        for item in cards_data:
            card, _ = self._append_card(
                task_time=str(item.get("task_time", "")),
                category_name=str(item.get("category_name", "")),
                task_name=str(item.get("task_name", "")),
                task_template_id=str(item.get("task_template_id", "")),
                item_number=int(item.get("item_number", 0)),
                state_data=item.get("state_data", {}),
                memo=str(item.get("memo", "")),
            )
            if item.get("is_completed", False):
                card.set_completed(True)
        self.select_card(None)
        self.update_idletasks()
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

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            時系列ブロックおよび全配下タスクカードへ現在テーマを再適用します。
        Description:
            ドロップインジケータ色を現在テーマへ更新し、保持している全カードの refresh_theme(sync_layout=sync_layout) を呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        for card in self.cards:
            card.refresh_theme(sync_layout=sync_layout)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            全タスクカード内の動的UI部品（チェックシート表示等）を最新状態へ更新します。
        Description:
            保持している全カードの refresh_dynamic_parts() を順次呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for card in self.cards:
            card.refresh_dynamic_parts()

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
    #endregion

    #region Private Methods
    def _append_card(
        self,
        task_time: str,
        category_name: str,
        task_name: str,
        task_template_id: str = "",
        item_number: int = 0,
        state_data: dict[str, Any] | None = None,
        memo: str = "",
        insert_after_card: FwsViewComponentChatTemplateTimelineCard | None = None,
    ) -> tuple[FwsViewComponentChatTemplateTimelineCard, bool]:
        """
        Summary:
            時系列タスクカードを生成・配置し、テーマ配色を適用して返却します。
        Description:
            add_card() および set_cards_data() から共通利用されるカード生成・配置ヘルパーです。
            カード構築・pack 配置・カード管理リスト登録・apply_widget_theme()・
            card.refresh_theme(sync_layout=False)・プレースホルダー非表示を一括で行います。
        Args:
            task_time: str - 作業時刻（例: "14:30"）。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_template_id: str - タスクテンプレートID（例: "T0013"）。
            item_number: int - タスク連番（デフォルト: 0）。
            state_data: dict[str, Any] | None - タスク状態データ辞書。
            memo: str - 初期メモ文字列。
            insert_after_card: FwsViewComponentChatTemplateTimelineCard | None - 挿入基準となる直前カード（末尾追加時は None）。
        Returns:
            tuple[FwsViewComponentChatTemplateTimelineCard, bool] - (生成されたカード, 中間挿入された場合は True)。
        """
        card_callbacks: FwsTimelineCardCallbacks = FwsTimelineCardCallbacks(
            on_delete=self._on_delete,
            on_state_change=self._on_state_change,
            on_memo_change=self._on_memo_change,
            on_complete_change=self._on_complete_change,
            on_select=self.select_card,
            on_drag_press=self._on_card_drag_press,
            on_drag_motion=self._on_card_drag_motion,
            on_drag_release=self._on_card_drag_release,
        )
        part_providers: fws_view_timeline_card_chat_template_parts.FwsTimelinePartProviders = (
            fws_view_timeline_card_chat_template_parts.FwsTimelinePartProviders(
                device_provider=self._device_provider,
                onsite_spare_provider=self._onsite_spare_provider,
                onsite_engineer_provider=self._onsite_engineer_provider,
                on_folder_click=self._on_folder_click,
                on_file_double_click=self._on_file_double_click,
                building_name_provider=self._building_name_provider,
                ticket_keys_provider=self._ticket_keys_provider,
                checksheet_path_resolver=self._checksheet_path_resolver,
                device_note_images_provider=self._device_note_images_provider,
            )
        )
        card: FwsViewComponentChatTemplateTimelineCard = FwsViewComponentChatTemplateTimelineCard(
            master=self.scr_timeline.content_frame,
            task_time=task_time,
            category_name=category_name,
            task_name=task_name,
            card_callbacks=card_callbacks,
            part_providers=part_providers,
            task_template_id=task_template_id,
            item_number=item_number,
            state_data=state_data,
            memo=memo,
        )
        card.build_ui()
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
        card.refresh_theme(sync_layout=False)
        self.lbl_placeholder.pack_forget()
        return card, is_inserted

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
    BODY_MAX_INITIAL_HEIGHT_PX: int = 300
    """int - ボディ領域の初期表示上限高さ（ピクセル）"""
    BODY_MAX_RESIZE_HEIGHT_PX: int = 1000
    """int - ボディ領域の上限高さ（ピクセル）"""
    PANED_SASH_DEBOUNCE_MS: int = 40
    """int - 2回目以降の左右分割ペインサッシュ追従デバウンス時間（ミリ秒）"""

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        task_time: str,
        category_name: str,
        task_name: str,
        card_callbacks: FwsTimelineCardCallbacks,
        part_providers: fws_view_timeline_card_chat_template_parts.FwsTimelinePartProviders,
        task_template_id: str = "",
        item_number: int = 0,
        state_data: dict[str, Any] | None = None,
        memo: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底 ttk.Frame を初期化し、カード属性・コールバック束・プロバイダ束・初期データを保持します。
            ウィジェットおよびカード本体の生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            task_time: str - 作業時刻（例: "14:30"）。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            card_callbacks: FwsTimelineCardCallbacks - カードイベント通知用コールバック束。
            part_providers: FwsTimelinePartProviders - 外部データプロバイダおよび起動コールバック束。
            task_template_id: str - タスクテンプレートID（例: "T0013"）。
            item_number: int - タスク連番（デフォルト: 0）。
            state_data: dict[str, Any] | None - 初期タスク状態データ辞書。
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
        self.card_body: fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase
        """fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase - タスク種別別カード本体インスタンス"""
        self._is_sash_manual: bool = False
        """bool - ユーザーによるサッシュ手動調整済みフラグ"""
        self._has_initial_sash: bool = False
        """bool - 初回の左右分割サッシュ中央設定が完了したかのフラグ"""
        self._sash_after_id: str | None = None
        """str | None - サッシュ中央配置の遅延反映用 after / after_idle ジョブID"""
        self._pending_sash_width: int = 0
        """int - 遅延反映時にサッシュ位置計算へ使用する保留横幅"""
        self._select_bound_widgets: weakref.WeakSet[tk.Misc] = weakref.WeakSet()
        """weakref.WeakSet[tk.Misc] - カード選択イベントバインド済みウィジェット管理集合"""
        self._card_callbacks: FwsTimelineCardCallbacks = card_callbacks
        """FwsTimelineCardCallbacks - カードイベント通知用コールバック束"""
        self._part_providers: fws_view_timeline_card_chat_template_parts.FwsTimelinePartProviders = part_providers
        """FwsTimelinePartProviders - 外部データプロバイダおよび起動コールバック束"""
        self._initial_state_data: dict[str, Any] = dict(state_data) if state_data is not None else {}
        """dict[str, Any] - 初期タスク状態データ辞書"""
        self._initial_memo: str = memo
        """str - 初期メモ文字列"""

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
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            タスクカード内のUIを構築・配置します。
        Description:
            内部に FwsViewComponentLibAccordionBlock を内包配置し、ヘッダーアクション部への削除ボタン配置、
            高さ制御可能なボディフレーム内への左右分割ペイン（スクロール対応チェックリスト・メモ）、
            最小高さ〜初期表示上限高さの範囲でボディ初期高さを設定、
            フッター部（完了ボタン）、およびボディ用リサイズグリップを順に構築します。
        Args:
            なし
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
            drag_widget.bind("<ButtonPress-1>", partial(self._card_callbacks.on_drag_press, self), add="+")
            drag_widget.bind("<B1-Motion>", partial(self._card_callbacks.on_drag_motion, self), add="+")
            drag_widget.bind("<ButtonRelease-1>", partial(self._card_callbacks.on_drag_release, self), add="+")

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
        item_context: fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext = (
            fws_view_timeline_card_chat_template_parts.FwsTimelineItemContext(
                providers=self._part_providers,
                on_state_change=self._on_card_body_state_change,
                on_memo_append=self.append_memo_line,
                on_memo_prepend=self.prepend_memo_line,
                on_bind_select=self._bind_select_recursive,
            )
        )
        self.card_body = fws_view_timeline_card_chat_template_registry.create_timeline_card_body(
            self.frm_checklist,
            task_template_id=self.task_template_id,
            state_data=self._initial_state_data,
            item_context=item_context,
        )
        with fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase.batch_geometry_sync():
            self.card_body.build_ui()
        self.card_body.pack(fill=tk.X, expand=True)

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
        if self._initial_memo:
            self.txt_memo.insert("1.0", fws_string_util.unescape_newlines(self._initial_memo))
        self.txt_memo.bind("<FocusOut>", self._on_memo_focus_out)

        self.paned_body.add(self.frm_memo, weight=1)
        self.paned_body.bind("<Configure>", self._on_paned_body_configure)
        self.paned_body.bind("<B1-Motion>", self._on_paned_body_drag)

        # ボディ初期高さの算出・設定（自然高さを最小〜初期表示上限高さの範囲に収める）
        self.frm_checklist.update_idletasks()
        natural_height: int = max(self.frm_checklist.winfo_reqheight(), self.frm_memo.winfo_reqheight())
        initial_height: int = max(
            self.BODY_MIN_HEIGHT_PX,
            min(self.BODY_MAX_INITIAL_HEIGHT_PX, natural_height),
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
        self.bind("<Destroy>", self._on_destroy, add="+")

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

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            カードの選択枠スタイルおよび内包カード本体のテーマを再適用します。
        Description:
            refresh_selection_style() で選択枠スタイルを更新し、
            card_body.refresh_theme(sync_layout=sync_layout) で配下セクション・パーツのテーマおよびグリッドジオメトリを同期します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self.refresh_selection_style()
        self.card_body.refresh_theme(sync_layout=sync_layout)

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

    def _replace_memo_text(self, new_memo: str) -> str:
        """
        Summary:
            メモテキストエリアの本文全体を指定文字列で置き換え、可逆エスケープ済み文字列を返却します。
        Description:
            txt_memo の表示内容を new_memo で全置換し、DBオートセーブ用に
            バックスラッシュおよび実改行を可逆エスケープした文字列を返却します。
        Args:
            new_memo: str - 置換後のメモ本文全文。
        Returns:
            str - 可逆エスケープ済みの置換後メモ本文全文。
        """
        self.txt_memo.delete("1.0", tk.END)
        self.txt_memo.insert("1.0", new_memo)
        return fws_string_util.escape_newlines(new_memo)

    def append_memo_text(self, append_line: str) -> str:
        """
        Summary:
            メモテキストエリアの末尾に整形文字列を自動追記します。
        Description:
            既存のメモ本文の末尾に実改行を挟んで指定文字列を追記して画面表示を更新し、
            DBオートセーブ用にバックスラッシュおよび実改行を可逆エスケープしたメモ全文を返却します。
        Args:
            append_line: str - 追記する文字列。
        Returns:
            str - 可逆エスケープ済みの追記後メモ本文全文。
        """
        current_memo: str = str(self.txt_memo.get("1.0", "end-1c"))
        new_memo: str = f"{current_memo}\n{append_line}" if current_memo else append_line
        return self._replace_memo_text(new_memo)

    def append_memo_line(self, append_line: str) -> None:
        """
        Summary:
            メモ欄へ1行追記し、DBオートセーブ通知を発火します。
        Description:
            append_memo_text でメモ本文の末尾へ文字列を追記した後、
            _card_callbacks.on_memo_change を呼び出してDBへの即時保存を行います。
        Args:
            append_line: str - 追記する文字列。
        Returns:
            None - 戻り値なし。
        """
        new_memo: str = self.append_memo_text(append_line)
        self._card_callbacks.on_memo_change(self, new_memo)

    def prepend_memo_text(self, prepend_text: str) -> str:
        """
        Summary:
            メモテキストエリアの先頭に整形文字列を自動挿入します。
        Description:
            既存のメモ本文が空でない場合は空行1行（実改行2つ）を挟んで先頭に指定文字列を挿入し、
            空の場合はそのまま設定して画面表示を更新した上で、DBオートセーブ用に
            バックスラッシュおよび実改行を可逆エスケープしたメモ全文を返却します。
        Args:
            prepend_text: str - 先頭に挿入する文字列。
        Returns:
            str - 可逆エスケープ済みの挿入後メモ本文全文。
        """
        current_memo: str = str(self.txt_memo.get("1.0", "end-1c"))
        new_memo: str = f"{prepend_text}\n\n{current_memo}" if current_memo else prepend_text
        return self._replace_memo_text(new_memo)

    def prepend_memo_line(self, prepend_text: str) -> None:
        """
        Summary:
            メモ欄先頭へ文字列を挿入し、DBオートセーブ通知を発火します。
        Description:
            prepend_memo_text でメモ本文の先頭へ文字列を挿入した後、
            _card_callbacks.on_memo_change を呼び出してDBへの即時保存を行います。
        Args:
            prepend_text: str - 先頭に挿入する文字列。
        Returns:
            None - 戻り値なし。
        """
        new_memo: str = self.prepend_memo_text(prepend_text)
        self._card_callbacks.on_memo_change(self, new_memo)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            カード本体内の動的UI部品を最新状態へ更新します。
        Description:
            内包する card_body の refresh_dynamic_parts() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.card_body.refresh_dynamic_parts()
    #endregion

    #region Private Methods
    def _on_card_body_state_change(self, state_data: dict[str, Any]) -> None:
        """
        Summary:
            カード本体の状態変更通知を親コールバックへ中継します。
        Description:
            カード本体から通知された状態辞書を _card_callbacks.on_state_change へ渡します。
        Args:
            state_data: dict[str, Any] - 最新のカード状態データ辞書。
        Returns:
            None - 戻り値なし。
        """
        self._card_callbacks.on_state_change(self, state_data)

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
        self._card_callbacks.on_delete(self)
        self.delete()

    def _on_memo_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            メモ入力欄フォーカスアウト時のイベント処理を行います。
        Description:
            メモ変更コールバックに自身および可逆エスケープ済みの現在のメモ文字列を渡して呼び出します。
        Args:
            event: Any - イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        memo_text: str = fws_string_util.escape_newlines(str(self.txt_memo.get("1.0", "end-1c")))
        self._card_callbacks.on_memo_change(self, memo_text)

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
        self._card_callbacks.on_complete_change(self)

    def _on_paned_body_configure(self, event: tk.Event) -> None:
        """
        Summary:
            左右分割ペインのリサイズイベント処理を行います。
        Description:
            ユーザーによるサッシュ手動調整前かつ有効な横幅が確定したタイミングで保留横幅を更新し、
            初回（_has_initial_sash が False）は after_idle で、2回目以降の連続幅変更時は既存予約をキャンセルした上で
            PANED_SASH_DEBOUNCE_MS ミリ秒のデバウンス後に均等サッシュ位置反映を予約します。
        Args:
            event: tk.Event - TkinterのConfigureイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_sash_manual and event.width > 1:
            self._pending_sash_width = int(event.width)
            if not self._has_initial_sash:
                if self._sash_after_id is None:
                    self._sash_after_id = self.after_idle(self._flush_paned_body_sash)
            else:
                self._cancel_sash_job()
                self._sash_after_id = self.after(
                    self.PANED_SASH_DEBOUNCE_MS,
                    self._flush_paned_body_sash,
                )

    def _flush_paned_body_sash(self) -> None:
        """
        Summary:
            予約された左右分割ペインの均等サッシュ位置設定を実行します。
        Description:
            自身と paned_body の生存確認および手動調整未実施を確認し、
            保留横幅の半分と現在の sashpos(0) が異なる場合のみサッシュ位置を更新して
            初回サッシュ設定済みフラグを True へ更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._sash_after_id = None
        try:
            if not self.winfo_exists() or not self.paned_body.winfo_exists():
                return
        except tk.TclError:
            return
        if self._is_sash_manual or self._pending_sash_width <= 1:
            return
        target_pos: int = self._pending_sash_width // 2
        try:
            if self.paned_body.sashpos(0) != target_pos:
                self.paned_body.sashpos(0, target_pos)
        except tk.TclError:
            return
        self._has_initial_sash = True

    def _on_destroy(self, event: Any = None) -> None:
        """
        Summary:
            カードウィジェット破棄時の保留ジョブ後始末を行います。
        Description:
            自身の破棄イベント時に _cancel_sash_job() を呼び出して未実行の after / after_idle ジョブを破棄します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and event.widget is not self:
            return
        self._cancel_sash_job()

    def _cancel_sash_job(self) -> None:
        """
        Summary:
            予約済みのサッシュ位置同期ジョブを安全にキャンセルします。
        Description:
            _sash_after_id が設定されている場合に after_cancel() を実行して None へクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._sash_after_id is not None:
            try:
                self.after_cancel(self._sash_after_id)
            except tk.TclError:
                pass
            self._sash_after_id = None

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
            _card_callbacks.on_select へ自身を渡してカード選択状態に切り替えます。
        Args:
            event: Any - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._card_callbacks.on_select(self)
    #endregion
#endregion
