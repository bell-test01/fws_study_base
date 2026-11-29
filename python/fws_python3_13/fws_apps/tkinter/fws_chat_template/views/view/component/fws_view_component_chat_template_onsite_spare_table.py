"""
Summary:
    オンサイト報告予備品リストテーブルおよび明細行コンポーネントモジュール。
Description:
    行追加・削除・データ取得・一括設定を提供する専用コンポーネント
    FwsViewComponentChatTemplateOnsiteSpareTable、およびチケット登録指定予備品優先＋マスタ候補の
    曖昧検索コンボボックス、マスタ型番自動補完（手動上書き可）、シリアル入力、削除操作を備えた
    自律クラス FwsViewComponentChatTemplateOnsiteSpareRow を定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion

#region classes
class FwsViewComponentChatTemplateOnsiteSpareTable(ttk.Frame):
    """
    Summary:
        オンサイト報告予備品リストテーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、ヘッダー行の予備品追加ボタンおよびテーブルコンテナ（5列グリッド配置明細行）を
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
            基底フレームおよび内部状態変数を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.btn_add: ttk.Button
        """ttk.Button - 予備品追加ボタン"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplateOnsiteSpareRow] = []
        """list[FwsViewComponentChatTemplateOnsiteSpareRow] - 明細行インスタンス保持リスト"""
        self.master_map: dict[str, dict[str, str]] = {}
        """dict[str, dict[str, str]] - R指定予備品マスタ辞書（{rm_number: {"model_name": ..., "description": ...}}）"""
        self.master_rm_numbers: list[str] = []
        """list[str] - R指定予備品マスタ背番号一覧"""
        self._row_counter: int = 1
        """int - グリッド行番号カウンタ"""
        self._ticket_rm_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - チケット内指定予備品リスト取得プロバイダ関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            テーブルのUIを構築・配置します。
        Description:
            テーブルグリッドコンテナ（予備品追加ボタンを含むタイトルヘッダー付き、5列構成）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_rows = ttk.Frame(self)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=0)
        self.frm_rows.columnconfigure(1, weight=3, uniform="onsite_spare_cols")
        self.frm_rows.columnconfigure(2, weight=3, uniform="onsite_spare_cols")
        self.frm_rows.columnconfigure(3, weight=3, uniform="onsite_spare_cols")
        self.frm_rows.columnconfigure(4, weight=0)

        # タイトル行（Row 0）
        self.btn_add = ttk.Button(
            self.frm_rows,
            text="予備品追加",
            width=10,
            command=self.add_row,
        )
        self.btn_add.grid(row=0, column=0, padx=2, pady=(0, 4))
        lbl_hdr_rm: ttk.Label = ttk.Label(self.frm_rows, text="背番号", anchor=tk.W)
        lbl_hdr_rm.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_model: ttk.Label = ttk.Label(self.frm_rows, text="型番", anchor=tk.W)
        lbl_hdr_model.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_serial: ttk.Label = ttk.Label(self.frm_rows, text="シリアル", anchor=tk.W)
        lbl_hdr_serial.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=4, sticky="ew", padx=2, pady=(0, 4))

    def set_callbacks(
        self,
        ticket_rm_provider: Callable[[], list[dict[str, str]]],
    ) -> None:
        """
        Summary:
            各種イベントコールバックおよびプロバイダを設定します。
        Description:
            当該チケットの指定予備品リスト取得プロバイダ関数を登録します。
        Args:
            ticket_rm_provider: Callable[[], list[dict[str, str]]] - チケット内指定予備品データ取得プロバイダ関数（[{"rm_number": ..., "model_name": ...}, ...]）。
        Returns:
            None - 戻り値なし。
        """
        self._ticket_rm_provider = ticket_rm_provider

    def set_master_map(self, master_map: dict[str, dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタ辞書を設定・更新します。
        Description:
            内部の master_map および master_rm_numbers を更新し、表示中の全明細行インスタンスの候補リストへ反映します。
        Args:
            master_map: dict[str, dict[str, str]] - R指定予備品マスタ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.master_map = dict(master_map)
        self.master_rm_numbers = list(master_map.keys())
        for row in self.rows:
            row.refresh_rm_candidates()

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

    def add_row(
        self,
        rm_number: str = "",
        model_name: str = "",
        serial_number: str = "",
    ) -> FwsViewComponentChatTemplateOnsiteSpareRow:
        """
        Summary:
            明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateOnsiteSpareRow インスタンスを生成してテーブルグリッドに配置し、
            明細行リストへ登録してそのインスタンスを返却します。
        Args:
            rm_number: str - 初期表示背番号（デフォルト ""）。
            model_name: str - 初期表示型番（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplateOnsiteSpareRow - 生成された明細行インスタンス。
        """
        row: FwsViewComponentChatTemplateOnsiteSpareRow = FwsViewComponentChatTemplateOnsiteSpareRow(
            table=self,
            current_row=self._row_counter,
            rm_number=rm_number,
            model_name=model_name,
            serial_number=serial_number,
        )
        row.build_ui()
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
            背番号、型番、シリアルの辞書リストとして返却します。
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
                rm_number=item.get("rm_number", ""),
                model_name=item.get("model_name", ""),
                serial_number=item.get("serial_number", ""),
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
            入力値が候補と完全一致する場合は最新の全候補を、それ以外は部分一致（空文字時は全件一致）で絞り込んだ候補を設定します。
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


class FwsViewComponentChatTemplateOnsiteSpareRow:
    """
    Summary:
        オンサイト報告予備品リストテーブル明細行クラス。
    Description:
        テーブル内の1行分のウィジェット（R指定背番号Combobox、型番Entry、シリアルEntry、削除Button）を
        column 1〜4 に配置して管理し、データの取得、候補リストの優先順生成・曖昧検索・動的更新、
        選択時の型番自動補完、および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateOnsiteSpareTable,
        current_row: int,
        rm_number: str = "",
        model_name: str = "",
        serial_number: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブルおよび初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            table: FwsViewComponentChatTemplateOnsiteSpareTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の行番号。
            rm_number: str - 初期表示背番号（デフォルト ""）。
            model_name: str - 初期表示型番（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplateOnsiteSpareTable = table
        """FwsViewComponentChatTemplateOnsiteSpareTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self._rm_number: str = rm_number
        """str - 初期表示背番号"""
        self._model_name: str = model_name
        """str - 初期表示型番"""
        self._serial_number: str = serial_number
        """str - 初期表示シリアル番号"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - R指定背番号選択コンボボックス"""
        self.ent_model_name: ttk.Entry
        """ttk.Entry - 型番入力テキストボックス"""
        self.ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 明細行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            明細行のUIを構築・配置します。
        Description:
            1行分のウィジェットを生成・初期化し、親テーブルのグリッド行（column 1〜4）に配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number = ttk.Combobox(
            self.table.frm_rows,
            values=self.table.get_rm_candidates(),
            postcommand=self._on_rm_postcommand,
        )
        self.ent_model_name = ttk.Entry(self.table.frm_rows)
        self.ent_serial = ttk.Entry(self.table.frm_rows)
        self.btn_delete = ttk.Button(
            self.table.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.cmb_rm_number.set(self._rm_number)
        self.ent_model_name.insert(0, self._model_name)
        self.ent_serial.insert(0, self._serial_number)

        self.cmb_rm_number.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_model_name.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.ent_serial.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=4, sticky="ew", padx=2, pady=2)

        self.cmb_rm_number.bind("<KeyRelease>", self._on_rm_key_release)
        self.cmb_rm_number.bind("<<ComboboxSelected>>", self._on_rm_selected)
        self.cmb_rm_number.bind("<Button-1>", self._on_rm_button_press)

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
        self.cmb_rm_number.destroy()
        self.ent_model_name.destroy()
        self.ent_serial.destroy()
        self.btn_delete.destroy()
        if self in self.table.rows:
            self.table.rows.remove(self)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の入力データを取得します。
        Description:
            背番号、型番、シリアルの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 明細行データ辞書（rm_number, model_name, serial_number）。
        """
        return {
            "rm_number": str(self.cmb_rm_number.get()).strip(),
            "model_name": str(self.ent_model_name.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
        }

    def refresh_rm_candidates(self) -> None:
        """
        Summary:
            背番号コンボボックスの候補一覧を最新化します。
        Description:
            親テーブルの get_rm_candidates() から最新の優先順候補リストを取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.configure(values=self.table.get_rm_candidates())
    #endregion

    #region Private Methods
    def _on_rm_postcommand(self) -> None:
        """
        Summary:
            背番号コンボボックスのドロップダウン展開前処理を行います。
        Description:
            最新の優先順候補リストを反映します。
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
            背番号コンボボックスのクリック時に最新の候補リストを反映します。
        Description:
            ドロップダウン展開や入力欄クリック時に、最新のチケットR指定予備品編集内容を反映した候補リストを設定します。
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
            背番号コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            最新の優先順候補リストから大文字小文字を無視した部分一致で候補を絞り込んで選択肢へ設定します。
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
            背番号コンボボックスの候補選択後に全候補へ復元し、型番を自動補完します。
        Description:
            選択肢を最新の優先順全候補へ復元した上で、選択された背番号に対応する型番を
            マスタから解決し、空でなければ型番入力欄へ自動セットします。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.configure(values=self.table.get_rm_candidates())
        selected_rm: str = str(self.cmb_rm_number.get()).strip()
        resolved_model: str = self.table.resolve_model_name(selected_rm)
        if resolved_model:
            self.ent_model_name.delete(0, tk.END)
            self.ent_model_name.insert(0, resolved_model)
    #endregion
#endregion
