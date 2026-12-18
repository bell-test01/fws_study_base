"""
Summary:
    セッション設定（session.json）の永続化を担う Business モジュール。
Description:
    fws_lib.general.fws_json を再利用し、ウィンドウ幅・高さおよび
    前回開いた対象ソースルートパスの読み込み・保存を行います。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.1
"""

from pathlib import Path
from typing import Any

from fws_lib.general import fws_json

from fws_apps.tkinter.fws_dev_preview.constant import fws_const_dev_preview


class FwsBusinessSession:
    """
    Summary:
        アプリケーションセッション情報の読み書きを行うBusinessクラス。
    Description:
        ウィンドウの表示サイズ（幅・高さのみ、位置座標は保存しない）と
        対象ソースルートパスを data/session.json へ永続化します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            セッション管理Businessを初期化します。
        Description:
            設定ファイルパス定数を参照するステートレスな初期化を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass
    #endregion

    #region Public Methods
    def load_session(self) -> dict[str, Any]:
        """
        Summary:
            session.json からセッション設定を読み込みます。
        Description:
            ファイル未存在やキー不足時は DEFAULT_SESSION で自動補完します。
        Args:
            なし
        Returns:
            dict[str, Any] - セッション設定辞書。
        """
        return fws_json.load_json(
            fws_const_dev_preview.SESSION_FILE_PATH,
            defaults=fws_const_dev_preview.DEFAULT_SESSION,
        )

    def save_session(
        self,
        window_width: int,
        window_height: int,
        last_source_root: Path,
    ) -> Path:
        """
        Summary:
            ウィンドウサイズおよび対象ソースルートを session.json へ保存します。
        Description:
            表示位置（X/Y座標）は保存せず、幅・高さ・対象ソースルートのみ永続化します。
        Args:
            window_width: int - ウィンドウ幅（ピクセル）。
            window_height: int - ウィンドウ高さ（ピクセル）。
            last_source_root: Path - 選択中の対象ソースルートパス。
        Returns:
            Path - 保存された設定ファイルの絶対パス。
        """
        # 表示位置(X/Y)はOS標準配置に委ねるため除外し、サイズとソースルートのみ保存
        session_data: dict[str, Any] = {
            "window_width": window_width,
            "window_height": window_height,
            "last_source_root": str(last_source_root.resolve()),
        }
        fws_json.save_json(fws_const_dev_preview.SESSION_FILE_PATH, session_data)
        return fws_const_dev_preview.SESSION_FILE_PATH.resolve()
    #endregion
