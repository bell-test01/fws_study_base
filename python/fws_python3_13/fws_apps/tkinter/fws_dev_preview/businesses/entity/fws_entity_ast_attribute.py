"""
Summary:
    AST解析による属性・定数定義 Entity モジュール。
Description:
    モジュール定数、クラス属性、および __init__ 内インスタンス属性の
    解析結果を保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FwsEntityAstAttribute:
    """
    Summary:
        属性・メンバ変数・モジュール定数の解析結果を表す Entity クラス。
    Description:
        名前・型ヒント・説明・初期値・非公開フラグを不変で保持します。
    """

    name: str
    """str - 属性名または定数名"""
    type_hint: str
    """str - 型ヒント文字列"""
    description: str
    """str - 属性または定数の説明文"""
    default_value: str
    """str - 初期値または代入値の文字列表現"""
    is_private: bool
    """bool - アンダースコア始まりの非公開属性フラグ"""
