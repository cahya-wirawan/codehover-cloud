-- Back to 0044: no custom domains.
DROP FUNCTION app_private.domains_due(timestamptz, integer);
DROP FUNCTION app_private.domain_taken(text, uuid);
DROP FUNCTION app_private.resolve_domain(text);
DROP TABLE custom_domains;
