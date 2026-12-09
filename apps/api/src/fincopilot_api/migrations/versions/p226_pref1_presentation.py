"""Principal-wide presentation metadata; no tenant or financial privileges."""

from alembic import op

revision = "p226_pref1"
down_revision = "p214_0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("presentation_preferences", "presentation_rollout"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    op.execute(FUNCTIONS)
    for signature in (
        "presentation_read()",
        "presentation_write(text,integer)",
        "presentation_set_availability(boolean)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') "
            f"THEN REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
    for signature in ("presentation_read()", "presentation_write(text,integer)"):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError(
        "Preserve principal choices/cutover: use forward repair or protected restore"
    )


SCHEMA = """
CREATE TABLE app.presentation_preferences(
 user_id uuid PRIMARY KEY REFERENCES app.users(id) ON DELETE CASCADE,
 choice text CHECK(choice IN('CLASSIC','MODERN')),
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE app.presentation_rollout(
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 modern_available boolean NOT NULL DEFAULT false,
 first_available_at timestamptz,
 revision integer NOT NULL DEFAULT 1 CHECK(revision BETWEEN 1 AND 2147483646),
 CHECK(NOT modern_available OR first_available_at IS NOT NULL)
);
INSERT INTO app.presentation_rollout(singleton) VALUES(true);
"""

FUNCTIONS = """
CREATE FUNCTION app.presentation_read() RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_user uuid=app.authenticated_user_id();v_created timestamptz;
 v_rollout app.presentation_rollout;v_pref app.presentation_preferences;
BEGIN
 SELECT created_at INTO v_created FROM app.users WHERE id=v_user;
 IF NOT FOUND THEN RAISE EXCEPTION 'Principal required' USING ERRCODE='42501';END IF;
 SELECT * INTO STRICT v_rollout FROM app.presentation_rollout WHERE singleton FOR SHARE;
 SELECT * INTO v_pref FROM app.presentation_preferences WHERE user_id=v_user;
 RETURN jsonb_build_object('principal_id',v_user,'choice',v_pref.choice,
  'revision',coalesce(v_pref.revision,0),'updated_at',v_pref.updated_at,
  'principal_created_at',v_created,'modern_available',v_rollout.modern_available,
  'first_available_at',v_rollout.first_available_at,'rollout_revision',v_rollout.revision);
END $$;

CREATE FUNCTION app.presentation_write(p_choice text,p_expected integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_user uuid=app.authenticated_user_id();v_available boolean;v_changed uuid;
BEGIN
 IF v_user IS NULL OR NOT EXISTS(SELECT 1 FROM app.users WHERE id=v_user)
 THEN RAISE EXCEPTION 'Principal required' USING ERRCODE='42501';END IF;
 IF p_expected IS NULL OR p_expected NOT BETWEEN 0 AND 2147483645
  OR(p_choice IS NOT NULL AND p_choice NOT IN('CLASSIC','MODERN'))
 THEN RAISE EXCEPTION 'Invalid preference' USING ERRCODE='23514';END IF;
 SELECT modern_available INTO STRICT v_available FROM app.presentation_rollout WHERE singleton FOR SHARE;
 IF p_choice='MODERN' AND NOT v_available
 THEN RAISE EXCEPTION 'Presentation unavailable' USING ERRCODE='P0002';END IF;
 IF p_expected=0 THEN
  INSERT INTO app.presentation_preferences(user_id,choice,revision) VALUES(v_user,p_choice,1)
   ON CONFLICT(user_id) DO NOTHING RETURNING user_id INTO v_changed;
 ELSE
  UPDATE app.presentation_preferences SET choice=p_choice,revision=revision+1,updated_at=clock_timestamp()
   WHERE user_id=v_user AND revision=p_expected RETURNING user_id INTO v_changed;
 END IF;
 IF v_changed IS NULL THEN RAISE EXCEPTION 'Preference revision conflict' USING ERRCODE='P0001';END IF;
 RETURN app.presentation_read();
END $$;

CREATE FUNCTION app.presentation_set_availability(p_enabled boolean) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_enabled IS NULL THEN RAISE EXCEPTION 'Availability required' USING ERRCODE='23514';END IF;
 UPDATE app.presentation_rollout SET modern_available=p_enabled,
  first_available_at=CASE WHEN p_enabled THEN coalesce(first_available_at,clock_timestamp()) ELSE first_available_at END,
  revision=revision+1 WHERE singleton AND modern_available IS DISTINCT FROM p_enabled;
END $$;
"""
