"""
Summary:
    fws_lib 共通のJSON操作ユーティリティモジュール。
Description:
    JSON 形式のファイル読み込み、書き出し、部分更新、デフォルト補完等の操作を提供します。
Attachment:
    なし
Version:
    2.6.0.0
"""
#region imports
import copy
import json
import os
from pathlib import Path
import tempfile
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

    try:
        content: str = fws_file.read_text_all(path, fws_const_lib.ENCODING_TYPE_UTF_8)
        loaded: Any = json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(f"{fws_const_lib.ERROR_PREFIX} Failed to parse JSON at {path}: {e}")
    except OSError as e:
        raise OSError(f"{fws_const_lib.ERROR_PREFIX} Failed to read file at {path}: {e}")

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
        与えられた辞書データをJSON形式で整形し、親ディレクトリを自動作成した上で
        保存先と同一ディレクトリに一時ファイルを作成・フラッシュ・fsync し、
        クローズ確定後に os.replace() で置換することで書き込み途中の破損を防止します。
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
    target_path: Path = Path(path).resolve()
    content: str = json.dumps(data, indent=indent, ensure_ascii=False)
    tmp_path: Path | None = None
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        # 同一ファイルシステム上で原子置換(os.replace)を行うため、保存先と同階層に一時ファイルを生成する
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding=fws_const_lib.ENCODING_TYPE_UTF_8,
            dir=target_path.parent,
            prefix=f".{target_path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(content)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        # Windows環境でファイルロック競合を防ぐため、withブロックを抜けてクローズ確定後に置換する
        os.replace(tmp_path, target_path)
    except OSError as e:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise OSError(f"{fws_const_lib.ERROR_PREFIX} Failed to write file at {path}: {e}") from e
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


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
#endregion
