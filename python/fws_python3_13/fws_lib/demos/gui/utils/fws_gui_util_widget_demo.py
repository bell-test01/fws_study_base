"""
Summary:
    fws_gui_util_widget 単体動作確認デモモジュール。
Description:
    insert_text_at_cursor / scroll_to_bottom / get_all_text / clear_text_widget /
    set_state / update_combobox / insert_treeview_items / get_treeview_selected_items /
    clear_treeview / has_focus / enable_mousewheel_scroll_chain /
    copy_to_clipboard / get_from_clipboard の動作を確認する
    デモUIを構築します（グローバルイベント設定はボタン押下時のみ実行）。
Attachment:
    なし
Version:
    2.4.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_widget


def _on_insert_text_click(
    txt_sample: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        カーソル位置へのテキスト挿入と末尾スクロールを実行します。
    Description:
        insert_text_at_cursor と scroll_to_bottom を呼び出してテキスト末尾へスクロールします。
    Args:
        txt_sample: tk.Text - 操作対象のテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_widget.insert_text_at_cursor(txt_sample, "\n[挿入テキスト]")
    fws_gui_util_widget.scroll_to_bottom(txt_sample)
    log_callback("fws_gui_util_widget", "insert_text_at_cursor / scroll_to_bottom 実行")


def _on_get_text_click(
    txt_sample: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_all_text() で全テキストを取得して文字数をログ出力します。
    Description:
        対象テキストウィジェット内の全文字列を取得し、文字数カウントをイベントログへ記録します。
    Args:
        txt_sample: tk.Text - 取得対象のテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text_body: str = fws_gui_util_widget.get_all_text(txt_sample)
    log_callback("fws_gui_util_widget", f"get_all_text(): {len(text_body)} 文字")


def _on_clear_text_click(
    txt_sample: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        clear_text_widget() でテキスト内容を全消去します。
    Description:
        対象テキストウィジェット内の文字列をすべて削除し、実行ログを記録します。
    Args:
        txt_sample: tk.Text - 消去対象のテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_widget.clear_text_widget(txt_sample)
    log_callback("fws_gui_util_widget", "clear_text_widget() 実行")


def _on_toggle_entry_state_click(
    var_enabled: tk.BooleanVar,
    ent_target: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_state() で対象 Entry の活性/非活性状態を切り替えます。
    Description:
        チェックボタンの真偽値に応じて Entry の状態を normal / disabled へ切り替えます。
    Args:
        var_enabled: tk.BooleanVar - 活性状態保持変数。
        ent_target: ttk.Entry - 状態変更対象の Entry ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    is_enabled: bool = bool(var_enabled.get())
    fws_gui_util_widget.set_state(ent_target, is_enabled)
    log_callback("fws_gui_util_widget", f"set_state(ent_target, {is_enabled}) 実行")


def _on_check_focus_click(
    ent_target: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        has_focus() で対象 Entry にフォーカスがあるか判定します。
    Description:
        対象 Entry が現在入力フォーカスを保持しているかを判定し、結果をイベントログへ出力します。
    Args:
        ent_target: ttk.Entry - フォーカス判定対象の Entry ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    focused: bool = fws_gui_util_widget.has_focus(ent_target)
    log_callback("fws_gui_util_widget", f"has_focus(ent_target) -> {focused}")


def _on_update_combobox_click(
    cmb_sample: ttk.Combobox,
    counter_state: dict[str, int],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        update_combobox() でコンボボックスの選択肢リストを差し替えます。
    Description:
        連番カウンタを更新して新しい候補リストを生成し、コンボボックスへ反映します。
    Args:
        cmb_sample: ttk.Combobox - 更新対象のコンボボックス。
        counter_state: dict[str, int] - 選択肢セット番号管理辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    counter_state["set_no"] += 1
    set_no: int = counter_state["set_no"]
    values: list[str] = [f"セット{set_no}-A", f"セット{set_no}-B", f"セット{set_no}-C"]
    fws_gui_util_widget.update_combobox(cmb_sample, values)
    cmb_sample.set(values[0])
    log_callback("fws_gui_util_widget", f"update_combobox() 更新: {values}")


def _on_insert_tree_click(
    trv_sample: ttk.Treeview,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        insert_treeview_items() でサンプル行を一括挿入します。
    Description:
        複数行のサンプルデータリストを Treeview 末尾へ一括追加し、ログへ記録します。
    Args:
        trv_sample: ttk.Treeview - 行追加対象の Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    items: list[list[Any]] = [
        ["W01", "Widget A", "有効"],
        ["W02", "Widget B", "待機"],
        ["W03", "Widget C", "完了"],
    ]
    fws_gui_util_widget.insert_treeview_items(trv_sample, items)
    log_callback("fws_gui_util_widget", f"insert_treeview_items(): {len(items)} 行追加")


def _on_get_tree_selected_click(
    trv_sample: ttk.Treeview,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_treeview_selected_items() で選択行情報を取得してログ出力します。
    Description:
        Treeview 上で選択中の各アイテム辞書リストを取得し、イベントログへ出力します。
    Args:
        trv_sample: ttk.Treeview - 選択状態取得対象の Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected: list[dict[Any, Any]] = fws_gui_util_widget.get_treeview_selected_items(
        trv_sample
    )
    log_callback("fws_gui_util_widget", f"get_treeview_selected_items(): {selected}")


def _on_clear_tree_click(
    trv_sample: ttk.Treeview,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        clear_treeview() で Treeview の全行を削除します。
    Description:
        Treeview 内の全子アイテムを削除し、実行ログを記録します。
    Args:
        trv_sample: ttk.Treeview - 全行削除対象の Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_widget.clear_treeview(trv_sample)
    log_callback("fws_gui_util_widget", "clear_treeview() 実行")


def _on_enable_scroll_chain_click(
    frm_root: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ボタン押下時のみ enable_mousewheel_scroll_chain を有効化します。
    Description:
        トップレベルウィンドウを対象にマウスホイール連動スクロールを設定し、ログへ記録します。
    Args:
        frm_root: ttk.Frame - デモルートフレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_widget.enable_mousewheel_scroll_chain(frm_root.winfo_toplevel())
    log_callback(
        "fws_gui_util_widget",
        "enable_mousewheel_scroll_chain() をトップレベルウィンドウへ適用しました",
    )


def _on_copy_clipboard_click(
    ent_clipboard: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        copy_to_clipboard() で入力欄の文字列をクリップボードへコピーします。
    Description:
        クリップボード入力用 Entry の文字列を取得してクリップボードへ設定し、ログへ記録します。
    Args:
        ent_clipboard: ttk.Entry - コピー元文字列の入力欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text: str = ent_clipboard.get()
    fws_gui_util_widget.copy_to_clipboard(ent_clipboard, text)
    log_callback("fws_gui_util_widget", f"copy_to_clipboard(): {text!r}")


def _on_get_clipboard_click(
    ent_clipboard: ttk.Entry,
    lbl_clipboard_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_from_clipboard() でクリップボードの文字列を取得し結果ラベルへ表示します。
    Description:
        現在のクリップボード文字列を取得して結果ラベルを更新し、イベントログへ記録します。
    Args:
        ent_clipboard: ttk.Entry - クリップボード操作の基準となるウィジェット。
        lbl_clipboard_result: ttk.Label - 取得結果表示用ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    clip_text: str = fws_gui_util_widget.get_from_clipboard(ent_clipboard)
    display: str = clip_text if clip_text else "(空)"
    lbl_clipboard_result.configure(text=f"取得結果: {display}")
    log_callback("fws_gui_util_widget", f"get_from_clipboard() -> {clip_text!r}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_widget の単体動作確認ステージを構築します。
    Description:
        Text / Entry / Combobox / Treeview 向けの各操作ヘルパーおよび
        ボタン限定でのホイール連動有効化を確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(2, weight=1)

    frm_top: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="Text / Entry / Combobox 操作", padding=6
    )
    frm_top.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)
    frm_top.columnconfigure(0, weight=1)

    frm_text_btns: ttk.Frame = ttk.Frame(frm_top)
    frm_text_btns.grid(row=0, column=0, pady=(0, 4), sticky=tk.W)

    txt_sample: tk.Text = tk.Text(
        frm_top, height=4, font=("Consolas", 9), undo=True
    )
    txt_sample.insert("1.0", "fws_gui_util_widget 動作確認テキスト\n行2\n行3")
    txt_sample.grid(row=1, column=0, pady=(0, 6), sticky=tk.EW)

    frm_entry_row: ttk.Frame = ttk.Frame(frm_top)
    frm_entry_row.grid(row=2, column=0, sticky=tk.EW)

    ent_target: ttk.Entry = ttk.Entry(frm_entry_row, width=24)
    ent_target.insert(0, "状態・フォーカス確認用Entry")
    ent_target.pack(side=tk.LEFT, padx=(0, 6))

    var_enabled: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_enabled: ttk.Checkbutton = ttk.Checkbutton(
        frm_entry_row,
        text="活性 (set_state)",
        variable=var_enabled,
        command=partial(
            _on_toggle_entry_state_click, var_enabled, ent_target, log_callback
        ),
    )
    chk_enabled.pack(side=tk.LEFT, padx=(0, 6))

    btn_focus: ttk.Button = ttk.Button(
        frm_entry_row,
        text="フォーカス判定 (has_focus)",
        command=partial(_on_check_focus_click, ent_target, log_callback),
    )
    btn_focus.pack(side=tk.LEFT, padx=(0, 10))

    cmb_sample: ttk.Combobox = ttk.Combobox(
        frm_entry_row, state="readonly", values=("初期A", "初期B"), width=14
    )
    cmb_sample.set("初期A")
    cmb_sample.pack(side=tk.LEFT, padx=(0, 6))

    counter_state: dict[str, int] = {"set_no": 0}
    btn_cmb: ttk.Button = ttk.Button(
        frm_entry_row,
        text="選択肢更新",
        command=partial(
            _on_update_combobox_click, cmb_sample, counter_state, log_callback
        ),
    )
    btn_cmb.pack(side=tk.LEFT)

    btn_insert_txt: ttk.Button = ttk.Button(
        frm_text_btns,
        text="カーソル位置挿入+末尾スクロール",
        command=partial(_on_insert_text_click, txt_sample, log_callback),
    )
    btn_insert_txt.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_txt: ttk.Button = ttk.Button(
        frm_text_btns,
        text="全テキスト取得",
        command=partial(_on_get_text_click, txt_sample, log_callback),
    )
    btn_get_txt.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear_txt: ttk.Button = ttk.Button(
        frm_text_btns,
        text="テキスト消去",
        command=partial(_on_clear_text_click, txt_sample, log_callback),
    )
    btn_clear_txt.pack(side=tk.LEFT, padx=(0, 6))

    btn_scroll_chain: ttk.Button = ttk.Button(
        frm_text_btns,
        text="ホイール連動有効化 (scroll_chain)",
        command=partial(_on_enable_scroll_chain_click, frm_root, log_callback),
    )
    btn_scroll_chain.pack(side=tk.LEFT)

    frm_clipboard: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="クリップボード操作 (copy_to_clipboard / get_from_clipboard)", padding=6
    )
    frm_clipboard.grid(row=1, column=0, pady=(0, 8), sticky=tk.EW)
    frm_clipboard.columnconfigure(0, weight=1)

    frm_clip_row: ttk.Frame = ttk.Frame(frm_clipboard)
    frm_clip_row.grid(row=0, column=0, pady=(0, 4), sticky=tk.EW)
    frm_clip_row.columnconfigure(0, weight=1)

    ent_clipboard: ttk.Entry = ttk.Entry(frm_clip_row)
    ent_clipboard.insert(0, "クリップボード連携テスト文字列")
    ent_clipboard.grid(row=0, column=0, padx=(0, 6), sticky=tk.EW)

    lbl_clipboard_result: ttk.Label = ttk.Label(frm_clipboard, text="取得結果: 未取得")
    lbl_clipboard_result.grid(row=1, column=0, sticky=tk.W)

    btn_copy_clip: ttk.Button = ttk.Button(
        frm_clip_row,
        text="コピー (copy_to_clipboard)",
        command=partial(_on_copy_clipboard_click, ent_clipboard, log_callback),
    )
    btn_copy_clip.grid(row=0, column=1, padx=(0, 6))

    btn_get_clip: ttk.Button = ttk.Button(
        frm_clip_row,
        text="取得 (get_from_clipboard)",
        command=partial(
            _on_get_clipboard_click,
            ent_clipboard,
            lbl_clipboard_result,
            log_callback,
        ),
    )
    btn_get_clip.grid(row=0, column=2)

    frm_tree_box: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="Treeview 操作ヘルパー", padding=6
    )
    frm_tree_box.grid(row=2, column=0, sticky=tk.NSEW)
    frm_tree_box.columnconfigure(0, weight=1)
    frm_tree_box.rowconfigure(1, weight=1)

    frm_tree_btns: ttk.Frame = ttk.Frame(frm_tree_box)
    frm_tree_btns.grid(row=0, column=0, pady=(0, 4), sticky=tk.W)

    trv_sample: ttk.Treeview = ttk.Treeview(
        frm_tree_box, columns=("id", "name", "status"), show="headings", height=5
    )
    trv_sample.heading("id", text="ID")
    trv_sample.heading("name", text="名称")
    trv_sample.heading("status", text="状態")
    trv_sample.column("id", width=80, anchor=tk.CENTER)
    trv_sample.column("name", width=180)
    trv_sample.column("status", width=100, anchor=tk.CENTER)
    trv_sample.grid(row=1, column=0, sticky=tk.NSEW)

    fws_gui_util_widget.insert_treeview_items(
        trv_sample, [["W00", "初期サンプル行", "準備完了"]]
    )

    btn_insert_tree: ttk.Button = ttk.Button(
        frm_tree_btns,
        text="行一括追加 (insert_treeview_items)",
        command=partial(_on_insert_tree_click, trv_sample, log_callback),
    )
    btn_insert_tree.pack(side=tk.LEFT, padx=(0, 6))

    btn_selected_tree: ttk.Button = ttk.Button(
        frm_tree_btns,
        text="選択行取得 (get_treeview_selected_items)",
        command=partial(_on_get_tree_selected_click, trv_sample, log_callback),
    )
    btn_selected_tree.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear_tree: ttk.Button = ttk.Button(
        frm_tree_btns,
        text="全削除 (clear_treeview)",
        command=partial(_on_clear_tree_click, trv_sample, log_callback),
    )
    btn_clear_tree.pack(side=tk.LEFT)
