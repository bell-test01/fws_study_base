"""
Summary:
    FWS 3ペインファイルワークフロー左ペイン（参照元・読み取り専用）コンポーネントモジュール。
Description:
    読み取り専用のディレクトリツリーブロック（FwsDirectoryExplorer + FwsResizeGrip + 専用コピーボタン）と
    ハイパーリンクブロック（URL/パス入力 + FwsHyperlink）を縦スクロール領域内に複数配置でき、
    折りたたみ・削除・⠿ハンドルによるドラッグ＆ドロップ並び替えを一元管理します。
Attachment:
    なし
Version:
    1.6.0.0
"""

#region imports
from collections.abc import Callable, Sequence
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_tooltip
from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_resize_grip
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_const_file_workflow_filer
from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_types_file_workflow_filer
#endregion


#region classes
class FwsViewComponentFileWorkflowFilerSourcePane(ttk.Frame):
    """
    Summary:
        参照元（左ペイン）に複数のツリー／リンクブロックを管理するコンポーネント。
    Description:
        上部ヘッダの追加ボタンから DIRTREE / HYPERLINK ブロックを動的に追加でき、
        各ブロックの折りたたみ・削除・ドラッグ＆ドロップ並び替え・コピー送出を提供します。
    Example:
        fws_view_component_file_workflow_filer_source_pane_obj = (
            FwsViewComponentFileWorkflowFilerSourcePane(parent_frame, event_scope="source")
        )
        # -> <FwsViewComponentFileWorkflowFilerSourcePane object>
    """

    EVENT_BTN_COPY_TO_WORK_CLICK: str = "btn_copy_to_work_click"
    """str - 各ツリーブロックの「中央へコピー →」押下時に選択パスリストを引数で送出するイベント名"""

    EVENT_SOURCE_BLOCKS_CHANGE: str = "source_blocks_change"
    """str - 参照元ブロックの追加・削除・並び替え時に送出するイベント名"""

    _DRAG_THRESHOLD_PX: int = 5
    """int - ドラッグ並び替えを開始する最小垂直移動量（px）"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = 8,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            参照元ペインを生成し、ヘッダ追加ボタン・スクロール領域・ドロップインジケータを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            event_scope: str - 内包ウィジェットへ透過渡しするイベントスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_source_pane_obj = (
                FwsViewComponentFileWorkflowFilerSourcePane(parent_frame, event_scope="source")
            )
            # -> <FwsViewComponentFileWorkflowFilerSourcePane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._event_scope: str = event_scope
        """str - 内包ウィジェットへ透過渡しするイベントスコープ名"""
        self._block_widgets: list[_FwsSourceBlockBase] = []
        """list[_FwsSourceBlockBase] - 現在表示中のブロックウィジェット一覧（表示順）"""
        self._drag_source_block: _FwsSourceBlockBase | None = None
        """_FwsSourceBlockBase | None - ドラッグ中の対象ブロック"""
        self._drag_start_y_root: int = 0
        """int - ドラッグ開始時のスクリーンY座標"""
        self._is_dragging: bool = False
        """bool - しきい値を超えて並び替えドラッグ中であるかを示すフラグ"""
        self._drag_target_index: int | None = None
        """int | None - ドロップ位置として算出された挿入先インデックス"""
        self.btn_add_dirtree: ttk.Button
        """ttk.Button - ディレクトリツリーブロック追加ボタン"""
        self.btn_add_hyperlink: ttk.Button
        """ttk.Button - ハイパーリンクブロック追加ボタン"""
        self.fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - ブロック一覧用スクロールフレーム"""
        self._frm_blocks: ttk.Frame
        """ttk.Frame - 各ブロックを縦積み配置するコンテナフレーム"""
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - ドラッグ＆ドロップ時の挿入位置インジケータ線"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            ヘッダ行（見出し・追加ボタン）およびブロック一覧用スクロール領域を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 6))
        frm_header.columnconfigure(0, weight=1)

        ttk.Label(frm_header, text="参照元（読み取り専用）").grid(
            row=0, column=0, sticky=tk.W
        )
        self.btn_add_dirtree = ttk.Button(frm_header, text="+ ツリー追加")
        self.btn_add_dirtree.grid(row=0, column=1, padx=(4, 0))
        self.btn_add_hyperlink = ttk.Button(frm_header, text="+ リンク追加")
        self.btn_add_hyperlink.grid(row=0, column=2, padx=(4, 0))

        self.rowconfigure(1, weight=1)
        self.fws_frame_scrolled_obj = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(
            self
        )
        self.fws_frame_scrolled_obj.grid(row=1, column=0, sticky=tk.NSEW)

        self._frm_blocks = ttk.Frame(self.fws_frame_scrolled_obj.content_frame)
        self._frm_blocks.pack(fill=tk.X, expand=True)
        self._frm_drop_indicator = tk.Frame(
            self._frm_blocks,
            height=2,
            highlightthickness=0,
            borderwidth=0,
        )
        self._sync_blocks_container_height()

    def _bind_events(self) -> None:
        """
        Summary:
            ヘッダ追加ボタンを内部ハンドラへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_add_dirtree.configure(command=self._on_add_dirtree_click)
        self.btn_add_hyperlink.configure(command=self._on_add_hyperlink_click)
    #endregion

    #region Public Methods
    def add_dirtree_block(
        self,
        title: str = "",
        root_dir: str = "",
        height_lines: int | None = None,
        is_collapsed: bool = False,
        sort_column: str = "NAME",
        sort_descending: bool = False,
        search_query: str = "",
        search_target: str = "BOTH",
        notify_change: bool = False,
    ) -> "_FwsSourceDirtreeBlock":
        """
        Summary:
            ディレクトリツリーブロックを末尾に追加して返却します。
        Args:
            title: str - 任意のブロック見出し。既定値は空文字。
            root_dir: str - 初期ルートディレクトリパス。既定値は空文字。
            height_lines: int | None - ツリー初期表示行数。None の場合は実行時マスタ既定値を使用。既定値は None。
            is_collapsed: bool - 初期折りたたみ状態。既定値は False。
            sort_column: str - 初期ソート対象列（NAME / MTIME / SIZE）。既定値は "NAME"。
            sort_descending: bool - 初期降順ソートフラグ。既定値は False。
            search_query: str - 初期検索クエリ文字列。既定値は空文字。
            search_target: str - 初期検索対象区分（BOTH / FOLDER / FILE）。既定値は "BOTH"。
            notify_change: bool - 追加後に EVENT_SOURCE_BLOCKS_CHANGE を送出する場合は True。既定値は False。
        Returns:
            _FwsSourceDirtreeBlock - 生成・配置したツリーブロックウィジェット。
        Example:
            block = fws_view_component_file_workflow_filer_source_pane_obj.add_dirtree_block(
                title="入力元A",
                root_dir="C:/src",
            )
            # -> <_FwsSourceDirtreeBlock object>
        """
        resolved_height_lines: int = (
            fws_const_file_workflow_filer.SOURCE_TREE_DEFAULT_HEIGHT_LINES
            if height_lines is None
            else height_lines
        )
        block: _FwsSourceDirtreeBlock = _FwsSourceDirtreeBlock(
            self._frm_blocks,
            title=title,
            root_dir=root_dir,
            height_lines=resolved_height_lines,
            is_collapsed=is_collapsed,
            sort_column=sort_column,
            sort_descending=sort_descending,
            search_query=search_query,
            search_target=search_target,
            event_scope=self._event_scope,
            on_copy_to_work=self._on_block_copy_to_work,
            on_remove=self._remove_block,
            on_drag_start=self._on_drag_start,
            on_drag_motion=self._on_drag_motion,
            on_drag_release=self._on_drag_release,
        )
        self._register_block(block, notify_change=notify_change)
        return block

    def add_hyperlink_block(
        self,
        title: str = "",
        url: str = "",
        is_collapsed: bool = False,
        notify_change: bool = False,
    ) -> "_FwsSourceHyperlinkBlock":
        """
        Summary:
            ハイパーリンクブロックを末尾に追加して返却します。
        Args:
            title: str - 任意のブロック見出し。既定値は空文字。
            url: str - 初期 URL またはファイル／フォルダパス。既定値は空文字。
            is_collapsed: bool - 初期折りたたみ状態。既定値は False。
            notify_change: bool - 追加後に EVENT_SOURCE_BLOCKS_CHANGE を送出する場合は True。既定値は False。
        Returns:
            _FwsSourceHyperlinkBlock - 生成・配置したリンクブロックウィジェット。
        Example:
            block = fws_view_component_file_workflow_filer_source_pane_obj.add_hyperlink_block(
                title="仕様書",
                url="https://example.com",
            )
            # -> <_FwsSourceHyperlinkBlock object>
        """
        block: _FwsSourceHyperlinkBlock = _FwsSourceHyperlinkBlock(
            self._frm_blocks,
            title=title,
            url=url,
            is_collapsed=is_collapsed,
            event_scope=self._event_scope,
            on_remove=self._remove_block,
            on_drag_start=self._on_drag_start,
            on_drag_motion=self._on_drag_motion,
            on_drag_release=self._on_drag_release,
        )
        self._register_block(block, notify_change=notify_change)
        return block

    def get_source_blocks_data(
        self,
    ) -> list[fws_types_file_workflow_filer.FwsSourceBlock]:
        """
        Summary:
            現在の全ブロック構成を表示順の FwsSourceBlock リストとして取得します。
        Args:
            なし
        Returns:
            list[fws_types_file_workflow_filer.FwsSourceBlock] - ブロック定義リスト。
        Example:
            blocks = fws_view_component_file_workflow_filer_source_pane_obj.get_source_blocks_data()
            # -> [{'block_type': 'DIRTREE', 'title': '入力元A', ...}]
        """
        return [block.to_block_data() for block in self._block_widgets]

    def set_source_blocks_data(
        self,
        blocks: Sequence[fws_types_file_workflow_filer.FwsSourceBlock],
    ) -> None:
        """
        Summary:
            既存ブロックを破棄し、指定されたブロック定義列で左ペインを再構築します。
        Args:
            blocks: Sequence[fws_types_file_workflow_filer.FwsSourceBlock] - 復元するブロック定義列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_source_pane_obj.set_source_blocks_data([])
            # -> None
        """
        self._frm_drop_indicator.place_forget()
        self._drag_source_block = None
        self._is_dragging = False
        self._drag_target_index = None

        for block in self._block_widgets:
            block.pack_forget()
            block.destroy()
        self._block_widgets.clear()

        dirtree_type: str = (
            fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.DIRTREE.value
        )
        hyperlink_type: str = (
            fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.HYPERLINK.value
        )
        for block_data in blocks:
            block_type: str = block_data["block_type"]
            if block_type == dirtree_type:
                self.add_dirtree_block(
                    title=block_data["title"],
                    root_dir=block_data["target_value"],
                    height_lines=block_data["height_lines"],
                    is_collapsed=block_data["is_collapsed"],
                    sort_column=block_data["sort_column"],
                    sort_descending=block_data["sort_descending"],
                    search_query=block_data["search_query"],
                    search_target=block_data["search_target"],
                    notify_change=False,
                )
            elif block_type == hyperlink_type:
                self.add_hyperlink_block(
                    title=block_data["title"],
                    url=block_data["target_value"],
                    is_collapsed=block_data["is_collapsed"],
                    notify_change=False,
                )
        self._sync_blocks_container_height()

    def get_all_dirtree_root_dirs(self) -> list[str]:
        """
        Summary:
            全ディレクトリツリーブロックで現在表示中の非空ルートディレクトリ一覧を取得します。
        Args:
            なし
        Returns:
            list[str] - 有効な参照元ルートディレクトリパス一覧。
        Example:
            roots = fws_view_component_file_workflow_filer_source_pane_obj.get_all_dirtree_root_dirs()
            # -> ['C:\\src_a', 'C:\\src_b']
        """
        root_dirs: list[str] = []
        for block in self._block_widgets:
            if isinstance(block, _FwsSourceDirtreeBlock):
                root_dir: str = (
                    block.fws_directory_explorer_obj.fws_directory_viewer_obj.get_root_dir()
                )
                if root_dir:
                    root_dirs.append(root_dir)
        return root_dirs

    def set_confirm_preview_limit_all(self, limit: int) -> None:
        """
        Summary:
            全ディレクトリツリーブロックの確認ダイアログ最大一覧表示件数を一括更新します。
        Args:
            limit: int - 設定する最大一覧表示件数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_source_pane_obj.set_confirm_preview_limit_all(10)
            # -> None
        """
        for block in self._block_widgets:
            if isinstance(block, _FwsSourceDirtreeBlock):
                block.fws_directory_explorer_obj.fws_directory_viewer_obj.set_confirm_preview_limit(
                    limit
                )

    def refresh_all_dirtrees(self, preserve_state: bool = True) -> list[str]:
        """
        Summary:
            全ディレクトリツリーブロックの入力欄パスを再読込し、無効だったパス一覧を返します。
        Args:
            preserve_state: bool - 展開・選択状態を保持する場合は True。既定値は True。
        Returns:
            list[str] - 非空かつ不存在等で再読込に失敗したルートディレクトリパス一覧。
        Example:
            invalid_dirs = fws_view_component_file_workflow_filer_source_pane_obj.refresh_all_dirtrees()
            # -> []
        """
        invalid_dirs: list[str] = []
        for block in self._block_widgets:
            if not isinstance(block, _FwsSourceDirtreeBlock):
                continue
            current_root: str = block.fws_directory_explorer_obj.get_root_dir()
            if current_root and not block.fws_directory_explorer_obj.refresh(
                preserve_state=preserve_state
            ):
                invalid_dirs.append(current_root)
        return invalid_dirs

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じてドロップインジケータ線の配色を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_file_workflow_filer_source_pane_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._frm_drop_indicator.configure(background=palette["accent_bg"])
    #endregion

    #region Private Methods
    def _register_block(
        self,
        block: "_FwsSourceBlockBase",
        notify_change: bool,
    ) -> None:
        """
        Summary:
            生成したブロックを一覧へ登録・配置し、テーマ適用と必要時の変更通知を行います。
        Args:
            block: _FwsSourceBlockBase - 登録対象のブロックウィジェット。
            notify_change: bool - 変更イベントを送出する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._block_widgets.append(block)
        self._sync_blocks_container_height()
        block.pack(fill=tk.X, expand=True, pady=(0, 6))
        # ダークモード中の動的追加でもライト配色が残らないよう新規ブロック単位でテーマ適用する
        fws_gui_util_style.apply_widget_theme(block)
        if notify_change:
            fws_gui_wgt_window.emit_event(self, self.EVENT_SOURCE_BLOCKS_CHANGE)

    def _remove_block(self, block: "_FwsSourceBlockBase") -> None:
        """
        Summary:
            指定ブロックを画面と管理リストから削除し、0件時のコンテナ縮小と変更通知を行います。
        Args:
            block: _FwsSourceBlockBase - 削除対象のブロックウィジェット。
        Returns:
            None - 戻り値なし。
        """
        if block not in self._block_widgets:
            return
        if self._drag_source_block is block:
            self._frm_drop_indicator.place_forget()
            self._drag_source_block = None
            self._is_dragging = False
            self._drag_target_index = None
        block.pack_forget()
        block.destroy()
        self._block_widgets.remove(block)
        self._sync_blocks_container_height()
        fws_gui_wgt_window.emit_event(self, self.EVENT_SOURCE_BLOCKS_CHANGE)

    def _sync_blocks_container_height(self) -> None:
        """
        Summary:
            ブロック0件時にコンテナフレームの旧高さを残さないよう高さを同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # pack 要素が 0 件になると ttk.Frame が直前の高さを保持するため height=1 で強制縮小し、1件以上で自然高さへ戻す
        self._frm_blocks.configure(height=0 if self._block_widgets else 1)

    def _on_add_dirtree_click(self) -> None:
        """
        Summary:
            「+ ツリー追加」ボタン押下時に空のツリーブロックを追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.add_dirtree_block(notify_change=True)

    def _on_add_hyperlink_click(self) -> None:
        """
        Summary:
            「+ リンク追加」ボタン押下時に空のリンクブロックを追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.add_hyperlink_block(notify_change=True)

    def _on_block_copy_to_work(self, source_selected_paths: list[str]) -> None:
        """
        Summary:
            各ツリーブロックのコピー要求を選択パスリスト付きでイベントハンドラへ中継します。
        Args:
            source_selected_paths: list[str] - コピー元ツリーで選択中のパスリスト。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_BTN_COPY_TO_WORK_CLICK,
            source_selected_paths,
        )

    def _on_drag_start(self, block: "_FwsSourceBlockBase", event: Any) -> None:
        """
        Summary:
            ⠿ハンドル押下時にドラッグ並び替えの初期状態を記録します。
        Args:
            block: _FwsSourceBlockBase - 押下対象のブロック。
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._drag_source_block = block
        self._drag_start_y_root = int(event.y_root)
        self._is_dragging = False
        self._drag_target_index = None

    def _on_drag_motion(self, _block: "_FwsSourceBlockBase", event: Any) -> None:
        """
        Summary:
            ドラッグ移動量しきい値超過時にドロップ挿入位置を算出し、インジケータ線を表示します。
        Args:
            _block: _FwsSourceBlockBase - ドラッグ元ブロック（未使用）。
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_source_block is None or not self._block_widgets:
            return
        y_root: int = int(event.y_root)
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y_root) < self._DRAG_THRESHOLD_PX:
                return
            self._is_dragging = True

        target_index: int = self._calc_drop_index(y_root)
        self._drag_target_index = target_index

        if target_index == 0:
            indicator_y: int = max(0, self._block_widgets[0].winfo_y() - 1)
        elif target_index >= len(self._block_widgets):
            last_block: _FwsSourceBlockBase = self._block_widgets[-1]
            indicator_y = last_block.winfo_y() + last_block.winfo_height() + 2
        else:
            indicator_y = max(0, self._block_widgets[target_index].winfo_y() - 4)

        self._frm_drop_indicator.place(
            x=0,
            y=indicator_y,
            relwidth=1.0,
            height=2,
        )
        self._frm_drop_indicator.lift()

    def _on_drag_release(self, _block: "_FwsSourceBlockBase", _event: Any) -> None:
        """
        Summary:
            マウス解放時にインジケータ線を消去し、必要であればブロック順序を再配置します。
        Args:
            _block: _FwsSourceBlockBase - ドラッグ元ブロック（未使用）。
            _event: Any - Tkinter マウスイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drop_indicator.place_forget()
        source_block: _FwsSourceBlockBase | None = self._drag_source_block
        is_dragging: bool = self._is_dragging
        target_index: int | None = self._drag_target_index

        self._drag_source_block = None
        self._is_dragging = False
        self._drag_target_index = None

        if (
            not is_dragging
            or source_block is None
            or target_index is None
            or source_block not in self._block_widgets
        ):
            return

        src_index: int = self._block_widgets.index(source_block)
        # 自身より後ろへ移動する場合は自身除去による1件分のずれを補正する
        insert_index: int = (
            target_index - 1 if target_index > src_index else target_index
        )
        if insert_index == src_index:
            return

        self._block_widgets.pop(src_index)
        self._block_widgets.insert(insert_index, source_block)
        for widget in self._block_widgets:
            widget.pack_forget()
        for widget in self._block_widgets:
            widget.pack(fill=tk.X, expand=True, pady=(0, 6))
        self._frm_blocks.update_idletasks()
        fws_gui_wgt_window.emit_event(self, self.EVENT_SOURCE_BLOCKS_CHANGE)

    def _calc_drop_index(self, y_root: int) -> int:
        """
        Summary:
            カーソルのスクリーンY座標と各ブロック中央座標を比較して挿入先インデックスを返します。
        Args:
            y_root: int - マウスカーソルのスクリーンY座標。
        Returns:
            int - 挿入先インデックス（0 〜 len(self._block_widgets)）。
        """
        for idx, widget in enumerate(self._block_widgets):
            midpoint_y: float = widget.winfo_rooty() + (widget.winfo_height() / 2.0)
            if y_root < midpoint_y:
                return idx
        return len(self._block_widgets)
    #endregion


class _FwsSourceBlockBase(ttk.Frame):
    """
    Summary:
        参照元ペイン内ブロックの共通枠・ヘッダ・折りたたみ機能を提供する基底クラス。
    Description:
        ドラッグハンドル（⠿）、折りたたみボタン（▼/▶）、任意見出し Entry、削除ボタン（×）、
        および中身を格納する _frm_body を管理します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        is_collapsed: bool,
        on_remove: Callable[["_FwsSourceBlockBase"], None],
        on_drag_start: Callable[["_FwsSourceBlockBase", Any], None],
        on_drag_motion: Callable[["_FwsSourceBlockBase", Any], None],
        on_drag_release: Callable[["_FwsSourceBlockBase", Any], None],
        style: str = "Border.TFrame",
        padding: Any = 6,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ブロック共通のヘッダ行およびボディ領域フレームを構築します。
        Args:
            parent: tk.Misc - 配置先の親フレーム。
            title: str - ブロック見出し初期文字列。
            is_collapsed: bool - 初期折りたたみ状態。
            on_remove: Callable[[_FwsSourceBlockBase], None] - 削除ボタン押下時コールバック。
            on_drag_start: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ開始コールバック。
            on_drag_motion: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ移動コールバック。
            on_drag_release: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ解放コールバック。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 6。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._var_title: tk.StringVar = tk.StringVar(master=self, value=title)
        """tk.StringVar - ブロック任意見出し入力欄のバインド変数"""
        self._is_collapsed: bool = is_collapsed
        """bool - 現在の折りたたみ状態"""
        self._on_remove_cb: Callable[[_FwsSourceBlockBase], None] = on_remove
        """Callable[[_FwsSourceBlockBase], None] - 親ペインの削除処理コールバック"""
        self._on_drag_start_cb: Callable[[_FwsSourceBlockBase, Any], None] = (
            on_drag_start
        )
        """Callable[[_FwsSourceBlockBase, Any], None] - 親ペインのドラッグ開始コールバック"""
        self._on_drag_motion_cb: Callable[[_FwsSourceBlockBase, Any], None] = (
            on_drag_motion
        )
        """Callable[[_FwsSourceBlockBase, Any], None] - 親ペインのドラッグ移動コールバック"""
        self._on_drag_release_cb: Callable[[_FwsSourceBlockBase, Any], None] = (
            on_drag_release
        )
        """Callable[[_FwsSourceBlockBase, Any], None] - 親ペインのドラッグ解放コールバック"""
        self.lbl_handle: ttk.Label
        """ttk.Label - ドラッグ並び替え用ハンドルラベル"""
        self.btn_toggle: ttk.Button
        """ttk.Button - 折りたたみ／展開トグルボタン"""
        self.ent_title: ttk.Entry
        """ttk.Entry - 任意のブロック見出し入力欄"""
        self.btn_remove: ttk.Button
        """ttk.Button - ブロック削除ボタン"""
        self._frm_body: ttk.Frame
        """ttk.Frame - サブクラス固有の中身ウィジェットを配置するボディフレーム"""

        self._create_header_and_body()
        self._bind_header_events()
        self._apply_collapsed_state()

    def _create_header_and_body(self) -> None:
        """
        Summary:
            ブロックヘッダ行およびボディフレームを生成・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.grid(row=0, column=0, sticky=tk.EW)
        frm_header.columnconfigure(2, weight=1)

        self.lbl_handle = ttk.Label(
            frm_header,
            text="⠿",
            cursor="fleur",
            padding=(0, 0, 4, 0),
        )
        self.lbl_handle.grid(row=0, column=0, sticky=tk.W)

        self.btn_toggle = ttk.Button(
            frm_header,
            text="▼",
            width=2,
            padding=(2, 0),
        )
        self.btn_toggle.grid(row=0, column=1, sticky=tk.W)

        self.ent_title = ttk.Entry(
            frm_header,
            textvariable=self._var_title,
            width=1,
        )
        self.ent_title.grid(row=0, column=2, sticky=tk.EW, padx=4)

        self.btn_remove = ttk.Button(
            frm_header,
            text="×",
            width=2,
            padding=(2, 0),
        )
        self.btn_remove.grid(row=0, column=3, sticky=tk.E)

        fws_gui_util_tooltip.attach_tooltip(self.lbl_handle, "ドラッグして並び替え")
        fws_gui_util_tooltip.attach_tooltip(self.btn_toggle, "折りたたみ / 展開")
        fws_gui_util_tooltip.attach_tooltip(self.ent_title, "見出し（任意）")
        fws_gui_util_tooltip.attach_tooltip(self.btn_remove, "ブロックを削除")

        self._frm_body = ttk.Frame(self)
        self._frm_body.grid(row=1, column=0, sticky=tk.EW, pady=(6, 0))

    def _bind_header_events(self) -> None:
        """
        Summary:
            ヘッダ操作イベントを内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_toggle.configure(command=self._on_toggle_click)
        self.btn_remove.configure(command=self._on_remove_click)
        self.lbl_handle.bind("<ButtonPress-1>", self._on_handle_press)
        self.lbl_handle.bind("<B1-Motion>", self._on_handle_motion)
        self.lbl_handle.bind("<ButtonRelease-1>", self._on_handle_release)
    #endregion

    #region Public Methods
    def to_block_data(self) -> fws_types_file_workflow_filer.FwsSourceBlock:
        """
        Summary:
            現在のブロック状態を保存用 FwsSourceBlock 辞書として返します。
        Args:
            なし
        Returns:
            fws_types_file_workflow_filer.FwsSourceBlock - ブロック定義辞書。
        """
        raise NotImplementedError
    #endregion

    #region Private Methods
    def _apply_collapsed_state(self) -> None:
        """
        Summary:
            現在の折りたたみフラグに応じてボディ表示とトグル記号を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_collapsed:
            self._frm_body.grid_remove()
            self.btn_toggle.configure(text="▶")
        else:
            self._frm_body.grid()
            self.btn_toggle.configure(text="▼")

    def _on_toggle_click(self) -> None:
        """
        Summary:
            折りたたみ状態を反転して表示を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_collapsed = not self._is_collapsed
        self._apply_collapsed_state()

    def _on_remove_click(self) -> None:
        """
        Summary:
            自身を引数に親ペインの削除コールバックを呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_remove_cb(self)

    def _on_handle_press(self, event: Any) -> None:
        """
        Summary:
            ドラッグハンドル押下を親ペインへ中継します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._on_drag_start_cb(self, event)

    def _on_handle_motion(self, event: Any) -> None:
        """
        Summary:
            ドラッグハンドル移動を親ペインへ中継します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._on_drag_motion_cb(self, event)

    def _on_handle_release(self, event: Any) -> None:
        """
        Summary:
            ドラッグハンドル解放を親ペインへ中継します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._on_drag_release_cb(self, event)
    #endregion


class _FwsSourceDirtreeBlock(_FwsSourceBlockBase):
    """
    Summary:
        読み取り専用ディレクトリツリーとリサイズグリップ・コピーボタンを備えた参照元ブロック。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        root_dir: str,
        height_lines: int,
        is_collapsed: bool,
        sort_column: str,
        sort_descending: bool,
        search_query: str,
        search_target: str,
        event_scope: str,
        on_copy_to_work: Callable[[list[str]], None],
        on_remove: Callable[[_FwsSourceBlockBase], None],
        on_drag_start: Callable[[_FwsSourceBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsSourceBlockBase, Any], None],
        on_drag_release: Callable[[_FwsSourceBlockBase, Any], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ディレクトリツリーブロックを生成し、内包エクスプローラ・リサイズグリップ・コピーボタンを初期化します。
        Args:
            parent: tk.Misc - 配置先の親フレーム。
            title: str - ブロック見出し初期文字列。
            root_dir: str - 初期ルートディレクトリパス。
            height_lines: int - ツリーの初期表示行数。
            is_collapsed: bool - 初期折りたたみ状態。
            sort_column: str - 初期ソート対象列（NAME / MTIME / SIZE）。
            sort_descending: bool - 初期降順ソートフラグ。
            search_query: str - 初期検索クエリ文字列。
            search_target: str - 初期検索対象区分（BOTH / FOLDER / FILE）。
            event_scope: str - 内包 FwsDirectoryExplorer へ透過渡しするスコープ名。
            on_copy_to_work: Callable[[list[str]], None] - コピーボタン押下時に選択パスリストを受け取るコールバック。
            on_remove: Callable[[_FwsSourceBlockBase], None] - 削除コールバック。
            on_drag_start: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ開始コールバック。
            on_drag_motion: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ移動コールバック。
            on_drag_release: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ解放コールバック。
            **kwargs: Any - 基底フレームへ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title=title,
            is_collapsed=is_collapsed,
            on_remove=on_remove,
            on_drag_start=on_drag_start,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            **kwargs,
        )
        self._event_scope: str = event_scope
        """str - 内包 FwsDirectoryExplorer へ透過渡しするスコープ名"""
        self._on_copy_to_work_cb: Callable[[list[str]], None] = on_copy_to_work
        """Callable[[list[str]], None] - コピー要求時に選択パスリストを親ペインへ渡すコールバック"""
        self.fws_directory_explorer_obj: (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer
        )
        """fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 参照元ディレクトリエクスプローラ"""
        self.fws_resize_grip_obj: fws_gui_wgt_resize_grip.FwsResizeGrip
        """fws_gui_wgt_resize_grip.FwsResizeGrip - ツリー表示行数リサイズグリップ"""
        self.btn_copy_to_work: ttk.Button
        """ttk.Button - 自身の選択項目を作業領域へコピーするボタン"""

        self._create_body_widgets(
            root_dir=root_dir,
            height_lines=height_lines,
            sort_column=sort_column,
            sort_descending=sort_descending,
            search_query=search_query,
            search_target=search_target,
        )
        self._bind_body_events()

    def _create_body_widgets(
        self,
        root_dir: str,
        height_lines: int,
        sort_column: str,
        sort_descending: bool,
        search_query: str,
        search_target: str,
    ) -> None:
        """
        Summary:
            エクスプローラ・リサイズグリップ・コピーボタンをボディ領域へ配置します。
        Args:
            root_dir: str - 初期ルートディレクトリパス。
            height_lines: int - ツリーの初期表示行数。
            sort_column: str - 初期ソート対象列（NAME / MTIME / SIZE）。
            sort_descending: bool - 初期降順ソートフラグ。
            search_query: str - 初期検索クエリ文字列。
            search_target: str - 初期検索対象区分（BOTH / FOLDER / FILE）。
        Returns:
            None - 戻り値なし。
        """
        clamped_height: int = max(
            fws_const_file_workflow_filer.SOURCE_TREE_MIN_HEIGHT_LINES,
            min(
                fws_const_file_workflow_filer.SOURCE_TREE_MAX_HEIGHT_LINES,
                int(height_lines),
            ),
        )
        self._frm_body.columnconfigure(0, weight=1)
        self.fws_directory_explorer_obj = (
            fws_gui_wgt_directory_explorer.FwsDirectoryExplorer(
                self._frm_body,
                title_text="",
                dialog_title="参照元ディレクトリ選択",
                enable_row_stripe=True,
                enable_file_operations=False,
                enable_search=True,
                confirm_preview_limit=fws_const_file_workflow_filer.CONFIRM_DIALOG_MAX_PREVIEW_ITEMS,
                event_scope=self._event_scope,
                style="TFrame",
                padding=0,
            )
        )
        self.fws_directory_explorer_obj.grid(row=0, column=0, sticky=tk.EW)

        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer = (
            self.fws_directory_explorer_obj.fws_directory_viewer_obj
        )
        trv_directory: ttk.Treeview = fws_directory_viewer_obj.trv_directory
        trv_directory.configure(height=clamped_height)

        # set_root_dir() が検索欄をクリアするため「ソート → ルート → 検索対象 → 検索クエリ」の順序を厳守する
        fws_directory_viewer_obj.set_sort_state(
            _parse_sort_column(sort_column),
            bool(sort_descending),
        )
        if root_dir:
            self.fws_directory_explorer_obj.set_root_dir(root_dir)
        fws_directory_viewer_obj.set_search_target(
            _parse_search_target(search_target)
        )
        if search_query:
            fws_directory_viewer_obj.set_search_query(search_query)

        self.fws_resize_grip_obj = fws_gui_wgt_resize_grip.FwsResizeGrip(
            self._frm_body,
            target_widget=trv_directory,
            min_lines=fws_const_file_workflow_filer.SOURCE_TREE_MIN_HEIGHT_LINES,
            max_lines=fws_const_file_workflow_filer.SOURCE_TREE_MAX_HEIGHT_LINES,
            line_height_px=fws_const_file_workflow_filer.SOURCE_TREE_LINE_HEIGHT_PX,
        )
        self.fws_resize_grip_obj.grid(row=1, column=0, sticky=tk.EW, pady=(2, 4))

        self.btn_copy_to_work = ttk.Button(
            self._frm_body,
            text="中央へコピー →",
        )
        self.btn_copy_to_work.grid(row=2, column=0, sticky=tk.E)

    def _bind_body_events(self) -> None:
        """
        Summary:
            コピーボタン押下およびツリー上のホイール伝播制御を接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_copy_to_work.configure(command=self._on_copy_to_work_click)
        self.fws_directory_explorer_obj.fws_directory_viewer_obj.trv_directory.bind(
            "<MouseWheel>",
            self._on_tree_mouse_wheel,
            add="+",
        )
    #endregion

    #region Public Methods
    def to_block_data(self) -> fws_types_file_workflow_filer.FwsSourceBlock:
        """
        Summary:
            現在のディレクトリツリーブロック状態を保存用辞書として返します。
        Args:
            なし
        Returns:
            fws_types_file_workflow_filer.FwsSourceBlock - ブロック定義辞書。
        """
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer = (
            self.fws_directory_explorer_obj.fws_directory_viewer_obj
        )
        trv_directory: ttk.Treeview = fws_directory_viewer_obj.trv_directory
        sort_column, sort_descending = fws_directory_viewer_obj.get_sort_state()
        search_target = fws_directory_viewer_obj.get_search_target()
        return {
            "block_type": fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.DIRTREE.value,
            "title": self._var_title.get().strip(),
            "target_value": self.fws_directory_explorer_obj.get_root_dir(),
            "height_lines": int(trv_directory.cget("height")),
            "is_collapsed": self._is_collapsed,
            "sort_column": sort_column.value,
            "sort_descending": sort_descending,
            "search_query": fws_directory_viewer_obj.get_search_query(),
            "search_target": search_target.value,
        }
    #endregion

    #region Private Methods
    def _on_copy_to_work_click(self) -> None:
        """
        Summary:
            自身のツリーで選択中のパスリストを親ペインのコピーコールバックへ渡します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_paths: list[str] = (
            self.fws_directory_explorer_obj.fws_directory_viewer_obj.get_selected_paths()
        )
        self._on_copy_to_work_cb(selected_paths)

    def _on_tree_mouse_wheel(self, event: Any) -> str | None:
        """
        Summary:
            ツリー内スクロール可能時のみホイールを消費し、端到達時は親スクロール領域へ伝播させます。
        Args:
            event: Any - Tkinter MouseWheel イベントオブジェクト。
        Returns:
            str | None - ツリー内スクロール時は "break"、端到達時は伝播用の None。
        """
        if not hasattr(event, "delta") or event.delta == 0:
            return None
        scroll_units: int = int(-1 * (event.delta / 120))
        if scroll_units == 0:
            scroll_units = -1 if event.delta > 0 else 1
        trv_directory: ttk.Treeview = (
            self.fws_directory_explorer_obj.fws_directory_viewer_obj.trv_directory
        )
        top, bottom = trv_directory.yview()
        # 端到達時は None を返して親 FwsFrameScrolled のバブリングスクロールへ委ねる
        if (scroll_units < 0 and top <= 0.001) or (
            scroll_units > 0 and bottom >= 0.999
        ):
            return None
        trv_directory.yview_scroll(scroll_units, "units")
        return "break"
    #endregion


class _FwsSourceHyperlinkBlock(_FwsSourceBlockBase):
    """
    Summary:
        URL またはファイル／フォルダパスの入力欄と FwsHyperlink を備えた参照元ブロック。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        url: str,
        is_collapsed: bool,
        event_scope: str,
        on_remove: Callable[[_FwsSourceBlockBase], None],
        on_drag_start: Callable[[_FwsSourceBlockBase, Any], None],
        on_drag_motion: Callable[[_FwsSourceBlockBase, Any], None],
        on_drag_release: Callable[[_FwsSourceBlockBase, Any], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ハイパーリンクブロックを生成し、URL/パス入力欄とリンク表示部品を初期化します。
        Args:
            parent: tk.Misc - 配置先の親フレーム。
            title: str - ブロック見出し初期文字列。
            url: str - 初期 URL またはパス文字列。
            is_collapsed: bool - 初期折りたたみ状態。
            event_scope: str - 内包 FwsHyperlink へ透過渡しするスコープ名。
            on_remove: Callable[[_FwsSourceBlockBase], None] - 削除コールバック。
            on_drag_start: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ開始コールバック。
            on_drag_motion: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ移動コールバック。
            on_drag_release: Callable[[_FwsSourceBlockBase, Any], None] - ドラッグ解放コールバック。
            **kwargs: Any - 基底フレームへ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title=title,
            is_collapsed=is_collapsed,
            on_remove=on_remove,
            on_drag_start=on_drag_start,
            on_drag_motion=on_drag_motion,
            on_drag_release=on_drag_release,
            **kwargs,
        )
        self._event_scope: str = event_scope
        """str - 内包 FwsHyperlink へ透過渡しするスコープ名"""
        self._var_url: tk.StringVar = tk.StringVar(master=self, value=url)
        """tk.StringVar - URL/パス入力欄のバインド変数"""
        self.ent_url: ttk.Entry
        """ttk.Entry - 遷移先 URL またはパス入力欄"""
        self.fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink
        """fws_gui_wgt_hyperlink.FwsHyperlink - クリック・選択コピー対応ハイパーリンク表示"""

        self._create_body_widgets(url=url)
        self._bind_body_events()

    def _create_body_widgets(self, url: str) -> None:
        """
        Summary:
            URL/パス入力行およびハイパーリンク表示をボディ領域へ配置します。
        Args:
            url: str - 初期 URL またはパス文字列。
        Returns:
            None - 戻り値なし。
        """
        self._frm_body.columnconfigure(1, weight=1)
        ttk.Label(self._frm_body, text="URL/パス:").grid(
            row=0, column=0, sticky=tk.W, padx=(0, 4)
        )
        self.ent_url = ttk.Entry(
            self._frm_body,
            textvariable=self._var_url,
            width=1,
        )
        self.ent_url.grid(row=0, column=1, sticky=tk.EW)

        self.fws_hyperlink_obj = fws_gui_wgt_hyperlink.FwsHyperlink(
            self._frm_body,
            url=url.strip(),
            width=1,
            event_scope=self._event_scope,
        )
        self.fws_hyperlink_obj.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky=tk.EW,
            pady=(4, 0),
        )

    def _bind_body_events(self) -> None:
        """
        Summary:
            URL/パス入力欄の変更監視をハイパーリンク表示更新メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._var_url.trace_add("write", self._on_url_change)
    #endregion

    #region Public Methods
    def to_block_data(self) -> fws_types_file_workflow_filer.FwsSourceBlock:
        """
        Summary:
            現在のハイパーリンクブロック状態を保存用辞書として返します。
        Args:
            なし
        Returns:
            fws_types_file_workflow_filer.FwsSourceBlock - ブロック定義辞書。
        """
        return {
            "block_type": fws_types_file_workflow_filer.FwsSourceBlockTypeEnum.HYPERLINK.value,
            "title": self._var_title.get().strip(),
            "target_value": self._var_url.get().strip(),
            "height_lines": fws_const_file_workflow_filer.SOURCE_TREE_DEFAULT_HEIGHT_LINES,
            "is_collapsed": self._is_collapsed,
            "sort_column": "NAME",
            "sort_descending": False,
            "search_query": "",
            "search_target": "BOTH",
        }
    #endregion

    #region Private Methods
    def _on_url_change(self, *_args: Any) -> None:
        """
        Summary:
            URL/パス入力欄の変更をハイパーリンク表示へ即時反映します。
        Args:
            *_args: Any - Tkinter trace コールバック引数（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.fws_hyperlink_obj.set_link(self._var_url.get().strip())
    #endregion
#endregion


#region Private Functions
def _parse_sort_column(
    raw_value: str,
) -> fws_gui_wgt_directory_viewer.FwsDirectorySortColumnEnum:
    """
    Summary:
        文字列のソート列識別子を FwsDirectorySortColumnEnum へ変換します。
    Args:
        raw_value: str - ソート列識別子文字列。
    Returns:
        fws_gui_wgt_directory_viewer.FwsDirectorySortColumnEnum - 変換後の列挙値（不正値は NAME）。
    """
    try:
        return fws_gui_wgt_directory_viewer.FwsDirectorySortColumnEnum(
            raw_value.strip().upper()
        )
    except ValueError:
        return fws_gui_wgt_directory_viewer.FwsDirectorySortColumnEnum.NAME


def _parse_search_target(
    raw_value: str,
) -> fws_gui_wgt_directory_viewer.FwsDirectorySearchTargetEnum:
    """
    Summary:
        文字列の検索対象区分を FwsDirectorySearchTargetEnum へ変換します。
    Args:
        raw_value: str - 検索対象区分文字列。
    Returns:
        fws_gui_wgt_directory_viewer.FwsDirectorySearchTargetEnum - 変換後の列挙値（不正値は BOTH）。
    """
    try:
        return fws_gui_wgt_directory_viewer.FwsDirectorySearchTargetEnum(
            raw_value.strip().upper()
        )
    except ValueError:
        return fws_gui_wgt_directory_viewer.FwsDirectorySearchTargetEnum.BOTH
#endregion
