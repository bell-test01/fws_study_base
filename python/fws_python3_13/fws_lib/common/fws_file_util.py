"""
Summary:
    fws_lib 共通のファイルシステムユーティリティ。
Description:
    ファイルやディレクトリの操作に関する便利なラッパー関数を提供します。
Attachment:
    なし
Version:
    1.17.0.0
"""
from collections.abc import Sequence
import fnmatch
import shutil
import os
from pathlib import Path
from typing import Literal
EncodingType = Literal[
    "utf-8",
    "utf-8-sig",
    "cp932",
    "shift_jis",
    "euc-jp",
]


#-------------------------------------------
#textutliMethodを作成するときに使いたい要素、
#WriteMode = Literal["w", "a", "write", "append"]
#-------------------------------------------

#region PablicMethod
def is_exists_path(target_path:str|Path) -> bool:
    """
    Summary:
        指定されたパス（ファイルまたはディレクトリ）が存在するか検証する
    Description:
        指定されたパスが存在する場合、Trueを返す。存在しない場合は False を返す。
    Args:
        target_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - 存在していれば True、存在しない（または権限不足等でアクセス不能な）場合は False
    """
    return Path(target_path).exists()

def is_file(target_file_path:str|Path) -> bool:
    """
    Summary:
        指定されたパスがファイルであるか検証する
    Description:
        指定されたパスがファイルである場合、Trueを返す。それ以外は False を返す。
    Args:
        target_file_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - ファイルであれば True、それ以外は False
    """
    return Path(target_file_path).is_file()

def is_dir(target_dir_path:str|Path) -> bool:
    """
    Summary:
        指定されたパスがディレクトリであるか検証する
    Description:
        指定されたパスがディレクトリである場合、Trueを返す。それ以外は False を返す。
    Args:
        target_dir_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - ディレクトリであれば True、それ以外は False
    """
    return Path(target_dir_path).is_dir()

def get_absolute_path(target_path:str|Path) -> str:
    """
    Summary:
        指定されたパスを絶対パスに変換する
    Args:
        target_path: str|Path - 対象のパス（文字列またはPathオブジェクト）
    Returns:
        str - 絶対パスの文字列
    """
    return str(Path(target_path).resolve())

def get_file_name(target_file_path:str|Path,is_with_extension:bool=True) -> str:
    """
    Summary:
        指定されたパスからファイル名を取得する
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
        is_with_extension: bool - 拡張子を含むかどうか
    Returns:
        str - ファイル名
    """
    file_name:str = ""
    #拡張子取得有無判定を実施する。
    if is_with_extension:
        #拡張子取得ありの場合、拡張子含めて返す。
        file_name = Path(target_file_path).name
    else:
        #拡張子取得なしの場合、拡張子を除いて返す。
        file_name = Path(target_file_path).stem

    return file_name

def read_text_all(target_file_path:str|Path,encoding_type:EncodingType="utf-8") -> str:
    """
    Summary:
        指定されたパスのファイルをテキストとして全て読み込む
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
    Returns:
        str - ファイルの内容
    Description:
        指定されたパスのファイルをテキストとして全て読み込む。
    """
    return Path(target_file_path).read_text(encoding_type)

def write_text_all(target_file_path:str|Path,text:str,encoding_type:EncodingType="utf-8") -> None:
    """
    Summary:
        指定されたパスにテキストを書き込む
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
        text: str - 書き込む内容
    Returns:
        None - 戻り値なし。
    Description:
        指定されたパスにテキストを書き込む。
    """
    Path(target_file_path).write_text(text,encoding_type)

def copy_file(source_file_path:str|Path,destination_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスのファイルをコピーする
    Args:
        source_file_path: str|Path - コピー元のファイルパス（文字列またはPathオブジェクト）
        destination_file_path: str|Path - コピー先のファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Description:
        指定されたパスのファイルをコピーする。
    """
    shutil.copy2(source_file_path, destination_file_path)

def move_file(source_file_path:str|Path,destination_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスのファイルを移動する
    Args:
        source_file_path: str|Path - 移動元のファイルパス（文字列またはPathオブジェクト）
        destination_file_path: str|Path - 移動先のファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Description:
        指定されたパスのファイルを移動する。
    """
    shutil.move(source_file_path, destination_file_path)

def execute_file_or_dir_for_win(target_file_path: str | Path) -> bool:
    """
    Summary:
        OSの関連付けに従ってファイルを既定のアプリケーションで実行（オープン）する
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
    Returns:
        bool - True(ファイル実行を試みる)/False(実行失敗)
    """
    if not is_exists_path(target_file_path):
        return False

    os.startfile(get_absolute_path(target_file_path))
    return True

def create_dir(target_dir_path:str|Path,is_create_parents:bool=True,is_exist_ok:bool = True)-> None:
    """
    Summary:
        指定されたパスにディレクトリを作成する
    Args:
        target_dir_path: str|Path - ディレクトリパス（文字列またはPathオブジェクト）
        is_create_parents: bool - 親ディレクトリが存在しない場合に作成するかどうか
        is_exist_ok: bool - ディレクトリが既に存在する場合にエラーとしないかどうか
    Returns:
        None - 戻り値なし。
    Description:
        指定されたパスにディレクトリを作成する。
        親ディレクトリが存在しない場合は、親ディレクトリも作成する（is_create_parents=Trueの場合）
        ディレクトリが既に存在する場合、エラーとしない（is_exist_ok=Trueの場合）
    """
    Path(target_dir_path).mkdir(parents=is_create_parents,exist_ok=is_exist_ok)

def create_empty_file(target_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスに空のファイルを作成する
    Args:
        target_file_path: str|Path - ファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Description:
        指定されたパスに空のファイルを作成する。
    """
    Path(target_file_path).touch(exist_ok=True)

def string_to_path(target_path:str) -> Path:
    """
    Summary:
        文字列またはPathオブジェクトを、前後のクォーテーションや空白を除去して安全な Path に変換します。
    Args:
        target_path: str - 対象のパス
    Returns:
        Path - 正規化された Path オブジェクト
    """    
    # 前後の空白、ダブルクォーテーション、シングルクォーテーションを除去
    cleaned_str = str(target_path).strip().strip('"\'')
    return Path(cleaned_str)

def _matches_dir_segment(dir_name_lower: str, segment_pattern: str) -> bool:
    """
    Summary:
        単一ディレクトリ名がセグメントパターンに一致するか判定します。
    Description:
        パターンにワイルドカード（* または ?）が含まれる場合は fnmatchcase で一致判定を行い、
        含まれない場合は小文字化済みの部分一致で判定します。
    Args:
        dir_name_lower: str - 小文字化済みのディレクトリ名。
        segment_pattern: str - 小文字化済みのパターン文字列。
    Returns:
        bool - 一致する場合は True、一致しない場合は False。
    """
    if "*" in segment_pattern or "?" in segment_pattern:
        return fnmatch.fnmatchcase(dir_name_lower, segment_pattern)
    return segment_pattern in dir_name_lower


def _matches_dir_patterns(rel_parts: tuple[str, ...], patterns: list[str]) -> bool:
    """
    Summary:
        起点からの相対ディレクトリパス列が階層パターン列に一致するか判定します。
    Description:
        対象ディレクトリ名（rel_parts[-1]）が最終パターン（patterns[-1]）に一致し、
        かつ親階層パス列（rel_parts[:-1]）に patterns[:-1] が出現順序通り含まれるかを判定します。
    Args:
        rel_parts: tuple[str, ...] - 起点ディレクトリからの相対パスパーツ列。
        patterns: list[str] - 小文字化済みの階層パターン文字列リスト。
    Returns:
        bool - 条件に一致する場合は True、一致しない場合は False。
    """
    if not _matches_dir_segment(rel_parts[-1].lower(), patterns[-1]):
        return False

    parent_patterns: list[str] = patterns[:-1]
    if not parent_patterns:
        return True

    pattern_idx: int = 0
    for part in rel_parts[:-1]:
        if _matches_dir_segment(part.lower(), parent_patterns[pattern_idx]):
            pattern_idx += 1
            if pattern_idx == len(parent_patterns):
                return True
    return False


def search_dirs_by_keyword(
    root_dir: str | Path,
    keyword: str,
    max_depth: int = 1,
) -> list[Path]:
    """
    Summary:
        起点ディレクトリ配下からキーワード（階層区切り・ワイルドカード対応）に一致するディレクトリを指定階層まで探索します。
    Description:
        起点ディレクトリ直下を深さ 1 として max_depth 階層までのディレクトリを対象に、
        区切り文字（\\ または /）で分割したパターン列（ワイルドカード * / ? または部分一致、大文字小文字無視）で検索し、
        昇順ソート済みの Path リストを返却します。
        有効なパターンが空の場合、max_depth が 1 未満の場合、または起点ディレクトリが存在しない場合は空リストを返却します。
    Args:
        root_dir: str | Path - 探索の起点ディレクトリパス。
        keyword: str - 検索キーワード文字列（\\ または / 区切りおよび * / ? ワイルドカード指定可）。
        max_depth: int - 探索する最大階層数（起点直下が 1）。デフォルトは 1。
    Returns:
        list[Path] - 条件に一致したディレクトリの昇順ソート済み Path リスト。
    """
    patterns: list[str] = [
        part.strip().lower()
        for part in keyword.replace("/", "\\").split("\\")
        if part.strip()
    ]
    root_path: Path = Path(root_dir)
    if not patterns or max_depth < 1 or not root_path.is_dir():
        return []

    matched_dirs: list[Path] = []
    current_dirs: list[Path] = [root_path]
    for _ in range(max_depth):
        next_dirs: list[Path] = []
        for current_dir in current_dirs:
            try:
                entries = current_dir.iterdir()
            except OSError:
                continue
            for entry in entries:
                if entry.is_dir():
                    next_dirs.append(entry)
                    rel_parts: tuple[str, ...] = entry.relative_to(root_path).parts
                    if _matches_dir_patterns(rel_parts, patterns):
                        matched_dirs.append(entry)
        if not next_dirs:
            break
        current_dirs = next_dirs

    return sorted(matched_dirs)


def find_first_dir_by_path_segments(
    root_dir: str | Path,
    segment_keywords: Sequence[str],
) -> Path | None:
    """
    Summary:
        階層ごとのキーワード配列に従い、各階層で最初に一致したディレクトリを辿って最終パスを返却します。
    Description:
        segment_keywords の各要素を前後空白除去・小文字化して階層パターンとし、
        root_dir を起点に os.scandir で各階層を先頭から走査して最初に一致した1ディレクトリへ降下します。
        ソートや他候補へのバックトラックは行わず、途中の階層で一致なしまたはアクセス失敗（OSError）となった場合、
        もしくは segment_keywords が空または空文字セグメントを含む場合は即座に None を返却します。
    Args:
        root_dir: str | Path - 探索の起点ディレクトリパス。
        segment_keywords: Sequence[str] - 上位階層から順に指定するディレクトリ名検索パターン列。
    Returns:
        Path | None - 最終階層で一致したディレクトリの Path。見つからない場合は None。
    """
    patterns: list[str] = [part.strip().lower() for part in segment_keywords]
    if not patterns or any(not pattern for pattern in patterns):
        return None

    current_dir: Path = Path(root_dir)
    for pattern in patterns:
        matched_dir: Path | None = None
        try:
            with os.scandir(current_dir) as entries:
                for entry in entries:
                    if (
                        entry.is_dir(follow_symlinks=False)
                        and _matches_dir_segment(entry.name.lower(), pattern)
                    ):
                        matched_dir = Path(entry.path)
                        break
        except OSError:
            return None

        if matched_dir is None:
            return None
        current_dir = matched_dir

    return current_dir

#endregion PablicMethod

