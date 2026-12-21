"""
Summary:
    FWS マスタ管理ツール セッション設定管理モジュール。
Description:
    ウィンドウサイズおよびダークモード状態の session.json への読み込み・保存を提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_json

from fws_apps.tkinter.fws_master_manager.constant import fws_const_master_manager
#endregion


#region classes
class FwsBusinessMasterManagerSession:
    """
    Summary:
        アプリケーションのセッション設定（session.json）を読み書きするビジネスクラス。
    Description:
        ウィンドウ幅・高さ・ダークモード設定を JSON ファイルとして永続化および復元します。
    Example:
        fws_business_master_manager_session_obj = FwsBusinessMasterManagerSession()
        # -> <FwsBusinessMasterManagerSession object>
    """

    #region Constructor
    def __init__(
        self,
        session_path: Path = fws_const_master_manager.FWS_APP_PATHS.path_app_session_file,
    ) -> None:
        """
        Summary:
            セッション設定ファイルパスを保持して初期化します。
        Args:
            session_path: Path - セッション設定ファイルのパス。既定値は FWS_APP_PATHS.path_app_session_file。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_master_manager_session_obj = FwsBusinessMasterManagerSession()
        """
        self._session_path: Path = session_path
        """Path - セッション設定JSONファイルパス"""
    #endregion

    #region Public Methods
    def load_session(self) -> dict[str, Any]:
        """
        Summary:
            セッション設定を読み込み、既定値で不足キーを補完して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - ウィンドウサイズおよびダークモード設定辞書。
        Example:
            session = fws_business_master_manager_session_obj.load_session()
            # -> {'window_width': 1180, 'window_height': 760, 'is_dark_mode': False}
        """
        return fws_json.load_json(
            self._session_path,
            fws_const_master_manager.DEFAULT_SESSION,
        )

    def save_session(
        self,
        window_width: int,
        window_height: int,
        is_dark_mode: bool,
    ) -> None:
        """
        Summary:
            現在のウィンドウサイズおよびテーマ設定をセッションファイルへ保存します。
        Args:
            window_width: int - ウィンドウ幅（ピクセル）。
            window_height: int - ウィンドウ高さ（ピクセル）。
            is_dark_mode: bool - ダークモード有効フラグ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_master_manager_session_obj.save_session(1180, 760, False)
            # -> None
        """
        session_data: dict[str, Any] = {
            "window_width": window_width,
            "window_height": window_height,
            "is_dark_mode": is_dark_mode,
        }
        fws_json.save_json(self._session_path, session_data)
    #endregion
#endregion
