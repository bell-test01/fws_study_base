"""
Summary:
    ダイアログスクリプトツールの右下ペイン（分岐条件管理／スクリプト切替実行）コンポーネントモジュール。
Description:
    台本編集モード時は選択ステップに紐づく分岐条件（後続切替／途中差込）の登録・更新・削除フォームを提供し、
    実行モード時は定義済み分岐条件の即時適用（ボタンまたはダブルクリック）および想定外イレギュラー用の
    アドホック切替・差し込みパネルを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_treeview_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsViewComponentDialogueBranchPane(ttk.Frame):
    """
    Summary:
        分岐条件一覧と、モード別の分岐編集／実行切替パネルをまとめた右下ペインコンポーネントクラス。
    Description:
        切替先台本コンボボックスでは同名台本が存在する場合でも ID 末尾を付与して一意解決します。
    Example:
        pane = FwsViewComponentDialogueBranchPane(parent_pane)
        # -> <FwsViewComponentDialogueBranchPane object>
    """

    EVENT_TRV_BRANCH_SELECT: str = "trv_branch_select"
    """str - 分岐条件一覧行選択イベント名"""

    EVENT_TRV_BRANCH_DOUBLE_CLICK: str = "trv_branch_double_click"
    """str - 分岐条件一覧ダブルクリックイベント名（実行時即時適用用）"""

    EVENT_BTN_BRANCH_NEW_CLICK: str = "btn_branch_new_click"
    """str - 新規条件ボタン押下イベント名"""

    EVENT_BTN_BRANCH_SAVE_CLICK: str = "btn_branch_save_click"
    """str - 条件追加／更新ボタン押下イベント名"""

    EVENT_BTN_BRANCH_DELETE_CLICK: str = "btn_branch_delete_click"
    """str - 条件削除ボタン押下イベント名"""

    EVENT_BTN_BRANCH_APPLY_CLICK: str = "btn_branch_apply_click"
    """str - 選択した分岐条件を実行するボタン押下イベント名"""

    EVENT_BTN_ADHOC_INSERT_CLICK: str = "btn_adhoc_insert_click"
    """str - アドホック途中差込ボタン押下イベント名"""

    EVENT_BTN_ADHOC_REPLACE_CLICK: str = "btn_adhoc_replace_click"
    """str - アドホック後続切替ボタン押下イベント名"""

    _COLUMNS: tuple[str, ...] = (
        "condition_label",
        "switch_mode_label",
        "target_script_title",
        "memo",
    )
    """tuple[str, ...] - 分岐条件一覧テーブルの列ID定義"""

    _SWITCH_MODE_OPTIONS: tuple[str, ...] = (
        "途中差込（戻ってくる）",
        "後続切替（ジャンプ）",
    )
    """tuple[str, ...] - 分岐切替方式選択肢"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = 6,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            分岐・切替ペインを生成し、ウィジェット構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            pane = FwsViewComponentDialogueBranchPane(parent_pane)
            # -> <FwsViewComponentDialogueBranchPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._workspace_mode: str = fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE
        """str - 現在のワークスペースモード（template / session）"""
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の再入防止フラグ"""
        self._script_labels: list[str] = []
        """list[str] - 切替先台本コンボボックス表示ラベル一覧"""
        self._script_label_to_id: dict[str, str] = {}
        """dict[str, str] - 台本表示ラベルから script_id への一意変換辞書"""
        self._script_id_to_label: dict[str, str] = {}
        """dict[str, str] - script_id から台本表示ラベルへの逆引き辞書"""

        self._lbl_header: ttk.Label
        """ttk.Label - ペイン見出しラベル"""
        self._trv_branches: fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 分岐条件一覧テーブル"""

        self._frm_template_controls: ttk.Frame
        """ttk.Frame - 台本編集モード用分岐条件フォーム"""
        self._ent_condition_label: ttk.Entry
        """ttk.Entry - 分岐条件ラベル入力欄"""
        self._cmb_switch_mode: ttk.Combobox
        """ttk.Combobox - 切替方式選択コンボボックス"""
        self._cmb_target_script: ttk.Combobox
        """ttk.Combobox - 切替先台本選択コンボボックス"""
        self._ent_branch_memo: ttk.Entry
        """ttk.Entry - 補足メモ入力欄"""
        self._btn_branch_save: ttk.Button
        """ttk.Button - 分岐条件追加/更新ボタン"""
        self._btn_branch_new: ttk.Button
        """ttk.Button - 新規条件ボタン"""
        self._btn_branch_delete: ttk.Button
        """ttk.Button - 条件削除ボタン"""

        self._frm_session_controls: ttk.Frame
        """ttk.Frame - 実行モード用分岐適用・アドホック切替パネル"""
        self._btn_branch_apply: ttk.Button
        """ttk.Button - 選択分岐適用ボタン"""
        self._lbl_applied_info: ttk.Label
        """ttk.Label - 適用済み分岐表示ラベル"""
        self._cmb_adhoc_target: ttk.Combobox
        """ttk.Combobox - アドホック切替先台本コンボボックス"""
        self._ent_adhoc_label: ttk.Entry
        """ttk.Entry - アドホック切替条件メモ入力欄"""
        self._btn_adhoc_insert: ttk.Button
        """ttk.Button - アドホック途中差込ボタン"""
        self._btn_adhoc_replace: ttk.Button
        """ttk.Button - アドホック後続切替ボタン"""

        self._create_widgets()
        self._bind_events()
        self.set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE)
        self.set_controls_enabled(False)
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            分岐一覧テーブルおよびモード別の下部操作パネルを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self._lbl_header = ttk.Label(self, text="分岐条件管理（台本編集）")
        self._lbl_header.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))

        self.rowconfigure(1, weight=1)
        self._trv_branches = fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            self,
            editable_columns=(),
            enable_sort=False,
            enable_row_drag=False,
            columns=self._COLUMNS,
            show="headings",
            selectmode="browse",
        )
        self._trv_branches.heading("condition_label", text="条件", anchor=tk.W)
        self._trv_branches.heading("switch_mode_label", text="方式", anchor=tk.CENTER)
        self._trv_branches.heading("target_script_title", text="切替先台本", anchor=tk.W)
        self._trv_branches.heading("memo", text="補足", anchor=tk.W)

        self._trv_branches.column("condition_label", width=78, minwidth=55, stretch=False, anchor=tk.W)
        self._trv_branches.column("switch_mode_label", width=52, minwidth=44, stretch=False, anchor=tk.CENTER)
        self._trv_branches.column("target_script_title", width=120, minwidth=80, stretch=True, anchor=tk.W)
        self._trv_branches.column("memo", width=85, minwidth=50, stretch=False, anchor=tk.W)
        self._trv_branches.grid(row=1, column=0, sticky=tk.NSEW, pady=(0, 6))

        # 台本編集モード用フォーム
        self._frm_template_controls = ttk.Frame(self)
        self._frm_template_controls.grid(row=2, column=0, sticky=tk.EW)
        self._frm_template_controls.columnconfigure(1, weight=1)

        ttk.Label(self._frm_template_controls, text="条件ラベル").grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._ent_condition_label = ttk.Entry(self._frm_template_controls)
        self._ent_condition_label.grid(row=0, column=1, sticky=tk.EW, pady=(0, 3))

        ttk.Label(self._frm_template_controls, text="切替方式").grid(
            row=1, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_switch_mode = ttk.Combobox(
            self._frm_template_controls,
            values=self._SWITCH_MODE_OPTIONS,
            state="readonly",
        )
        self._cmb_switch_mode.set("途中差込（戻ってくる）")
        self._cmb_switch_mode.grid(row=1, column=1, sticky=tk.EW, pady=(0, 3))

        ttk.Label(self._frm_template_controls, text="切替先台本").grid(
            row=2, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_target_script = ttk.Combobox(self._frm_template_controls)
        self._cmb_target_script.grid(row=2, column=1, sticky=tk.EW, pady=(0, 3))

        ttk.Label(self._frm_template_controls, text="補足").grid(
            row=3, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 4)
        )
        self._ent_branch_memo = ttk.Entry(self._frm_template_controls)
        self._ent_branch_memo.grid(row=3, column=1, sticky=tk.EW, pady=(0, 4))

        frm_tpl_btns: ttk.Frame = ttk.Frame(self._frm_template_controls)
        frm_tpl_btns.grid(row=4, column=0, columnspan=2, sticky=tk.EW)
        frm_tpl_btns.columnconfigure(0, weight=2)
        frm_tpl_btns.columnconfigure(1, weight=1)
        frm_tpl_btns.columnconfigure(2, weight=1)

        self._btn_branch_save = ttk.Button(frm_tpl_btns, text="条件を追加/更新")
        self._btn_branch_save.grid(row=0, column=0, sticky=tk.EW, padx=(0, 3))
        self._btn_branch_new = ttk.Button(frm_tpl_btns, text="新規条件")
        self._btn_branch_new.grid(row=0, column=1, sticky=tk.EW, padx=3)
        self._btn_branch_delete = ttk.Button(frm_tpl_btns, text="条件を削除")
        self._btn_branch_delete.grid(row=0, column=2, sticky=tk.EW, padx=(3, 0))

        # 実行モード用分岐適用・アドホック切替パネル
        self._frm_session_controls = ttk.Frame(self)
        self._frm_session_controls.grid(row=2, column=0, sticky=tk.EW)
        self._frm_session_controls.columnconfigure(1, weight=1)

        self._btn_branch_apply = ttk.Button(
            self._frm_session_controls,
            text="選択した条件で切替 / 差込を実行",
        )
        self._btn_branch_apply.grid(row=0, column=0, columnspan=2, sticky=tk.EW, pady=(0, 3))

        self._lbl_applied_info = ttk.Label(
            self._frm_session_controls,
            text="",
            wraplength=300,
            justify=tk.LEFT,
        )
        self._lbl_applied_info.grid(row=1, column=0, columnspan=2, sticky=tk.EW, pady=(0, 4))

        ttk.Separator(self._frm_session_controls, orient=tk.HORIZONTAL).grid(
            row=2, column=0, columnspan=2, sticky=tk.EW, pady=(2, 4)
        )
        ttk.Label(
            self._frm_session_controls,
            text="任意台本の割り込み・切替（想定外対応）",
        ).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(0, 3))

        ttk.Label(self._frm_session_controls, text="対象台本").grid(
            row=4, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_adhoc_target = ttk.Combobox(self._frm_session_controls)
        self._cmb_adhoc_target.grid(row=4, column=1, sticky=tk.EW, pady=(0, 3))

        ttk.Label(self._frm_session_controls, text="条件メモ").grid(
            row=5, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 4)
        )
        self._ent_adhoc_label = ttk.Entry(self._frm_session_controls)
        self._ent_adhoc_label.grid(row=5, column=1, sticky=tk.EW, pady=(0, 4))

        frm_adhoc_btns: ttk.Frame = ttk.Frame(self._frm_session_controls)
        frm_adhoc_btns.grid(row=6, column=0, columnspan=2, sticky=tk.EW)
        frm_adhoc_btns.columnconfigure(0, weight=1)
        frm_adhoc_btns.columnconfigure(1, weight=1)

        self._btn_adhoc_insert = ttk.Button(frm_adhoc_btns, text="途中差込（戻ってくる）")
        self._btn_adhoc_insert.grid(row=0, column=0, sticky=tk.EW, padx=(0, 3))
        self._btn_adhoc_replace = ttk.Button(frm_adhoc_btns, text="後続切替（ジャンプ）")
        self._btn_adhoc_replace.grid(row=0, column=1, sticky=tk.EW, padx=(3, 0))

    def _bind_events(self) -> None:
        """
        Summary:
            一覧選択・ダブルクリック・候補フィルタ・各操作ボタンイベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._trv_branches.bind("<<TreeviewSelect>>", self._on_tree_select)
        self._trv_branches.bind("<Double-1>", self._on_tree_double_click)

        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_target_script,
            self._get_script_labels,
        )
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_adhoc_target,
            self._get_script_labels,
        )

        self._btn_branch_save.configure(command=self._on_branch_save_click)
        self._btn_branch_new.configure(command=self._on_branch_new_click)
        self._btn_branch_delete.configure(command=self._on_branch_delete_click)

        self._btn_branch_apply.configure(command=self._on_branch_apply_click)
        self._btn_adhoc_insert.configure(command=self._on_adhoc_insert_click)
        self._btn_adhoc_replace.configure(command=self._on_adhoc_replace_click)
    #endregion

    #region Public Methods
    def set_workspace_mode(self, mode: str) -> None:
        """
        Summary:
            ペインを台本編集モードまたは実行モードへ切り替えます。
        Args:
            mode: str - 'template' または 'session'。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_workspace_mode("session")
            # -> None
        """
        self._workspace_mode = mode
        if mode == fws_const_dialogue_script.WORKSPACE_MODE_SESSION:
            self._frm_template_controls.grid_remove()
            self._frm_session_controls.grid()
            self._lbl_header.configure(text="分岐・スクリプト切替（実行）")
        else:
            self._frm_session_controls.grid_remove()
            self._frm_template_controls.grid()
            self._lbl_header.configure(text="分岐条件管理（台本編集）")

    #region Getter / Setter
    def set_script_choices(self, scripts: list[fws_types_dialogue_script.FwsScriptRecord]) -> None:
        """
        Summary:
            切替先台本コンボボックス候補を更新し、同名台本でも一意解決できるマップを構築します。
        Args:
            scripts: list[fws_types_dialogue_script.FwsScriptRecord] - 全有効台本一覧。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_script_choices(scripts)
            # -> None
        """
        title_counts: dict[str, int] = {}
        for script in scripts:
            title_counts[script["title"]] = title_counts.get(script["title"], 0) + 1

        prev_tpl_id: str = self.get_template_target_script_id()
        prev_adhoc_id: str = self.get_adhoc_target_script_id()

        labels: list[str] = []
        label_to_id: dict[str, str] = {}
        id_to_label: dict[str, str] = {}
        for script in scripts:
            title: str = script["title"]
            script_id: str = script["script_id"]
            if title_counts[title] > 1:
                candidate: str = f"{title} [{script_id[-4:]}]"
                if candidate in label_to_id:
                    candidate = f"{title} [{script_id}]"
            else:
                candidate = title
            labels.append(candidate)
            label_to_id[candidate] = script_id
            id_to_label[script_id] = candidate

        self._script_labels = labels
        self._script_label_to_id = label_to_id
        self._script_id_to_label = id_to_label
        self._cmb_target_script.configure(values=self._script_labels)
        self._cmb_adhoc_target.configure(values=self._script_labels)

        if prev_tpl_id in id_to_label:
            self._cmb_target_script.set(id_to_label[prev_tpl_id])
        if prev_adhoc_id in id_to_label:
            self._cmb_adhoc_target.set(id_to_label[prev_adhoc_id])

    def set_script_branches(
        self,
        branches: list[fws_types_dialogue_script.FwsScriptBranchRecord],
        selected_branch_id: str = "",
    ) -> None:
        """
        Summary:
            台本ステップの分岐条件一覧をテーブルへ描画します。
        Args:
            branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] - 分岐条件一覧。
            selected_branch_id: str - 再選択する分岐ID。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_script_branches(branches, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_branches)
            for index, branch in enumerate(branches):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                    branch["switch_mode"],
                    branch["switch_mode"],
                )
                self._trv_branches.insert(
                    "",
                    tk.END,
                    iid=branch["branch_id"],
                    values=(
                        branch["condition_label"],
                        mode_short,
                        branch["target_script_title"],
                        branch["memo"],
                    ),
                    tags=(row_tag,),
                )
            if selected_branch_id and self._trv_branches.exists(selected_branch_id):
                self._trv_branches.selection_set(selected_branch_id)
                self._trv_branches.see(selected_branch_id)
        finally:
            self._is_updating_tree = False

    def set_session_branches(
        self,
        branches: list[fws_types_dialogue_script.FwsSessionBranchRecord],
        selected_branch_id: str = "",
        applied_text: str = "",
    ) -> None:
        """
        Summary:
            実行ステップの分岐スナップショット一覧と適用済み情報を描画します。
        Args:
            branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] - 分岐一覧。
            selected_branch_id: str - 再選択する実行分岐ID。
            applied_text: str - 適用済み分岐表示文字列。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_session_branches(branches, "", "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_branches)
            for index, branch in enumerate(branches):
                row_tag: str = "even" if index % 2 == 0 else "odd"
                mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                    branch["switch_mode"],
                    branch["switch_mode"],
                )
                self._trv_branches.insert(
                    "",
                    tk.END,
                    iid=branch["session_branch_id"],
                    values=(
                        branch["condition_label"],
                        mode_short,
                        branch["target_script_title"],
                        branch["memo"],
                    ),
                    tags=(row_tag,),
                )
            if selected_branch_id and self._trv_branches.exists(selected_branch_id):
                self._trv_branches.selection_set(selected_branch_id)
                self._trv_branches.see(selected_branch_id)
            elif branches:
                first_id: str = branches[0]["session_branch_id"]
                self._trv_branches.selection_set(first_id)
        finally:
            self._is_updating_tree = False
        self._lbl_applied_info.configure(text=applied_text)

    def set_branch_form_data(
        self,
        condition_label: str,
        switch_mode: str,
        target_script_id: str,
        memo: str,
    ) -> None:
        """
        Summary:
            台本編集用の分岐条件フォームへ値を設定します。
        Args:
            condition_label: str - 条件ラベル。
            switch_mode: str - 切替方式コード。
            target_script_id: str - 切替先台本ID。
            memo: str - 補足メモ。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_branch_form_data("NG", "insert", "SC2", "")
            # -> None
        """
        self._ent_condition_label.delete(0, tk.END)
        self._ent_condition_label.insert(0, condition_label)
        mode_label: str = fws_const_dialogue_script.SWITCH_MODE_LABELS.get(
            switch_mode,
            "途中差込（戻ってくる）",
        )
        self._cmb_switch_mode.set(mode_label)
        target_label: str = self._script_id_to_label.get(target_script_id, "")
        self._cmb_target_script.set(target_label)
        self._ent_branch_memo.delete(0, tk.END)
        self._ent_branch_memo.insert(0, memo)

    def get_branch_form_input(self) -> fws_types_dialogue_script.FwsScriptBranchFormInput:
        """
        Summary:
            台本編集用分岐条件フォームの入力値辞書を取得します。
        Args:
            なし
        Returns:
            fws_types_dialogue_script.FwsScriptBranchFormInput - 分岐入力辞書。
        Example:
            data = pane.get_branch_form_input()
            # -> {'condition_label': 'NG', 'switch_mode': 'insert', 'target_script_id': 'SC2', 'memo': ''}
        """
        switch_mode: str = fws_const_dialogue_script.SWITCH_MODE_LABEL_TO_CODE.get(
            self._cmb_switch_mode.get(),
            fws_const_dialogue_script.SWITCH_MODE_INSERT,
        )
        return {
            "condition_label": self._ent_condition_label.get(),
            "switch_mode": switch_mode,
            "target_script_id": self.get_template_target_script_id(),
            "memo": self._ent_branch_memo.get(),
        }

    def get_template_target_script_id(self) -> str:
        """
        Summary:
            台本編集フォームで選択中の切替先台本IDを解決して返却します。
        Args:
            なし
        Returns:
            str - 解決された script_id（未一致時は空文字）。
        Example:
            script_id = pane.get_template_target_script_id()
            # -> 'SC2'
        """
        return self._script_label_to_id.get(self._cmb_target_script.get().strip(), "")

    def get_adhoc_target_script_id(self) -> str:
        """
        Summary:
            実行モードのアドホック切替フォームで選択中の台本IDを解決して返却します。
        Args:
            なし
        Returns:
            str - 解決された script_id（未一致時は空文字）。
        Example:
            script_id = pane.get_adhoc_target_script_id()
            # -> 'SC2'
        """
        return self._script_label_to_id.get(self._cmb_adhoc_target.get().strip(), "")

    def get_adhoc_condition_label(self) -> str:
        """
        Summary:
            実行モードのアドホック条件メモ欄の文字列を取得します。
        Args:
            なし
        Returns:
            str - 入力メモ文字列。
        Example:
            memo = pane.get_adhoc_condition_label()
            # -> '想定外の質問'
        """
        return self._ent_adhoc_label.get()

    def clear_adhoc_condition_label(self) -> None:
        """
        Summary:
            アドホック条件メモ欄をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_adhoc_condition_label()
            # -> None
        """
        self._ent_adhoc_label.delete(0, tk.END)

    def get_selected_branch_id(self) -> str:
        """
        Summary:
            分岐条件一覧で現在選択中のIDを返却します（未選択時は空文字）。
        Args:
            なし
        Returns:
            str - 選択中の分岐ID。
        Example:
            branch_id = pane.get_selected_branch_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._trv_branches.selection()
        return selection[0] if selection else ""
    #endregion

    def clear_branch_form(self) -> None:
        """
        Summary:
            台本編集用分岐条件フォームを初期状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_branch_form()
            # -> None
        """
        self.set_branch_form_data("", fws_const_dialogue_script.SWITCH_MODE_INSERT, "", "")

    def clear_branches(self) -> None:
        """
        Summary:
            分岐一覧・適用済み表示・分岐フォームをまとめてクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_branches()
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_branches)
        finally:
            self._is_updating_tree = False
        self._lbl_applied_info.configure(text="")
        self.clear_branch_form()

    def set_controls_enabled(self, enabled: bool) -> None:
        """
        Summary:
            ステップ選択有無に応じて分岐操作ボタンの活性状態を切り替えます。
        Args:
            enabled: bool - 活性化する場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_controls_enabled(True)
            # -> None
        """
        state: str = tk.NORMAL if enabled else tk.DISABLED
        self._btn_branch_save.configure(state=state)
        self._btn_branch_new.configure(state=state)
        self._btn_branch_delete.configure(state=state)
        self._btn_branch_apply.configure(state=state)
        self._btn_adhoc_insert.configure(state=state)
        self._btn_adhoc_replace.configure(state=state)
    #endregion

    #region Private Methods
    def _get_script_labels(self) -> list[str]:
        """
        Summary:
            台本コンボボックス部分一致絞り込み用の表示ラベル一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - ラベル一覧。
        """
        return self._script_labels

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            分岐一覧行選択時にIDを通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_branch_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_BRANCH_SELECT, selected_id)

    def _on_tree_double_click(self, _event: tk.Event) -> None:
        """
        Summary:
            分岐一覧ダブルクリック時に選択IDを通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_branch_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_BRANCH_DOUBLE_CLICK,
                selected_id,
            )

    def _on_branch_save_click(self) -> None:
        """
        Summary:
            条件追加/更新ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_BRANCH_SAVE_CLICK)

    def _on_branch_new_click(self) -> None:
        """
        Summary:
            新規条件ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_BRANCH_NEW_CLICK)

    def _on_branch_delete_click(self) -> None:
        """
        Summary:
            条件削除ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_BRANCH_DELETE_CLICK)

    def _on_branch_apply_click(self) -> None:
        """
        Summary:
            選択分岐適用ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_BRANCH_APPLY_CLICK)

    def _on_adhoc_insert_click(self) -> None:
        """
        Summary:
            アドホック途中差込ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_ADHOC_INSERT_CLICK)

    def _on_adhoc_replace_click(self) -> None:
        """
        Summary:
            アドホック後続切替ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_ADHOC_REPLACE_CLICK)
    #endregion
#endregion
