"""
Summary:
    左ペイン上部固定のチケット基本情報ヘッダーコンポーネントモジュール。
Description:
    緊急度・チケット番号（ロック時 readonly Entry 切替）・ロック解除ボタン、
    県域・ビル名コンボ、操作ボタン群（Description取込・保存・削除）、
    およびチケットURL・作業フォルダのハイパーリンクを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_text_diff
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region constants
_IGNORE_KEYSYMS: frozenset[str] = frozenset(
    {
        "Up",
        "Down",
        "Left",
        "Right",
        "Return",
        "KP_Enter",
        "Escape",
        "Tab",
        "Shift_L",
        "Shift_R",
        "Control_L",
        "Control_R",
        "Alt_L",
        "Alt_R",
    }
)
"""frozenset[str] - キー離上絞り込みイベント対象外とする制御キー名集合"""
#endregion

#region classes
class FwsViewComponentChatTemplateTicketHeader(ttk.Frame):
    """
    Summary:
        チケット基本4項目・操作ボタン・リンクをまとめる固定ヘッダーコンポーネント。
    Description:
        PKロック時はチケット番号コンボを readonly Entry へ切り替えてコピー可能状態を保ち、
        Description取込ボタンを非活性にします。差分あり項目は Diff.TCombobox スタイルで強調表示します。
    Example:
        fws_ticket_header_obj = FwsViewComponentChatTemplateTicketHeader(parent)
        fws_ticket_header_obj.set_key_locked(True)
        # -> <FwsViewComponentChatTemplateTicketHeader object>
    """

    SCOPE_TICKET_URL: str = "ticket_url"
    """str - チケットURLハイパーリンク識別スコープ"""
    SCOPE_WORK_FOLDER: str = "work_folder"
    """str - 作業フォルダハイパーリンク識別スコープ"""

    EVENT_BTN_DESCRIPTION_IMPORT_CLICK: str = "btn_description_import_click"
    """str - Description取込ボタン押下イベント名"""
    EVENT_BTN_SAVE_CLICK: str = "btn_save_click"
    """str - 保存ボタン押下イベント名"""
    EVENT_BTN_DELETE_CLICK: str = "btn_delete_click"
    """str - 削除ボタン押下イベント名"""
    EVENT_BTN_UNLOCK_CLICK: str = "btn_unlock_click"
    """str - ロック解除ボタン押下イベント名"""
    EVENT_CMB_TICKET_FIELD_KEY_RELEASE: str = "cmb_ticket_field_key_release"
    """str - 基本情報コンボのキー離上イベント名"""
    EVENT_CMB_TICKET_FIELD_CONFIRM: str = "cmb_ticket_field_confirm"
    """str - 基本情報コンボの値確定イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            チケット基本情報ヘッダーを生成し、UI構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj = FwsViewComponentChatTemplateTicketHeader(parent)
            # -> <FwsViewComponentChatTemplateTicketHeader object>
        """
        super().__init__(parent, **kwargs)
        self._is_key_locked: bool = False
        """bool - チケット番号ロック状態フラグ"""
        self._var_ticket_locked: tk.StringVar = tk.StringVar(value="")
        """tk.StringVar - ロック時 readonly Entry 用チケット番号変数"""
        self._field_combos: dict[str, ttk.Combobox] = {}
        """dict[str, ttk.Combobox] - field_key とコンボボックスの対応辞書"""

        self.cmb_urgency: ttk.Combobox
        """ttk.Combobox - 緊急度入力コンボボックス"""
        self.cmb_ticket_number: ttk.Combobox
        """ttk.Combobox - チケット番号入力コンボボックス"""
        self.ent_ticket_number_locked: ttk.Entry
        """ttk.Entry - ロック時コピー可能読み取り専用チケット番号欄"""
        self.btn_unlock: ttk.Button
        """ttk.Button - ロック解除ボタン"""
        self.cmb_prefecture: ttk.Combobox
        """ttk.Combobox - 県域入力コンボボックス"""
        self.cmb_building_name: ttk.Combobox
        """ttk.Combobox - ビル名入力コンボボックス"""
        self.btn_description_import: ttk.Button
        """ttk.Button - Description取込起動ボタン"""
        self.btn_save: ttk.Button
        """ttk.Button - 保存ボタン"""
        self.btn_delete: ttk.Button
        """ttk.Button - 削除ボタン"""
        self.lnk_ticket_url: fws_gui_wgt_hyperlink.FwsHyperlink
        """fws_gui_wgt_hyperlink.FwsHyperlink - チケットURLハイパーリンク"""
        self.lnk_work_folder: fws_gui_wgt_hyperlink.FwsHyperlink
        """fws_gui_wgt_hyperlink.FwsHyperlink - 作業フォルダハイパーリンク"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            基本情報5行分のウィジェットを生成して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        # 1行目: 緊急度 + チケット番号（ロック時 readonly Entry 切替）+ ロック解除
        frm_row1: ttk.Frame = ttk.Frame(self)
        frm_row1.columnconfigure(3, weight=1)
        frm_row1.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        ttk.Label(frm_row1, text="緊急度:").grid(row=0, column=0, sticky=tk.W, padx=(0, 3))
        self.cmb_urgency = ttk.Combobox(frm_row1, width=9)
        self.cmb_urgency.grid(row=0, column=1, sticky=tk.W, padx=(0, 8))

        ttk.Label(frm_row1, text="チケット番号:").grid(row=0, column=2, sticky=tk.W, padx=(0, 3))
        self.cmb_ticket_number = ttk.Combobox(frm_row1, width=1)
        self.cmb_ticket_number.grid(row=0, column=3, sticky=tk.EW, padx=(0, 6))

        self.ent_ticket_number_locked = ttk.Entry(
            frm_row1,
            textvariable=self._var_ticket_locked,
            state="readonly",
            width=1,
        )
        self.ent_ticket_number_locked.grid(row=0, column=3, sticky=tk.EW, padx=(0, 6))
        self.ent_ticket_number_locked.grid_remove()

        self.btn_unlock = ttk.Button(frm_row1, text="ロック解除")
        self.btn_unlock.grid(row=0, column=4, sticky=tk.E)

        # 2行目: 県域 + ビル名
        frm_row2: ttk.Frame = ttk.Frame(self)
        frm_row2.columnconfigure(1, weight=1, uniform="row2")
        frm_row2.columnconfigure(3, weight=2, uniform="row2")
        frm_row2.grid(row=1, column=0, sticky=tk.EW, pady=(0, 4))

        ttk.Label(frm_row2, text="県域:").grid(row=0, column=0, sticky=tk.W, padx=(0, 3))
        self.cmb_prefecture = ttk.Combobox(frm_row2, width=1)
        self.cmb_prefecture.grid(row=0, column=1, sticky=tk.EW, padx=(0, 8))

        ttk.Label(frm_row2, text="ビル名:").grid(row=0, column=2, sticky=tk.W, padx=(0, 3))
        self.cmb_building_name = ttk.Combobox(frm_row2, width=1)
        self.cmb_building_name.grid(row=0, column=3, sticky=tk.EW)

        # 3行目: アクションボタン行
        frm_row3: ttk.Frame = ttk.Frame(self)
        frm_row3.grid(row=2, column=0, sticky=tk.EW, pady=(0, 4))

        self.btn_description_import = ttk.Button(frm_row3, text="Description取込")
        self.btn_description_import.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_save = ttk.Button(frm_row3, text="保存")
        self.btn_save.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_delete = ttk.Button(frm_row3, text="削除")
        self.btn_delete.pack(side=tk.LEFT)

        # 4行目: チケットURL
        frm_row4: ttk.Frame = ttk.Frame(self)
        frm_row4.columnconfigure(1, weight=1)
        frm_row4.grid(row=3, column=0, sticky=tk.EW, pady=(0, 2))

        ttk.Label(frm_row4, text="チケットURL:", width=12, anchor=tk.W).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4)
        )
        self.lnk_ticket_url = fws_gui_wgt_hyperlink.FwsHyperlink(
            frm_row4,
            event_scope=self.SCOPE_TICKET_URL,
        )
        self.lnk_ticket_url.grid(row=0, column=1, sticky=tk.EW)

        # 5行目: 作業フォルダ
        frm_row5: ttk.Frame = ttk.Frame(self)
        frm_row5.columnconfigure(1, weight=1)
        frm_row5.grid(row=4, column=0, sticky=tk.EW)

        ttk.Label(frm_row5, text="作業フォルダ:", width=12, anchor=tk.W).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4)
        )
        self.lnk_work_folder = fws_gui_wgt_hyperlink.FwsHyperlink(
            frm_row5,
            event_scope=self.SCOPE_WORK_FOLDER,
        )
        self.lnk_work_folder.grid(row=0, column=1, sticky=tk.EW)

        self._field_combos = {
            "urgency": self.cmb_urgency,
            "ticket_number": self.cmb_ticket_number,
            "prefecture": self.cmb_prefecture,
            "building_name": self.cmb_building_name,
        }

    def _bind_events(self) -> None:
        """
        Summary:
            ボタンおよび基本情報コンボ操作を中継専用メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_description_import.configure(command=self._on_description_import_click)
        self.btn_save.configure(command=self._on_save_click)
        self.btn_delete.configure(command=self._on_delete_click)
        self.btn_unlock.configure(command=self._on_unlock_click)

        for field_key, combo in self._field_combos.items():
            combo.bind(
                "<KeyRelease>",
                functools.partial(self._on_field_key_release, field_key),
                add="+",
            )
            confirm_handler = functools.partial(self._on_field_confirm, field_key)
            combo.bind("<<ComboboxSelected>>", confirm_handler, add="+")
            combo.bind("<Return>", confirm_handler, add="+")
            combo.bind("<FocusOut>", confirm_handler, add="+")
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_basic_data(self) -> dict[str, str]:
        """
        Summary:
            基本4項目の現在値を前後トリム済み辞書で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - ticket_number / urgency / prefecture / building_name を含む辞書。
        Example:
            basic = fws_ticket_header_obj.get_basic_data()
            # -> {'ticket_number': 'TKT-001', 'urgency': 'high1', 'prefecture': '東京', 'building_name': '本社ビル'}
        """
        return {
            "ticket_number": self.get_ticket_number(),
            "urgency": self.cmb_urgency.get().strip(),
            "prefecture": self.cmb_prefecture.get().strip(),
            "building_name": self.cmb_building_name.get().strip(),
        }

    def set_basic_data(
        self,
        ticket_number: str,
        urgency: str,
        prefecture: str,
        building_name: str,
    ) -> None:
        """
        Summary:
            基本4項目の表示値を一括設定します。
        Args:
            ticket_number: str - チケット番号。
            urgency: str - 緊急度。
            prefecture: str - 県域。
            building_name: str - ビル名。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_basic_data("TKT-001", "high1", "東京", "本社ビル")
            # -> None
        """
        self.set_ticket_number(ticket_number)
        self.set_urgency(urgency)
        self.set_prefecture(prefecture)
        self.set_building_name(building_name)

    def get_ticket_number(self) -> str:
        """
        Summary:
            現在のチケット番号を前後トリム済みで返却します。
        Args:
            なし
        Returns:
            str - チケット番号。
        Example:
            ticket_no = fws_ticket_header_obj.get_ticket_number()
            # -> 'TKT-001'
        """
        if self._is_key_locked:
            return self._var_ticket_locked.get().strip()
        return self.cmb_ticket_number.get().strip()

    def set_ticket_number(self, value: str) -> None:
        """
        Summary:
            チケット番号欄（コンボおよびロック用readonly Entry）の値を更新します。
        Args:
            value: str - 設定するチケット番号。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_ticket_number("TKT-001")
            # -> None
        """
        self.cmb_ticket_number.set(value)
        self._var_ticket_locked.set(value)

    def set_urgency(self, value: str) -> None:
        """
        Summary:
            緊急度コンボの表示値を更新します。
        Args:
            value: str - 設定する緊急度文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_urgency("high1")
            # -> None
        """
        self.cmb_urgency.set(value)

    def set_prefecture(self, value: str) -> None:
        """
        Summary:
            県域コンボの表示値を更新します。
        Args:
            value: str - 設定する県域文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_prefecture("東京")
            # -> None
        """
        self.cmb_prefecture.set(value)

    def set_building_name(self, value: str) -> None:
        """
        Summary:
            ビル名コンボの表示値を更新します。
        Args:
            value: str - 設定するビル名文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_building_name("本社ビル")
            # -> None
        """
        self.cmb_building_name.set(value)

    def set_candidates(
        self,
        urgencies: list[str],
        ticket_numbers: list[str],
        prefectures: list[str],
        building_names: list[str],
    ) -> None:
        """
        Summary:
            基本4項目コンボの候補リストを一括更新します。
        Args:
            urgencies: list[str] - 緊急度候補リスト。
            ticket_numbers: list[str] - チケット番号候補リスト。
            prefectures: list[str] - 県域候補リスト。
            building_names: list[str] - ビル名候補リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_candidates(["high1"], ["TKT-001"], ["東京"], ["本社ビル"])
            # -> None
        """
        self.cmb_urgency["values"] = urgencies
        self.cmb_ticket_number["values"] = ticket_numbers
        self.cmb_prefecture["values"] = prefectures
        self.cmb_building_name["values"] = building_names

    def set_combobox_values(self, field_key: str, values: list[str]) -> None:
        """
        Summary:
            指定フィールドのコンボボックス候補リストを更新します。
        Args:
            field_key: str - urgency / ticket_number / prefecture / building_name。
            values: list[str] - 設定する候補リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_combobox_values("prefecture", ["東京", "大阪"])
            # -> None
        """
        combo: ttk.Combobox | None = self._field_combos.get(field_key)
        if combo is not None:
            combo["values"] = values

    def set_ticket_url(self, url: str) -> None:
        """
        Summary:
            チケットURLハイパーリンクを更新します。
        Args:
            url: str - 遷移先URL文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_ticket_url("https://example.com/TKT-001")
            # -> None
        """
        self.lnk_ticket_url.set_link(url)

    def set_work_folder_link(self, path: str, text: str = "") -> None:
        """
        Summary:
            作業フォルダハイパーリンクを更新します。
        Args:
            path: str - フォルダパス文字列。
            text: str - 表示文字列（省略時は path を表示）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_work_folder_link("C:/work/TKT-001", text="TKT-001")
            # -> None
        """
        self.lnk_work_folder.set_link(path, text=text)
    #endregion

    def set_key_locked(self, is_locked: bool) -> None:
        """
        Summary:
            チケット番号のロック状態を切り替え、表示ウィジェットと取込ボタン活性を更新します。
        Args:
            is_locked: bool - ロックする場合は True、解除する場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_key_locked(True)
            # -> None
        """
        self._is_key_locked = bool(is_locked)
        if self._is_key_locked:
            self._var_ticket_locked.set(self.cmb_ticket_number.get().strip())
            self.cmb_ticket_number.grid_remove()
            self.ent_ticket_number_locked.grid()
            self.btn_description_import.state(["disabled"])
        else:
            self.cmb_ticket_number.set(self._var_ticket_locked.get().strip())
            self.ent_ticket_number_locked.grid_remove()
            self.cmb_ticket_number.grid()
            self.btn_description_import.state(["!disabled"])

    def set_basic_field_highlights(self, diff_fields: set[str]) -> None:
        """
        Summary:
            差分が検出された基本項目コンボへ強調スタイルを適用します。
        Args:
            diff_fields: set[str] - 強調対象 field_key の集合。
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.set_basic_field_highlights({"building_name"})
            # -> None
        """
        for field_key, combo in self._field_combos.items():
            combo.configure(style="Diff.TCombobox" if field_key in diff_fields else "TCombobox")

    def clear_inputs(self) -> None:
        """
        Summary:
            基本4項目・リンク・差分強調をすべてクリアし、ロック状態を解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.clear_inputs()
            # -> None
        """
        self.set_key_locked(False)
        self.set_basic_data("", "", "", "")
        self.set_basic_field_highlights(set())
        self.set_ticket_url("")
        self.set_work_folder_link("")

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて差分強調用 Diff.TCombobox スタイルを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_ticket_header_obj.refresh_theme()
            # -> None
        """
        colors: dict[str, str] = (
            fws_gui_wgt_text_diff.DARK_DIFF_COLORS
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_wgt_text_diff.LIGHT_DIFF_COLORS
        )
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        style: ttk.Style = ttk.Style(self)
        style.configure(
            "Diff.TCombobox",
            fieldbackground=colors["replace_line_bg"],
            background=palette["button_bg"],
            foreground=colors["fg"],
            arrowcolor=colors["fg"],
            bordercolor=palette["border"],
        )
        style.map(
            "Diff.TCombobox",
            fieldbackground=[("disabled", palette["disabled_bg"]), ("readonly", colors["replace_line_bg"])],
            foreground=[("disabled", palette["disabled_fg"])],
        )
    #endregion

    #region Private Methods
    def _on_description_import_click(self) -> None:
        """
        Summary:
            Description取込ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_DESCRIPTION_IMPORT_CLICK)

    def _on_save_click(self) -> None:
        """
        Summary:
            保存ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SAVE_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_DELETE_CLICK)

    def _on_unlock_click(self) -> None:
        """
        Summary:
            ロック解除ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_UNLOCK_CLICK)

    def _on_field_key_release(self, field_key: str, event: Any = None) -> None:
        """
        Summary:
            基本項目コンボのキー離上イベントを Event 層へ中継します。
        Args:
            field_key: str - 対象フィールド識別キー。
            event: Any - Tkinter KeyRelease イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and getattr(event, "keysym", "") in _IGNORE_KEYSYMS:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CMB_TICKET_FIELD_KEY_RELEASE,
            field_key,
        )

    def _on_field_confirm(self, field_key: str, _event: Any = None) -> None:
        """
        Summary:
            基本項目コンボの確定イベントを Event 層へ中継します。
        Args:
            field_key: str - 対象フィールド識別キー。
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CMB_TICKET_FIELD_CONFIRM,
            field_key,
        )
    #endregion
#endregion
