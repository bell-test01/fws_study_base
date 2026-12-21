"""
Summary:
    アプリケーションパス解決ユーティリティモジュール。
Description:
    各アプリケーションで共通利用するディレクトリおよびファイルパスを保持する不変データクラスと、
    パス一式を解決する生成関数を提供します。
Attachment:
    なし
Version:
    4.0.0.0
"""
#region imports
from dataclasses import dataclass
from pathlib import Path

from fws_lib.constant import fws_const_lib
#endregion


#region classes
@dataclass(frozen=True)
class FwsAppPaths:
    """
    Summary:
        アプリケーションの各種ディレクトリおよびファイルパスを保持する不変データクラス。
    Description:
        プロジェクトルート、アプリデータ、出力、一時、ログ、および共通DB関連の解決済みパスを保持します。
    Example:
        fws_app_paths_obj = create_app_paths(
            Path("project"),
            Path("project/fws_apps/my_app"),
            "my_app",
        )
        fws_app_paths_obj.path_app_db_file.as_posix()
        # -> 'project/DB/my_app.db'
    """

    dir_project: Path
    """Path - プロジェクトルートディレクトリ"""
    dir_app: Path
    """Path - アプリケーションルートディレクトリ"""
    dir_app_data: Path
    """Path - アプリケーションデータディレクトリ"""
    path_app_session_file: Path
    """Path - セッション設定ファイルパス"""
    dir_app_output: Path
    """Path - アプリケーション出力ディレクトリ"""
    dir_app_tmp: Path
    """Path - アプリケーション一時ファイルディレクトリ"""
    dir_app_log: Path
    """Path - アプリケーションログディレクトリ"""
    path_app_log_file: Path
    """Path - アプリケーション専用ログファイルパス"""
    dir_db: Path
    """Path - 共通データベースディレクトリ"""
    path_app_db_file: Path
    """Path - アプリケーション専用DBファイルパス"""
    path_master_common_db: Path
    """Path - 共通マスタDBファイルパス"""
#endregion


#region functions
def create_app_paths(project_dir: Path, app_dir: Path, app_name: str) -> FwsAppPaths:
    """
    Summary:
        アプリケーションの各種パス一式を解決して生成します。
    Description:
        渡されたプロジェクトルート、アプリルート、およびアプリ英語名称を基に、
        各ディレクトリおよびファイルパスを算出して FwsAppPaths インスタンスを返却します。
    Args:
        project_dir: Path - プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリ。
        app_name: str - アプリケーション英語名称。
    Returns:
        FwsAppPaths - 解決済みのアプリケーションパス集約オブジェクト。
    Example:
        fws_app_paths_obj = create_app_paths(
            Path("project"),
            Path("project/fws_apps/my_app"),
            "my_app",
        )
        fws_app_paths_obj.path_app_log_file.as_posix()
        # -> 'project/fws_apps/my_app/log/my_app.log'
    """
    dir_app_data: Path = app_dir / fws_const_lib.DIR_NAME_DATA
    dir_app_output: Path = app_dir / fws_const_lib.DIR_NAME_OUTPUT
    dir_app_log: Path = app_dir / fws_const_lib.DIR_NAME_LOG
    # 共通DBは個別アプリ配下ではなく2階層上のプロジェクト共通領域に配置されるため親を2段遡る
    dir_db: Path = app_dir.parent.parent / fws_const_lib.DIR_NAME_DB

    return FwsAppPaths(
        dir_project=project_dir,
        dir_app=app_dir,
        dir_app_data=dir_app_data,
        path_app_session_file=dir_app_data / fws_const_lib.FILE_NAME_SESSION,
        dir_app_output=dir_app_output,
        dir_app_tmp=dir_app_output / fws_const_lib.DIR_NAME_TMP,
        dir_app_log=dir_app_log,
        path_app_log_file=dir_app_log / f"{app_name}.log",
        dir_db=dir_db,
        path_app_db_file=dir_db / f"{app_name}.db",
        path_master_common_db=dir_db / fws_const_lib.FILE_NAME_MASTER_COMMON_DB,
    )
#endregion
