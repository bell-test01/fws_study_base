"""
Summary:
    ツールマスタ（master_tools）画面表示用モデルモジュール。
Description:
    UI一覧表示・詳細フォーム連携向けにステータス表示を付与したツールマスタの
    ViewModel（不変データクラス）を定義します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.1.0.0
"""
#region imports
from dataclasses import dataclass
#endregion


#region classes
@dataclass(frozen=True)
class FwsModelMasterManagerTool:
    """
    Summary:
        ツールマスタの画面表示用ViewModelクラス。
    Description:
        ツールマスタの項目に加え、基準日に対する状態表示文言（有効 / 適用前 / 期限切れ）を保持します。
    Example:
        fws_model_master_manager_tool_obj = FwsModelMasterManagerTool(
            tool_id="T0001",
            start_date="2026-01-01",
            end_date="9999-12-31",
            status="有効",
            tool_code="fws_master_manager",
            tool_name="FWS マスタ管理ツール",
            description="共通マスタDB管理ツール",
            description_preview="共通マスタDB管理ツール",
            created_at="2026-01-01 00:00:00",
            updated_at="2026-01-01 00:00:00",
        )
        # -> FwsModelMasterManagerTool(tool_id='T0001', status='有効', ...)
    """

    tool_id: str
    """str - ツールID"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    status: str
    """str - 有効状態表示（有効 / 適用前 / 期限切れ）"""
    tool_code: str
    """str - ツール英語識別コード"""
    tool_name: str
    """str - ツール表示名"""
    description: str
    """str - ツール説明"""
    description_preview: str
    """str - 一覧表示用の単一行説明プレビュー文字列"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""
#endregion
