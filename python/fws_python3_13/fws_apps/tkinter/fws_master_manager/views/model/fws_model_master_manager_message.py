"""
Summary:
    メッセージマスタ（master_messages）画面表示用モデルモジュール。
Description:
    UI一覧表示・詳細フォーム連携向けにステータス表示および単一行プレビュー文字列を付与した
    メッセージマスタのViewModel（不変データクラス）を定義します。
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
class FwsModelMasterManagerMessage:
    """
    Summary:
        メッセージマスタの画面表示用ViewModelクラス。
    Description:
        メッセージマスタの項目に加え、状態表示文言（有効 / 適用前 / 期限切れ）および
        一覧表示用の単一行プレビュー文字列を保持します。
    Example:
        fws_model_master_manager_message_obj = FwsModelMasterManagerMessage(
            tool_id="T0000",
            message_id="I001",
            start_date="2026-01-01",
            end_date="9999-12-31",
            status="有効",
            message_text="待機中",
            message_preview="待機中",
            description="初期待機表示",
            description_preview="初期待機表示",
            created_at="2026-01-01 00:00:00",
            updated_at="2026-01-01 00:00:00",
        )
        # -> FwsModelMasterManagerMessage(tool_id='T0000', message_id='I001', status='有効', ...)
    """

    tool_id: str
    """str - ツールID"""
    message_id: str
    """str - メッセージID"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    status: str
    """str - 有効状態表示（有効 / 適用前 / 期限切れ）"""
    message_text: str
    """str - メッセージ本文（実改行復元済み）"""
    message_preview: str
    """str - 一覧表示用の単一行プレビュー文字列"""
    description: str
    """str - メッセージ説明"""
    description_preview: str
    """str - 一覧表示用の単一行説明プレビュー文字列"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""
#endregion
