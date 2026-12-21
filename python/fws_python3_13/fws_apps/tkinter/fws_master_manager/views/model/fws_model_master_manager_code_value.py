"""
Summary:
    固定値マスタ（master_code_value）画面表示用モデルモジュール。
Description:
    UI一覧表示・詳細フォーム連携向けにステータス表示および単一行プレビュー文字列を付与した
    固定値マスタのViewModel（不変データクラス）を定義します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    2.0.0.0
"""
#region imports
from dataclasses import dataclass
#endregion


#region classes
@dataclass(frozen=True)
class FwsModelMasterManagerCodeValue:
    """
    Summary:
        固定値マスタの画面表示用ViewModelクラス。
    Description:
        固定値マスタの項目に加え、状態表示文言（有効 / 適用前 / 期限切れ）および
        一覧表示用の単一行プレビュー文字列を保持します。
    Example:
        fws_model_master_manager_code_value_obj = FwsModelMasterManagerCodeValue(
            tool_id="T0000",
            code_group_id="APP_FONT",
            code_id="FONT_SIZE",
            start_date="2026-01-01",
            end_date="9999-12-31",
            status="有効",
            display_order=2,
            value_type="int",
            value_text="9",
            value_preview="9",
            value_display_text="標準フォントサイズ",
            value_display_text_preview="標準フォントサイズ",
            description="共通UI標準フォントサイズ",
            description_preview="共通UI標準フォントサイズ",
            created_at="2026-01-01 00:00:00",
            updated_at="2026-01-01 00:00:00",
        )
        # -> FwsModelMasterManagerCodeValue(tool_id='T0000', code_id='FONT_SIZE', status='有効', ...)
    """

    tool_id: str
    """str - ツールID"""
    code_group_id: str
    """str - コードグループID"""
    code_id: str
    """str - コードID"""
    start_date: str
    """str - 適用開始日（YYYY-MM-DD）"""
    end_date: str
    """str - 適用終了日（YYYY-MM-DD）"""
    status: str
    """str - 有効状態表示（有効 / 適用前 / 期限切れ）"""
    display_order: int
    """int - グループ内表示順"""
    value_type: str
    """str - 値種別（str / int / float / bool）"""
    value_text: str
    """str - 値テキスト（str型の場合は実改行復元済み）"""
    value_preview: str
    """str - 一覧表示用の単一行プレビュー文字列"""
    value_display_text: str
    """str - 表示用テキスト"""
    value_display_text_preview: str
    """str - 一覧表示用の単一行表示テキストプレビュー文字列"""
    description: str
    """str - 固定値説明"""
    description_preview: str
    """str - 一覧表示用の単一行説明プレビュー文字列"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""
#endregion
