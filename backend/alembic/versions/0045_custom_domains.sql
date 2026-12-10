-- 0045 custom domains (T25, P2; 06 /projects/{pid}/domain, 22 "Custom domains").
--
-- A project's admins may serve its public site at one subdomain they control, such as docs.example.com.
-- Ownership is proven by a TXT record `_codehover-challenge.<hostname>` carrying the row's token, and the
-- hostname must point at the operator's CUSTOM_DOMAIN_TARGET (CNAME, or the same addresses when the DNS
-- host flattens it). Only public sites are served there: the session cookie is host-only and never sent to
-- a customer's domain, and the resolver answers only for a public, unsuspended publication.
--
-- A hostname may be pending in several workspaces at once (whoever controls DNS proves it); only one row
-- may be live (`active` or `failing`). A live domain whose records disappear is `failing` and keeps
-- serving for a grace period, then returns to `pending` (the worker's recheck), so a domain that changed
-- hands is released.

CREATE TABLE custom_domains (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  workspace_id uuid NOT NULL REFERENCES workspaces(id),
  project_id uuid NOT NULL,
  hostname text NOT NULL CHECK (
    char_length(hostname) <= 253
    AND hostname ~ '^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.){2,}[a-z]([a-z0-9-]{0,61}[a-z0-9])?$'),
  token text NOT NULL CHECK (token ~ '^[A-Za-z0-9_-]{32}$'),
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'active', 'failing')),
  problem text CHECK (problem IN ('txt_missing', 'target_missing', 'dns_unavailable', 'taken')),
  created_by uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  checked_at timestamptz,
  verified_at timestamptz,
  failing_since timestamptz,
  UNIQUE (workspace_id, id),
  UNIQUE (project_id),  -- one domain per project
  FOREIGN KEY (workspace_id, project_id) REFERENCES projects(workspace_id, id),
  CHECK ((status = 'pending') = (verified_at IS NULL)),
  CHECK ((status = 'failing') = (failing_since IS NOT NULL))
);
-- One live claim per hostname, across all workspaces.
CREATE UNIQUE INDEX uq_custom_domains_live ON custom_domains(hostname) WHERE status IN ('active', 'failing');
CREATE INDEX ix_custom_domains_recheck ON custom_domains(checked_at) WHERE status IN ('active', 'failing');
ALTER TABLE custom_domains ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_domains FORCE ROW LEVEL SECURITY;
REVOKE ALL ON custom_domains FROM app_runtime;
CREATE POLICY tenant ON custom_domains TO app_runtime
  USING (workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid)
  WITH CHECK (workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid);
GRANT SELECT, INSERT, DELETE ON custom_domains TO app_runtime;
GRANT UPDATE (status, problem, checked_at, verified_at, failing_since) ON custom_domains TO app_runtime;

CREATE POLICY resolver ON custom_domains FOR SELECT TO app_resolver USING (true);
GRANT SELECT ON custom_domains TO app_resolver;

-- The public site a live hostname serves: its canonical owner handle and project slug, only while the
-- site is public and served (app_private.resolve_site: live project, active owner and workspace,
-- unsuspended publication). Identifiers of the tenant never leave this function.
CREATE FUNCTION app_private.resolve_domain(p_hostname text) RETURNS TABLE (owner text, project text)
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
  SELECT s.owner, s.project
  FROM public.custom_domains d
  JOIN public.projects pr ON pr.id = d.project_id AND pr.deleted_at IS NULL
  JOIN public.namespaces n ON n.id = pr.namespace_id
  CROSS JOIN LATERAL app_private.resolve_site(n.handle, pr.slug) s
  WHERE d.hostname = lower(p_hostname) AND d.status IN ('active', 'failing')
    AND s.project_id = d.project_id AND s.visibility = 'public'
$$;

-- Whether another project holds the hostname live (verification answers DOMAIN_TAKEN without naming it).
CREATE FUNCTION app_private.domain_taken(p_hostname text, p_project uuid) RETURNS boolean
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
  SELECT EXISTS (SELECT 1 FROM public.custom_domains d
                  WHERE d.hostname = p_hostname AND d.project_id <> p_project
                    AND d.status IN ('active', 'failing'))
$$;

-- Live domains due for their recheck, in every workspace: identifiers only; the worker reads and writes
-- each row in its own workspace context.
CREATE FUNCTION app_private.domains_due(p_before timestamptz, p_limit integer)
  RETURNS TABLE (id uuid, workspace_id uuid)
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
  SELECT d.id, d.workspace_id FROM public.custom_domains d
   WHERE d.status IN ('active', 'failing') AND (d.checked_at IS NULL OR d.checked_at < p_before)
   ORDER BY d.checked_at NULLS FIRST LIMIT LEAST(GREATEST(p_limit, 1), 500)
$$;

DO $$
DECLARE f text;
BEGIN
  FOREACH f IN ARRAY ARRAY['resolve_domain(text)', 'domain_taken(text, uuid)',
                           'domains_due(timestamptz, integer)'] LOOP
    EXECUTE format('ALTER FUNCTION app_private.%s OWNER TO app_resolver', f);
    EXECUTE format('REVOKE EXECUTE ON FUNCTION app_private.%s FROM PUBLIC', f);
    EXECUTE format('GRANT EXECUTE ON FUNCTION app_private.%s TO app_runtime', f);
  END LOOP;
END $$;
