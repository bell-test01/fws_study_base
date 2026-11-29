"""
Summary:
    オンサイト報告保守員情報（階層型：所属・保守員・複数連絡先電話）コンポーネントモジュール。
Description:
    所属グループの追加・削除、配下保守員行の追加・削除、および複数行の連絡先電話番号入力を提供する
    FwsViewComponentChatTemplateOnsiteEngineerTable、所属単位のグリッド配置コンテナ
    FwsViewComponentChatTemplateOnsiteAffiliationGroup、保守員明細行
    FwsViewComponentChatTemplateOnsiteEngineerRow、および電話番号明細行
    FwsViewComponentChatTemplateOnsitePhoneRow をトップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion

#region classes
class FwsViewComponentChatTemplateOnsiteEngineerTable(ttk.Frame):
    """
    Summary:
        オンサイト報告保守員情報テーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、上段の所属テーブルコンテナ（3列グリッド構成）および
        下段の連絡先（電話）LabelFrame（3列グリッド構成）を一体化した自律型GUIコンポーネントを提供します。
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
        self.frm_rows: ttk.Frame
        """ttk.Frame - 所属テーブル配置コンテナフレーム"""
        self.btn_add_affiliation: ttk.Button
        """ttk.Button - 所属追加ボタン"""
        self.frm_contacts: ttk.LabelFrame
        """ttk.LabelFrame - 連絡先（電話）配置コンテナフレーム"""
        self.btn_add_phone: ttk.Button
        """ttk.Button - 電話追加ボタン"""
        self.groups: list[FwsViewComponentChatTemplateOnsiteAffiliationGroup] = []
        """list[FwsViewComponentChatTemplateOnsiteAffiliationGroup] - 所属グループインスタンス保持リスト"""
        self.phone_rows: list[FwsViewComponentChatTemplateOnsitePhoneRow] = []
        """list[FwsViewComponentChatTemplateOnsitePhoneRow] - 電話番号明細行インスタンス保持リスト"""
        self.history_affiliations: list[str] = []
        """list[str] - 履歴登録済み所属名候補リスト"""
        self.history_members: list[dict[str, str]] = []
        """list[dict[str, str]] - 履歴登録済み所属別保守員情報リスト"""
        self._row_counter: int = 1
        """int - 所属グリッド行番号カウンタ"""
        self._phone_row_counter: int = 1
        """int - 電話番号グリッド行番号カウンタ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            上段に所属テーブルコンテナ（3列構成、Row 0 ヘッダー付き）、
            下段に連絡先（電話）LabelFrame（3列構成、Row 0 ヘッダー付き）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. 上段: 所属テーブルコンテナ（3列構成）
        self.frm_rows = ttk.Frame(self)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=0)
        self.frm_rows.columnconfigure(1, weight=1)
        self.frm_rows.columnconfigure(2, weight=0)

        self.btn_add_affiliation = ttk.Button(
            self.frm_rows,
            text="所属追加",
            width=10,
            command=self.add_affiliation_group,
        )
        self.btn_add_affiliation.grid(row=0, column=0, padx=2, pady=(0, 4))
        lbl_hdr_affiliation: ttk.Label = ttk.Label(self.frm_rows, text="所属", anchor=tk.W)
        lbl_hdr_affiliation.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_aff_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_aff_action.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))

        # 2. 下段: 連絡先（電話）フレーム（3列構成）
        self.frm_contacts = ttk.LabelFrame(self, text="連絡先（電話）", padding=4)
        self.frm_contacts.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(4, 2))
        self.frm_contacts.columnconfigure(0, weight=0)
        self.frm_contacts.columnconfigure(1, weight=1)
        self.frm_contacts.columnconfigure(2, weight=0)

        self.btn_add_phone = ttk.Button(
            self.frm_contacts,
            text="電話追加",
            width=10,
            command=self.add_phone_row,
        )
        self.btn_add_phone.grid(row=0, column=0, padx=(0, 4), pady=(0, 4))
        lbl_hdr_phone: ttk.Label = ttk.Label(self.frm_contacts, text="電話番号", anchor=tk.W)
        lbl_hdr_phone.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_phone_action: ttk.Label = ttk.Label(self.frm_contacts, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_phone_action.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))

    def set_history_data(self, history_data: dict[str, Any]) -> None:
        """
        Summary:
            過去所属・保守員履歴データを設定・更新します。
        Description:
            内部の history_affiliations および history_members を更新し、
            表示中の全所属グループおよび配下保守員行の候補リストへ即座に反映します。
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
        for group in self.groups:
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

    def add_affiliation_group(
        self,
        affiliation_name: str = "",
        members: list[dict[str, str]] | None = None,
    ) -> FwsViewComponentChatTemplateOnsiteAffiliationGroup:
        """
        Summary:
            所属グループを1件追加します。
        Description:
            FwsViewComponentChatTemplateOnsiteAffiliationGroup インスタンスを生成して所属テーブルグリッドに配置し、
            行番号カウンタを2加算して所属グループリストへ登録し、そのインスタンスを返却します。
        Args:
            affiliation_name: str - 初期表示所属名（デフォルト ""）。
            members: list[dict[str, str]] | None - 配下に初期生成する保守員データ辞書リスト（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsiteAffiliationGroup - 生成された所属グループインスタンス。
        """
        group: FwsViewComponentChatTemplateOnsiteAffiliationGroup = (
            FwsViewComponentChatTemplateOnsiteAffiliationGroup(
                table=self,
                current_row=self._row_counter,
                affiliation_name=affiliation_name,
                members=members,
            )
        )
        group.build_ui()
        self._row_counter += 2
        self.groups.append(group)
        return group

    def add_phone_row(
        self,
        phone_number: str = "",
    ) -> FwsViewComponentChatTemplateOnsitePhoneRow:
        """
        Summary:
            電話番号明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateOnsitePhoneRow インスタンスを生成して連絡先（電話）グリッドに配置し、
            行番号カウンタを1加算して電話番号明細行リストへ登録し、そのインスタンスを返却します。
        Args:
            phone_number: str - 初期表示電話番号（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplateOnsitePhoneRow - 生成された電話番号明細行インスタンス。
        """
        phone_row: FwsViewComponentChatTemplateOnsitePhoneRow = FwsViewComponentChatTemplateOnsitePhoneRow(
            table=self,
            current_row=self._phone_row_counter,
            phone_number=phone_number,
        )
        phone_row.build_ui()
        self._phone_row_counter += 1
        self.phone_rows.append(phone_row)
        return phone_row

    def clear_all(self) -> None:
        """
        Summary:
            所属グループおよび電話番号明細行をすべてクリアします。
        Description:
            登録されている全所属グループおよび全電話番号明細行の delete メソッドを呼び出してウィジェットを破棄し、
            各保持リストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for group in list(self.groups):
            group.delete()
        self.groups.clear()
        for phone_row in list(self.phone_rows):
            phone_row.delete()
        self.phone_rows.clear()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            オンサイト報告保守員情報の全入力データを取得します。
        Description:
            電話番号明細行リストおよび全所属グループの入力データを辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（phone_numbers, affiliations）。
        """
        return {
            "phone_numbers": [row.get_data() for row in self.phone_rows],
            "affiliations": [group.get_data() for group in self.groups],
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            オンサイト報告保守員情報データを一括設定します。
        Description:
            現在の全入力内容をクリアした上で、電話番号明細行および所属グループ・配下保守員行を再生成します。
            データがない項目は0行状態で表示します。
        Args:
            data: dict[str, Any] - 設定するオンサイト報告保守員情報辞書（phone_numbers, affiliations）。
        Returns:
            None - 戻り値なし。
        """
        self.clear_all()
        for phone in data.get("phone_numbers", []):
            self.add_phone_row(str(phone))
        for aff in data.get("affiliations", []):
            self.add_affiliation_group(
                affiliation_name=str(aff.get("affiliation_name", "")),
                members=aff.get("members", []),
            )

    def filter_combobox(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
        """
        Summary:
            指定コンボボックスの選択肢を現在の入力文字列で曖昧検索（部分一致）絞り込みします。
        Description:
            入力文字列の前後の空白を除去して小文字化し、候補リストから大文字小文字を無視した部分一致で
            絞り込んだ結果をコンボボックスの選択肢（values）へ設定します。
        Args:
            combobox: ttk.Combobox - 絞り込み対象のコンボボックス。
            candidates: list[str] - 絞り込み元の全候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        norm_key: str = str(combobox.get()).strip().lower()
        filtered: list[str] = [item for item in candidates if norm_key in item.lower()]
        combobox.configure(values=filtered)

    def refresh_dropdown_values(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
        """
        Summary:
            指定コンボボックスの選択肢を最新候補または部分一致絞り込み結果で更新します。
        Description:
            入力値が候補と完全一致する場合は最新の全候補を、それ以外は部分一致で絞り込んだ候補を設定します。
        Args:
            combobox: ttk.Combobox - 更新対象のコンボボックス。
            candidates: list[str] - 最新の全候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        current_text: str = str(combobox.get()).strip()
        if current_text in candidates:
            combobox.configure(values=candidates)
        else:
            self.filter_combobox(combobox, candidates)
    #endregion


class FwsViewComponentChatTemplateOnsiteAffiliationGroup:
    """
    Summary:
        オンサイト報告所属グループクラス。
    Description:
        親テーブルのグリッドへ直接配置される所属コンボボックス・削除ボタン、および2行目に配置される
        保守員 LabelFrame（保守員追加ボタン・4列明細テーブル）を管理し、
        自身の破棄や履歴連動を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        current_row: int,
        affiliation_name: str = "",
        members: list[dict[str, str]] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブルおよび初期表示値・配下保守員リストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の先頭行番号。
            affiliation_name: str - 初期表示所属名（デフォルト ""）。
            members: list[dict[str, str]] | None - 配下に初期生成する保守員データ辞書リスト（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド先頭行番号"""
        self._affiliation_name: str = affiliation_name
        """str - 初期表示所属名"""
        self._members: list[dict[str, str]] = list(members) if members else []
        """list[dict[str, str]] - 配下に初期生成する保守員データ辞書リスト"""
        self.cmb_affiliation: ttk.Combobox
        """ttk.Combobox - 所属名選択コンボボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 所属グループ削除ボタン"""
        self.frm_members: ttk.LabelFrame
        """ttk.LabelFrame - 配下保守員エリアフレーム"""
        self.btn_add_member: ttk.Button
        """ttk.Button - 保守員追加ボタン"""
        self.rows: list[FwsViewComponentChatTemplateOnsiteEngineerRow] = []
        """list[FwsViewComponentChatTemplateOnsiteEngineerRow] - 配下保守員明細行リスト"""
        self._row_counter: int = 1
        """int - 配下明細グリッド行番号カウンタ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            所属グループのUIを構築・配置します。
        Description:
            所属ヘッダー行（column 1〜2）および2行目の配下保守員 LabelFrame（column 1〜2 跨ぎ）を
            親テーブルのグリッドへ2行単位で配置・初期化し、初期保守員データがあれば配下行を生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_affiliation = ttk.Combobox(
            self.table.frm_rows,
            values=self.table.get_affiliation_candidates(),
            postcommand=self._on_affiliation_postcommand,
        )
        self.btn_delete = ttk.Button(
            self.table.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.cmb_affiliation.set(self._affiliation_name)
        self.cmb_affiliation.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)

        self._create_members_area()

        for member in self._members:
            self.add_row(
                engineer_name=str(member.get("engineer_name", "")),
                furigana=str(member.get("furigana", "")),
            )

        self.cmb_affiliation.bind("<KeyRelease>", self._on_affiliation_key_release)
        self.cmb_affiliation.bind("<<ComboboxSelected>>", self._on_affiliation_selected)
        self.cmb_affiliation.bind("<Button-1>", self._on_affiliation_button_press)
        self.cmb_affiliation.bind("<FocusOut>", self._on_affiliation_focus_out)

    def delete(self) -> None:
        """
        Summary:
            所属グループおよび配下明細行をすべて破棄します。
        Description:
            配下の全明細行をクリアした上で自身の各ウィジェット（frm_members、cmb_affiliation、btn_delete）を破棄し、
            親テーブルの groups リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in list(self.rows):
            row.delete()
        self.rows.clear()
        self.frm_members.destroy()
        self.cmb_affiliation.destroy()
        self.btn_delete.destroy()
        if self in self.table.groups:
            self.table.groups.remove(self)

    def add_row(
        self,
        engineer_name: str = "",
        furigana: str = "",
    ) -> FwsViewComponentChatTemplateOnsiteEngineerRow:
        """
        Summary:
            配下に保守員明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateOnsiteEngineerRow インスタンスを生成して保守員グリッドへ配置し、
            rows リストへ登録してそのインスタンスを返却します。
        Args:
            engineer_name: str - 初期表示保守員名（デフォルト ""）。
            furigana: str - 初期表示フリガナ（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplateOnsiteEngineerRow - 生成された保守員明細行インスタンス。
        """
        row: FwsViewComponentChatTemplateOnsiteEngineerRow = FwsViewComponentChatTemplateOnsiteEngineerRow(
            group=self,
            current_row=self._row_counter,
            engineer_name=engineer_name,
            furigana=furigana,
        )
        row.build_ui()
        self._row_counter += 1
        self.rows.append(row)
        return row

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            所属グループおよび配下保守員行の入力データを取得します。
        Description:
            所属名および配下各保守員行の get_data() 結果を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 所属グループデータ辞書（affiliation_name, members）。
        """
        return {
            "affiliation_name": str(self.cmb_affiliation.get()).strip(),
            "members": [row.get_data() for row in self.rows],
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
            所属名コンボボックスおよび配下全保守員行の候補一覧を最新化します。
        Description:
            親テーブルから最新の所属履歴候補を取得して自身の cmb_affiliation へ反映し、
            続けて配下の全保守員行の候補一覧を最新化します。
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
            配下の全保守員行の候補一覧を最新化します。
        Description:
            現在の所属入力値に基づく優先順保守員候補を各保守員行へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_engineer_candidates()
    #endregion

    #region Private Methods
    def _create_members_area(self) -> None:
        """
        Summary:
            所属行直下の配下保守員エリアを構築・配置します。
        Description:
            ttk.LabelFrame（frm_members）を2行目（column 1〜2）に配置し、
            4列構成（保守員追加ボタン列、保守員名、フリガナ、操作）のヘッダー行を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_members = ttk.LabelFrame(
            self.table.frm_rows,
            text="保守員",
            padding=4,
        )
        self.frm_members.grid(
            row=self.current_row + 1,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=2,
            pady=(2, 8),
        )
        uniform_group: str = f"onsite_member_cols_{self.current_row}"
        self.frm_members.columnconfigure(0, weight=0)
        self.frm_members.columnconfigure(1, weight=3, uniform=uniform_group)
        self.frm_members.columnconfigure(2, weight=3, uniform=uniform_group)
        self.frm_members.columnconfigure(3, weight=0)

        self.btn_add_member = ttk.Button(
            self.frm_members,
            text="保守員追加",
            width=10,
            command=self.add_row,
        )
        self.btn_add_member.grid(row=0, column=0, padx=(0, 4), pady=(0, 4))
        lbl_hdr_name: ttk.Label = ttk.Label(self.frm_members, text="保守員名", anchor=tk.W)
        lbl_hdr_name.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_furigana: ttk.Label = ttk.Label(self.frm_members, text="フリガナ", anchor=tk.W)
        lbl_hdr_furigana.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_members, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))

    def _on_affiliation_postcommand(self) -> None:
        """
        Summary:
            所属名コンボボックスのドロップダウン展開前処理を行います。
        Description:
            最新の所属履歴候補リストを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.table.refresh_dropdown_values(
            self.cmb_affiliation,
            self.table.get_affiliation_candidates(),
        )

    def _on_affiliation_button_press(self, event: tk.Event) -> None:
        """
        Summary:
            所属名コンボボックスのクリック時に最新の所属履歴候補リストを反映します。
        Description:
            ドロップダウン展開や入力欄クリック時に、最新の所属履歴候補リストを設定します。
        Args:
            event: tk.Event - マウスボタン押下イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.table.refresh_dropdown_values(
            self.cmb_affiliation,
            self.table.get_affiliation_candidates(),
        )

    def _on_affiliation_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            所属名コンボボックスのキー入力時に候補を曖昧検索で絞り込み、配下保守員候補も同期します。
        Description:
            最新の所属履歴候補リストから大文字小文字を無視した部分一致で候補を絞り込み、
            配下の保守員コンボボックス候補を現在の所属に合わせて更新します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.table.filter_combobox(
            self.cmb_affiliation,
            self.table.get_affiliation_candidates(),
        )
        self.refresh_member_candidates()

    def _on_affiliation_selected(self, event: tk.Event) -> None:
        """
        Summary:
            所属名コンボボックスの候補選択後に全候補へ復元し、配下保守員候補を優先順へ同期します。
        Description:
            所属コンボボックスの選択肢を最新の全候補へ復元し、配下各保守員行の候補一覧を更新します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_affiliation.configure(values=self.table.get_affiliation_candidates())
        self.refresh_member_candidates()

    def _on_affiliation_focus_out(self, event: tk.Event) -> None:
        """
        Summary:
            所属名コンボボックスのフォーカス喪失時に配下保守員候補を同期します。
        Description:
            確定した所属名に合わせて配下各保守員行の候補一覧を更新します。
        Args:
            event: tk.Event - フォーカスアウトイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.refresh_member_candidates()
    #endregion


class FwsViewComponentChatTemplateOnsiteEngineerRow:
    """
    Summary:
        オンサイト報告保守員明細行クラス。
    Description:
        所属グループ内の1行分のウィジェット（保守員名Combobox、フリガナEntry、削除Button）を
        column 1〜3 に配置して管理し、データの取得、所属優先順履歴候補の曖昧検索・動的更新、
        選択時のフリガナ自動補完、および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        group: FwsViewComponentChatTemplateOnsiteAffiliationGroup,
        current_row: int,
        engineer_name: str = "",
        furigana: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親所属グループ、配置行番号、および初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            group: FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属グループインスタンス。
            current_row: int - グリッド配置先の行番号。
            engineer_name: str - 初期表示保守員名（デフォルト ""）。
            furigana: str - 初期表示フリガナ（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.group: FwsViewComponentChatTemplateOnsiteAffiliationGroup = group
        """FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属グループインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self._engineer_name: str = engineer_name
        """str - 初期表示保守員名"""
        self._furigana: str = furigana
        """str - 初期表示フリガナ"""
        self.cmb_engineer_name: ttk.Combobox
        """ttk.Combobox - 保守員名選択コンボボックス"""
        self.ent_furigana: ttk.Entry
        """ttk.Entry - フリガナ入力テキストボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 明細行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            保守員明細行のUIを構築・配置します。
        Description:
            1行分のウィジェットを生成・初期化し、親所属グループの frm_members グリッド行（column 1〜3）に配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name = ttk.Combobox(
            self.group.frm_members,
            width=1,
            values=self.group.get_member_candidates(),
            postcommand=self._on_engineer_postcommand,
        )
        self.ent_furigana = ttk.Entry(self.group.frm_members, width=1)
        self.btn_delete = ttk.Button(
            self.group.frm_members,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.cmb_engineer_name.set(self._engineer_name)
        self.ent_furigana.insert(0, self._furigana)

        self.cmb_engineer_name.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_furigana.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)

        self.cmb_engineer_name.bind("<KeyRelease>", self._on_engineer_key_release)
        self.cmb_engineer_name.bind("<<ComboboxSelected>>", self._on_engineer_selected)
        self.cmb_engineer_name.bind("<Button-1>", self._on_engineer_button_press)

    def delete(self) -> None:
        """
        Summary:
            明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親所属グループの rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name.destroy()
        self.ent_furigana.destroy()
        self.btn_delete.destroy()
        if self in self.group.rows:
            self.group.rows.remove(self)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の入力データを取得します。
        Description:
            保守員名およびフリガナの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 明細行データ辞書（engineer_name, furigana）。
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
            親所属グループの get_member_candidates() から最新の優先順履歴候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name.configure(values=self.group.get_member_candidates())
    #endregion

    #region Private Methods
    def _on_engineer_postcommand(self) -> None:
        """
        Summary:
            保守員名コンボボックスのドロップダウン展開前処理を行います。
        Description:
            最新の優先順保守員履歴候補リストを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.group.table.refresh_dropdown_values(
            self.cmb_engineer_name,
            self.group.get_member_candidates(),
        )

    def _on_engineer_button_press(self, event: tk.Event) -> None:
        """
        Summary:
            保守員名コンボボックスのクリック時に最新の候補リストを反映します。
        Description:
            ドロップダウン展開や入力欄クリック時に、最新の優先順保守員履歴候補リストを設定します。
        Args:
            event: tk.Event - マウスボタン押下イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.group.table.refresh_dropdown_values(
            self.cmb_engineer_name,
            self.group.get_member_candidates(),
        )

    def _on_engineer_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            保守員名コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            最新の優先順履歴候補リストから大文字小文字を無視した部分一致で候補を絞り込んで選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.group.table.filter_combobox(
            self.cmb_engineer_name,
            self.group.get_member_candidates(),
        )

    def _on_engineer_selected(self, event: tk.Event) -> None:
        """
        Summary:
            保守員名コンボボックスの候補選択後に全候補へ復元し、フリガナを自動補完します。
        Description:
            選択肢を最新の優先順全候補へ復元した上で、選択された保守員名に対応する履歴情報から
            フリガナのみを ent_furigana へ自動セットします。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_engineer_name.configure(values=self.group.get_member_candidates())
        selected_name: str = str(self.cmb_engineer_name.get()).strip()
        furigana: str | None = self.group.resolve_member_furigana(selected_name)
        if furigana is not None:
            self.ent_furigana.delete(0, tk.END)
            self.ent_furigana.insert(0, furigana)
    #endregion


class FwsViewComponentChatTemplateOnsitePhoneRow:
    """
    Summary:
        オンサイト報告連絡先（電話）明細行クラス。
    Description:
        親テーブルの連絡先（電話）フレーム内の1行分のウィジェット（電話番号Entry、削除Button）を
        column 1〜2 に配置して管理し、データの取得および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        current_row: int,
        phone_number: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブル、配置行番号、および初期表示電話番号を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の行番号。
            phone_number: str - 初期表示電話番号（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self._phone_number: str = phone_number
        """str - 初期表示電話番号"""
        self.ent_phone_number: ttk.Entry
        """ttk.Entry - 電話番号入力テキストボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 電話番号明細行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            電話番号明細行のUIを構築・配置します。
        Description:
            1行分の電話番号入力ウィジェットおよび削除ボタンを生成・初期化し、
            親テーブルの frm_contacts グリッド行（column 1〜2）に配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_phone_number = ttk.Entry(self.table.frm_contacts)
        self.btn_delete = ttk.Button(
            self.table.frm_contacts,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.ent_phone_number.insert(0, self._phone_number)
        self.ent_phone_number.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)

    def delete(self) -> None:
        """
        Summary:
            電話番号明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親テーブルの phone_rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_phone_number.destroy()
        self.btn_delete.destroy()
        if self in self.table.phone_rows:
            self.table.phone_rows.remove(self)

    def get_data(self) -> str:
        """
        Summary:
            電話番号明細行の入力データを取得します。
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
