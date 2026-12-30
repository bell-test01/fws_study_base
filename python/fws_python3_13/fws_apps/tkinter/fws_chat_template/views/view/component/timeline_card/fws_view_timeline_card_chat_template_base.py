"""
Summary:
    時系列タスクカード本体の基底クラス・コンテキストデータ構造・フォールバックカードモジュール。
Description:
    タスクカードへ注入する外部プロバイダ・コールバック群を @dataclass(frozen=True) で束ね、
    全タスクカード共通の基底クラス FwsViewTimelineCardChatTemplateBase、
    未定義テンプレートID用フォールバックカード FwsViewTimelineCardChatTemplateFallback、
    および丸数字連番変換ヘルパーを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
@dataclass(frozen=True)
class FwsTimelineCardProviders:
    """
    Summary:
        時系列タスクカードから左ペイン・マスタ情報を参照するためのプロバイダ束。
    Description:
        View 層同士の直接参照を避け、必要な参照関数のみを不変データクラスでカードへ注入します。
    Example:
        providers = FwsTimelineCardProviders(
            device_provider=list,
            onsite_spare_provider=list,
            onsite_engineer_provider=dict,
            building_name_provider=str,
            ticket_keys_provider=dict,
            parsed_steps_provider=list,
            checksheet_path_resolver=str,
            device_note_images_provider=get_note_images,
            r_spare_records_provider=list,
        )
        # -> <FwsTimelineCardProviders instance>
    """

    device_provider: Callable[[], list[fws_types_chat_template.FwsTicketDeviceData]]
    """Callable - 左ペイン機器明細一覧取得関数"""
    onsite_spare_provider: Callable[[], list[fws_types_chat_template.FwsTicketOnsiteSpareData]]
    """Callable - 左ペインオンサイト予備品一覧取得関数"""
    onsite_engineer_provider: Callable[[], fws_types_chat_template.FwsTicketOnsiteEngineerData]
    """Callable - 左ペイン保守員情報取得関数"""
    building_name_provider: Callable[[], str]
    """Callable - 現在チケットのビル名取得関数"""
    ticket_keys_provider: Callable[[], dict[str, str]]
    """Callable - 現在チケットのキー辞書（ticket_number/prefecture/building_name）取得関数"""
    parsed_steps_provider: Callable[[], list[fws_types_chat_template.FwsDescriptionStep]]
    """Callable - Description解析済み親子工程一覧取得関数"""
    checksheet_path_resolver: Callable[[str], str]
    """Callable - 機種名からチェックシートフォルダパスを解決する関数"""
    device_note_images_provider: Callable[[str], list[fws_types_chat_template.FwsDeviceNoteImage]]
    """Callable - 機種名から機種注意事項画像一覧を取得する関数"""
    r_spare_records_provider: Callable[[], list[fws_types_chat_template.FwsRSpareMasterRecord]]
    """Callable - R指定予備品マスタ一覧取得関数"""


@dataclass(frozen=True)
class FwsTimelineCardCallbacks:
    """
    Summary:
        時系列タスクカードから上位ワークスペース・Event層へ通知するためのコールバック束。
    Description:
        状態変更保存・メモ末尾追記・メモ先頭追記の通知関数を不変データクラスでまとめます。
    Example:
        callbacks = FwsTimelineCardCallbacks(
            on_state_change=save_state,
            on_append_memo=append_memo,
            on_prepend_memo=prepend_memo,
        )
        # -> <FwsTimelineCardCallbacks instance>
    """

    on_state_change: Callable[[dict[str, Any]], None]
    """Callable[[dict[str, Any]], None] - カード全体 state_data 更新通知"""
    on_append_memo: Callable[[str], None]
    """Callable[[str], None] - 完了チェック ON 時のメモ末尾追記通知"""
    on_prepend_memo: Callable[[str], None]
    """Callable[[str], None] - 作業完了時のメモ先頭追記通知"""


@dataclass(frozen=True)
class FwsTimelineCardContext:
    """
    Summary:
        時系列タスクカードへ渡すプロバイダ束とコールバック束のコンテキスト。
    Description:
        カード生成時の引数過多を防ぐため、参照関数と通知関数を一括で受け渡します。
    Example:
        context = FwsTimelineCardContext(providers=providers, callbacks=callbacks)
        # -> <FwsTimelineCardContext instance>
    """

    providers: FwsTimelineCardProviders
    """FwsTimelineCardProviders - 外部データ参照プロバイダ束"""
    callbacks: FwsTimelineCardCallbacks
    """FwsTimelineCardCallbacks - 状態・メモ通知コールバック束"""


class FwsViewTimelineCardChatTemplateBase(ttk.Frame):
    """
    Summary:
        時系列タスクカード本体の共通基底クラス。
    Description:
        state_data の復元・取得、復元中の不要通知抑止フラグ管理、
        メモ追記／先頭追記ヘルパー、および動的表示更新・全体ロックの共通窓口を定義します。
    Example:
        card = FwsViewTimelineCardChatTemplateBase(parent, state_data={}, card_context=context)
        # -> <FwsViewTimelineCardChatTemplateBase object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        state_data: dict[str, Any],
        card_context: FwsTimelineCardContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            タスクカード基底クラスを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            state_data: dict[str, Any] - 復元対象のカード状態データ辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateBase(parent, state_data={}, card_context=context)
            # -> <FwsViewTimelineCardChatTemplateBase object>
        """
        super().__init__(parent, **kwargs)
        self._state_data: dict[str, Any] = dict(state_data)
        """dict[str, Any] - カード初期復元用状態辞書"""
        self._card_context: FwsTimelineCardContext = card_context
        """FwsTimelineCardContext - 外部プロバイダおよびコールバック束"""
        self._is_restoring: bool = False
        """bool - 初期復元・一括更新中に変更通知を抑止するガードフラグ"""
        self.columnconfigure(0, weight=1)
    #endregion

    #region Public Methods
    def get_state_data(self) -> dict[str, Any]:
        """
        Summary:
            カード全体の現在状態辞書を返却します。
        Description:
            具象カードクラスでオーバーライドして各セクション・入力欄の最新値を返します。
        Args:
            なし
        Returns:
            dict[str, Any] - カード全体の状態辞書。
        Example:
            state = card.get_state_data()
            # -> {}
        """
        return dict(self._state_data)

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            カード全体の活性・非活性状態を切り替えます。
        Description:
            タスク完了ロック時などに呼び出されます。具象クラスでオーバーライドして配下セクションへ反映します。
        Args:
            is_disabled: bool - ロックする場合は True、解除する場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            card.set_disabled(True)
            # -> None
        """
        return None

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            左ペイン情報の変更に応じて動的表示要素（候補・画像等）を再同期します。
        Description:
            具象クラスで必要に応じてオーバーライドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            card.refresh_dynamic_parts()
            # -> None
        """
        return None
    #endregion

    #region Private Methods
    def _notify_state_change(self) -> None:
        """
        Summary:
            現在のカード状態辞書を上位コールバックへ通知します。
        Description:
            初期復元中（_is_restoring=True）は不要な保存通知を防ぐため送信を抑止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_restoring:
            return
        self._card_context.callbacks.on_state_change(self.get_state_data())

    def _append_done_memo(self, memo_text: str, prepend_text: str = "") -> None:
        """
        Summary:
            完了チェック ON 時のメモ先頭追記および末尾追記を実行します。
        Args:
            memo_text: str - メモ末尾へ追記する文字列（空文字時はスキップ）。
            prepend_text: str - メモ先頭へ挿入する文字列（空文字時はスキップ）。
        Returns:
            None - 戻り値なし。
        """
        if prepend_text:
            self._card_context.callbacks.on_prepend_memo(prepend_text)
        if memo_text:
            self._card_context.callbacks.on_append_memo(memo_text)
    #endregion


class FwsViewTimelineCardChatTemplateFallback(FwsViewTimelineCardChatTemplateBase):
    """
    Summary:
        未定義のタスクテンプレートIDが指定された場合に表示する案内カード。
    Description:
        共通マスタ定数 C0000_003 を用いて未定義テンプレートIDを画面へ表示します。
    Example:
        card = FwsViewTimelineCardChatTemplateFallback(
            parent,
            task_template_id="T9999",
            state_data={},
            card_context=context,
        )
        # -> <FwsViewTimelineCardChatTemplateFallback object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        task_template_id: str,
        state_data: dict[str, Any],
        card_context: FwsTimelineCardContext,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            フォールバック案内カードを初期化して案内ラベルを配置します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            task_template_id: str - 未定義のタスクテンプレートID。
            state_data: dict[str, Any] - 保持している状態データ辞書。
            card_context: FwsTimelineCardContext - 外部プロバイダおよびコールバック束。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            card = FwsViewTimelineCardChatTemplateFallback(
                parent,
                task_template_id="T9999",
                state_data={},
                card_context=context,
            )
            # -> <FwsViewTimelineCardChatTemplateFallback object>
        """
        super().__init__(parent, state_data=state_data, card_context=card_context, **kwargs)
        self._task_template_id: str = task_template_id
        """str - 未定義のタスクテンプレートID"""
        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            未定義テンプレート案内ラベルを生成・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        message: str = fws_const_chat_template.get_code_const(
            fws_const_chat_template.CODE_CONST_C0000_FALLBACK_TITLE_WITH_ID
        ).format(task_template_id=self._task_template_id)
        lbl_message: ttk.Label = ttk.Label(self, text=message)
        lbl_message.grid(row=0, column=0, sticky=tk.W, padx=8, pady=8)
    #endregion
#endregion


#region Public Functions
def format_circled_index(index: int) -> str:
    """
    Summary:
        0始まりの連番を丸数字表記（①〜⑳）へ変換します。
    Description:
        0〜19 は CIRCLED_NUMBERS の対応文字を返し、範囲外は "(番号)" 形式へフォールバックします。
    Args:
        index: int - 0始まりのインデックス値。
    Returns:
        str - 丸数字または括弧付き連番文字列。
    Example:
        print(format_circled_index(0), format_circled_index(20))
        # -> ① (21)
    """
    if 0 <= index < len(fws_const_chat_template.CIRCLED_NUMBERS):
        return fws_const_chat_template.CIRCLED_NUMBERS[index]
    return f"({index + 1})"
#endregion
