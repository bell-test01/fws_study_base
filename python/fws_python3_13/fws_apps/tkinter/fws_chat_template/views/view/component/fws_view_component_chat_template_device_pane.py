"""
Summary:
    作業対象機器3階層およびオンサイト報告予備品の垂直分割ペインコンポーネントモジュール。
Description:
    上段に機器→交換予定パーツ→指定予備品の3階層編集ツリーと手順書フォルダリンク、
    下段にオンサイト報告予備品編集ツリー（指定予備品からの非破壊取込付き）を配置します。
    FwsTreeviewHierarchyEditable のセル変更イベントを受け取ってマスタ自動補完と
    変更通知イベント送出をカプセル化します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_treeview_hierarchy_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
class FwsViewComponentChatTemplateDevicePane(ttk.Frame):
    """
    Summary:
        作業対象機器3階層とオンサイト報告予備品を上下分割で編集するコンポーネント。
    Description:
        R指定予備品マスタによる背番号・機種名・品名の自動補完、
        選択機器の手順書フォルダリンク通知、および指定予備品からの取込を提供します。
    Example:
        fws_device_pane_obj = FwsViewComponentChatTemplateDevicePane(parent)
        fws_device_pane_obj.set_model_candidates(["RTX1220", "RTX1210"])
        # -> <FwsViewComponentChatTemplateDevicePane object>
    """

    SCOPE_TARGET_DEVICES: str = "target_devices"
    """str - 作業対象機器3階層ツリーのイベント識別スコープ"""
    SCOPE_ONSITE_SPARES: str = "onsite_spares"
    """str - オンサイト報告予備品ツリーのイベント識別スコープ"""
    SCOPE_DEVICE_MANUAL: str = "device_manual"
    """str - 手順書フォルダハイパーリンクのイベント識別スコープ"""

    EVENT_TRV_DEVICE_SELECT: str = "trv_device_select"
    """str - 選択中機器の機種名変化時に送出するイベント名"""
    EVENT_DEVICE_DATA_CHANGE: str = "device_data_change"
    """str - 機器・パーツ・予備品データ変更時に送出するイベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            機器・予備品ペインコンポーネントを生成し、UIとイベント接続を初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj = FwsViewComponentChatTemplateDevicePane(parent)
            # -> <FwsViewComponentChatTemplateDevicePane object>
        """
        super().__init__(parent, **kwargs)
        self._model_candidates: list[str] = []
        """list[str] - 機器機種名候補リスト"""
        self._part_candidates: list[str] = []
        """list[str] - 交換予定パーツ名候補リスト"""
        self._r_spare_records: list[fws_types_chat_template.FwsRSpareMasterRecord] = []
        """list[FwsRSpareMasterRecord] - R指定予備品マスタレコード一覧"""
        self._rm_candidates: list[str] = []
        """list[str] - 重複排除済み背番号候補リスト"""
        self._r_spare_model_candidates: list[str] = []
        """list[str] - 重複排除済み指定予備品機種名候補リスト"""

        self.pan_devices: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - 機器／予備品上下分割コンテナ"""
        self.btn_add_device: ttk.Button
        """ttk.Button - 機器追加ボタン"""
        self.btn_add_part: ttk.Button
        """ttk.Button - パーツ追加ボタン"""
        self.btn_add_r_spare: ttk.Button
        """ttk.Button - 指定予備品追加ボタン"""
        self.btn_delete_target: ttk.Button
        """ttk.Button - 機器ツリー選択行削除ボタン"""
        self.trv_target_devices: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
        """FwsTreeviewHierarchyEditable - 作業対象機器3階層編集ツリー"""
        self.lnk_manual_folder: fws_gui_wgt_hyperlink.FwsHyperlink
        """fws_gui_wgt_hyperlink.FwsHyperlink - 選択機器の手順書フォルダリンク"""
        self.btn_add_onsite_spare: ttk.Button
        """ttk.Button - オンサイト予備品追加ボタン"""
        self.btn_import_specified_spares: ttk.Button
        """ttk.Button - 指定予備品からの取込ボタン"""
        self.btn_delete_onsite_spare: ttk.Button
        """ttk.Button - オンサイト予備品削除ボタン"""
        self.trv_onsite_spares: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
        """FwsTreeviewHierarchyEditable - オンサイト報告予備品編集ツリー"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            上段機器3階層ツリー・手順書リンクおよび下段オンサイト予備品ツリーを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.pan_devices = fws_gui_wgt_paned_window.FwsPanedWindow(self, orient=tk.VERTICAL)
        self.pan_devices.grid(row=0, column=0, sticky=tk.NSEW)

        # 上段: 作業対象機器3階層
        frm_top: ttk.Frame = ttk.Frame(self.pan_devices)
        frm_top.columnconfigure(0, weight=1)
        self.pan_devices.add(frm_top, weight=2)

        frm_top_bar: ttk.Frame = ttk.Frame(frm_top)
        frm_top_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        self.btn_add_device = ttk.Button(frm_top_bar, text="＋機器")
        self.btn_add_device.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_add_part = ttk.Button(frm_top_bar, text="＋パーツ")
        self.btn_add_part.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_add_r_spare = ttk.Button(frm_top_bar, text="＋指定予備品")
        self.btn_add_r_spare.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_delete_target = ttk.Button(frm_top_bar, text="削除")
        self.btn_delete_target.pack(side=tk.RIGHT)

        frm_top.rowconfigure(1, weight=1)
        self.trv_target_devices = (
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable(
                frm_top,
                columns=("col1", "col2", "col3", "col4"),
                editable_columns=("col1", "col2", "col3", "col4"),
                allow_tree_column_edit=False,
                readonly_parent_nodes=False,
                enable_sibling_drag=False,
                show="tree headings",
                event_scope=self.SCOPE_TARGET_DEVICES,
                selectmode="browse",
            )
        )
        self.trv_target_devices.heading("#0", text="種別", anchor=tk.W)
        self.trv_target_devices.column("#0", width=88, minwidth=72, anchor=tk.W, stretch=False)
        self.trv_target_devices.heading("col1", text="ラック / パーツ名 / 背番号", anchor=tk.W)
        self.trv_target_devices.column("col1", width=130, minwidth=80, anchor=tk.W, stretch=True)
        self.trv_target_devices.heading("col2", text="ホスト名 / S/N / 機種名", anchor=tk.W)
        self.trv_target_devices.column("col2", width=130, minwidth=80, anchor=tk.W, stretch=True)
        self.trv_target_devices.heading("col3", text="機種名 / 手順書 / 品名", anchor=tk.W)
        self.trv_target_devices.column("col3", width=140, minwidth=80, anchor=tk.W, stretch=True)
        self.trv_target_devices.heading("col4", text="S/N", anchor=tk.W)
        self.trv_target_devices.column("col4", width=100, minwidth=60, anchor=tk.W, stretch=True)
        self.trv_target_devices.grid(row=1, column=0, sticky=tk.NSEW, pady=(0, 3))

        frm_manual: ttk.Frame = ttk.Frame(frm_top)
        frm_manual.columnconfigure(1, weight=1)
        frm_manual.grid(row=2, column=0, sticky=tk.EW, pady=(0, 2))

        ttk.Label(frm_manual, text="手順書:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self.lnk_manual_folder = fws_gui_wgt_hyperlink.FwsHyperlink(
            frm_manual,
            event_scope=self.SCOPE_DEVICE_MANUAL,
        )
        self.lnk_manual_folder.grid(row=0, column=1, sticky=tk.EW)

        # 下段: オンサイト報告予備品（フラット1階層）
        frm_bottom: ttk.Frame = ttk.Frame(self.pan_devices)
        frm_bottom.columnconfigure(0, weight=1)
        self.pan_devices.add(frm_bottom, weight=1)

        frm_bottom_bar: ttk.Frame = ttk.Frame(frm_bottom)
        frm_bottom_bar.grid(row=0, column=0, sticky=tk.EW, pady=(4, 3))

        ttk.Label(frm_bottom_bar, text="オンサイト報告予備品").pack(side=tk.LEFT, padx=(0, 8))
        self.btn_add_onsite_spare = ttk.Button(frm_bottom_bar, text="＋追加")
        self.btn_add_onsite_spare.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_import_specified_spares = ttk.Button(frm_bottom_bar, text="指定予備品から取込")
        self.btn_import_specified_spares.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_delete_onsite_spare = ttk.Button(frm_bottom_bar, text="削除")
        self.btn_delete_onsite_spare.pack(side=tk.RIGHT)

        frm_bottom.rowconfigure(1, weight=1)
        self.trv_onsite_spares = (
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable(
                frm_bottom,
                columns=("rm_number", "model_name", "serial_number"),
                editable_columns=("rm_number", "model_name", "serial_number"),
                allow_tree_column_edit=False,
                readonly_parent_nodes=False,
                enable_sibling_drag=False,
                show="headings",
                event_scope=self.SCOPE_ONSITE_SPARES,
                selectmode="browse",
            )
        )
        self.trv_onsite_spares.heading("rm_number", text="背番号", anchor=tk.W)
        self.trv_onsite_spares.column("rm_number", width=110, minwidth=70, anchor=tk.W, stretch=True)
        self.trv_onsite_spares.heading("model_name", text="機種名", anchor=tk.W)
        self.trv_onsite_spares.column("model_name", width=130, minwidth=80, anchor=tk.W, stretch=True)
        self.trv_onsite_spares.heading("serial_number", text="シリアル", anchor=tk.W)
        self.trv_onsite_spares.column("serial_number", width=130, minwidth=80, anchor=tk.W, stretch=True)
        self.trv_onsite_spares.grid(row=1, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            追加・削除・取込ボタンおよびツリー選択イベントを内部ハンドラへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_add_device.configure(command=self._on_add_device_click)
        self.btn_add_part.configure(command=self._on_add_part_click)
        self.btn_add_r_spare.configure(command=self._on_add_r_spare_click)
        self.btn_delete_target.configure(command=self._on_delete_target_click)
        self.trv_target_devices.bind("<<TreeviewSelect>>", self._on_target_tree_select, add="+")

        self.btn_add_onsite_spare.configure(command=self._on_add_onsite_spare_click)
        self.btn_import_specified_spares.configure(command=self._on_import_specified_spares_click)
        self.btn_delete_onsite_spare.configure(command=self._on_delete_onsite_spare_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器ノードの機種名コンボ候補を更新し、既存機器ノードへ反映します。
        Args:
            candidates: list[str] - 機種名候補リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_model_candidates(["RTX1220"])
            # -> None
        """
        self._model_candidates = list(candidates)
        self._refresh_target_editors("device")

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            パーツノードのパーツ名コンボ候補を更新し、既存パーツノードへ反映します。
        Args:
            candidates: list[str] - パーツ名候補リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_part_candidates(["電源ユニット (PSU)"])
            # -> None
        """
        self._part_candidates = list(candidates)
        self._refresh_target_editors("part")

    def set_r_spare_records(
        self,
        records: list[fws_types_chat_template.FwsRSpareMasterRecord],
    ) -> None:
        """
        Summary:
            R指定予備品マスタを更新し、指定予備品・オンサイト予備品のコンボ候補へ反映します。
        Args:
            records: list[fws_types_chat_template.FwsRSpareMasterRecord] - R指定予備品マスタ一覧。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_r_spare_records(records)
            # -> None
        """
        self._r_spare_records = [dict(rec) for rec in records]  # type: ignore[misc]
        self._rm_candidates = list(
            dict.fromkeys(rec["rm_number"] for rec in self._r_spare_records if rec["rm_number"])
        )
        self._r_spare_model_candidates = list(
            dict.fromkeys(rec["model_name"] for rec in self._r_spare_records if rec["model_name"])
        )
        self._refresh_target_editors("r_spare")
        for row_id in self.trv_onsite_spares.get_children(""):
            self._configure_onsite_spare_editors(row_id)

    def get_devices_data(self) -> list[fws_types_chat_template.FwsTicketDeviceData]:
        """
        Summary:
            作業対象機器3階層ツリーの現在内容を構造化リストで取得します。
        Args:
            なし
        Returns:
            list[fws_types_chat_template.FwsTicketDeviceData] - 機器明細リスト。
        Example:
            devices = fws_device_pane_obj.get_devices_data()
            # -> [{'rack_name': 'R01', 'hostname': 'rt-01', ...}]
        """
        self.trv_target_devices.commit_edit()
        devices: list[fws_types_chat_template.FwsTicketDeviceData] = []
        for device_id in self.trv_target_devices.get_children(""):
            d_vals: tuple[str, ...] = tuple(
                str(v) for v in self.trv_target_devices.item(device_id, "values")
            )
            planned_parts: list[fws_types_chat_template.FwsTicketPlannedPartData] = []
            for part_id in self.trv_target_devices.get_children(device_id):
                p_vals: tuple[str, ...] = tuple(
                    str(v) for v in self.trv_target_devices.item(part_id, "values")
                )
                r_spares: list[fws_types_chat_template.FwsTicketRSpareData] = []
                for spare_id in self.trv_target_devices.get_children(part_id):
                    s_vals: tuple[str, ...] = tuple(
                        str(v) for v in self.trv_target_devices.item(spare_id, "values")
                    )
                    r_spares.append(
                        {
                            "rm_number": s_vals[0] if len(s_vals) > 0 else "",
                            "model_name": s_vals[1] if len(s_vals) > 1 else "",
                            "item_name": s_vals[2] if len(s_vals) > 2 else "",
                        }
                    )
                planned_parts.append(
                    {
                        "part_name": p_vals[0] if len(p_vals) > 0 else "",
                        "serial_number": p_vals[1] if len(p_vals) > 1 else "",
                        "manual_file_name": p_vals[2] if len(p_vals) > 2 else "",
                        "r_spares": r_spares,
                    }
                )
            devices.append(
                {
                    "rack_name": d_vals[0] if len(d_vals) > 0 else "",
                    "hostname": d_vals[1] if len(d_vals) > 1 else "",
                    "model_name": d_vals[2] if len(d_vals) > 2 else "",
                    "serial_number": d_vals[3] if len(d_vals) > 3 else "",
                    "planned_parts": planned_parts,
                }
            )
        return devices

    def set_devices_data(
        self,
        devices: list[fws_types_chat_template.FwsTicketDeviceData],
    ) -> None:
        """
        Summary:
            作業対象機器3階層ツリーを指定データで再描画します。
        Args:
            devices: list[fws_types_chat_template.FwsTicketDeviceData] - 描画する機器明細リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_devices_data(devices)
            # -> None
        """
        self.trv_target_devices.cancel_edit()
        root_ids: tuple[str, ...] = self.trv_target_devices.get_children("")
        if root_ids:
            self.trv_target_devices.delete(*root_ids)

        for device in devices:
            device_id: str = self._insert_device_node(device)
            for part in device["planned_parts"]:
                part_id: str = self._insert_part_node(device_id, part)
                for spare in part["r_spares"]:
                    self._insert_r_spare_node(part_id, spare)

        self.set_manual_folder_link("")

    def get_onsite_spares_data(self) -> list[fws_types_chat_template.FwsTicketOnsiteSpareData]:
        """
        Summary:
            オンサイト報告予備品ツリーの現在内容を構造化リストで取得します。
        Args:
            なし
        Returns:
            list[fws_types_chat_template.FwsTicketOnsiteSpareData] - オンサイト予備品リスト。
        Example:
            spares = fws_device_pane_obj.get_onsite_spares_data()
            # -> [{'rm_number': 'RM-0001', 'model_name': 'RTX1220', 'serial_number': ''}]
        """
        self.trv_onsite_spares.commit_edit()
        spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] = []
        for row_id in self.trv_onsite_spares.get_children(""):
            vals: tuple[str, ...] = tuple(
                str(v) for v in self.trv_onsite_spares.item(row_id, "values")
            )
            spares.append(
                {
                    "rm_number": vals[0] if len(vals) > 0 else "",
                    "model_name": vals[1] if len(vals) > 1 else "",
                    "serial_number": vals[2] if len(vals) > 2 else "",
                }
            )
        return spares

    def set_onsite_spares_data(
        self,
        spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData],
    ) -> None:
        """
        Summary:
            オンサイト報告予備品ツリーを指定データで再描画します。
        Args:
            spares: list[fws_types_chat_template.FwsTicketOnsiteSpareData] - 描画するオンサイト予備品リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_onsite_spares_data(spares)
            # -> None
        """
        self.trv_onsite_spares.cancel_edit()
        root_ids: tuple[str, ...] = self.trv_onsite_spares.get_children("")
        if root_ids:
            self.trv_onsite_spares.delete(*root_ids)
        for spare in spares:
            self._insert_onsite_spare_row(spare)

    def get_specified_spares(self) -> list[dict[str, str]]:
        """
        Summary:
            機器3階層ツリー内の全指定予備品をフラットな辞書リストで取得します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - rm_number / model_name / item_name を持つ辞書リスト。
        Example:
            specified = fws_device_pane_obj.get_specified_spares()
            # -> [{'rm_number': 'RM-0001', 'model_name': 'RTX1220', 'item_name': '...'}]
        """
        result: list[dict[str, str]] = []
        for device in self.get_devices_data():
            for part in device["planned_parts"]:
                for spare in part["r_spares"]:
                    result.append(
                        {
                            "rm_number": spare["rm_number"],
                            "model_name": spare["model_name"],
                            "item_name": spare["item_name"],
                        }
                    )
        return result

    def set_manual_folder_link(self, path: str, text: str = "") -> None:
        """
        Summary:
            選択中機器の手順書フォルダハイパーリンクを更新します。
        Args:
            path: str - 手順書フォルダパス。
            text: str - 表示文字列（省略時は path）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_manual_folder_link("C:/manuals/RTX1220", text="RTX1220")
            # -> None
        """
        self.lnk_manual_folder.set_link(path, text=text)

    def get_sash_positions(self) -> list[int]:
        """
        Summary:
            上下分割サッシュの現在位置（ピクセル）リストを取得します。
        Args:
            なし
        Returns:
            list[int] - サッシュ位置リスト。
        Example:
            pos = fws_device_pane_obj.get_sash_positions()
            # -> [260]
        """
        return self.pan_devices.get_sash_positions()

    def set_sash_positions(self, positions: Any) -> None:
        """
        Summary:
            上下分割サッシュの初期位置（比率またはピクセル）を設定します。
        Args:
            positions: Any - サッシュ位置列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.set_sash_positions((0.65,))
            # -> None
        """
        self.pan_devices.set_sash_positions(positions)
    #endregion

    def handle_target_cell_change(self, info: dict[str, str]) -> None:
        """
        Summary:
            作業対象機器ツリーのセル変更イベントを受けてマスタ自動補完と通知を行います。
        Description:
            指定予備品行では背番号単一一致で機種名・品名を自動補完し、機種名変更時は同一背番号から品名を補完します。
            機器行の機種名変更時は選択中であれば手順書リンク通知も送出します。
        Args:
            info: dict[str, str] - FwsTreeviewHierarchyEditable から渡された編集情報辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.handle_target_cell_change(info)
            # -> None
        """
        item_id: str = info.get("item_id", "")
        column: str = info.get("column", "")
        new_value: str = info.get("new_value", "").strip()
        if not item_id or not self.trv_target_devices.exists(item_id):
            return

        tags: tuple[str, ...] = tuple(self.trv_target_devices.item(item_id, "tags"))
        if "r_spare" in tags:
            if column == "col1" and new_value:
                matches: list[fws_types_chat_template.FwsRSpareMasterRecord] = [
                    rec for rec in self._r_spare_records if rec["rm_number"] == new_value
                ]
                if len(matches) == 1:
                    self.trv_target_devices.set(item_id, "col2", matches[0]["model_name"])
                    self.trv_target_devices.set(item_id, "col3", matches[0]["item_name"])
            elif column == "col2" and new_value:
                rm_number: str = str(self.trv_target_devices.set(item_id, "col1")).strip()
                if rm_number:
                    for rec in self._r_spare_records:
                        if rec["rm_number"] == rm_number and rec["model_name"] == new_value:
                            self.trv_target_devices.set(item_id, "col3", rec["item_name"])
                            break
        elif "device" in tags and column == "col3":
            selected: tuple[str, ...] = self.trv_target_devices.selection()
            if selected and self._find_ancestor_by_tag(selected[0], "device") == item_id:
                fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_DEVICE_SELECT, new_value)

        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def handle_onsite_spare_cell_change(self, info: dict[str, str]) -> None:
        """
        Summary:
            オンサイト予備品ツリーのセル変更イベントを受けてマスタ自動補完と通知を行います。
        Args:
            info: dict[str, str] - FwsTreeviewHierarchyEditable から渡された編集情報辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.handle_onsite_spare_cell_change(info)
            # -> None
        """
        item_id: str = info.get("item_id", "")
        column: str = info.get("column", "")
        new_value: str = info.get("new_value", "").strip()
        if not item_id or not self.trv_onsite_spares.exists(item_id):
            return

        if column == "rm_number" and new_value:
            matches: list[fws_types_chat_template.FwsRSpareMasterRecord] = [
                rec for rec in self._r_spare_records if rec["rm_number"] == new_value
            ]
            if len(matches) == 1:
                self.trv_onsite_spares.set(item_id, "model_name", matches[0]["model_name"])

        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def clear(self) -> None:
        """
        Summary:
            作業対象機器ツリー・オンサイト予備品ツリー・手順書リンクをすべてクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_device_pane_obj.clear()
            # -> None
        """
        self.set_devices_data([])
        self.set_onsite_spares_data([])
        self.set_manual_folder_link("")
    #endregion

    #region Private Methods
    def _insert_device_node(self, device: fws_types_chat_template.FwsTicketDeviceData) -> str:
        """
        Summary:
            機器ノードをルート直下へ挿入し、エディタ設定を適用します。
        Args:
            device: fws_types_chat_template.FwsTicketDeviceData - 機器データ。
        Returns:
            str - 挿入された機器ノードID。
        """
        node_id: str = self.trv_target_devices.insert(
            "",
            tk.END,
            text="機器",
            values=(
                device["rack_name"],
                device["hostname"],
                device["model_name"],
                device["serial_number"],
            ),
            tags=("device",),
            open=True,
        )
        self._configure_target_editors(node_id, "device")
        return node_id

    def _insert_part_node(
        self,
        device_id: str,
        part: fws_types_chat_template.FwsTicketPlannedPartData,
    ) -> str:
        """
        Summary:
            交換予定パーツノードを機器ノード配下へ挿入し、エディタ設定を適用します。
        Args:
            device_id: str - 親機器ノードID。
            part: fws_types_chat_template.FwsTicketPlannedPartData - パーツデータ。
        Returns:
            str - 挿入されたパーツノードID。
        """
        node_id: str = self.trv_target_devices.insert(
            device_id,
            tk.END,
            text="パーツ",
            values=(
                part["part_name"],
                part["serial_number"],
                part["manual_file_name"],
                "",
            ),
            tags=("part",),
            open=True,
        )
        self._configure_target_editors(node_id, "part")
        return node_id

    def _insert_r_spare_node(
        self,
        part_id: str,
        spare: fws_types_chat_template.FwsTicketRSpareData,
    ) -> str:
        """
        Summary:
            指定予備品ノードをパーツノード配下へ挿入し、エディタ設定を適用します。
        Args:
            part_id: str - 親パーツノードID。
            spare: fws_types_chat_template.FwsTicketRSpareData - 指定予備品データ。
        Returns:
            str - 挿入された指定予備品ノードID。
        """
        node_id: str = self.trv_target_devices.insert(
            part_id,
            tk.END,
            text="予備品",
            values=(spare["rm_number"], spare["model_name"], spare["item_name"], ""),
            tags=("r_spare",),
            open=True,
        )
        self._configure_target_editors(node_id, "r_spare")
        return node_id

    def _insert_onsite_spare_row(
        self,
        spare: fws_types_chat_template.FwsTicketOnsiteSpareData,
    ) -> str:
        """
        Summary:
            オンサイト予備品行を末尾へ挿入し、エディタ設定を適用します。
        Args:
            spare: fws_types_chat_template.FwsTicketOnsiteSpareData - オンサイト予備品データ。
        Returns:
            str - 挿入された行ID。
        """
        row_id: str = self.trv_onsite_spares.insert(
            "",
            tk.END,
            values=(spare["rm_number"], spare["model_name"], spare["serial_number"]),
        )
        self._configure_onsite_spare_editors(row_id)
        return row_id

    def _configure_target_editors(self, node_id: str, node_type: str) -> None:
        """
        Summary:
            ノード種別に応じたセル別インラインエディタ設定を適用します。
        Args:
            node_id: str - 対象ノードID。
            node_type: str - "device" / "part" / "r_spare"。
        Returns:
            None - 戻り値なし。
        """
        editor_enum = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum
        if node_type == "device":
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col1")
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col2")
            self.trv_target_devices.set_node_editor(
                node_id,
                editor_enum.COMBOBOX_EDITABLE,
                column="col3",
                values=self._model_candidates,
            )
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col4")
        elif node_type == "part":
            self.trv_target_devices.set_node_editor(
                node_id,
                editor_enum.COMBOBOX_EDITABLE,
                column="col1",
                values=self._part_candidates,
            )
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col2")
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col3")
            self.trv_target_devices.set_node_editor(node_id, editor_enum.READONLY, column="col4")
        elif node_type == "r_spare":
            self.trv_target_devices.set_node_editor(
                node_id,
                editor_enum.COMBOBOX_EDITABLE,
                column="col1",
                values=self._rm_candidates,
            )
            self.trv_target_devices.set_node_editor(
                node_id,
                editor_enum.COMBOBOX_EDITABLE,
                column="col2",
                values=self._r_spare_model_candidates,
            )
            self.trv_target_devices.set_node_editor(node_id, editor_enum.ENTRY, column="col3")
            self.trv_target_devices.set_node_editor(node_id, editor_enum.READONLY, column="col4")

    def _configure_onsite_spare_editors(self, row_id: str) -> None:
        """
        Summary:
            オンサイト予備品行のセル別インラインエディタ設定を適用します。
        Args:
            row_id: str - 対象行ID。
        Returns:
            None - 戻り値なし。
        """
        editor_enum = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum
        self.trv_onsite_spares.set_node_editor(
            row_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="rm_number",
            values=self._rm_candidates,
        )
        self.trv_onsite_spares.set_node_editor(
            row_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="model_name",
            values=self._r_spare_model_candidates,
        )
        self.trv_onsite_spares.set_node_editor(row_id, editor_enum.ENTRY, column="serial_number")

    def _refresh_target_editors(self, node_type: str) -> None:
        """
        Summary:
            既存ノードのうち指定種別のインラインエディタ候補値を一括更新します。
        Args:
            node_type: str - "device" / "part" / "r_spare"。
        Returns:
            None - 戻り値なし。
        """
        stack: list[str] = list(self.trv_target_devices.get_children(""))
        while stack:
            node_id: str = stack.pop()
            if node_type in self.trv_target_devices.item(node_id, "tags"):
                self._configure_target_editors(node_id, node_type)
            stack.extend(self.trv_target_devices.get_children(node_id))

    def _find_ancestor_by_tag(self, item_id: str, target_tag: str) -> str | None:
        """
        Summary:
            指定ノードまたは祖先ノードから対象タグを持つノードIDを探索します。
        Args:
            item_id: str - 探索起点ノードID。
            target_tag: str - 探索対象タグ名（"device" / "part" / "r_spare"）。
        Returns:
            str | None - 見つかったノードID。存在しない場合は None。
        """
        curr: str = item_id
        while curr:
            if target_tag in self.trv_target_devices.item(curr, "tags"):
                return curr
            curr = self.trv_target_devices.parent(curr)
        return None

    def _on_add_device_click(self) -> None:
        """
        Summary:
            空の機器ノードを追加して選択し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        node_id: str = self._insert_device_node(
            {
                "rack_name": "",
                "hostname": "",
                "model_name": "",
                "serial_number": "",
                "planned_parts": [],
            }
        )
        self.trv_target_devices.selection_set(node_id)
        self.trv_target_devices.see(node_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_add_part_click(self) -> None:
        """
        Summary:
            選択ノード所属の機器配下へパーツノードを追加し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_target_devices.selection()
        if not selected:
            return
        device_id: str | None = self._find_ancestor_by_tag(selected[0], "device")
        if device_id is None:
            return
        part_id: str = self._insert_part_node(
            device_id,
            {
                "part_name": "",
                "serial_number": "",
                "manual_file_name": "",
                "r_spares": [],
            },
        )
        self.trv_target_devices.item(device_id, open=True)
        self.trv_target_devices.selection_set(part_id)
        self.trv_target_devices.see(part_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_add_r_spare_click(self) -> None:
        """
        Summary:
            選択ノード所属のパーツ配下へ指定予備品ノードを追加し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_target_devices.selection()
        if not selected:
            return
        part_id: str | None = self._find_ancestor_by_tag(selected[0], "part")
        if part_id is None:
            return
        spare_id: str = self._insert_r_spare_node(
            part_id,
            {"rm_number": "", "model_name": "", "item_name": ""},
        )
        self.trv_target_devices.item(part_id, open=True)
        self.trv_target_devices.selection_set(spare_id)
        self.trv_target_devices.see(spare_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_delete_target_click(self) -> None:
        """
        Summary:
            作業対象機器ツリーの選択ノードを削除し、手順書選択とデータ変更を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_target_devices.selection()
        if not selected:
            return
        self.trv_target_devices.delete(selected[0])
        fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_DEVICE_SELECT, "")
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_target_tree_select(self, _event: Any = None) -> None:
        """
        Summary:
            作業対象機器ツリーの選択変更時に該当機器の機種名を Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_target_devices.selection()
        if not selected:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_DEVICE_SELECT, "")
            return
        device_id: str | None = self._find_ancestor_by_tag(selected[0], "device")
        model_name: str = (
            str(self.trv_target_devices.set(device_id, "col3")).strip()
            if device_id is not None
            else ""
        )
        fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_DEVICE_SELECT, model_name)

    def _on_add_onsite_spare_click(self) -> None:
        """
        Summary:
            空のオンサイト予備品行を末尾追加し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        row_id: str = self._insert_onsite_spare_row(
            {"rm_number": "", "model_name": "", "serial_number": ""}
        )
        self.trv_onsite_spares.selection_set(row_id)
        self.trv_onsite_spares.see(row_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_import_specified_spares_click(self) -> None:
        """
        Summary:
            機器3階層の指定予備品から未登録の (背番号, 機種名) を末尾へ非破壊追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        existing_pairs: set[tuple[str, str]] = {
            (row["rm_number"].strip(), row["model_name"].strip())
            for row in self.get_onsite_spares_data()
        }
        added: bool = False
        for spare in self.get_specified_spares():
            rm_number: str = spare["rm_number"].strip()
            model_name: str = spare["model_name"].strip()
            pair: tuple[str, str] = (rm_number, model_name)
            if (not rm_number and not model_name) or pair in existing_pairs:
                continue
            self._insert_onsite_spare_row(
                {"rm_number": rm_number, "model_name": model_name, "serial_number": ""}
            )
            existing_pairs.add(pair)
            added = True

        if added:
            fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)

    def _on_delete_onsite_spare_click(self) -> None:
        """
        Summary:
            オンサイト予備品ツリーの選択行を削除し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_onsite_spares.selection()
        if not selected:
            return
        self.trv_onsite_spares.delete(selected[0])
        fws_gui_wgt_window.emit_event(self, self.EVENT_DEVICE_DATA_CHANGE)
    #endregion
#endregion
