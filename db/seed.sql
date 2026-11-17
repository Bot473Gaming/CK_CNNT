INSERT INTO students(id, code)
SELECT g, 'SV' || lpad(g::text, 5, '0') FROM generate_series(1, 3000) g;

INSERT INTO courses(id, code, capacity, seats_left) VALUES
    (1, 'HOT101', 100, 100),
    (2, 'LAST1', 1, 1);
