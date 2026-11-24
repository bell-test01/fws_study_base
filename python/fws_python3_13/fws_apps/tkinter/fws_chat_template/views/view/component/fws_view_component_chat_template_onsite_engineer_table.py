"""
Summary:
    オンサイト報告保守員情報（階層型：所属・保守員・共通電話）コンポーネントモジュール。
Description:
    所属ブロックの追加・削除、配下保守員行の追加・削除、および共通電話番号入力を提供する
    FwsViewComponentChatTemplateOnsiteEngineerTable、所属単位のコンテナ FwsViewComponentChatTemplateOnsiteAffiliationGroup、
    および保守員明細行 FwsViewComponentChatTemplateOnsiteEngineerRow をトップダウン順で定義します。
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
        ttk.Frame を継承し、上部ツールバー（所属追加ボタン）、所属ブロックコンテナ、
        および共通電話番号入力欄を一体化した自律型GUIコンポーネントを提供します。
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
            オンサイト報告保守員情報コンポーネントの各ウィジェット（ツールバー、所属コンテナ、共通電話欄）を初期化します。
            初期表示状態では所属ブロックは0件です。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.btn_add_affiliation: ttk.Button
        """ttk.Button - 所属追加ボタン"""
        self.frm_groups: ttk.Frame
        """ttk.Frame - 所属ブロック配置コンテナフレーム"""
        self.ent_phone_number: ttk.Entry
        """ttk.Entry - 共通電話番号入力テキストボックス"""
        self.groups: list[FwsViewComponentChatTemplateOnsiteAffiliationGroup] = []
        """list[FwsViewComponentChatTemplateOnsiteAffiliationGroup] - 所属ブロックインスタンス保持リスト"""
        self.history_affiliations: list[str] = []
        """list[str] - 履歴登録済み所属名候補リスト"""
        self.history_members: list[dict[str, str]] = []
        """list[dict[str, str]] - 履歴登録済み所属別保守員情報リスト"""

        self._init_layout()

    def _init_layout(self) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            上部ツールバー（所属追加）、セパレーター、所属ブロックコンテナ、セパレーター、
            および共通「電話」欄を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. 上部ツールバー（所属追加ボタン）
        frm_toolbar: ttk.Frame = ttk.Frame(self)
        frm_toolbar.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 4))
        self.btn_add_affiliation = ttk.Button(
            frm_toolbar,
            text="所属追加",
            width=10,
            command=self.add_affiliation_group,
        )
        self.btn_add_affiliation.pack(side=tk.LEFT)

        # 2. セパレーター
        sep_top: ttk.Separator = ttk.Separator(self, orient=tk.HORIZONTAL)
        sep_top.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 6))

        # 3. 所属ブロック配置コンテナ
        self.frm_groups = ttk.Frame(self)
        self.frm_groups.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        # 4. セパレーター
        sep_phone: ttk.Separator = ttk.Separator(self, orient=tk.HORIZONTAL)
        sep_phone.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(6, 4))

        # 5. 共通「電話」欄
        frm_phone: ttk.Frame = ttk.Frame(self)
        frm_phone.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 4))
        lbl_phone: ttk.Label = ttk.Label(frm_phone, text="電話", anchor=tk.W)
        lbl_phone.pack(side=tk.TOP, anchor=tk.W, pady=(0, 2))
        self.ent_phone_number = ttk.Entry(frm_phone)
        self.ent_phone_number.pack(side=tk.TOP, fill=tk.X)
    #endregion

    #region Public Methods
    def set_history_data(self, history_data: dict[str, Any]) -> None:
        """
        Summary:
            過去所属・保守員履歴データを設定・更新します。
        Description:
            内部の history_affiliations および history_members を更新し、
            表示中の全所属ブロックおよび配下保守員行の候補リストへ即座に反映します。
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
            所属ブロックを1件追加します。
        Description:
            FwsViewComponentChatTemplateOnsiteAffiliationGroup インスタンスを生成してコンテナに配置し、
            所属ブロックリストへ登録してそのインスタンスを返却します。
        Args:
            affiliation_name: str - 初期表示所属名（デフォルト ""）。
            members: list[dict[str, str]] | None - 配下に初期生成する保守員データ辞書リスト（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsiteAffiliationGroup - 生成された所属ブロックインスタンス。
        """
        group: FwsViewComponentChatTemplateOnsiteAffiliationGroup = (
            FwsViewComponentChatTemplateOnsiteAffiliationGroup(
                table=self,
                affiliation_name=affiliation_name,
                members=members,
            )
        )
        group.pack(side=tk.TOP, fill=tk.X, pady=(2, 6))
        self.groups.append(group)
        return group

    def clear_all(self) -> None:
        """
        Summary:
            所属ブロックおよび共通電話番号をすべてクリアします。
        Description:
            登録されている全所属ブロックの delete メソッドを呼び出してウィジェットを破棄し、
            共通電話番号入力欄を空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for group in list(self.groups):
            group.delete()
        self.groups.clear()
        self.frm_groups.configure(height=1)
        self.ent_phone_number.delete(0, tk.END)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            オンサイト報告保守員情報の全入力データを取得します。
        Description:
            共通電話番号および全所属ブロックの入力データを階層辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（phone_number, affiliations）。
        """
        return {
            "phone_number": str(self.ent_phone_number.get()).strip(),
            "affiliations": [group.get_data() for group in self.groups],
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            オンサイト報告保守員情報データを一括設定します。
        Description:
            現在の全入力内容をクリアした上で共通電話番号を設定し、所属データがある場合は各所属ブロック・配下保守員行を再生成します。
            所属データが空の場合は0件状態で表示します。
        Args:
            data: dict[str, Any] - 設定するオンサイト報告保守員情報辞書（phone_number, affiliations）。
        Returns:
            None - 戻り値なし。
        """
        self.clear_all()
        self.ent_phone_number.insert(0, str(data.get("phone_number", "")))
        affiliations: list[dict[str, Any]] = list(data.get("affiliations", []))
        for aff in affiliations:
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


class FwsViewComponentChatTemplateOnsiteAffiliationGroup(ttk.Frame):
    """
    Summary:
        オンサイト報告所属ブロックコンポーネントクラス。
    Description:
        1つの所属（所属ラベル・所属コンボボックス・削除ボタン）と、1段インデント下げた枠線付き配下コンテナ内の
        保守員追加ボタン・明細テーブル（保守員名・フリガナヘッダーおよび各行の入力欄・削除ボタン）を管理し、
        自身の破棄や履歴連動を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        affiliation_name: str = "",
        members: list[dict[str, str]] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            所属ヘッダー行および1段インデントされた配下保守員エリアを生成・初期化します。
            members が None の場合はデフォルトで保守員明細行を1行生成し、リストが渡された場合はその内容どおりに行を生成します。
        Args:
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス。
            affiliation_name: str - 初期表示所属名（デフォルト ""）。
            members: list[dict[str, str]] | None - 配下に初期生成する保守員データ辞書リスト（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(table.frm_groups)
        self.table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 所属する親テーブルインスタンス"""
        self.cmb_affiliation: ttk.Combobox
        """ttk.Combobox - 所属名選択コンボボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 所属ブロック削除ボタン"""
        self.btn_add_member: ttk.Button
        """ttk.Button - 保守員追加ボタン"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 配下保守員明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplateOnsiteEngineerRow] = []
        """list[FwsViewComponentChatTemplateOnsiteEngineerRow] - 配下保守員明細行リスト"""
        self._row_counter: int = 1
        """int - 配下明細グリッド行番号カウンタ"""

        self._init_layout(affiliation_name)

        if members is None:
            self.add_row()
        else:
            for member in members:
                self.add_row(
                    engineer_name=str(member.get("engineer_name", "")),
                    furigana=str(member.get("furigana", "")),
                )

    def _init_layout(self, affiliation_name: str) -> None:
        """
        Summary:
            所属ブロック内部レイアウトの初期化を行います。
        Description:
            親行（所属ラベル＋所属コンボボックス＋削除ボタン）と、
            1段インデントされた枠線付き配下コンテナ（保守員追加ボタン＋セパレーター＋明細テーブルヘッダー「保守員名」「フリガナ」）を構築します。
        Args:
            affiliation_name: str - 初期表示所属名。
        Returns:
            None - 戻り値なし。
        """
        # 親行: 所属ラベル + 所属Combobox + 削除ボタン
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.pack(side=tk.TOP, fill=tk.X)
        frm_header.columnconfigure(0, weight=0)
        frm_header.columnconfigure(1, weight=1)
        frm_header.columnconfigure(2, weight=0)

        lbl_affiliation: ttk.Label = ttk.Label(frm_header, text="所属", anchor=tk.W)
        lbl_affiliation.grid(row=0, column=0, sticky="w", padx=(2, 6), pady=2)

        self.cmb_affiliation = ttk.Combobox(
            frm_header,
            values=self.table.get_affiliation_candidates(),
            postcommand=self._on_affiliation_postcommand,
        )
        self.cmb_affiliation.set(affiliation_name)
        self.cmb_affiliation.grid(row=0, column=1, sticky="ew", padx=2, pady=2)

        self.btn_delete = ttk.Button(
            frm_header,
            text="削除",
            width=6,
            command=self.delete,
        )
        self.btn_delete.grid(row=0, column=2, sticky="e", padx=2, pady=2)

        self.cmb_affiliation.bind("<KeyRelease>", self._on_affiliation_key_release)
        self.cmb_affiliation.bind("<<ComboboxSelected>>", self._on_affiliation_selected)
        self.cmb_affiliation.bind("<Button-1>", self._on_affiliation_button_press)
        self.cmb_affiliation.bind("<FocusOut>", self._on_affiliation_focus_out)

        # 1段インデント配下コンテナフレーム
        frm_members_area: ttk.Frame = ttk.Frame(self, padding=(6, 4), style="Border.TFrame")
        frm_members_area.pack(side=tk.TOP, fill=tk.X, padx=(20, 4), pady=(4, 2))

        frm_member_toolbar: ttk.Frame = ttk.Frame(frm_members_area)
        frm_member_toolbar.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 4))
        self.btn_add_member = ttk.Button(
            frm_member_toolbar,
            text="保守員追加",
            width=11,
            command=self.add_row,
        )
        self.btn_add_member.pack(side=tk.LEFT)

        sep_members: ttk.Separator = ttk.Separator(frm_members_area, orient=tk.HORIZONTAL)
        sep_members.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 4))

        self.frm_rows = ttk.Frame(frm_members_area)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=3, uniform="onsite_member_cols")
        self.frm_rows.columnconfigure(1, weight=3, uniform="onsite_member_cols")
        self.frm_rows.columnconfigure(2, weight=0)

        lbl_hdr_name: ttk.Label = ttk.Label(self.frm_rows, text="保守員名", anchor=tk.W)
        lbl_hdr_name.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_furigana: ttk.Label = ttk.Label(self.frm_rows, text="フリガナ", anchor=tk.W)
        lbl_hdr_furigana.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            所属ブロックおよび配下明細行をすべて破棄します。
        Description:
            配下の全明細行をクリアした上で自身のフレームウィジェットを破棄し、親テーブルの groups リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in list(self.rows):
            row.delete()
        self.rows.clear()
        self.destroy()
        if self in self.table.groups:
            self.table.groups.remove(self)
        if not self.table.groups:
            self.table.frm_groups.configure(height=1)

    def add_row(
        self,
        engineer_name: str = "",
        furigana: str = "",
    ) -> FwsViewComponentChatTemplateOnsiteEngineerRow:
        """
        Summary:
            配下に保守員明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateOnsiteEngineerRow インスタンスを生成して明細グリッドへ配置し、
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
        self._row_counter += 1
        self.rows.append(row)
        return row

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            所属ブロックおよび配下保守員行の入力データを取得します。
        Description:
            所属名および配下各保守員行の get_data() 結果を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 所属ブロックデータ辞書（affiliation_name, members）。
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
        所属ブロック内の1行分のウィジェット（保守員名Combobox、フリガナEntry、削除Button）を管理し、
        データの取得、所属優先順履歴候補の曖昧検索・動的更新、選択時のフリガナ自動補完（共通電話は変更しない）、
        および自身の破棄（self.delete）を自律的に行います。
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
            1行分のウィジェットを生成・初期化し、親所属ブロックのグリッド行に配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            group: FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属ブロックインスタンス。
            current_row: int - グリッド配置先の行番号。
            engineer_name: str - 初期表示保守員名（デフォルト ""）。
            furigana: str - 初期表示フリガナ（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.group: FwsViewComponentChatTemplateOnsiteAffiliationGroup = group
        """FwsViewComponentChatTemplateOnsiteAffiliationGroup - 所属する親所属ブロックインスタンス"""
        self.cmb_engineer_name: ttk.Combobox = ttk.Combobox(
            group.frm_rows,
            width=1,
            values=group.get_member_candidates(),
            postcommand=self._on_engineer_postcommand,
        )
        """ttk.Combobox - 保守員名選択コンボボックス"""
        self.ent_furigana: ttk.Entry = ttk.Entry(group.frm_rows, width=1)
        """ttk.Entry - フリガナ入力テキストボックス"""
        self.btn_delete: ttk.Button = ttk.Button(
            group.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )
        """ttk.Button - 明細行削除ボタン"""

        self.cmb_engineer_name.set(engineer_name)
        self.ent_furigana.insert(0, furigana)

        self.cmb_engineer_name.grid(row=current_row, column=0, sticky="ew", padx=2, pady=2)
        self.ent_furigana.grid(row=current_row, column=1, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=current_row, column=2, sticky="ew", padx=2, pady=2)

        self.cmb_engineer_name.bind("<KeyRelease>", self._on_engineer_key_release)
        self.cmb_engineer_name.bind("<<ComboboxSelected>>", self._on_engineer_selected)
        self.cmb_engineer_name.bind("<Button-1>", self._on_engineer_button_press)
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親所属ブロックの rows リストから自身を除外します。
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
            親所属ブロックの get_member_candidates() から最新の優先順履歴候補リストを取得し、選択肢を更新します。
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
            フリガナのみを ent_furigana へ自動セットします（共通電話番号は変更しません）。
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
#endregion
