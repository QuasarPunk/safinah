from alembic import op

revision = "cloud03"
down_revision = None


def upgrade():
    permissions()
    op.execute("""
CREATE TABLE accounts (
    must_change BOOLEAN NOT NULL,
	username VARCHAR NOT NULL,
	alias VARCHAR NOT NULL,
	active BOOLEAN NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (username),
	UNIQUE (alias)
);
CREATE TABLE workspaces (
	name VARCHAR NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (name)
);
CREATE TABLE attempts (
	bucket VARCHAR NOT NULL,
	count INTEGER NOT NULL,
	expires TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (bucket)
);
CREATE TABLE memberships (
	workspace_id UUID NOT NULL,
	account_id UUID NOT NULL,
	role VARCHAR NOT NULL,
	active BOOLEAN NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (workspace_id, account_id),
	CHECK (role in ('admin','member')),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	FOREIGN KEY(account_id) REFERENCES accounts (id)
);
CREATE TABLE sessions (
	digest VARCHAR NOT NULL,
	account_id UUID NOT NULL,
	workspace_id UUID,
	expires TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (digest),
	FOREIGN KEY(account_id) REFERENCES accounts (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);
CREATE TABLE operations (
	actor UUID NOT NULL,
	token UUID NOT NULL,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (workspace_id, actor, token),
	FOREIGN KEY(actor) REFERENCES accounts (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);
CREATE TABLE inventory_movements (
	actor UUID NOT NULL,
	username VARCHAR NOT NULL,
	occurred TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	operation VARCHAR NOT NULL,
	correlation UUID NOT NULL,
	resource UUID NOT NULL,
	label VARCHAR NOT NULL,
	changes JSONB NOT NULL,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(actor) REFERENCES accounts (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id)
);
CREATE INDEX movement_time ON inventory_movements (workspace_id, occurred);
CREATE TABLE categories (
	name VARCHAR NOT NULL,
	slug VARCHAR NOT NULL,
	description VARCHAR,
	parent_id UUID,
	attribute_schema JSONB,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	CHECK (parent_id <> id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, parent_id) REFERENCES categories (workspace_id, id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX category_slug ON categories (workspace_id, slug);
CREATE UNIQUE INDEX categories_siblings ON categories (workspace_id, parent_id, lower(name)) NULLS NOT DISTINCT;
CREATE INDEX categories_parent_id_idx ON categories (workspace_id, parent_id);
CREATE TABLE locations (
	name VARCHAR NOT NULL,
	description VARCHAR,
	parent_id UUID,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	CHECK (parent_id <> id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, parent_id) REFERENCES locations (workspace_id, id) ON DELETE RESTRICT
);
CREATE INDEX locations_parent_id_idx ON locations (workspace_id, parent_id);
CREATE UNIQUE INDEX locations_siblings ON locations (workspace_id, parent_id, lower(name)) NULLS NOT DISTINCT;
CREATE TABLE items (
	name VARCHAR NOT NULL,
	category_id UUID NOT NULL,
	location_id UUID,
	brand VARCHAR,
	model VARCHAR,
	serial_number VARCHAR,
	tracking_type VARCHAR NOT NULL,
	quantity NUMERIC(15, 6) NOT NULL,
	unit VARCHAR NOT NULL,
	condition VARCHAR NOT NULL,
	operational_status VARCHAR NOT NULL,
	description VARCHAR,
	specifications JSONB NOT NULL,
	tags JSONB NOT NULL,
	notes VARCHAR,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	CHECK (quantity >= 0 AND (tracking_type <> 'individual' OR quantity = 1)),
	CHECK (tracking_type IN ('individual','stock','consumable')),
	CHECK (condition IN ('new','good','fair','poor','damaged','unknown')),
	CHECK (operational_status IN ('operational','defective','non_operational','maintenance','untested','unknown','not_applicable')),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, category_id) REFERENCES categories (workspace_id, id) ON DELETE RESTRICT,
	FOREIGN KEY(workspace_id, location_id) REFERENCES locations (workspace_id, id) ON DELETE RESTRICT
);
CREATE INDEX ix_items_name ON items (name);
CREATE INDEX items_location_id_idx ON items (workspace_id, location_id);
CREATE INDEX items_category_id_idx ON items (workspace_id, category_id);
CREATE INDEX item_stock ON items (workspace_id, quantity);
CREATE TABLE attachments (
	item_id UUID NOT NULL,
	original_filename VARCHAR NOT NULL,
	stored_filename VARCHAR NOT NULL,
	relative_path VARCHAR NOT NULL,
	mime_type VARCHAR NOT NULL,
	size_bytes INTEGER NOT NULL,
	description VARCHAR,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (stored_filename),
	UNIQUE (relative_path),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, item_id) REFERENCES items (workspace_id, id) ON DELETE RESTRICT
);
CREATE INDEX attachments_item_id_idx ON attachments (workspace_id, item_id);
CREATE TABLE item_relations (
	source_item_id UUID NOT NULL,
	target_item_id UUID NOT NULL,
	relation_type VARCHAR NOT NULL,
	quantity NUMERIC(15, 6),
	notes VARCHAR,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	CHECK (source_item_id <> target_item_id),
	CHECK (quantity > 0),
	CHECK (relation_type IN ('contains','installed_in','connected_to','accessory_of','component_of')),
	UNIQUE (source_item_id, target_item_id, relation_type),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, source_item_id) REFERENCES items (workspace_id, id) ON DELETE RESTRICT,
	FOREIGN KEY(workspace_id, target_item_id) REFERENCES items (workspace_id, id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX connected_pair ON item_relations (workspace_id, least(source_item_id, target_item_id), greatest(source_item_id, target_item_id)) WHERE relation_type = 'connected_to';
CREATE INDEX item_relations_target_item_id_idx ON item_relations (workspace_id, target_item_id);
CREATE INDEX item_relations_source_item_id_idx ON item_relations (workspace_id, source_item_id);
CREATE TABLE software_installations (
	item_id UUID NOT NULL,
	name VARCHAR NOT NULL,
	vendor VARCHAR,
	version VARCHAR,
	notes VARCHAR,
	workspace_id UUID DEFAULT current_space() NOT NULL,
	id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
	UNIQUE (workspace_id, id),
	FOREIGN KEY(workspace_id, item_id) REFERENCES items (workspace_id, id) ON DELETE RESTRICT
);
CREATE INDEX software_installations_item_id_idx ON software_installations (workspace_id, item_id);
""")
    policies()


def permissions():
    op.execute(r"""
REVOKE ALL ON SCHEMA safinah FROM PUBLIC;
GRANT USAGE ON SCHEMA safinah TO safinah_runtime;
CREATE FUNCTION current_space() RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT nullif(current_setting('app.space',true),'')::uuid $$;
CREATE FUNCTION current_actor() RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT nullif(current_setting('app.actor',true),'')::uuid $$;
CREATE FUNCTION normalized(text) RETURNS text LANGUAGE sql IMMUTABLE AS $$ SELECT lower(trim(regexp_replace(coalesce($1,'') COLLATE "und-x-icu",'\s+',' ','g'))) $$;
""")


def policies():
    op.execute("""
CREATE FUNCTION authorized(space uuid, administrative boolean default false) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,safinah,pg_temp AS $$
 SELECT EXISTS(SELECT FROM memberships m JOIN accounts a ON m.account_id=a.id
 WHERE m.active AND a.active AND m.workspace_id=space AND a.id=current_actor() AND (NOT administrative OR m.role='admin'))
$$;
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
CREATE POLICY membership_read ON memberships FOR SELECT USING (account_id=current_actor() OR (workspace_id=current_space() AND authorized(workspace_id,true)));
CREATE POLICY membership_write ON memberships FOR ALL USING (workspace_id=current_space() AND authorized(workspace_id,true)) WITH CHECK (workspace_id=current_space() AND authorized(workspace_id,true));
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
CREATE POLICY spaces ON workspaces FOR SELECT USING(authorized(id));
CREATE FUNCTION local_account(target uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER
SET search_path=pg_catalog,safinah,pg_temp AS $$
 SELECT authorized(current_space(),true) AND target<>current_actor()
 AND EXISTS(SELECT FROM memberships WHERE workspace_id=current_space() AND account_id=target AND active AND role='member')
 AND NOT EXISTS(SELECT FROM memberships WHERE workspace_id<>current_space() AND account_id=target)
$$;
CREATE FUNCTION lock_workspace() RETURNS uuid LANGUAGE sql VOLATILE SECURITY DEFINER
SET search_path=pg_catalog,safinah,pg_temp AS $$
 SELECT id FROM workspaces WHERE id=current_space() AND authorized(id) FOR UPDATE
$$;
GRANT SELECT ON workspaces TO safinah_runtime;
GRANT SELECT,INSERT,UPDATE(role,active) ON memberships TO safinah_runtime;
GRANT SELECT,INSERT,UPDATE(must_change) ON accounts TO safinah_runtime;
GRANT SELECT,INSERT,DELETE,UPDATE(workspace_id) ON sessions TO safinah_runtime;
GRANT SELECT,INSERT,UPDATE,DELETE ON attempts TO safinah_runtime;
GRANT SELECT ON inventory_movements TO safinah_runtime;
GRANT SELECT,INSERT ON operations TO safinah_runtime;
GRANT SELECT,INSERT,UPDATE ON items TO safinah_runtime;
GRANT SELECT,INSERT,UPDATE,DELETE ON categories,locations,item_relations,attachments,software_installations TO safinah_runtime;
CREATE FUNCTION record_change() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,safinah,pg_temp AS $$
DECLARE
 prev jsonb=to_jsonb(OLD);
 curr jsonb=to_jsonb(NEW);
 obj jsonb=coalesce(curr,prev);
 delta jsonb='{}';
 k text;
 kind text=current_setting('app.kind');
BEGIN
 IF kind NOT IN ('seed','import','bootstrap','increase','decrease','adjust','combine','move','split','merge') THEN kind=lower(TG_OP); END IF;
 FOREACH k IN ARRAY ARRAY['quantity','unit','condition','operational_status','location_id','category_id','item_id','source_item_id','target_item_id','relation_type','version','parent_id'] LOOP
 IF prev->k IS DISTINCT FROM curr->k THEN delta=delta||jsonb_build_object(k,jsonb_build_array(prev->k,curr->k)); END IF;
 END LOOP;
 IF TG_TABLE_NAME='items' AND (curr->>'quantity')::numeric=0 AND coalesce((prev->>'quantity')::numeric,-1)<>0 THEN delta=delta||jsonb_build_object('agotado',true); END IF;
 IF NOT authorized(current_space()) OR current_space() IS DISTINCT FROM (obj->>'workspace_id')::uuid THEN RAISE EXCEPTION 'Sin autorización'; END IF;
 INSERT INTO inventory_movements(id,workspace_id,actor,username,operation,correlation,resource,label,changes)
 VALUES(gen_random_uuid(),current_space(),current_actor(),(select username from accounts where id=current_actor()),kind,current_setting('app.op')::uuid,(obj->>'id')::uuid,TG_TABLE_NAME||' · '||left(coalesce(obj->>'name',obj->>'relation_type','Foto'),90),delta);
 RETURN NULL;
END $$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA safinah FROM PUBLIC;
DO $$ DECLARE r text; BEGIN
 FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
 IF EXISTS(SELECT FROM pg_roles WHERE rolname=r) THEN
 EXECUTE 'REVOKE ALL ON SCHEMA safinah FROM '||quote_ident(r);
 EXECUTE 'REVOKE ALL ON ALL TABLES IN SCHEMA safinah FROM '||quote_ident(r);
 EXECUTE 'REVOKE ALL ON ALL FUNCTIONS IN SCHEMA safinah FROM '||quote_ident(r);
 END IF;
 END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION local_account(uuid), lock_workspace(), current_actor(), current_space(), normalized(text), authorized(uuid,boolean) TO safinah_runtime;
""")
    for table in (
        "items",
        "categories",
        "locations",
        "item_relations",
        "software_installations",
        "attachments",
        "inventory_movements",
        "operations",
    ):
        op.execute(f"""ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
CREATE POLICY scoped ON {table} USING(workspace_id=current_space() AND authorized(workspace_id));""")
        if table not in ("inventory_movements", "operations"):
            op.execute(
                f"CREATE TRIGGER changes AFTER INSERT OR UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION record_change()"
            )


def downgrade():
    raise RuntimeError("Restaurar una copia verificada")
