-- Appended to the unmodified social-ledger-r01 schema, in a new lab DB only.
PRAGMA user_version=1;
CREATE TABLE world(
 id TEXT PRIMARY KEY CHECK(id='W'), tick INTEGER NOT NULL CHECK(tick>=0),
 motion_s INTEGER NOT NULL CHECK(motion_s=tick*5), participants INTEGER NOT NULL CHECK(participants BETWEEN 0 AND 2)
) STRICT;
CREATE TABLE person(
 id TEXT PRIMARY KEY REFERENCES actor, force_n INTEGER NOT NULL, grip_mm INTEGER NOT NULL,
 fatigue INTEGER NOT NULL, detergent INTEGER NOT NULL CHECK(detergent>=0),
 thread INTEGER NOT NULL CHECK(thread>=0)
) STRICT;

-- Revisions are appended. The current item's edition is checked at commit.
CREATE TABLE design(
 id TEXT PRIMARY KEY, prior TEXT REFERENCES design, editor TEXT NOT NULL REFERENCES actor,
 spec TEXT NOT NULL CHECK(json_valid(spec)), area_mm2 INTEGER NOT NULL CHECK(area_mm2>0),
 mass_mg INTEGER NOT NULL CHECK(mass_mg>0)
) STRICT;
CREATE TABLE item(
 id TEXT PRIMARY KEY, edition INTEGER NOT NULL DEFAULT 1, rev INTEGER NOT NULL DEFAULT 0,
 owner TEXT NOT NULL REFERENCES actor, place TEXT NOT NULL
 CHECK(place IN ('shelf','trial','hand','folded','worn','wash','repair')),
 wearer TEXT REFERENCES person, layer INTEGER CHECK(layer IN (0,1)),
 worn_min INTEGER NOT NULL DEFAULT 0, soil INTEGER NOT NULL DEFAULT 0,
 wet INTEGER NOT NULL DEFAULT 0, abrasion INTEGER NOT NULL DEFAULT 0,
 damage INTEGER NOT NULL DEFAULT 0 CHECK(damage IN (0,1)),
 CHECK(min(worn_min,soil,wet,abrasion,rev)>=0),
 CHECK((place='worn' AND wearer IS NOT NULL AND wearer=owner AND layer IS NOT NULL)
    OR (place<>'worn' AND wearer IS NULL AND layer IS NULL)),
 UNIQUE(wearer,layer),
 FOREIGN KEY(id,edition) REFERENCES version(item,edition) DEFERRABLE INITIALLY DEFERRED
) STRICT;
CREATE TABLE version(
 item TEXT NOT NULL REFERENCES item, edition INTEGER NOT NULL, design TEXT NOT NULL REFERENCES design,
 maker TEXT NOT NULL REFERENCES actor, reason TEXT NOT NULL, command TEXT NOT NULL,
 PRIMARY KEY(item,edition)
) STRICT;
CREATE VIEW garment AS
 SELECT i.*, v.design, d.spec, d.area_mm2, d.mass_mg FROM item i
 JOIN version v ON (i.id=v.item AND i.edition=v.edition) JOIN design d ON v.design=d.id;
CREATE TABLE stock(
 item TEXT PRIMARY KEY REFERENCES item, amount INTEGER NOT NULL CHECK(amount>0)
) STRICT;
CREATE TABLE hold(
 item TEXT PRIMARY KEY REFERENCES stock, who TEXT NOT NULL UNIQUE REFERENCES person,
 stage TEXT NOT NULL CHECK(stage IN ('reserve','trial')), until_tick INTEGER NOT NULL
) STRICT;
CREATE VIEW selectable AS
 SELECT g.id,g.design,g.rev,g.spec,s.amount FROM stock s JOIN garment g ON s.item=g.id
 LEFT JOIN hold h ON h.item=g.id WHERE g.place='shelf' AND h.item IS NULL;
CREATE TABLE sale(
 item TEXT PRIMARY KEY REFERENCES item, payment TEXT NOT NULL UNIQUE REFERENCES event,
 buyer TEXT NOT NULL REFERENCES person, amount INTEGER NOT NULL, path TEXT NOT NULL,
 old_owner TEXT NOT NULL REFERENCES actor, delivered TEXT NOT NULL CHECK(delivered='hand')
) STRICT;
CREATE TABLE job(
 item TEXT PRIMARY KEY REFERENCES item, tool TEXT NOT NULL UNIQUE CHECK(tool IN ('wash','repair')),
 operator TEXT NOT NULL REFERENCES person, started INTEGER NOT NULL, due INTEGER NOT NULL CHECK(due>started),
 command TEXT NOT NULL UNIQUE
) STRICT;
CREATE TABLE draft(
 id TEXT PRIMARY KEY, who TEXT NOT NULL REFERENCES person, source TEXT NOT NULL REFERENCES item,
 revision INTEGER NOT NULL, candidate TEXT NOT NULL, problem TEXT,
 status TEXT NOT NULL CHECK(status IN ('pending','cancelled','made'))
) STRICT;
CREATE TABLE fabric(
 lot TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES person, cloth TEXT NOT NULL,
 opening_mm2 INTEGER NOT NULL, unused_mm2 INTEGER NOT NULL, offcut_mm2 INTEGER NOT NULL DEFAULT 0,
 CHECK(min(unused_mm2,offcut_mm2)>=0), UNIQUE(owner,cloth)
) STRICT;
CREATE TABLE cut(
 command TEXT NOT NULL, item TEXT NOT NULL, edition INTEGER NOT NULL, lot TEXT NOT NULL REFERENCES fabric,
 panel TEXT NOT NULL, used_mm2 INTEGER NOT NULL, returned_mm2 INTEGER NOT NULL,
 PRIMARY KEY(command,panel), FOREIGN KEY(item,edition) REFERENCES version(item,edition),
 CHECK(min(used_mm2,returned_mm2)>=0 AND used_mm2+returned_mm2>0)
) STRICT;
CREATE TABLE history(
 seq INTEGER PRIMARY KEY, world TEXT NOT NULL REFERENCES world, command TEXT NOT NULL UNIQUE,
 actor TEXT NOT NULL, mode TEXT NOT NULL, before_tick INTEGER NOT NULL, after_tick INTEGER NOT NULL,
 request TEXT NOT NULL CHECK(json_valid(request)), result TEXT NOT NULL CHECK(json_valid(result)),
 state_sha256 TEXT NOT NULL
) STRICT;
INSERT INTO world VALUES('W',0,0,1);
INSERT INTO actor VALUES('A','W'),('B','W'),('S','W'),('M','W');
INSERT INTO person VALUES('A',40,100,0,2,2),('B',40,100,0,2,2);
INSERT INTO account(id,world,kind,owner,opening,balance) VALUES
 ('A-Y','W','personal','A',150,150),('B-Y','W','personal','B',60,60),('S-Y','W','business','S',0,0);
-- Materials belong to A. Initial garments already contain their own material.
INSERT INTO fabric VALUES('roll-01','A','C1',1600000,1600000,0),('roll-02','A','L2',2000000,2000000,0);
