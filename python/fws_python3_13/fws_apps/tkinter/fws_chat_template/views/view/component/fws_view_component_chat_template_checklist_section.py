"""
Summary:
    時系列タスクカードのチェックリスト定型セクションおよびコピー付きテキスト欄コンポーネントモジュール。
Description:
    将来 fws_lib 昇格を想定した汎用UI部品として、
    上端見出し＋スキップチェック、左インデントされた内容配置領域、下端完了報告チェックを備えた
    FwsViewComponentChatTemplateChecklistSection と、
    非活性時もコピーボタンを保護しつつ閲覧コピー可能な FwsCopyableTextField を同居提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
#endregion

#region classes
class FwsViewComponentChatTemplateChecklistSection(ttk.Frame):
    """
    Summary:
        見出し・スキップチェック・内容配置領域・完了チェックを一体化した定型セクション部品。
    Description:
        スキップ ON 時は中段配下と完了報告チェックを非活性グレーアウトし、
        完了 ON 時はスキップチェックと中段配下を非活性ロックしつつ完了チェック自身のみ
        解除可能に保ちます（デッドロック防止）。外部全体ロック時は全操作を非活性にします。
    Example:
        fws_section_obj = FwsViewComponentChatTemplateChecklistSection(
            parent,
            title="手配開始報告",
            done_label="報告完了",
        )
        # -> <FwsViewComponentChatTemplateChecklistSection object>
    """

    INDENT_PX: int = 16
    """int - 中段コンテンツ領域の左インデント幅（ピクセル）"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        done_label: str,
        skip_label: str = "スキップする。",
        on_skip_change: Callable[[bool], None] | None = None,
        on_done_change: Callable[[bool], None] | None = None,
        style: str = "Border.TFrame",
        padding: Any = (6, 4),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            定型チェックリストセクションを生成してレイアウトとイベントを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            title: str - セクション見出しタイトル（先頭に「・」を自動付与）。
            done_label: str - 下端完了報告チェックボタンの表示文言。
            skip_label: str - 上端スキップチェックボタンの表示文言。既定値は "スキップする。"。
            on_skip_change: Callable[[bool], None] | None - スキップ状態変更時のコールバック。
            on_done_change: Callable[[bool], None] | None - 完了状態変更時のコールバック。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は (6, 4)。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj = FwsViewComponentChatTemplateChecklistSection(
                parent,
                title="手配開始報告",
                done_label="報告完了",
            )
            # -> <FwsViewComponentChatTemplateChecklistSection object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._title: str = title
        """str - セクション見出しタイトル"""
        self._done_label: str = done_label
        """str - 下端完了報告チェックラベル"""
        self._skip_label: str = skip_label
        """str - 上端スキップチェックラベル"""
        self._on_skip_change: Callable[[bool], None] | None = on_skip_change
        """Callable[[bool], None] | None - スキップ切替通知コールバック"""
        self._on_done_change: Callable[[bool], None] | None = on_done_change
        """Callable[[bool], None] | None - 完了切替通知コールバック"""
        self._var_skipped: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - スキップ状態変数"""
        self._var_done: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 完了状態変数"""
        self._is_externally_disabled: bool = False
        """bool - 外部全体ロック状態フラグ"""
        self._lbl_title: ttk.Label
        """ttk.Label - セクション見出しラベル"""
        self._chk_skip: ttk.Checkbutton
        """ttk.Checkbutton - スキップチェックボタン"""
        self.frm_content: ttk.Frame
        """ttk.Frame - 中段コンテンツ配置用フレーム（左インデント付き）"""
        self._chk_done: ttk.Checkbutton
        """ttk.Checkbutton - 下端完了報告チェックボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            上端ヘッダー行・左インデント内容フレーム・下端完了チェックを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_header: ttk.Frame = ttk.Frame(self)
        frm_header.columnconfigure(0, weight=1)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))

        self._lbl_title = ttk.Label(frm_header, text=f"・{self._title}")
        self._lbl_title.grid(row=0, column=0, sticky=tk.W)

        self._chk_skip = ttk.Checkbutton(
            frm_header,
            text=self._skip_label,
            variable=self._var_skipped,
        )
        self._chk_skip.grid(row=0, column=1, sticky=tk.E)

        self.frm_content = ttk.Frame(self)
        self.frm_content.columnconfigure(0, weight=1)
        self.frm_content.grid(row=1, column=0, sticky=tk.NSEW, padx=(self.INDENT_PX, 0), pady=(0, 4))

        self._chk_done = ttk.Checkbutton(
            self,
            text=self._done_label,
            variable=self._var_done,
        )
        self._chk_done.grid(row=2, column=0, sticky=tk.W)

    def _bind_events(self) -> None:
        """
        Summary:
            スキップおよび完了チェックボタンの変更ハンドラを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._chk_skip.configure(command=self._on_skip_toggle)
        self._chk_done.configure(command=self._on_done_toggle)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def is_skipped(self) -> bool:
        """
        Summary:
            スキップ状態を返却します。
        Args:
            なし
        Returns:
            bool - スキップ ON の場合は True。
        Example:
            skipped = fws_section_obj.is_skipped()
            # -> False
        """
        return bool(self._var_skipped.get())

    def set_skipped(self, skipped: bool) -> None:
        """
        Summary:
            スキップ状態を設定して活性・非活性状態を即時更新します。
        Args:
            skipped: bool - スキップ ON にする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj.set_skipped(True)
            # -> None
        """
        self._var_skipped.set(bool(skipped))
        self.apply_lock_state()

    def is_done(self) -> bool:
        """
        Summary:
            完了報告状態を返却します。
        Args:
            なし
        Returns:
            bool - 完了 ON の場合は True。
        Example:
            done = fws_section_obj.is_done()
            # -> False
        """
        return bool(self._var_done.get())

    def set_done(self, done: bool) -> None:
        """
        Summary:
            完了報告状態を設定して活性・非活性状態を即時更新します。
        Args:
            done: bool - 完了 ON にする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj.set_done(True)
            # -> None
        """
        self._var_done.set(bool(done))
        self.apply_lock_state()
    #endregion

    def set_section_disabled(self, disabled: bool) -> None:
        """
        Summary:
            外部全体ロック状態を設定し、配下全ウィジェットへ反映します。
        Args:
            disabled: bool - 全体ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj.set_section_disabled(True)
            # -> None
        """
        self._is_externally_disabled = bool(disabled)
        self.apply_lock_state()

    def apply_lock_state(self) -> None:
        """
        Summary:
            外部ロック・スキップ・完了の各状態から活性／非活性を再計算して反映します。
        Description:
            外部ロック時は全操作を非活性、スキップ時は中段と完了を非活性、
            完了時はスキップと中段のみ非活性（完了自身は解除可能に維持）とします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj.apply_lock_state()
            # -> None
        """
        skipped: bool = bool(self._var_skipped.get())
        done: bool = bool(self._var_done.get())

        if self._is_externally_disabled:
            title_disabled = True
            skip_disabled = True
            content_disabled = True
            done_disabled = True
        elif skipped:
            title_disabled = True
            skip_disabled = False
            content_disabled = True
            done_disabled = True
        elif done:
            title_disabled = False
            skip_disabled = True
            content_disabled = True
            done_disabled = False
        else:
            title_disabled = False
            skip_disabled = False
            content_disabled = False
            done_disabled = False

        self._lbl_title.state(["disabled"] if title_disabled else ["!disabled"])
        self._chk_skip.state(["disabled"] if skip_disabled else ["!disabled"])
        self._chk_done.state(["disabled"] if done_disabled else ["!disabled"])
        self._set_widget_disabled_recursive(self.frm_content, content_disabled)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて配下の tk.Text 活性／非活性配色のみを再適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_section_obj.refresh_theme()
            # -> None
        """
        self._refresh_widget_colors_recursive(self.frm_content)
    #endregion

    #region Private Methods
    def _on_skip_toggle(self) -> None:
        """
        Summary:
            スキップチェック切替時にロック状態を更新し、コールバックへ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        skipped: bool = bool(self._var_skipped.get())
        self.apply_lock_state()
        if self._on_skip_change is not None:
            self._on_skip_change(skipped)

    def _on_done_toggle(self) -> None:
        """
        Summary:
            完了チェック切替時にロック状態を更新し、コールバックへ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        done: bool = bool(self._var_done.get())
        self.apply_lock_state()
        if self._on_done_change is not None:
            self._on_done_change(done)

    def _set_widget_disabled_recursive(self, parent: tk.Misc, is_disabled: bool) -> None:
        """
        Summary:
            指定コンテナ配下の子孫ウィジェットを再帰的に活性／非活性へ切り替えます。
        Description:
            FwsHyperlink は内部の disabled 保護を壊さないようスキップし、
            FwsCopyableTextField はコピーボタンを維持するため専用メソッドへ委譲します。
            tk.Text は get_text_colors() でライト／ダーク両対応の配色を適用します。
        Args:
            parent: tk.Misc - 走査対象の親ウィジェット。
            is_disabled: bool - 非活性化する場合は True。
        Returns:
            None - 戻り値なし。
        """
        for child in parent.winfo_children():
            # ハイパーリンクは内部 disabled 保護と選択コピーを維持するため再帰しない
            if isinstance(child, fws_gui_wgt_hyperlink.FwsHyperlink):
                continue
            # コピー付きテキスト欄はコピーボタンを活性のまま保つため専用メソッドへ委譲する
            if isinstance(child, FwsCopyableTextField):
                child.set_disabled(is_disabled)
                continue
            if isinstance(child, tk.Text):
                text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=is_disabled)
                child.configure(
                    state="disabled" if is_disabled else "normal",
                    background=text_bg,
                    foreground=text_fg,
                )
                continue
            if isinstance(child, ttk.Widget):
                if isinstance(
                    child,
                    (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Radiobutton, ttk.Button, ttk.Label),
                ):
                    child.state(["disabled"] if is_disabled else ["!disabled"])
            elif isinstance(
                child,
                (tk.Entry, tk.Checkbutton, tk.Radiobutton, tk.Button, tk.Listbox),
            ):
                child.configure(state="disabled" if is_disabled else "normal")
            self._set_widget_disabled_recursive(child, is_disabled)

    def _refresh_widget_colors_recursive(self, parent: tk.Misc) -> None:
        """
        Summary:
            指定コンテナ配下の子孫 tk.Text について現在の state を変更せず配色のみ再適用します。
        Description:
            FwsHyperlink と FwsCopyableTextField の内部は各自身の refresh_theme() へ委譲して
            非活性保護・独自タグ色を維持します。各 tk.Text は現在の state 判定のみで配色を更新します。
        Args:
            parent: tk.Misc - 走査対象の親ウィジェット。
        Returns:
            None - 戻り値なし。
        """
        for child in parent.winfo_children():
            # ハイパーリンクは内部 disabled 保護と独自リンク色を維持するため自身の refresh_theme() へ委譲する
            if isinstance(child, fws_gui_wgt_hyperlink.FwsHyperlink):
                child.refresh_theme()
                continue
            # コピー付きテキスト欄は内部 _is_disabled 状態に応じた配色更新を自身の refresh_theme() へ委譲する
            if isinstance(child, FwsCopyableTextField):
                child.refresh_theme()
                continue
            if isinstance(child, tk.Text):
                is_disabled: bool = str(child.cget("state")) == "disabled"
                text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=is_disabled)
                child.configure(background=text_bg, foreground=text_fg)
                continue
            self._refresh_widget_colors_recursive(child)
    #endregion


class FwsCopyableTextField(ttk.Frame):
    """
    Summary:
        任意ラベル・右寄せコピーボタン・スクロール付き複数行テキスト欄をまとめた部品。
    Description:
        非活性ロック中も「コピー」ボタンを活性のまま維持し、閲覧およびクリップボードコピーを許容します。
    Example:
        fws_copyable_text_field_obj = FwsCopyableTextField(parent, label_text="報告文", height=5)
        # -> <FwsCopyableTextField object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        label_text: str = "",
        height: int = 5,
        wrap: str = tk.WORD,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コピー付きテキスト欄を生成して配置します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            label_text: str - 左上ラベル文言（空文字の場合はラベル非表示）。
            height: int - テキスト欄の初期行数。既定値は 5。
            wrap: str - 折り返し設定。既定値は tk.WORD。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_copyable_text_field_obj = FwsCopyableTextField(parent, label_text="報告文", height=5)
            # -> <FwsCopyableTextField object>
        """
        super().__init__(parent, **kwargs)
        self._label_text: str = label_text
        """str - 上段左ラベル文字列"""
        self._height: int = height
        """int - テキスト欄の初期高さ（行数）"""
        self._wrap: str = wrap
        """str - テキスト折り返し設定"""
        self._is_disabled: bool = False
        """bool - 現在のテキスト欄非活性フラグ"""
        self.btn_copy: ttk.Button
        """ttk.Button - 右寄せコピー実行ボタン"""
        self.txt_field: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 複数行テキスト入力欄"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            上段バー（任意ラベル＋コピーボタン）と下段テキスト欄を生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        frm_top: ttk.Frame = ttk.Frame(self)
        frm_top.columnconfigure(0, weight=1)
        frm_top.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))

        if self._label_text:
            lbl_title: ttk.Label = ttk.Label(frm_top, text=self._label_text)
            lbl_title.grid(row=0, column=0, sticky=tk.W)

        self.btn_copy = ttk.Button(frm_top, text="コピー")
        self.btn_copy.grid(row=0, column=1, sticky=tk.E)

        self.rowconfigure(1, weight=1)
        self.txt_field = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=True,
            height=self._height,
            wrap=self._wrap,
        )
        self.txt_field.grid(row=1, column=0, sticky=tk.NSEW)

    def _bind_events(self) -> None:
        """
        Summary:
            コピーボタン押下イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_copy.configure(command=self._on_copy_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_text(self) -> str:
        """
        Summary:
            複数行テキストの内容を非トリムで取得します。
        Args:
            なし
        Returns:
            str - 入力文字列（end-1c）。
        Example:
            text = fws_copyable_text_field_obj.get_text()
            # -> 'sample'
        """
        return str(self.txt_field.get("1.0", "end-1c"))

    def set_text(self, text: str) -> None:
        """
        Summary:
            テキスト内容を更新します（非活性中も一時解除して反映後に復帰）。
        Args:
            text: str - 設定する文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_copyable_text_field_obj.set_text("更新内容")
            # -> None
        """
        was_disabled: bool = self._is_disabled
        if was_disabled:
            self.txt_field.text_widget.configure(state="normal")
        self.txt_field.delete("1.0", tk.END)
        if text:
            self.txt_field.insert("1.0", text)
        if was_disabled:
            self.set_disabled(True)
    #endregion

    def set_disabled(self, disabled: bool) -> None:
        """
        Summary:
            テキスト欄のみ非活性保護へ切り替え、コピーボタンは活性のまま維持します。
        Args:
            disabled: bool - 非活性にする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_copyable_text_field_obj.set_disabled(True)
            # -> None
        """
        self._is_disabled = bool(disabled)
        text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=self._is_disabled)
        self.txt_field.text_widget.configure(
            state="disabled" if self._is_disabled else "normal",
            background=text_bg,
            foreground=text_fg,
        )

    def bind_text_change(self, callback: Callable[[], None]) -> None:
        """
        Summary:
            テキスト欄のフォーカス離脱時（<FocusOut>）に呼ばれる変更通知コールバックを登録します。
        Args:
            callback: Callable[[], None] - 変更通知コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_copyable_text_field_obj.bind_text_change(on_text_changed)
            # -> None
        """
        self.txt_field.text_widget.bind(
            "<FocusOut>",
            functools.partial(self._on_text_focus_out, callback),
            add="+",
        )

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じてテキスト欄の活性／非活性配色を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_copyable_text_field_obj.refresh_theme()
            # -> None
        """
        text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=self._is_disabled)
        self.txt_field.text_widget.configure(background=text_bg, foreground=text_fg)
    #endregion

    #region Private Methods
    def _on_copy_click(self) -> None:
        """
        Summary:
            現在のテキスト内容をクリップボードへコピーします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.copy_to_clipboard(self, self.get_text())

    def _on_text_focus_out(self, callback: Callable[[], None], _event: Any = None) -> None:
        """
        Summary:
            テキスト欄フォーカス喪失時に登録済みコールバックを呼び出します。
        Args:
            callback: Callable[[], None] - 呼び出し対象コールバック。
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        callback()
    #endregion
#endregion
