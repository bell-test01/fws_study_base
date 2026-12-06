"""
Summary:
    オンサイト報告保守員情報（階層型：所属・保守員・複数連絡先電話）コンポーネントモジュール。
Description:
    枠付きブロック・直下追加ボタン・「⠿」限定ドラッグ＆ドロップ並び替えを提供する
    FwsViewComponentChatTemplateBlockList および FwsViewComponentChatTemplateDraggableBlockBase を基盤とし、
    親コンテナ FwsViewComponentChatTemplateOnsiteEngineerTable、所属ブロック
    FwsViewComponentChatTemplateOnsiteAffiliationGroup、配下保守員ブロック
    FwsViewComponentChatTemplateOnsiteEngineerRow、および電話番号ブロック
    FwsViewComponentChatTemplateOnsitePhoneRow をトップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.44.0.0
"""
#region imports
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_block_list,
)
#endregion


#region classes
class FwsViewComponentChatTemplateOnsiteEngineerTable(ttk.Frame):
    """
    Summary:
        オンサイト報告保守員情報コンポーネントクラス。
    Description:
        ttk.Frame を継承し、上段の「・所属」ブロックリスト（配下に「・保守員」ブロックリストを内包）および
        下段の「・連絡先（電話）」ブロックリストを一体化した自律型GUIコンポーネントを提供します。
    """

    INDENT_PX: int = 15
    """int - 見出し配下のブロックリスト左インデント幅（ピクセル）"""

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
        self.blk_affiliations: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 所属ブロックリスト"""
        self.blk_phones: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 連絡先（電話）ブロックリスト"""
        self.history_affiliations: list[str] = []
        """list[str] - 履歴登録済み所属名候補リスト"""
        self.history_members: list[dict[str, str]] = []
        """list[dict[str, str]] - 履歴登録済み所属別保守員情報リスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            上段に「・所属」見出しおよび所属ブロックリスト（インデント配置）、
            下段に「・連絡先（電話）」見出しおよび電話番号ブロックリスト（インデント配置）を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        ttk.Label(self, text="・所属", anchor=tk.W).pack(fill=tk.X, pady=0)
        self.blk_affiliations = fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
            self,
            block_factory=self._create_affiliation_block,
            add_button_text="所属追加",
        )
        self.blk_affiliations.build_ui()
        self.blk_affiliations.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(1, 2))

        ttk.Label(self, text="・連絡先（電話）", anchor=tk.W).pack(fill=tk.X, pady=(2, 0))
        self.blk_phones = fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
            self,
            block_factory=self._create_phone_block,
            add_button_text="電話追加",
        )
        self.blk_phones.build_ui()
        self.blk_phones.pack(fill=tk.X, padx=(self.INDENT_PX, 0), pady=(1, 0))

    def set_history_data(self, history_data: dict[str, Any]) -> None:
        """
        Summary:
            過去所属・保守員履歴データを設定・更新します。
        Description:
            内部の history_affiliations および history_members を更新し、
            表示中の全所属ブロックおよび配下保守員ブロックの候補リストへ即座に反映します。
        Args:
            history_data: dict[str, Any] - 履歴データ辞書（affiliations, members）。
        Returns:
            None - 戻り値なし。
        """
        self.history_affiliations = [
            str(name)
            for name in history_data.get("affiliations", [])
            if name
        ]
        self.history_members = [
            {
                "affiliation_name": str(item.get("affiliation_name", "")),
                "engineer_name": str(item.get("engineer_name", "")),
                "furigana": str(item.get("furigana", "")),
            }
            for item in history_data.get("members", [])
            if item.get("engineer_name")
        ]
        for group in self.blk_affiliations.blocks:
            if isinstance(group, FwsViewComponentChatTemplateOnsiteAffiliationGroup):
                group.refresh_candidates()

    def get_affiliation_candidates(self) -> list[str]:
        """
        Summary:
            過去履歴から構築された所属名候補リストを取得します。
        Description:
            現在保持している history_affiliations のコピーを返却します。
        Args:
            なし
        Returns:
            list[str] - 所属名候補文字列リスト。
        """
        return list(self.history_affiliations)

    def get_member_candidates(self, affiliation_name: str) -> list[str]:
        """
        Summary:
            指定所属名に紐づく過去保守員を先頭優先とした保守員名候補リストを取得します。
        Description:
            現在の所属名に紐づく過去保守員名を新しい順で先頭に配置し、
            続けてその他の全保守員履歴を出現順維持・重複除去して並べたリストを返却します。
        Args:
            affiliation_name: str - 優先基準となる所属名。
        Returns:
            list[str] - 優先順・重複除去済みの保守員名候補文字列リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        target_aff: str = affiliation_name.strip()

        if target_aff:
            for item in self.history_members:
                if item["affiliation_name"] == target_aff:
                    engineer_name: str = item["engineer_name"]
                    if engineer_name not in seen:
                        seen.add(engineer_name)
                        candidates.append(engineer_name)

        for item in self.history_members:
            engineer_name = item["engineer_name"]
            if engineer_name not in seen:
                seen.add(engineer_name)
                candidates.append(engineer_name)

        return candidates

    def resolve_member_furigana(self, affiliation_name: str, engineer_name: str) -> str | None:
        """
        Summary:
            指定された所属名・保守員名に対応するフリガナ履歴を解決します。
        Description:
            1. 選択中の所属名および保守員名の組み合わせに一致する履歴があれば、そのフリガナを返却します。
            2. 該当組み合わせがない場合は、全履歴から該当保守員名の最新フリガナを返却します。
            3. いずれにも存在しない場合は None を返却します。
        Args:
            affiliation_name: str - 選択中の所属名。
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        target_aff: str = affiliation_name.strip()
        target_name: str = engineer_name.strip()
        if not target_name:
            return None

        if target_aff:
            for item in self.history_members:
                if item["affiliation_name"] == target_aff and item["engineer_name"] == target_name:
                    return item["furigana"]

        for item in self.history_members:
            if item["engineer_name"] == target_name:
                return item["furigana"]

        return None

    def clear_all(self) -> None:
        """
        Summary:
            所属ブロックリストおよび電話番号ブロックリストを空1ブロック状態へリセットします。
        Description:
            各ブロックリストへ空リストを設定し、初期の空1ブロック状態を再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_affiliations.set_data([])
        self.blk_phones.set_data([])

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            オンサイト報告保守員情報の全入力データを取得します。
        Description:
            電話番号ブロックリストおよび所属ブロックリストの入力データを表示順のまま辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（phone_numbers, affiliations）。
        """
        return {
            "phone_numbers": self.blk_phones.get_data(),
            "affiliations": self.blk_affiliations.get_data(),
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            オンサイト報告保守員情報データを一括設定します。
        Description:
            所属ブロックリストおよび電話番号ブロックリストへデータを反映します。
            空配列の場合は各ブロックリスト側で空1ブロックが補完されます。
        Args:
            data: dict[str, Any] - 設定するオンサイト報告保守員情報辞書（phone_numbers, affiliations）。
        Returns:
            None - 戻り値なし。
        """
        self.blk_affiliations.set_data(data.get("affiliations", []))
        self.blk_phones.set_data(data.get("phone_numbers", []))
    #endregion

    #region Private Methods
    def _create_affiliation_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateOnsiteAffiliationGroup:
        """
        Summary:
            所属ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から所属名および配下保守員リストを取り出し、
            FwsViewComponentChatTemplateOnsiteAffiliationGroup インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 所属ブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateOnsiteAffiliationGroup - 生成された所属ブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateOnsiteAffiliationGroup(
            master=master,
            block_list=block_list,
            table=self,
            affiliation_name=str(data.get("affiliation_name", "")),
            members=data.get("members"),
        )

    def _create_phone_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateOnsitePhoneRow:
        """
        Summary:
            電話番号ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から電話番号文字列を取り出し、
            FwsViewComponentChatTemplateOnsitePhoneRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 電話番号ブロックリスト。
            item_data: Any - 初期電話番号文字列または None。
        Returns:
            FwsViewComponentChatTemplateOnsitePhoneRow - 生成された電話番号ブロック。
        """
        phone_number: str = "" if item_data is None else str(item_data)
        return FwsViewComponentChatTemplateOnsitePhoneRow(
            master=master,
            block_list=block_list,
            table=self,
            phone_number=phone_number,
        )
    #endregion


class FwsViewComponentChatTemplateOnsiteAffiliationGroup(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        オンサイト報告所属ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダ、縦積み2行構成（1列）の所属コンボボックス、
        および配下保守員ブロックリスト（FwsViewComponentChatTemplateBlockList）を内包し、
        自身の入力クリア・データ取得・履歴連動を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        affiliation_name: str = "",
        members: list[dict[str, str]] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親テーブル参照、および初期表示値・配下保守員リストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 所属を管理する親ブロックリスト。
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント。
            affiliation_name: str - 初期表示所属名（デフォルト ""）。
            members: list[dict[str, str]] | None - 配下に初期生成する保守員データ辞書リスト（デフォルト None）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="所属 #", **kwargs)
        self.table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント"""
        self._affiliation_name: str = affiliation_name
        """str - 初期表示所属名"""
        self._members: list[dict[str, str]] = list(members) if members else []
        """list[dict[str, str]] - 配下に初期生成する保守員データ辞書リスト"""
        self.cmb_affiliation: ttk.Combobox
        """ttk.Combobox - 所属名選択コンボボックス"""
        self.blk_members: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 配下保守員ブロックリスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            所属ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダ、縦積み2行構成（1列）の所属コンボボックス、「・保守員」見出し、
            およびインデントされた配下保守員ブロックリストを構築・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("affiliation_fields", (1,))
        self.cmb_affiliation = self._add_grid_labeled_field(
            frm_fields,
            0,
            "所属:",
            ttk.Combobox,
            is_last=True,
        )
        self.cmb_affiliation.set(self._affiliation_name)
        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_affiliation,
            self.table.get_affiliation_candidates,
            on_selected=self.refresh_member_candidates,
            on_key_release=self.refresh_member_candidates,
        )
        self.cmb_affiliation.bind("<FocusOut>", self._on_affiliation_focus_out, add="+")

        ttk.Label(self, text="・保守員", anchor=tk.W).pack(fill=tk.X, pady=(2, 0))
        self.blk_members = (
            fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
                self,
                block_factory=self._create_member_block,
                add_button_text="保守員追加",
            )
        )
        self.blk_members.build_ui(initial_data=self._members)
        self.blk_members.pack(fill=tk.X, padx=(self.table.INDENT_PX, 0), pady=(1, 0))

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に所属名および配下保守員ブロックを初期状態へクリアします。
        Description:
            所属名コンボボックスの入力値を空にして最新候補を再設定し、
            配下の保守員ブロックリストを空1ブロック状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_affiliation.set("")
        self.cmb_affiliation.configure(values=self.table.get_affiliation_candidates())
        self.blk_members.set_data([])

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            所属ブロックおよび配下保守員ブロックリストの入力データを取得します。
        Description:
            所属名（前後空白除去）および配下保守員ブロックリストの get_data() 結果を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 所属ブロックデータ辞書（affiliation_name, members）。
        """
        return {
            "affiliation_name": str(self.cmb_affiliation.get()).strip(),
            "members": self.blk_members.get_data(),
        }

    def get_member_candidates(self) -> list[str]:
        """
        Summary:
            現在の所属名に応じた優先順の保守員名候補リストを取得します。
        Description:
            現在の cmb_affiliation 入力値を基準に親テーブルの get_member_candidates() を呼び出して返却します。
        Args:
            なし
        Returns:
            list[str] - 優先順保守員名候補リスト。
        """
        return self.table.get_member_candidates(str(self.cmb_affiliation.get()).strip())

    def resolve_member_furigana(self, engineer_name: str) -> str | None:
        """
        Summary:
            現在の所属名および指定保守員名に対応するフリガナ履歴を解決します。
        Description:
            現在の cmb_affiliation 入力値と指定保守員名を用いて親テーブルの resolve_member_furigana() を呼び出します。
        Args:
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        return self.table.resolve_member_furigana(
            str(self.cmb_affiliation.get()).strip(),
            engineer_name,
        )

    def refresh_candidates(self) -> None:
        """
        Summary:
            所属名コンボボックスおよび配下全保守員ブロックの候補一覧を最新化します。
        Description:
            親テーブルから最新の所属履歴候補を取得して自身の cmb_affiliation へ反映し、
            続けて配下の全保守員ブロックの候補一覧を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_affiliation.configure(values=self.table.get_affiliation_candidates())
        self.refresh_member_candidates()

    def refresh_member_candidates(self) -> None:
        """
        Summary:
            配下の全保守員ブロックの候補一覧を最新化します。
        Description:
            現在の所属入力値に基づく優先順保守員候補を各保守員ブロックへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.blk_members.blocks:
            if isinstance(row, FwsViewComponentChatTemplateOnsiteEngineerRow):
                row.refresh_engineer_candidates()
    #endregion

    #region Private Methods
    def _create_member_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateOnsiteEngineerRow:
        """
        Summary:
            配下保守員ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から保守員名およびフリガナを取り出し、
            FwsViewComponentChatTemplateOnsiteEngineerRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 配下保守員ブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateOnsiteEngineerRow - 生成された保守員ブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateOnsiteEngineerRow(
            master=master,
            block_list=block_list,
            group=self,
            engineer_name=str(data.get("engineer_name", "")),
            furigana=str(data.get("furigana", "")),
        )

    def _on_affiliation_focus_out(self, _event: tk.Event) -> None:
        """
        Summary:
            所属名コンボボックスのフォーカス喪失時に配下保守員候補を同期します。
        Description:
            確定した所属名に合わせて配下各保守員ブロックの候補一覧を更新します。
        Args:
            _event: tk.Event - フォーカスアウトイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.refresh_member_candidates()
    #endregion


class FwsViewComponentChatTemplateOnsiteEngineerRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        オンサイト報告保守員ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダおよび縦積み2行構成（1段2列均等幅：保守員名Combobox・フリガナEntry）を管理し、
        入力クリア・データ取得・所属優先順履歴候補の曖昧検索・選択時のフリガナ自動補完を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        group: FwsViewComponentChatTemplateOnsiteAffiliationGroup,
        engineer_name: str = "",
        furigana: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親所属グループ、および初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 保守員を管理する親ブロックリスト。
            group: FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属ブロックインスタンス。
            engineer_name: str - 初期表示保守員名（デフォルト ""）。
            furigana: str - 初期表示フリガナ（デフォルト ""）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="保守員 #", **kwargs)
        self.group: FwsViewComponentChatTemplateOnsiteAffiliationGroup = group
        """FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属ブロックインスタンス"""
        self._engineer_name: str = engineer_name
        """str - 初期表示保守員名"""
        self._furigana: str = furigana
        """str - 初期表示フリガナ"""
        self.cmb_engineer_name: ttk.Combobox
        """ttk.Combobox - 保守員名選択コンボボックス"""
        self.ent_furigana: ttk.Entry
        """ttk.Entry - フリガナ入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            保守員ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダおよび縦積み2行構成（1段2列均等伸縮）の保守員名Combobox・フリガナEntryを構築・配置し、
            曖昧検索・展開前候補更新・選択時フリガナ自動補完イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("engineer_fields", (1, 1))
        self.cmb_engineer_name = self._add_grid_labeled_field(
            frm_fields,
            0,
            "保守員名:",
            ttk.Combobox,
        )
        self.ent_furigana = self._add_grid_labeled_field(
            frm_fields,
            1,
            "フリガナ:",
            ttk.Entry,
            is_last=True,
        )
        self.cmb_engineer_name.set(self._engineer_name)
        self.ent_furigana.insert(0, self._furigana)

        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_engineer_name,
            self.group.get_member_candidates,
            on_selected=self._on_engineer_selected_complement,
        )

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に保守員名およびフリガナを初期状態へクリアします。
        Description:
            保守員名コンボボックスの入力値を空にして最新候補を再設定し、
            フリガナ入力欄を空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name.set("")
        self.cmb_engineer_name.configure(values=self.group.get_member_candidates())
        self.ent_furigana.delete(0, tk.END)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            保守員ブロックの入力データを取得します。
        Description:
            保守員名およびフリガナの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 保守員ブロックデータ辞書（engineer_name, furigana）。
        """
        return {
            "engineer_name": str(self.cmb_engineer_name.get()).strip(),
            "furigana": str(self.ent_furigana.get()).strip(),
        }

    def refresh_engineer_candidates(self) -> None:
        """
        Summary:
            保守員名コンボボックスの候補一覧を最新化します。
        Description:
            親所属ブロックの get_member_candidates() から最新の優先順履歴候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name.configure(values=self.group.get_member_candidates())
    #endregion

    #region Private Methods
    def _on_engineer_selected_complement(self) -> None:
        """
        Summary:
            保守員名コンボボックスの候補選択後にフリガナを自動補完します。
        Description:
            選択された保守員名に対応する履歴情報からフリガナを解決し、
            該当値が存在する場合に ent_furigana へ自動セットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_name: str = str(self.cmb_engineer_name.get()).strip()
        furigana: str | None = self.group.resolve_member_furigana(selected_name)
        if furigana is not None:
            self.ent_furigana.delete(0, tk.END)
            self.ent_furigana.insert(0, furigana)
    #endregion


class FwsViewComponentChatTemplateOnsitePhoneRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        オンサイト報告連絡先（電話）ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダおよび縦積み2行構成（1列）の電話番号Entryを管理し、
        入力クリアおよびデータ取得を行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        phone_number: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親テーブル、および初期表示電話番号を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 電話番号を管理する親ブロックリスト。
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント。
            phone_number: str - 初期表示電話番号（デフォルト ""）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="電話番号 #", **kwargs)
        self.table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント"""
        self._phone_number: str = phone_number
        """str - 初期表示電話番号"""
        self.ent_phone_number: ttk.Entry
        """ttk.Entry - 電話番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            電話番号ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダおよび縦積み2行構成（1列）の電話番号Entryを構築・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("phone_fields", (1,))
        self.ent_phone_number = self._add_grid_labeled_field(
            frm_fields,
            0,
            "電話番号:",
            ttk.Entry,
            is_last=True,
        )
        self.ent_phone_number.insert(0, self._phone_number)

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に電話番号入力値を初期状態へクリアします。
        Description:
            電話番号入力欄の内容を空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_phone_number.delete(0, tk.END)

    def get_data(self) -> str:
        """
        Summary:
            電話番号ブロックの入力データを取得します。
        Description:
            電話番号入力値の前後の空白を除去して文字列で返却します。
        Args:
            なし
        Returns:
            str - 入力された電話番号文字列。
        """
        return str(self.ent_phone_number.get()).strip()
    #endregion
#endregion
