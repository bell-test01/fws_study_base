"""
Summary:
    Description本文・差分比較および解析結果ツリーの垂直分割ペインコンポーネントモジュール。
Description:
    上段に FwsTextScrolled（編集）と FwsTextDiff（差分比較）の切替表示、
    下段に FwsViewComponentChatTemplateParsedTree と反映ボタンを配置し、
    FwsPanedWindow でサッシュ位置の取得・復元に対応します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_text_diff
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_parsed_tree,
)
#endregion

#region classes
class FwsViewComponentChatTemplateDescriptionPane(ttk.Frame):
    """
    Summary:
        Description編集・差分比較・解析結果ツリーを上下分割で提供するコンポーネント。
    Description:
        db_description が渡された場合は差分比較ビュー（FwsTextDiff）を自動表示し、
        編集／差分切替ボタンで FwsTextScrolled と往復できます。
    Example:
        fws_description_pane_obj = FwsViewComponentChatTemplateDescriptionPane(parent)
        fws_description_pane_obj.set_description_text("sample")
        # -> <FwsViewComponentChatTemplateDescriptionPane object>
    """

    EVENT_BTN_TOGGLE_DESC_DIFF_CLICK: str = "btn_toggle_desc_diff_click"
    """str - 編集／差分切替ボタン押下イベント名"""
    EVENT_BTN_ANALYZE_COMPARE_CLICK: str = "btn_analyze_compare_click"
    """str - 解析・比較ボタン押下イベント名"""
    EVENT_BTN_APPLY_PARSED_DEVICES_CLICK: str = "btn_apply_parsed_devices_click"
    """str - 機器・予備品へ反映ボタン押下イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            Descriptionペインコンポーネントを生成してUIとイベント接続を初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj = FwsViewComponentChatTemplateDescriptionPane(parent)
            # -> <FwsViewComponentChatTemplateDescriptionPane object>
        """
        super().__init__(parent, **kwargs)
        self._has_diff_data: bool = False
        """bool - DB比較対象データが存在するかどうかのフラグ"""
        self._is_showing_diff: bool = False
        """bool - 現在 FwsTextDiff を表示中かどうかのフラグ"""

        self.pan_description: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - Description／解析結果の垂直分割コンテナ"""
        self.btn_toggle_diff: ttk.Button
        """ttk.Button - 編集へ切替／差分へ切替トグルボタン"""
        self.btn_analyze_compare: ttk.Button
        """ttk.Button - 解析・比較実行ボタン"""
        self.txt_description: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - Description編集テキスト欄"""
        self.wgt_desc_diff: fws_gui_wgt_text_diff.FwsTextDiff
        """fws_gui_wgt_text_diff.FwsTextDiff - Description差分比較ウィジェット"""
        self.btn_apply_parsed_devices: ttk.Button
        """ttk.Button - 機器・予備品へ反映ボタン"""
        self.wgt_parsed_tree: fws_view_component_chat_template_parsed_tree.FwsViewComponentChatTemplateParsedTree
        """FwsViewComponentChatTemplateParsedTree - 解析結果・差分ツリー公開属性"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            上段Description領域と下段解析結果領域を垂直 PanedWindow へ配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.pan_description = fws_gui_wgt_paned_window.FwsPanedWindow(self, orient=tk.VERTICAL)
        self.pan_description.grid(row=0, column=0, sticky=tk.NSEW)

        # 上段: Descriptionツール行 + FwsTextScrolled / FwsTextDiff
        frm_top: ttk.Frame = ttk.Frame(self.pan_description)
        frm_top.columnconfigure(0, weight=1)
        self.pan_description.add(frm_top, weight=1)

        frm_top_bar: ttk.Frame = ttk.Frame(frm_top)
        frm_top_bar.columnconfigure(0, weight=1)
        frm_top_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        ttk.Label(frm_top_bar, text="Description").grid(row=0, column=0, sticky=tk.W)
        self.btn_toggle_diff = ttk.Button(frm_top_bar, text="差分へ切替")
        self.btn_toggle_diff.state(["disabled"])
        self.btn_toggle_diff.grid(row=0, column=1, sticky=tk.E, padx=(0, 4))
        self.btn_analyze_compare = ttk.Button(frm_top_bar, text="解析・比較")
        self.btn_analyze_compare.grid(row=0, column=2, sticky=tk.E)

        frm_desc_body: ttk.Frame = ttk.Frame(frm_top)
        frm_desc_body.columnconfigure(0, weight=1)
        frm_desc_body.rowconfigure(0, weight=1)
        frm_top.rowconfigure(1, weight=1)
        frm_desc_body.grid(row=1, column=0, sticky=tk.NSEW)

        self.txt_description = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_desc_body,
            undo=True,
            wrap=tk.NONE,
        )
        self.txt_description.grid(row=0, column=0, sticky=tk.NSEW)

        self.wgt_desc_diff = fws_gui_wgt_text_diff.FwsTextDiff(
            frm_desc_body,
            left_title="DB保存内容",
            right_title="現在の入力",
        )
        self.wgt_desc_diff.grid(row=0, column=0, sticky=tk.NSEW)
        self.wgt_desc_diff.grid_remove()

        # 下段: 解析結果ツール行 + ParsedTree
        frm_bottom: ttk.Frame = ttk.Frame(self.pan_description)
        frm_bottom.columnconfigure(0, weight=1)
        self.pan_description.add(frm_bottom, weight=1)

        frm_bottom_bar: ttk.Frame = ttk.Frame(frm_bottom)
        frm_bottom_bar.columnconfigure(0, weight=1)
        frm_bottom_bar.grid(row=0, column=0, sticky=tk.EW, pady=(4, 3))

        ttk.Label(frm_bottom_bar, text="解析結果").grid(row=0, column=0, sticky=tk.W)
        self.btn_apply_parsed_devices = ttk.Button(frm_bottom_bar, text="機器・予備品へ反映")
        self.btn_apply_parsed_devices.grid(row=0, column=1, sticky=tk.E)

        frm_bottom.rowconfigure(1, weight=1)
        self.wgt_parsed_tree = (
            fws_view_component_chat_template_parsed_tree.FwsViewComponentChatTemplateParsedTree(
                frm_bottom
            )
        )
        self.wgt_parsed_tree.grid(row=1, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            ツールバー各ボタンを中継専用メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_toggle_diff.configure(command=self._on_toggle_diff_click)
        self.btn_analyze_compare.configure(command=self._on_analyze_compare_click)
        self.btn_apply_parsed_devices.configure(command=self._on_apply_parsed_devices_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_description_text(self) -> str:
        """
        Summary:
            編集テキスト欄の Description 本文を非トリムで取得します。
        Args:
            なし
        Returns:
            str - 入力文字列（end-1c）。
        Example:
            text = fws_description_pane_obj.get_description_text()
            # -> '[メンテナンス詳細]\n...'
        """
        return str(self.txt_description.get("1.0", "end-1c"))

    def set_description_text(self, text: str) -> None:
        """
        Summary:
            編集テキスト欄の Description 本文を置き換えます。
        Args:
            text: str - 設定する Description 本文。
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj.set_description_text("sample")
            # -> None
        """
        self.txt_description.delete("1.0", tk.END)
        if text:
            self.txt_description.insert("1.0", text)

    def get_sash_positions(self) -> list[int]:
        """
        Summary:
            上下分割サッシュの現在位置（ピクセル）リストを取得します。
        Args:
            なし
        Returns:
            list[int] - サッシュ位置リスト。
        Example:
            pos = fws_description_pane_obj.get_sash_positions()
            # -> [220]
        """
        return self.pan_description.get_sash_positions()

    def set_sash_positions(self, positions: Any) -> None:
        """
        Summary:
            上下分割サッシュの初期位置（比率またはピクセル）を設定します。
        Args:
            positions: Any - サッシュ位置列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj.set_sash_positions((0.5,))
            # -> None
        """
        self.pan_description.set_sash_positions(positions)
    #endregion

    def set_diff_mode(self, db_description: str | None) -> None:
        """
        Summary:
            DB保存内容との差分表示モードを切り替え・反映します。
        Description:
            db_description が None の場合は差分比較を無効化し編集ビューを表示します。
            文字列が渡された場合は差分比較ビューへ現在入力との差分を描画して自動表示します。
        Args:
            db_description: str | None - 比較元の DB 保存済み Description。比較なしは None。
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj.set_diff_mode("old text")
            # -> None
        """
        if db_description is None:
            self._has_diff_data = False
            self.wgt_desc_diff.clear()
            self.btn_toggle_diff.state(["disabled"])
            self._show_diff_view(False)
            return

        self._has_diff_data = True
        self.btn_toggle_diff.state(["!disabled"])
        self.wgt_desc_diff.set_texts(db_description, self.get_description_text())
        self._show_diff_view(True)

    def toggle_diff_view(self) -> None:
        """
        Summary:
            編集ビュー（FwsTextScrolled）と差分ビュー（FwsTextDiff）を切り替えます。
        Description:
            比較対象データが存在しない場合は何もしません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj.toggle_diff_view()
            # -> None
        """
        if not self._has_diff_data:
            return
        self._show_diff_view(not self._is_showing_diff)

    def clear(self) -> None:
        """
        Summary:
            Description本文・差分表示・解析結果ツリーをすべてクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_description_pane_obj.clear()
            # -> None
        """
        self.set_description_text("")
        self.set_diff_mode(None)
        self.wgt_parsed_tree.clear()
    #endregion

    #region Private Methods
    def _show_diff_view(self, show_diff: bool) -> None:
        """
        Summary:
            編集ビューと差分ビューの表示切替およびボタン文言更新を行います。
        Args:
            show_diff: bool - 差分ビューを表示する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._is_showing_diff = bool(show_diff)
        if self._is_showing_diff:
            self.txt_description.grid_remove()
            self.wgt_desc_diff.grid()
            self.btn_toggle_diff.configure(text="編集へ切替")
        else:
            self.wgt_desc_diff.grid_remove()
            self.txt_description.grid()
            self.btn_toggle_diff.configure(text="差分へ切替")

    def _on_toggle_diff_click(self) -> None:
        """
        Summary:
            編集／差分切替ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TOGGLE_DESC_DIFF_CLICK)

    def _on_analyze_compare_click(self) -> None:
        """
        Summary:
            解析・比較ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_ANALYZE_COMPARE_CLICK)

    def _on_apply_parsed_devices_click(self) -> None:
        """
        Summary:
            機器・予備品へ反映ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_APPLY_PARSED_DEVICES_CLICK)
    #endregion
#endregion
