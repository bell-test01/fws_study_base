"""
Summary:
    fws_lib 共通のJSON操作ユーティリティモジュール。
Description:
    JSON 形式のファイル読み込み、書き出し、部分更新、セクション単位の安全読込・
    再読込マージ保存、デフォルト補完等の操作を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import copy
import json
from pathlib import Path
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_file
#endregion


#region Public Methods
def load_json(
    path: str | Path,
    defaults: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Summary:
        JSON ファイルを読み込み、辞書として返します。
    Description:
        指定されたファイルからJSONデータをパースし、辞書型で返します。
        ファイルが存在しない場合は defaults のディープコピー（未指定時は空の辞書）を返します。
        defaults が指定されている場合は不足キーを再帰的に補完した辞書を返します。
    Args:
        path: str | Path - 対象のファイルパス。
        defaults: dict[str, Any] | None - ファイル未存在時やキー不足時に補完するデフォルト設定辞書。
    Returns:
        dict[str, Any] - パースおよび補完された JSON データ。
    Example:
        load_json("config.json", defaults={"timeout": 30, "theme": "light"})
        # -> {'timeout': 30, 'theme': 'light'}
    """
    if not fws_file.is_exists_path(path):
        # 呼び出し元によるデフォルト辞書破壊を防ぐためディープコピーを返却
        return copy.deepcopy(defaults) if defaults is not None else {}

    content: str = fws_file.read_text_all(path, fws_const_lib.ENCODING_TYPE_UTF_8)
    loaded: Any = json.loads(content)

    if not isinstance(loaded, dict):
        raise ValueError(f"{fws_const_lib.ERROR_PREFIX} JSON root must be a dict at {path}")

    if defaults is not None:
        # 既存設定を保持しつつ、バージョンアップ等で追加された不足キーのみを再帰補完
        return _merge_defaults(defaults, loaded)
    return loaded


def save_json(path: str | Path, data: dict[str, Any], indent: int = 4) -> None:
    """
    Summary:
        辞書データを JSON ファイルとしてアトミックに保存します。
    Description:
        与えられた辞書データをJSON形式で整形し、fws_file.open_atomic_write() を用いて
        親ディレクトリの自動作成・同一ディレクトリ一時ファイル・flush・fsync・
        クローズ確定後 os.replace() によるアトミック保存を行います。
    Args:
        path: str | Path - 保存先のファイルパス。
        data: dict[str, Any] - 保存するデータ。
        indent: int - JSON のインデント (デフォルト: 4)。
    Returns:
        None - 戻り値なし。
    Example:
        save_json("config.json", {"timeout": 30, "theme": "dark"})
        # -> None (JSONファイルへアトミック保存)
    """
    content: str = json.dumps(data, indent=indent, ensure_ascii=False)
    with fws_file.open_atomic_write(
        path, encoding=fws_const_lib.ENCODING_TYPE_UTF_8
    ) as tmp_file:
        tmp_file.write(content)


def update_json_value(path: str | Path, key: str, value: Any, indent: int = 4) -> None:
    """
    Summary:
        JSONファイルの特定のキーの値を更新します。
    Description:
        既存のJSONを読み込み、指定されたキーの値を上書き（または追加）して保存します。
    Args:
        path: str | Path - 対象のファイルパス。
        key: str - 更新するキー。
        value: Any - 設定する値。
        indent: int - JSON のインデント (デフォルト: 4)。
    Returns:
        None - 戻り値なし。
    Example:
        update_json_value("config.json", "timeout", 60)
        # -> None (timeout キーを 60 に更新して保存)
    """
    data: dict[str, Any] = load_json(path)
    data[key] = value
    save_json(path, data, indent)


def load_json_section(
    path: str | Path,
    section: str,
    defaults: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Summary:
        JSON ファイル内の指定セクション辞書を安全に読み込み、必要に応じて既定値で再帰補完します。
    Description:
        セクション名を検証した上でファイル全体を読み込み、未存在・読込エラー・JSON破損・非辞書ルート時は
        空ルートとして扱います。対象セクションが辞書型であれば defaults（指定時）で不足キーを
        再帰補完マージし、未存在または非辞書の場合は defaults のディープコピー（未指定時は空辞書）を返却します。
    Args:
        path: str | Path - 対象の JSON ファイルパス。
        section: str - 読み込むセクションキー名（空文字・空白のみ不可）。
        defaults: dict[str, Any] | None - 不足キー補完およびフォールバック用の既定辞書（省略可）。
    Returns:
        dict[str, Any] - 読み込み・補完済みのセクション辞書。
    Raises:
        ValueError - section が空文字または空白のみの場合。
    Example:
        section_data = load_json_section("data/session.json", "main", defaults={"width": 800})
        # -> {'width': 800}
    """
    _validate_section(section)
    root_data: dict[str, Any] = _load_root_dict_safe(path)
    raw_section: Any = root_data.get(section)
    if isinstance(raw_section, dict):
        if defaults is not None:
            return _merge_defaults(defaults, raw_section)
        return copy.deepcopy(raw_section)
    return copy.deepcopy(defaults) if defaults is not None else {}


def save_json_section(
    path: str | Path,
    section: str,
    data: dict[str, Any],
    indent: int = 4,
) -> None:
    """
    Summary:
        JSON ファイル内の指定セクション辞書のみを最新ファイルへ再読込マージしてアトミック保存します。
    Description:
        セクション名を検証し、保存直前に最新 JSON ファイル全体を再読込した上で
        対象セクションのみを data のディープコピーで差し替えて save_json() により保存します。
        他セクションの直前保存内容が上書き消失する Lost Update を防止します。
    Args:
        path: str | Path - 保存先の JSON ファイルパス。
        section: str - 保存するセクションキー名（空文字・空白のみ不可）。
        data: dict[str, Any] - 対象セクションへ保存する辞書データ。
        indent: int - JSON のインデント幅（既定値は 4）。
    Returns:
        None - 戻り値なし。
    Raises:
        ValueError - section が空文字または空白のみの場合。
    Example:
        save_json_section("data/session.json", "main", {"width": 1024})
        # -> None（他セクションを保持したまま main セクションのみアトミック保存）
    """
    _validate_section(section)
    # 他セクションの直前保存を消さないよう保存直前に最新ルート辞書を再読込して対象セクションのみ差し替える
    root_data: dict[str, Any] = _load_root_dict_safe(path)
    root_data[section] = copy.deepcopy(data)
    save_json(path, root_data, indent)
#endregion


#region Private Methods
def _merge_defaults(
    defaults: dict[str, Any],
    loaded: dict[str, Any],
) -> dict[str, Any]:
    """
    Summary:
        デフォルト設定辞書に読み込み済み設定を再帰的に上書きマージします。
    Description:
        defaults をディープコピーした辞書をベースに、loaded のキーと値を再帰的に上書きします。
        双方の値が辞書型である場合のみネスト内部まで再帰的にマージします。
    Args:
        defaults: dict[str, Any] - 基準となるデフォルト設定辞書。
        loaded: dict[str, Any] - ファイルから読み込んだ設定辞書。
    Returns:
        dict[str, Any] - デフォルト値で不足キーを補完した新しい辞書。
    """
    merged: dict[str, Any] = copy.deepcopy(defaults)
    for key, value in loaded.items():
        base_value: Any = merged.get(key)
        # 双方とも辞書の場合のみネスト内部を再帰マージし、それ以外は読み込み値で丸ごと上書き
        if isinstance(base_value, dict) and isinstance(value, dict):
            merged[key] = _merge_defaults(base_value, value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _validate_section(section: str) -> None:
    """
    Summary:
        JSON セクション名が有効な非空文字列か検証します。
    Description:
        空文字または空白のみのセクション名が指定された場合に ValueError を送出します。
    Args:
        section: str - 検証対象のセクションキー名。
    Returns:
        None - 戻り値なし。
    Raises:
        ValueError - section が空文字または空白のみの場合。
    """
    if not section.strip():
        raise ValueError("section には空でないセクション名を指定してください。")


def _load_root_dict_safe(path: str | Path) -> dict[str, Any]:
    """
    Summary:
        JSON ファイル全体のルート辞書を安全に読み込みます。
    Description:
        ファイル未存在・読込エラー・JSON破損の場合は空辞書を返却します。
    Args:
        path: str | Path - 対象の JSON ファイルパス。
    Returns:
        dict[str, Any] - 読み込んだルート辞書。失敗時は空辞書。
    """
    try:
        return load_json(path)
    except (OSError, ValueError):
        return {}
#endregion
