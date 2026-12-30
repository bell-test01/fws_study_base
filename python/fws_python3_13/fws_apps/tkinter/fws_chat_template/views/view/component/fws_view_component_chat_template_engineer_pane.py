"""
Summary:
    オンサイト報告用の保守員情報（日時・電話・所属／保守員2階層）コンポーネントモジュール。
Description:
    上部に到着予定日時・事前出発日時入力欄、中段に連絡先電話番号一覧、
    下段に所属→保守員の2階層編集ツリーを配置し、過去履歴候補のコンボ補完と
    変更通知イベントを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_treeview_hierarchy_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
class FwsViewComponentChatTemplateEngineerPane(ttk.Frame):
    """
    Summary:
        保守員の到着予定・出発日時、連絡先電話、所属・保守員2階層を編集するコンポーネント。
    Description:
        日時フィールドのフォーカス離脱および電話番号・所属・保守員ツリーの追加／削除時に
        EVENT_ENGINEER_DATA_CHANGE を送出します。
    Example:
        fws_engineer_pane_obj = FwsViewComponentChatTemplateEngineerPane(parent)
        data = fws_engineer_pane_obj.get_data()
        # -> {'scheduled_arrival_at': '', 'pre_departure_at': '', 'phone_numbers': [], 'affiliations': []}
    """

    SCOPE_ENGINEER_PHONES: str = "engineer_phones"
    """str - 連絡先電話番号ツリーのイベント識別スコープ"""
    SCOPE_ENGINEER_AFFILIATIONS: str = "engineer_affiliations"
    """str - 所属・保守員2階層ツリーのイベント識別スコープ"""

    EVENT_ENGINEER_DATA_CHANGE: str = "engineer_data_change"
    """str - 保守員情報変更時に送出するイベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            保守員ペインコンポーネントを生成し、UI構築とイベント接続を初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_engineer_pane_obj = FwsViewComponentChatTemplateEngineerPane(parent)
            # -> <FwsViewComponentChatTemplateEngineerPane object>
        """
        super().__init__(parent, **kwargs)
        self._history_candidates: fws_types_chat_template.FwsEngineerHistoryCandidates = {
            "affiliation_names": [],
            "engineer_names": [],
            "furiganas": [],
            "phone_numbers": [],
        }
        """FwsEngineerHistoryCandidates - 過去履歴から取得したコンボ候補"""

        self.ent_scheduled_arrival_at: ttk.Entry
        """ttk.Entry - 到着予定日時入力欄"""
        self.ent_pre_departure_at: ttk.Entry
        """ttk.Entry - 事前出発日時入力欄"""
        self.btn_add_phone: ttk.Button
        """ttk.Button - 電話番号追加ボタン"""
        self.btn_delete_phone: ttk.Button
        """ttk.Button - 電話番号削除ボタン"""
        self.trv_engineer_phones: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
        """FwsTreeviewHierarchyEditable - 連絡先電話番号一覧ツリー"""
        self.btn_add_affiliation: ttk.Button
        """ttk.Button - 所属追加ボタン"""
        self.btn_add_member: ttk.Button
        """ttk.Button - 保守員追加ボタン"""
        self.btn_delete_affiliation: ttk.Button
        """ttk.Button - 所属・保守員削除ボタン"""
        self.trv_engineer_affiliations: fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable
        """FwsTreeviewHierarchyEditable - 所属・保守員2階層編集ツリー"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            日時フォーム・電話番号一覧・所属／保守員2階層ツリーを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        # 上部日時フォーム
        frm_times: ttk.Frame = ttk.Frame(self)
        frm_times.columnconfigure(1, weight=1)
        frm_times.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))

        ttk.Label(frm_times, text="到着予定日時:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3))
        self.ent_scheduled_arrival_at = ttk.Entry(frm_times, width=1)
        self.ent_scheduled_arrival_at.grid(row=0, column=1, sticky=tk.EW, pady=(0, 3))

        ttk.Label(frm_times, text="事前出発日時:").grid(row=1, column=0, sticky=tk.W, padx=(0, 4))
        self.ent_pre_departure_at = ttk.Entry(frm_times, width=1)
        self.ent_pre_departure_at.grid(row=1, column=1, sticky=tk.EW)

        # 中段: 連絡先（電話）
        frm_phones: ttk.Frame = ttk.Frame(self)
        frm_phones.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        frm_phones.grid(row=1, column=0, sticky=tk.NSEW, pady=(0, 6))

        frm_phones_bar: ttk.Frame = ttk.Frame(frm_phones)
        frm_phones_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        ttk.Label(frm_phones_bar, text="連絡先（電話）").pack(side=tk.LEFT, padx=(0, 8))
        self.btn_add_phone = ttk.Button(frm_phones_bar, text="＋追加")
        self.btn_add_phone.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_delete_phone = ttk.Button(frm_phones_bar, text="削除")
        self.btn_delete_phone.pack(side=tk.RIGHT)

        frm_phones.rowconfigure(1, weight=1)
        self.trv_engineer_phones = (
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable(
                frm_phones,
                columns=("phone_number",),
                editable_columns=("phone_number",),
                allow_tree_column_edit=False,
                readonly_parent_nodes=False,
                enable_sibling_drag=False,
                show="headings",
                event_scope=self.SCOPE_ENGINEER_PHONES,
                selectmode="browse",
                height=4,
            )
        )
        self.trv_engineer_phones.heading("phone_number", text="電話番号", anchor=tk.W)
        self.trv_engineer_phones.column("phone_number", width=180, minwidth=100, anchor=tk.W, stretch=True)
        self.trv_engineer_phones.grid(row=1, column=0, sticky=tk.NSEW)

        # 下段: 所属・保守員2階層
        frm_affiliations: ttk.Frame = ttk.Frame(self)
        frm_affiliations.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=2)
        frm_affiliations.grid(row=2, column=0, sticky=tk.NSEW)

        frm_aff_bar: ttk.Frame = ttk.Frame(frm_affiliations)
        frm_aff_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        ttk.Label(frm_aff_bar, text="所属・保守員").pack(side=tk.LEFT, padx=(0, 8))
        self.btn_add_affiliation = ttk.Button(frm_aff_bar, text="＋所属")
        self.btn_add_affiliation.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_add_member = ttk.Button(frm_aff_bar, text="＋保守員")
        self.btn_add_member.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_delete_affiliation = ttk.Button(frm_aff_bar, text="削除")
        self.btn_delete_affiliation.pack(side=tk.RIGHT)

        frm_affiliations.rowconfigure(1, weight=1)
        self.trv_engineer_affiliations = (
            fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable(
                frm_affiliations,
                columns=("col1", "col2"),
                editable_columns=("col1", "col2"),
                allow_tree_column_edit=False,
                readonly_parent_nodes=False,
                enable_sibling_drag=False,
                show="tree headings",
                event_scope=self.SCOPE_ENGINEER_AFFILIATIONS,
                selectmode="browse",
            )
        )
        self.trv_engineer_affiliations.heading("#0", text="種別", anchor=tk.W)
        self.trv_engineer_affiliations.column("#0", width=88, minwidth=72, anchor=tk.W, stretch=False)
        self.trv_engineer_affiliations.heading("col1", text="所属名 / 氏名", anchor=tk.W)
        self.trv_engineer_affiliations.column("col1", width=160, minwidth=90, anchor=tk.W, stretch=True)
        self.trv_engineer_affiliations.heading("col2", text="フリガナ", anchor=tk.W)
        self.trv_engineer_affiliations.column("col2", width=150, minwidth=90, anchor=tk.W, stretch=True)
        self.trv_engineer_affiliations.grid(row=1, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            日時フォーカス離脱および各追加・削除ボタンのハンドラを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_scheduled_arrival_at.bind("<FocusOut>", self._on_data_change, add="+")
        self.ent_pre_departure_at.bind("<FocusOut>", self._on_data_change, add="+")

        self.btn_add_phone.configure(command=self._on_add_phone_click)
        self.btn_delete_phone.configure(command=self._on_delete_phone_click)
        self.btn_add_affiliation.configure(command=self._on_add_affiliation_click)
        self.btn_add_member.configure(command=self._on_add_member_click)
        self.btn_delete_affiliation.configure(command=self._on_delete_affiliation_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_history_candidates(
        self,
        candidates: fws_types_chat_template.FwsEngineerHistoryCandidates,
    ) -> None:
        """
        Summary:
            過去履歴から集約したコンボ候補を保持し、既存行のエディタへ反映します。
        Args:
            candidates: fws_types_chat_template.FwsEngineerHistoryCandidates - 履歴候補辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_engineer_pane_obj.set_history_candidates(candidates)
            # -> None
        """
        self._history_candidates = {
            "affiliation_names": list(candidates["affiliation_names"]),
            "engineer_names": list(candidates["engineer_names"]),
            "furiganas": list(candidates["furiganas"]),
            "phone_numbers": list(candidates["phone_numbers"]),
        }
        for row_id in self.trv_engineer_phones.get_children(""):
            self._configure_phone_editors(row_id)
        for aff_id in self.trv_engineer_affiliations.get_children(""):
            self._configure_affiliation_editors(aff_id)
            for member_id in self.trv_engineer_affiliations.get_children(aff_id):
                self._configure_member_editors(member_id)

    def get_data(self) -> fws_types_chat_template.FwsTicketOnsiteEngineerData:
        """
        Summary:
            保守員情報フォームおよび両ツリーの現在内容を取得します。
        Args:
            なし
        Returns:
            fws_types_chat_template.FwsTicketOnsiteEngineerData - 保守員情報全体辞書。
        Example:
            data = fws_engineer_pane_obj.get_data()
            # -> {'scheduled_arrival_at': '', 'pre_departure_at': '', 'phone_numbers': [], 'affiliations': []}
        """
        self.trv_engineer_phones.commit_edit()
        self.trv_engineer_affiliations.commit_edit()

        phone_numbers: list[str] = [
            str(self.trv_engineer_phones.set(row_id, "phone_number")).strip()
            for row_id in self.trv_engineer_phones.get_children("")
        ]
        affiliations: list[fws_types_chat_template.FwsTicketAffiliationData] = []
        for aff_id in self.trv_engineer_affiliations.get_children(""):
            members: list[fws_types_chat_template.FwsTicketEngineerMemberData] = []
            for member_id in self.trv_engineer_affiliations.get_children(aff_id):
                m_vals: tuple[str, ...] = tuple(
                    str(v) for v in self.trv_engineer_affiliations.item(member_id, "values")
                )
                members.append(
                    {
                        "engineer_name": m_vals[0].strip() if len(m_vals) > 0 else "",
                        "furigana": m_vals[1].strip() if len(m_vals) > 1 else "",
                    }
                )
            aff_vals: tuple[str, ...] = tuple(
                str(v) for v in self.trv_engineer_affiliations.item(aff_id, "values")
            )
            affiliations.append(
                {
                    "affiliation_name": aff_vals[0].strip() if len(aff_vals) > 0 else "",
                    "members": members,
                }
            )

        return {
            "scheduled_arrival_at": self.ent_scheduled_arrival_at.get().strip(),
            "pre_departure_at": self.ent_pre_departure_at.get().strip(),
            "phone_numbers": phone_numbers,
            "affiliations": affiliations,
        }

    def set_data(self, data: fws_types_chat_template.FwsTicketOnsiteEngineerData) -> None:
        """
        Summary:
            保守員情報フォームおよび両ツリーを指定データで再描画します。
        Args:
            data: fws_types_chat_template.FwsTicketOnsiteEngineerData - 保守員情報全体辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_engineer_pane_obj.set_data(engineer_data)
            # -> None
        """
        self.trv_engineer_phones.cancel_edit()
        self.trv_engineer_affiliations.cancel_edit()

        self.ent_scheduled_arrival_at.delete(0, tk.END)
        self.ent_scheduled_arrival_at.insert(0, data["scheduled_arrival_at"])
        self.ent_pre_departure_at.delete(0, tk.END)
        self.ent_pre_departure_at.insert(0, data["pre_departure_at"])

        phone_rows: tuple[str, ...] = self.trv_engineer_phones.get_children("")
        if phone_rows:
            self.trv_engineer_phones.delete(*phone_rows)
        for phone in data["phone_numbers"]:
            self._insert_phone_row(phone)

        aff_rows: tuple[str, ...] = self.trv_engineer_affiliations.get_children("")
        if aff_rows:
            self.trv_engineer_affiliations.delete(*aff_rows)
        for aff in data["affiliations"]:
            aff_id: str = self._insert_affiliation_node(aff["affiliation_name"])
            for member in aff["members"]:
                self._insert_member_node(
                    aff_id,
                    member["engineer_name"],
                    member["furigana"],
                )
    #endregion

    def clear(self) -> None:
        """
        Summary:
            日時入力欄・電話番号一覧・所属／保守員ツリーをすべてクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_engineer_pane_obj.clear()
            # -> None
        """
        self.set_data(
            {
                "scheduled_arrival_at": "",
                "pre_departure_at": "",
                "phone_numbers": [],
                "affiliations": [],
            }
        )
    #endregion

    #region Private Methods
    def _insert_phone_row(self, phone_number: str) -> str:
        """
        Summary:
            電話番号行を末尾へ挿入し、エディタ設定を適用します。
        Args:
            phone_number: str - 電話番号文字列。
        Returns:
            str - 挿入された行ID。
        """
        row_id: str = self.trv_engineer_phones.insert("", tk.END, values=(phone_number,))
        self._configure_phone_editors(row_id)
        return row_id

    def _insert_affiliation_node(self, affiliation_name: str) -> str:
        """
        Summary:
            所属ノードをルート直下へ挿入し、エディタ設定を適用します。
        Args:
            affiliation_name: str - 所属名文字列。
        Returns:
            str - 挿入された所属ノードID。
        """
        node_id: str = self.trv_engineer_affiliations.insert(
            "",
            tk.END,
            text="所属",
            values=(affiliation_name, ""),
            tags=("affiliation",),
            open=True,
        )
        self._configure_affiliation_editors(node_id)
        return node_id

    def _insert_member_node(
        self,
        affiliation_id: str,
        engineer_name: str,
        furigana: str,
    ) -> str:
        """
        Summary:
            保守員ノードを所属ノード配下へ挿入し、エディタ設定を適用します。
        Args:
            affiliation_id: str - 親所属ノードID。
            engineer_name: str - 保守員氏名。
            furigana: str - フリガナ。
        Returns:
            str - 挿入された保守員ノードID。
        """
        node_id: str = self.trv_engineer_affiliations.insert(
            affiliation_id,
            tk.END,
            text="保守員",
            values=(engineer_name, furigana),
            tags=("member",),
            open=True,
        )
        self._configure_member_editors(node_id)
        return node_id

    def _configure_phone_editors(self, row_id: str) -> None:
        """
        Summary:
            電話番号行のインラインエディタ設定を適用します。
        Args:
            row_id: str - 対象行ID。
        Returns:
            None - 戻り値なし。
        """
        editor_enum = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum
        self.trv_engineer_phones.set_node_editor(
            row_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="phone_number",
            values=self._history_candidates["phone_numbers"],
        )

    def _configure_affiliation_editors(self, node_id: str) -> None:
        """
        Summary:
            所属ノードのインラインエディタ設定を適用します。
        Args:
            node_id: str - 対象所属ノードID。
        Returns:
            None - 戻り値なし。
        """
        editor_enum = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum
        self.trv_engineer_affiliations.set_node_editor(
            node_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="col1",
            values=self._history_candidates["affiliation_names"],
        )
        self.trv_engineer_affiliations.set_node_editor(
            node_id,
            editor_enum.READONLY,
            column="col2",
        )

    def _configure_member_editors(self, node_id: str) -> None:
        """
        Summary:
            保守員ノードのインラインエディタ設定を適用します。
        Args:
            node_id: str - 対象保守員ノードID。
        Returns:
            None - 戻り値なし。
        """
        editor_enum = fws_gui_wgt_treeview_hierarchy_editable.FwsTreeEditorTypeEnum
        self.trv_engineer_affiliations.set_node_editor(
            node_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="col1",
            values=self._history_candidates["engineer_names"],
        )
        self.trv_engineer_affiliations.set_node_editor(
            node_id,
            editor_enum.COMBOBOX_EDITABLE,
            column="col2",
            values=self._history_candidates["furiganas"],
        )

    def _on_data_change(self, _event: Any = None) -> None:
        """
        Summary:
            保守員情報変更イベントを Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)

    def _on_add_phone_click(self) -> None:
        """
        Summary:
            空の電話番号行を追加して選択し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        row_id: str = self._insert_phone_row("")
        self.trv_engineer_phones.selection_set(row_id)
        self.trv_engineer_phones.see(row_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)

    def _on_delete_phone_click(self) -> None:
        """
        Summary:
            選択中の電話番号行を削除し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_engineer_phones.selection()
        if not selected:
            return
        self.trv_engineer_phones.delete(selected[0])
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)

    def _on_add_affiliation_click(self) -> None:
        """
        Summary:
            空の所属ノードを追加して選択し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        node_id: str = self._insert_affiliation_node("")
        self.trv_engineer_affiliations.selection_set(node_id)
        self.trv_engineer_affiliations.see(node_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)

    def _on_add_member_click(self) -> None:
        """
        Summary:
            選択中の所属ノード配下へ保守員ノードを追加し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_engineer_affiliations.selection()
        if not selected:
            return
        target_id: str = selected[0]
        tags: tuple[str, ...] = tuple(self.trv_engineer_affiliations.item(target_id, "tags"))
        aff_id: str = target_id if "affiliation" in tags else self.trv_engineer_affiliations.parent(target_id)
        if not aff_id:
            return
        member_id: str = self._insert_member_node(aff_id, "", "")
        self.trv_engineer_affiliations.item(aff_id, open=True)
        self.trv_engineer_affiliations.selection_set(member_id)
        self.trv_engineer_affiliations.see(member_id)
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)

    def _on_delete_affiliation_click(self) -> None:
        """
        Summary:
            選択中の所属または保守員ノードを削除し、変更通知イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected: tuple[str, ...] = self.trv_engineer_affiliations.selection()
        if not selected:
            return
        self.trv_engineer_affiliations.delete(selected[0])
        fws_gui_wgt_window.emit_event(self, self.EVENT_ENGINEER_DATA_CHANGE)
    #endregion
#endregion
