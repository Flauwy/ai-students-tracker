CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY,
    full_name  TEXT NOT NULL,
    group_name TEXT NOT NULL,
    login      TEXT NOT NULL UNIQUE,
    moodle_user_id TEXT
);

CREATE TABLE IF NOT EXISTS labs (
    lab_id   INTEGER PRIMARY KEY,
    subject  TEXT NOT NULL,
    title    TEXT NOT NULL,
    deadline TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_labs (
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    lab_id     INTEGER NOT NULL REFERENCES labs(lab_id),
    status     TEXT NOT NULL CHECK (status IN ('не сдано', 'записан', 'сдано')),
    grade      INTEGER,
    PRIMARY KEY (student_id, lab_id)
);

CREATE TABLE IF NOT EXISTS slots (
    slot_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    lab_id    INTEGER NOT NULL REFERENCES labs(lab_id),
    date_time TEXT NOT NULL,
    room      TEXT NOT NULL,
    is_booked INTEGER NOT NULL DEFAULT 0 CHECK (is_booked IN (0, 1)),
    booked_by_student_id INTEGER REFERENCES students(student_id)
);

CREATE INDEX IF NOT EXISTS idx_slots_free ON slots(lab_id, is_booked);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    role       TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_student ON chat_messages(student_id, id);

CREATE TABLE IF NOT EXISTS pending_actions (
    student_id      INTEGER PRIMARY KEY REFERENCES students(student_id),
    confirmation_id TEXT NOT NULL UNIQUE,
    discipline_id   INTEGER NOT NULL,
    action          TEXT NOT NULL,
    details         TEXT NOT NULL,
    expires_at      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_calls_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    tool_name  TEXT NOT NULL,
    arguments  TEXT,
    result     TEXT,
    is_error   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
