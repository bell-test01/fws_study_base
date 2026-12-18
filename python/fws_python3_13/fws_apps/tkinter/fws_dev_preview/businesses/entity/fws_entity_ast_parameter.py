"""
Summary:
    AST解析による引数定義 Entity モジュール。
Description:
    関数・メソッドの引数名、型ヒント、デフォルト値、説明文を保持する
    不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FwsEntityAstParameter:
    """
    Summary:
        関数・メソッドの1引数分の解析結果を表す Entity クラス。
    Description:
        ASTアノテーションとDocstringをマージした引数仕様を不変で保持します。
    """

    name: str
    """str - 引数名（可変長引数は * / ** プレフィックス付き）"""
    type_hint: str
    """str - 型ヒント文字列"""
    default_value: str
    """str - デフォルト値の文字列表現"""
    description: str
    """str - 引数の説明文"""
