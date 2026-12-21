CREATE TABLE IF NOT EXISTS joueurs (
  id TEXT PRIMARY KEY,          -- empreinte de la clé secrète gardée sur le téléphone
  pseudo TEXT NOT NULL,
  pseudo_cle TEXT NOT NULL UNIQUE,
  points INTEGER NOT NULL,
  aires INTEGER NOT NULL,
  maj INTEGER NOT NULL,
  inscrit INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS joueurs_points ON joueurs (points DESC, maj ASC);
