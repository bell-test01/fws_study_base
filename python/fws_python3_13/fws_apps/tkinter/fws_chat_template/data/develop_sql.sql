select
	'a1情報'
	,a1.ticket_number	
	--.a1.prefecture	
	--,a1.building_name	
	,a1.priority	
	,a1.revision	
	--,a1.is_deleted	
	,'a2情報'
	,a2.item_number
	--,a2.display_order
	,a2.task_template_id
	,a2.category_name
	,a2.task_name
	,a2.task_time
	,a2.is_completed
	,'a3情報'
	,a3.section_key
	,a3.block_path
	,a3.part_key
	,a3.value_type
	,a3.item_value
from
	fws_chat_template.tickets a1
		left outer join fws_chat_template.ticket_timeline_tasks a2
			on a1.is_deleted = 0
			and a2.is_deleted = 0
			and a1.ticket_number = a2.ticket_number
		left outer join fws_chat_template.ticket_timeline_task_items a3
			on a3.is_deleted = 0
			and a2.ticket_number = a3.ticket_number
			and a2.item_number = a3.task_item_number
where
	a1.ticket_number = 'testa'
order by
	a2.display_order
;


