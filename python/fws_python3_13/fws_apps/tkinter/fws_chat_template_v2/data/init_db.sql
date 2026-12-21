CREATE TABLE IF NOT EXISTS tickets (
    ticket_number TEXT NOT NULL,
    urgency TEXT NOT NULL DEFAULT '',
    prefecture TEXT NOT NULL DEFAULT '',
    building_name TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (ticket_number)
);
