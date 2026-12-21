-- Classement par pays, et classement des autoroutes (tableau « autoroutes », tous pays cumulés).
CREATE TABLE IF NOT EXISTS scores (
  id TEXT NOT NULL,
  tableau TEXT NOT NULL,        -- code du pays, ou « autoroutes »
  points INTEGER NOT NULL,
  nombre INTEGER NOT NULL,      -- aires du pays, ou autoroutes parcourues
  maj INTEGER NOT NULL,         -- dernier changement de points : à égalité, le premier arrivé passe devant
  PRIMARY KEY (id, tableau)
);
CREATE INDEX IF NOT EXISTS scores_rang ON scores (tableau, points DESC, maj ASC);
INSERT OR IGNORE INTO scores (id, tableau, points, nombre, maj) SELECT id, 'fr', points, aires, maj FROM joueurs;
