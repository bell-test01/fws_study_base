"""
Summary:
    2つのテキストを行単位・行内文字単位で左右比較表示する差分ビューアウィジェット。
Description:
    difflib.SequenceMatcher を用いて比較元・比較先のテキストを整列し、
    行番号ガター、共有垂直スクロールバー、同期水平スクロールバーを備えた
    左右2ペイン構成（ttk.PanedWindow）で差分を色分け表示します。
    ライト／ダーク両テーマの切替に対応し、ドラッグ選択および Ctrl+C コピーが可能です。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import difflib
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
#endregion

#region constants
LIGHT_DIFF_COLORS: dict[str, str] = {
    "bg": fws_gui_util_style.LIGHT_PALETTE["input_bg"],
    "fg": fws_gui_util_style.LIGHT_PALETTE["fg"],
    "gutter_bg": fws_gui_util_style.LIGHT_PALETTE["panel_bg"],
    "gutter_fg": fws_gui_util_style.LIGHT_PALETTE["muted_fg"],
    "delete_line_bg": "#ffe6e6",
    "insert_line_bg": "#e6ffec",
    "replace_line_bg": "#fff4cc",
    "delete_char_bg": "#ffb3b3",
    "insert_char_bg": "#a6f3b8",
    "pad_line_bg": "#efefef",
}
"""dict[str, str] - ライトモード用テキスト差分カラーマップ"""

DARK_DIFF_COLORS: dict[str, str] = {
    "bg": fws_gui_util_style.DARK_PALETTE["input_bg"],
    "fg": fws_gui_util_style.DARK_PALETTE["fg"],
    "gutter_bg": fws_gui_util_style.DARK_PALETTE["panel_bg"],
    "gutter_fg": fws_gui_util_style.DARK_PALETTE["muted_fg"],
    "delete_line_bg": "#4b2323",
    "insert_line_bg": "#1f4229",
    "replace_line_bg": "#4a3f1a",
    "delete_char_bg": "#7a2e2e",
    "insert_char_bg": "#2d6a3e",
    "pad_line_bg": "#242426",
}
"""dict[str, str] - ダークモード用テキスト差分カラーマップ"""
#endregion

#region classes
class FwsTextDiff(ttk.Frame):
    """
    Summary:
        左右2ペイン構成の同期スクロール付きテキスト差分比較ウィジェット。
    Description:
        行単位（equal / delete / insert / replace）の整列と行内文字差分強調、
        行番号ガター、縦横スクロール同期、マウスホイール連動、コピー操作、
        およびライト／ダークテーマ追従を提供します。
    Example:
        fws_text_diff_obj = FwsTextDiff(root, left_title="変更前", right_title="変更後")
        fws_text_diff_obj.pack(fill=tk.BOTH, expand=True)
        fws_text_diff_obj.set_texts("line1\nold", "line1\nnew")
        # -> <FwsTextDiff object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        left_title: str = "比較元",
        right_title: str = "比較先",
        style: str = "Border.TFrame",
        padding: Any = 1,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            テキスト差分ウィジェットを生成し、レイアウト構築・イベント登録・テーマ適用を行います。
        Description:
            Border.TFrame および padding=1 を既定スタイルとして適用し、
            内部ウィジェットと再入防止フラグを初期化します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            left_title: str - 左ペイン（比較元）の見出し文字列。既定値は "比較元"。
            right_title: str - 右ペイン（比較先）の見出し文字列。既定値は "比較先"。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 1。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_diff_obj = FwsTextDiff(root, left_title="現在の入力", right_title="DB保存内容")
            # -> <FwsTextDiff object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._paned_diff: ttk.PanedWindow
        """ttk.PanedWindow - 左右ペイン分割コンテナ"""
        self._is_sash_adjusted: bool = False
        """bool - ユーザーが分割位置を手動調整済みかどうか"""
        self._is_syncing_y: bool = False
        """bool - 垂直スクロール同期処理の再入防止ガード"""
        self._is_syncing_x: bool = False
        """bool - 水平スクロール同期処理の再入防止ガード"""
        self._lbl_left_title: ttk.Label
        """ttk.Label - 左ペイン見出しラベル"""
        self._lbl_right_title: ttk.Label
        """ttk.Label - 右ペイン見出しラベル"""
        self._txt_left_lineno: tk.Text
        """tk.Text - 左ペイン行番号ガター"""
        self._txt_left: tk.Text
        """tk.Text - 左ペイン本文テキスト"""
        self._txt_right_lineno: tk.Text
        """tk.Text - 右ペイン行番号ガター"""
        self._txt_right: tk.Text
        """tk.Text - 右ペイン本文テキスト"""
        self._scb_v: ttk.Scrollbar
        """ttk.Scrollbar - 左右共有の垂直スクロールバー"""
        self._scb_left_h: ttk.Scrollbar
        """ttk.Scrollbar - 左ペイン水平スクロールバー"""
        self._scb_right_h: ttk.Scrollbar
        """ttk.Scrollbar - 右ペイン水平スクロールバー"""
        self._diff_summary: dict[str, int] = {
            "equal": 0,
            "delete": 0,
            "insert": 0,
            "replace": 0,
        }
        """dict[str, int] - 直近の差分比較における種別ごとの行数サマリー"""

        self._init_layout(left_title, right_title)
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _init_layout(self, left_title: str, right_title: str) -> None:
        """
        Summary:
            左右2ペインの差分表示領域とスクロールバーを生成・配置します。
        Description:
            水平 PanedWindow と共有垂直スクロールバーを外枠グリッドへ配置し、
            各ペイン内に見出しラベル・行番号ガター・本文 Text・水平スクロールバーを構成します。
        Args:
            left_title: str - 左ペイン見出し文字列。
            right_title: str - 右ペイン見出し文字列。
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._paned_diff = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self._paned_diff.grid(row=0, column=0, sticky=tk.NSEW)

        self._scb_v = ttk.Scrollbar(
            self,
            orient=tk.VERTICAL,
            command=self._on_vscroll_command,
        )
        self._scb_v.grid(row=0, column=1, sticky=tk.NS)

        # 左ペイン
        frm_left: ttk.Frame = ttk.Frame(self._paned_diff)
        frm_left.columnconfigure(1, weight=1)
        frm_left.rowconfigure(1, weight=1)
        self._paned_diff.add(frm_left, weight=1)

        self._lbl_left_title = ttk.Label(
            frm_left,
            text=left_title,
            anchor=tk.W,
            padding=(4, 2),
        )
        self._lbl_left_title.grid(row=0, column=0, columnspan=2, sticky=tk.EW)

        self._txt_left_lineno = tk.Text(
            frm_left,
            width=4,
            wrap=tk.NONE,
            state="disabled",
            takefocus=False,
            relief=tk.FLAT,
            borderwidth=0,
            padx=4,
        )
        self._txt_left_lineno.grid(row=1, column=0, sticky=tk.NS)

        self._txt_left = tk.Text(
            frm_left,
            width=1,
            wrap=tk.NONE,
            state="disabled",
            relief=tk.FLAT,
            borderwidth=0,
            exportselection=True,
        )
        self._txt_left.grid(row=1, column=1, sticky=tk.NSEW)

        self._scb_left_h = ttk.Scrollbar(
            frm_left,
            orient=tk.HORIZONTAL,
            command=self._on_hscroll_command,
        )
        self._scb_left_h.grid(row=2, column=0, columnspan=2, sticky=tk.EW)

        # 右ペイン
        frm_right: ttk.Frame = ttk.Frame(self._paned_diff)
        frm_right.columnconfigure(1, weight=1)
        frm_right.rowconfigure(1, weight=1)
        self._paned_diff.add(frm_right, weight=1)

        self._lbl_right_title = ttk.Label(
            frm_right,
            text=right_title,
            anchor=tk.W,
            padding=(4, 2),
        )
        self._lbl_right_title.grid(row=0, column=0, columnspan=2, sticky=tk.EW)

        self._txt_right_lineno = tk.Text(
            frm_right,
            width=4,
            wrap=tk.NONE,
            state="disabled",
            takefocus=False,
            relief=tk.FLAT,
            borderwidth=0,
            padx=4,
        )
        self._txt_right_lineno.grid(row=1, column=0, sticky=tk.NS)

        self._txt_right = tk.Text(
            frm_right,
            width=1,
            wrap=tk.NONE,
            state="disabled",
            relief=tk.FLAT,
            borderwidth=0,
            exportselection=True,
        )
        self._txt_right.grid(row=1, column=1, sticky=tk.NSEW)

        self._scb_right_h = ttk.Scrollbar(
            frm_right,
            orient=tk.HORIZONTAL,
            command=self._on_hscroll_command,
        )
        self._scb_right_h.grid(row=2, column=0, columnspan=2, sticky=tk.EW)

    def _bind_events(self) -> None:
        """
        Summary:
            スクロール同期・マウスホイール・フォーカス・分割比率調整イベントを登録します。
        Description:
            4つの tk.Text の縦スクロール同期、左右本文の横スクロール同期、
            クリック時フォーカス付与（Ctrl+C コピー用）、および初期50:50分割制御を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._txt_left.configure(
            yscrollcommand=self._on_text_yview_changed,
            xscrollcommand=self._on_text_xview_changed,
        )
        self._txt_right.configure(
            yscrollcommand=self._on_text_yview_changed,
            xscrollcommand=self._on_text_xview_changed,
        )

        text_widgets: tuple[tk.Text, ...] = (
            self._txt_left_lineno,
            self._txt_left,
            self._txt_right_lineno,
            self._txt_right,
        )
        for text_widget in text_widgets:
            text_widget.bind("<MouseWheel>", self._on_mousewheel)
            text_widget.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)

        # state="disabled" のままドラッグ選択と Ctrl+C コピーを有効化するためフォーカスだけ付与
        self._txt_left.bind("<Button-1>", self._on_text_click)
        self._txt_right.bind("<Button-1>", self._on_text_click)

        self._paned_diff.bind("<Configure>", self._on_paned_configure)
        self._paned_diff.bind("<B1-Motion>", self._on_paned_drag)
    #endregion

    #region Public Methods
    def set_titles(self, left_title: str, right_title: str) -> None:
        """
        Summary:
            左右ペインの見出しラベル文字列を更新します。
        Description:
            比較元・比較先ペイン上部のタイトルラベルへ新しい見出しを反映します。
        Args:
            left_title: str - 左ペインの見出し文字列。
            right_title: str - 右ペインの見出し文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_diff_obj.set_titles("画面入力", "DB保存内容")
            # -> None（左右の見出しラベルを更新）
        """
        self._lbl_left_title.configure(text=left_title)
        self._lbl_right_title.configure(text=right_title)

    def set_texts(self, left_text: str, right_text: str) -> None:
        """
        Summary:
            2つのテキストを比較して差分結果を左右ペインへ描画します。
        Description:
            改行コードを LF へ正規化した上で末尾改行の差を保持して行分割し、
            SequenceMatcher による行整列および置換ペア行の行内文字差分タグを付与します。
            描画後は全テキスト領域を disabled 状態に戻し、先頭へスクロールします。
        Args:
            left_text: str - 左ペイン（比較元）のテキスト。
            right_text: str - 右ペイン（比較先）のテキスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_diff_obj.set_texts("a\nb", "a\nc")
            # -> None（差分を色分け描画し、サマリーを更新）
        """
        # 末尾改行の有無の差を失わないよう splitlines() ではなく LF 正規化 + split("\n") を使用
        left_lines: list[str] = (
            []
            if left_text == ""
            else left_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        )
        right_lines: list[str] = (
            []
            if right_text == ""
            else right_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        )

        gutter_digits: int = max(len(str(max(len(left_lines), len(right_lines), 1))), 3)
        gutter_width: int = gutter_digits + 1
        self._txt_left_lineno.configure(width=gutter_width)
        self._txt_right_lineno.configure(width=gutter_width)

        summary: dict[str, int] = {
            "equal": 0,
            "delete": 0,
            "insert": 0,
            "replace": 0,
        }

        text_widgets: tuple[tk.Text, ...] = (
            self._txt_left_lineno,
            self._txt_left,
            self._txt_right_lineno,
            self._txt_right,
        )
        for text_widget in text_widgets:
            text_widget.configure(state="normal")
            text_widget.delete("1.0", tk.END)

        line_matcher: difflib.SequenceMatcher[str] = difflib.SequenceMatcher(
            None,
            left_lines,
            right_lines,
            autojunk=False,
        )
        left_lineno_rows: list[str] = []
        left_text_rows: list[str] = []
        right_lineno_rows: list[str] = []
        right_text_rows: list[str] = []
        row_tags: list[tuple[int, str, str]] = []
        inline_diff_rows: list[tuple[int, str, str]] = []
        display_row: int = 1
        left_lineno: int = 1
        right_lineno: int = 1

        # フェーズ1: 全表示行のテキスト・行タグ・インライン文字差分対象を配列へ収集
        for tag, i1, i2, j1, j2 in line_matcher.get_opcodes():
            if tag == "equal":
                for offset in range(i2 - i1):
                    left_lineno_rows.append(str(left_lineno).rjust(gutter_digits))
                    left_text_rows.append(left_lines[i1 + offset])
                    right_lineno_rows.append(str(right_lineno).rjust(gutter_digits))
                    right_text_rows.append(right_lines[j1 + offset])
                    display_row += 1
                    left_lineno += 1
                    right_lineno += 1
                summary["equal"] += i2 - i1
            elif tag == "delete":
                for offset in range(i2 - i1):
                    left_lineno_rows.append(str(left_lineno).rjust(gutter_digits))
                    left_text_rows.append(left_lines[i1 + offset])
                    right_lineno_rows.append("")
                    right_text_rows.append("")
                    row_tags.append((display_row, "diff_delete", "diff_pad"))
                    display_row += 1
                    left_lineno += 1
                summary["delete"] += i2 - i1
            elif tag == "insert":
                for offset in range(j2 - j1):
                    left_lineno_rows.append("")
                    left_text_rows.append("")
                    right_lineno_rows.append(str(right_lineno).rjust(gutter_digits))
                    right_text_rows.append(right_lines[j1 + offset])
                    row_tags.append((display_row, "diff_pad", "diff_insert"))
                    display_row += 1
                    right_lineno += 1
                summary["insert"] += j2 - j1
            elif tag == "replace":
                left_count: int = i2 - i1
                right_count: int = j2 - j1
                pair_count: int = min(left_count, right_count)

                for offset in range(pair_count):
                    l_line: str = left_lines[i1 + offset]
                    r_line: str = right_lines[j1 + offset]
                    left_lineno_rows.append(str(left_lineno).rjust(gutter_digits))
                    left_text_rows.append(l_line)
                    right_lineno_rows.append(str(right_lineno).rjust(gutter_digits))
                    right_text_rows.append(r_line)
                    if l_line == r_line:
                        summary["equal"] += 1
                    else:
                        row_tags.append((display_row, "diff_replace", "diff_replace"))
                        inline_diff_rows.append((display_row, l_line, r_line))
                        summary["replace"] += 1
                    display_row += 1
                    left_lineno += 1
                    right_lineno += 1

                # 置換ブロックで行数が異なる余剰分は削除行・追加行としてパディング整列
                for offset in range(pair_count, left_count):
                    left_lineno_rows.append(str(left_lineno).rjust(gutter_digits))
                    left_text_rows.append(left_lines[i1 + offset])
                    right_lineno_rows.append("")
                    right_text_rows.append("")
                    row_tags.append((display_row, "diff_delete", "diff_pad"))
                    display_row += 1
                    left_lineno += 1
                summary["delete"] += left_count - pair_count

                for offset in range(pair_count, right_count):
                    left_lineno_rows.append("")
                    left_text_rows.append("")
                    right_lineno_rows.append(str(right_lineno).rjust(gutter_digits))
                    right_text_rows.append(right_lines[j1 + offset])
                    row_tags.append((display_row, "diff_pad", "diff_insert"))
                    display_row += 1
                    right_lineno += 1
                summary["insert"] += right_count - pair_count

        # フェーズ2: 全行一括挿入後にタグ付与することで、tk.Text 末尾の番兵改行を介した次行へのタグ継承・ハイライト漏れを防止する
        self._txt_left_lineno.insert("1.0", "\n".join(left_lineno_rows))
        self._txt_left.insert("1.0", "\n".join(left_text_rows))
        self._txt_right_lineno.insert("1.0", "\n".join(right_lineno_rows))
        self._txt_right.insert("1.0", "\n".join(right_text_rows))

        for row, left_tag, right_tag in row_tags:
            row_start: str = f"{row}.0"
            row_end: str = f"{row}.end+1c"
            self._txt_left.tag_add(left_tag, row_start, row_end)
            if left_tag == "diff_pad":
                self._txt_left_lineno.tag_add("diff_pad", row_start, row_end)
            self._txt_right.tag_add(right_tag, row_start, row_end)
            if right_tag == "diff_pad":
                self._txt_right_lineno.tag_add("diff_pad", row_start, row_end)

        for row, l_line, r_line in inline_diff_rows:
            self._apply_inline_char_diff(row, l_line, r_line)

        self._diff_summary = summary

        for text_widget in text_widgets:
            text_widget.configure(state="disabled")

        self._reset_scroll_position()

    def clear(self) -> None:
        """
        Summary:
            左右ペインの差分表示内容とサマリーをクリアします。
        Description:
            左右双方へ空文字列を設定し、表示・行番号ガター・サマリー・スクロール位置を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_diff_obj.clear()
            # -> None（差分表示とサマリーを初期化）
        """
        self.set_texts("", "")

    def get_diff_summary(self) -> dict[str, int]:
        """
        Summary:
            直近の差分比較における種別ごとの行数サマリーを取得します。
        Description:
            equal / delete / insert / replace をキーとする件数辞書のコピーを返却します。
        Args:
            なし
        Returns:
            dict[str, int] - 差分種別ごとの行数辞書（コピー）。
        Example:
            summary = fws_text_diff_obj.get_diff_summary()
            print(summary)
            # -> {'equal': 1, 'delete': 0, 'insert': 0, 'replace': 1}
        """
        return dict(self._diff_summary)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて背景色・文字色・ガター色・差分タグ色を再適用します。
        Description:
            fws_gui_util_style.is_dark_mode() に従い、本文とガターの通常コントラスト配色、
            選択配色、および全6種類の差分強調タグの背景色を更新します。
            apply_widget_theme() / apply_color_mode() 実行時に子孫走査後へ自動連動し、disabled テキストの低コントラスト上書きを防ぎます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_diff_obj.refresh_theme()
            # -> None（現在テーマの差分配色を適用）
        """
        is_dark: bool = fws_gui_util_style.is_dark_mode()
        colors: dict[str, str] = DARK_DIFF_COLORS if is_dark else LIGHT_DIFF_COLORS
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE if is_dark else fws_gui_util_style.LIGHT_PALETTE
        )

        for gutter_widget in (self._txt_left_lineno, self._txt_right_lineno):
            gutter_widget.configure(
                background=colors["gutter_bg"],
                foreground=colors["gutter_fg"],
                selectbackground=colors["gutter_bg"],
                selectforeground=colors["gutter_fg"],
            )
            gutter_widget.tag_configure("diff_pad", background=colors["pad_line_bg"])

        for body_widget in (self._txt_left, self._txt_right):
            body_widget.configure(
                background=colors["bg"],
                foreground=colors["fg"],
                insertbackground=colors["fg"],
                selectbackground=palette["select_bg"],
                selectforeground=palette["select_fg"],
            )
            body_widget.tag_configure("diff_delete", background=colors["delete_line_bg"])
            body_widget.tag_configure("diff_insert", background=colors["insert_line_bg"])
            body_widget.tag_configure("diff_replace", background=colors["replace_line_bg"])
            body_widget.tag_configure("diff_pad", background=colors["pad_line_bg"])
            body_widget.tag_configure("diff_delete_char", background=colors["delete_char_bg"])
            body_widget.tag_configure("diff_insert_char", background=colors["insert_char_bg"])
            # 行タグより文字差分タグ、さらに選択範囲タグを前面に出して視認性を維持
            body_widget.tag_raise("diff_delete_char")
            body_widget.tag_raise("diff_insert_char")
            body_widget.tag_raise("sel")
    #endregion

    #region Private Methods
    def _get_primary_xview(self) -> tuple[float, float]:
        """
        Summary:
            左右本文テキストのうち、より長い行を持つ側の水平表示範囲を返却します。
        Description:
            左右の xview() から可視比率 (last - first) を比較し、
            可視比率が小さい方（水平スクロール幅が大きい方）の範囲タプルを採用します。
        Args:
            なし
        Returns:
            tuple[float, float] - 基準側の水平表示範囲 (first, last)。
        """
        left_range: tuple[float, float] = self._txt_left.xview()
        right_range: tuple[float, float] = self._txt_right.xview()
        left_span: float = left_range[1] - left_range[0]
        right_span: float = right_range[1] - right_range[0]
        return right_range if right_span < left_span else left_range

    def _apply_inline_char_diff(
        self,
        display_row: int,
        left_line: str,
        right_line: str,
    ) -> None:
        """
        Summary:
            置換ペア行内の変更文字箇所へインライン強調タグを付与します。
        Description:
            SequenceMatcher で左行・右行の文字単位差分を算出し、
            delete / replace の左箇所へ diff_delete_char、insert / replace の右箇所へ
            diff_insert_char タグを適用します。
        Args:
            display_row: int - 1始まりの表示行番号。
            left_line: str - 左ペイン側の行文字列。
            right_line: str - 右ペイン側の行文字列。
        Returns:
            None - 戻り値なし。
        """
        char_matcher: difflib.SequenceMatcher[str] = difflib.SequenceMatcher(
            None,
            left_line,
            right_line,
            autojunk=False,
        )
        for c_tag, c_i1, c_i2, c_j1, c_j2 in char_matcher.get_opcodes():
            if c_tag in ("delete", "replace") and c_i2 > c_i1:
                self._txt_left.tag_add(
                    "diff_delete_char",
                    f"{display_row}.{c_i1}",
                    f"{display_row}.{c_i2}",
                )
            if c_tag in ("insert", "replace") and c_j2 > c_j1:
                self._txt_right.tag_add(
                    "diff_insert_char",
                    f"{display_row}.{c_j1}",
                    f"{display_row}.{c_j2}",
                )

    def _reset_scroll_position(self) -> None:
        """
        Summary:
            すべてのテキスト領域とスクロールバーを先頭位置へ戻します。
        Description:
            再入防止ガード付きで縦横スクロール位置を 0.0 へリセットし、
            スクロールバー表示も同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._is_syncing_y = True
        try:
            for text_widget in (
                self._txt_left_lineno,
                self._txt_left,
                self._txt_right_lineno,
                self._txt_right,
            ):
                text_widget.yview_moveto(0.0)
            self._scb_v.set(*self._txt_left.yview())
        finally:
            self._is_syncing_y = False

        self._is_syncing_x = True
        try:
            self._txt_left.xview_moveto(0.0)
            self._txt_right.xview_moveto(0.0)
            x_range: tuple[float, float] = self._get_primary_xview()
            self._scb_left_h.set(*x_range)
            self._scb_right_h.set(*x_range)
        finally:
            self._is_syncing_x = False

    def _on_vscroll_command(self, *args: Any) -> None:
        """
        Summary:
            共有垂直スクロールバー操作時に全4テキスト領域を同期スクロールします。
        Description:
            再入防止ガードを保持した状態で左右本文・左右ガターの yview を更新します。
        Args:
            *args: Any - ttk.Scrollbar から渡される yview 引数。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_y:
            return
        self._is_syncing_y = True
        try:
            for text_widget in (
                self._txt_left_lineno,
                self._txt_left,
                self._txt_right_lineno,
                self._txt_right,
            ):
                text_widget.yview(*args)
            self._scb_v.set(*self._txt_left.yview())
        finally:
            self._is_syncing_y = False

    def _on_text_yview_changed(self, first: str, last: str) -> None:
        """
        Summary:
            本文テキストの縦表示位置変更を他テキスト領域と垂直スクロールバーへ伝播します。
        Description:
            再入防止ガードで無限ループを防ぎ、全4テキスト領域と共有垂直スクロールバーを同期します。
        Args:
            first: str - 表示先頭位置（0.0〜1.0）。
            last: str - 表示末尾位置（0.0〜1.0）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_y:
            return
        self._is_syncing_y = True
        try:
            self._scb_v.set(first, last)
            target_pos: float = float(first)
            for text_widget in (
                self._txt_left_lineno,
                self._txt_left,
                self._txt_right_lineno,
                self._txt_right,
            ):
                text_widget.yview_moveto(target_pos)
        finally:
            self._is_syncing_y = False

    def _on_hscroll_command(self, *args: Any) -> None:
        """
        Summary:
            水平スクロールバー操作時に左右本文テキストを同期スクロールします。
        Description:
            再入防止ガードを保持した状態で左右本文と両水平スクロールバーを更新します。
        Args:
            *args: Any - ttk.Scrollbar から渡される xview 引数。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_x:
            return
        self._is_syncing_x = True
        try:
            self._txt_left.xview(*args)
            self._txt_right.xview(*args)
            x_range: tuple[float, float] = self._get_primary_xview()
            self._scb_left_h.set(*x_range)
            self._scb_right_h.set(*x_range)
        finally:
            self._is_syncing_x = False

    def _on_text_xview_changed(self, first: str, last: str) -> None:
        """
        Summary:
            本文テキストの横表示位置変更を反対側テキストと両水平スクロールバーへ伝播します。
        Description:
            再入防止ガードで無限ループを防ぎ、左右本文と両水平スクロールバーを同期します。
        Args:
            first: str - 表示左端位置（0.0〜1.0）。
            last: str - 表示右端位置（0.0〜1.0）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_x:
            return
        self._is_syncing_x = True
        try:
            target_pos: float = float(first)
            self._txt_left.xview_moveto(target_pos)
            self._txt_right.xview_moveto(target_pos)
            x_range: tuple[float, float] = self._get_primary_xview()
            self._scb_left_h.set(*x_range)
            self._scb_right_h.set(*x_range)
        finally:
            self._is_syncing_x = False

    def _on_mousewheel(self, event: Any) -> str:
        """
        Summary:
            マウスホイール操作で4テキスト領域を同時縦スクロールします。
        Description:
            Windows の delta 符号からスクロール方向を決定し、全テキストと垂直スクロールバーを同期します。
        Args:
            event: Any - Tkinter の MouseWheel イベント。
        Returns:
            str - 既定スクロールの二重実行を抑止するため "break" を返却。
        """
        if self._is_syncing_y or event.delta == 0:
            return "break"
        units: int = -1 if event.delta > 0 else 1
        self._is_syncing_y = True
        try:
            for text_widget in (
                self._txt_left_lineno,
                self._txt_left,
                self._txt_right_lineno,
                self._txt_right,
            ):
                text_widget.yview_scroll(units, "units")
            self._scb_v.set(*self._txt_left.yview())
        finally:
            self._is_syncing_y = False
        return "break"

    def _on_shift_mousewheel(self, event: Any) -> str:
        """
        Summary:
            Shift+マウスホイール操作で左右本文テキストを同時横スクロールします。
        Description:
            Windows の delta 符号から横スクロール方向を決定し、左右本文と水平スクロールバーを同期します。
        Args:
            event: Any - Tkinter の Shift-MouseWheel イベント。
        Returns:
            str - 既定スクロールの二重実行を抑止するため "break" を返却。
        """
        if self._is_syncing_x or event.delta == 0:
            return "break"
        units: int = -1 if event.delta > 0 else 1
        self._is_syncing_x = True
        try:
            self._txt_left.xview_scroll(units, "units")
            self._txt_right.xview_scroll(units, "units")
            x_range: tuple[float, float] = self._get_primary_xview()
            self._scb_left_h.set(*x_range)
            self._scb_right_h.set(*x_range)
        finally:
            self._is_syncing_x = False
        return "break"

    def _on_text_click(self, event: Any) -> None:
        """
        Summary:
            本文テキストクリック時にフォーカスを付与し、コピー操作を可能にします。
        Description:
            ドラッグ選択を阻害しないよう戻り値は None とします。
        Args:
            event: Any - Tkinter の Button-1 イベント。
        Returns:
            None - 戻り値なし。
        """
        event.widget.focus_set()

    def _on_paned_configure(self, event: Any) -> None:
        """
        Summary:
            手動調整前の PanedWindow リサイズ時にサッシュを中央50:50へ合わせます。
        Description:
            ユーザーが一度でもサッシュをドラッグした後は自動中央揃えを行いません。
        Args:
            event: Any - Tkinter の Configure イベント。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_sash_adjusted and event.width > 1:
            self._paned_diff.sashpos(0, event.width // 2)

    def _on_paned_drag(self, _event: Any) -> None:
        """
        Summary:
            PanedWindow の手動サッシュドラッグを検知して自動中央揃えを停止します。
        Description:
            以降の Configure イベントで手動調整済み比率を維持するためのフラグを立てます。
        Args:
            _event: Any - Tkinter の B1-Motion イベント。
        Returns:
            None - 戻り値なし。
        """
        self._is_sash_adjusted = True
    #endregion
#endregion
