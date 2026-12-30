"""
Summary:
    ツールマスタ（master_tools）エンティティモジュール。
Description:
    共通マスタDBの master_tools テーブル1レコードに対応する不変データクラスを定義します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.0.0.0
"""
#region imports
from dataclasses import dataclass
#endregion


#region classes
@dataclass(frozen=True)
class FwsEntityMasterManagerTool:
    """
    Summary:
        ツールマスタ（master_tools）の1レコードを表す不変エンティティクラス。
    Description:
        ツールIDと適用開始日を複合主キーとし、適用終了日、ツールコード、ツール名、
        説明および監査日時を保持します。
    Example:
        fws_entity_master_manager_tool_obj = FwsEntityMasterManagerTool(
            tool_id="T0001",
            start_date="2026-01-01",
            end_date="9999-12-31",
            tool_code="fws_master_manager",
            tool_name="FWS マスタ管理ツール",
            description="共通マスタDB管理ツール",
        )
        # -> FwsEntityMasterManagerTool(tool_id='T0001', ...)
    """

    tool_id: str
    """str - ツールID（例: T0001）"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    tool_code: str
    """str - ツール英語識別コード"""
    tool_name: str
    """str - ツール表示名"""
    description: str
    """str - ツール説明"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
