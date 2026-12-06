"""
Summary:
    左ペイン共通のドラッグ並び替え・行追加/削除対応ブロックリスト基盤モジュール。
Description:
    ドラッグ＆ドロップ並び替え・各ブロック直下への追加ボタン配置・最後の1件クリアを統括する
    FwsViewComponentChatTemplateBlockList コンテナと、各明細ブロックの共通基底となる
    FwsViewComponentChatTemplateDraggableBlockBase を提供します。
Attachment:
    なし
Version:
    0.46.0.0
"""
#region imports
from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.tkinter.util import fws_util_lib_style
#endregion


#region functions
def filter_combobox(combobox: ttk.Combobox, candidates: Sequence[str]) -> None:
    """
    Summary:
        指定コンボボックスの選択肢を現在の入力文字列で曖昧検索（部分一致）絞り込みします。
    Description:
        入力文字列の前後の空白を除去して小文字化し、候補シーケンスから大文字小文字を無視した
        部分一致で絞り込んだ結果をコンボボックスの選択肢（values）へ設定します。
    Args:
        combobox: ttk.Combobox - 絞り込み対象のコンボボックス。
        candidates: Sequence[str] - 絞り込み元の全候補文字列シーケンス。
    Returns:
        None - 戻り値なし。
    """
    norm_key: str = str(combobox.get()).strip().lower()
    filtered: list[str] = [item for item in candidates if norm_key in item.lower()]
    combobox.configure(values=filtered)


def refresh_dropdown_values(combobox: ttk.Combobox, candidates: Sequence[str]) -> None:
    """
    Summary:
        指定コンボボックスの選択肢を最新候補または部分一致絞り込み結果で更新します。
    Description:
        入力値が候補と完全一致する場合は最新の全候補を、それ以外は filter_combobox() で
        部分一致絞り込み（空文字時は全件一致）を設定します。
    Args:
        combobox: ttk.Combobox - 更新対象のコンボボックス。
        candidates: Sequence[str] - 最新の全候補文字列シーケンス。
    Returns:
        None - 戻り値なし。
    """
    candidate_list: list[str] = list(candidates)
    current_text: str = str(combobox.get()).strip()
    if current_text in candidate_list:
        combobox.configure(values=candidate_list)
    else:
        filter_combobox(combobox, candidate_list)


def bind_combobox_search(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_selected: Callable[[], None] | None = None,
    on_key_release: Callable[[], None] | None = None,
) -> None:
    """
    Summary:
        コンボボックスへ最新の候補提供プロバイダに基づく曖昧検索・展開更新・選択後イベントを一括設定します。
    Description:
        初期 values の設定、postcommand および <Button-1>（add="+"）によるドロップダウン候補更新、
        <KeyRelease>（add="+"）による部分一致絞り込み＋追加コールバック実行、
        <<ComboboxSelected>>（add="+"）による全候補復元＋選択後コールバック実行を
        functools.partial を用いてバインドします。
    Args:
        combobox: ttk.Combobox - バインド対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補シーケンスを返却するプロバイダ関数。
        on_selected: Callable[[], None] | None - 候補選択完了後に追加実行するコールバック（省略時は None）。
        on_key_release: Callable[[], None] | None - キーリリース絞り込み後に追加実行するコールバック（省略時は None）。
    Returns:
        None - 戻り値なし。
    """
    combobox.configure(
        values=list(candidates_provider()),
        postcommand=partial(_handle_combobox_postcommand, combobox, candidates_provider),
    )
    combobox.bind(
        "<Button-1>",
        partial(_handle_combobox_button_press, combobox, candidates_provider),
        add="+",
    )
    combobox.bind(
        "<KeyRelease>",
        partial(_handle_combobox_key_release, combobox, candidates_provider, on_key_release),
        add="+",
    )
    combobox.bind(
        "<<ComboboxSelected>>",
        partial(_handle_combobox_selected, combobox, candidates_provider, on_selected),
        add="+",
    )


def rebuild_unique_candidates(*candidate_groups: Sequence[str]) -> list[str]:
    """
    Summary:
        複数の候補シーケンスを出現順維持・空白除外・重複除去で結合します。
    Description:
        各候補グループを順次走査し、前後空白除去後の空文字を除外した上で
        最初に出現した順序を保った一意な文字列リストを返却します。
    Args:
        *candidate_groups: Sequence[str] - 結合対象の候補文字列シーケンス群。
    Returns:
        list[str] - 重複除去済みの結合候補リスト。
    """
    candidates: list[str] = []
    seen: set[str] = set()
    for group in candidate_groups:
        for item in group:
            val: str = str(item).strip()
            if val and val not in seen:
                seen.add(val)
                candidates.append(val)
    return candidates


def _handle_combobox_postcommand(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
) -> None:
    """
    Summary:
        コンボボックスのドロップダウン展開前コールバックを処理します。
    Description:
        candidates_provider から最新候補を取得し、refresh_dropdown_values() を実行します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
    Returns:
        None - 戻り値なし。
    """
    refresh_dropdown_values(combobox, candidates_provider())


def _handle_combobox_button_press(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックスクリック時の候補更新イベントを処理します。
    Description:
        candidates_provider から最新候補を取得し、refresh_dropdown_values() を実行します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    refresh_dropdown_values(combobox, candidates_provider())


def _handle_combobox_key_release(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_key_release: Callable[[], None] | None,
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックスのキーリリース時に候補絞り込みと追加コールバックを実行します。
    Description:
        filter_combobox() で部分一致絞り込みを行った後、on_key_release が指定されていれば呼び出します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        on_key_release: Callable[[], None] | None - 絞り込み後コールバック。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    filter_combobox(combobox, candidates_provider())
    if on_key_release is not None:
        on_key_release()


def _handle_combobox_selected(
    combobox: ttk.Combobox,
    candidates_provider: Callable[[], Sequence[str]],
    on_selected: Callable[[], None] | None,
    _event: Any,
) -> None:
    """
    Summary:
        コンボボックス選択確定時に全候補復元と選択後コールバックを実行します。
    Description:
        選択肢を candidates_provider() の全候補へ復元し、on_selected が指定されていれば呼び出します。
    Args:
        combobox: ttk.Combobox - 対象のコンボボックス。
        candidates_provider: Callable[[], Sequence[str]] - 最新候補プロバイダ関数。
        on_selected: Callable[[], None] | None - 選択後コールバック。
        _event: Any - Tkinterイベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    combobox.configure(values=list(candidates_provider()))
    if on_selected is not None:
        on_selected()
#endregion


#region classes
class FwsViewComponentChatTemplateBlockList(ttk.Frame):
    """
    Summary:
        行追加・削除・D&D並び替え対応の左ペイン共通ブロックリストコンテナクラス。
    Description:
        初期空1ブロック補完（allow_empty=True時は0件表示および0件時専用追加バー表示）、
        各ブロック直下への追加ボタン1対1ペア配置、任意位置の直後挿入、
        2件以上削除・最後の1件入力クリア（allow_empty=True時は0件まで削除可）、
        およびヘッダ「⠿」限定ドラッグ＆ドロップ並び替え（2pxアクセント色ドロップインジケータ付き）を一元管理します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_factory: Callable[
            [ttk.Frame, FwsViewComponentChatTemplateBlockList, Any],
            FwsViewComponentChatTemplateDraggableBlockBase,
        ],
        add_button_text: str = "行追加",
        allow_empty: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            子ブロック生成ファクトリ、追加ボタン文言、0件許容フラグ、ブロック管理リスト・追加バー辞書、
            およびドラッグ＆ドロップ並び替え状態属性を初期化します。ウィジェット生成は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_factory: Callable[[ttk.Frame, FwsViewComponentChatTemplateBlockList, Any], FwsViewComponentChatTemplateDraggableBlockBase] - 子ブロック生成ファクトリ関数。
            add_button_text: str - 各ブロック直下に配置する追加ボタンの表示文言。デフォルトは "行追加"。
            allow_empty: bool - 0件表示および最後の1件削除を許容する場合は True。デフォルトは False。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)
        self._block_factory: Callable[
            [ttk.Frame, FwsViewComponentChatTemplateBlockList, Any],
            FwsViewComponentChatTemplateDraggableBlockBase,
        ] = block_factory
        """Callable[[ttk.Frame, FwsViewComponentChatTemplateBlockList, Any], FwsViewComponentChatTemplateDraggableBlockBase] - 子ブロック生成ファクトリ"""
        self._add_button_text: str = add_button_text
        """str - 各ブロック直下追加ボタンの表示文言"""
        self._allow_empty: bool = allow_empty
        """bool - 0件表示および最後の1件削除を許容するフラグ"""
        self.frm_blocks: ttk.Frame
        """ttk.Frame - 子ブロック配置コンテナフレーム"""
        self._frm_empty_add_bar: ttk.Frame
        """ttk.Frame - ブロック0件時に表示する追加ボタンバーフレーム"""
        self.blocks: list[FwsViewComponentChatTemplateDraggableBlockBase] = []
        """list[FwsViewComponentChatTemplateDraggableBlockBase] - 生成済み子ブロック保持リスト"""
        self._block_add_bars: dict[
            FwsViewComponentChatTemplateDraggableBlockBase,
            tuple[ttk.Frame, ttk.Button],
        ] = {}
        """dict[FwsViewComponentChatTemplateDraggableBlockBase, tuple[ttk.Frame, ttk.Button]] - ブロック別追加ボタンバー辞書"""
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - ドラッグ＆ドロップ挿入位置インジケータ"""
        self._drag_block: FwsViewComponentChatTemplateDraggableBlockBase | None = None
        """FwsViewComponentChatTemplateDraggableBlockBase | None - ドラッグ中の対象ブロック"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._is_dragging: bool = False
        """bool - ドラッグ移動中フラグ"""
        self._drag_target_index: int = -1
        """int - ドラッグ中の挿入予定ギャップインデックス"""
    #endregion

    #region Public Methods
    def build_ui(self, initial_data: Sequence[Any] = ()) -> None:
        """
        Summary:
            リストコンテナ、ドロップインジケータ、0件時追加バー、および初期ブロックを構築・配置します。
        Description:
            子ブロック配置フレーム、2pxアクセント色のドロップインジケータ、および0件時用追加ボタンバーを生成し、
            initial_data に基づいて子ブロック群（または0件時追加ボタン）を配置します。
        Args:
            initial_data: Sequence[Any] - 初期構築するブロックデータシーケンス（デフォルト空タプル）。
        Returns:
            None - 戻り値なし。
        """
        self.frm_blocks = ttk.Frame(self)
        self.frm_blocks.pack(fill=tk.X, expand=True)
        self.frm_blocks.configure(height=1)
        self.configure(height=1)
        self._frm_drop_indicator = tk.Frame(
            self.frm_blocks,
            height=2,
            background=self._get_accent_color(),
        )
        self._frm_empty_add_bar = ttk.Frame(self.frm_blocks)
        btn_empty_add: ttk.Button = ttk.Button(
            self._frm_empty_add_bar,
            text=self._add_button_text,
            command=self._on_add_empty_click,
        )
        btn_empty_add.pack(side=tk.LEFT)
        self.set_data(initial_data)

    def clear_blocks(self) -> None:
        """
        Summary:
            保持している全ブロックおよび追加ボタンバーを破棄・クリアします。
        Description:
            ドラッグ状態をリセットし、0件時用追加ボタンバーを非表示にした上で、
            全ブロックおよび紐づく追加ボタンバーを破棄してコンテナ高さを1pxへ縮小します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        self._frm_empty_add_bar.pack_forget()
        for block in list(self.blocks):
            frm_bar, _ = self._block_add_bars.pop(block)
            frm_bar.destroy()
            block.destroy()
        self._block_add_bars.clear()
        self.blocks.clear()
        self.frm_blocks.configure(height=1)
        self.configure(height=1)

    def get_data(self) -> list[Any]:
        """
        Summary:
            全ブロックの入力データをリストとして取得します。
        Description:
            表示順に従って各子ブロックの get_data() 結果を返却します。
        Args:
            なし
        Returns:
            list[Any] - ブロック別入力データリスト。
        """
        return [block.get_data() for block in self.blocks]

    def set_data(self, data: Sequence[Any]) -> None:
        """
        Summary:
            データシーケンスから子ブロック群を再構築します（allow_empty=False の空時は空1ブロック補完）。
        Description:
            既存ブロックと追加ボタンバーをクリアした上で、data の各要素からブロック＋追加ボタンペアを構築します。
            結果が0件かつ allow_empty=False の場合は空の1ブロック（None）を補完表示し、
            allow_empty=True の場合は0件のまま0件時追加ボタンを表示します。
        Args:
            data: Sequence[Any] - ブロックデータ要素のシーケンス。
        Returns:
            None - 戻り値なし。
        """
        self.clear_blocks()
        for item_data in data:
            self._insert_block_at(len(self.blocks), item_data)
        if not self.blocks and not self._allow_empty:
            self._insert_block_at(0, None)
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)

    def delete_block(self, target_block: FwsViewComponentChatTemplateDraggableBlockBase) -> None:
        """
        Summary:
            ブロック削除ボタン押下時の削除または入力クリア処理を行います。
        Description:
            2件以上ある場合、または allow_empty=True の場合は対象ブロックと直下の追加ボタンバーを破棄して再配置し、
            0件になった場合はコンテナ高さを1pxへ縮小します。
            allow_empty=False かつ最後の1件の場合は削除せず clear_values() で入力内容をすべて初期値へクリアします。
        Args:
            target_block: FwsViewComponentChatTemplateDraggableBlockBase - 削除対象のブロックインスタンス。
        Returns:
            None - 戻り値なし。
        """
        if len(self.blocks) > 1 or self._allow_empty:
            self.blocks.remove(target_block)
            frm_bar, _ = self._block_add_bars.pop(target_block)
            frm_bar.destroy()
            target_block.destroy()
            self._repack_items()
            if not self.blocks:
                self.frm_blocks.configure(height=1)
                self.configure(height=1)
        else:
            target_block.clear_values()
        fws_util_lib_style.apply_widget_theme(self)

    def on_block_drag_press(
        self,
        block: FwsViewComponentChatTemplateDraggableBlockBase,
        event: Any,
    ) -> None:
        """
        Summary:
            ブロックヘッダ押下時にドラッグ並び替え開始準備を行います。
        Description:
            ドラッグ対象ブロックおよび開始時のスクリーンY座標を記録します。
        Args:
            block: FwsViewComponentChatTemplateDraggableBlockBase - 押下されたブロックインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        self._drag_block = block
        self._drag_start_y = int(event.y_root)
        self._is_dragging = False
        self._drag_target_index = -1

    def on_block_drag_motion(
        self,
        block: FwsViewComponentChatTemplateDraggableBlockBase,
        event: Any,
    ) -> None:
        """
        Summary:
            ブロックドラッグ中の移動しきい値判定・挿入位置算出・インジケータ更新を行います。
        Description:
            開始Y座標から5px以上移動した時点でドラッグモードに入り、各ブロック中央Y座標から
            挿入ギャップインデックスを算出してドロップインジケータを更新します。
        Args:
            block: FwsViewComponentChatTemplateDraggableBlockBase - ドラッグ中のブロックインスタンス。
            event: Any - Tkinterイベントオブジェクト（y_root属性を保持）。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_block is not block:
            return
        y_root: int = int(event.y_root)
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y) < 5:
                return
            self._is_dragging = True
            self.configure(cursor="fleur")

        target_index: int = self._calc_drop_index(y_root)
        if target_index != self._drag_target_index:
            self._drag_target_index = target_index
            self._show_drop_indicator(target_index)

    def on_block_drag_release(
        self,
        block: FwsViewComponentChatTemplateDraggableBlockBase,
        _event: Any,
    ) -> None:
        """
        Summary:
            ブロックドロップ時に並び替え確定および再配置・テーマ再適用を行います。
        Description:
            インジケータ非表示・カーソル復帰を行い、ドラッグ移動によって位置が変化した場合のみ
            blocks を並び替えて _repack_items() およびテーマ再適用を実行します。
        Args:
            block: FwsViewComponentChatTemplateDraggableBlockBase - ドロップされたブロックインスタンス。
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_block is not block:
            return
        was_dragging: bool = self._is_dragging
        target_index: int = self._drag_target_index
        self._reset_drag_state()
        if not was_dragging or target_index < 0:
            return

        old_index: int = self.blocks.index(block)
        new_index: int = target_index - 1 if target_index > old_index else target_index
        if new_index == old_index:
            return

        self.blocks.pop(old_index)
        self.blocks.insert(new_index, block)
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)
    #endregion

    #region Private Methods
    def _insert_block_at(
        self,
        index: int,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateDraggableBlockBase:
        """
        Summary:
            指定インデックス位置へブロックと直下の追加ボタンバーを生成・登録します。
        Description:
            block_factory を呼び出してブロックを生成し、build_ui() を実行した上で、
            対応する追加ボタンバーを作成して管理リスト・辞書へ挿入します。
        Args:
            index: int - 挿入先の0始まりインデックス。
            item_data: Any - ブロック初期データ（新規追加・空補完時は None）。
        Returns:
            FwsViewComponentChatTemplateDraggableBlockBase - 生成・挿入された子ブロック。
        """
        block: FwsViewComponentChatTemplateDraggableBlockBase = self._block_factory(
            self.frm_blocks,
            self,
            item_data,
        )
        block.build_ui()

        frm_bar: ttk.Frame = ttk.Frame(self.frm_blocks)
        btn_add: ttk.Button = ttk.Button(
            frm_bar,
            text=self._add_button_text,
            command=partial(self._on_add_after_click, block),
        )
        btn_add.pack(side=tk.LEFT)

        self.blocks.insert(index, block)
        self._block_add_bars[block] = (frm_bar, btn_add)
        return block

    def _on_add_after_click(
        self,
        target_block: FwsViewComponentChatTemplateDraggableBlockBase,
    ) -> None:
        """
        Summary:
            任意の追加ボタン押下時に該当ブロック直後へ新しい空ブロックを挿入します。
        Description:
            target_block の次位置に空ブロック（None）＋追加ボタンペアを挿入し、
            再配置およびテーマ再適用を行います。
        Args:
            target_block: FwsViewComponentChatTemplateDraggableBlockBase - 押下されたボタンに対応する直前ブロック。
        Returns:
            None - 戻り値なし。
        """
        insert_idx: int = self.blocks.index(target_block) + 1
        self._insert_block_at(insert_idx, None)
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)

    def _on_add_empty_click(self) -> None:
        """
        Summary:
            0件時専用追加ボタン押下時に先頭へ新しい空ブロックを挿入します。
        Description:
            blocks が空の状態で表示される追加ボタン押下時に空ブロック（None）＋追加ボタンペアを先頭へ挿入し、
            再配置およびテーマ再適用を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._insert_block_at(0, None)
        self._repack_items()
        fws_util_lib_style.apply_widget_theme(self)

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

    def _calc_drop_index(self, y_root: int) -> int:
        """
        Summary:
            カーソルY座標からブロック間の挿入ギャップインデックスを算出します。
        Description:
            各ブロックの中央Y座標（winfo_rooty() + winfo_height() // 2）と y_root を比較し、
            0〜len(blocks) の挿入インデックスを返却します。
        Args:
            y_root: int - カーソルのスクリーンY座標。
        Returns:
            int - 挿入ギャップインデックス（0〜len(blocks)）。
        """
        for idx, current_block in enumerate(self.blocks):
            center_y: int = current_block.winfo_rooty() + (current_block.winfo_height() // 2)
            if y_root < center_y:
                return idx
        return len(self.blocks)

    def _show_drop_indicator(self, target_index: int) -> None:
        """
        Summary:
            ドロップ位置インジケータを指定ギャップ位置に表示します。
        Description:
            現在テーマのアクセント色を背景に設定し、target_index に応じた位置へ pack 配置します。
        Args:
            target_index: int - 挿入ギャップインデックス（0〜len(blocks)）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.configure(background=self._get_accent_color())
        self._frm_drop_indicator.pack_forget()
        if target_index < len(self.blocks):
            self._frm_drop_indicator.pack(
                fill=tk.X,
                pady=1,
                before=self.blocks[target_index],
            )
        else:
            self._frm_drop_indicator.pack(fill=tk.X, pady=1)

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
        self._drag_block = None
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

    def _refresh_block_indices(self) -> None:
        """
        Summary:
            保持している全ブロックの連番タイトルを先頭から振り直します。
        Description:
            blocks の現在順序（0始まりインデックス）に従って各ブロックの
            set_block_index(idx) を呼び出し、タイトルを同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for idx, block in enumerate(self.blocks):
            block.set_block_index(idx)

    def _repack_items(self) -> None:
        """
        Summary:
            blocks の順序通りに全ブロックおよび直下の追加ボタンバー（0件時は専用追加バー）を再配置します。
        Description:
            0件時用追加ボタンバーおよび全ブロック・追加ボタンバーの pack を解除した上で、
            blocks が空の場合は0件時用追加ボタンバーのみを pack し、1件以上の場合は
            「[ブロック] ➔ [追加]ボタン」のペア順序で再 pack し、全ブロックの連番タイトルを振り直してレイアウトを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._frm_empty_add_bar.pack_forget()
        for block in self.blocks:
            block.pack_forget()
            frm_bar, _ = self._block_add_bars[block]
            frm_bar.pack_forget()

        if not self.blocks:
            self._frm_empty_add_bar.pack(fill=tk.X, pady=(0, 2))
        else:
            for block in self.blocks:
                block.pack(fill=tk.X, expand=True, pady=(0, 1))
                frm_bar, _ = self._block_add_bars[block]
                frm_bar.pack(fill=tk.X, pady=(0, 2))
        self._refresh_block_indices()
        self.update_idletasks()
    #endregion


class FwsViewComponentChatTemplateDraggableBlockBase(ttk.Frame):
    """
    Summary:
        左ペイン用ドラッグ並び替え・削除ヘッダ付きブロック共通基底クラス。
    Description:
        ttk.Frame（Border.TFrame スタイル・padding=(4, 2)）を継承し、
        左端「⠿」ドラッグハンドル・連番タイトルラベル・右端削除ボタンからなるヘッダ行構築、
        連番タイトル更新、およびデータ取得・入力値クリアの共通インターフェースを提供します。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: FwsViewComponentChatTemplateBlockList,
        title_prefix: str,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            枠付きフレームを初期化し、親ブロックリスト参照、タイトル接頭辞、およびヘッダ管理属性を保持します。
            ウィジェット生成は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: FwsViewComponentChatTemplateBlockList - 親ブロックリストコンテナ。
            title_prefix: str - ヘッダタイトル接頭辞（例: "所属 #"）。
            **kwargs: Any - ttk.Frame へ渡す追加引数。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, style="Border.TFrame", padding=(4, 2), **kwargs)
        self._block_list: FwsViewComponentChatTemplateBlockList = block_list
        """FwsViewComponentChatTemplateBlockList - 親ブロックリストコンテナ"""
        self._title_prefix: str = title_prefix
        """str - ヘッダタイトル接頭辞"""
        self._block_index: int = 0
        """int - 0始まりブロック連番"""
        self.frm_header: ttk.Frame
        """ttk.Frame - 上部ドラッグ＆削除ヘッダフレーム"""
        self.lbl_drag_handle: ttk.Label
        """ttk.Label - ドラッグ並び替え用つかみハンドルラベル"""
        self.lbl_title: ttk.Label
        """ttk.Label - ブロック連番タイトルラベル"""
        self.btn_delete: ttk.Button
        """ttk.Button - ブロック削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            ブロックのUIを構築・配置します。
        Description:
            各サブクラスでオーバーライドし、ヘッダ行および入力ウィジェット群の生成・配置を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raise NotImplementedError

    def clear_values(self) -> None:
        """
        Summary:
            ブロック内の入力値を初期状態へクリアします。
        Description:
            最後の1ブロック削除時に各サブクラスでオーバーライドして入力項目を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raise NotImplementedError

    def get_data(self) -> Any:
        """
        Summary:
            ブロック内の入力データを取得します。
        Description:
            各サブクラスでオーバーライドして入力項目に応じたデータ構造を返却します。
        Args:
            なし
        Returns:
            Any - ブロック入力データ。
        """
        raise NotImplementedError

    def set_block_index(self, index: int) -> None:
        """
        Summary:
            ブロックの連番タイトル表示を更新します。
        Description:
            0始まり連番を受け取り、_format_block_title(index) の整形結果を lbl_title へ反映します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            None - 戻り値なし。
        """
        self._block_index = index
        self.lbl_title.configure(text=self._format_block_title(index))
    #endregion

    #region Private Methods
    def _build_drag_header(self) -> None:
        """
        Summary:
            ブロック最上部のドラッグハンドル＋連番タイトル＋削除ボタンヘッダ行を構築・配置します。
        Description:
            左側に「⠿」ハンドルと連番タイトルラベル、右側に「削除」ボタンを配置し、
            「⠿」ラベル（self.lbl_drag_handle）のみへドラッグ＆ドロップイベントと移動カーソルをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_header = ttk.Frame(self)
        self.frm_header.pack(fill=tk.X, pady=(0, 1))

        self.lbl_drag_handle = ttk.Label(
            self.frm_header,
            text="⠿",
            cursor="fleur",
        )
        self.lbl_drag_handle.pack(side=tk.LEFT, padx=(0, 3))

        self.lbl_title = ttk.Label(
            self.frm_header,
            text=self._format_block_title(self._block_index),
        )
        self.lbl_title.pack(side=tk.LEFT)

        self.btn_delete = ttk.Button(
            self.frm_header,
            text="削除",
            width=6,
            command=self._on_delete_click,
        )
        self.btn_delete.pack(side=tk.RIGHT)

        self.lbl_drag_handle.bind(
            "<ButtonPress-1>",
            partial(self._block_list.on_block_drag_press, self),
            add="+",
        )
        self.lbl_drag_handle.bind(
            "<B1-Motion>",
            partial(self._block_list.on_block_drag_motion, self),
            add="+",
        )
        self.lbl_drag_handle.bind(
            "<ButtonRelease-1>",
            partial(self._block_list.on_block_drag_release, self),
            add="+",
        )

    def _create_fields_grid(
        self,
        uniform_group: str,
        column_weights: Sequence[int],
    ) -> ttk.Frame:
        """
        Summary:
            縦積み「ラベル:\\n[入力]」レイアウト用の共通グリッドフレームを構築・配置します。
        Description:
            親ブロック（self）へ fill=tk.X, pady=0 で配置するフレームを生成し、
            1列時は columnconfigure(0, weight=...)、複数列時は uniform=uniform_group を指定した
            列伸縮比率を設定して返却します。
        Args:
            uniform_group: str - 複数列の均等・比率伸縮に利用する uniform グループ名。
            column_weights: Sequence[int] - 各列の weight 比率シーケンス。
        Returns:
            ttk.Frame - 列伸縮設定済みの入力フィールドグリッドフレーム。
        """
        frm_grid: ttk.Frame = ttk.Frame(self)
        frm_grid.pack(fill=tk.X, pady=0)
        if len(column_weights) == 1:
            frm_grid.columnconfigure(0, weight=column_weights[0])
        else:
            for col_idx, weight in enumerate(column_weights):
                frm_grid.columnconfigure(col_idx, weight=weight, uniform=uniform_group)
        return frm_grid

    def _add_grid_labeled_field[TWidget: ttk.Entry](
        self,
        frm_grid: ttk.Frame,
        column: int,
        label_text: str,
        widget_cls: type[TWidget],
        is_last: bool = False,
        **widget_kwargs: Any,
    ) -> TWidget:
        """
        Summary:
            グリッドの指定列へ「Row 0: ラベル / Row 1: 入力ウィジェット」の縦積み2行フィールドを配置します。
        Description:
            最終列フラグに応じた右余白（通常 4px、最終列 0px）を設定し、Row 0 にラベル、
            Row 1 に width=1 かつ sticky=tk.EW の入力ウィジェットを配置して返却します。
        Args:
            frm_grid: ttk.Frame - _create_fields_grid() で生成したグリッドフレーム。
            column: int - 配置先の0始まり列番号。
            label_text: str - Row 0 に表示するラベル文字列。
            widget_cls: type[TWidget] - Row 1 に生成する入力ウィジェットクラス（ttk.Entry / ttk.Combobox）。
            is_last: bool - 最終列であるか（True で右余白 0px、False で 4px）。
            **widget_kwargs: Any - 入力ウィジェット生成時に渡す追加キーワード引数。
        Returns:
            TWidget - 生成・配置された入力ウィジェットインスタンス。
        """
        padx_val: tuple[int, int] = (0, 0) if is_last else (0, 4)
        ttk.Label(frm_grid, text=label_text, anchor=tk.W).grid(
            row=0,
            column=column,
            sticky=tk.W,
            padx=padx_val,
            pady=0,
        )
        widget: TWidget = widget_cls(frm_grid, width=1, **widget_kwargs)
        widget.grid(
            row=1,
            column=column,
            sticky=tk.EW,
            padx=padx_val,
            pady=(0, 1),
        )
        return widget

    def _format_block_title(self, index: int) -> str:
        """
        Summary:
            0始まり連番に対応するブロック見出し文字列を整形します。
        Description:
            "{_title_prefix}{index + 1}" 形式（例: "所属 #1"）の見出し文字列を返却します。
        Args:
            index: int - 0始まりブロック連番。
        Returns:
            str - 整形済み見出し文字列。
        """
        return f"{self._title_prefix}{index + 1}"

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時に親リストの削除・クリア処理を呼び出します。
        Description:
            親ブロックリストの delete_block(self) を呼び出してブロックの削除または入力クリアを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._block_list.delete_block(self)
    #endregion
#endregion
