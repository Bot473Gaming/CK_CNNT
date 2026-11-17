CREATE TABLE students (
    id   integer PRIMARY KEY,
    code text NOT NULL UNIQUE
);

CREATE TABLE courses (
    id         integer PRIMARY KEY,
    code       text NOT NULL UNIQUE,
    capacity   integer NOT NULL CHECK (capacity >= 0),
    seats_left integer NOT NULL,
    CONSTRAINT seats_in_range CHECK (seats_left >= 0 AND seats_left <= capacity)
);

CREATE TABLE registrations (
    id         bigserial PRIMARY KEY,
    student_id integer NOT NULL REFERENCES students(id),
    course_id  integer NOT NULL REFERENCES courses(id),
    idem_key   text UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_student_course UNIQUE (student_id, course_id)
);

CREATE ROLE app_rw LOGIN PASSWORD 'app_rw_pw';
CREATE ROLE backup_ro LOGIN PASSWORD 'backup_ro_pw';

GRANT SELECT ON students, courses, registrations TO app_rw;
GRANT INSERT, DELETE ON registrations TO app_rw;
GRANT UPDATE ON courses TO app_rw;
GRANT USAGE ON SEQUENCE registrations_id_seq TO app_rw;
GRANT SELECT ON students, courses, registrations TO backup_ro;
