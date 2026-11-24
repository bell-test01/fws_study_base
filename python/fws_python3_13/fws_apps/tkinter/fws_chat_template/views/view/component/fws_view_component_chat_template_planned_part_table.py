"""
Summary:
    交換予定パーツリストテーブルおよび明細行コンポーネントモジュール。
Description:
    行追加・削除・データ取得・一括設定を提供する専用コンポーネント FwsViewComponentChatTemplatePlannedPartTable、
    およびホスト名、交換パーツ、シリアル、削除操作を備えた交換予定パーツ明細行の自律クラス
    FwsViewComponentChatTemplatePlannedPartRow を定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable
#endregion

#region classes
class FwsViewComponentChatTemplatePlannedPartTable(ttk.Frame):
    """
    Summary:
        交換予定パーツリストテーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、上部ツールバー（行追加ボタン）およびテーブルコンテナ（グリッド配置明細行）を
        一体化した自律型GUIテーブルコンポーネントを提供します。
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
            交換予定パーツリストテーブルの各ウィジェット（ツールバー、テーブルコンテナ）を初期化します。
            初期表示状態では明細行は0行です。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.btn_add: ttk.Button
        """ttk.Button - 行追加ボタン"""
        self.sep_planned_part: ttk.Separator
        """ttk.Separator - ツールバー下部セパレーター"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplatePlannedPartRow] = []
        """list[FwsViewComponentChatTemplatePlannedPartRow] - 明細行インスタンス保持リスト"""
        self.part_candidates: list[str] = []
        """list[str] - 交換パーツ名候補リスト"""
        self._row_counter: int = 1
        """int - グリッド行番号カウンタ"""
        self._host_provider: Callable[[], list[str]]
        """Callable[[], list[str]] - 最新ホスト名一覧プロバイダ関数"""

        self._init_layout()

    def _init_layout(self) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            上部ツールバー、セパレーター、およびテーブルグリッドコンテナ（タイトルヘッダー付き）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. 上部ツールバー（行追加ボタン）
        frm_toolbar: ttk.Frame = ttk.Frame(self)
        frm_toolbar.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 4))
        self.btn_add = ttk.Button(
            frm_toolbar,
            text="行追加",
            width=8,
            command=self.add_row,
        )
        self.btn_add.pack(side=tk.LEFT)

        # 2. セパレーター
        self.sep_planned_part = ttk.Separator(self, orient=tk.HORIZONTAL)
        self.sep_planned_part.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 6))

        # 3. テーブルコンテナ（タイトル行および明細行配置フレーム）
        self.frm_rows = ttk.Frame(self)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=3, uniform="planned_part_cols")
        self.frm_rows.columnconfigure(1, weight=3, uniform="planned_part_cols")
        self.frm_rows.columnconfigure(2, weight=3, uniform="planned_part_cols")
        self.frm_rows.columnconfigure(3, weight=0)

        # タイトル行（Row 0）
        lbl_hdr_hostname: ttk.Label = ttk.Label(self.frm_rows, text="ホスト名", anchor=tk.W)
        lbl_hdr_hostname.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_part: ttk.Label = ttk.Label(self.frm_rows, text="交換パーツ", anchor=tk.W)
        lbl_hdr_part.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_serial: ttk.Label = ttk.Label(self.frm_rows, text="シリアル", anchor=tk.W)
        lbl_hdr_serial.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))
    #endregion

    #region Public Methods
    def set_callbacks(
        self,
        host_provider: Callable[[], list[str]],
    ) -> None:
        """
        Summary:
            各種イベントコールバックおよびプロバイダを設定します。
        Description:
            最新ホスト名一覧取得プロバイダ関数を登録します。
        Args:
            host_provider: Callable[[], list[str]] - 最新ホスト名一覧プロバイダ関数。
        Returns:
            None - 戻り値なし。
        """
        self._host_provider = host_provider

    def get_host_candidates(self) -> list[str]:
        """
        Summary:
            最新のホスト名候補一覧を取得します。
        Description:
            登録されている _host_provider コールバックを呼び出して最新のホスト名一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - ホスト名候補文字列リスト。
        """
        return self._host_provider()

    def add_row(
        self,
        hostname: str = "",
        part_name: str = "",
        serial_number: str = "",
    ) -> FwsViewComponentChatTemplatePlannedPartRow:
        """
        Summary:
            明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplatePlannedPartRow インスタンスを生成してテーブルグリッドに配置し、
            明細行リストへ登録してそのインスタンスを返却します。
        Args:
            hostname: str - 初期選択ホスト名（デフォルト ""）。
            part_name: str - 初期選択交換パーツ名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplatePlannedPartRow - 生成された明細行インスタンス。
        """
        row: FwsViewComponentChatTemplatePlannedPartRow = FwsViewComponentChatTemplatePlannedPartRow(
            table=self,
            current_row=self._row_counter,
            hostname=hostname,
            part_name=part_name,
            serial_number=serial_number,
        )
        self._row_counter += 1
        self.rows.append(row)
        return row

    def clear_rows(self) -> None:
        """
        Summary:
            明細行をすべてクリアします。
        Description:
            登録されている全行インスタンスの delete メソッドを呼び出してウィジェットを破棄し、
            明細行リストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in list(self.rows):
            row.delete()
        self.rows.clear()

    def get_data(self) -> list[dict[str, str]]:
        """
        Summary:
            全明細行の入力データを取得します。
        Description:
            現在表示されている各明細行インスタンスの get_data を呼び出し、
            ホスト名、交換パーツ、シリアルの辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - 明細行データ辞書リスト。
        """
        return [row.get_data() for row in self.rows]

    def set_data(self, data_list: list[dict[str, str]]) -> None:
        """
        Summary:
            明細行データを一括設定します。
        Description:
            現在の全明細行をクリアした上で、渡されたデータリストを基に明細行を再生成します。
        Args:
            data_list: list[dict[str, str]] - 設定する明細行データの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_rows()
        for item in data_list:
            self.add_row(
                hostname=item.get("hostname", ""),
                part_name=item.get("part_name", ""),
                serial_number=item.get("serial_number", ""),
            )

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            交換パーツ候補リストを設定・更新します。
        Description:
            内部の part_candidates を更新し、表示中の全明細行インスタンスの選択肢に即座に反映します。
        Args:
            candidates: list[str] - 設定する交換パーツ名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.part_candidates = list(candidates)
        for row in self.rows:
            row.set_part_candidates(self.part_candidates)
    #endregion


class FwsViewComponentChatTemplatePlannedPartRow:
    """
    Summary:
        交換予定パーツリストテーブル明細行クラス。
    Description:
        テーブル内の1行分のウィジェット（ホスト名Combobox、交換パーツCombobox、シリアルEntry、削除Button）を管理し、
        データの取得、候補リストの曖昧検索・動的更新、および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplatePlannedPartTable,
        current_row: int,
        hostname: str = "",
        part_name: str = "",
        serial_number: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            1行分のウィジェットを生成・初期化し、親テーブルのグリッド行に配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            table: FwsViewComponentChatTemplatePlannedPartTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の行番号。
            hostname: str - 初期選択ホスト名（デフォルト ""）。
            part_name: str - 初期選択交換パーツ名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplatePlannedPartTable = table
        """FwsViewComponentChatTemplatePlannedPartTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self.cmb_hostname: ttk.Combobox = ttk.Combobox(
            table.frm_rows,
            values=[],
            postcommand=self._on_host_postcommand,
        )
        """ttk.Combobox - ホスト名選択コンボボックス"""
        self.cmb_part: ttk.Combobox = ttk.Combobox(
            table.frm_rows,
            values=table.part_candidates,
        )
        """ttk.Combobox - 交換パーツ選択コンボボックス"""
        self.ent_serial: ttk.Entry = ttk.Entry(table.frm_rows)
        """ttk.Entry - シリアル番号入力テキストボックス"""
        self.btn_delete: ttk.Button = ttk.Button(
            table.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )
        """ttk.Button - 明細行削除ボタン"""

        self.cmb_hostname.set(hostname)
        self.cmb_part.set(part_name)
        self.ent_serial.insert(0, serial_number)

        self.cmb_hostname.grid(row=current_row, column=0, sticky="ew", padx=2, pady=2)
        self.cmb_part.grid(row=current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_serial.grid(row=current_row, column=2, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=current_row, column=3, sticky="ew", padx=2, pady=2)

        self.cmb_hostname.bind("<KeyRelease>", self._on_host_key_release)
        self.cmb_hostname.bind("<<ComboboxSelected>>", self._on_host_selected)
        self.cmb_part.bind("<KeyRelease>", self._on_part_key_release)
        self.cmb_part.bind("<<ComboboxSelected>>", self._on_part_selected)
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親テーブルの rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_hostname.destroy()
        self.cmb_part.destroy()
        self.ent_serial.destroy()
        self.btn_delete.destroy()
        if self in self.table.rows:
            self.table.rows.remove(self)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の入力データを取得します。
        Description:
            ホスト名、交換パーツ、シリアルの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 明細行データ辞書（hostname, part_name, serial_number）。
        """
        return {
            "hostname": str(self.cmb_hostname.get()).strip(),
            "part_name": str(self.cmb_part.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
        }

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            交換パーツ候補リストを更新します。
        Description:
            コンボボックスの選択肢（values）を最新の候補リストで更新します。
        Args:
            candidates: list[str] - 設定する交換パーツ候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part.configure(values=candidates)
    #endregion

    #region Private Methods
    def _filter_combobox(self, combobox: ttk.Combobox, candidates: list[str]) -> None:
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

    def _on_host_postcommand(self) -> None:
        """
        Summary:
            ホスト名コンボボックスのドロップダウン展開前処理を行います。
        Description:
            親テーブルの get_host_candidates 経由で最新のホスト名一覧を取得し、
            入力値が空または候補と完全一致する場合は全候補を、それ以外は部分一致で絞り込んだ候補を選択肢へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: list[str] = self.table.get_host_candidates()
        current_text: str = str(self.cmb_hostname.get()).strip()
        if not current_text or current_text in candidates:
            self.cmb_hostname.configure(values=candidates)
        else:
            self._filter_combobox(self.cmb_hostname, candidates)

    def _on_host_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            ホスト名コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            最新のホスト名一覧から部分一致（大文字小文字無視）で候補を絞り込んで選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._filter_combobox(self.cmb_hostname, self.table.get_host_candidates())

    def _on_host_selected(self, event: tk.Event) -> None:
        """
        Summary:
            ホスト名コンボボックスの候補選択後に全候補一覧へ復元します。
        Description:
            最新のホスト名全候補をコンボボックスの選択肢へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_hostname.configure(values=self.table.get_host_candidates())

    def _on_part_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            交換パーツコンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            親テーブルの part_candidates から大文字小文字を無視した部分一致で候補を絞り込んで選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._filter_combobox(self.cmb_part, self.table.part_candidates)

    def _on_part_selected(self, event: tk.Event) -> None:
        """
        Summary:
            交換パーツコンボボックスの候補選択後に選択肢を全候補へ戻します。
        Description:
            親テーブルの part_candidates をコンボボックスの選択肢へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part.configure(values=self.table.part_candidates)
    #endregion
#endregion
