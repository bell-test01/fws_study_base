"""
Summary:
    縦横スクロールバー・列ソート・セル直接編集・行ドラッグ並べ替え対応 Treeview モジュール。
Description:
    ttk.Treeview を単一継承し、外枠コンテナへのスクロールバー配置、列ヘッダークリックでのソート、
    セルダブルクリックによるインライン編集、および行のドラッグ並べ替え機能を提供します。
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

from fws_lib.gui._internal import fws_gui_internal_geometry
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region classes
class FwsTreeviewEditable(ttk.Treeview):
    """
    Summary:
        スクロールバー・ソート・セル直接編集・行並べ替え機能を備えた Treeview クラス。
    Description:
        ttk.Treeview を継承し、外枠コンテナ（FwsManagedContainer）内に縦横スクロールバーを配置し、
        列ソート、インラインセル編集（値変更時のみ last_edited_info 更新・EVENT_TRV_EDITABLE_CELL_CHANGE 送出）、
        行ドラッグ並べ替え（EVENT_TRV_EDITABLE_ROW_CHANGE 送出）を提供します。
    Example:
        fws_treeview_editable_obj = FwsTreeviewEditable(parent_frame, columns=("name", "score"), show="headings")
        fws_treeview_editable_obj.heading("name", text="名前")
        fws_treeview_editable_obj.heading("name", "text")
        # -> '名前'
    """

    EVENT_TRV_EDITABLE_CELL_CHANGE: str = "trv_editable_cell_change"
    """str - セル編集確定時（値変化あり）に送出するイベント名"""

    EVENT_TRV_EDITABLE_ROW_CHANGE: str = "trv_editable_row_change"
    """str - 行ドラッグ並べ替え完了時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        master: tk.Misc,
        editable_columns: list[str] | tuple[str, ...] | None = None,
        enable_sort: bool = True,
        enable_row_drag: bool = True,
        event_scope: str = "",
        **tree_kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            外枠コンテナ、Treeview本体、縦横スクロールバーを構築し、
            編集・ソート・ドラッグ並べ替え用イベントおよびジオメトリ転送を設定します。
        Args:
            master: tk.Misc - 親ウィジェット。
            editable_columns: list[str] | tuple[str, ...] | None - 編集を許可する列ID群。Noneの場合は全列編集可。
            enable_sort: bool - 列ヘッダークリックによるソートを有効化する場合は True。
            enable_row_drag: bool - 行のマウスドラッグ並べ替えを有効化する場合は True。
            event_scope: str - 同一イベントを役割別に振り分けるスコープ名（デフォルト ""）。
            **tree_kwargs: Any - ttk.Treeview に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_editable_obj = FwsTreeviewEditable(
                parent_frame,
                editable_columns=("name",),
                columns=("name", "score"),
                show="headings",
            )
            # -> <FwsTreeviewEditable object>
        """
        self._fws_managed_container_obj: fws_gui_internal_geometry.FwsManagedContainer = (
            fws_gui_internal_geometry.FwsManagedContainer(master)
        )
        """fws_gui_internal_geometry.FwsManagedContainer - 外枠コンテナフレーム"""
        self._fws_managed_container_obj.columnconfigure(0, weight=1)
        self._fws_managed_container_obj.rowconfigure(0, weight=1)

        super().__init__(self._fws_managed_container_obj, **tree_kwargs)

        self._event_scope: str = event_scope
        """str - イベント送出時に付与するスコープ名"""

        self._is_destroying: bool = False
        """bool - 破棄処理中フラグ（再入・無限再帰防止用）"""
        self.editable_columns: set[str] | None = (
            set(editable_columns) if editable_columns is not None else None
        )
        """set[str] | None - 編集許可列IDセット（Noneの場合は全列編集可能）"""
        self.enable_sort: bool = enable_sort
        """bool - 列ソート有効化フラグ"""
        self.enable_row_drag: bool = enable_row_drag
        """bool - 行ドラッグ並べ替え有効化フラグ"""
        self._sort_reverse: dict[str, bool] = {}
        """dict[str, bool] - 列ごとの次回ソート順（降順フラグ）"""
        self._drag_item_id: str | None = None
        """str | None - ドラッグ中の行アイテムID"""
        self._drag_moved: bool = False
        """bool - ドラッグ中に行位置の移動が発生したか"""
        self._active_editor: ttk.Entry | None = None
        """ttk.Entry | None - 表示中のセル編集用オーバーレイEntry"""
        self.last_edited_info: dict[str, str] | None = None
        """dict[str, str] | None - 直近のセル編集内容（row_id, column, old_value, new_value）"""
        self.scb_vertical: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_horizontal: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 水平スクロールバー"""

        super().grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_vertical, self.scb_horizontal = fws_gui_util_widget.attach_scrollbars(
            self._fws_managed_container_obj,
            self,
        )

        self._bind_events()
        # 呼び出し元の pack/grid/place 操作を外枠コンテナへ転送し、単一Treeviewのように扱わせる
        fws_gui_internal_geometry.bind_container_geometry(self, self._fws_managed_container_obj)

    def _bind_events(self) -> None:
        """
        Summary:
            ダブルクリック編集および行ドラッグ並べ替えのイベントをバインドします。
        Description:
            Double-1 イベントおよび enable_row_drag 有効時のマウスドラッグ関連イベントを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.bind("<Double-1>", self._on_double_click, add="+")
        if self.enable_row_drag:
            self.bind("<ButtonPress-1>", self._on_drag_start, add="+")
            self.bind("<B1-Motion>", self._on_drag_motion, add="+")
            self.bind("<ButtonRelease-1>", self._on_drag_end, add="+")
    #endregion

    #region Public Methods
    def heading(self, column: str | int, option: str | None = None, **kw: Any) -> Any:
        """
        Summary:
            列ヘッダーの設定または取得を行い、ソート有効時はコマンドを自動登録します。
        Description:
            enable_sort が有効かつ設定更新時（option 未指定かつ kw 非空）で command 未指定の場合、
            functools.partial を用いて sort_by_column をヘッダークリックコマンドへ設定します。
        Args:
            column: str | int - 対象の列IDまたはインデックス。
            option: str | None - 取得するオプション名。
            **kw: Any - ヘッダーに設定するオプション。
        Returns:
            Any - ttk.Treeview.heading の戻り値。
        Example:
            fws_treeview_editable_obj.heading("name", text="名前")
            fws_treeview_editable_obj.heading("name", "text")
            # -> '名前'
        """
        # 参照取得(option指定)や明示的command指定は上書きせず、ヘッダー設定時のみ自動ソートを登録する
        if self.enable_sort and option is None and kw and "command" not in kw:
            col_key: str = str(column)
            kw["command"] = functools.partial(self.sort_by_column, col_key)
        return super().heading(column, option, **kw)

    def sort_by_column(self, column: str, reverse: bool | None = None) -> None:
        """
        Summary:
            指定された列の値で行を昇順または降順にソートします。
        Description:
            数値として解釈可能な値は数値順、それ以外は小文字化した文字列順でソートし、
            次回呼び出し時のためにソート順を反転記録します。
        Args:
            column: str - ソート対象の列ID（ツリー列の場合は "#0"）。
            reverse: bool | None - 降順にする場合は True、昇順は False。None の場合は前回から自動反転。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_editable_obj.sort_by_column("score", reverse=True)
            # -> None (指定列を降順でソートし、次回用にソート順を反転記録)
        """
        is_reverse: bool = self._sort_reverse.get(column, False) if reverse is None else reverse

        items: tuple[str, ...] = self.get_children("")
        if column == "#0":
            key_pairs: list[tuple[str, str]] = [
                (str(self.item(item_id, "text")), item_id) for item_id in items
            ]
        else:
            key_pairs = [
                (str(self.set(item_id, column)), item_id) for item_id in items
            ]

        key_pairs.sort(key=self._extract_sort_key, reverse=is_reverse)
        for index, (_, item_id) in enumerate(key_pairs):
            self.move(item_id, "", index)

        self._sort_reverse[column] = not is_reverse

    def destroy(self) -> None:
        """
        Summary:
            編集用オーバーレイ・Treeview本体・外枠コンテナを安全に破棄します。
        Description:
            再入防止フラグにより無限再帰を回避しつつ、編集中の Entry を閉じてから
            自身の Treeview と外枠コンテナフレームを順次破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_editable_obj.destroy()
            # -> None (編集用 Entry・Treeview本体・外枠コンテナを安全に破棄)
        """
        # 本体と外枠コンテナの相互destroy呼び出しによる無限再帰を防ぐ再入防止ガード
        if self._is_destroying:
            return
        self._is_destroying = True
        self._close_editor()
        super().destroy()
        # 外枠側から先に破棄進行中の場合は二重破棄しない
        if (
            not self._fws_managed_container_obj.is_destroying
            and self._fws_managed_container_obj.winfo_exists()
        ):
            self._fws_managed_container_obj.destroy()
    #endregion

    #region Private Methods
    @staticmethod
    def _extract_sort_key(pair: tuple[str, str]) -> tuple[int, float | str]:
        """
        Summary:
            ソート用の比較キー（数値優先・文字列フォールバック）を生成します。
        Description:
            先頭要素が浮動小数点数として解釈できる場合は (0, float値)、
            それ以外は (1, 小文字化文字列) のタプルを返却します。
        Args:
            pair: tuple[str, str] - (セル表示値, アイテムID) のタプル。
        Returns:
            tuple[int, float | str] - ソート比較用キー。
        """
        raw_val: str = pair[0]
        try:
            return (0, float(raw_val))
        except (ValueError, TypeError):
            return (1, str(raw_val).lower())

    def _on_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            セルのダブルクリック時に入力用 Entry をオーバーレイ表示して編集を開始します。
        Description:
            クリック位置のセルおよび編集可否を検証し、対象セルの境界上に ttk.Entry を配置して
            確定・キャンセルイベントをバインドします。
        Args:
            event: tk.Event - マウスダブルクリックイベント。
        Returns:
            None - 戻り値なし。
        """
        if self.identify_region(event.x, event.y) != "cell":
            return

        row_id: str = self.identify_row(event.y)
        col_id: str = self.identify_column(event.x)
        if not row_id or not col_id:
            return

        # identify_columnが返す "#1" 形式を columns の0始まり添字へ変換（"#0"ツリー列は -1 で除外）
        col_index: int = int(col_id.lstrip("#")) - 1
        columns: Any = self["columns"]
        if col_index < 0 or col_index >= len(columns):
            return
        col_name: str = str(columns[col_index])

        if self.editable_columns is not None and col_name not in self.editable_columns:
            return

        # 不可視やスクロール範囲外のセルでは bbox() が空文字を返すため編集開始を中断する
        bbox: tuple[int, int, int, int] | str = self.bbox(row_id, col_id)
        if not isinstance(bbox, tuple):
            return

        self._close_editor()

        pos_x, pos_y, width, height = bbox
        current_value: str = str(self.set(row_id, col_name))

        # 対象セルの矩形にぴったり重なるインラインEntryをplace配置し、Enter・FocusOutで確定する
        entry: ttk.Entry = ttk.Entry(self)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.place(x=pos_x, y=pos_y, width=width, height=height)
        entry.focus_set()
        self._active_editor = entry

        commit_handler: functools.partial[None] = functools.partial(
            self._commit_edit,
            row_id,
            col_name,
        )
        entry.bind("<Return>", commit_handler)
        entry.bind("<Escape>", self._handle_editor_cancel)
        entry.bind("<FocusOut>", commit_handler)

    def _handle_editor_cancel(self, _event: Any = None) -> None:
        """
        Summary:
            編集用 Entry からのキャンセルイベントを受け取り編集を破棄します。
        Description:
            Escape キー押下時に変更を反映せず _close_editor() を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._close_editor()

    def _commit_edit(self, row_id: str, col_name: str, _event: Any = None) -> None:
        """
        Summary:
            編集中の Entry の内容をセルに確定反映し、値が変化した場合のみイベントを通知します。
        Description:
            編集前後の値を比較した上でエディタを閉じ、値が変化している場合のみ
            対象セルを更新して last_edited_info へメタ情報を記録し、
            EVENT_TRV_EDITABLE_CELL_CHANGE を emit_event() で通知します。
        Args:
            row_id: str - 対象行のアイテムID。
            col_name: str - 対象列のID名。
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        # Return確定後のdestroy等でFocusOutが連続発火した際の二重確定を防ぐ再入防止ガード
        if self._active_editor is None:
            return
        old_value: str = str(self.set(row_id, col_name))
        new_value: str = self._active_editor.get()
        # セル更新やイベント通知時のフォーカス移動で再入しないよう先にエディタを閉じる
        self._close_editor()

        # 編集前後で値が変化していない場合はセル更新・イベント発火を抑止する
        if new_value == old_value:
            return

        self.set(row_id, col_name, new_value)
        self.last_edited_info = {
            "row_id": row_id,
            "column": col_name,
            "old_value": old_value,
            "new_value": new_value,
        }
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_EDITABLE_CELL_CHANGE,
            dict(self.last_edited_info),
            scope=self._event_scope,
        )

    def _close_editor(self) -> None:
        """
        Summary:
            オーバーレイ表示中の編集用 Entry を破棄します。
        Description:
            _active_editor が存在する場合は参照を解放した上で Entry ウィジェットを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._active_editor is not None:
            editor: ttk.Entry = self._active_editor
            # editor.destroy() 実行中に発火する <FocusOut> で _commit_edit が再入しないよう先に参照を外す
            self._active_editor = None
            editor.destroy()

    def _on_drag_start(self, event: tk.Event) -> None:
        """
        Summary:
            行ドラッグ開始時の対象アイテムIDを記録します。
        Description:
            クリック位置が cell または tree 領域である場合に行アイテムIDを保持します。
        Args:
            event: tk.Event - マウスボタン押下イベント。
        Returns:
            None - 戻り値なし。
        """
        if self.identify_region(event.x, event.y) not in ("cell", "tree"):
            self._drag_item_id = None
            return
        row_id: str = self.identify_row(event.y)
        self._drag_item_id = row_id if row_id else None
        self._drag_moved = False

    def _on_drag_motion(self, event: tk.Event) -> None:
        """
        Summary:
            ドラッグ中のマウス位置に合わせて行の表示順序を移動します。
        Description:
            カーソル下の別行インデックスへドラッグ対象行を移動し、移動済みフラグを立てます。
        Args:
            event: tk.Event - マウスドラッグイベント。
        Returns:
            None - 戻り値なし。
        """
        if not self._drag_item_id:
            return
        target_row: str = self.identify_row(event.y)
        if target_row and target_row != self._drag_item_id:
            target_index: int = self.index(target_row)
            self.move(self._drag_item_id, "", target_index)
            self._drag_moved = True

    def _on_drag_end(self, _event: tk.Event) -> None:
        """
        Summary:
            行ドラッグ完了時に状態をリセットし、移動が発生していればイベントを通知します。
        Description:
            移動発生時は EVENT_TRV_EDITABLE_ROW_CHANGE を emit_event() で通知し、
            ドラッグ状態変数を初期化します。
        Args:
            _event: tk.Event - マウスボタン解放イベント。
        Returns:
            None - 戻り値なし。
        """
        # 実際に位置が移動した場合のみ並べ替え完了イベントを発火し、単なるクリックを除外する
        if self._drag_item_id and self._drag_moved:
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_EDITABLE_ROW_CHANGE,
                scope=self._event_scope,
            )
        self._drag_item_id = None
        self._drag_moved = False
    #endregion
#endregion
