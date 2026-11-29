"""
Summary:
    機器情報テーブルおよび明細行・交換予定パーツ明細行・指定予備品明細行コンポーネントモジュール。
Description:
    機器追加・削除・データ取得・一括設定を提供する専用コンポーネント FwsViewComponentChatTemplateDeviceTable、
    ラック名・ホスト名・機種名・S/N・手順書参照エリア・交換予定パーツリストエリアを備えた機器明細行の自律クラス
    FwsViewComponentChatTemplateDeviceRow、各機器配下の交換予定パーツ明細行および指定予備品リストエリアを備えた
    FwsViewComponentChatTemplateDevicePlannedPartRow、および各パーツ配下の指定予備品明細行の自律クラス
    FwsViewComponentChatTemplateDevicePlannedPartSpareRow をトップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.tkinter.views.view.component import fws_view_component_lib_hyperlink
#endregion

#region classes
class FwsViewComponentChatTemplateDeviceTable(ttk.Frame):
    """
    Summary:
        機器情報テーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、ヘッダー行の機器追加ボタンおよびテーブルコンテナ（グリッド配置明細行）を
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
        """ttk.Button - 機器追加ボタン"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplateDeviceRow] = []
        """list[FwsViewComponentChatTemplateDeviceRow] - 明細行インスタンス保持リスト"""
        self.model_candidates: list[str] = []
        """list[str] - 機種名候補リスト"""
        self.part_candidates: list[str] = []
        """list[str] - 交換パーツ名候補リスト"""
        self.r_spare_master_map: dict[str, dict[str, str]] = {}
        """dict[str, dict[str, str]] - R指定予備品マスタ辞書（{rm_number: {"model_name": ..., "description": ...}}）"""
        self.rm_candidates: list[str] = []
        """list[str] - 指定予備品背番号候補リスト"""
        self.spare_model_candidates: list[str] = []
        """list[str] - 指定予備品型番候補リスト"""
        self._row_counter: int = 1
        """int - グリッド行番号カウンタ"""
        self._device_docs_provider: Callable[[str], dict[str, Any]]
        """Callable[[str], dict[str, Any]] - 機種別手順書探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None]
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            テーブルのUIを構築・配置します。
        Description:
            テーブルグリッドコンテナ（機器追加ボタンを含むタイトルヘッダー付き、6列構成）を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # テーブルコンテナ（タイトル行および明細行配置フレーム）
        self.frm_rows = ttk.Frame(self)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=0)
        self.frm_rows.columnconfigure(1, weight=1, uniform="device_cols")
        self.frm_rows.columnconfigure(2, weight=3, uniform="device_cols")
        self.frm_rows.columnconfigure(3, weight=2, uniform="device_cols")
        self.frm_rows.columnconfigure(4, weight=3, uniform="device_cols")
        self.frm_rows.columnconfigure(5, weight=0)

        # タイトル行（Row 0）
        self.btn_add = ttk.Button(
            self.frm_rows,
            text="機器追加",
            width=8,
            command=self.add_row,
        )
        self.btn_add.grid(row=0, column=0, padx=2, pady=(0, 4))
        lbl_hdr_rack: ttk.Label = ttk.Label(self.frm_rows, text="ラック名", anchor=tk.W)
        lbl_hdr_rack.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_hostname: ttk.Label = ttk.Label(self.frm_rows, text="ホスト名", anchor=tk.W)
        lbl_hdr_hostname.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_model: ttk.Label = ttk.Label(self.frm_rows, text="機種名", anchor=tk.W)
        lbl_hdr_model.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_serial: ttk.Label = ttk.Label(self.frm_rows, text="S/N", anchor=tk.W)
        lbl_hdr_serial.grid(row=0, column=4, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=5, sticky="ew", padx=2, pady=(0, 4))

    def set_callbacks(
        self,
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
    ) -> None:
        """
        Summary:
            各種イベントコールバックおよびプロバイダを設定します。
        Description:
            機種別ドキュメント取得プロバイダおよびフォルダリンククリック時コールバックを登録します。
        Args:
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._device_docs_provider = device_docs_provider
        self._on_folder_click = on_folder_click

    def get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定機種名に紐づく手順書情報を取得します。
        Description:
            登録されている _device_docs_provider コールバックを呼び出して探索結果辞書を返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs を含む機種別ドキュメント情報辞書。
        """
        return self._device_docs_provider(model_name)

    def notify_folder_click(self, folder_paths: list[str], title: str, message: str) -> None:
        """
        Summary:
            フォルダリンククリックイベントを上位コールバックへ通知します。
        Description:
            登録されている _on_folder_click コールバックを呼び出します。
        Args:
            folder_paths: list[str] - 対象フォルダパスのリスト。
            title: str - 複数候補選択ダイアログのタイトル。
            message: str - 複数候補選択ダイアログの案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        self._on_folder_click(folder_paths, title, message)

    def add_row(
        self,
        rack_name: str = "",
        hostname: str = "",
        model_name: str = "",
        serial_number: str = "",
        planned_parts: list[dict[str, Any]] | None = None,
    ) -> FwsViewComponentChatTemplateDeviceRow:
        """
        Summary:
            明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateDeviceRow インスタンスを生成してテーブルグリッドに配置し、
            明細行リストへ登録してそのインスタンスを返却します。
        Args:
            rack_name: str - 初期表示ラック名（デフォルト ""）。
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期選択機種名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            planned_parts: list[dict[str, Any]] | None - 配下に初期生成する交換予定パーツ辞書リスト（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateDeviceRow - 生成された明細行インスタンス。
        """
        row: FwsViewComponentChatTemplateDeviceRow = FwsViewComponentChatTemplateDeviceRow(
            table=self,
            current_row=self._row_counter,
            rack_name=rack_name,
            hostname=hostname,
            model_name=model_name,
            serial_number=serial_number,
            planned_parts=planned_parts,
        )
        row.build_ui()
        self._row_counter += 3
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

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全明細行の入力データを取得します。
        Description:
            現在表示されている各明細行インスタンスの get_data を呼び出し、
            ラック名、ホスト名、機種名、S/N、交換予定パーツリストの辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - 明細行データ辞書リスト。
        """
        return [row.get_data() for row in self.rows]

    def set_data(self, data_list: list[dict[str, Any]]) -> None:
        """
        Summary:
            明細行データを一括設定します。
        Description:
            現在の全明細行をクリアした上で、渡されたデータリストを基に明細行および配下交換予定パーツを再生成します。
        Args:
            data_list: list[dict[str, Any]] - 設定する明細行データの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.clear_rows()
        for item in data_list:
            self.add_row(
                rack_name=item.get("rack_name", ""),
                hostname=item.get("hostname", ""),
                model_name=item.get("model_name", ""),
                serial_number=item.get("serial_number", ""),
                planned_parts=item.get("planned_parts", []),
            )

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器機種候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新し、指定予備品型番候補リストを再構築した上で、
            表示中の全明細行インスタンスの選択肢および配下指定予備品候補へ即座に反映します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        self._rebuild_spare_model_candidates()
        for row in self.rows:
            row.set_model_candidates(self.model_candidates)
            row.refresh_spare_candidates()

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            交換パーツ候補リストを設定・更新します。
        Description:
            内部の part_candidates を更新し、表示中の全明細行および配下交換予定パーツ明細行の選択肢に即座に反映します。
        Args:
            candidates: list[str] - 設定する交換パーツ名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.part_candidates = list(candidates)
        for row in self.rows:
            row.set_part_candidates(self.part_candidates)

    def set_r_spare_master_map(self, master_map: dict[str, dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタ辞書を設定・更新します。
        Description:
            r_spare_master_map、rm_candidates、および spare_model_candidates を更新し、
            表示中の全明細行および配下指定予備品明細行の選択肢へ即座に反映します。
        Args:
            master_map: dict[str, dict[str, str]] - R指定予備品マスタ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.r_spare_master_map = dict(master_map)
        self.rm_candidates = [str(rm) for rm in master_map.keys() if rm]
        self._rebuild_spare_model_candidates()
        for row in self.rows:
            row.refresh_spare_candidates()

    def resolve_spare_model_name(self, rm_number: str) -> str:
        """
        Summary:
            指定された背番号に対応する型番をR指定予備品マスタから解決します。
        Description:
            r_spare_master_map に該当背番号が存在し、model_name が非空であればその値を返却します。
            未登録または空文字の場合は空文字を返却します。
        Args:
            rm_number: str - 解決対象の背番号。
        Returns:
            str - 解決された型番文字列（未登録時は ""）。
        """
        master_info: dict[str, str] | None = self.r_spare_master_map.get(rm_number)
        if master_info is not None:
            return str(master_info.get("model_name", "")).strip()
        return ""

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
            入力値が候補と完全一致する場合は最新の全候補を、それ以外は filter_combobox() で
            部分一致絞り込み（空文字時は全件一致）を設定します。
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

    #region Private Methods
    def _rebuild_spare_model_candidates(self) -> None:
        """
        Summary:
            指定予備品の型番候補リストを再構築します。
        Description:
            model_candidates および r_spare_master_map 内の model_name を出現順・空文字除外・重複除去で
            結合し、spare_model_candidates を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for model in self.model_candidates:
            val: str = str(model).strip()
            if val and val not in seen:
                seen.add(val)
                candidates.append(val)
        for master_info in self.r_spare_master_map.values():
            val = str(master_info.get("model_name", "")).strip()
            if val and val not in seen:
                seen.add(val)
                candidates.append(val)
        self.spare_model_candidates = candidates
    #endregion


class FwsViewComponentChatTemplateDeviceRow:
    """
    Summary:
        機器情報テーブル明細行クラス。
    Description:
        テーブル内の1行分のウィジェット（ラック名Entry、ホスト名Entry、機種名Combobox、S/N Entry、削除Button）、
        2行目の手順書参照エリア（手順書リンク）、および3行目の交換予定パーツリストエリア（ttk.LabelFrame）を管理し、
        データの取得、機種名連動検索、候補の動的更新、および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        table: FwsViewComponentChatTemplateDeviceTable,
        current_row: int,
        rack_name: str = "",
        hostname: str = "",
        model_name: str = "",
        serial_number: str = "",
        planned_parts: list[dict[str, Any]] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親テーブル、配置行番号、初期表示値および交換予定パーツリストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            table: FwsViewComponentChatTemplateDeviceTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の先頭行番号。
            rack_name: str - 初期表示ラック名（デフォルト ""）。
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期選択機種名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            planned_parts: list[dict[str, Any]] | None - 配下に初期生成する交換予定パーツ辞書リスト（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplateDeviceTable = table
        """FwsViewComponentChatTemplateDeviceTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド先頭行番号"""
        self._rack_name: str = rack_name
        """str - 初期表示ラック名"""
        self._hostname: str = hostname
        """str - 初期表示ホスト名"""
        self._model_name: str = model_name
        """str - 初期選択機種名"""
        self._serial_number: str = serial_number
        """str - 初期表示シリアル番号"""
        self._planned_parts: list[dict[str, Any]] = list(planned_parts) if planned_parts else []
        """list[dict[str, Any]] - 配下に初期生成する交換予定パーツ辞書リスト"""
        self._manual_dirs: list[str] = []
        """list[str] - 検索ヒットした手順書フォルダパスリスト"""
        self._last_refreshed_model: str = ""
        """str - 直近で手順書検索を実行した機種名"""
        self.ent_rack_name: ttk.Entry
        """ttk.Entry - ラック名入力テキストボックス"""
        self.ent_hostname: ttk.Entry
        """ttk.Entry - ホスト名入力テキストボックス"""
        self.cmb_model: ttk.Combobox
        """ttk.Combobox - 機種名選択コンボボックス"""
        self.ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 明細行削除ボタン"""
        self.frm_manual: ttk.Frame
        """ttk.Frame - 手順書参照エリアフレーム"""
        self.txt_manual: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 手順書フォルダハイパーリンク"""
        self.part_rows: list[FwsViewComponentChatTemplateDevicePlannedPartRow] = []
        """list[FwsViewComponentChatTemplateDevicePlannedPartRow] - 配下交換予定パーツ明細行インスタンス保持リスト"""
        self.frm_planned_parts: ttk.LabelFrame
        """ttk.LabelFrame - 交換予定パーツリストエリアフレーム"""
        self.btn_add_part: ttk.Button
        """ttk.Button - パーツ追加ボタン"""
        self._part_row_counter: int = 1
        """int - 交換予定パーツグリッド行番号カウンタ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            機器明細行のUIを構築・配置します。
        Description:
            1行分の入力ウィジェット、手順書参照エリア、および交換予定パーツリストエリアを生成・初期化し、
            親テーブルのグリッドへ3行単位で配置します。
            初期交換予定パーツデータがあれば配下行を生成し、初期機種名に応じた手順書リンクを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_rack_name = ttk.Entry(self.table.frm_rows)
        self.ent_hostname = ttk.Entry(self.table.frm_rows)
        self.cmb_model = ttk.Combobox(
            self.table.frm_rows,
            values=self.table.model_candidates,
        )
        self.ent_serial = ttk.Entry(self.table.frm_rows)
        self.btn_delete = ttk.Button(
            self.table.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.ent_rack_name.insert(0, self._rack_name)
        self.ent_hostname.insert(0, self._hostname)
        self.cmb_model.set(self._model_name)
        self.ent_serial.insert(0, self._serial_number)

        self.ent_rack_name.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_hostname.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.cmb_model.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)
        self.ent_serial.grid(row=self.current_row, column=4, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=5, sticky="ew", padx=2, pady=2)

        self._create_docs_area()
        self._create_planned_parts_area()

        for item in self._planned_parts:
            self.add_part_row(
                part_name=item.get("part_name", ""),
                serial_number=item.get("serial_number", ""),
                manual_file_name=item.get("manual_file_name", ""),
                r_spares=item.get("r_spares", []),
            )

        self.cmb_model.bind("<KeyRelease>", self._on_model_key_release)
        self.cmb_model.bind("<<ComboboxSelected>>", self._on_model_selected)
        self.cmb_model.bind("<FocusOut>", self._on_model_focus_out)
        self.cmb_model.bind("<Return>", self._on_model_return)

        self._refresh_docs()

    def add_part_row(
        self,
        part_name: str = "",
        serial_number: str = "",
        manual_file_name: str = "",
        r_spares: list[dict[str, str]] | None = None,
    ) -> FwsViewComponentChatTemplateDevicePlannedPartRow:
        """
        Summary:
            配下の交換予定パーツ明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateDevicePlannedPartRow インスタンスを生成して交換予定パーツグリッドに配置し、
            明細行リストへ登録してそのインスタンスを返却します。
            各パーツ行は本体行と指定予備品エリア行の2行を占有するため、グリッド行カウンタを2加算します。
        Args:
            part_name: str - 初期選択交換パーツ名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            manual_file_name: str - 初期表示手順書ファイル名（デフォルト ""）。
            r_spares: list[dict[str, str]] | None - 配下に初期生成する指定予備品辞書リスト（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateDevicePlannedPartRow - 生成された交換予定パーツ明細行インスタンス。
        """
        part_row: FwsViewComponentChatTemplateDevicePlannedPartRow = (
            FwsViewComponentChatTemplateDevicePlannedPartRow(
                device_row=self,
                current_row=self._part_row_counter,
                part_name=part_name,
                serial_number=serial_number,
                manual_file_name=manual_file_name,
                r_spares=r_spares,
            )
        )
        part_row.build_ui()
        self._part_row_counter += 2
        self.part_rows.append(part_row)
        return part_row

    def clear_part_rows(self) -> None:
        """
        Summary:
            配下の交換予定パーツ明細行をすべてクリアします。
        Description:
            登録されている全パーツ明細行の delete メソッドを呼び出してウィジェットを破棄し、
            パーツ明細行リストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for part_row in list(self.part_rows):
            part_row.delete()
        self.part_rows.clear()

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            配下の全交換予定パーツ明細行の交換パーツ候補リストを更新します。
        Description:
            表示中の全交換予定パーツ明細行インスタンスの set_part_candidates を呼び出します。
        Args:
            candidates: list[str] - 設定する交換パーツ候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        for part_row in self.part_rows:
            part_row.set_part_candidates(candidates)

    def refresh_spare_candidates(self) -> None:
        """
        Summary:
            配下の全交換予定パーツ明細行の指定予備品候補リストを更新します。
        Description:
            表示中の全交換予定パーツ明細行インスタンスの refresh_spare_candidates を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for part_row in self.part_rows:
            part_row.refresh_spare_candidates()

    def delete(self) -> None:
        """
        Summary:
            明細行を破棄します。
        Description:
            配下の交換予定パーツ明細行および交換予定パーツエリアフレーム、自身が保持する全ウィジェット、
            手順書参照フレームを破棄し、内部保持データをクリアした上で親テーブルの rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.clear_part_rows()
        self.frm_planned_parts.destroy()
        self.ent_rack_name.destroy()
        self.ent_hostname.destroy()
        self.cmb_model.destroy()
        self.ent_serial.destroy()
        self.btn_delete.destroy()
        self.frm_manual.destroy()
        self._manual_dirs.clear()
        if self in self.table.rows:
            self.table.rows.remove(self)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            明細行の入力データを取得します。
        Description:
            ラック名、ホスト名、機種名、S/Nの各入力値の前後の空白を除去し、
            配下の交換予定パーツ明細行データリスト（planned_parts）を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 明細行データ辞書（rack_name, hostname, model_name, serial_number, planned_parts）。
        """
        return {
            "rack_name": str(self.ent_rack_name.get()).strip(),
            "hostname": str(self.ent_hostname.get()).strip(),
            "model_name": str(self.cmb_model.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
            "planned_parts": [part_row.get_data() for part_row in self.part_rows],
        }

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機種名候補リストを更新します。
        Description:
            コンボボックスの選択肢（values）を最新の候補リストで更新します。
        Args:
            candidates: list[str] - 設定する機種名候補文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_model.configure(values=candidates)
    #endregion

    #region Private Methods
    def _create_docs_area(self) -> None:
        """
        Summary:
            明細行直下の手順書参照エリアを構築・配置します。
        Description:
            枠線・padding のないプレーンなフレーム（frm_manual）を column 1〜5 に跨いで配置し、
            「手順書:」ラベルと手順書フォルダハイパーリンクを横並びで配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_manual = ttk.Frame(self.table.frm_rows)
        self.frm_manual.grid(
            row=self.current_row + 1,
            column=1,
            columnspan=5,
            sticky="ew",
            padx=2,
            pady=(0, 6),
        )
        self.frm_manual.columnconfigure(1, weight=1)

        lbl_manual_title: ttk.Label = ttk.Label(self.frm_manual, text="手順書:")
        lbl_manual_title.grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.txt_manual = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self.frm_manual,
            width=1,
        )
        self.txt_manual.set_callbacks(self._on_manual_link_click)
        self.txt_manual.grid(row=0, column=1, sticky="ew")

    def _create_planned_parts_area(self) -> None:
        """
        Summary:
            手順書参照エリア直下の交換予定パーツリストエリアを構築・配置します。
        Description:
            ttk.LabelFrame（frm_planned_parts）を 3 行目（column 1〜5）に配置し、
            5列構成（パーツ追加ボタン列、交換パーツ、シリアル、手順書ファイル名、操作）のヘッダー行を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_planned_parts = ttk.LabelFrame(
            self.table.frm_rows,
            text="交換予定パーツリスト",
            padding=4,
        )
        self.frm_planned_parts.grid(
            row=self.current_row + 2,
            column=1,
            columnspan=5,
            sticky="ew",
            padx=2,
            pady=(0, 8),
        )
        uniform_group: str = f"planned_part_cols_{self.current_row}"
        self.frm_planned_parts.columnconfigure(0, weight=0)
        self.frm_planned_parts.columnconfigure(1, weight=2, uniform=uniform_group)
        self.frm_planned_parts.columnconfigure(2, weight=2, uniform=uniform_group)
        self.frm_planned_parts.columnconfigure(3, weight=3, uniform=uniform_group)
        self.frm_planned_parts.columnconfigure(4, weight=0)

        self.btn_add_part = ttk.Button(
            self.frm_planned_parts,
            text="パーツ追加",
            width=10,
            command=self.add_part_row,
        )
        self.btn_add_part.grid(row=0, column=0, padx=(0, 4), pady=(0, 4))
        lbl_hdr_part: ttk.Label = ttk.Label(self.frm_planned_parts, text="交換パーツ", anchor=tk.W)
        lbl_hdr_part.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_serial: ttk.Label = ttk.Label(self.frm_planned_parts, text="シリアル", anchor=tk.W)
        lbl_hdr_serial.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_manual: ttk.Label = ttk.Label(self.frm_planned_parts, text="手順書ファイル名", anchor=tk.W)
        lbl_hdr_manual.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_planned_parts, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=4, sticky="ew", padx=2, pady=(0, 4))

    def _on_model_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            親テーブルの filter_combobox を用いて model_candidates から部分一致で候補を絞り込みます。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.table.filter_combobox(self.cmb_model, self.table.model_candidates)

    def _on_model_selected(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスの候補選択後に選択肢復元と手順書表示更新を行います。
        Description:
            次回ドロップダウン展開時に全機種候補を再選択できるよう選択肢を復元し、
            選択された機種名に対応する手順書リンク表示を更新します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_model.configure(values=self.table.model_candidates)
        self._refresh_docs()

    def _on_model_focus_out(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスのフォーカス喪失時に手順書表示を更新します。
        Description:
            入力確定した機種名に基づき手順書リンク表示を最新化します。
        Args:
            event: tk.Event - フォーカスアウトイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_docs()

    def _on_model_return(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスのEnterキー押下時に手順書表示を更新します。
        Description:
            入力確定した機種名に基づき手順書リンク表示を最新化します。
        Args:
            event: tk.Event - キーイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_docs()

    def _on_manual_link_click(self, _target: str) -> None:
        """
        Summary:
            手順書リンククリック時の通知処理を行います。
        Description:
            保持中の全手順書フォルダ候補パスおよび選択ダイアログ用タイトル・メッセージを親テーブルへ通知します。
        Args:
            _target: str - リンクに設定された先頭パス文字列。
        Returns:
            None - 戻り値なし。
        """
        self.table.notify_folder_click(
            list(self._manual_dirs),
            "手順書フォルダの選択",
            "該当する手順書フォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _refresh_docs(self) -> None:
        """
        Summary:
            現在の機種名入力値に応じて手順書表示を更新します。
        Description:
            直近検索済みの機種名と一致する場合は再検索せず早期終了します。
            機種名が入力されている場合はプロバイダから結果を取得し、空文字の場合は空リストを設定して手順書リンクを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        current_model: str = str(self.cmb_model.get()).strip()
        if current_model == self._last_refreshed_model:
            return
        self._last_refreshed_model = current_model

        self._manual_dirs = (
            list(self.table.get_device_docs(current_model).get("manual_dirs", []))
            if current_model
            else []
        )
        self._apply_manual_link()

    def _apply_manual_link(self) -> None:
        """
        Summary:
            手順書フォルダ候補パス数に応じてハイパーリンク表示を更新します。
        Description:
            0件時は空表示・クリック無効、1件時はパス表示、2件以上は先頭パス＋他件数表示に設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self._manual_dirs:
            self.txt_manual.set_link("", "")
        elif len(self._manual_dirs) == 1:
            self.txt_manual.set_link(self._manual_dirs[0], self._manual_dirs[0])
        else:
            self.txt_manual.set_link(
                self._manual_dirs[0],
                f"{self._manual_dirs[0]} (他 {len(self._manual_dirs) - 1} 件)",
            )
    #endregion


class FwsViewComponentChatTemplateDevicePlannedPartRow:
    """
    Summary:
        機器情報配下の交換予定パーツ明細行クラス。
    Description:
        1行分のウィジェット（交換パーツCombobox、シリアルEntry、手順書ファイル名Entry、削除Button）および
        2行目の指定予備品リストエリア（ttk.LabelFrame）を管理し、
        データの取得、交換パーツ候補の曖昧検索・動的更新、配下指定予備品明細行の管理、
        および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        device_row: FwsViewComponentChatTemplateDeviceRow,
        current_row: int,
        part_name: str = "",
        serial_number: str = "",
        manual_file_name: str = "",
        r_spares: list[dict[str, str]] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親機器明細行、配置行番号、初期表示値および指定予備品リストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            device_row: FwsViewComponentChatTemplateDeviceRow - 所属する親機器明細行インスタンス。
            current_row: int - グリッド配置先の先頭行番号。
            part_name: str - 初期選択交換パーツ名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            manual_file_name: str - 初期表示手順書ファイル名（デフォルト ""）。
            r_spares: list[dict[str, str]] | None - 配下に初期生成する指定予備品辞書リスト（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self.device_row: FwsViewComponentChatTemplateDeviceRow = device_row
        """FwsViewComponentChatTemplateDeviceRow - 所属する親機器明細行インスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド先頭行番号"""
        self._part_name: str = part_name
        """str - 初期選択交換パーツ名"""
        self._serial_number: str = serial_number
        """str - 初期表示シリアル番号"""
        self._manual_file_name: str = manual_file_name
        """str - 初期表示手順書ファイル名"""
        self._r_spares: list[dict[str, str]] = list(r_spares) if r_spares else []
        """list[dict[str, str]] - 配下に初期生成する指定予備品辞書リスト"""
        self.cmb_part: ttk.Combobox
        """ttk.Combobox - 交換パーツ選択コンボボックス"""
        self.ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
        self.ent_manual_file_name: ttk.Entry
        """ttk.Entry - 手順書ファイル名入力テキストボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 交換予定パーツ明細行削除ボタン"""
        self.frm_spares: ttk.LabelFrame
        """ttk.LabelFrame - 指定予備品リストエリアフレーム"""
        self.btn_add_spare: ttk.Button
        """ttk.Button - 予備品追加ボタン"""
        self.spare_rows: list[FwsViewComponentChatTemplateDevicePlannedPartSpareRow] = []
        """list[FwsViewComponentChatTemplateDevicePlannedPartSpareRow] - 配下指定予備品明細行インスタンス保持リスト"""
        self._spare_row_counter: int = 1
        """int - 指定予備品グリッド行番号カウンタ"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            交換予定パーツ明細行のUIを構築・配置します。
        Description:
            1行分の交換予定パーツウィジェットおよび2行目の指定予備品リストエリアを生成・初期化し、
            親機器行の frm_planned_parts グリッドに配置します。
            初期指定予備品データがあれば配下行を生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part = ttk.Combobox(
            self.device_row.frm_planned_parts,
            values=self.device_row.table.part_candidates,
        )
        self.ent_serial = ttk.Entry(self.device_row.frm_planned_parts)
        self.ent_manual_file_name = ttk.Entry(self.device_row.frm_planned_parts)
        self.btn_delete = ttk.Button(
            self.device_row.frm_planned_parts,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.cmb_part.set(self._part_name)
        self.ent_serial.insert(0, self._serial_number)
        self.ent_manual_file_name.insert(0, self._manual_file_name)

        self.cmb_part.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.ent_serial.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.ent_manual_file_name.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=4, sticky="ew", padx=2, pady=2)

        self._create_spares_area()

        for spare in self._r_spares:
            self.add_spare_row(
                rm_number=spare.get("rm_number", ""),
                model_name=spare.get("model_name", ""),
            )

        self.cmb_part.bind("<KeyRelease>", self._on_part_key_release)
        self.cmb_part.bind("<<ComboboxSelected>>", self._on_part_selected)

    def add_spare_row(
        self,
        rm_number: str = "",
        model_name: str = "",
    ) -> FwsViewComponentChatTemplateDevicePlannedPartSpareRow:
        """
        Summary:
            配下の指定予備品明細行を1行追加します。
        Description:
            FwsViewComponentChatTemplateDevicePlannedPartSpareRow インスタンスを生成して指定予備品グリッドに配置し、
            明細行リストへ登録してそのインスタンスを返却します。
        Args:
            rm_number: str - 初期選択背番号（デフォルト ""）。
            model_name: str - 初期選択型番（デフォルト ""）。
        Returns:
            FwsViewComponentChatTemplateDevicePlannedPartSpareRow - 生成された指定予備品明細行インスタンス。
        """
        spare_row: FwsViewComponentChatTemplateDevicePlannedPartSpareRow = (
            FwsViewComponentChatTemplateDevicePlannedPartSpareRow(
                part_row=self,
                current_row=self._spare_row_counter,
                rm_number=rm_number,
                model_name=model_name,
            )
        )
        spare_row.build_ui()
        self._spare_row_counter += 1
        self.spare_rows.append(spare_row)
        return spare_row

    def clear_spare_rows(self) -> None:
        """
        Summary:
            配下の指定予備品明細行をすべてクリアします。
        Description:
            登録されている全指定予備品明細行の delete メソッドを呼び出してウィジェットを破棄し、
            指定予備品明細行リストを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for spare_row in list(self.spare_rows):
            spare_row.delete()
        self.spare_rows.clear()

    def refresh_spare_candidates(self) -> None:
        """
        Summary:
            配下の全指定予備品明細行の候補リストを更新します。
        Description:
            表示中の全指定予備品明細行インスタンスの refresh_candidates を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for spare_row in self.spare_rows:
            spare_row.refresh_candidates()

    def delete(self) -> None:
        """
        Summary:
            交換予定パーツ明細行を破棄します。
        Description:
            配下の指定予備品明細行および指定予備品リストエリアフレーム、自身が保持する全ウィジェットを破棄し、
            親機器明細行の part_rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.clear_spare_rows()
        self.frm_spares.destroy()
        self.cmb_part.destroy()
        self.ent_serial.destroy()
        self.ent_manual_file_name.destroy()
        self.btn_delete.destroy()
        if self in self.device_row.part_rows:
            self.device_row.part_rows.remove(self)

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            交換予定パーツ明細行の入力データを取得します。
        Description:
            交換パーツ、シリアル、手順書ファイル名の各入力値の前後の空白を除去し、
            配下の指定予備品明細行データリスト（r_spares）を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 明細行データ辞書（part_name, serial_number, manual_file_name, r_spares）。
        """
        return {
            "part_name": str(self.cmb_part.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
            "manual_file_name": str(self.ent_manual_file_name.get()).strip(),
            "r_spares": [spare_row.get_data() for spare_row in self.spare_rows],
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
    def _create_spares_area(self) -> None:
        """
        Summary:
            交換予定パーツ明細行直下の指定予備品リストエリアを構築・配置します。
        Description:
            ttk.LabelFrame（frm_spares）を 2 行目（column 1〜4）に配置し、
            4列構成（予備品追加ボタン列、背番号、型番、操作）のヘッダー行を構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_spares = ttk.LabelFrame(
            self.device_row.frm_planned_parts,
            text="指定予備品リスト",
            padding=4,
        )
        self.frm_spares.grid(
            row=self.current_row + 1,
            column=1,
            columnspan=4,
            sticky="ew",
            padx=2,
            pady=(2, 6),
        )
        uniform_group: str = f"spare_cols_{self.device_row.current_row}_{self.current_row}"
        self.frm_spares.columnconfigure(0, weight=0)
        self.frm_spares.columnconfigure(1, weight=1, uniform=uniform_group)
        self.frm_spares.columnconfigure(2, weight=1, uniform=uniform_group)
        self.frm_spares.columnconfigure(3, weight=0)

        self.btn_add_spare = ttk.Button(
            self.frm_spares,
            text="予備品追加",
            width=10,
            command=self.add_spare_row,
        )
        self.btn_add_spare.grid(row=0, column=0, padx=(0, 4), pady=(0, 4))
        lbl_hdr_rm: ttk.Label = ttk.Label(self.frm_spares, text="背番号", anchor=tk.W)
        lbl_hdr_rm.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_model: ttk.Label = ttk.Label(self.frm_spares, text="型番", anchor=tk.W)
        lbl_hdr_model.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_spares, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))

    def _on_part_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            交換パーツコンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            テーブルの filter_combobox を用いて part_candidates から部分一致で候補を絞り込みます。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.device_row.table.filter_combobox(self.cmb_part, self.device_row.table.part_candidates)

    def _on_part_selected(self, event: tk.Event) -> None:
        """
        Summary:
            交換パーツコンボボックスの候補選択後に選択肢を全候補へ戻します。
        Description:
            テーブルの part_candidates をコンボボックスの選択肢へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part.configure(values=self.device_row.table.part_candidates)
    #endregion


class FwsViewComponentChatTemplateDevicePlannedPartSpareRow:
    """
    Summary:
        交換予定パーツ配下の指定予備品明細行クラス。
    Description:
        1行分のウィジェット（背番号Combobox、型番Combobox、削除Button）を管理し、
        データの取得、候補の曖昧検索・動的更新、背番号選択時の型番自動補完、
        および自身の破棄（self.delete）を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        part_row: FwsViewComponentChatTemplateDevicePlannedPartRow,
        current_row: int,
        rm_number: str = "",
        model_name: str = "",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親パーツ明細行、配置行番号、および初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            part_row: FwsViewComponentChatTemplateDevicePlannedPartRow - 所属する親パーツ明細行インスタンス。
            current_row: int - グリッド配置先の行番号。
            rm_number: str - 初期選択背番号（デフォルト ""）。
            model_name: str - 初期選択型番（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.part_row: FwsViewComponentChatTemplateDevicePlannedPartRow = part_row
        """FwsViewComponentChatTemplateDevicePlannedPartRow - 所属する親パーツ明細行インスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド行番号"""
        self._rm_number: str = rm_number
        """str - 初期選択背番号"""
        self._model_name: str = model_name
        """str - 初期選択型番"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - 背番号選択コンボボックス"""
        self.cmb_model: ttk.Combobox
        """ttk.Combobox - 型番選択コンボボックス"""
        self.btn_delete: ttk.Button
        """ttk.Button - 指定予備品明細行削除ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            指定予備品明細行のUIを構築・配置します。
        Description:
            1行分の指定予備品ウィジェットを生成・初期化し、親パーツ行の frm_spares グリッドに配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        self.cmb_rm_number = ttk.Combobox(
            self.part_row.frm_spares,
            values=table.rm_candidates,
            postcommand=self._on_rm_postcommand,
        )
        self.cmb_model = ttk.Combobox(
            self.part_row.frm_spares,
            values=table.spare_model_candidates,
            postcommand=self._on_model_postcommand,
        )
        self.btn_delete = ttk.Button(
            self.part_row.frm_spares,
            text="削除",
            width=6,
            command=self.delete,
        )

        self.cmb_rm_number.set(self._rm_number)
        self.cmb_model.set(self._model_name)

        self.cmb_rm_number.grid(row=self.current_row, column=1, sticky="ew", padx=2, pady=2)
        self.cmb_model.grid(row=self.current_row, column=2, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=self.current_row, column=3, sticky="ew", padx=2, pady=2)

        self.cmb_rm_number.bind("<KeyRelease>", self._on_rm_key_release)
        self.cmb_rm_number.bind("<<ComboboxSelected>>", self._on_rm_selected)
        self.cmb_model.bind("<KeyRelease>", self._on_model_key_release)
        self.cmb_model.bind("<<ComboboxSelected>>", self._on_model_selected)

    def delete(self) -> None:
        """
        Summary:
            指定予備品明細行を破棄します。
        Description:
            自身が保持する全ウィジェットを破棄し、親パーツ明細行の spare_rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.destroy()
        self.cmb_model.destroy()
        self.btn_delete.destroy()
        if self in self.part_row.spare_rows:
            self.part_row.spare_rows.remove(self)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            指定予備品明細行の入力データを取得します。
        Description:
            背番号、型番の各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 明細行データ辞書（rm_number, model_name）。
        """
        return {
            "rm_number": str(self.cmb_rm_number.get()).strip(),
            "model_name": str(self.cmb_model.get()).strip(),
        }

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号および型番コンボボックスの候補一覧を最新化します。
        Description:
            親テーブルの rm_candidates および spare_model_candidates で各コンボボックスの選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        self.cmb_rm_number.configure(values=table.rm_candidates)
        self.cmb_model.configure(values=table.spare_model_candidates)
    #endregion

    #region Private Methods
    def _on_rm_postcommand(self) -> None:
        """
        Summary:
            背番号コンボボックスのドロップダウン展開前処理を行います。
        Description:
            入力状態に応じて全候補または部分一致絞り込み候補を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        table.refresh_dropdown_values(self.cmb_rm_number, table.rm_candidates)

    def _on_rm_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            背番号コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            テーブルの filter_combobox を用いて rm_candidates から部分一致で候補を絞り込みます。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        table.filter_combobox(self.cmb_rm_number, table.rm_candidates)

    def _on_rm_selected(self, event: tk.Event) -> None:
        """
        Summary:
            背番号コンボボックスの候補選択後に全候補へ復元し、型番を自動補完します。
        Description:
            テーブルの rm_candidates を選択肢へ復元し、選択された背番号に対応する型番が
            マスタに登録されていれば型番コンボボックスへ設定します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        self.cmb_rm_number.configure(values=table.rm_candidates)
        resolved_model: str = table.resolve_spare_model_name(str(self.cmb_rm_number.get()).strip())
        if resolved_model:
            self.cmb_model.set(resolved_model)

    def _on_model_postcommand(self) -> None:
        """
        Summary:
            型番コンボボックスのドロップダウン展開前処理を行います。
        Description:
            入力状態に応じて全候補または部分一致絞り込み候補を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        table.refresh_dropdown_values(self.cmb_model, table.spare_model_candidates)

    def _on_model_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            型番コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            テーブルの filter_combobox を用いて spare_model_candidates から部分一致で候補を絞り込みます。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        table.filter_combobox(self.cmb_model, table.spare_model_candidates)

    def _on_model_selected(self, event: tk.Event) -> None:
        """
        Summary:
            型番コンボボックスの候補選択後に選択肢を全候補へ戻します。
        Description:
            テーブルの spare_model_candidates をコンボボックスの選択肢へ復元します。
        Args:
            event: tk.Event - コンボボックス選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        table: FwsViewComponentChatTemplateDeviceTable = self.part_row.device_row.table
        self.cmb_model.configure(values=table.spare_model_candidates)
    #endregion
#endregion
