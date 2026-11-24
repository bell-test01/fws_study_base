-- 初期マスタデータ投入（機器機種マスタ）
INSERT OR IGNORE INTO fws_mst_r.mst_device_models (model_id, model_name, sort_order) VALUES
('M0001', 'RTX1210', 10),
('M0002', 'RTX1220', 20),
('M0003', 'Catalyst 2960', 30),
('M0004', 'Catalyst 9200', 40),
('M0005', 'SRX300', 50),
('M0006', 'FortiGate 60F', 60);

-- 初期マスタデータ投入（タスクテンプレートマスタ）
INSERT OR IGNORE INTO fws_mst_r.mst_task_templates (task_template_id, category_name, task_name, sort_order) VALUES
('T0006', '手配', '手配受領', 10),
('T0007', '手配', '手順書確認', 20),
('T0008', '現地対応', '現地対応', 30);

-- 初期マスタデータ投入（タスクチェックリストテンプレートマスタ）
INSERT OR IGNORE INTO fws_mst_r.mst_task_checklist_templates (checklist_template_id, task_template_id, category_name, task_name, item_seq, title, display_text, append_text, extra_builder, extra_data) VALUES
('C0021', 'T0006', '手配', '手配受領', 1, '手配開始報告', '手配開始報告実施した。', 'NOC ⇒ A
・手配開始報告実施', 'readonly_entry', '{"label": "・手配開始報告実施", "text": "手配開始いたします"}'),
('C0022', 'T0006', '手配', '手配受領', 2, '次のアクション指示', '故障票に次のアクションを転記した。', '', 'template_text', '{"text": "■次のアクション\n・", "append_mode": "raw"}'),
('C0023', 'T0007', '手配', '手順書確認', 1, '手順書確認', '手順書確認実施した。', 'NOC ⇒ A
・手順書確認実施', 'template_text', '{"text": "本件利用の手順書は以下で相違ないでしょうか。\n・", "append_mode": "base"}'),
('C0024', 'T0007', '手配', '手順書確認', 2, '次のアクション指示', '故障票に次のアクションを転記した。', '', 'template_text', '{"text": "■次のアクション\n・", "append_mode": "raw"}'),
('C0025', 'T0008', '現地対応', '現地対応', 1, '事前準備', '事前準備報告を実施した。', '事前準備報告実施', 'onsite_prep', ''),
('C0026', 'T0008', '現地対応', '現地対応', 2, '作業開始', '作業工程が全て完了した。', '作業工程完了', 'onsite_work', ''),
('C0027', 'T0008', '現地対応', '現地対応', 3, '退局指示', '退局指示を実施した。', '退局指示実施', 'text_only', '{"label": "現地からの指摘", "append_mode": "base"}');

-- 初期マスタデータ投入（交換パーツマスタ）
INSERT OR IGNORE INTO fws_mst_r.mst_parts (part_id, part_name, sort_order) VALUES
('P0001', '本体（シャーシ）', 10),
('P0002', '電源ユニット (PSU)', 20),
('P0003', 'ファンユニット (FAN)', 30),
('P0004', 'SFP / SFP+ モジュール', 40),
('P0005', 'ラインカード / 拡張モジュール', 50),
('P0006', 'ACアダプタ', 60),
('P0007', '電源ケーブル', 70),
('P0008', 'LANケーブル', 80),
('P0009', 'コンソールケーブル', 90);

-- 初期マスタデータ投入（R指定予備品マスタ）
INSERT OR IGNORE INTO fws_mst_r.mst_r_spares (rm_number, model_name, description, sort_order) VALUES
('RM-0001', 'RTX1210', 'YAMAHA RTX1210 本体（R指定予備品）', 10),
('RM-0002', 'RTX1220', 'YAMAHA RTX1220 本体（R指定予備品）', 20),
('RM-0003', 'Catalyst 2960', 'Cisco Catalyst 2960 スイッチ（R指定予備品）', 30),
('RM-0004', 'Catalyst 9200', 'Cisco Catalyst 9200 スイッチ（R指定予備品）', 40),
('RM-0005', 'SRX300', 'Juniper SRX300 FW（R指定予備品）', 50),
('RM-0006', 'FortiGate 60F', 'Fortinet FortiGate 60F FW（R指定予備品）', 60),
('RM-1001', 'Catalyst 2960', 'Catalyst 2960 互換予備機（R指定）', 70),
('RM-1002', 'RTX1220', 'RTX1210/1220 後継代替互換機（R指定）', 80);

-- 初期マスタデータ投入（共通メッセージ・語句マスタ）
INSERT OR REPLACE INTO fws_mst_common.mst_messages (message_id, message_text, description) VALUES
('I001', '待機中', '待機中ステータスメッセージ'),
('I002', '{0}を起動しました。', '外部ツール起動完了メッセージ'),
('I003', '{0} [{1}] を{2}しました。', '対象付き操作完了メッセージ（保存・削除・時系列追加・作業完了）'),
('I004', '{0} [{1}] の完了を解除しました。', 'タスク作業完了解除メッセージ'),
('I005', 'ロックを解除し、入力内容をクリアしました。', 'ロック解除・クリア完了メッセージ'),
('I006', '時系列を [{0}] でリフレッシュしました。', '時系列リフレッシュ完了メッセージ'),
('I007', '{0}を [{1}] に切り替えました。', '設定切替完了メッセージ'),
('I008', '該当する候補を絞り込みました。', 'チケット候補絞り込み完了メッセージ'),
('I009', '{0}を更新しました。', '更新完了メッセージ'),
('I010', '{0} [{1}] を読み込みました。', '対象読み込み完了メッセージ'),
('W001', '{0}は必須入力です。', '必須入力チェック警告メッセージ'),
('W002', '{0}は必須入力です（特定されていません）。', '必須入力（未特定）警告メッセージ'),
('W003', '{0}が確定・ロックされていません。', '未確定・未ロック警告メッセージ'),
('W004', '{0}が確定・ロックされていません。先に{0}を確定または{1}してください。', '未確定・未ロック（事前保存促し）警告メッセージ'),
('W005', '条件に一致するチケット情報は存在しません。', '検索条件不一致メッセージ'),
('W006', '{0} [{1}] は存在しません。', '対象未存在メッセージ'),
('W007', ('{0} [{1}] を{2}しますか？' || CHAR(10) || '（県域: {3} / ビル名: {4}）'), 'チケット削除確認ダイアログ本文'),
('E001', 'WinMergeの実行ファイルが見つかりません。設定タブのパスを確認してください。', 'WinMerge未検出エラーメッセージ'),
('E002', '比較対象となる保存済みデータがデータベースに存在しません。', '比較対象DBレコード未存在エラーメッセージ'),
('E003', 'フォントサイズには {0}〜{1} の正の整数値を入力してください。', '不正フォントサイズ入力エラーメッセージ'),
('P001', 'チケット', '埋め込み語句: チケット'),
('P002', 'タスク', '埋め込み語句: タスク'),
('P003', 'チケット番号・県域・ビル名', '埋め込み語句: チケット複合キー3項目'),
('P004', '保存', '埋め込み語句: 保存'),
('P005', '更新', '埋め込み語句: 更新'),
('P006', '削除', '埋め込み語句: 削除'),
('P007', '時系列に追加', '埋め込み語句: 時系列に追加'),
('P008', '作業完了に', '埋め込み語句: 作業完了に'),
('P009', '削除確認', '埋め込み語句: 削除確認（ダイアログタイトル）'),
('P010', 'WinMerge', '埋め込み語句: WinMerge'),
('P011', 'カラーモード', '埋め込み語句: カラーモード'),
('P012', 'ダークモード', '埋め込み語句: ダークモード'),
('P013', 'ライトモード', '埋め込み語句: ライトモード'),
('P014', '時系列カードの並び順', '埋め込み語句: 時系列カードの並び順');

-- 初期ダミーデータ投入（チケット基本情報）
INSERT OR IGNORE INTO tickets (ticket_number, prefecture, building_name, revision, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0),
('TICKET-2026-001', '東京都', '新宿ミライナタワー', 1, 0),
('TICKET-2026-001', '神奈川県', '武蔵小杉タワープレイス', 1, 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0),
('TICKET-2026-003', '大阪府', 'グランフロント大阪', 1, 0);

-- 初期ダミーデータ投入（チケット詳細テキスト）
INSERT OR IGNORE INTO ticket_descriptions (ticket_number, prefecture, building_name, revision, description, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, '【障害概要】ルータ電源断による通信途絶\n【対応方針】オンサイトにて機器交換および疎通確認を実施する。', 0),
('TICKET-2026-001', '東京都', '新宿ミライナタワー', 1, '【障害概要】新宿拠点 サブ回線瞬断調査\nログ解析および回線キャリア問い合わせを実施。', 0),
('TICKET-2026-001', '神奈川県', '武蔵小杉タワープレイス', 1, '【障害概要】神奈川サテライト拠点 Wi-Fiアクセスポイント接続不能\n現地確認およびPoE給電確認。', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, '【定期作業】スイッチファームウェアアップデート作業\n事前連絡済み。', 0),
('TICKET-2026-003', '大阪府', 'グランフロント大阪', 1, '【調査依頼】パケットロス調査およびログ取得\nPing疎通確認とshow tech取得を実施。', 0);

-- 初期ダミーデータ投入（機器明細情報）
INSERT OR IGNORE INTO ticket_devices (ticket_number, prefecture, building_name, revision, item_number, rack_name, hostname, model_name, serial_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 'ラックA-01', 'RT-SHIBUYA-01', 'RTX1220', 'SN-RTX-00123', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, 'ラックA-02', 'SW-SHIBUYA-01', 'Catalyst 2960', 'SN-CAT-98765', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, 'ラックB-01', 'FW-YOKOHAMA-01', 'FortiGate 60F', 'SN-FG-55555', 0);

-- 初期ダミーデータ投入（時系列タスク情報）
INSERT OR IGNORE INTO ticket_timeline_tasks (ticket_number, prefecture, building_name, revision, item_number, display_order, task_template_id, category_name, task_name, task_time, memo, is_completed, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 0, 'T0006', '手配', '手配受領', '10:00', 'タスク初期手配メモ', 0, 0);

-- 初期ダミーデータ投入（時系列タスクチェックリスト状態）
INSERT OR IGNORE INTO ticket_timeline_task_checklists (ticket_number, prefecture, building_name, revision, task_item_number, item_seq, checklist_template_id, extra_builder, extra_data, title, display_text, append_text, is_checked, is_skip, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 1, 'C0021', 'readonly_entry', '{"label": "・手配開始報告実施", "text": "手配開始いたします"}', '手配開始報告', '手配開始報告実施した。', 'NOC ⇒ A
・手配開始報告実施', 1, 0, 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 2, 'C0022', 'template_text', '{"text": "■次のアクション\n・", "append_mode": "raw"}', '次のアクション指示', '故障票に次のアクションを転記した。', '', 0, 0, 0);

-- 初期ダミーデータ投入（交換予定パーツ情報）
INSERT OR IGNORE INTO ticket_planned_parts (ticket_number, prefecture, building_name, revision, item_number, hostname, part_name, serial_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 'RT-SHIBUYA-01', '電源ユニット (PSU)', 'SN-PSU-0001', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, 'SW-SHIBUYA-01', 'SFP / SFP+ モジュール', 'SN-SFP-0002', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, 'FW-YOKOHAMA-01', '本体（シャーシ）', 'SN-FG-55555', 0);

-- 初期ダミーデータ投入（R指定予備品情報: 親1件＋互換品2件 / 親1件＋互換品0件パターン）
INSERT OR IGNORE INTO ticket_r_spares (ticket_number, prefecture, building_name, revision, item_number, rm_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 'RM-0002', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, 'RM-0003', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, 'RM-0006', 0);

-- 初期ダミーデータ投入（R指定予備品互換品情報）
INSERT OR IGNORE INTO ticket_r_spare_compats (ticket_number, prefecture, building_name, revision, r_spare_item_number, item_number, compat_rm_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 0, 'RM-1002', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 1, 'RM-0001', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, 0, 'RM-0005', 0);

-- 初期ダミーデータ投入（オンサイト報告予備品情報）
INSERT OR IGNORE INTO ticket_onsite_spares (ticket_number, prefecture, building_name, revision, item_number, rm_number, model_name, serial_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 'RM-1002', 'RTX1220', 'SN-OS-10021', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, 'RM-0003', 'Catalyst 2960', 'SN-OS-00031', 0);

-- 初期ダミーデータ投入（オンサイト報告連絡先情報）
INSERT OR IGNORE INTO ticket_onsite_contacts (ticket_number, prefecture, building_name, revision, phone_number, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, '03-1234-5678', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, '045-987-6543', 0);

-- 初期ダミーデータ投入（オンサイト報告所属情報）
INSERT OR IGNORE INTO ticket_onsite_affiliations (ticket_number, prefecture, building_name, revision, item_number, affiliation_name, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, '東日本ネットワーク保守部', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, '首都圏オンサイトセンター', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, '横浜フィールドサービス課', 0);

-- 初期ダミーデータ投入（オンサイト報告所属保守員情報）
INSERT OR IGNORE INTO ticket_onsite_affiliation_members (ticket_number, prefecture, building_name, revision, affiliation_item_number, item_number, engineer_name, furigana, is_deleted) VALUES
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 0, '山田 太郎', 'ヤマダ タロウ', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 0, 1, '佐藤 花子', 'サトウ ハナコ', 0),
('TICKET-2026-001', '東京都', '渋谷サクラステージ', 1, 1, 0, '鈴木 一郎', 'スズキ イチロウ', 0),
('TICKET-2026-002', '神奈川県', '横浜ランドマークタワー', 1, 0, 0, '高橋 次郎', 'タカハシ ジロウ', 0);
