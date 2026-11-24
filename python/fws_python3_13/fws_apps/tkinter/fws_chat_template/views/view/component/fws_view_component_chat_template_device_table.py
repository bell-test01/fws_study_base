"""
Summary:
    機器情報テーブルおよび明細行コンポーネントモジュール。
Description:
    行追加・削除・データ取得・一括設定を提供する専用コンポーネント FwsViewComponentChatTemplateDeviceTable、
    およびラック名、ホスト名、機種名、S/N、削除操作を備えた機器明細行の自律クラス FwsViewComponentChatTemplateDeviceRow を定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.tkinter.util import (
    fws_util_lib_style,
    fws_util_lib_tkinter,
)
from fws_lib.tkinter.views.view.component import fws_view_component_lib_hyperlink
#endregion

#region classes
class FwsViewComponentChatTemplateDeviceTable(ttk.Frame):
    """
    Summary:
        機器情報テーブルコンポーネントクラス。
    Description:
        ttk.Frame を継承し、上部ツールバー（行追加ボタン）およびテーブルコンテナ（グリッド配置明細行）を
        一体化した自律型GUIテーブルコンポーネントを提供します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        model_candidates: list[str] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            機器情報テーブルの各ウィジェット（ツールバー、テーブルコンテナ）を初期化します。
            初期表示状態では明細行は0行です。
        Args:
            parent: Any - 親ウィジェット。
            model_candidates: list[str] | None - 機種名候補リスト（デフォルト None）。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.btn_add: ttk.Button
        """ttk.Button - 行追加ボタン"""
        self.sep_device: ttk.Separator
        """ttk.Separator - ツールバー下部セパレーター"""
        self.frm_rows: ttk.Frame
        """ttk.Frame - 明細行配置テーブルコンテナフレーム"""
        self.rows: list[FwsViewComponentChatTemplateDeviceRow] = []
        """list[FwsViewComponentChatTemplateDeviceRow] - 明細行インスタンス保持リスト"""
        self.model_candidates: list[str] = model_candidates if model_candidates is not None else []
        """list[str] - 機種名候補リスト"""
        self._row_counter: int = 1
        """int - グリッド行番号カウンタ"""
        self._device_docs_provider: Callable[[str], dict[str, Any]]
        """Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None]
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
        self._on_file_double_click: Callable[[str], None]
        """Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数"""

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
        self.sep_device = ttk.Separator(self, orient=tk.HORIZONTAL)
        self.sep_device.pack(side=tk.TOP, fill=tk.X, padx=3, pady=(2, 6))

        # 3. テーブルコンテナ（タイトル行および明細行配置フレーム）
        self.frm_rows = ttk.Frame(self)
        self.frm_rows.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
        self.frm_rows.columnconfigure(0, weight=1, uniform="device_cols")
        self.frm_rows.columnconfigure(1, weight=3, uniform="device_cols")
        self.frm_rows.columnconfigure(2, weight=2, uniform="device_cols")
        self.frm_rows.columnconfigure(3, weight=3, uniform="device_cols")
        self.frm_rows.columnconfigure(4, weight=0)

        # タイトル行（Row 0）
        lbl_hdr_rack: ttk.Label = ttk.Label(self.frm_rows, text="ラック名", anchor=tk.W)
        lbl_hdr_rack.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_hostname: ttk.Label = ttk.Label(self.frm_rows, text="ホスト名", anchor=tk.W)
        lbl_hdr_hostname.grid(row=0, column=1, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_model: ttk.Label = ttk.Label(self.frm_rows, text="機種名", anchor=tk.W)
        lbl_hdr_model.grid(row=0, column=2, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_serial: ttk.Label = ttk.Label(self.frm_rows, text="S/N", anchor=tk.W)
        lbl_hdr_serial.grid(row=0, column=3, sticky="ew", padx=2, pady=(0, 4))
        lbl_hdr_action: ttk.Label = ttk.Label(self.frm_rows, text="操作", anchor=tk.CENTER, width=6)
        lbl_hdr_action.grid(row=0, column=4, sticky="ew", padx=2, pady=(0, 4))
    #endregion

    #region Public Methods
    def set_callbacks(
        self,
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
        on_file_double_click: Callable[[str], None],
    ) -> None:
        """
        Summary:
            各種イベントコールバックおよびプロバイダを設定します。
        Description:
            機種別ドキュメント取得プロバイダ、フォルダリンククリック時コールバック、
            およびチェックシートファイルダブルクリック時コールバックを登録します。
        Args:
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書・チェックシート探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
            on_file_double_click: Callable[[str], None] - チェックシートファイルダブルクリック時コールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._device_docs_provider = device_docs_provider
        self._on_folder_click = on_folder_click
        self._on_file_double_click = on_file_double_click

    def get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定機種名に紐づく手順書・チェックシート情報を取得します。
        Description:
            登録されている _device_docs_provider コールバックを呼び出して探索結果辞書を返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs, checksheet_dirs, checksheet_files を含む辞書。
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

    def notify_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            チェックシートファイルダブルクリックイベントを上位コールバックへ通知します。
        Description:
            登録されている _on_file_double_click コールバックを呼び出します。
        Args:
            file_path: str - ダブルクリックされたファイルの実パス。
        Returns:
            None - 戻り値なし。
        """
        self._on_file_double_click(file_path)

    def add_row(
        self,
        rack_name: str = "",
        hostname: str = "",
        model_name: str = "",
        serial_number: str = "",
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
        )
        self._row_counter += 2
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
            ホスト名、機種名、S/Nの辞書リストとして返却します。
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
                rack_name=item.get("rack_name", ""),
                hostname=item.get("hostname", ""),
                model_name=item.get("model_name", ""),
                serial_number=item.get("serial_number", ""),
            )

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器機種候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新し、表示中の全明細行インスタンスの選択肢に即座に反映します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        for row in self.rows:
            row.set_model_candidates(self.model_candidates)
    #endregion


class FwsViewComponentChatTemplateDeviceRow:
    """
    Summary:
        機器情報テーブル明細行クラス。
    Description:
        テーブル内の1行分のウィジェット（ラック名Entry、ホスト名Entry、機種名Combobox、S/N Entry、削除Button）および
        2行目のドキュメント参照エリア（手順書リンク、チェックシートリンク、チェックシートファイル一覧Treeview）を管理し、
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
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            1行分の入力ウィジェットおよび直下のドキュメント参照フレームを生成・初期化し、親テーブルのグリッドへ2行単位で配置します。
            削除ボタン押下時のコマンドとして自身の delete メソッドを設定し、初期機種名が指定されている場合はドキュメント一覧を反映します。
        Args:
            table: FwsViewComponentChatTemplateDeviceTable - 所属する親テーブルインスタンス。
            current_row: int - グリッド配置先の先頭行番号。
            rack_name: str - 初期表示ラック名（デフォルト ""）。
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期選択機種名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
        Returns:
            None - 戻り値なし。
        """
        self.table: FwsViewComponentChatTemplateDeviceTable = table
        """FwsViewComponentChatTemplateDeviceTable - 所属する親テーブルインスタンス"""
        self.current_row: int = current_row
        """int - 配置先のグリッド先頭行番号"""
        self._manual_dirs: list[str] = []
        """list[str] - 検索ヒットした手順書フォルダパスリスト"""
        self._checksheet_dirs: list[str] = []
        """list[str] - 検索ヒットしたチェックシートフォルダパスリスト"""
        self._file_path_by_iid: dict[str, str] = {}
        """dict[str, str] - Treeview行IDと実ファイルパスの対応辞書"""
        self._last_refreshed_model: str = ""
        """str - 直近でドキュメント検索を実行した機種名"""
        self.ent_rack_name: ttk.Entry = ttk.Entry(table.frm_rows)
        """ttk.Entry - ラック名入力テキストボックス"""
        self.ent_hostname: ttk.Entry = ttk.Entry(table.frm_rows)
        """ttk.Entry - ホスト名入力テキストボックス"""
        self.cmb_model: ttk.Combobox = ttk.Combobox(
            table.frm_rows,
            values=table.model_candidates,
        )
        """ttk.Combobox - 機種名選択コンボボックス"""
        self.ent_serial: ttk.Entry = ttk.Entry(table.frm_rows)
        """ttk.Entry - シリアル番号入力テキストボックス"""
        self.btn_delete: ttk.Button = ttk.Button(
            table.frm_rows,
            text="削除",
            width=6,
            command=self.delete,
        )
        """ttk.Button - 明細行削除ボタン"""
        self.frm_docs: ttk.Frame
        """ttk.Frame - 手順書・チェックシート参照エリアフレーム"""
        self.txt_manual: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 手順書フォルダハイパーリンク"""
        self.txt_checksheet: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - チェックシートフォルダハイパーリンク"""
        self.trv_checksheet_files: ttk.Treeview
        """ttk.Treeview - チェックシートファイル一覧ツリービュー"""

        self.ent_rack_name.insert(0, rack_name)
        self.ent_hostname.insert(0, hostname)
        self.cmb_model.set(model_name)
        self.ent_serial.insert(0, serial_number)

        self.ent_rack_name.grid(row=current_row, column=0, sticky="ew", padx=2, pady=2)
        self.ent_hostname.grid(row=current_row, column=1, sticky="ew", padx=2, pady=2)
        self.cmb_model.grid(row=current_row, column=2, sticky="ew", padx=2, pady=2)
        self.ent_serial.grid(row=current_row, column=3, sticky="ew", padx=2, pady=2)
        self.btn_delete.grid(row=current_row, column=4, sticky="ew", padx=2, pady=2)

        self._create_docs_area()

        self.cmb_model.bind("<KeyRelease>", self._on_model_key_release)
        self.cmb_model.bind("<<ComboboxSelected>>", self._on_model_selected)
        self.cmb_model.bind("<FocusOut>", self._on_model_focus_out)
        self.cmb_model.bind("<Return>", self._on_model_return)

        if model_name.strip():
            self._refresh_docs()

    def _create_docs_area(self) -> None:
        """
        Summary:
            明細行直下のドキュメント参照エリアを構築・配置します。
        Description:
            手順書リンク、チェックシートリンク、および縦横スクロールバー付きチェックシートファイル一覧 Treeview を
            枠付きフレーム（frm_docs）内に配置し、テーマ適用およびダブルクリックイベントのバインドを行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_docs = ttk.Frame(
            self.table.frm_rows,
            padding=4,
            style="Border.TFrame",
        )
        self.frm_docs.grid(
            row=self.current_row + 1,
            column=0,
            columnspan=5,
            sticky="ew",
            padx=2,
            pady=(0, 6),
        )
        self.frm_docs.columnconfigure(1, weight=1)

        lbl_manual_title: ttk.Label = ttk.Label(self.frm_docs, text="手順書:")
        lbl_manual_title.grid(row=0, column=0, sticky="nw", padx=(0, 6), pady=(0, 4))
        self.txt_manual = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self.frm_docs,
            width=1,
        )
        self.txt_manual.set_callbacks(self._on_manual_link_click)
        self.txt_manual.grid(row=0, column=1, sticky="ew", pady=(0, 4))

        lbl_checksheet_title: ttk.Label = ttk.Label(self.frm_docs, text="チェックシート:")
        lbl_checksheet_title.grid(row=1, column=0, sticky="nw", padx=(0, 6), pady=(0, 4))
        self.txt_checksheet = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self.frm_docs,
            width=1,
        )
        self.txt_checksheet.set_callbacks(self._on_checksheet_link_click)
        self.txt_checksheet.grid(row=1, column=1, sticky="ew", pady=(0, 4))

        lbl_files_title: ttk.Label = ttk.Label(self.frm_docs, text="チェックシートファイル:")
        lbl_files_title.grid(row=2, column=0, sticky="nw", padx=(0, 6), pady=0)

        frm_files: ttk.Frame = ttk.Frame(self.frm_docs)
        frm_files.grid(row=2, column=1, sticky="ew")
        frm_files.columnconfigure(0, weight=1)
        frm_files.rowconfigure(0, weight=1)

        self.trv_checksheet_files, scb_v, scb_h = fws_util_lib_tkinter.create_scrollable_treeview(frm_files)
        self.trv_checksheet_files.configure(
            columns=("file_name", "folder_name"),
            show="headings",
            height=4,
            selectmode="browse",
        )
        self.trv_checksheet_files.heading("file_name", text="ファイル名", anchor=tk.W)
        self.trv_checksheet_files.heading("folder_name", text="親フォルダ", anchor=tk.W)
        self.trv_checksheet_files.column("file_name", width=200, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.column("folder_name", width=160, anchor=tk.W, stretch=True)
        self.trv_checksheet_files.grid(row=0, column=0, sticky="nsew")
        scb_v.grid(row=0, column=1, sticky="ns")
        scb_h.grid(row=1, column=0, sticky="ew")

        fws_util_lib_style.apply_widget_theme(self.frm_docs)
        self.trv_checksheet_files.bind("<Double-1>", self._on_file_tree_double_click)
    #endregion

    #region Public Methods
    def delete(self) -> None:
        """
        Summary:
            明細行を破棄します。
        Description:
            自身が保持する全ウィジェットおよびドキュメント参照フレームを破棄し、
            内部保持データをクリアした上で親テーブルの rows リストから自身を除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_rack_name.destroy()
        self.ent_hostname.destroy()
        self.cmb_model.destroy()
        self.ent_serial.destroy()
        self.btn_delete.destroy()
        self.frm_docs.destroy()
        self._manual_dirs.clear()
        self._checksheet_dirs.clear()
        self._file_path_by_iid.clear()
        if self in self.table.rows:
            self.table.rows.remove(self)

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            明細行の入力データを取得します。
        Description:
            ラック名、ホスト名、機種名、S/Nの各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 明細行データ辞書（rack_name, hostname, model_name, serial_number）。
        """
        return {
            "rack_name": str(self.ent_rack_name.get()).strip(),
            "hostname": str(self.ent_hostname.get()).strip(),
            "model_name": str(self.cmb_model.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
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
    def _on_model_key_release(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスのキー入力時に候補を曖昧検索で絞り込みます。
        Description:
            入力された文字列を前後の空白除去および小文字化し、親テーブルの model_candidates から
            大文字小文字を無視した部分一致で候補を絞り込んでコンボボックスの選択肢へ設定します。
        Args:
            event: tk.Event - キーリリースイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        norm_key: str = str(self.cmb_model.get()).strip().lower()
        filtered: list[str] = [item for item in self.table.model_candidates if norm_key in item.lower()]
        self.cmb_model.configure(values=filtered)

    def _on_model_selected(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスの候補選択後に選択肢復元とドキュメント更新を行います。
        Description:
            次回ドロップダウン展開時に全機種候補を再選択できるよう選択肢を復元し、
            選択された機種名に対応する手順書・チェックシート表示を更新します。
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
            機種名コンボボックスのフォーカス喪失時にドキュメント表示を更新します。
        Description:
            入力確定した機種名に基づき手順書・チェックシート表示を最新化します。
        Args:
            event: tk.Event - フォーカスアウトイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_docs()

    def _on_model_return(self, event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスのEnterキー押下時にドキュメント表示を更新します。
        Description:
            入力確定した機種名に基づき手順書・チェックシート表示を最新化します。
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

    def _on_checksheet_link_click(self, _target: str) -> None:
        """
        Summary:
            チェックシートリンククリック時の通知処理を行います。
        Description:
            保持中の全チェックシートフォルダ候補パスおよび選択ダイアログ用タイトル・メッセージを親テーブルへ通知します。
        Args:
            _target: str - リンクに設定された先頭パス文字列。
        Returns:
            None - 戻り値なし。
        """
        self.table.notify_folder_click(
            list(self._checksheet_dirs),
            "チェックシートフォルダの選択",
            "該当するチェックシートフォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _on_file_tree_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            チェックシートファイル一覧のダブルクリック時に対象ファイルパスを通知します。
        Description:
            ダブルクリック位置の領域と行IDを検証し、ヘッダや余白を除外した上で
            該当行の実ファイルパスを親テーブルへ通知します。
        Args:
            event: tk.Event - ダブルクリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        region: str = self.trv_checksheet_files.identify_region(event.x, event.y)
        if region in ("heading", "separator", "nothing"):
            return
        clicked_iid: str = self.trv_checksheet_files.identify_row(event.y)
        if not clicked_iid:
            return
        file_path: str = self._file_path_by_iid.get(clicked_iid, "")
        if file_path:
            self.table.notify_file_double_click(file_path)

    def _refresh_docs(self) -> None:
        """
        Summary:
            現在の機種名入力値に応じて手順書・チェックシート表示を更新します。
        Description:
            直近検索済みの機種名と一致する場合は再検索せず早期終了します。
            空文字に変わった場合は即座に全クリアし、非空の場合はプロバイダから結果を取得して各UIを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        current_model: str = str(self.cmb_model.get()).strip()
        if current_model == self._last_refreshed_model:
            return
        self._last_refreshed_model = current_model

        if not current_model:
            self._clear_docs()
            return

        docs: dict[str, Any] = self.table.get_device_docs(current_model)
        self._manual_dirs = list(docs.get("manual_dirs", []))
        self._checksheet_dirs = list(docs.get("checksheet_dirs", []))
        checksheet_files: list[dict[str, str]] = list(docs.get("checksheet_files", []))

        self._apply_folder_link(self.txt_manual, self._manual_dirs)
        self._apply_folder_link(self.txt_checksheet, self._checksheet_dirs)
        self._populate_checksheet_files(checksheet_files)

    def _clear_docs(self) -> None:
        """
        Summary:
            ドキュメント参照エリアの表示内容および保持候補を全クリアします。
        Description:
            手順書・チェックシートの保持パス辞書・リスト、ハイパーリンク表示、およびTreeview行を空状態にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._manual_dirs.clear()
        self._checksheet_dirs.clear()
        self._file_path_by_iid.clear()
        self.txt_manual.set_link("", "")
        self.txt_checksheet.set_link("", "")
        self.trv_checksheet_files.delete(*self.trv_checksheet_files.get_children())

    def _apply_folder_link(
        self,
        link_widget: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink,
        paths: list[str],
    ) -> None:
        """
        Summary:
            候補フォルダパス数に応じてハイパーリンク表示を更新します。
        Description:
            0件時は空表示・クリック無効、1件時はパス表示、2件以上は先頭パス＋他件数表示に設定します。
        Args:
            link_widget: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 更新対象のハイパーリンクウィジェット。
            paths: list[str] - 候補フォルダパスの文字列リスト。
        Returns:
            None - 戻り値なし。
        """
        if not paths:
            link_widget.set_link("", "")
        elif len(paths) == 1:
            link_widget.set_link(paths[0], paths[0])
        else:
            link_widget.set_link(paths[0], f"{paths[0]} (他 {len(paths) - 1} 件)")

    def _populate_checksheet_files(self, checksheet_files: list[dict[str, str]]) -> None:
        """
        Summary:
            チェックシートファイル一覧Treeviewに検索結果を投入します。
        Description:
            既存行および行IDマップをクリアした上で、偶数・奇数行に応じたストライプタグ（even/odd）を付与して挿入します。
        Args:
            checksheet_files: list[dict[str, str]] - チェックシートファイル情報辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.trv_checksheet_files.delete(*self.trv_checksheet_files.get_children())
        self._file_path_by_iid.clear()

        for idx, item in enumerate(checksheet_files):
            row_tag: str = "even" if idx % 2 == 0 else "odd"
            iid: str = self.trv_checksheet_files.insert(
                "",
                tk.END,
                values=(item.get("file_name", ""), item.get("folder_name", "")),
                tags=(row_tag,),
            )
            self._file_path_by_iid[iid] = item.get("file_path", "")
    #endregion
#endregion
