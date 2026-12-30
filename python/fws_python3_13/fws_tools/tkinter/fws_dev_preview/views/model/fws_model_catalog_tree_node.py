"""
Summary:
    左ペイン部品カタログツリーノード ViewModel モジュール。
Description:
    Treeview へ投入するカテゴリ・モジュール・クラス・メソッド・関数ノードの
    表示用データを不変データ構造として定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FwsModelCatalogTreeNode:
    """
    Summary:
        左ペインの部品一覧ツリー1ノード分の表示モデルクラス。
    Description:
        Treeview の iid・親iid・表示文字列・ノード種別・モジュールID・アンカー名を不変で保持します。
    """

    node_id: str
    """str - Treeview のアイテムID（cat:..., mod:..., cls:..., mtd:..., fn:...）"""
    parent_id: str
    """str - 親ノードのアイテムID（ルート直下は空文字）"""
    display_text: str
    """str - ツリー上に表示するラベル文字列"""
    node_kind: str
    """str - ノード種別（category / module / class / method / function）"""
    module_id: str
    """str - モジュールノードに対応する識別キー（カテゴリノード時は空文字）"""
    anchor_name: str
    """str - doc ペイン側の対応アンカーマーク名（カテゴリノード時は空文字）"""
