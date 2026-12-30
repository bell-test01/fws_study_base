"""
Summary:
    FWS マスタ管理ツール セッション設定管理モジュール。
Description:
    ウィンドウサイズおよびウィンドウ制御バー状態（最前面固定・透過度・ダークモード・文字サイズ）の session.json への読み込み・保存を提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.1.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_json

from fws_tools.tkinter.fws_master_manager.constant import fws_const_master_manager
#endregion


#region classes
class FwsBusinessMasterManagerSession:
    """
    Summary:
        アプリケーションのセッション設定（session.json）を読み書きするビジネスクラス。
    Description:
        ウィンドウ幅・高さおよびウィンドウ制御バーの4項目（topmost / alpha / dark_mode / font_size）を JSON ファイルとして永続化および復元します。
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
            dict[str, Any] - ウィンドウサイズおよび表示設定辞書。
        Example:
            session = fws_business_master_manager_session_obj.load_session()
            # -> {'window_width': 1180, 'window_height': 760, 'topmost': False, 'alpha': 1.0, 'dark_mode': False, 'font_size': 9}
        """
        return fws_json.load_json(
            self._session_path,
            fws_const_master_manager.DEFAULT_SESSION,
        )

    def save_session(
        self,
        window_width: int,
        window_height: int,
        topmost: bool,
        alpha: float,
        dark_mode: bool,
        font_size: int,
    ) -> None:
        """
        Summary:
            現在のウィンドウサイズおよび表示設定をセッションファイルへ保存します。
        Args:
            window_width: int - ウィンドウ幅（ピクセル）。
            window_height: int - ウィンドウ高さ（ピクセル）。
            topmost: bool - 最前面固定有効フラグ。
            alpha: float - ウィンドウ透過度。
            dark_mode: bool - ダークモード有効フラグ。
            font_size: int - 文字サイズ（pt）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_master_manager_session_obj.save_session(1180, 760, False, 1.0, False, 9)
            # -> None
        """
        session_data: dict[str, Any] = {
            "window_width": window_width,
            "window_height": window_height,
            "topmost": topmost,
            "alpha": alpha,
            "dark_mode": dark_mode,
            "font_size": font_size,
        }
        fws_json.save_json(self._session_path, session_data)
    #endregion
#endregion
