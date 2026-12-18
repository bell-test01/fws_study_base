"""
Summary:
    チケット時系列タスクカードエンティティモジュール。
Description:
    データベースの ticket_timeline_tasks テーブル（ヘッダ）、ticket_timeline_task_memos（1:1メモ）、
    および ticket_timeline_task_items（1:N明細項目）を集約したデータ構造を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    Implemented
"""
#region imports
from dataclasses import dataclass, field

from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_ticket_timeline_task_item,
)
#endregion

#region classes
@dataclass
class FwsEntityChatTemplateTicketTimelineTask:
    """
    Summary:
        チケット時系列タスクカードエンティティクラス。
    Description:
        ticket_timeline_tasks のヘッダ情報、ticket_timeline_task_memos のメモ文字列、
        および ticket_timeline_task_items の明細項目リストを集約して保持します。
    """

    ticket_number: str = ""
    """str - チケット管理番号"""
    prefecture: str = ""
    """str - 都道府県"""
    building_name: str = ""
    """str - 物件名"""
    revision: int = 1
    """int - リビジョン番号（世代管理）"""
    item_number: int = 0
    """int - リストインデックス（0始まり）"""
    display_order: int = 0
    """int - 表示順序（0始まり）"""
    task_template_id: str = ""
    """str - タスクテンプレートID"""
    category_name: str = ""
    """str - カテゴリ名"""
    task_name: str = ""
    """str - タスク名"""
    task_time: str = ""
    """str - 時刻文字列（例: '10:00'）"""
    memo: str = ""
    """str - タスクメモ（ticket_timeline_task_memos と1:1対応）"""
    is_completed: int = 0
    """int - 完了状態フラグ（0: 未完了, 1: 完了）"""
    items: list[
        fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
    ] = field(default_factory=list)
    """list[FwsEntityChatTemplateTicketTimelineTaskItem] - タスク内各セクション・作業ブロック明細項目リスト"""
    is_deleted: int = 0
    """int - 論理削除フラグ（0: 有効, 1: 削除済み）"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
