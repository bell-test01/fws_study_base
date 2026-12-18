"""
Summary:
    外枠コンテナフレームおよびジオメトリメソッド転送ヘルパーモジュール。
Description:
    複合ウィジェットの外枠フレーム破棄時の再入・無限再帰を防止するコンテナクラスと、
    対象ウィジェットの pack・grid・place 系メソッドを外枠コンテナへ転送する関数を提供します。
Attachment:
    なし
Version:
    2.3.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion

#region classes
class FwsManagedContainer(ttk.Frame):
    """
    Summary:
        破棄時の再入・無限再帰を防止する外枠コンテナフレームクラス。
    Description:
        ttk.Frame を継承し、破棄処理中フラグ（is_destroying）を管理することで、
        内部ウィジェットと外枠コンテナ間の相互破棄による無限再帰を防ぎます。
    """

    #region Constructor
    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            外枠フレームを初期化し、破棄状態管理フラグを設定します。
        Args:
            master: tk.Misc - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(master, **kwargs)
        self.is_destroying: bool = False
        """bool - 破棄処理中フラグ"""
    #endregion

    #region Public Methods
    def destroy(self) -> None:
        """
        Summary:
            外枠コンテナフレームを安全に破棄します。
        Description:
            既に破棄処理中の場合は即座にリターンし、再入による無限再帰を防止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 内部ウィジェット破棄と外枠コンテナ破棄の相互呼び出しによる無限再帰を防止
        if self.is_destroying:
            return
        self.is_destroying = True
        super().destroy()
    #endregion
#endregion

#region Public Functions
def bind_container_geometry(target: tk.Misc, container: tk.Misc) -> None:
    """
    Summary:
        対象ウィジェットのジオメトリマネージャ操作を外枠コンテナへ転送します。
    Description:
        target の pack・grid・place 系メソッドを container 側のメソッドへ差し替え、
        呼び出し側がウィジェット本体を直接配置するのと同じ感覚で外枠コンテナを操作できるようにします。
    Args:
        target: tk.Misc - 配置メソッドの転送元となるウィジェット。
        container: tk.Misc - 実際の配置対象となる外枠コンテナウィジェット。
    Returns:
        None - 戻り値なし。
    """
    # 呼び出し側が本体ウィジェットを直接 pack/grid/place するのと同じ操作感で外枠コンテナを配置させる
    target.pack = container.pack  # type: ignore[method-assign]
    target.pack_configure = container.pack_configure  # type: ignore[method-assign]
    target.pack_forget = container.pack_forget  # type: ignore[method-assign]
    target.pack_info = container.pack_info  # type: ignore[method-assign]
    target.grid = container.grid  # type: ignore[method-assign]
    target.grid_configure = container.grid_configure  # type: ignore[method-assign]
    target.grid_forget = container.grid_forget  # type: ignore[method-assign]
    target.grid_remove = container.grid_remove  # type: ignore[method-assign]
    target.grid_info = container.grid_info  # type: ignore[method-assign]
    target.place = container.place  # type: ignore[method-assign]
    target.place_configure = container.place_configure  # type: ignore[method-assign]
    target.place_forget = container.place_forget  # type: ignore[method-assign]
    target.place_info = container.place_info  # type: ignore[method-assign]
#endregion
