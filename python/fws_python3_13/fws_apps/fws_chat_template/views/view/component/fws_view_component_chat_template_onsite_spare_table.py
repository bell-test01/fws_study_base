"""
Summary:
    オンサイト報告予備品リストコンポーネントモジュール。
Description:
    枠付きブロック・直下追加ボタン・「⠿」限定ドラッグ＆ドロップ並び替えを提供する
    FwsViewComponentChatTemplateBlockList および FwsViewComponentChatTemplateDraggableBlockBase を基盤とし、
    親コンテナ FwsViewComponentChatTemplateOnsiteSpareTable、および予備品明細ブロック
    FwsViewComponentChatTemplateOnsiteSpareRow をトップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.46.0.0
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_block_list,
)
#endregion


#region classes
class FwsViewComponentChatTemplateOnsiteSpareTable(ttk.Frame):
    """
    Summary:
        オンサイト報告予備品リストコンポーネントクラス。
    Description:
        ttk.Frame を継承し、初期0件表示（0件時専用「予備品追加」ボタン）・直下「予備品追加」ボタンによる直後挿入・
        「⠿」限定ドラッグ＆ドロップ並び替え・0件までの削除を備えたブロックリストコンテナと、
        チケット内指定予備品優先の背番号候補・マスタ統合型番候補の解決機能を提供します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底フレームおよび内部状態変数を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.blk_spares: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 予備品ブロックリスト"""
        self.model_candidates: list[str] = []
        """list[str] - 機器機種マスタ候補リスト"""
        self.spare_model_candidates: list[str] = []
        """list[str] - 機器機種マスタとR指定予備品マスタを統合した型番候補リスト"""
        self.master_map: dict[str, dict[str, str]] = {}
        """dict[str, dict[str, str]] - R指定予備品マスタ辞書（{rm_number: {"model_name": ..., "description": ...}}）"""
        self.master_rm_numbers: list[str] = []
        """list[str] - R指定予備品マスタ背番号一覧"""
        self._ticket_rm_provider: Callable[[], list[dict[str, str]]] = self._default_ticket_rm_provider
        """Callable[[], list[dict[str, str]]] - チケット内指定予備品リスト取得プロバイダ関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            FwsViewComponentChatTemplateBlockList(allow_empty=True) を生成して build_ui() を実行し、
            初期0ブロック＋0件時専用「予備品追加」ボタン構成を縦余白なしで配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_spares = fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
            self,
            block_factory=self._create_spare_block,
            add_button_text="予備品追加",
            allow_empty=True,
        )
        self.blk_spares.build_ui()
        self.blk_spares.pack(fill=tk.X, pady=0)

    def set_callbacks(
        self,
        ticket_rm_provider: Callable[[], list[dict[str, str]]],
    ) -> None:
        """
        Summary:
            各種イベントコールバックおよびプロバイダを設定します。
        Description:
            当該チケットの指定予備品リスト取得プロバイダ関数を登録し、
            表示中の全ブロックの選択肢を更新します。
        Args:
            ticket_rm_provider: Callable[[], list[dict[str, str]]] - チケット内指定予備品データ取得プロバイダ関数（[{"rm_number": ..., "model_name": ...}, ...]）。
        Returns:
            None - 戻り値なし。
        """
        self._ticket_rm_provider = ticket_rm_provider
        for row in self.blk_spares.blocks:
            if isinstance(row, FwsViewComponentChatTemplateOnsiteSpareRow):
                row.refresh_candidates()

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器機種マスタ候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新して spare_model_candidates を再構築し、
            表示中の全ブロックの候補リストへ反映します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        self._rebuild_spare_model_candidates()
        for row in self.blk_spares.blocks:
            if isinstance(row, FwsViewComponentChatTemplateOnsiteSpareRow):
                row.refresh_candidates()

    def set_master_map(self, master_map: dict[str, dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタ辞書を設定・更新します。
        Description:
            内部の master_map および master_rm_numbers を更新して spare_model_candidates を再構築し、
            表示中の全ブロックの背番号・型番候補リストへ反映します。
        Args:
            master_map: dict[str, dict[str, str]] - R指定予備品マスタ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.master_map = dict(master_map)
        self.master_rm_numbers = list(master_map.keys())
        self._rebuild_spare_model_candidates()
        for row in self.blk_spares.blocks:
            if isinstance(row, FwsViewComponentChatTemplateOnsiteSpareRow):
                row.refresh_candidates()

    def get_rm_candidates(self) -> list[str]:
        """
        Summary:
            チケット登録済みRM優先＋マスタ全件の背番号候補リストを構築して取得します。
        Description:
            ticket_rm_provider() から取得した当該チケットの指定予備品登録済み rm_number
            （空文字除外・出現順維持・重複除去）を先頭に配置し、
            続けて mst_r_spares マスタ全件の rm_number（重複除去）を並べたリストを返却します。
        Args:
            なし
        Returns:
            list[str] - 優先順で重複除去された背番号候補リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()

        for record in self._ticket_rm_provider():
            rm_val: str = str(record.get("rm_number", "")).strip()
            if rm_val and rm_val not in seen:
                seen.add(rm_val)
                candidates.append(rm_val)

        for master_rm in self.master_rm_numbers:
            if master_rm and master_rm not in seen:
                seen.add(master_rm)
                candidates.append(master_rm)

        return candidates

    def resolve_model_name(self, rm_number: str) -> str:
        """
        Summary:
            指定された背番号に対応する型番をマスタから解決します。
        Description:
            mst_r_spares マスタ（master_map）に該当RMが存在し、model_name が空でなければその値を返却します。
            見つからない場合は空文字を返却します。
        Args:
            rm_number: str - 解決対象の背番号。
        Returns:
            str - 解決された型番文字列（該当なし時は空文字）。
        """
        master_info: dict[str, str] | None = self.master_map.get(rm_number)
        if master_info is not None:
            return str(master_info.get("model_name", "")).strip()

        return ""

    def clear_rows(self) -> None:
        """
        Summary:
            予備品ブロックリストを0件状態へリセットします。
        Description:
            ブロックリストへ空リストを設定し、初期の0件状態（0件時専用「予備品追加」ボタン表示）を再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_spares.set_data([])

    def get_data(self) -> list[dict[str, str]]:
        """
        Summary:
            全予備品ブロックの入力データを取得します。
        Description:
            現在表示されている各ブロックの get_data() を呼び出し、
            背番号、型番、シリアルの辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - 予備品ブロックデータ辞書リスト。
        """
        return self.blk_spares.get_data()

    def set_data(self, data_list: list[dict[str, str]]) -> None:
        """
        Summary:
            予備品ブロックデータを一括設定します。
        Description:
            渡されたデータリストを基にブロックリストを再構築します。
            空リストの場合は0件状態となり、0件時専用「予備品追加」ボタンが表示されます。
        Args:
            data_list: list[dict[str, str]] - 設定する予備品データの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.blk_spares.set_data(data_list)
    #endregion

    #region Private Methods
    def _rebuild_spare_model_candidates(self) -> None:
        """
        Summary:
            オンサイト報告予備品の型番候補リストを再構築します。
        Description:
            model_candidates および master_map 内の model_name を出現順・空文字除外・重複除去で
            結合し、spare_model_candidates を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        master_models: list[str] = [
            str(master_info.get("model_name", ""))
            for master_info in self.master_map.values()
        ]
        self.spare_model_candidates = (
            fws_view_component_chat_template_block_list.rebuild_unique_candidates(
                self.model_candidates,
                master_models,
            )
        )

    def _create_spare_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateOnsiteSpareRow:
        """
        Summary:
            予備品ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から背番号・型番・シリアル番号を取り出し、
            FwsViewComponentChatTemplateOnsiteSpareRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 予備品ブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateOnsiteSpareRow - 生成された予備品ブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateOnsiteSpareRow(
            master=master,
            block_list=block_list,
            table=self,
            rm_number=str(data.get("rm_number", "")),
            model_name=str(data.get("model_name", "")),
            serial_number=str(data.get("serial_number", "")),
        )

    def _default_ticket_rm_provider(self) -> list[dict[str, str]]:
        """
        Summary:
            コールバック未設定時の初期チケット指定予備品プロバイダです。
        Description:
            set_callbacks() 呼び出し前の初期UI構築時に空リストを返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - 空のリスト。
        """
        return []
    #endregion


class FwsViewComponentChatTemplateOnsiteSpareRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        オンサイト報告予備品ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダおよび縦積み2行構成（1段3列均等幅：背番号・型番・シリアル）の入力欄を管理し、
        入力クリア・データ取得・候補の曖昧検索・背番号選択時の型番自動補完を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        table: FwsViewComponentChatTemplateOnsiteSpareTable,
        rm_number: str = "",
        model_name: str = "",
        serial_number: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親テーブル、および初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 予備品を管理する親ブロックリスト。
            table: FwsViewComponentChatTemplateOnsiteSpareTable - 親テーブルコンポーネント。
            rm_number: str - 初期表示背番号（デフォルト ""）。
            model_name: str - 初期表示型番（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="予備品 #", **kwargs)
        self.table: FwsViewComponentChatTemplateOnsiteSpareTable = table
        """FwsViewComponentChatTemplateOnsiteSpareTable - 親テーブルコンポーネント"""
        self._rm_number: str = rm_number
        """str - 初期表示背番号"""
        self._model_name: str = model_name
        """str - 初期表示型番"""
        self._serial_number: str = serial_number
        """str - 初期表示シリアル番号"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - R指定背番号選択コンボボックス"""
        self.cmb_model_name: ttk.Combobox
        """ttk.Combobox - 型番選択コンボボックス"""
        self.ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            予備品ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダおよび縦積み2行構成（1段3列均等伸縮）の背番号Combobox・型番Combobox・
            シリアルEntryを構築・配置し、曖昧検索・展開前候補更新・背番号選択時型番自動補完イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("spare_fields", (1, 1, 1))
        self.cmb_rm_number = self._add_grid_labeled_field(
            frm_fields,
            0,
            "背番号:",
            ttk.Combobox,
        )
        self.cmb_model_name = self._add_grid_labeled_field(
            frm_fields,
            1,
            "型番:",
            ttk.Combobox,
        )
        self.ent_serial = self._add_grid_labeled_field(
            frm_fields,
            2,
            "シリアル:",
            ttk.Entry,
            is_last=True,
        )

        self.cmb_rm_number.set(self._rm_number)
        self.cmb_model_name.set(self._model_name)
        self.ent_serial.insert(0, self._serial_number)

        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_rm_number,
            self.table.get_rm_candidates,
            on_selected=self._on_rm_selected_complement,
        )
        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_model_name,
            self._get_spare_model_candidates,
        )

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に背番号・型番・シリアルを初期状態へクリアします。
        Description:
            背番号コンボボックス・型番コンボボックス・シリアル入力欄を空にし、
            両コンボボックスの候補一覧を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.set("")
        self.cmb_model_name.set("")
        self.ent_serial.delete(0, tk.END)
        self.refresh_candidates()

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            予備品ブロックの入力データを取得します。
        Description:
            背番号・型番・シリアルの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 予備品ブロックデータ辞書（rm_number, model_name, serial_number）。
        """
        return {
            "rm_number": str(self.cmb_rm_number.get()).strip(),
            "model_name": str(self.cmb_model_name.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
        }

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号コンボボックスおよび型番コンボボックスの候補一覧を最新化します。
        Description:
            親テーブルから最新の背番号候補リストおよび統合型番候補リストを取得し、
            両コンボボックスの選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.configure(values=self.table.get_rm_candidates())
        self.cmb_model_name.configure(values=self.table.spare_model_candidates)
    #endregion

    #region Private Methods
    def _get_spare_model_candidates(self) -> list[str]:
        """
        Summary:
            型番コンボボックス用の最新統合候補リストを取得します。
        Description:
            親テーブルが保持している spare_model_candidates を返却します。
        Args:
            なし
        Returns:
            list[str] - 統合型番候補文字列リスト。
        """
        return self.table.spare_model_candidates

    def _on_rm_selected_complement(self) -> None:
        """
        Summary:
            背番号コンボボックスの候補選択後に型番を自動補完します。
        Description:
            選択された背番号に対応する型番をマスタから解決し、空でなければ型番コンボボックスへ自動セットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_rm: str = str(self.cmb_rm_number.get()).strip()
        resolved_model: str = self.table.resolve_model_name(selected_rm)
        if resolved_model:
            self.cmb_model_name.set(resolved_model)
    #endregion
#endregion
