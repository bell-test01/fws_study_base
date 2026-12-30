"""
Summary:
    メッセージマスタ（master_messages）エンティティモジュール。
Description:
    共通マスタDBの master_messages テーブル1レコードに対応する不変データクラスを定義します。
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
class FwsEntityMasterManagerMessage:
    """
    Summary:
        メッセージマスタ（master_messages）の1レコードを表す不変エンティティクラス。
    Description:
        ツールID・メッセージID・適用開始日を複合主キーとし、適用終了日、メッセージ本文、
        説明および監査日時を保持します。
    Example:
        fws_entity_master_manager_message_obj = FwsEntityMasterManagerMessage(
            tool_id="T0000",
            message_id="I001",
            start_date="2026-01-01",
            end_date="9999-12-31",
            message_text="待機中",
            description="初期待機表示",
        )
        # -> FwsEntityMasterManagerMessage(tool_id='T0000', message_id='I001', ...)
    """

    tool_id: str
    """str - ツールID（例: T0000）"""
    message_id: str
    """str - メッセージID（例: I001）"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    message_text: str
    """str - メッセージ本文（Business層境界で改行エスケープ／復元）"""
    description: str
    """str - メッセージ説明"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
