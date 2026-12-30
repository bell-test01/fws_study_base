"""
Summary:
    外部プロセスおよびOS関連付け起動ユーティリティモジュール。
Description:
    subprocessによる非同期外部プロセス起動、os.startfileによるOS関連付け起動、
    Windowsエクスプローラによるパス・ファイル選択表示機能、
    およびwebbrowserによる既定WebブラウザでのURL起動機能を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import os
from pathlib import Path
import subprocess
import webbrowser
#endregion

#region Public Functions
def start_process(
    command_args: list[str],
    cwd: Path | str | None = None,
) -> subprocess.Popen[bytes]:
    """
    Summary:
        外部プロセスを非同期でバックグラウンド起動します。
    Description:
        指定されたコマンド引数リストを用いて、メインプロセスをブロックせずに
        非同期で外部プロセス（バックグラウンド起動）を開始します。
    Args:
        command_args: list[str] - 実行するコマンドおよび引数の文字列リスト。
        cwd: Path | str | None - プロセスの作業ディレクトリ。省略時はNone。
    Returns:
        subprocess.Popen[bytes] - 起動したプロセスのPopenオブジェクト。
    Example:
        proc = start_process(["notepad.exe", "readme.txt"], cwd=Path("docs"))
        # -> <Popen: returncode: None args: ['notepad.exe', 'readme.txt']>
    """
    working_dir: str | None = str(Path(cwd).resolve()) if cwd is not None else None
    return subprocess.Popen(command_args, cwd=working_dir)


def open_by_os(target_path: Path | str) -> None:
    """
    Summary:
        指定されたパスをOS標準の関連付けアプリケーションで開きます。
    Description:
        os.startfile を呼び出し、拡張子に関連付けられた既定のソフトウェアで
        ファイルまたはディレクトリを開きます。
    Args:
        target_path: Path | str - 開く対象のファイルまたはディレクトリパス。
    Returns:
        None - 戻り値なし。
    Example:
        open_by_os(Path("output/report.xlsx"))
        # -> None (既定アプリケーションで開く)
    """
    os.startfile(str(target_path))


def open_in_explorer(target_path: Path | str) -> None:
    """
    Summary:
        指定されたパスをWindowsエクスプローラで開きます。
    Description:
        対象パスがファイルの場合は /select オプションを付与して該当ファイルを選択状態で表示し、
        ディレクトリの場合はそのフォルダを展開してエクスプローラを開きます。
    Args:
        target_path: Path | str - エクスプローラで表示するファイルまたはディレクトリパス。
    Returns:
        None - 戻り値なし。
    Example:
        open_in_explorer(Path("output/report.xlsx"))
        # -> None (エクスプローラで対象を選択表示)
    """
    # Windows の explorer /select, は相対パスや / 区切りでファイルを選択できないため絶対パス・OS 標準区切りへ正規化する
    path_obj: Path = Path(target_path).resolve()
    if path_obj.is_file():
        subprocess.Popen(["explorer", f"/select,{path_obj}"])
    else:
        subprocess.Popen(["explorer", str(path_obj)])


def open_url(url: str) -> None:
    """
    Summary:
        指定されたURLを既定のWebブラウザで開きます。
    Description:
        webbrowser.open を呼び出し、指定されたURL文字列をOSの既定ブラウザで開きます。
    Args:
        url: str - 開く対象のURL文字列。
    Returns:
        None - 戻り値なし。
    Example:
        open_url("https://example.com")
        # -> None (既定ブラウザでURLを開く)
    """
    webbrowser.open(url)
#endregion
