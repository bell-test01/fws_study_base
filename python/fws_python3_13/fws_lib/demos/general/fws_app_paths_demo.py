"""
Summary:
    fws_app_paths 単体動作確認デモモジュール。
Description:
    create_app_paths() によりプロジェクトルート・アプリルート・アプリ名から
    FwsAppPaths データクラスの各種パス一式を解決して一覧表示するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from fws_lib.general import fws_app_paths

_FIELD_DESCRIPTIONS: tuple[tuple[str, str], ...] = (
    ("dir_project", "プロジェクトルート"),
    ("dir_app", "アプリルート"),
    ("dir_app_data", "アプリデータフォルダ (data)"),
    ("path_app_session_file", "セッション設定ファイル (session.json)"),
    ("dir_app_output", "アプリ出力フォルダ (output)"),
    ("dir_app_tmp", "一時作業フォルダ (output/tmp)"),
    ("dir_app_log", "ログフォルダ (log)"),
    ("path_app_log_file", "専用ログファイル (<app>.log)"),
    ("dir_db", "共通DBフォルダ (db)"),
    ("path_app_db_file", "アプリ専用DB (<app>.db)"),
    ("path_master_common_db", "共通マスタDB (fws_master_common.db)"),
)


def _refresh_paths_tree(
    ent_project: ttk.Entry,
    ent_app: ttk.Entry,
    ent_name: ttk.Entry,
    trv_paths: ttk.Treeview,
) -> fws_app_paths.FwsAppPaths:
    """
    Summary:
        入力値から FwsAppPaths を生成して Treeview 一覧へ反映します。
    Description:
        入力されたプロジェクトルート・アプリルート・アプリ名から create_app_paths() を呼び出し、
        解決済みの全属性を Treeview へ再描画して返却します。
    Args:
        ent_project: ttk.Entry - プロジェクトルート入力欄。
        ent_app: ttk.Entry - アプリルート入力欄。
        ent_name: ttk.Entry - アプリ名入力欄。
        trv_paths: ttk.Treeview - パス一覧表示用 Treeview。
    Returns:
        fws_app_paths.FwsAppPaths - 解決済みのパス集約データクラスインスタンス。
    """
    project_dir: Path = Path(ent_project.get().strip())
    app_dir: Path = Path(ent_app.get().strip())
    app_name: str = ent_name.get().strip() or "fws_sample_app"
    fws_app_paths_obj: fws_app_paths.FwsAppPaths = fws_app_paths.create_app_paths(
        project_dir=project_dir,
        app_dir=app_dir,
        app_name=app_name,
    )

    trv_paths.delete(*trv_paths.get_children())
    field_name: str
    desc: str
    for field_name, desc in _FIELD_DESCRIPTIONS:
        resolved_value: Path = getattr(fws_app_paths_obj, field_name)
        trv_paths.insert("", tk.END, values=(field_name, desc, str(resolved_value)))

    return fws_app_paths_obj


def _on_resolve_click(
    ent_project: ttk.Entry,
    ent_app: ttk.Entry,
    ent_name: ttk.Entry,
    trv_paths: ttk.Treeview,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        create_app_paths() を再実行して結果を一覧とログへ出力します。
    Description:
        画面入力値を基にパス一覧を更新し、解決された専用DBパスをログへ記録します。
    Args:
        ent_project: ttk.Entry - プロジェクトルート入力欄。
        ent_app: ttk.Entry - アプリルート入力欄。
        ent_name: ttk.Entry - アプリ名入力欄。
        trv_paths: ttk.Treeview - パス一覧表示用 Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_app_paths_obj: fws_app_paths.FwsAppPaths = _refresh_paths_tree(
        ent_project, ent_app, ent_name, trv_paths
    )
    log_callback(
        "fws_app_paths",
        f"create_app_paths() 解決完了: db={fws_app_paths_obj.path_app_db_file}",
    )


def _on_tree_select(
    trv_paths: ttk.Treeview,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        選択行のフィールド名と解決済みパスをログ記録します。
    Description:
        Treeview で選択された属性行の値を取得し、イベントログへ追記します。
    Args:
        trv_paths: ttk.Treeview - パス一覧表示用 Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 選択イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    selected: tuple[str, ...] = trv_paths.selection()
    if not selected:
        return
    values: tuple[str, ...] = tuple(str(v) for v in trv_paths.item(selected[0], "values"))
    if len(values) >= 3:
        log_callback("FwsAppPaths", f"{values[0]} = {values[2]}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_app_paths の単体動作確認ステージを構築します。
    Description:
        サンプルパス入力欄、解決実行ボタン、および FwsAppPaths 全11属性を表示する Treeview を構築します。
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
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(4, weight=1)

    sample_project: Path = Path(__file__).resolve().parents[3]
    sample_app: Path = sample_project / "fws_apps" / "tkinter" / "fws_sample_app"

    lbl_project: ttk.Label = ttk.Label(frm_root, text="project_dir:")
    lbl_project.grid(row=0, column=0, padx=(0, 8), pady=3, sticky=tk.W)
    ent_project: ttk.Entry = ttk.Entry(frm_root)
    ent_project.insert(0, str(sample_project))
    ent_project.grid(row=0, column=1, pady=3, sticky=tk.EW)

    lbl_app: ttk.Label = ttk.Label(frm_root, text="app_dir:")
    lbl_app.grid(row=1, column=0, padx=(0, 8), pady=3, sticky=tk.W)
    ent_app: ttk.Entry = ttk.Entry(frm_root)
    ent_app.insert(0, str(sample_app))
    ent_app.grid(row=1, column=1, pady=3, sticky=tk.EW)

    lbl_name: ttk.Label = ttk.Label(frm_root, text="app_name:")
    lbl_name.grid(row=2, column=0, padx=(0, 8), pady=3, sticky=tk.W)
    ent_name: ttk.Entry = ttk.Entry(frm_root)
    ent_name.insert(0, "fws_sample_app")
    ent_name.grid(row=2, column=1, pady=3, sticky=tk.EW)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=3, column=0, columnspan=2, pady=(4, 6), sticky=tk.W)

    trv_paths: ttk.Treeview = ttk.Treeview(
        frm_root,
        columns=("field", "description", "resolved_path"),
        show="headings",
        height=11,
    )
    trv_paths.heading("field", text="属性名")
    trv_paths.heading("description", text="用途")
    trv_paths.heading("resolved_path", text="解決済みパス")
    trv_paths.column("field", width=160, stretch=False)
    trv_paths.column("description", width=210, stretch=False)
    trv_paths.column("resolved_path", width=440)
    trv_paths.grid(row=4, column=0, columnspan=2, sticky=tk.NSEW)

    btn_resolve: ttk.Button = ttk.Button(
        frm_toolbar,
        text="パス一式を解決 (create_app_paths)",
        command=partial(
            _on_resolve_click, ent_project, ent_app, ent_name, trv_paths, log_callback
        ),
    )
    btn_resolve.pack(side=tk.LEFT)

    trv_paths.bind(
        "<<TreeviewSelect>>",
        partial(_on_tree_select, trv_paths, log_callback),
    )
    _refresh_paths_tree(ent_project, ent_app, ent_name, trv_paths)
