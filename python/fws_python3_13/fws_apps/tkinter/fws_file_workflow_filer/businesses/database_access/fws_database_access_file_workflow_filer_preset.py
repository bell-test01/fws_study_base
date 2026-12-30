"""
Summary:
    FWS 3ペインファイルワークフローのプリセットデータアクセスモジュール。
Description:
    workflow_presets テーブルおよび workflow_preset_source_blocks テーブルに対する
    単一コネクション・単一トランザクションの SQL 発行と TypedDict 変換を専門に担当します。
    業務ロジックは持たず、純粋な CRUD 操作のみを提供します。
Attachment:
    なし
Version:
    1.5.0.0
"""

#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_sqlite

from fws_apps.tkinter.fws_file_workflow_filer.constant import fws_types_file_workflow_filer
#endregion


#region classes
class FwsDatabaseAccessFileWorkflowFilerPreset:
    """
    Summary:
        workflow_presets および workflow_preset_source_blocks テーブルへのデータアクセスを担う DAO クラス。
    Description:
        SQLite データベース上のワークフロープリセット本体と参照元ブロック一覧の
        検索・登録更新・削除を単一トランザクションで行います。
    Example:
        fws_database_access_file_workflow_filer_preset_obj = (
            FwsDatabaseAccessFileWorkflowFilerPreset(
                Path("db/fws_file_workflow_filer.db")
            )
        )
        # -> <FwsDatabaseAccessFileWorkflowFilerPreset object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            対象 SQLite データベースパスを保持して DAO を初期化します。
        Args:
            db_path: Path - アプリケーション SQLite データベースファイルのパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_file_workflow_filer_preset_obj = (
                FwsDatabaseAccessFileWorkflowFilerPreset(
                    Path("db/fws_file_workflow_filer.db")
                )
            )
            # -> <FwsDatabaseAccessFileWorkflowFilerPreset object>
        """
        self._db_path: Path = db_path
        """Path - プリセットテーブルを格納する SQLite データベースパス"""
    #endregion

    #region Public Methods
    def select_all_preset_names(self) -> list[str]:
        """
        Summary:
            登録済みの全ワークフロープリセット名を昇順リストで取得します。
        Args:
            なし
        Returns:
            list[str] - 登録済みプリセット名リスト。
        Example:
            names = fws_database_access_file_workflow_filer_preset_obj.select_all_preset_names()
            # -> ['日次集計', '月次締め']
        """
        sql_text: str = (
            "SELECT preset_name FROM workflow_presets ORDER BY preset_name ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            rows: list[Any] = fws_sqlite_obj.execute_fetch_all(sql_text)
        return [row["preset_name"] for row in rows]

    def select_preset_by_name(
        self,
        preset_name: str,
    ) -> fws_types_file_workflow_filer.FwsWorkflowPreset | None:
        """
        Summary:
            指定名のワークフロープリセットと参照元ブロック一覧を結合取得します。
        Args:
            preset_name: str - 取得対象のプリセット名。
        Returns:
            fws_types_file_workflow_filer.FwsWorkflowPreset | None - 該当プリセット辞書。未存在時は None。
        Example:
            preset = fws_database_access_file_workflow_filer_preset_obj.select_preset_by_name("日次集計")
            # -> {'preset_name': '日次集計', 'source_blocks': [...], ...}
        """
        parent_sql: str = (
            "SELECT preset_name, work_root_dir, dest_root_dir, "
            "batch_file_path, created_at, updated_at "
            "FROM workflow_presets "
            "WHERE preset_name = ?;"
        )
        blocks_sql: str = (
            "SELECT block_type, title, target_value, height_lines, is_collapsed "
            "FROM workflow_preset_source_blocks "
            "WHERE preset_name = ? "
            "ORDER BY block_order ASC;"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            parent_row: Any = fws_sqlite_obj.execute_fetch_one(
                parent_sql, (preset_name,)
            )
            if parent_row is None:
                return None
            block_rows: list[Any] = fws_sqlite_obj.execute_fetch_all(
                blocks_sql, (preset_name,)
            )
        source_blocks: list[fws_types_file_workflow_filer.FwsSourceBlock] = [
            self._to_source_block_dict(row) for row in block_rows
        ]
        return {
            "preset_name": parent_row["preset_name"],
            "source_blocks": source_blocks,
            "work_root_dir": parent_row["work_root_dir"],
            "dest_root_dir": parent_row["dest_root_dir"],
            "batch_file_path": parent_row["batch_file_path"],
            "created_at": parent_row["created_at"],
            "updated_at": parent_row["updated_at"],
        }

    def upsert_preset(
        self,
        preset_name: str,
        source_blocks: list[fws_types_file_workflow_filer.FwsSourceBlock],
        work_root_dir: str,
        dest_root_dir: str,
        batch_file_path: str,
    ) -> None:
        """
        Summary:
            ワークフロープリセット本体と参照元ブロック一覧を単一トランザクションで保存します。
        Description:
            親テーブルを UPSERT 後、子テーブルの該当プリセット行を全削除して
            表示順（0始まり block_order）で再登録します。
        Args:
            preset_name: str - プリセット名。
            source_blocks: list[fws_types_file_workflow_filer.FwsSourceBlock] - 保存する参照元ブロック一覧。
            work_root_dir: str - 作業領域（中央ペイン）ルートディレクトリパス。
            dest_root_dir: str - 出力先（右ペイン）ルートディレクトリパス。
            batch_file_path: str - 実行バッチ／VBSファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_database_access_file_workflow_filer_preset_obj.upsert_preset(
                "日次集計",
                [{"block_type": "DIRTREE", "title": "", "target_value": "C:/src", "height_lines": 8, "is_collapsed": False}],
                "C:/work",
                "C:/dest",
                "C:/tools/run.bat",
            )
            # -> None
        """
        upsert_parent_sql: str = (
            "INSERT INTO workflow_presets ("
            "preset_name, work_root_dir, dest_root_dir, batch_file_path"
            ") VALUES (?, ?, ?, ?) "
            "ON CONFLICT(preset_name) DO UPDATE SET "
            "work_root_dir = excluded.work_root_dir, "
            "dest_root_dir = excluded.dest_root_dir, "
            "batch_file_path = excluded.batch_file_path, "
            "updated_at = datetime('now', 'localtime');"
        )
        delete_blocks_sql: str = (
            "DELETE FROM workflow_preset_source_blocks WHERE preset_name = ?;"
        )
        insert_block_sql: str = (
            "INSERT INTO workflow_preset_source_blocks ("
            "preset_name, block_order, block_type, title, "
            "target_value, height_lines, is_collapsed"
            ") VALUES (?, ?, ?, ?, ?, ?, ?);"
        )
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(
                upsert_parent_sql,
                (preset_name, work_root_dir, dest_root_dir, batch_file_path),
            )
            fws_sqlite_obj.execute_non_query(delete_blocks_sql, (preset_name,))
            for idx, block in enumerate(source_blocks):
                fws_sqlite_obj.execute_non_query(
                    insert_block_sql,
                    (
                        preset_name,
                        idx,
                        block["block_type"],
                        block["title"],
                        block["target_value"],
                        block["height_lines"],
                        1 if block["is_collapsed"] else 0,
                    ),
                )

    def delete_preset(self, preset_name: str) -> int:
        """
        Summary:
            指定名のワークフロープリセットおよび紐づく参照元ブロックを単一トランザクションで削除します。
        Args:
            preset_name: str - 削除対象のプリセット名。
        Returns:
            int - 親テーブルから削除された行数（未存在時は 0）。
        Example:
            deleted_count = fws_database_access_file_workflow_filer_preset_obj.delete_preset("日次集計")
            # -> 1
        """
        delete_blocks_sql: str = (
            "DELETE FROM workflow_preset_source_blocks WHERE preset_name = ?;"
        )
        delete_parent_sql: str = "DELETE FROM workflow_presets WHERE preset_name = ?;"
        with fws_sqlite.FwsSqlite(self._db_path) as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query(delete_blocks_sql, (preset_name,))
            return fws_sqlite_obj.execute_non_query(
                delete_parent_sql, (preset_name,)
            )
    #endregion

    #region Private Methods
    @staticmethod
    def _to_source_block_dict(
        row: Any,
    ) -> fws_types_file_workflow_filer.FwsSourceBlock:
        """
        Summary:
            子テーブルの SQLite 行オブジェクトを FwsSourceBlock 辞書へ変換します。
        Args:
            row: Any - SELECT クエリから取得した sqlite3.Row オブジェクト。
        Returns:
            fws_types_file_workflow_filer.FwsSourceBlock - 変換後のブロック定義辞書。
        """
        return {
            "block_type": row["block_type"],
            "title": row["title"],
            "target_value": row["target_value"],
            "height_lines": int(row["height_lines"]),
            "is_collapsed": bool(row["is_collapsed"]),
        }
    #endregion
#endregion
