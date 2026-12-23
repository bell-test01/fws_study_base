"""
Summary:
    fws_lib 共通のCSV/TSV操作ユーティリティモジュール。
Description:
    CSV/TSV 形式のファイルを辞書リスト（list[dict[str, str]]）として
    読み込み・書き出しする汎用処理を提供します。
Attachment:
    なし
Version:
    5.9.0.0
"""
#region imports
from collections.abc import Mapping, Sequence
import csv
import os
from pathlib import Path
import tempfile
from typing import Any

from fws_lib.constant import fws_const_lib
#endregion


#region Public Functions
def read_csv_dicts(
    path: str | Path,
    encoding: str = "utf-8-sig",
    delimiter: str = ",",
) -> list[dict[str, str]]:
    """
    Summary:
        CSV/TSV ファイルを読み込み、各行を辞書としたリストを返します。
    Description:
        指定された文字コードおよび区切り文字でファイルを開き、
        1行目をヘッダキーとして各データ行を辞書（dict[str, str]）へ変換したリストを返します。
    Args:
        path: str | Path - 読み込み対象のファイルパス。
        encoding: str - ファイルの文字コード (デフォルト: "utf-8-sig")。
        delimiter: str - 列区切り文字 (デフォルト: ",")。
    Returns:
        list[dict[str, str]] - ヘッダ名をキー、セル文字列を値とする辞書のリスト。
    Raises:
        OSError - ファイルのオープンまたは読み込みに失敗した場合。
    Example:
        rows = read_csv_dicts("sample.csv")
        # -> [{'id': '1', 'name': 'Alice'}, {'id': '2', 'name': 'Bob'}]
    """
    target_path: Path = Path(path)
    # csv モジュール側で改行を正しく処理させるため newline="" で開く
    with target_path.open(mode="r", encoding=encoding, newline="") as csv_file:
        reader: csv.DictReader = csv.DictReader(csv_file, delimiter=delimiter)
        return [dict(row) for row in reader]


def write_csv_dicts(
    path: str | Path,
    rows: Sequence[Mapping[str, Any]],
    fieldnames: Sequence[str] | None = None,
    encoding: str = "utf-8-sig",
    delimiter: str = ",",
) -> None:
    """
    Summary:
        辞書のシーケンスを CSV/TSV ファイルとしてアトミックに書き出します。
    Description:
        親ディレクトリが存在しない場合は自動作成した上で、fws_json.save_json() に準拠した
        同一ディレクトリ一時ファイル・flush()・os.fsync()・クローズ確定後 os.replace() により
        ヘッダ行と各データ行をアトミックに保存します。保存失敗時は作成した一時ファイル（.tmp）を削除し、
        UnicodeEncodeError や PermissionError 等の本来の例外をそのまま送出します。
        fieldnames 省略時は rows 先頭要素のキー順をヘッダとして採用します。
    Args:
        path: str | Path - 出力先のファイルパス。
        rows: Sequence[Mapping[str, Any]] - 書き出す行データのシーケンス。
        fieldnames: Sequence[str] | None - 出力ヘッダ列名のシーケンス。省略時は先頭行のキー順を使用。
        encoding: str - 出力ファイルの文字コード (デフォルト: "utf-8-sig")。
        delimiter: str - 列区切り文字 (デフォルト: ",")。
    Returns:
        None - 戻り値なし。
    Raises:
        ValueError - fieldnames が空、または rows が空かつ fieldnames が未指定の場合。
        UnicodeEncodeError - 指定された文字コードでエンコードできない文字が含まれる場合。
        OSError - ディレクトリ作成・一時ファイル書き込み・置換（PermissionError 等を含む）に失敗した場合。
    Example:
        write_csv_dicts("sample.csv", [{"id": 1, "name": "Alice"}])
        # -> None (ヘッダ付き CSV ファイルへ書き出し)
    """
    resolved_fields: list[str] = (
        list(fieldnames)
        if fieldnames is not None
        else (list(rows[0].keys()) if rows else [])
    )
    if not resolved_fields:
        raise ValueError(
            f"{fws_const_lib.ERROR_PREFIX} fieldnames is required when rows is empty."
        )

    target_path: Path = Path(path).resolve()
    tmp_path: Path | None = None
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        # 同一ファイルシステム上で原子置換(os.replace)を行うため、保存先と同階層に一時ファイルを生成する
        # Windows 環境での余分な空行（\r\r\n）混入を防ぐため newline="" を指定する
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding=encoding,
            newline="",
            dir=target_path.parent,
            prefix=f".{target_path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as csv_file:
            tmp_path = Path(csv_file.name)
            writer: csv.DictWriter = csv.DictWriter(
                csv_file,
                fieldnames=resolved_fields,
                delimiter=delimiter,
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(rows)
            csv_file.flush()
            os.fsync(csv_file.fileno())
        # Windows 環境でファイルロック競合を防ぐため、with ブロックを抜けてクローズ確定後に置換する
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise
#endregion
