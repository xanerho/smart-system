-- Uitvoeren op de Pi:  sudo -u postgres psql -d smartsystem -v ON_ERROR_STOP=1 -1 -f - < schema.sql
-- Wachtwoorden staan hier bewust niet in. Stel ze daarna in met \password.

CREATE ROLE smart_dev LOGIN;   -- CSC en TI: tabellen beheren (pgAdmin)
CREATE ROLE pico_api  LOGIN;   -- de webserver: mag alleen toevoegen
CREATE ROLE dashboard LOGIN;   -- de app van SD: mag alleen lezen

ALTER SCHEMA public OWNER TO smart_dev;
GRANT CONNECT ON DATABASE smartsystem TO smart_dev, pico_api, dashboard;
GRANT USAGE ON SCHEMA public TO pico_api, dashboard;

-- Vaste meting, bijvoorbeeld elke 5 minuten. Voor grafieken en lineaire regressie.
CREATE TABLE metingen (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    gemeten_op  timestamptz  NOT NULL UNIQUE,
    temperatuur numeric(5,2) NOT NULL CHECK (temperatuur BETWEEN -40 AND 125),
    licht       integer      NOT NULL CHECK (licht >= 0),
    beweging    boolean      NOT NULL
);

-- Een periode van activiteit: van eerste tot laatste PIR-melding.
CREATE TABLE activiteit (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    start_tijd timestamptz  NOT NULL UNIQUE,
    stop_tijd  timestamptz  NOT NULL,
    licht_gem  integer      NOT NULL CHECK (licht_gem >= 0),
    temp_gem   numeric(5,2) NOT NULL,
    CHECK (stop_tijd >= start_tijd)
);

ALTER TABLE metingen   OWNER TO smart_dev;
ALTER TABLE activiteit OWNER TO smart_dev;
GRANT INSERT ON metingen, activiteit TO pico_api;
GRANT SELECT ON metingen, activiteit TO dashboard;
