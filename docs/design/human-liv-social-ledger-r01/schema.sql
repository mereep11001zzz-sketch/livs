PRAGMA foreign_keys=ON;
CREATE TABLE actor(id TEXT PRIMARY KEY, world TEXT NOT NULL);
CREATE TABLE account(id TEXT PRIMARY KEY, world TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('personal','joint','business')), owner TEXT REFERENCES actor(id), opening INTEGER NOT NULL CHECK(opening>=0), balance INTEGER NOT NULL CHECK(balance>=0), rev INTEGER NOT NULL DEFAULT 0, frozen INTEGER NOT NULL DEFAULT 0 CHECK(frozen IN(0,1)));
CREATE TABLE member(account_id TEXT REFERENCES account(id), actor_id TEXT REFERENCES actor(id), limit_minor INTEGER NOT NULL CHECK(limit_minor>=0), PRIMARY KEY(account_id,actor_id));
CREATE TABLE proposal(id TEXT PRIMARY KEY, account_id TEXT REFERENCES account(id), base_rev INTEGER NOT NULL, limit_a INTEGER NOT NULL CHECK(limit_a>=0), limit_b INTEGER NOT NULL CHECK(limit_b>=0), status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','applied','stale')));
CREATE TABLE consent(proposal_id TEXT REFERENCES proposal(id), actor_id TEXT REFERENCES actor(id), PRIMARY KEY(proposal_id,actor_id));
CREATE TABLE event(id TEXT PRIMARY KEY, actor_id TEXT REFERENCES actor(id), src TEXT REFERENCES account(id), dst TEXT REFERENCES account(id), amount INTEGER NOT NULL CHECK(amount>0), rev INTEGER NOT NULL, tick INTEGER NOT NULL CHECK(tick>=0));
CREATE TABLE posting(event_id TEXT REFERENCES event(id), account_id TEXT REFERENCES account(id), delta INTEGER NOT NULL CHECK(delta<>0), PRIMARY KEY(event_id,account_id));
