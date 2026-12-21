"""
Summary:
    チャットテンプレートアプリの型定義モジュール。
Description:
    Description取込・分割結果およびチケット保存・読込データを受け渡すための
    TypedDict 構造体を定義します。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from typing import TypedDict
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
#endregion
