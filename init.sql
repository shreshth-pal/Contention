CREATE TABLE accounts (
    id SERIAL PRIMARY KEY,
    balance INT NOT NULL,
    version INT NOT NULL DEFAULT 0
);

INSERT INTO accounts(balance)
VALUES (1000);

INSERT INTO accounts(balance)
VALUES (1000);

CREATE TABLE seats (
    id SERIAL PRIMARY KEY,
    booked BOOLEAN NOT NULL DEFAULT FALSE,
    version INT NOT NULL DEFAULT 0
);

INSERT INTO seats(booked)
VALUES (FALSE);