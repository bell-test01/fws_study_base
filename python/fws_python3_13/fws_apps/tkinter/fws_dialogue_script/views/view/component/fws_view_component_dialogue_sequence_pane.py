"""
Summary:
    ダイアログスクリプトツールの中央ペイン（ヘッダ・流動的ツールバー・シーケンス一覧）コンポーネントモジュール。
Description:
    台本編集モードと実行セッションモードの自動切替に対応したヘッダ領域、
    → / ← / メモの任意位置挿入・上下移動・削除・完了前進・スキップのツールバー、
    およびドラッグ並び替え・ライト/ダーク両対応の色分けタグを備えた 6 列シーケンステーブルを提供します。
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
class FwsViewComponentDialogueSequencePane(ttk.Frame):
    """
    Summary:
        台本ヘッダ／セッションヘッダ・流動的ステップ操作バー・6列シーケンス一覧をまとめた中央ペインクラス。
    Description:
        refresh_theme() を備え、fws_gui_util_style.apply_widget_theme() による
        ライト／ダークモード切替へ自動連動して方向別・状態別タグ色を更新します。
    Example:
        pane = FwsViewComponentDialogueSequencePane(parent_pane)
        # -> <FwsViewComponentDialogueSequencePane object>
    """

    EVENT_BTN_TEMPLATE_SAVE_CLICK: str = "btn_template_save_click"
    """str - 台本ヘッダ保存ボタン押下イベント名"""

    EVENT_BTN_TEMPLATE_START_SESSION_CLICK: str = "btn_template_start_session_click"
    """str - 台本ヘッダの実行開始ボタン押下イベント名"""

    EVENT_BTN_SESSION_SAVE_CLICK: str = "btn_session_save_click"
    """str - セッションヘッダ保存ボタン押下イベント名"""

    EVENT_BTN_SESSION_COPY_TRANSCRIPT_CLICK: str = "btn_session_copy_transcript_click"
    """str - テキストコピーボタン押下イベント名"""

    EVENT_BTN_STEP_ADD_OUT_CLICK: str = "btn_step_add_out_click"
    """str - → 実行/発話ステップ追加ボタン押下イベント名"""

    EVENT_BTN_STEP_ADD_IN_CLICK: str = "btn_step_add_in_click"
    """str - ← 返答/結果ステップ追加ボタン押下イベント名"""

    EVENT_BTN_STEP_ADD_NOTE_CLICK: str = "btn_step_add_note_click"
    """str - ◆ メモステップ追加ボタン押下イベント名"""

    EVENT_BTN_STEP_MOVE_UP_CLICK: str = "btn_step_move_up_click"
    """str - ステップ上移動ボタン押下イベント名"""

    EVENT_BTN_STEP_MOVE_DOWN_CLICK: str = "btn_step_move_down_click"
    """str - ステップ下移動ボタン押下イベント名"""

    EVENT_BTN_STEP_DELETE_CLICK: str = "btn_step_delete_click"
    """str - ステップ削除ボタン押下イベント名"""

    EVENT_BTN_STEP_COMPLETE_NEXT_CLICK: str = "btn_step_complete_next_click"
    """str - 完了して次へボタン押下イベント名"""

    EVENT_BTN_STEP_SKIP_NEXT_CLICK: str = "btn_step_skip_next_click"
    """str - スキップボタン押下イベント名"""

    EVENT_TRV_STEPS_SELECT: str = "trv_steps_select"
    """str - シーケンス一覧行選択イベント名"""

    EVENT_SCOPE_SEQUENCE_STEPS: str = "sequence_steps"
    """str - FwsTreeviewEditable ドラッグ並べ替えイベント識別スコープ名"""

    _COLUMNS: tuple[str, ...] = (
        "seq_no",
        "status",
        "outgoing",
        "arrow",
        "incoming",
        "meta_info",
    )
    """tuple[str, ...] - シーケンス一覧テーブルの列ID定義"""

    _USAGE_OPTIONS: tuple[str, ...] = ("共通", "会話", "手順")
    """tuple[str, ...] - 台本用途区分選択肢"""

    _SESSION_STATUS_OPTIONS: tuple[str, ...] = ("進行中", "完了", "中断")
    """tuple[str, ...] - セッション状態選択肢"""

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
            中央シーケンスペインを生成し、ウィジェット構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - 内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            pane = FwsViewComponentDialogueSequencePane(parent_pane)
            # -> <FwsViewComponentDialogueSequencePane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._workspace_mode: str = fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE
        """str - 現在のワークスペースモード（template / session）"""
        self._is_updating_tree: bool = False
        """bool - 一覧再構築・選択解除中の再入防止フラグ"""
        self._category_candidates: list[str] = []
        """list[str] - カテゴリコンボボックス候補一覧"""
        self._insert_above_var: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 上に挿入フラグ（False=直下 / True=直上）"""

        self._lbl_mode: ttk.Label
        """ttk.Label - モード表示ラベル"""
        self._frm_template_header: ttk.Frame
        """ttk.Frame - 台本編集モード用ヘッダフレーム"""
        self._ent_template_title: ttk.Entry
        """ttk.Entry - 台本名入力欄"""
        self._cmb_template_category: ttk.Combobox
        """ttk.Combobox - 台本カテゴリ入力欄"""
        self._cmb_template_usage: ttk.Combobox
        """ttk.Combobox - 台本用途区分選択欄"""
        self._ent_template_desc: ttk.Entry
        """ttk.Entry - 台本説明入力欄"""
        self._btn_template_save: ttk.Button
        """ttk.Button - 台本保存ボタン"""
        self._btn_template_start: ttk.Button
        """ttk.Button - 実行開始ボタン"""

        self._frm_session_header: ttk.Frame
        """ttk.Frame - 実行モード用ヘッダフレーム"""
        self._ent_session_title: ttk.Entry
        """ttk.Entry - セッション名入力欄"""
        self._cmb_session_category: ttk.Combobox
        """ttk.Combobox - セッションカテゴリ入力欄"""
        self._cmb_session_status: ttk.Combobox
        """ttk.Combobox - セッション状態選択欄"""
        self._lbl_session_progress: ttk.Label
        """ttk.Label - 進捗表示ラベル"""
        self._btn_session_save: ttk.Button
        """ttk.Button - セッション保存ボタン"""
        self._btn_session_copy: ttk.Button
        """ttk.Button - テキストコピーボタン"""

        self._btn_add_out: ttk.Button
        """ttk.Button - → ステップ追加ボタン"""
        self._btn_add_in: ttk.Button
        """ttk.Button - ← ステップ追加ボタン"""
        self._btn_add_note: ttk.Button
        """ttk.Button - ◆ メモ追加ボタン"""
        self._chk_insert_above: ttk.Checkbutton
        """ttk.Checkbutton - 上に挿入チェックボックス"""
        self._btn_move_up: ttk.Button
        """ttk.Button - 上移動ボタン"""
        self._btn_move_down: ttk.Button
        """ttk.Button - 下移動ボタン"""
        self._btn_delete_step: ttk.Button
        """ttk.Button - 行削除ボタン"""
        self._btn_complete_next: ttk.Button
        """ttk.Button - 完了して次へボタン"""
        self._btn_skip_next: ttk.Button
        """ttk.Button - スキップボタン"""

        self._trv_steps: fws_gui_wgt_treeview_editable.FwsTreeviewEditable
        """fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 6列シーケンス一覧テーブル"""

        self._create_widgets()
        self._bind_events()
        self.set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE)
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            モード表示・台本/セッション各ヘッダ・ツールバー・6列シーケンス一覧を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self._lbl_mode = ttk.Label(self, text="【台本編集：新規】")
        self._lbl_mode.grid(row=0, column=0, sticky=tk.W, pady=(0, 4))

        # 台本編集モード用ヘッダ
        self._frm_template_header = ttk.Frame(self)
        self._frm_template_header.grid(row=1, column=0, sticky=tk.EW, pady=(0, 6))
        self._frm_template_header.columnconfigure(1, weight=2)
        self._frm_template_header.columnconfigure(3, weight=1)

        ttk.Label(self._frm_template_header, text="台本名").grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._ent_template_title = ttk.Entry(self._frm_template_header)
        self._ent_template_title.grid(
            row=0, column=1, sticky=tk.EW, padx=(0, 8), pady=(0, 3)
        )

        ttk.Label(self._frm_template_header, text="分類").grid(
            row=0, column=2, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_template_category = ttk.Combobox(self._frm_template_header)
        self._cmb_template_category.grid(
            row=0, column=3, sticky=tk.EW, padx=(0, 8), pady=(0, 3)
        )

        ttk.Label(self._frm_template_header, text="用途").grid(
            row=0, column=4, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_template_usage = ttk.Combobox(
            self._frm_template_header,
            values=self._USAGE_OPTIONS,
            state="readonly",
            width=7,
        )
        self._cmb_template_usage.set("共通")
        self._cmb_template_usage.grid(row=0, column=5, sticky=tk.W, pady=(0, 3))

        ttk.Label(self._frm_template_header, text="説明").grid(
            row=1, column=0, sticky=tk.W, padx=(0, 4)
        )
        self._ent_template_desc = ttk.Entry(self._frm_template_header)
        self._ent_template_desc.grid(row=1, column=1, columnspan=3, sticky=tk.EW, padx=(0, 8))

        frm_tpl_btns: ttk.Frame = ttk.Frame(self._frm_template_header)
        frm_tpl_btns.grid(row=1, column=4, columnspan=2, sticky=tk.E)
        self._btn_template_save = ttk.Button(frm_tpl_btns, text="台本保存 (Ctrl+S)")
        self._btn_template_save.grid(row=0, column=0, padx=(0, 4))
        self._btn_template_start = ttk.Button(frm_tpl_btns, text="▶ 実行開始")
        self._btn_template_start.grid(row=0, column=1)

        # 実行セッションモード用ヘッダ
        self._frm_session_header = ttk.Frame(self)
        self._frm_session_header.grid(row=1, column=0, sticky=tk.EW, pady=(0, 6))
        self._frm_session_header.columnconfigure(1, weight=2)
        self._frm_session_header.columnconfigure(3, weight=1)

        ttk.Label(self._frm_session_header, text="記録名").grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._ent_session_title = ttk.Entry(self._frm_session_header)
        self._ent_session_title.grid(
            row=0, column=1, sticky=tk.EW, padx=(0, 8), pady=(0, 3)
        )

        ttk.Label(self._frm_session_header, text="分類").grid(
            row=0, column=2, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_session_category = ttk.Combobox(self._frm_session_header)
        self._cmb_session_category.grid(
            row=0, column=3, sticky=tk.EW, padx=(0, 8), pady=(0, 3)
        )

        ttk.Label(self._frm_session_header, text="状態").grid(
            row=0, column=4, sticky=tk.W, padx=(0, 4), pady=(0, 3)
        )
        self._cmb_session_status = ttk.Combobox(
            self._frm_session_header,
            values=self._SESSION_STATUS_OPTIONS,
            state="readonly",
            width=8,
        )
        self._cmb_session_status.set("進行中")
        self._cmb_session_status.grid(row=0, column=5, sticky=tk.W, pady=(0, 3))

        self._lbl_session_progress = ttk.Label(self._frm_session_header, text="完了 0/0")
        self._lbl_session_progress.grid(row=1, column=0, columnspan=4, sticky=tk.W)

        frm_ses_btns: ttk.Frame = ttk.Frame(self._frm_session_header)
        frm_ses_btns.grid(row=1, column=4, columnspan=2, sticky=tk.E)
        self._btn_session_save = ttk.Button(frm_ses_btns, text="セッション保存")
        self._btn_session_save.grid(row=0, column=0, padx=(0, 4))
        self._btn_session_copy = ttk.Button(frm_ses_btns, text="テキストコピー")
        self._btn_session_copy.grid(row=0, column=1)

        # 流動的ステップ操作ツールバー
        frm_toolbar: ttk.Frame = ttk.Frame(self)
        frm_toolbar.grid(row=2, column=0, sticky=tk.EW, pady=(0, 4))

        self._btn_add_out = ttk.Button(frm_toolbar, text="+ → 実行/発話")
        self._btn_add_out.grid(row=0, column=0, padx=(0, 3))

        self._btn_add_in = ttk.Button(frm_toolbar, text="+ ← 返答/結果")
        self._btn_add_in.grid(row=0, column=1, padx=(0, 3))

        self._btn_add_note = ttk.Button(frm_toolbar, text="+ ◆ メモ")
        self._btn_add_note.grid(row=0, column=2, padx=(0, 6))

        self._chk_insert_above = ttk.Checkbutton(
            frm_toolbar,
            text="上に挿入",
            variable=self._insert_above_var,
        )
        self._chk_insert_above.grid(row=0, column=3, padx=(0, 8))

        self._btn_move_up = ttk.Button(frm_toolbar, text="↑", width=3)
        self._btn_move_up.grid(row=0, column=4, padx=(0, 2))

        self._btn_move_down = ttk.Button(frm_toolbar, text="↓", width=3)
        self._btn_move_down.grid(row=0, column=5, padx=(0, 4))

        self._btn_delete_step = ttk.Button(frm_toolbar, text="行削除", width=6)
        self._btn_delete_step.grid(row=0, column=6, padx=(0, 8))

        self._btn_complete_next = ttk.Button(frm_toolbar, text="✓ 完了して次へ")
        self._btn_complete_next.grid(row=0, column=7, padx=(0, 3))

        self._btn_skip_next = ttk.Button(frm_toolbar, text="スキップ", width=8)
        self._btn_skip_next.grid(row=0, column=8)

        # 6列シーケンス一覧テーブル
        self.rowconfigure(3, weight=1)
        self._trv_steps = fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            self,
            editable_columns=(),
            enable_sort=False,
            enable_row_drag=True,
            event_scope=self.EVENT_SCOPE_SEQUENCE_STEPS,
            columns=self._COLUMNS,
            show="headings",
            selectmode="browse",
        )
        self._trv_steps.heading("seq_no", text="#", anchor=tk.CENTER)
        self._trv_steps.heading("status", text="状態/分岐", anchor=tk.CENTER)
        self._trv_steps.heading("outgoing", text="→ 実行・発話（自分）", anchor=tk.W)
        self._trv_steps.heading("arrow", text="方向", anchor=tk.CENTER)
        self._trv_steps.heading("incoming", text="← 返答・結果（相手／システム）", anchor=tk.W)
        self._trv_steps.heading("meta_info", text="分岐 / 記録", anchor=tk.W)

        self._trv_steps.column("seq_no", width=36, minwidth=30, stretch=False, anchor=tk.CENTER)
        self._trv_steps.column("status", width=56, minwidth=46, stretch=False, anchor=tk.CENTER)
        self._trv_steps.column("outgoing", width=220, minwidth=120, stretch=True, anchor=tk.W)
        self._trv_steps.column("arrow", width=42, minwidth=34, stretch=False, anchor=tk.CENTER)
        self._trv_steps.column("incoming", width=220, minwidth=120, stretch=True, anchor=tk.W)
        self._trv_steps.column("meta_info", width=150, minwidth=95, stretch=False, anchor=tk.W)
        self._trv_steps.grid(row=3, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            ヘッダボタン・カテゴリフィルタ・ツールバー・一覧行選択イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_template_category,
            self._get_category_candidates,
        )
        fws_gui_util_widget.bind_combobox_filter(
            self._cmb_session_category,
            self._get_category_candidates,
        )

        self._btn_template_save.configure(command=self._on_template_save_click)
        self._btn_template_start.configure(command=self._on_template_start_click)
        self._btn_session_save.configure(command=self._on_session_save_click)
        self._btn_session_copy.configure(command=self._on_session_copy_click)

        self._btn_add_out.configure(command=self._on_add_out_click)
        self._btn_add_in.configure(command=self._on_add_in_click)
        self._btn_add_note.configure(command=self._on_add_note_click)
        self._btn_move_up.configure(command=self._on_move_up_click)
        self._btn_move_down.configure(command=self._on_move_down_click)
        self._btn_delete_step.configure(command=self._on_delete_step_click)
        self._btn_complete_next.configure(command=self._on_complete_next_click)
        self._btn_skip_next.configure(command=self._on_skip_next_click)

        self._trv_steps.bind("<<TreeviewSelect>>", self._on_tree_select)
    #endregion

    #region Public Methods
    def set_workspace_mode(self, mode: str) -> None:
        """
        Summary:
            中央ペインを台本編集モードまたは実行セッションモードへ切り替えます。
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
            self._frm_template_header.grid_remove()
            self._frm_session_header.grid()
            self._btn_complete_next.grid()
            self._btn_skip_next.grid()
            self._lbl_mode.configure(text="【実行セッション】")
        else:
            self._frm_session_header.grid_remove()
            self._frm_template_header.grid()
            self._btn_complete_next.grid_remove()
            self._btn_skip_next.grid_remove()
            self._lbl_mode.configure(text="【台本編集：新規】")

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のライト／ダークモードに応じてシーケンス一覧の方向・状態タグ色を更新します。
        Description:
            apply_widget_theme() 走査完了後に自動呼び出しされます。
            status_done / status_skipped は foreground のみ指定して方向別背景色を維持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.refresh_theme()
            # -> None
        """
        if fws_gui_util_style.is_dark_mode():
            self._trv_steps.tag_configure("dir_out", background="#1f3142", foreground="#e6edf3")
            self._trv_steps.tag_configure("dir_in", background="#1f3528", foreground="#e6edf3")
            self._trv_steps.tag_configure("dir_note", background="#363222", foreground="#e6edf3")
            self._trv_steps.tag_configure("status_done", foreground="#8b949e")
            self._trv_steps.tag_configure("status_skipped", foreground="#6e7681")
            self._trv_steps.tag_configure(
                "status_active",
                background="#4d3d14",
                foreground="#ffe082",
            )
        else:
            self._trv_steps.tag_configure("dir_out", background="#f0f6fc", foreground="#1f2328")
            self._trv_steps.tag_configure("dir_in", background="#f0f9f2", foreground="#1f2328")
            self._trv_steps.tag_configure("dir_note", background="#fffbe6", foreground="#3d3510")
            self._trv_steps.tag_configure("status_done", foreground="#6e7781")
            self._trv_steps.tag_configure("status_skipped", foreground="#8c959f")
            self._trv_steps.tag_configure(
                "status_active",
                background="#fff0b3",
                foreground="#1f2328",
            )

    #region Getter / Setter
    def set_category_candidates(self, categories: list[str]) -> None:
        """
        Summary:
            台本／セッション両ヘッダのカテゴリ候補一覧を更新します。
        Args:
            categories: list[str] - カテゴリ候補一覧。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_category_candidates(["障害対応", "保守作業"])
            # -> None
        """
        self._category_candidates = list(categories)
        self._cmb_template_category.configure(values=self._category_candidates)
        self._cmb_session_category.configure(values=self._category_candidates)

    def set_template_header(
        self,
        title: str,
        category: str,
        usage_type: str,
        description: str,
        is_edit_mode: bool,
    ) -> None:
        """
        Summary:
            台本編集ヘッダの各入力欄とモード表示を設定します。
        Args:
            title: str - 台本名。
            category: str - カテゴリ。
            usage_type: str - 用途区分コード。
            description: str - 説明。
            is_edit_mode: bool - 既存台本編集時は True、新規台本時は False。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_template_header("一次切り分け", "障害対応", "both", "", True)
            # -> None
        """
        self._lbl_mode.configure(
            text="【台本編集】" if is_edit_mode else "【台本編集：新規】"
        )
        self._ent_template_title.delete(0, tk.END)
        self._ent_template_title.insert(0, title)
        self._cmb_template_category.set(category)
        usage_label: str = fws_const_dialogue_script.USAGE_TYPE_LABELS.get(usage_type, "共通")
        self._cmb_template_usage.set(usage_label)
        self._ent_template_desc.delete(0, tk.END)
        self._ent_template_desc.insert(0, description)
        self._btn_template_start.configure(state=tk.NORMAL if is_edit_mode else tk.DISABLED)

    def get_template_header_input(self) -> fws_types_dialogue_script.FwsScriptFormInput:
        """
        Summary:
            台本ヘッダ入力欄の現在値を取得します。
        Args:
            なし
        Returns:
            fws_types_dialogue_script.FwsScriptFormInput - 入力値辞書。
        Example:
            data = pane.get_template_header_input()
            # -> {'title': '受付', 'category': '障害対応', 'usage_type': 'both', 'description': ''}
        """
        usage_label: str = self._cmb_template_usage.get()
        usage_code: str = fws_const_dialogue_script.USAGE_TYPE_LABEL_TO_CODE.get(
            usage_label,
            fws_const_dialogue_script.USAGE_BOTH,
        )
        return {
            "title": self._ent_template_title.get(),
            "category": self._cmb_template_category.get(),
            "usage_type": usage_code,
            "description": self._ent_template_desc.get(),
        }

    def set_session_header(
        self,
        title: str,
        category: str,
        status: str,
        done_count: int,
        step_count: int,
        root_script_title: str = "",
    ) -> None:
        """
        Summary:
            実行セッションヘッダの各入力欄と進捗表示を設定します。
        Args:
            title: str - セッション名。
            category: str - カテゴリ。
            status: str - 状態コード。
            done_count: int - 完了/スキップ済み件数。
            step_count: int - 総ステップ件数。
            root_script_title: str - 開始元台本名。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_session_header("障害 #1", "障害対応", "in_progress", 1, 4, "受付")
            # -> None
        """
        mode_suffix: str = f"（開始元: {root_script_title}）" if root_script_title else "（白紙開始）"
        self._lbl_mode.configure(text=f"【実行セッション】{mode_suffix}")
        self._ent_session_title.delete(0, tk.END)
        self._ent_session_title.insert(0, title)
        self._cmb_session_category.set(category)
        status_label: str = fws_const_dialogue_script.SESSION_STATUS_LABELS.get(status, "進行中")
        self._cmb_session_status.set(status_label)
        self._lbl_session_progress.configure(text=f"完了 {done_count}/{step_count}")

    def get_session_header_input(
        self,
        existing_memo: str = "",
    ) -> fws_types_dialogue_script.FwsSessionFormInput:
        """
        Summary:
            実行セッションヘッダ入力欄の現在値を取得します。
        Args:
            existing_memo: str - 既存セッションメモ（ヘッダ外保持用）。
        Returns:
            fws_types_dialogue_script.FwsSessionFormInput - 入力値辞書。
        Example:
            data = pane.get_session_header_input("")
            # -> {'title': '障害 #1', 'category': '障害対応', 'status': 'in_progress', 'memo': ''}
        """
        status_label: str = self._cmb_session_status.get()
        status_code: str = fws_const_dialogue_script.SESSION_STATUS_LABEL_TO_CODE.get(
            status_label,
            fws_const_dialogue_script.SESSION_STATUS_IN_PROGRESS,
        )
        return {
            "title": self._ent_session_title.get(),
            "category": self._cmb_session_category.get(),
            "status": status_code,
            "memo": existing_memo,
        }

    def set_script_steps(
        self,
        steps: list[fws_types_dialogue_script.FwsScriptStepRecord],
        selected_step_id: str = "",
    ) -> None:
        """
        Summary:
            台本ステップ一覧をシーケンス6列テーブルへ描画します。
        Args:
            steps: list[fws_types_dialogue_script.FwsScriptStepRecord] - 表示対象ステップ群。
            selected_step_id: str - 再選択するステップID。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_script_steps(steps, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_steps)
            for step in steps:
                display_body: str = _format_step_display_text(step["summary"], step["content"])
                direction: str = step["direction"]
                arrow: str = fws_const_dialogue_script.DIRECTION_ARROWS.get(direction, "→")
                outgoing: str = ""
                incoming: str = ""
                if direction == fws_const_dialogue_script.DIRECTION_IN:
                    incoming = display_body
                    dir_tag: str = "dir_in"
                elif direction == fws_const_dialogue_script.DIRECTION_NOTE:
                    outgoing = f"[メモ] {display_body}" if display_body else "[メモ]"
                    dir_tag = "dir_note"
                else:
                    outgoing = display_body
                    dir_tag = "dir_out"

                status_text: str = f"分岐{step['branch_count']}" if step["branch_count"] > 0 else "−"
                self._trv_steps.insert(
                    "",
                    tk.END,
                    iid=step["step_id"],
                    values=(
                        step["step_order"],
                        status_text,
                        outgoing,
                        arrow,
                        incoming,
                        step["branch_summary"],
                    ),
                    tags=(dir_tag,),
                )
            if selected_step_id and self._trv_steps.exists(selected_step_id):
                self._trv_steps.selection_set(selected_step_id)
                self._trv_steps.see(selected_step_id)
        finally:
            self._is_updating_tree = False

    def set_session_steps(
        self,
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord],
        selected_step_id: str = "",
    ) -> None:
        """
        Summary:
            実行ステップ一覧をシーケンス6列テーブルへ描画します。
        Args:
            steps: list[fws_types_dialogue_script.FwsSessionStepRecord] - 表示対象実行ステップ群。
            selected_step_id: str - 再選択する実行ステップID。
        Returns:
            None - 戻り値なし。
        Example:
            pane.set_session_steps(steps, "")
            # -> None
        """
        self._is_updating_tree = True
        try:
            fws_gui_util_widget.clear_treeview(self._trv_steps)
            for step in steps:
                display_body: str = _format_step_display_text(step["summary"], step["content"])
                indent_prefix: str = (
                    f"{'  ' * step['depth']}↳ " if step["depth"] > 0 else ""
                )
                direction: str = step["direction"]
                arrow: str = fws_const_dialogue_script.DIRECTION_ARROWS.get(direction, "→")
                outgoing: str = ""
                incoming: str = ""
                if direction == fws_const_dialogue_script.DIRECTION_IN:
                    if step["actual_response"].strip():
                        resp_line: str = " ".join(step["actual_response"].splitlines())
                        if display_body:
                            incoming = f"{indent_prefix}[実返答] {resp_line} / {display_body}"
                        else:
                            incoming = f"{indent_prefix}[実返答] {resp_line}"
                    else:
                        incoming = f"{indent_prefix}{display_body}"
                    dir_tag: str = "dir_in"
                elif direction == fws_const_dialogue_script.DIRECTION_NOTE:
                    note_text: str = display_body
                    if step["actual_response"].strip():
                        resp_line = " ".join(step["actual_response"].splitlines())
                        note_text = f"{note_text} ({resp_line})" if note_text else resp_line
                    outgoing = f"{indent_prefix}[メモ] {note_text}" if note_text else f"{indent_prefix}[メモ]"
                    dir_tag = "dir_note"
                else:
                    outgoing = f"{indent_prefix}{display_body}"
                    if step["actual_response"].strip():
                        resp_line = " ".join(step["actual_response"].splitlines())
                        incoming = f"[記録] {resp_line}"
                    dir_tag = "dir_out"

                symbol: str = fws_const_dialogue_script.STEP_STATUS_SYMBOLS.get(
                    step["step_status"],
                    "○",
                )
                meta_parts: list[str] = []
                if step["executed_time"]:
                    meta_parts.append(step["executed_time"])
                if step["applied_switch_mode"]:
                    mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                        step["applied_switch_mode"],
                        step["applied_switch_mode"],
                    )
                    meta_parts.append(f"[{mode_short}: {step['applied_target_script_title']}]")
                elif step["branch_count"] > 0:
                    meta_parts.append(f"分岐{step['branch_count']}件")
                meta_info: str = " ".join(meta_parts)

                tags: list[str] = [dir_tag]
                if step["step_status"] == fws_const_dialogue_script.STEP_STATUS_DONE:
                    tags.append("status_done")
                elif step["step_status"] == fws_const_dialogue_script.STEP_STATUS_SKIPPED:
                    tags.append("status_skipped")
                elif step["step_status"] == fws_const_dialogue_script.STEP_STATUS_ACTIVE:
                    tags.append("status_active")

                self._trv_steps.insert(
                    "",
                    tk.END,
                    iid=step["session_step_id"],
                    values=(
                        step["step_order"],
                        symbol,
                        outgoing,
                        arrow,
                        incoming,
                        meta_info,
                    ),
                    tags=tuple(tags),
                )
            if selected_step_id and self._trv_steps.exists(selected_step_id):
                self._trv_steps.selection_set(selected_step_id)
                self._trv_steps.see(selected_step_id)
        finally:
            self._is_updating_tree = False

    def get_selected_step_id(self) -> str:
        """
        Summary:
            シーケンス一覧で現在選択中のステップIDを返却します。
        Args:
            なし
        Returns:
            str - 選択中ステップID（未選択時は空文字）。
        Example:
            step_id = pane.get_selected_step_id()
            # -> ''
        """
        selection: tuple[str, ...] = self._trv_steps.selection()
        return selection[0] if selection else ""

    def get_ordered_step_ids(self) -> list[str]:
        """
        Summary:
            シーケンス一覧テーブルの現在の表示順ステップID一覧を取得します。
        Args:
            なし
        Returns:
            list[str] - 表示順のステップID一覧。
        Example:
            ordered = pane.get_ordered_step_ids()
            # -> ['ST1', 'ST2']
        """
        return list(self._trv_steps.get_children(""))

    def is_insert_above(self) -> bool:
        """
        Summary:
            「上に挿入」チェックボックスの状態を返却します。
        Args:
            なし
        Returns:
            bool - 直上挿入時は True、直下挿入時は False。
        Example:
            above = pane.is_insert_above()
            # -> False
        """
        return bool(self._insert_above_var.get())
    #endregion

    def clear_selection(self) -> None:
        """
        Summary:
            シーケンス一覧の選択状態を安全に解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.clear_selection()
            # -> None
        """
        self._is_updating_tree = True
        try:
            selection: tuple[str, ...] = self._trv_steps.selection()
            if selection:
                self._trv_steps.selection_remove(*selection)
            self._trv_steps.focus("")
        finally:
            self._is_updating_tree = False

    def focus_template_title(self) -> None:
        """
        Summary:
            台本名入力欄へフォーカスを移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.focus_template_title()
            # -> None
        """
        self._ent_template_title.focus_set()

    def focus_session_title(self) -> None:
        """
        Summary:
            セッション名入力欄へフォーカスを移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            pane.focus_session_title()
            # -> None
        """
        self._ent_session_title.focus_set()
    #endregion

    #region Private Methods
    def _get_category_candidates(self) -> list[str]:
        """
        Summary:
            カテゴリ候補絞り込み用リストを返却します。
        Args:
            なし
        Returns:
            list[str] - カテゴリ候補一覧。
        """
        return self._category_candidates

    def _on_template_save_click(self) -> None:
        """
        Summary:
            台本保存ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TEMPLATE_SAVE_CLICK)

    def _on_template_start_click(self) -> None:
        """
        Summary:
            台本ヘッダの実行開始ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TEMPLATE_START_SESSION_CLICK)

    def _on_session_save_click(self) -> None:
        """
        Summary:
            セッション保存ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_SAVE_CLICK)

    def _on_session_copy_click(self) -> None:
        """
        Summary:
            テキストコピーボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_SESSION_COPY_TRANSCRIPT_CLICK)

    def _on_add_out_click(self) -> None:
        """
        Summary:
            → 実行/発話ステップ追加ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_ADD_OUT_CLICK)

    def _on_add_in_click(self) -> None:
        """
        Summary:
            ← 返答/結果ステップ追加ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_ADD_IN_CLICK)

    def _on_add_note_click(self) -> None:
        """
        Summary:
            ◆ メモステップ追加ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_ADD_NOTE_CLICK)

    def _on_move_up_click(self) -> None:
        """
        Summary:
            上移動ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_MOVE_UP_CLICK)

    def _on_move_down_click(self) -> None:
        """
        Summary:
            下移動ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_MOVE_DOWN_CLICK)

    def _on_delete_step_click(self) -> None:
        """
        Summary:
            行削除ボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_DELETE_CLICK)

    def _on_complete_next_click(self) -> None:
        """
        Summary:
            完了して次へボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_COMPLETE_NEXT_CLICK)

    def _on_skip_next_click(self) -> None:
        """
        Summary:
            スキップボタン押下を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_STEP_SKIP_NEXT_CLICK)

    def _on_tree_select(self, _event: tk.Event) -> None:
        """
        Summary:
            シーケンス行選択時にステップIDを通知します。
        Args:
            _event: tk.Event - Tkinterイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_updating_tree:
            return
        selected_id: str = self.get_selected_step_id()
        if selected_id:
            fws_gui_wgt_window.emit_event(self, self.EVENT_TRV_STEPS_SELECT, selected_id)
    #endregion
#endregion


#region Private Functions
def _format_step_display_text(summary: str, content: str) -> str:
    """
    Summary:
        見出しと本文を一覧セル表示向けの1行文字列へ整形します。
    Args:
        summary: str - 見出し文字列。
        content: str - 本文文字列。
    Returns:
        str - 1行化表示文字列。
    """
    clean_summary: str = summary.strip()
    clean_content: str = " ".join(content.splitlines()).strip()
    if clean_summary and clean_content:
        return f"[{clean_summary}] {clean_content}"
    if clean_summary:
        return f"[{clean_summary}]"
    return clean_content
#endregion
