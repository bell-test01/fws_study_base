"""
Summary:
    R指定予備品リスト（階層型：親背番号・互換背番号）コンポーネントモジュール。
Description:
    親背番号グループの追加・削除、配下互換品行（互換背番号）の追加・削除を提供する
    FwsViewComponentChatTemplateRSpareTable、親背番号単位のコンテナ FwsViewComponentChatTemplateRSpareGroup、
    および互換品明細行 FwsViewComponentChatTemplateRSpareCompatRow をトップダウン順で定義します。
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
class FwsViewComponentChatTemplateRSpareTable(ttk.Frame):
    """
    Summary:
        R指定予備品リストテーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、上部ツールバー（予備品追加ボタン）および親グループコンテナを
        一体化した自律型GUIコンポーネントを提供します。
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
            R指定予備品リストコンポーネントの各ウィジェット（ツールバー、グループコンテナ）を初期化します。
            初期表示状態では親グループは0件です。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.btn_add: ttk.Button
        """ttk.Button - 予備品追加ボタン"""
        self.frm_groups: ttk.Frame
        """ttk.Frame - 親グループ配置コンテナフレーム"""
        self.groups: list[FwsViewComponentChatTemplateRSpareGroup] = []
        """list[FwsViewComponentChatTemplateRSpareGroup] - 親グループインスタンス保持リスト"""
        self.rm_candidates: list[str] = []
        """list[str] - R指定予備品マスタ背番号候補リスト"""

        self._init_layout()

    def _init_layout(self) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            上部ツールバー（予備品追加）、セパレーター、および親グループコンテナを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. 上部ツールバー（予備品追加ボタン）
        frm_toolbar: ttk.Frame = ttk.Frame(self)
        frm_toolbar.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 4))
        self.btn_add = ttk.Button(
            frm_toolbar,
            text="予備品追加",
            width=10,
            command=self.add_group,
        )
        self.btn_add.pack(side=tk.LEFT)

        # 2. セパレーター
        sep_top: ttk.Separator = ttk.Separator(self, orient=tk.HORIZONTAL)
        sep_top.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 6))

        # 3. 親グループ配置コンテナ
        self.frm_groups = ttk.Frame(self, height=1)
        self.frm_groups.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
    #endregion

    #region Public Methods
    def set_rm_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            背番号候補リストを設定・更新します。
        Description:
            内部の rm_candidates を更新し、表示中の全親グループおよび配下互換品行の候補リストへ即座に反映します。
        Args:
            candidates: list[str] - R指定予備品マスタ背番号候補リスト。
        Returns:
            None - 戻り値なし。
        """
        self.rm_candidates = [str(c) for c in candidates if c]
        for group in self.groups:
            group.refresh_candidates()

    def get_rm_candidates(self) -> list[str]:
        """
        Summary:
            背番号候補リストを取得します。
        Description:
            現在保持している rm_candidates のコピーを返却します。
        Args:
            なし
        Returns:
            list[str] - 背番号候補文字列リスト。
        """
        return list(self.rm_candidates)

    def add_group(
        self,
        rm_number: str = "",
        compats: list[str] | None = None,
    ) -> FwsViewComponentChatTemplateRSpareGroup:
        """
        Summary:
            親グループを1件追加します。
        Description:
            FwsViewComponentChatTemplateRSpareGroup インスタンスを生成してコンテナに配置し、
            親グループリストへ登録してそのインスタンスを返却します。
        Args:
            rm_number: str - 初期選択背番号（デフォルト ""）。
            compats: list[str] | None - 配下に初期生成する互換背番号文字列リスト（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateRSpareGroup - 生成された親グループインスタンス。
        """
        group: FwsViewComponentChatTemplateRSpareGroup = FwsViewComponentChatTemplateRSpareGroup(
            table=self,
            rm_number=rm_number,
            compats=compats,
        )
        group.pack(side=tk.TOP, fill=tk.X, pady=(2, 6))
        self.groups.append(group)
        return group

    def clear_all(self) -> None:
        """
        Summary:
            すべての親グループおよび配下互換品行をクリアします。
        Description:
            登録されている全親グループの delete メソッドを呼び出してウィジェットを破棄し、
            グループリストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for group in list(self.groups):
            group.delete()
        self.groups.clear()
        self.frm_groups.configure(height=1)

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全親グループおよび配下互換品行の入力データを取得します。
        Description:
            各親グループの get_data() 結果を辞書リスト形式で返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - R指定予備品データ辞書リスト（[{"rm_number": str, "compats": list[str]}, ...]）。
        """
        return [group.get_data() for group in self.groups]

    def set_data(self, data_list: list[dict[str, Any]]) -> None:
        """
        Summary:
            R指定予備品データを一括設定します。
        Description:
            現在の全親グループをクリアした上で、渡されたデータリストを基に親グループおよび配下互換品行を再生成します。
        Args:
            data_list: list[dict[str, Any]] - 設定するR指定予備品データの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_all()
        for item in data_list:
            self.add_group(
                rm_number=str(item.get("rm_number", "")),
                compats=list(item.get("compats", [])),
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


class FwsViewComponentChatTemplateRSpareGroup(ttk.Frame):
    """
    Summary:
        R指定予備品親グループコンポーネントクラス。
    Description:
        1つの親背番号（背番号:ラベル・背番号コンボボックス・削除ボタン）と、
        1段インデント下げた枠線付き配下コンテナ内の互換品登録ボタン・明細テーブル（各行に背番号ラベル・
        互換背番号コンボボックス・削除ボタン）を管理し、自身の破棄や候補同期を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateRSpareTable,
        rm_number: str = "",
        compats: list[str] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ヘッダー行および1段インデントされた配下互換品エリアを生成・初期化します。
            compats に要素が渡された場合のみ配下互換品明細行を生成し、None または空の場合は0行のまま初期化します。
        Args:
            table: FwsViewComponentChatTemplateRSpareTable - 所属する親テーブルインスタンス。
            rm_number: str - 初期表示背番号（デフォルト ""）。
            compats: list[str] | None - 配下に初期生成する互換背番号リスト（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(table.frm_groups)
        self.table: FwsViewComponentChatTemplateRSpareTable = table
        """FwsViewComponentChatTemplateRSpareTable - 所属する親テーブルインスタンス"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - 親背番号選択コンボボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 親グループ削除ボタン"""
        self.btn_add_compat: ttk.Button
        """ttk.Button - 互換品登録ボタン"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 配下互換品明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplateRSpareCompatRow] = []
        """list[FwsViewComponentChatTemplateRSpareCompatRow] - 配下互換品明細行リスト"""
        self._row_counter: int = 0
        """int - 配下明細グリッド行番号カウンタ"""

        self._init_layout(rm_number)

        if compats:
            for compat_rm in compats:
                self.add_row(compat_rm=str(compat_rm))

    def _init_layout(self, rm_number: str) -> None:
        """
        Summary:
            親グループ内部レイアウトの初期化を行います。
        Description:
            親行（背番号:ラベル＋背番号コンボボックス＋削除ボタン）と、
            1段インデントされた枠線付き配下コンテナ（互換品登録ボタン＋セパレーター＋明細テーブル領域）を構築します。
        Args:
            rm_number: str - 初期表示背番号。
        Returns:
            None - 戻り値なし。
        """
        # 親行: 背番号:ラベル + 背番号Combobox + 削除ボタン
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.pack(side=tk.TOP, fill=tk.X)
        frm_header.columnconfigure(0, weight=0)
        frm_header.columnconfigure(1, weight=1)
        frm_header.columnconfigure(2, weight=0)

        lbl_rm: ttk.Label = ttk.Label(frm_header, text="背番号:", anchor=tk.W)
        lbl_rm.grid(row=0, column=0, sticky="w", padx=(2, 6), pady=2)

        self.cmb_rm_number = ttk.Combobox(
            frm_header,
            values=self.table.get_rm_candidates(),
            postcommand=self._on_rm_postcommand,
        )
        self.cmb_rm_number.set(rm_number)
        self.cmb_rm_number.grid(row=0, column=1, sticky="ew", padx=2, pady=2)

        self.btn_delete = ttk.Button(
            frm_header,
            text="削除",
            width=6,
            command=self.delete,
        )
        self.btn_delete.grid(row=0, column=2, sticky="e", padx=2, pady=2)

        self.cmb_rm_number.bind("<KeyRelease>", self._on_rm_key_release)
        self.cmb_rm_number.bind("<<ComboboxSelected>>", self._on_rm_selected)
        self.cmb_rm_number.bind("<Button-1>", self._on_rm_button_press)

        # 1段インデント配下コンテナフレーム
        frm_compats_area: ttk.Frame = ttk.Frame(self, padding=(6, 4), style="Border.TFrame")
        frm_compats_area.pack(side=tk.TOP, fill=tk.X, padx=(20, 4), pady=(4, 2))

        frm_compat_toolbar: ttk.Frame = ttk.Frame(frm_compats_area)
        frm_compat_toolbar.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 4))
        self.btn_add_compat = ttk.Button(
            frm_compat_toolbar,
            text="互換品登録",
            width=11,
            command=self.add_row,
        )
        self.btn_add_compat.pack(side=tk.LEFT)

        sep_compats: ttk.Separator = ttk.Separator(frm_compats_area, orient=tk.HORIZONTAL)
        sep_compats.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 4))

        self.frm_rows = ttk.Frame(frm_compats_area)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=0)
        self.frm_rows.columnconfigure(1, weight=1)
        self.frm_rows.columnconfigure(2, weight=0)
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            親グループおよび配下互換品明細行をすべて破棄します。
        Description:
            配下の全互換品明細行をクリアした上で自身のフレームウィジェットを破棄し、
            親テーブルの groups リストから自身を除外します。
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
        compat_rm: str = "",
    ) -> FwsViewComponentChatTemplateRSpareCompatRow:
        """
        Summary:
            配下に互換品明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateRSpareCompatRow インスタンスを生成して明細グリッドへ配置し、
            rows リストへ登録してそのインスタンスを返却します。
        Args:
            compat_rm: str - 初期表示互換背番号（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplateRSpareCompatRow - 生成された互換品明細行インスタンス。
        """
        row: FwsViewComponentChatTemplateRSpareCompatRow = FwsViewComponentChatTemplateRSpareCompatRow(
            group=self,
            current_row=self._row_counter,
            compat_rm=compat_rm,
        )
        self._row_counter += 1
        self.rows.append(row)
        return row

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            親グループおよび配下互換品明細行の入力データを取得します。
        Description:
            親背番号および配下各互換品明細行の get_data() 結果を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 親グループデータ辞書（rm_number, compats）。
        """
        return {
            "rm_number": str(self.cmb_rm_number.get()).strip(),
            "compats": [row.get_data() for row in self.rows],
        }

    def refresh_candidates(self) -> None:
        """
        Summary:
            親背番号コンボボックスおよび配下全互換品行の候補一覧を最新化します。
        Description:
            親テーブルから最新の背番号候補を取得して自身の cmb_rm_number へ反映し、
            続けて配下の全互換品明細行の候補一覧を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.configure(values=self.table.get_rm_candidates())
        for row in self.rows:
            row.refresh_candidates()
    #endregion

    #region Private Methods
    def _on_rm_postcommand(self) -> None:
        """
        Summary:
            親背番号コンボボックスのドロップダウン展開前処理を行います。
        Description:
            最新の背番号候補リストを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.table.refresh_dropdown_values(
            self.cmb_rm_number,
            self.table.get_rm_candidates(),
        )

    def _on_rm_button_press(self, event: tk.Event) -> None:
        """
        Summary:
            親背番号コンボボックスのクリック時に最新の背番号候補リストを反映します。
        Description:
            ドロップダウン展開や入力欄クリック時に、最新の背番号候補リストを設定します。
        Args:
            event: tk.Event - マウスボタン押下イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.table.refresh_dropdown_values(
            self.cmb_rm_number,
            self.table.get_rm_candidates(),
        )

    def _on_rm_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            親背番号コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            最新の背番号候補リストから大文字小文字を無視した部分一致で候補を絞り込んで選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.table.filter_combobox(
            self.cmb_rm_number,
            self.table.get_rm_candidates(),
        )

    def _on_rm_selected(self, event: tk.Event) -> None:
        """
        Summary:
            親背番号コンボボックスの候補選択後に全候補へ復元します。
        Description:
            背番号コンボボックスの選択肢を最新の全候補へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.configure(values=self.table.get_rm_candidates())
    #endregion


class FwsViewComponentChatTemplateRSpareCompatRow:
    """
    Summary:
        R指定予備品互換品明細行クラス。
    Description:
        親グループ内の1行分のウィジェット（背番号Label、互換背番号Combobox、削除Button）を管理し、
        データの取得、候補の曖昧検索・動的更新、および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        group: FwsViewComponentChatTemplateRSpareGroup,
        current_row: int,
        compat_rm: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            1行分のウィジェットを生成・初期化し、親グループのグリッド行に配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            group: FwsViewComponentChatTemplateRSpareGroup - 所属する親グループインスタンス。
            current_row: int - グリッド配置先の行番号。
            compat_rm: str - 初期表示互換背番号（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.group: FwsViewComponentChatTemplateRSpareGroup = group
        """FwsViewComponentChatTemplateRSpareGroup - 所属する親グループインスタンス"""
        self.lbl_compat_rm: ttk.Label = ttk.Label(group.frm_rows, text="背番号", anchor=tk.W)
        """ttk.Label - 互換背番号ラベル"""
        self.cmb_compat_rm: ttk.Combobox = ttk.Combobox(
            group.frm_rows,
            width=1,
            values=group.table.get_rm_candidates(),
            postcommand=self._on_compat_postcommand,
        )
        """ttk.Combobox - 互換背番号選択コンボボックス"""
        self.btn_delete: ttk.Button = ttk.Button(
            group.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )
        """ttk.Button - 明細行削除ボタン"""

        self.cmb_compat_rm.set(compat_rm)

        self.lbl_compat_rm.grid(row=current_row, column=0, sticky="w", padx=(2, 6), pady=2)
        self.cmb_compat_rm.grid(row=current_row, column=1, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=current_row, column=2, sticky="ew", padx=2, pady=2)

        self.cmb_compat_rm.bind("<KeyRelease>", self._on_compat_key_release)
        self.cmb_compat_rm.bind("<<ComboboxSelected>>", self._on_compat_selected)
        self.cmb_compat_rm.bind("<Button-1>", self._on_compat_button_press)
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            互換品明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親グループの rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_compat_rm.destroy()
        self.cmb_compat_rm.destroy()
        self.btn_delete.destroy()
        if self in self.group.rows:
            self.group.rows.remove(self)

    def get_data(self) -> str:
        """
        Summary:
            互換品明細行の入力データを取得します。
        Description:
            互換背番号の入力値の前後の空白を除去して返却します。
        Args:
            なし
        Returns:
            str - 互換背番号文字列。
        """
        return str(self.cmb_compat_rm.get()).strip()

    def refresh_candidates(self) -> None:
        """
        Summary:
            互換背番号コンボボックスの候補一覧を最新化します。
        Description:
            親テーブルの get_rm_candidates() から最新の背番号候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_compat_rm.configure(values=self.group.table.get_rm_candidates())
    #endregion

    #region Private Methods
    def _on_compat_postcommand(self) -> None:
        """
        Summary:
            互換背番号コンボボックスのドロップダウン展開前処理を行います。
        Description:
            最新の背番号候補リストを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.group.table.refresh_dropdown_values(
            self.cmb_compat_rm,
            self.group.table.get_rm_candidates(),
        )

    def _on_compat_button_press(self, event: tk.Event) -> None:
        """
        Summary:
            互換背番号コンボボックスのクリック時に最新の候補リストを反映します。
        Description:
            ドロップダウン展開や入力欄クリック時に、最新の背番号候補リストを設定します。
        Args:
            event: tk.Event - マウスボタン押下イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.group.table.refresh_dropdown_values(
            self.cmb_compat_rm,
            self.group.table.get_rm_candidates(),
        )

    def _on_compat_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            互換背番号コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            最新の背番号候補リストから大文字小文字を無視した部分一致で候補を絞り込んで選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.group.table.filter_combobox(
            self.cmb_compat_rm,
            self.group.table.get_rm_candidates(),
        )

    def _on_compat_selected(self, event: tk.Event) -> None:
        """
        Summary:
            互換背番号コンボボックスの候補選択後に全候補へ復元します。
        Description:
            選択肢を最新の全候補へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_compat_rm.configure(values=self.group.table.get_rm_candidates())
    #endregion
#endregion
