"""
Summary:
    チャットテンプレートアプリの解析結果ツリー表示コンポーネントモジュール。
Description:
    ttk.Frame を継承し、読み取り専用の ttk.Treeview と縦横スクロールバーを備えた
    解析結果ツリーコンポーネントを提供します。
    通常表示（2列: 項目 / 値）とDB差分比較表示（4列: 項目 / DB値 / 現在値 / 判定）の
    切替およびライト／ダーク両テーマの色分けタグ再適用に対応します。
Attachment:
    なし
Version:
    0.9.1.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_text_diff

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
#endregion

#region classes
class FwsViewComponentChatTemplateParsedTree(ttk.Frame):
    """
    Summary:
        解析結果およびDB差分比較結果を読み取り専用で表示するツリーコンポーネント。
    Description:
        通常時はメイン画面上部4項目と重複する基本情報を省略した2列構成、
        差分比較時は変更前のDB値を確認できるよう基本情報カテゴリを先頭に含めた
        4列構成（4色タグ付き）で階層表示します。
    Example:
        fws_view_component_chat_template_parsed_tree_obj = FwsViewComponentChatTemplateParsedTree(parent)
        fws_view_component_chat_template_parsed_tree_obj.build_ui()
        # -> <FwsViewComponentChatTemplateParsedTree object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            解析結果ツリーコンポーネントの基底クラスと属性を初期化します。
        Description:
            UI構築処理は build_ui へ分離し、コンストラクタでは
            ウィジェット属性の型宣言のみを行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj = FwsViewComponentChatTemplateParsedTree(parent)
            # -> <FwsViewComponentChatTemplateParsedTree object>
        """
        super().__init__(parent, **kwargs)
        self.trv_parsed_result: ttk.Treeview
        """ttk.Treeview - 解析結果・差分比較表示用の読み取り専用ツリー"""
        self._scb_v: ttk.Scrollbar
        """ttk.Scrollbar - 垂直スクロールバー"""
        self._scb_h: ttk.Scrollbar
        """ttk.Scrollbar - 水平スクロールバー"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            読み取り専用 Treeview と縦横スクロールバーを構築して配置します。
        Description:
            初期状態として通常2列構成および現在カラーモードに応じたタグ配色を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj.build_ui()
            # -> None（ツリーおよびスクロールバーを構築しテーマ配色を適用）
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.trv_parsed_result = ttk.Treeview(
            self,
            columns=("value",),
            show="tree headings",
            selectmode="browse",
        )
        self._scb_v = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.trv_parsed_result.yview)
        self._scb_h = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.trv_parsed_result.xview)
        self.trv_parsed_result.configure(
            yscrollcommand=self._scb_v.set,
            xscrollcommand=self._scb_h.set,
        )

        self.trv_parsed_result.grid(row=0, column=0, sticky=tk.NSEW)
        self._scb_v.grid(row=0, column=1, sticky=tk.NS)
        self._scb_h.grid(row=1, column=0, sticky=tk.EW)

        self._configure_columns(is_diff_mode=False)
        fws_gui_util_style.apply_widget_theme(self)

    def set_normal_data(self, data: fws_types_chat_template.FwsDescriptionImportData) -> None:
        """
        Summary:
            通常2列構成で解析結果データをツリーへ描画します。
        Description:
            上部フォームと重複する基本4項目は省略し、ルート直下に
            対応内容・機器一覧・予備品・工程一覧の4カテゴリを展開状態で表示します。
        Args:
            data: fws_types_chat_template.FwsDescriptionImportData - 描画対象の解析済みデータ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj.set_normal_data(parsed_data)
            # -> None（2列通常モードで4カテゴリを展開表示）
        """
        self.trv_parsed_result.delete(*self.trv_parsed_result.get_children())
        self._configure_columns(is_diff_mode=False)

        # 1. 対応内容
        self.trv_parsed_result.insert(
            "",
            tk.END,
            text="対応内容",
            values=(data["work_title"],),
            open=True,
        )

        # 2. 機器一覧
        devices_root_id: str = self.trv_parsed_result.insert(
            "",
            tk.END,
            text="機器一覧",
            values=("",),
            open=True,
        )
        for device in data["devices"]:
            host_label: str = device["host_name"] or "(ホスト名なし)"
            parent_text: str = (
                f"{device['device_no']} {host_label}" if device["device_no"] else host_label
            )
            device_parent_id: str = self.trv_parsed_result.insert(
                devices_root_id,
                tk.END,
                text=parent_text,
                values=("",),
                open=True,
            )
            device_attrs: tuple[tuple[str, str], ...] = (
                ("ホスト名", device["host_name"]),
                ("ラック番号", device["rack_name"]),
                ("機器種別", device["device_type"]),
                ("機器名", device["model_name"]),
                ("本体S/N", device["serial_number"]),
            )
            for label_text, value_text in device_attrs:
                self.trv_parsed_result.insert(
                    device_parent_id,
                    tk.END,
                    text=label_text,
                    values=(value_text,),
                )
            part_parent_id: str = self.trv_parsed_result.insert(
                device_parent_id,
                tk.END,
                text="パーツS/N",
                values=("",),
                open=True,
            )
            for part_serial in device["part_serials"]:
                self.trv_parsed_result.insert(
                    part_parent_id,
                    tk.END,
                    text=part_serial["label"] or "パーツ",
                    values=(part_serial["serial_number"],),
                )

        # 3. 予備品
        spare_root_id: str = self.trv_parsed_result.insert(
            "",
            tk.END,
            text="予備品",
            values=("",),
            open=True,
        )
        for idx, line in enumerate(data["spare"].splitlines(), start=1):
            self.trv_parsed_result.insert(
                spare_root_id,
                tk.END,
                text=str(idx),
                values=(line,),
            )

        # 4. 工程一覧
        steps_root_id: str = self.trv_parsed_result.insert(
            "",
            tk.END,
            text="工程一覧",
            values=("",),
            open=True,
        )
        for idx, step in enumerate(data["steps"], start=1):
            step_label: str = step["step_no"] or str(idx)
            step_id: str = self.trv_parsed_result.insert(
                steps_root_id,
                tk.END,
                text=step_label,
                values=(step["title"],),
                open=True,
            )
            for sub_step in step["sub_steps"]:
                self.trv_parsed_result.insert(
                    step_id,
                    tk.END,
                    text=sub_step["sub_no"],
                    values=(sub_step["title"],),
                )

    def set_diff_data(self, diff_result: fws_types_chat_template.FwsDescriptionDiffResult) -> None:
        """
        Summary:
            4列差分比較構成でDB値との差分結果をツリーへ描画します。
        Description:
            変更前のDB値を一覧確認できるよう基本情報カテゴリ（緊急度・県域・ビル名・対応内容）を
            先頭に配置し、機器一覧・予備品・工程一覧と合わせて4色タグ付きで表示します。
        Args:
            diff_result: fws_types_chat_template.FwsDescriptionDiffResult - 描画対象の差分比較結果。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj.set_diff_data(diff_result)
            # -> None（4列差分比較モードで色分け表示）
        """
        self.trv_parsed_result.delete(*self.trv_parsed_result.get_children())
        self._configure_columns(is_diff_mode=True)

        # 1. 基本情報（変更前のDB値を一覧確認するため先頭に配置）
        basic_root_id: str = self._insert_diff_parent_node("基本情報", diff_result["basic_status"])
        for item in diff_result["basic_items"]:
            self._insert_diff_item_node(basic_root_id, item)

        # 2. 機器一覧
        devices_root_id: str = self._insert_diff_parent_node(
            "機器一覧",
            diff_result["devices_status"],
        )
        for device in diff_result["devices"]:
            device_parent_id: str = self._insert_diff_parent_node(
                device["header_label"],
                device["status"],
                parent_id=devices_root_id,
            )
            for attr_item in device["attributes"]:
                self._insert_diff_item_node(device_parent_id, attr_item)
            part_parent_id: str = self._insert_diff_parent_node(
                "パーツS/N",
                device["parts_status"],
                parent_id=device_parent_id,
            )
            for part_item in device["part_serials"]:
                self._insert_diff_item_node(part_parent_id, part_item)

        # 3. 予備品
        spare_root_id: str = self._insert_diff_parent_node("予備品", diff_result["spare_status"])
        for spare_item in diff_result["spare_items"]:
            self._insert_diff_item_node(spare_root_id, spare_item)

        # 4. 工程一覧
        steps_root_id: str = self._insert_diff_parent_node("工程一覧", diff_result["steps_status"])
        for step in diff_result["steps"]:
            step_id: str = self.trv_parsed_result.insert(
                steps_root_id,
                tk.END,
                text=step["step_no"],
                values=(step["db_title"], step["new_title"], step["row_status"]),
                tags=(self._status_to_tag(step["row_status"]),),
                open=True,
            )
            for sub_item in step["sub_steps"]:
                self._insert_diff_item_node(step_id, sub_item)

    def clear(self) -> None:
        """
        Summary:
            ツリーの全ノードを削除し、通常2列構成へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj.clear()
            # -> None（全ノード削除・通常2列構成へ復帰）
        """
        self.trv_parsed_result.delete(*self.trv_parsed_result.get_children())
        self._configure_columns(is_diff_mode=False)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて差分色分けタグ配色を再適用します。
        Description:
            FwsTextDiff の LIGHT_DIFF_COLORS / DARK_DIFF_COLORS を参照して
            same / changed / added / deleted / parent_diff タグを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_chat_template_parsed_tree_obj.refresh_theme()
            # -> None（テーマに応じた差分タグ配色を再適用）
        """
        colors: dict[str, str] = (
            fws_gui_wgt_text_diff.DARK_DIFF_COLORS
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_wgt_text_diff.LIGHT_DIFF_COLORS
        )
        self.trv_parsed_result.tag_configure("same", background=colors["bg"], foreground=colors["fg"])
        self.trv_parsed_result.tag_configure(
            "changed",
            background=colors["replace_line_bg"],
            foreground=colors["fg"],
        )
        self.trv_parsed_result.tag_configure(
            "added",
            background=colors["insert_line_bg"],
            foreground=colors["fg"],
        )
        self.trv_parsed_result.tag_configure(
            "deleted",
            background=colors["delete_line_bg"],
            foreground=colors["fg"],
        )
        self.trv_parsed_result.tag_configure(
            "parent_diff",
            background=colors["replace_line_bg"],
            foreground=colors["fg"],
        )
    #endregion

    #region Private Methods
    def _configure_columns(self, is_diff_mode: bool) -> None:
        """
        Summary:
            ツリーの列構成と見出し文言を通常2列モードまたは差分比較4列モードへ切り替えます。
        Args:
            is_diff_mode: bool - 差分比較4列モードの場合は True、通常2列モードの場合は False。
        Returns:
            None - 戻り値なし。
        """
        if is_diff_mode:
            self.trv_parsed_result.configure(columns=("db_value", "value", "status"))
            self.trv_parsed_result.heading("#0", text="項目", anchor=tk.W)
            self.trv_parsed_result.column("#0", width=150, minwidth=100, anchor=tk.W, stretch=False)
            self.trv_parsed_result.heading("db_value", text="DB値", anchor=tk.W)
            self.trv_parsed_result.column("db_value", width=130, minwidth=80, anchor=tk.W, stretch=True)
            self.trv_parsed_result.heading("value", text="現在値", anchor=tk.W)
            self.trv_parsed_result.column("value", width=130, minwidth=80, anchor=tk.W, stretch=True)
            self.trv_parsed_result.heading("status", text="判定", anchor=tk.CENTER)
            self.trv_parsed_result.column("status", width=65, minwidth=55, anchor=tk.CENTER, stretch=False)
        else:
            self.trv_parsed_result.configure(columns=("value",))
            self.trv_parsed_result.heading("#0", text="項目", anchor=tk.W)
            self.trv_parsed_result.column("#0", width=160, minwidth=110, anchor=tk.W, stretch=False)
            self.trv_parsed_result.heading("value", text="値", anchor=tk.W)
            self.trv_parsed_result.column("value", width=220, minwidth=120, anchor=tk.W, stretch=True)

    def _status_to_tag(self, status: str) -> str:
        """
        Summary:
            判定ステータス文字列に対応する Treeview タグ名を返却します。
        Args:
            status: str - 判定ステータス文字列。
        Returns:
            str - 対応するタグ名。
        """
        tag_map: dict[str, str] = {
            "一致": "same",
            "変更": "changed",
            "追加": "added",
            "削除": "deleted",
            "相違あり": "parent_diff",
        }
        return tag_map.get(status, "same")

    def _insert_diff_parent_node(
        self,
        text: str,
        status: str,
        parent_id: str = "",
    ) -> str:
        """
        Summary:
            差分比較用の親ノードを挿入してノードIDを返却します。
        Args:
            text: str - 親ノードの見出し文字列。
            status: str - 判定ステータス文字列。
            parent_id: str - 配置先の親ノードID。ルート直下は空文字。
        Returns:
            str - 挿入された親ノードID。
        """
        return self.trv_parsed_result.insert(
            parent_id,
            tk.END,
            text=text,
            values=("", "", status),
            tags=(self._status_to_tag(status),),
            open=True,
        )

    def _insert_diff_item_node(
        self,
        parent_id: str,
        item: fws_types_chat_template.FwsDescriptionDiffItem,
    ) -> str:
        """
        Summary:
            差分比較用の明細ノードを挿入してノードIDを返却します。
        Args:
            parent_id: str - 配置先の親ノードID。
            item: fws_types_chat_template.FwsDescriptionDiffItem - 差分明細データ。
        Returns:
            str - 挿入された明細ノードID。
        """
        return self.trv_parsed_result.insert(
            parent_id,
            tk.END,
            text=item["label"],
            values=(item["db_value"], item["new_value"], item["status"]),
            tags=(self._status_to_tag(item["status"]),),
        )
    #endregion
#endregion
