CREATE TABLE stations (
  id INTEGER PRIMARY KEY,
  region_code TEXT NOT NULL UNIQUE
);

CREATE TABLE readings (
  id INTEGER PRIMARY KEY,
  station_id INTEGER NOT NULL REFERENCES stations(id),
  celsius REAL NOT NULL
);
