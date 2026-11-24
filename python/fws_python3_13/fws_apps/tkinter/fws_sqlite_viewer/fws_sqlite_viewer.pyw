"""
Summary:
    fws_sqlite_viewer アプリケーションのエントリーポイント。
Description:
    システムパスを解決し、環境設定およびセッション・メッセージ初期化を行った後、
    メイン画面イベントクラスを起動します。
Attachment:
    なし
"""
#region imports
from pathlib import Path
import sys
#------------------------------------------------------------------------------
# 自作モジュールインポート設定（パス解決）
#------------------------------------------------------------------------------
app_dir: Path = Path(__file__).resolve().parent
"""Path - アプリケーションルートディレクトリ"""
project_root_dir: Path = app_dir.parent.parent.parent
"""Path - プロジェクトルートディレクトリ"""
sys.path.append(str(project_root_dir))
#------------------------------------------------------------------------------
# 自作モジュールインポート
#------------------------------------------------------------------------------
from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
# アプリケーション初期設定実施
fws_const_sqlite_viewer.initialize_application(project_root_dir, app_dir)
from fws_apps.tkinter.fws_sqlite_viewer.views.event import fws_event_sqlite_viewer
#endregion

#region entry_point
def main() -> None:
    """
    Summary:
        アプリケーションのメイン処理を実行します。
    Description:
        メイン画面イベントクラスをインスタンス化し、アプリケーションを起動します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    fws_event_sqlite_viewer_obj: fws_event_sqlite_viewer.FwsEventSqliteViewer = (
        fws_event_sqlite_viewer.FwsEventSqliteViewer()
    )
    fws_event_sqlite_viewer_obj.start()
#endregion

if __name__ == "__main__":
    main()
