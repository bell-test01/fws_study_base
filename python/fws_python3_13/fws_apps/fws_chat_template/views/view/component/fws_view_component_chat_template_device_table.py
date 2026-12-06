"""
Summary:
    機器情報ブロックリストおよび機器・交換予定パーツ・指定予備品の3階層ブロックコンポーネントモジュール。
Description:
    枠付きブロック・直下追加ボタン・「⠿」限定ドラッグ＆ドロップ並び替えを提供する
    FwsViewComponentChatTemplateBlockList および FwsViewComponentChatTemplateDraggableBlockBase を基盤とし、
    親コンテナ FwsViewComponentChatTemplateDeviceTable、機器ブロック
    FwsViewComponentChatTemplateDeviceRow、交換予定パーツブロック
    FwsViewComponentChatTemplateDevicePlannedPartRow、および指定予備品ブロック
    FwsViewComponentChatTemplateDevicePlannedPartSpareRow をトップダウン順で定義します。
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

from fws_lib.tkinter.views.view.component import fws_view_component_lib_hyperlink

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_block_list,
)
#endregion


#region classes
class FwsViewComponentChatTemplateDeviceTable(ttk.Frame):
    """
    Summary:
        機器情報ブロックリストコンポーネントクラス。
    Description:
        ttk.Frame を継承し、初期空1ブロック表示・直下「機器追加」ボタンによる直後挿入・
        「⠿」限定ドラッグ＆ドロップ並び替え・最後の1件クリアを備えた3階層ブロックリストコンテナと、
        機種候補・交換パーツ候補・R指定予備品マスタ管理および手順書・フォルダ通知連携を提供します。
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
            基底フレームおよび候補リスト・コールバック初期値を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self.blk_devices: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 機器ブロックリスト"""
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
        self._device_docs_provider: Callable[[str], dict[str, Any]] = self._default_device_docs_provider
        """Callable[[str], dict[str, Any]] - 機種別手順書探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None] = self._default_on_folder_click
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            FwsViewComponentChatTemplateBlockList を生成して build_ui() を実行し、
            セクション見出しなしで初期空1ブロック＋直下「機器追加」ボタン構成を縦余白なしで配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_devices = (
            fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
                self,
                block_factory=self._create_device_block,
                add_button_text="機器追加",
            )
        )
        self.blk_devices.build_ui()
        self.blk_devices.pack(fill=tk.X, pady=0)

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

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器機種候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新し、指定予備品型番候補リストを再構築した上で、
            表示中の全機器ブロックおよび配下指定予備品候補へ即座に反映します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        self._rebuild_spare_model_candidates()
        for row in self.blk_devices.blocks:
            if isinstance(row, FwsViewComponentChatTemplateDeviceRow):
                row.refresh_candidates()
                row.refresh_spare_candidates()

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            交換パーツ候補リストを設定・更新します。
        Description:
            内部の part_candidates を更新し、表示中の全機器ブロックおよび配下交換予定パーツブロックの
            選択肢へ即座に反映します。
        Args:
            candidates: list[str] - 設定する交換パーツ名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.part_candidates = list(candidates)
        for row in self.blk_devices.blocks:
            if isinstance(row, FwsViewComponentChatTemplateDeviceRow):
                row.refresh_part_candidates()

    def set_r_spare_master_map(self, master_map: dict[str, dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタ辞書を設定・更新します。
        Description:
            r_spare_master_map、rm_candidates、および spare_model_candidates を更新し、
            表示中の全機器ブロック配下の指定予備品ブロック候補へ即座に反映します。
        Args:
            master_map: dict[str, dict[str, str]] - R指定予備品マスタ辞書。
        Returns:
            None - 戻り値なし。
        """
        self.r_spare_master_map = dict(master_map)
        self.rm_candidates = [str(rm) for rm in master_map.keys() if rm]
        self._rebuild_spare_model_candidates()
        for row in self.blk_devices.blocks:
            if isinstance(row, FwsViewComponentChatTemplateDeviceRow):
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

    def clear_rows(self) -> None:
        """
        Summary:
            機器ブロックリストを初期状態（機器空1ブロック・交換予定パーツ0件）へリセットします。
        Description:
            ブロックリストへ空リストを設定し、初期の機器空1ブロック状態（配下交換予定パーツ0件）を再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.blk_devices.set_data([])

    def get_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全機器ブロックの入力データを取得します。
        Description:
            現在表示されている各機器ブロックの get_data() を呼び出し、
            ラック名・ホスト名・機種名・S/N・交換予定パーツリストの辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - 機器ブロックデータ辞書リスト。
        """
        return self.blk_devices.get_data()

    def set_data(self, data_list: list[dict[str, Any]]) -> None:
        """
        Summary:
            機器ブロックデータを一括設定します。
        Description:
            渡されたデータリストを基に3階層ブロックリストを再構築します。
            空リストの場合は機器空1ブロック（配下交換予定パーツ0件）が補完表示されます。
        Args:
            data_list: list[dict[str, Any]] - 設定する機器データの辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.blk_devices.set_data(data_list)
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
        master_models: list[str] = [
            str(master_info.get("model_name", ""))
            for master_info in self.r_spare_master_map.values()
        ]
        self.spare_model_candidates = (
            fws_view_component_chat_template_block_list.rebuild_unique_candidates(
                self.model_candidates,
                master_models,
            )
        )

    def _create_device_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateDeviceRow:
        """
        Summary:
            機器ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data からラック名・ホスト名・機種名・S/N・交換予定パーツを取り出し、
            FwsViewComponentChatTemplateDeviceRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 機器ブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateDeviceRow - 生成された機器ブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateDeviceRow(
            master=master,
            block_list=block_list,
            table=self,
            rack_name=str(data.get("rack_name", "")),
            hostname=str(data.get("hostname", "")),
            model_name=str(data.get("model_name", "")),
            serial_number=str(data.get("serial_number", "")),
            planned_parts=data.get("planned_parts"),
        )

    def _default_device_docs_provider(self, _model_name: str) -> dict[str, Any]:
        """
        Summary:
            コールバック未設定時の初期手順書プロバイダです。
        Description:
            set_callbacks() 呼び出し前の初期UI構築時に空の手順書結果辞書を返却します。
        Args:
            _model_name: str - 検索対象機種名（未使用）。
        Returns:
            dict[str, Any] - 空の manual_dirs リストを含む辞書。
        """
        return {"manual_dirs": []}

    def _default_on_folder_click(
        self,
        _folder_paths: list[str],
        _title: str,
        _message: str,
    ) -> None:
        """
        Summary:
            コールバック未設定時の初期フォルダクリックハンドラです。
        Description:
            set_callbacks() 呼び出し前のデフォルト処理として何も行いません。
        Args:
            _folder_paths: list[str] - 対象フォルダパスリスト（未使用）。
            _title: str - ダイアログタイトル（未使用）。
            _message: str - 案内メッセージ（未使用）。
        Returns:
            None - 戻り値なし。
        """
        return None
    #endregion


class FwsViewComponentChatTemplateDeviceRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        機器情報ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダ、縦積み2行構成（列比率 2:3:3:3）の機器入力欄
        （ラック名・ホスト名・機種名・S/N）、手順書ハイパーリンク行、
        および配下の交換予定パーツブロックリスト（FwsViewComponentChatTemplateBlockList）を管理し、
        入力クリア・データ取得・機種名連動検索・候補更新を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        table: FwsViewComponentChatTemplateDeviceTable,
        rack_name: str = "",
        hostname: str = "",
        model_name: str = "",
        serial_number: str = "",
        planned_parts: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親テーブル参照、初期表示値および配下交換予定パーツリストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 機器を管理する親ブロックリスト。
            table: FwsViewComponentChatTemplateDeviceTable - 親テーブルコンポーネント。
            rack_name: str - 初期表示ラック名（デフォルト ""）。
            hostname: str - 初期表示ホスト名（デフォルト ""）。
            model_name: str - 初期選択機種名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            planned_parts: list[dict[str, Any]] | None - 配下に初期生成する交換予定パーツ辞書リスト（デフォルト None）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="機器 #", **kwargs)
        self.table: FwsViewComponentChatTemplateDeviceTable = table
        """FwsViewComponentChatTemplateDeviceTable - 所属する親テーブルコンポーネント"""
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
        self.frm_manual: ttk.Frame
        """ttk.Frame - 手順書参照エリアフレーム"""
        self.txt_manual: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 手順書フォルダハイパーリンク"""
        self.blk_planned_parts: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 配下交換予定パーツブロックリスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            機器ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダ、縦積み2行構成（2:3:3:3）の入力欄、手順書参照エリア、
            「・交換予定パーツ」見出し、およびインデントされた配下交換予定パーツブロックリストを構築・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("device_fields", (2, 3, 3, 3))
        self.ent_rack_name = self._add_grid_labeled_field(
            frm_fields,
            0,
            "ラック名:",
            ttk.Entry,
        )
        self.ent_hostname = self._add_grid_labeled_field(
            frm_fields,
            1,
            "ホスト名:",
            ttk.Entry,
        )
        self.cmb_model = self._add_grid_labeled_field(
            frm_fields,
            2,
            "機種名:",
            ttk.Combobox,
        )
        self.ent_serial = self._add_grid_labeled_field(
            frm_fields,
            3,
            "S/N:",
            ttk.Entry,
            is_last=True,
        )

        self.ent_rack_name.insert(0, self._rack_name)
        self.ent_hostname.insert(0, self._hostname)
        self.cmb_model.set(self._model_name)
        self.ent_serial.insert(0, self._serial_number)

        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_model,
            self._get_model_candidates,
            on_selected=self._refresh_docs,
        )
        self.cmb_model.bind("<FocusOut>", self._on_model_confirm, add="+")
        self.cmb_model.bind("<Return>", self._on_model_confirm, add="+")

        self.frm_manual = ttk.Frame(self)
        self.frm_manual.pack(fill=tk.X, pady=(1, 1))
        self.frm_manual.columnconfigure(1, weight=1)
        ttk.Label(self.frm_manual, text="手順書:", anchor=tk.W).grid(
            row=0,
            column=0,
            sticky=tk.W,
            padx=(0, 6),
        )
        self.txt_manual = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            self.frm_manual,
            width=1,
        )
        self.txt_manual.set_callbacks(self._on_manual_link_click)
        self.txt_manual.grid(row=0, column=1, sticky=tk.EW)

        ttk.Label(self, text="・交換予定パーツ", anchor=tk.W).pack(fill=tk.X, pady=(1, 0))
        self.blk_planned_parts = (
            fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
                self,
                block_factory=self._create_planned_part_block,
                add_button_text="パーツ追加",
                allow_empty=True,
            )
        )
        self.blk_planned_parts.build_ui(initial_data=self._planned_parts)
        self.blk_planned_parts.pack(
            fill=tk.X,
            padx=(self.table.INDENT_PX, 0),
            pady=(1, 0),
        )

        self._refresh_docs()

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に機器入力項目・手順書・配下交換予定パーツを初期状態へクリアします。
        Description:
            ラック名・ホスト名・機種名・S/Nを空にして機種候補を復元し、
            手順書リンク表示をクリアした上で配下交換予定パーツブロックリストを0件へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_rack_name.delete(0, tk.END)
        self.ent_hostname.delete(0, tk.END)
        self.cmb_model.set("")
        self.ent_serial.delete(0, tk.END)
        self.refresh_candidates()
        self._refresh_docs()
        self.blk_planned_parts.set_data([])

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            機器ブロックの入力データを取得します。
        Description:
            ラック名・ホスト名・機種名・S/Nの各入力値の前後の空白を除去し、
            配下の交換予定パーツブロックリストデータ（planned_parts）を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 機器ブロックデータ辞書（rack_name, hostname, model_name, serial_number, planned_parts）。
        """
        return {
            "rack_name": str(self.ent_rack_name.get()).strip(),
            "hostname": str(self.ent_hostname.get()).strip(),
            "model_name": str(self.cmb_model.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
            "planned_parts": self.blk_planned_parts.get_data(),
        }

    def refresh_candidates(self) -> None:
        """
        Summary:
            機種名コンボボックスの候補一覧を最新化します。
        Description:
            親テーブルの model_candidates を取得して cmb_model の選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_model.configure(values=self._get_model_candidates())

    def refresh_part_candidates(self) -> None:
        """
        Summary:
            配下の全交換予定パーツブロックの交換パーツ候補一覧を最新化します。
        Description:
            表示中の全交換予定パーツブロックの refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for part_row in self.blk_planned_parts.blocks:
            if isinstance(part_row, FwsViewComponentChatTemplateDevicePlannedPartRow):
                part_row.refresh_candidates()

    def refresh_spare_candidates(self) -> None:
        """
        Summary:
            配下の全交換予定パーツブロック配下の指定予備品候補一覧を最新化します。
        Description:
            表示中の全交換予定パーツブロックの refresh_spare_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for part_row in self.blk_planned_parts.blocks:
            if isinstance(part_row, FwsViewComponentChatTemplateDevicePlannedPartRow):
                part_row.refresh_spare_candidates()
    #endregion

    #region Private Methods
    def _get_model_candidates(self) -> list[str]:
        """
        Summary:
            親テーブルから機種名候補リストを取得します。
        Description:
            self.table.model_candidates の一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 機種名候補文字列リスト。
        """
        return self.table.model_candidates

    def _create_planned_part_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateDevicePlannedPartRow:
        """
        Summary:
            交換予定パーツブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から交換パーツ名・シリアル・手順書ファイル名・指定予備品リストを取り出し、
            FwsViewComponentChatTemplateDevicePlannedPartRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 交換予定パーツブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateDevicePlannedPartRow - 生成された交換予定パーツブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateDevicePlannedPartRow(
            master=master,
            block_list=block_list,
            device_row=self,
            part_name=str(data.get("part_name", "")),
            serial_number=str(data.get("serial_number", "")),
            manual_file_name=str(data.get("manual_file_name", "")),
            r_spares=data.get("r_spares"),
        )

    def _on_model_confirm(self, _event: tk.Event) -> None:
        """
        Summary:
            機種名コンボボックスの入力確定時に手順書表示を更新します。
        Description:
            フォーカス喪失またはEnter押下時に入力確定された機種名に基づき手順書リンク表示を最新化します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト（未使用）。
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


class FwsViewComponentChatTemplateDevicePlannedPartRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        機器情報配下の交換予定パーツブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダ、縦積み2行構成（列比率 2:2:3）の入力欄
        （交換パーツCombobox・シリアルEntry・手順書ファイル名Entry）、
        および配下の指定予備品ブロックリスト（FwsViewComponentChatTemplateBlockList）を管理し、
        入力クリア・データ取得・候補更新を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        device_row: FwsViewComponentChatTemplateDeviceRow,
        part_name: str = "",
        serial_number: str = "",
        manual_file_name: str = "",
        r_spares: list[dict[str, str]] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親機器ブロック参照、初期表示値および配下指定予備品リストを保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 交換予定パーツを管理する親ブロックリスト。
            device_row: FwsViewComponentChatTemplateDeviceRow - 所属する親機器ブロックインスタンス。
            part_name: str - 初期選択交換パーツ名（デフォルト ""）。
            serial_number: str - 初期表示シリアル番号（デフォルト ""）。
            manual_file_name: str - 初期表示手順書ファイル名（デフォルト ""）。
            r_spares: list[dict[str, str]] | None - 配下に初期生成する指定予備品辞書リスト（デフォルト None）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="交換パーツ #", **kwargs)
        self.device_row: FwsViewComponentChatTemplateDeviceRow = device_row
        """FwsViewComponentChatTemplateDeviceRow - 所属する親機器ブロックインスタンス"""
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
        self.blk_spares: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList
        """fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 配下指定予備品ブロックリスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            交換予定パーツブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダ、縦積み2行構成（2:2:3）の交換パーツCombobox・シリアルEntry・手順書ファイル名Entry、
            「・指定予備品」見出し、およびインデントされた配下指定予備品ブロックリストを構築・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("planned_part_fields", (2, 2, 3))
        self.cmb_part = self._add_grid_labeled_field(
            frm_fields,
            0,
            "交換パーツ:",
            ttk.Combobox,
        )
        self.ent_serial = self._add_grid_labeled_field(
            frm_fields,
            1,
            "シリアル:",
            ttk.Entry,
        )
        self.ent_manual_file_name = self._add_grid_labeled_field(
            frm_fields,
            2,
            "手順書ファイル名:",
            ttk.Entry,
            is_last=True,
        )

        self.cmb_part.set(self._part_name)
        self.ent_serial.insert(0, self._serial_number)
        self.ent_manual_file_name.insert(0, self._manual_file_name)

        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_part,
            self._get_part_candidates,
        )

        ttk.Label(self, text="・指定予備品", anchor=tk.W).pack(fill=tk.X, pady=(1, 0))
        self.blk_spares = (
            fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList(
                self,
                block_factory=self._create_spare_block,
                add_button_text="予備品追加",
                allow_empty=True,
            )
        )
        self.blk_spares.build_ui(initial_data=self._r_spares)
        self.blk_spares.pack(
            fill=tk.X,
            padx=(self.device_row.table.INDENT_PX, 0),
            pady=(1, 0),
        )

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に交換パーツ・シリアル・手順書ファイル名・配下指定予備品を初期状態へクリアします。
        Description:
            交換パーツコンボボックス・シリアル・手順書ファイル名を空にしてパーツ候補を復元し、
            配下指定予備品ブロックリストを0件状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part.set("")
        self.ent_serial.delete(0, tk.END)
        self.ent_manual_file_name.delete(0, tk.END)
        self.refresh_candidates()
        self.blk_spares.set_data([])

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            交換予定パーツブロックの入力データを取得します。
        Description:
            交換パーツ・シリアル・手順書ファイル名の各入力値の前後の空白を除去し、
            配下の指定予備品ブロックリストデータ（r_spares）を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 交換予定パーツブロックデータ辞書（part_name, serial_number, manual_file_name, r_spares）。
        """
        return {
            "part_name": str(self.cmb_part.get()).strip(),
            "serial_number": str(self.ent_serial.get()).strip(),
            "manual_file_name": str(self.ent_manual_file_name.get()).strip(),
            "r_spares": self.blk_spares.get_data(),
        }

    def refresh_candidates(self) -> None:
        """
        Summary:
            交換パーツコンボボックスの候補一覧を最新化します。
        Description:
            親テーブルの part_candidates を取得して cmb_part の選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_part.configure(values=self._get_part_candidates())

    def refresh_spare_candidates(self) -> None:
        """
        Summary:
            配下の全指定予備品ブロックの候補一覧を最新化します。
        Description:
            表示中の全指定予備品ブロックの refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for spare_row in self.blk_spares.blocks:
            if isinstance(spare_row, FwsViewComponentChatTemplateDevicePlannedPartSpareRow):
                spare_row.refresh_candidates()
    #endregion

    #region Private Methods
    def _get_part_candidates(self) -> list[str]:
        """
        Summary:
            親テーブルから交換パーツ候補リストを取得します。
        Description:
            self.device_row.table.part_candidates の一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ候補文字列リスト。
        """
        return self.device_row.table.part_candidates

    def _create_spare_block(
        self,
        master: ttk.Frame,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        item_data: Any,
    ) -> FwsViewComponentChatTemplateDevicePlannedPartSpareRow:
        """
        Summary:
            指定予備品ブロックリスト用の子ブロック生成ファクトリです。
        Description:
            item_data から背番号・型番を取り出し、
            FwsViewComponentChatTemplateDevicePlannedPartSpareRow インスタンスを生成して返却します。
        Args:
            master: ttk.Frame - ブロック配置先の親フレーム。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 指定予備品ブロックリスト。
            item_data: Any - 初期データ辞書または None。
        Returns:
            FwsViewComponentChatTemplateDevicePlannedPartSpareRow - 生成された指定予備品ブロック。
        """
        data: dict[str, Any] = item_data or {}
        return FwsViewComponentChatTemplateDevicePlannedPartSpareRow(
            master=master,
            block_list=block_list,
            part_row=self,
            rm_number=str(data.get("rm_number", "")),
            model_name=str(data.get("model_name", "")),
        )
    #endregion


class FwsViewComponentChatTemplateDevicePlannedPartSpareRow(
    fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateDraggableBlockBase
):
    """
    Summary:
        交換予定パーツ配下の指定予備品ブロッククラス。
    Description:
        ドラッグ並び替え・削除ヘッダおよび縦積み2行構成（1段2列均等幅：背番号Combobox・型番Combobox）を管理し、
        入力クリア・データ取得・候補の曖昧検索・背番号選択時の型番自動補完を自律的に行います。
    """

    #region Constructor
    def __init__(
        self,
        master: tk.Widget,
        block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList,
        part_row: FwsViewComponentChatTemplateDevicePlannedPartRow,
        rm_number: str = "",
        model_name: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ブロックリスト、親パーツブロック参照、および初期表示値を保持します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            master: tk.Widget - 親ウィジェット。
            block_list: fws_view_component_chat_template_block_list.FwsViewComponentChatTemplateBlockList - 指定予備品を管理する親ブロックリスト。
            part_row: FwsViewComponentChatTemplateDevicePlannedPartRow - 所属する親パーツブロックインスタンス。
            rm_number: str - 初期選択背番号（デフォルト ""）。
            model_name: str - 初期選択型番（デフォルト ""）。
            **kwargs: Any - 基底フレームへ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, block_list=block_list, title_prefix="指定予備品 #", **kwargs)
        self.part_row: FwsViewComponentChatTemplateDevicePlannedPartRow = part_row
        """FwsViewComponentChatTemplateDevicePlannedPartRow - 所属する親パーツブロックインスタンス"""
        self._rm_number: str = rm_number
        """str - 初期選択背番号"""
        self._model_name: str = model_name
        """str - 初期選択型番"""
        self.cmb_rm_number: ttk.Combobox
        """ttk.Combobox - 背番号選択コンボボックス"""
        self.cmb_model: ttk.Combobox
        """ttk.Combobox - 型番選択コンボボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            指定予備品ブロックのUIを構築・配置します。
        Description:
            ドラッグヘッダおよび縦積み2行構成（1:1均等伸縮）の背番号Combobox・型番Comboboxを構築・配置し、
            曖昧検索・展開前候補更新・背番号選択時型番自動補完イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._build_drag_header()

        frm_fields: ttk.Frame = self._create_fields_grid("device_spare_fields", (1, 1))
        self.cmb_rm_number = self._add_grid_labeled_field(
            frm_fields,
            0,
            "背番号:",
            ttk.Combobox,
        )
        self.cmb_model = self._add_grid_labeled_field(
            frm_fields,
            1,
            "型番:",
            ttk.Combobox,
            is_last=True,
        )

        self.cmb_rm_number.set(self._rm_number)
        self.cmb_model.set(self._model_name)

        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_rm_number,
            self._get_rm_candidates,
            on_selected=self._on_rm_selected_complement,
        )
        fws_view_component_chat_template_block_list.bind_combobox_search(
            self.cmb_model,
            self._get_model_candidates,
        )

    def clear_values(self) -> None:
        """
        Summary:
            最後の1ブロック削除時に背番号・型番を初期状態へクリアします。
        Description:
            背番号コンボボックス・型番コンボボックスを空にし、両コンボボックスの候補一覧を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_rm_number.set("")
        self.cmb_model.set("")
        self.refresh_candidates()

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            指定予備品ブロックの入力データを取得します。
        Description:
            背番号・型番の各入力値の前後の空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 指定予備品ブロックデータ辞書（rm_number, model_name）。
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
        self.cmb_rm_number.configure(values=self._get_rm_candidates())
        self.cmb_model.configure(values=self._get_model_candidates())
    #endregion

    #region Private Methods
    def _get_rm_candidates(self) -> list[str]:
        """
        Summary:
            親テーブルから背番号候補リストを取得します。
        Description:
            親テーブルの rm_candidates リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 指定予備品背番号候補文字列リスト。
        """
        return self.part_row.device_row.table.rm_candidates

    def _get_model_candidates(self) -> list[str]:
        """
        Summary:
            親テーブルから指定予備品型番候補リストを取得します。
        Description:
            親テーブルの spare_model_candidates リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 指定予備品型番候補文字列リスト。
        """
        return self.part_row.device_row.table.spare_model_candidates

    def _on_rm_selected_complement(self) -> None:
        """
        Summary:
            背番号コンボボックスの候補選択後に型番を自動補完します。
        Description:
            選択された背番号に対応する型番がマスタに登録されていれば型番コンボボックスへ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        resolved_model: str = self.part_row.device_row.table.resolve_spare_model_name(
            str(self.cmb_rm_number.get()).strip()
        )
        if resolved_model:
            self.cmb_model.set(resolved_model)
    #endregion
#endregion
