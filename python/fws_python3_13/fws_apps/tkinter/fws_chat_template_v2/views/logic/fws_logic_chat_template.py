"""
Summary:
    チャットテンプレートアプリのメイン画面Logicモジュール。
Description:
    Event層とBusiness層の間でチケット保存・読込・候補絞り込み処理を中継し、
    Description取込結果やDB読込レコードを画面表示用フォームデータへ変換します。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from fws_apps.tkinter.fws_chat_template_v2.businesses.business import (
    fws_business_chat_template_ticket,
)
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
#endregion

#region classes
class FwsLogicChatTemplate:
    """
    Summary:
        メイン画面の表示データ変換およびBusiness層呼び出しを仲介するLogicクラス。
    Description:
        View依存を持たず、チケット保存・読込の委譲と5項目フォームデータの変換を行います。
    Example:
        fws_logic_chat_template_obj = FwsLogicChatTemplate()
        # -> <FwsLogicChatTemplate object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メイン画面Logicを初期化します。
        Description:
            内部で利用するチケット業務ロジックインスタンスを生成して保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_chat_template_obj = FwsLogicChatTemplate()
            # -> <FwsLogicChatTemplate object>
        """
        self._fws_business_chat_template_ticket_obj: (
            fws_business_chat_template_ticket.FwsBusinessChatTemplateTicket
        ) = fws_business_chat_template_ticket.FwsBusinessChatTemplateTicket()
        """fws_business_chat_template_ticket.FwsBusinessChatTemplateTicket - チケット業務ロジック"""
    #endregion

    #region Public Methods
    def save_ticket(
        self,
        form_data: fws_types_chat_template.FwsTicketFormData,
    ) -> fws_types_chat_template.FwsTicketRecord:
        """
        Summary:
            チケット入力データをBusiness層へ渡して保存します。
        Description:
            チケット業務ロジックの save_ticket を呼び出して結果を返却します。
        Args:
            form_data: fws_types_chat_template.FwsTicketFormData - 画面の5項目入力データ。
        Returns:
            fws_types_chat_template.FwsTicketRecord - 保存後のチケットレコード。
        Example:
            saved_record = fws_logic_chat_template_obj.save_ticket(form_data)
            # -> <FwsTicketRecord dict>
        """
        return self._fws_business_chat_template_ticket_obj.save_ticket(form_data)

    def load_ticket(
        self,
        ticket_number: str,
    ) -> fws_types_chat_template.FwsTicketRecord | None:
        """
        Summary:
            チケット番号を指定してBusiness層からチケットを読み込みます。
        Description:
            チケット業務ロジックの load_ticket を呼び出して結果を返却します。
        Args:
            ticket_number: str - 読込対象のチケット番号。
        Returns:
            fws_types_chat_template.FwsTicketRecord | None - 読込結果レコード。未登録時は None。
        Example:
            loaded_record = fws_logic_chat_template_obj.load_ticket("TKT-20260101-00001")
            # -> <FwsTicketRecord dict or None>
        """
        return self._fws_business_chat_template_ticket_obj.load_ticket(ticket_number)

    def get_ticket_candidates(
        self,
        ticket_number: str = "",
        urgency: str = "",
        prefecture: str = "",
        building_name: str = "",
    ) -> fws_types_chat_template.FwsTicketCandidates:
        """
        Summary:
            基本情報4項目の条件でBusiness層からチケット候補一覧を取得します。
        Description:
            チケット業務ロジックの get_ticket_candidates へ処理を委譲します。
        Args:
            ticket_number: str - 絞り込み対象のチケット番号。既定値は空文字。
            urgency: str - 絞り込み対象の緊急度。既定値は空文字。
            prefecture: str - 絞り込み対象の県域。既定値は空文字。
            building_name: str - 絞り込み対象のビル名。既定値は空文字。
        Returns:
            fws_types_chat_template.FwsTicketCandidates - 4項目の候補一覧辞書。
        Example:
            candidates = fws_logic_chat_template_obj.get_ticket_candidates(prefecture="東京")
            # -> <FwsTicketCandidates dict>
        """
        return self._fws_business_chat_template_ticket_obj.get_ticket_candidates(
            ticket_number=ticket_number,
            urgency=urgency,
            prefecture=prefecture,
            building_name=building_name,
        )

    def extract_ticket_form_data(
        self,
        parsed_data: fws_types_chat_template.FwsDescriptionImportData,
    ) -> fws_types_chat_template.FwsTicketFormData:
        """
        Summary:
            Description取込結果からメイン画面表示用の5項目を抽出します。
        Description:
            ticket_number、urgency、prefecture、building_name、description を抜き出して
            FwsTicketFormData 辞書として返却します。
        Args:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData - Description取込・分割結果。
        Returns:
            fws_types_chat_template.FwsTicketFormData - メイン画面反映用5項目データ。
        Example:
            form_data = fws_logic_chat_template_obj.extract_ticket_form_data(parsed_data)
            # -> <FwsTicketFormData dict>
        """
        return {
            "ticket_number": parsed_data["ticket_number"],
            "urgency": parsed_data["urgency"],
            "prefecture": parsed_data["prefecture"],
            "building_name": parsed_data["building_name"],
            "description": parsed_data["description"],
        }

    def record_to_form_data(
        self,
        ticket_record: fws_types_chat_template.FwsTicketRecord,
    ) -> fws_types_chat_template.FwsTicketFormData:
        """
        Summary:
            DBから読み込んだチケットレコードを画面表示用の5項目へ変換します。
        Description:
            FwsTicketRecord から画面表示項目のみを取り出して FwsTicketFormData 辞書として返却します。
        Args:
            ticket_record: fws_types_chat_template.FwsTicketRecord - 読込済みチケットレコード。
        Returns:
            fws_types_chat_template.FwsTicketFormData - メイン画面反映用5項目データ。
        Example:
            form_data = fws_logic_chat_template_obj.record_to_form_data(ticket_record)
            # -> <FwsTicketFormData dict>
        """
        return {
            "ticket_number": ticket_record["ticket_number"],
            "urgency": ticket_record["urgency"],
            "prefecture": ticket_record["prefecture"],
            "building_name": ticket_record["building_name"],
            "description": ticket_record["description"],
        }

    def has_description_differences(
        self,
        left_description: str,
        right_description: str,
    ) -> bool:
        """
        Summary:
            2つのDescription文字列の間に差分があるか判定します。
        Description:
            改行コード（CRLF/CR→LF）のみ正規化し、前後空白や改行をトリムせずに比較します。
        Args:
            left_description: str - 比較元のDescription文字列。
            right_description: str - 比較先のDescription文字列。
        Returns:
            bool - 差分があれば True、完全一致すれば False。
        Example:
            has_diff = fws_logic_chat_template_obj.has_description_differences("a\r\nb", "a\nb")
            print(has_diff)
            # -> False
        """
        normalized_left: str = left_description.replace("\r\n", "\n").replace("\r", "\n")
        normalized_right: str = right_description.replace("\r\n", "\n").replace("\r", "\n")
        return normalized_left != normalized_right
    #endregion
#endregion
