"""
Summary:
    チャットテンプレートアプリの型定義モジュール。
Description:
    Description取込・分割結果、チケット保存・読込データ（左ペイン階層含む）、
    マスタ参照、オンサイト履歴、時系列タスク、および機種注意事項画像の
    TypedDict 構造体を定義します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from typing import Any, TypedDict
#endregion

#region classes
class FwsDescriptionSubStep(TypedDict):
    """
    Summary:
        対応内容の子工程を表す型定義。
    Description:
        子工程番号（例: ①-1）と工程タイトルを保持します。
    Example:
        sub_step: FwsDescriptionSubStep = {"sub_no": "①-1", "title": "疎通確認"}
        # -> {'sub_no': '①-1', 'title': '疎通確認'}
    """

    sub_no: str
    """str - 子工程番号"""
    title: str
    """str - 子工程タイトル"""


class FwsDescriptionStep(TypedDict):
    """
    Summary:
        対応内容の親工程を表す型定義。
    Description:
        親工程番号（例: ①, 1.）、工程タイトル、および配下の子工程リストを保持します。
    Example:
        step: FwsDescriptionStep = {"step_no": "①", "title": "事前確認", "sub_steps": []}
        # -> {'step_no': '①', 'title': '事前確認', 'sub_steps': []}
    """

    step_no: str
    """str - 親工程番号"""
    title: str
    """str - 親工程タイトル"""
    sub_steps: list[FwsDescriptionSubStep]
    """list[FwsDescriptionSubStep] - 配下の子工程リスト"""


class FwsDescriptionPartSerial(TypedDict):
    """
    Summary:
        種別付きのパーツシリアル情報を表す型定義。
    Description:
        パーツシリアルの種別ラベル（例: スレッドシリアル, SFP）と
        シリアル番号文字列を保持します。
    Example:
        part_serial: FwsDescriptionPartSerial = {"label": "SFP", "serial_number": "ccc0001"}
        # -> {'label': 'SFP', 'serial_number': 'ccc0001'}
    """

    label: str
    """str - パーツシリアル種別"""
    serial_number: str
    """str - パーツシリアル番号"""


class FwsDescriptionDevice(TypedDict):
    """
    Summary:
        Descriptionから抽出した1台分の機器情報を表す型定義。
    Description:
        丸数字による機器番号と、ラック番号・ホスト名・機器種別・機器名・
        本体S/N・種別付きパーツシリアル一覧を保持します。
    Example:
        device: FwsDescriptionDevice = {
            "device_no": "①",
            "rack_name": "R01",
            "host_name": "srv-01",
            "device_type": "Router",
            "model_name": "Model-X",
            "serial_number": "SN-001",
            "part_serials": [{"label": "SFP", "serial_number": "ccc0001"}],
        }
        # -> <FwsDescriptionDevice dict>
    """

    device_no: str
    """str - 機器番号（例: ①、丸数字なしの単一機器は空文字）"""
    rack_name: str
    """str - ラック番号"""
    host_name: str
    """str - ホスト名"""
    device_type: str
    """str - 機器種別"""
    model_name: str
    """str - 機器名"""
    serial_number: str
    """str - 本体S/N"""
    part_serials: list[FwsDescriptionPartSerial]
    """list[FwsDescriptionPartSerial] - 種別付きパーツシリアル一覧"""


class FwsDescriptionImportData(TypedDict):
    """
    Summary:
        Description取込・分割処理の結果全体を表す型定義。
    Description:
        抽出したチケット番号、緊急度、Description原文ブロック、基本項目、
        機器情報リスト、予備品、対応内容タイトル、および親子工程リストを保持します。
    Example:
        data: FwsDescriptionImportData = {
            "ticket_number": "TKT-20260101-00001",
            "urgency": "high1",
            "description": "[メンテナンス詳細]\n080-5070-xxxx",
            "prefecture": "東京",
            "building_name": "本社ビル",
            "devices": [],
            "spare": "なし",
            "work_title": "定期メンテナンス",
            "steps": [],
        }
        # -> <FwsDescriptionImportData dict>
    """

    ticket_number: str
    """str - 抽出したチケット番号（未検出時は空文字）"""
    urgency: str
    """str - 緊急度（未検出時は空文字）"""
    description: str
    """str - 開始文字列から終了文字列までの抽出ブロック原文"""
    prefecture: str
    """str - 県域"""
    building_name: str
    """str - ビル名"""
    devices: list[FwsDescriptionDevice]
    """list[FwsDescriptionDevice] - 機器情報リスト"""
    spare: str
    """str - 予備品（複数行保持）"""
    work_title: str
    """str - 対応内容タイトル"""
    steps: list[FwsDescriptionStep]
    """list[FwsDescriptionStep] - 対応内容の親子工程リスト"""


class FwsTicketFormData(TypedDict):
    """
    Summary:
        メイン画面のチケット基本情報・Description入力データを表す型定義。
    Description:
        画面入出力およびDescription取込転記・保存入力で使用する5項目を保持します。
    Example:
        form_data: FwsTicketFormData = {
            "ticket_number": "TKT-20260101-00001",
            "urgency": "high1",
            "prefecture": "東京",
            "building_name": "本社ビル",
            "description": "line1\nline2",
        }
        # -> <FwsTicketFormData dict>
    """

    ticket_number: str
    """str - チケット番号"""
    urgency: str
    """str - 緊急度"""
    prefecture: str
    """str - 県域"""
    building_name: str
    """str - ビル名"""
    description: str
    """str - Description原文（View層では実改行）"""


class FwsTicketRecord(TypedDict):
    """
    Summary:
        tickets テーブルの1レコードを表す型定義。
    Description:
        チケット基本情報・Descriptionおよび作成日時・更新日時を保持します。
        description はDAO/DB境界ではエスケープ文字列、Business層より上位では実改行文字列を扱います。
    Example:
        record: FwsTicketRecord = {
            "ticket_number": "TKT-20260101-00001",
            "urgency": "high1",
            "prefecture": "東京",
            "building_name": "本社ビル",
            "description": "line1\nline2",
            "created_at": "2026-01-01 09:00:00",
            "updated_at": "2026-01-01 09:00:00",
        }
        # -> <FwsTicketRecord dict>
    """

    ticket_number: str
    """str - チケット番号（主キー）"""
    urgency: str
    """str - 緊急度"""
    prefecture: str
    """str - 県域"""
    building_name: str
    """str - ビル名"""
    description: str
    """str - Description本文"""
    created_at: str
    """str - 作成日時（YYYY-MM-DD HH:MM:SS）"""
    updated_at: str
    """str - 更新日時（YYYY-MM-DD HH:MM:SS）"""


class FwsTicketCandidates(TypedDict):
    """
    Summary:
        チケット基本情報4項目の相互絞り込み候補一覧を表す型定義。
    Description:
        tickets テーブルの検索条件に一致するレコードから抽出した、
        重複排除・空文字除外・ソート済みの各項目候補リストを保持します。
    Example:
        candidates: FwsTicketCandidates = {
            "urgencies": ["high1"],
            "ticket_numbers": ["TKT-20260101-00001"],
            "prefectures": ["東京"],
            "building_names": ["本社ビル"],
        }
        # -> <FwsTicketCandidates dict>
    """

    urgencies: list[str]
    """list[str] - 緊急度候補リスト"""
    ticket_numbers: list[str]
    """list[str] - チケット番号候補リスト"""
    prefectures: list[str]
    """list[str] - 県域候補リスト"""
    building_names: list[str]
    """list[str] - ビル名候補リスト"""


class FwsDescriptionDiffItem(TypedDict):
    """
    Summary:
        解析項目差分比較ツリーの1行分データを表す型定義。
    Description:
        DB保存内容と今回解析内容の比較結果および判定ステータスを保持します。
    Example:
        item: FwsDescriptionDiffItem = {
            "field_key": "building_name",
            "label": "ビル名",
            "db_value": "旧ビル",
            "new_value": "新ビル",
            "status": "変更",
        }
        # -> <FwsDescriptionDiffItem dict>
    """

    field_key: str
    """str - 基本項目強調対象キー（不要項目は空文字）"""
    label: str
    """str - ツリー表示用の項目ラベル"""
    db_value: str
    """str - DB保存内容側の値"""
    new_value: str
    """str - 今回解析内容側の値"""
    status: str
    """str - 判定ステータス（一致 / 変更 / 追加 / 削除）"""


class FwsDescriptionDiffDevice(TypedDict):
    """
    Summary:
        解析項目差分比較ツリーにおける機器1台分の比較結果を表す型定義。
    Description:
        機器見出し・全体ステータス・基本5属性の差分一覧・パーツS/N全体ステータスおよび差分一覧を保持します。
    Example:
        diff_device: FwsDescriptionDiffDevice = {
            "device_no": "①",
            "header_label": "① srv-01",
            "status": "一致",
            "attributes": [],
            "parts_status": "一致",
            "part_serials": [],
        }
        # -> <FwsDescriptionDiffDevice dict>
    """

    device_no: str
    """str - 機器番号（例: ①、単一機器は空文字）"""
    header_label: str
    """str - 機器親ノードの表示見出し"""
    status: str
    """str - 機器全体の判定ステータス（一致 / 相違あり / 追加 / 削除）"""
    attributes: list[FwsDescriptionDiffItem]
    """list[FwsDescriptionDiffItem] - 機器基本5属性の差分項目リスト"""
    parts_status: str
    """str - パーツS/N親ノードの判定ステータス（一致 / 相違あり）"""
    part_serials: list[FwsDescriptionDiffItem]
    """list[FwsDescriptionDiffItem] - パーツS/Nの差分項目リスト"""


class FwsDescriptionDiffStep(TypedDict):
    """
    Summary:
        解析項目差分比較ツリーにおける親工程1件分の比較結果を表す型定義。
    Description:
        親工程番号・タイトルの比較結果・行全体ステータスおよび配下の子工程差分リストを保持します。
    Example:
        diff_step: FwsDescriptionDiffStep = {
            "step_no": "①",
            "db_title": "事前確認",
            "new_title": "事前確認",
            "row_status": "一致",
            "sub_steps": [],
        }
        # -> <FwsDescriptionDiffStep dict>
    """

    step_no: str
    """str - 親工程番号"""
    db_title: str
    """str - DB保存内容側の親工程タイトル"""
    new_title: str
    """str - 今回解析内容側の親工程タイトル"""
    row_status: str
    """str - 子工程を含む親工程行の判定ステータス（一致 / 変更 / 相違あり / 追加 / 削除）"""
    sub_steps: list[FwsDescriptionDiffItem]
    """list[FwsDescriptionDiffItem] - 配下の子工程差分項目リスト"""


class FwsDescriptionDiffResult(TypedDict):
    """
    Summary:
        Description取込の4カテゴリ全体に対する差分比較結果を表す型定義。
    Description:
        基本情報・機器一覧・予備品・工程一覧それぞれの比較結果とステータス、
        および全体の差分有無フラグを非再帰構造で保持します。
    Example:
        diff_result: FwsDescriptionDiffResult = {
            "has_differences": False,
            "basic_status": "一致",
            "basic_items": [],
            "devices_status": "一致",
            "devices": [],
            "spare_status": "一致",
            "spare_items": [],
            "steps_status": "一致",
            "steps": [],
        }
        # -> <FwsDescriptionDiffResult dict>
    """

    has_differences: bool
    """bool - 4カテゴリのいずれかに差分がある場合は True"""
    basic_status: str
    """str - 基本情報カテゴリの判定ステータス（一致 / 相違あり）"""
    basic_items: list[FwsDescriptionDiffItem]
    """list[FwsDescriptionDiffItem] - 基本情報4項目の差分リスト"""
    devices_status: str
    """str - 機器一覧カテゴリの判定ステータス（一致 / 相違あり）"""
    devices: list[FwsDescriptionDiffDevice]
    """list[FwsDescriptionDiffDevice] - 機器一覧の差分リスト"""
    spare_status: str
    """str - 予備品カテゴリの判定ステータス（一致 / 相違あり）"""
    spare_items: list[FwsDescriptionDiffItem]
    """list[FwsDescriptionDiffItem] - 予備品行の差分リスト"""
    steps_status: str
    """str - 工程一覧カテゴリの判定ステータス（一致 / 相違あり）"""
    steps: list[FwsDescriptionDiffStep]
    """list[FwsDescriptionDiffStep] - 工程一覧の差分リスト"""


class FwsRSpareMasterRecord(TypedDict):
    """
    Summary:
        R指定予備品マスタ（master_r_spares）1件を表す型定義。
    Description:
        RM背番号・機種名・品名・説明・表示順を保持します。
    Example:
        spare: FwsRSpareMasterRecord = {
            "rm_number": "RM-0001",
            "model_name": "RTX1210",
            "item_name": "YAMAHA RTX1210 本体",
            "description": "YAMAHA RTX1210 本体（R指定予備品）",
            "sort_order": 10,
        }
        # -> <FwsRSpareMasterRecord dict>
    """

    rm_number: str
    """str - RM背番号"""
    model_name: str
    """str - 機種名"""
    item_name: str
    """str - 品名"""
    description: str
    """str - 説明文"""
    sort_order: int
    """int - 表示順"""


class FwsTaskTemplateRecord(TypedDict):
    """
    Summary:
        タスクテンプレートマスタ（master_task_templates）1件を表す型定義。
    Description:
        テンプレートID・分類名・タスク名・表示順を保持します。
    Example:
        tmpl: FwsTaskTemplateRecord = {
            "task_template_id": "T0006",
            "category_name": "手配",
            "task_name": "手配受領",
            "sort_order": 10,
        }
        # -> <FwsTaskTemplateRecord dict>
    """

    task_template_id: str
    """str - タスクテンプレートID"""
    category_name: str
    """str - 作業分類名"""
    task_name: str
    """str - 作業項目名"""
    sort_order: int
    """int - 表示順"""


class FwsTicketRSpareData(TypedDict):
    """
    Summary:
        チケット指定予備品1件を表す型定義。
    Description:
        交換予定パーツ配下に紐づく指定予備品のRM背番号・機種名・品名を保持します。
    Example:
        r_spare: FwsTicketRSpareData = {
            "rm_number": "RM-0002",
            "model_name": "RTX1220",
            "item_name": "YAMAHA RTX1220 本体",
        }
        # -> <FwsTicketRSpareData dict>
    """

    rm_number: str
    """str - RM背番号"""
    model_name: str
    """str - 機種名"""
    item_name: str
    """str - 品名"""


class FwsTicketPlannedPartData(TypedDict):
    """
    Summary:
        チケット交換予定パーツ1件を表す型定義。
    Description:
        パーツ名・シリアル番号・手順書ファイル名・配下の指定予備品リストを保持します。
    Example:
        part: FwsTicketPlannedPartData = {
            "part_name": "電源ユニット (PSU)",
            "serial_number": "SN-PSU-0001",
            "manual_file_name": "",
            "r_spares": [],
        }
        # -> <FwsTicketPlannedPartData dict>
    """

    part_name: str
    """str - パーツ名"""
    serial_number: str
    """str - シリアル番号"""
    manual_file_name: str
    """str - 手順書ファイル名"""
    r_spares: list[FwsTicketRSpareData]
    """list[FwsTicketRSpareData] - 指定予備品リスト"""


class FwsTicketDeviceData(TypedDict):
    """
    Summary:
        チケット機器明細1台分を表す型定義。
    Description:
        ラック名・ホスト名・機種名・筐体シリアル番号・配下の交換予定パーツリストを保持します。
    Example:
        device: FwsTicketDeviceData = {
            "rack_name": "R01",
            "hostname": "rt-01",
            "model_name": "RTX1220",
            "serial_number": "SN-001",
            "planned_parts": [],
        }
        # -> <FwsTicketDeviceData dict>
    """

    rack_name: str
    """str - ラック名"""
    hostname: str
    """str - ホスト名"""
    model_name: str
    """str - 機種名"""
    serial_number: str
    """str - 筐体シリアル番号"""
    planned_parts: list[FwsTicketPlannedPartData]
    """list[FwsTicketPlannedPartData] - 交換予定パーツリスト"""


class FwsTicketOnsiteSpareData(TypedDict):
    """
    Summary:
        チケットオンサイト報告予備品1件を表す型定義。
    Description:
        RM背番号・機種名・シリアル番号を保持します。
    Example:
        spare: FwsTicketOnsiteSpareData = {
            "rm_number": "RM-0002",
            "model_name": "RTX1220",
            "serial_number": "SN-OS-001",
        }
        # -> <FwsTicketOnsiteSpareData dict>
    """

    rm_number: str
    """str - RM背番号"""
    model_name: str
    """str - 機種名"""
    serial_number: str
    """str - シリアル番号"""


class FwsTicketEngineerMemberData(TypedDict):
    """
    Summary:
        オンサイト報告所属配下の保守員1名分を表す型定義。
    Description:
        保守員氏名・フリガナを保持します。
    Example:
        member: FwsTicketEngineerMemberData = {
            "engineer_name": "山田 太郎",
            "furigana": "ヤマダ タロウ",
        }
        # -> <FwsTicketEngineerMemberData dict>
    """

    engineer_name: str
    """str - 保守員氏名"""
    furigana: str
    """str - フリガナ"""


class FwsTicketAffiliationData(TypedDict):
    """
    Summary:
        オンサイト報告所属1件分を表す型定義。
    Description:
        所属名および配下の保守員リストを保持します。
    Example:
        affiliation: FwsTicketAffiliationData = {
            "affiliation_name": "東日本ネットワーク保守部",
            "members": [],
        }
        # -> <FwsTicketAffiliationData dict>
    """

    affiliation_name: str
    """str - 所属名"""
    members: list[FwsTicketEngineerMemberData]
    """list[FwsTicketEngineerMemberData] - 所属配下の保守員リスト"""


class FwsTicketOnsiteEngineerData(TypedDict):
    """
    Summary:
        チケットオンサイト報告保守員情報全体を表す型定義。
    Description:
        到着予定日時・事前出発日時・電話番号リスト・所属（保守員ネスト）リストを保持します。
    Example:
        engineer: FwsTicketOnsiteEngineerData = {
            "scheduled_arrival_at": "2026/04/01 10:00",
            "pre_departure_at": "2026/04/01 09:00",
            "phone_numbers": ["03-1234-5678"],
            "affiliations": [],
        }
        # -> <FwsTicketOnsiteEngineerData dict>
    """

    scheduled_arrival_at: str
    """str - 到着予定日時"""
    pre_departure_at: str
    """str - 事前出発日時"""
    phone_numbers: list[str]
    """list[str] - 連絡先電話番号リスト"""
    affiliations: list[FwsTicketAffiliationData]
    """list[FwsTicketAffiliationData] - 所属情報リスト"""


class FwsTicketFullData(TypedDict):
    """
    Summary:
        左ペイン全体（親チケット＋子8テーブル）を束ねたチケット完全データ型定義。
    Description:
        チケット基本情報・Description・機器明細・オンサイト報告予備品・オンサイト報告保守員情報を保持します。
    Example:
        full_data: FwsTicketFullData = {
            "ticket_number": "TKT-20260101-00001",
            "urgency": "high1",
            "prefecture": "東京都",
            "building_name": "本社ビル",
            "description": "",
            "created_at": "2026-01-01 09:00:00",
            "updated_at": "2026-01-01 09:00:00",
            "devices": [],
            "onsite_spares": [],
            "onsite_engineer": {
                "scheduled_arrival_at": "",
                "pre_departure_at": "",
                "phone_numbers": [],
                "affiliations": [],
            },
        }
        # -> <FwsTicketFullData dict>
    """

    ticket_number: str
    """str - チケット番号（主キー）"""
    urgency: str
    """str - 緊急度"""
    prefecture: str
    """str - 県域"""
    building_name: str
    """str - ビル名"""
    description: str
    """str - Description本文"""
    created_at: str
    """str - 作成日時（YYYY-MM-DD HH:MM:SS）"""
    updated_at: str
    """str - 更新日時（YYYY-MM-DD HH:MM:SS）"""
    devices: list[FwsTicketDeviceData]
    """list[FwsTicketDeviceData] - 機器明細リスト"""
    onsite_spares: list[FwsTicketOnsiteSpareData]
    """list[FwsTicketOnsiteSpareData] - オンサイト報告予備品リスト"""
    onsite_engineer: FwsTicketOnsiteEngineerData
    """FwsTicketOnsiteEngineerData - オンサイト報告保守員情報"""


class FwsEngineerHistoryCandidates(TypedDict):
    """
    Summary:
        過去チケット履歴から集約した保守員入力候補一覧を表す型定義。
    Description:
        所属名・保守員氏名・フリガナ・電話番号それぞれの重複排除・ソート済み候補リストを保持します。
    Example:
        history: FwsEngineerHistoryCandidates = {
            "affiliation_names": ["東日本ネットワーク保守部"],
            "engineer_names": ["山田 太郎"],
            "furiganas": ["ヤマダ タロウ"],
            "phone_numbers": ["03-1234-5678"],
        }
        # -> <FwsEngineerHistoryCandidates dict>
    """

    affiliation_names: list[str]
    """list[str] - 所属名候補リスト"""
    engineer_names: list[str]
    """list[str] - 保守員氏名候補リスト"""
    furiganas: list[str]
    """list[str] - フリガナ候補リスト"""
    phone_numbers: list[str]
    """list[str] - 電話番号候補リスト"""


class FwsTimelineTaskItemRecord(TypedDict):
    """
    Summary:
        時系列タスクカード明細項目（ticket_timeline_task_items）1行を表す型定義。
    Description:
        ネストした state_data 辞書をフラット化したキー列・値型・格納値を保持します。
    Example:
        item: FwsTimelineTaskItemRecord = {
            "section_key": "entry",
            "block_path": "",
            "part_key": "is_arrived",
            "value_type": "bool",
            "item_value": "1",
        }
        # -> <FwsTimelineTaskItemRecord dict>
    """

    section_key: str
    """str - セクション識別キー"""
    block_path: str
    """str - ネスト位置パス（ルート直下は空文字、配下はドット・添字表記）"""
    part_key: str
    """str - 項目キー"""
    value_type: str
    """str - 値型（bool / int / float / str / empty_list）"""
    item_value: str
    """str - 文字列化・エスケープ済み格納値"""


class FwsTimelineTaskRecord(TypedDict):
    """
    Summary:
        時系列タスクカード1件を表す型定義。
    Description:
        ヘッダ情報・メモ・DB明細リスト（items）・復元済み状態辞書（state_data）を保持します。
    Example:
        task: FwsTimelineTaskRecord = {
            "item_number": 0,
            "display_order": 0,
            "task_template_id": "T0006",
            "category_name": "手配",
            "task_name": "手配受領",
            "task_time": "10:00",
            "is_completed": False,
            "memo": "",
            "items": [],
            "state_data": {},
        }
        # -> <FwsTimelineTaskRecord dict>
    """

    item_number: int
    """int - タスク連番（チケット内一意）"""
    display_order: int
    """int - 画面表示順（0始まり）"""
    task_template_id: str
    """str - タスクテンプレートID"""
    category_name: str
    """str - 作業分類名"""
    task_name: str
    """str - 作業項目名"""
    task_time: str
    """str - タスク時刻（HH:MM 等）"""
    is_completed: bool
    """bool - 作業完了状態"""
    memo: str
    """str - メモ本文（Business層より上位は実改行）"""
    items: list[FwsTimelineTaskItemRecord]
    """list[FwsTimelineTaskItemRecord] - フラット化済み明細項目リスト"""
    state_data: dict[str, Any]
    """dict[str, Any] - 復元済みネスト状態辞書"""


class FwsDeviceNoteImage(TypedDict):
    """
    Summary:
        機種注意事項画像1件を表す型定義。
    Description:
        拡張子無しファイル名およびフルパス文字列を保持します。
    Example:
        image: FwsDeviceNoteImage = {
            "name": "attention_01",
            "path": "C:/notes/RTX1220/attention_01.png",
        }
        # -> <FwsDeviceNoteImage dict>
    """

    name: str
    """str - 拡張子無しファイル名"""
    path: str
    """str - 画像ファイルパス文字列"""
#endregion
