"""
Summary:
    チケット時系列タスクカード明細項目エンティティモジュール。
Description:
    データベースの ticket_timeline_task_items テーブルの1レコードに対応するデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
from dataclasses import dataclass
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketTimelineTaskItem:
    """
    Summary:
        チケット時系列タスクカード明細項目エンティティクラス。
    Description:
        データベースの ticket_timeline_task_items テーブルの1レコード構造を保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号"""
    prefecture: str = ""
    """str - 都道府県"""
    building_name: str = ""
    """str - 物件名"""
    revision: int = 1
    """int - リビジョン番号（世代管理）"""
    task_item_number: int = 0
    """int - 親タスク連番（0始まり）"""
    section_key: str = ""
    """str - セクション識別キー"""
    block_path: str = ""
    """str - 動的作業ブロック階層パス（通常項目は空文字、ブロック内は 'blocks.0' 等）"""
    part_key: str = ""
    """str - 項目パーツ識別キー"""
    value_type: str = "str"
    """str - 値型識別子（'bool', 'int', 'str'）"""
    item_value: str = ""
    """str - 項目値文字列表現"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
