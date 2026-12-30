"""
Summary:
    固定値マスタ（master_code_value）エンティティモジュール。
Description:
    共通マスタDBの master_code_value テーブル1レコードに対応する不変データクラスを定義します。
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
class FwsEntityMasterManagerCodeValue:
    """
    Summary:
        固定値マスタ（master_code_value）の1レコードを表す不変エンティティクラス。
    Description:
        ツールID・コードグループID・コードID・適用開始日を複合主キーとし、
        適用終了日、表示順、値種別、値テキスト、表示用テキスト、説明および監査日時を保持します。
    Example:
        fws_entity_master_manager_code_value_obj = FwsEntityMasterManagerCodeValue(
            tool_id="T0000",
            code_group_id="APP_FONT",
            code_id="FONT_SIZE",
            start_date="2026-01-01",
            end_date="9999-12-31",
            display_order=2,
            value_type="int",
            value_text="9",
            value_display_text="標準フォントサイズ",
            description="共通UI標準フォントサイズ",
        )
        # -> FwsEntityMasterManagerCodeValue(tool_id='T0000', code_group_id='APP_FONT', ...)
    """

    tool_id: str
    """str - ツールID（例: T0000）"""
    code_group_id: str
    """str - コードグループID（例: APP_FONT）"""
    code_id: str
    """str - コードID（例: FONT_SIZE）"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    display_order: int
    """int - グループ内表示順"""
    value_type: str
    """str - 値種別（str / int / float / bool）"""
    value_text: str
    """str - 値テキスト（value_type が str の場合のみ改行エスケープ／復元）"""
    value_display_text: str
    """str - 表示用テキスト"""
    description: str
    """str - 固定値説明"""
    created_at: str = ""
    """str - 作成日時"""
    updated_at: str = ""
    """str - 更新日時"""
#endregion
