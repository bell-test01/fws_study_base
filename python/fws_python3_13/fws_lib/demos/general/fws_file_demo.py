"""
Summary:
    fws_file 単体動作確認デモモジュール。
Description:
    ワークスペースの実ファイルには一切触れず、tempfile.TemporaryDirectory 配下の
    隔離サンドボックス内でのみ作成・読込・アトミック書き込み・コピー・タイムスタンプ付きコピー・移動・
    ファイル名無害化・重複回避パス生成・バイトサイズ整形・ディレクトリ探索を安全に確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_file


def _refresh_sandbox_tree(sandbox_root: Path, lst_entries: tk.Listbox) -> None:
    """
    Summary:
        隔離サンドボックス配下の全ディレクトリ・ファイル一覧を更新します。
    Description:
        サンドボックスルート配下を再帰走査し、[DIR]/[FILE] プレフィックス付きで Listbox を更新します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
    Returns:
        None - 戻り値なし。
    """
    lst_entries.delete(0, tk.END)
    if not fws_file.is_dir(sandbox_root):
        return
    entry: Path
    for entry in sorted(sandbox_root.rglob("*")):
        rel_str: str = entry.relative_to(sandbox_root).as_posix()
        prefix: str = "[DIR]  " if fws_file.is_dir(entry) else "[FILE] "
        lst_entries.insert(tk.END, f"{prefix}{rel_str}")


def _seed_sandbox(sandbox_root: Path) -> None:
    """
    Summary:
        サンドボックス内に探索・操作確認用の初期フォルダとファイルを作成します。
    Description:
        create_dir / write_text_all / create_empty_file を用いて初期サンプル階層を生成します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
    Returns:
        None - 戻り値なし。
    """
    notes_dir: Path = sandbox_root / "alpha_project" / "notes_2026"
    backup_dir: Path = sandbox_root / "beta_archive"
    fws_file.create_dir(notes_dir)
    fws_file.create_dir(backup_dir)
    fws_file.write_text_all(
        sandbox_root / "sample.txt",
        "fws_file サンドボックス初期テキスト\n2行目サンプル",
    )
    fws_file.create_empty_file(notes_dir / "empty_memo.txt")


def _on_write_read_click(
    sandbox_root: Path,
    ent_filename: ttk.Entry,
    txt_preview: tk.Text,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力ファイル名へテキストを書き込み、read_text_all で読み戻して表示します。
    Description:
        サンドボックス配下の指定ファイルへテキストを書き込み、読み戻し文字数と一覧を更新します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        ent_filename: ttk.Entry - 操作対象ファイル名入力欄。
        txt_preview: tk.Text - テキスト編集・プレビュー欄。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_name: str = fws_file.get_file_name(
        fws_file.string_to_path(ent_filename.get() or "demo_note.txt")
    )
    target_path: Path = sandbox_root / (raw_name or "demo_note.txt")
    body: str = txt_preview.get("1.0", "end-1c")
    fws_file.write_text_all(target_path, body)
    read_back: str = fws_file.read_text_all(target_path)
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    log_callback(
        "fws_file",
        f"write/read_text_all 完了: {target_path.name} ({len(read_back)} 文字)",
    )


def _on_atomic_write_click(
    sandbox_root: Path,
    ent_filename: ttk.Entry,
    txt_preview: tk.Text,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        open_atomic_write を用いて隔離サンドボックス内へアトミック書き込みを行います。
    Description:
        未作成サブディレクトリ atomic_check 配下へテキストを書き込み、
        読み戻し文字数とサンドボックス一覧を更新して .tmp が残らないことを確認します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        ent_filename: ttk.Entry - 操作対象ファイル名入力欄。
        txt_preview: tk.Text - テキスト編集・プレビュー欄。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_name: str = fws_file.get_file_name(
        fws_file.string_to_path(ent_filename.get() or "atomic_note.txt")
    )
    target_path: Path = sandbox_root / "atomic_check" / (raw_name or "atomic_note.txt")
    body: str = txt_preview.get("1.0", "end-1c")
    with fws_file.open_atomic_write(target_path) as tmp_file:
        tmp_file.write(body)
    read_back: str = fws_file.read_text_all(target_path)
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    rel_path_str: str = target_path.relative_to(sandbox_root).as_posix()
    log_callback(
        "fws_file",
        f"open_atomic_write() 完了: {rel_path_str} ({len(read_back)} 文字)",
    )


def _on_copy_click(
    sandbox_root: Path,
    ent_filename: ttk.Entry,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        対象ファイルを beta_archive フォルダへ copy_file で複製します。
    Description:
        サンドボックス内の指定ファイルが存在する場合に beta_archive 配下へコピーし一覧を更新します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        ent_filename: ttk.Entry - 操作対象ファイル名入力欄。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_name: str = fws_file.get_file_name(
        fws_file.string_to_path(ent_filename.get() or "sample.txt")
    )
    src_path: Path = sandbox_root / raw_name
    if not fws_file.is_file(src_path):
        log_callback("fws_file", f"コピー元が見つかりません: {src_path.name}")
        return
    dst_path: Path = sandbox_root / "beta_archive" / f"copy_{src_path.name}"
    fws_file.copy_file(src_path, dst_path)
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    log_callback("fws_file", f"copy_file() 完了: {dst_path.relative_to(sandbox_root)}")


def _on_move_click(
    sandbox_root: Path,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時ファイルを alpha_project 配下へ move_file で移動します。
    Description:
        サンドボックスルートにテストファイルを作成し、alpha_project へ移動して一覧を更新します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    src_path: Path = sandbox_root / "move_source.txt"
    fws_file.write_text_all(src_path, "移動テスト用ファイル")
    dst_path: Path = sandbox_root / "alpha_project" / "moved_target.txt"
    fws_file.move_file(src_path, dst_path)
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    log_callback("fws_file", f"move_file() 完了: {dst_path.relative_to(sandbox_root)}")


def _on_search_dirs_click(
    sandbox_root: Path,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        search_dirs_by_keyword と find_first_dir_by_path_segments を実行します。
    Description:
        サンドボックス内の階層ディレクトリをキーワードおよびセグメント列で探索し、結果をプレビュー表示します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        txt_preview: tk.Text - 探索結果表示用テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    found_dirs: list[Path] = fws_file.search_dirs_by_keyword(
        sandbox_root, r"alpha*\notes*", max_depth=2
    )
    first_dir: Path | None = fws_file.find_first_dir_by_path_segments(
        sandbox_root, ["alpha", "notes"]
    )
    lines: list[str] = [
        f"search_dirs_by_keyword('alpha*\\\\notes*'): {[p.name for p in found_dirs]}",
        f"find_first_dir_by_path_segments(['alpha', 'notes']): {first_dir.name if first_dir else None}",
        f"get_absolute_path(sandbox_root): {fws_file.get_absolute_path(sandbox_root)}",
    ]
    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", "\n".join(lines))
    log_callback("fws_file", f"ディレクトリ探索完了: {len(found_dirs)} 件一致")


def _on_copy_timestamp_click(
    sandbox_root: Path,
    ent_filename: ttk.Entry,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        対象ファイルを未作成ディレクトリ tmp_copies へタイムスタンプ付きで複製します。
    Description:
        copy_file_with_timestamp() を用いて未作成の tmp_copies ディレクトリを自動生成しつつ
        タイムスタンプ付きコピーを作成し、サンドボックス一覧とログを更新します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        ent_filename: ttk.Entry - 操作対象ファイル名入力欄。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_name: str = fws_file.get_file_name(
        fws_file.string_to_path(ent_filename.get() or "sample.txt")
    )
    src_path: Path = sandbox_root / raw_name
    if not fws_file.is_file(src_path):
        log_callback("fws_file", f"コピー元が見つかりません: {src_path.name}")
        return
    dest_path: Path = fws_file.copy_file_with_timestamp(
        src_path, sandbox_root / "tmp_copies"
    )
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    log_callback(
        "fws_file",
        f"copy_file_with_timestamp() 完了: {dest_path.relative_to(sandbox_root)}",
    )


def _on_sanitize_filename_click(
    ent_filename: ttk.Entry,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力ファイル名および代表テストケースに対して sanitize_filename を実行します。
    Description:
        入力欄の文字列と禁止記号・Windows予約語を含む代表テストケースを無害化し、
        変換前後の比較結果をプレビュー欄とイベントログへ出力します。
    Args:
        ent_filename: ttk.Entry - 対象ファイル名入力欄。
        txt_preview: tk.Text - 変換結果表示用テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    test_cases: list[str] = [
        ent_filename.get(),
        "a:b/c?.txt ",
        "CON.txt",
        "nul",
        "CON .txt",
        "",
        "... ",
    ]
    lines: list[str] = ["[sanitize_filename 変換結果]"]
    for case in test_cases:
        sanitized: str = fws_file.sanitize_filename(case)
        lines.append(f"{case!r} -> {sanitized!r}")

    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", "\n".join(lines))
    log_callback(
        "fws_file",
        f"sanitize_filename() 完了: 入力 {ent_filename.get()!r} -> {fws_file.sanitize_filename(ent_filename.get())!r}",
    )


def _on_make_unique_path_click(
    sandbox_root: Path,
    txt_preview: tk.Text,
    lst_entries: tk.Listbox,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        make_unique_path で重複回避パスを生成して空ファイルを作成します。
    Description:
        unique_check/unique_note.txt を基準に未使用パスを取得して空ファイルを作成し、
        押下のたびに _1, _2 と連番が付与される挙動を一覧・プレビュー・ログへ反映します。
    Args:
        sandbox_root: Path - 隔離一時ディレクトリのルートパス。
        txt_preview: tk.Text - 生成結果表示用テキスト欄。
        lst_entries: tk.Listbox - エントリ一覧表示用リストボックス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    unique_dir: Path = sandbox_root / "unique_check"
    fws_file.create_dir(unique_dir)
    base_path: Path = unique_dir / "unique_note.txt"
    unique_path: Path = fws_file.make_unique_path(base_path)
    fws_file.create_empty_file(unique_path)
    _refresh_sandbox_tree(sandbox_root, lst_entries)
    rel_path_str: str = unique_path.relative_to(sandbox_root).as_posix()
    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", f"make_unique_path 作成ファイル:\n{rel_path_str}")
    log_callback("fws_file", f"make_unique_path() 完了: {rel_path_str}")


def _on_format_file_size_click(
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        代表的なバイト数および負値に対して format_file_size を実行します。
    Description:
        0 / 1023 / 1024 / 1536 / 1048576 / 1024**3 および -1（ValueError 捕捉）の
        変換結果をプレビュー欄とイベントログへ出力します。
    Args:
        txt_preview: tk.Text - 変換結果表示用テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    test_sizes: tuple[int, ...] = (0, 1023, 1024, 1536, 1048576, 1024**3, -1)
    lines: list[str] = ["[format_file_size 変換結果]"]
    for size_bytes in test_sizes:
        try:
            formatted: str = fws_file.format_file_size(size_bytes)
            lines.append(f"{size_bytes} -> {formatted!r}")
        except ValueError as exc:
            lines.append(f"{size_bytes} -> ValueError: {exc}")

    result_text: str = "\n".join(lines)
    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", result_text)
    log_callback("fws_file", f"format_file_size() 確認完了:\n{result_text}")


def _on_container_destroy(
    container: ttk.Frame,
    sandbox_state: dict[str, Any],
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時に一時サンドボックスディレクトリを削除します。
    Description:
        ルートコンテナの破棄イベントを受けて TemporaryDirectory をクリーンアップします。
    Args:
        container: ttk.Frame - デモルートコンテナフレーム。
        sandbox_state: dict[str, Any] - 一時ディレクトリ参照保持辞書。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is container:
        temp_dir_obj: tempfile.TemporaryDirectory[str] | None = sandbox_state.get(
            "temp_dir"
        )
        if temp_dir_obj is not None:
            temp_dir_obj.cleanup()
            sandbox_state["temp_dir"] = None


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_file の隔離サンドボックス動作確認ステージを構築します。
    Description:
        TemporaryDirectory 内に隔離サンドボックスを生成し、書込・読込・コピー・移動・
        階層探索の各ファイルシステム操作を確認できるデモUIを構築します。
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
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(4, weight=1)

    temp_dir_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
        prefix="fws_file_demo_"
    )
    sandbox_root: Path = Path(temp_dir_obj.name)
    sandbox_state: dict[str, Any] = {"temp_dir": temp_dir_obj}
    frm_root.bind(
        "<Destroy>",
        partial(_on_container_destroy, frm_root, sandbox_state),
        add="+",
    )
    _seed_sandbox(sandbox_root)

    lbl_sandbox: ttk.Label = ttk.Label(
        frm_root, text=f"隔離サンドボックス: {sandbox_root}"
    )
    lbl_sandbox.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    frm_name: ttk.Frame = ttk.Frame(frm_root)
    frm_name.grid(row=1, column=0, columnspan=2, pady=(0, 6), sticky=tk.EW)
    frm_name.columnconfigure(1, weight=1)

    lbl_file: ttk.Label = ttk.Label(frm_name, text="操作ファイル名:")
    lbl_file.grid(row=0, column=0, padx=(0, 6), sticky=tk.W)
    ent_filename: ttk.Entry = ttk.Entry(frm_name)
    ent_filename.insert(0, "sample.txt")
    ent_filename.grid(row=0, column=1, sticky=tk.EW)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=2, column=0, columnspan=2, pady=(0, 4), sticky=tk.W)

    frm_toolbar_ext: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar_ext.grid(row=3, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lst_entries: tk.Listbox = tk.Listbox(frm_root, height=8)
    lst_entries.grid(row=4, column=0, padx=(0, 6), sticky=tk.NSEW)

    txt_preview: tk.Text = tk.Text(
        frm_root, height=8, font=("Consolas", 9), undo=True
    )
    txt_preview.insert("1.0", fws_file.read_text_all(sandbox_root / "sample.txt"))
    txt_preview.grid(row=4, column=1, sticky=tk.NSEW)

    btn_write_read: ttk.Button = ttk.Button(
        frm_toolbar,
        text="書込+読込",
        command=partial(
            _on_write_read_click,
            sandbox_root,
            ent_filename,
            txt_preview,
            lst_entries,
            log_callback,
        ),
    )
    btn_write_read.pack(side=tk.LEFT, padx=(0, 6))

    btn_copy: ttk.Button = ttk.Button(
        frm_toolbar,
        text="複製 (copy_file)",
        command=partial(
            _on_copy_click, sandbox_root, ent_filename, lst_entries, log_callback
        ),
    )
    btn_copy.pack(side=tk.LEFT, padx=(0, 6))

    btn_move: ttk.Button = ttk.Button(
        frm_toolbar,
        text="移動 (move_file)",
        command=partial(_on_move_click, sandbox_root, lst_entries, log_callback),
    )
    btn_move.pack(side=tk.LEFT, padx=(0, 6))

    btn_search: ttk.Button = ttk.Button(
        frm_toolbar,
        text="階層探索 (search_dirs / find_first)",
        command=partial(
            _on_search_dirs_click, sandbox_root, txt_preview, log_callback
        ),
    )
    btn_search.pack(side=tk.LEFT)

    btn_copy_ts: ttk.Button = ttk.Button(
        frm_toolbar_ext,
        text="タイムスタンプ複製 (copy_file_with_timestamp)",
        command=partial(
            _on_copy_timestamp_click,
            sandbox_root,
            ent_filename,
            lst_entries,
            log_callback,
        ),
    )
    btn_copy_ts.pack(side=tk.LEFT, padx=(0, 6))

    btn_sanitize: ttk.Button = ttk.Button(
        frm_toolbar_ext,
        text="ファイル名無害化 (sanitize_filename)",
        command=partial(
            _on_sanitize_filename_click, ent_filename, txt_preview, log_callback
        ),
    )
    btn_sanitize.pack(side=tk.LEFT, padx=(0, 6))

    btn_unique: ttk.Button = ttk.Button(
        frm_toolbar_ext,
        text="連番パス生成 (make_unique_path)",
        command=partial(
            _on_make_unique_path_click,
            sandbox_root,
            txt_preview,
            lst_entries,
            log_callback,
        ),
    )
    btn_unique.pack(side=tk.LEFT, padx=(0, 6))

    btn_format_size: ttk.Button = ttk.Button(
        frm_toolbar_ext,
        text="サイズ整形 (format_file_size)",
        command=partial(_on_format_file_size_click, txt_preview, log_callback),
    )
    btn_format_size.pack(side=tk.LEFT, padx=(0, 6))

    btn_atomic_write: ttk.Button = ttk.Button(
        frm_toolbar_ext,
        text="アトミック書込 (open_atomic_write)",
        command=partial(
            _on_atomic_write_click,
            sandbox_root,
            ent_filename,
            txt_preview,
            lst_entries,
            log_callback,
        ),
    )
    btn_atomic_write.pack(side=tk.LEFT)

    _refresh_sandbox_tree(sandbox_root, lst_entries)
