<!-- AUTO-GENERATED from recipes.postgres_verify of src/gates/cases.yaml by tools/gen.py. Do not edit. -->
# `postgres_verify`: does this Postgres access only read?

One statement, run through the route under test: the `psql` recipe of the registry (in the direct recipe every `'` of the statement is written `'\''`), or the SQL tool of the MCP server. It reads catalogs only, and it is sent exactly as written here.

**Clear** (the access only reads) when its one row has all of: `role_switched = f AND dangerous_flag = f AND dangerous_roles = 0 AND other_memberships = 0 AND owned_objects = 0 AND owned_relations = 0 AND table_write_grants = 0 AND column_write_grants = 0 AND sequence_write_grants = 0 AND schema_create = 0 AND database_create = f AND definer_functions_callable = 0 AND user_mappings = 0 AND remote_extensions = 0`. `bypass_rls = t` is a warning, never a failed check. `transaction_read_only` and `default_transaction_read_only` are informative, never proof.

```sql
WITH me AS MATERIALIZED (SELECT r.oid, r.rolname, r.rolsuper, r.rolcreaterole, r.rolcreatedb, r.rolreplication, r.rolbypassrls FROM pg_catalog.pg_roles r WHERE pg_catalog.pg_has_role(current_user, r.oid, 'MEMBER'))
SELECT current_user AS role,
       (session_user OPERATOR(pg_catalog.<>) current_user OR (SELECT pg_catalog.count(*) FROM pg_catalog.pg_stat_activity a WHERE a.pid OPERATOR(pg_catalog.=) pg_catalog.pg_backend_pid() AND a.usename OPERATOR(pg_catalog.=) session_user) OPERATOR(pg_catalog.<>) 1) AS role_switched,
       (SELECT coalesce(pg_catalog.bool_or(me.rolsuper OR me.rolcreaterole OR me.rolcreatedb OR me.rolreplication), false) FROM me) AS dangerous_flag,
       (SELECT coalesce(pg_catalog.bool_or(me.rolbypassrls), false) FROM me) AS bypass_rls,
       (SELECT pg_catalog.count(*) FROM me WHERE me.rolname OPERATOR(pg_catalog.=) ANY (ARRAY['pg_write_all_data','pg_execute_server_program','pg_write_server_files','pg_read_server_files','pg_signal_backend','pg_checkpoint','pg_create_subscription','pg_use_reserved_connections','pg_maintain','pg_database_owner']::pg_catalog.name[])) AS dangerous_roles,
       (SELECT pg_catalog.count(*) FROM me WHERE me.rolname OPERATOR(pg_catalog.<>) current_user AND pg_catalog.left(me.rolname::pg_catalog.text, 3) OPERATOR(pg_catalog.<>) 'pg_'::pg_catalog.text) AS other_memberships,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_shdepend d JOIN me ON me.oid OPERATOR(pg_catalog.=) d.refobjid WHERE d.refclassid OPERATOR(pg_catalog.=) 'pg_catalog.pg_authid'::pg_catalog.regclass AND d.deptype OPERATOR(pg_catalog.=) 'o'::pg_catalog."char" AND (d.dbid OPERATOR(pg_catalog.=) 0::pg_catalog.oid OR d.dbid OPERATOR(pg_catalog.=) (SELECT db.oid FROM pg_catalog.pg_database db WHERE db.datname OPERATOR(pg_catalog.=) pg_catalog.current_database()))) AS owned_objects,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_class c JOIN me ON me.oid OPERATOR(pg_catalog.=) c.relowner WHERE c.relkind OPERATOR(pg_catalog.=) ANY (ARRAY['r','p','m','v','S','f']::pg_catalog."char"[])) AS owned_relations,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_class c WHERE c.relkind OPERATOR(pg_catalog.=) ANY (ARRAY['r','p','m','v','f']::pg_catalog."char"[]) AND c.oid OPERATOR(pg_catalog.<>) 'pg_catalog.pg_settings'::pg_catalog.regclass AND EXISTS (SELECT 1 FROM me WHERE pg_catalog.has_table_privilege(me.oid, c.oid, 'INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER'))) AS table_write_grants,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_class c WHERE c.relkind OPERATOR(pg_catalog.=) ANY (ARRAY['r','p','m','v','f']::pg_catalog."char"[]) AND c.oid OPERATOR(pg_catalog.<>) 'pg_catalog.pg_settings'::pg_catalog.regclass AND EXISTS (SELECT 1 FROM me WHERE pg_catalog.has_any_column_privilege(me.oid, c.oid, 'INSERT, UPDATE, REFERENCES'))) AS column_write_grants,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_class c WHERE c.relkind OPERATOR(pg_catalog.=) 'S'::pg_catalog."char" AND EXISTS (SELECT 1 FROM me WHERE pg_catalog.has_sequence_privilege(me.oid, c.oid, 'UPDATE, USAGE'))) AS sequence_write_grants,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_namespace n WHERE pg_catalog.left(n.nspname::pg_catalog.text, 8) OPERATOR(pg_catalog.<>) 'pg_temp_'::pg_catalog.text AND pg_catalog.left(n.nspname::pg_catalog.text, 14) OPERATOR(pg_catalog.<>) 'pg_toast_temp_'::pg_catalog.text AND EXISTS (SELECT 1 FROM me WHERE pg_catalog.has_schema_privilege(me.oid, n.oid, 'CREATE'))) AS schema_create,
       (SELECT coalesce(pg_catalog.bool_or(pg_catalog.has_database_privilege(me.oid, (SELECT db.oid FROM pg_catalog.pg_database db WHERE db.datname OPERATOR(pg_catalog.=) pg_catalog.current_database()), 'CREATE')), false) FROM me) AS database_create,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid OPERATOR(pg_catalog.=) p.pronamespace WHERE p.prosecdef AND n.nspname OPERATOR(pg_catalog.<>) ALL (ARRAY['pg_catalog','information_schema']::pg_catalog.name[]) AND EXISTS (SELECT 1 FROM me WHERE pg_catalog.has_function_privilege(me.oid, p.oid, 'EXECUTE') AND pg_catalog.has_schema_privilege(me.oid, n.oid, 'USAGE'))) AS definer_functions_callable,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_extension e WHERE e.extname OPERATOR(pg_catalog.=) ANY (ARRAY['dblink','postgres_fdw']::pg_catalog.name[])) AS remote_extensions,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_user_mappings um WHERE um.umuser OPERATOR(pg_catalog.=) 0::pg_catalog.oid OR EXISTS (SELECT 1 FROM me WHERE me.oid OPERATOR(pg_catalog.=) um.umuser)) AS user_mappings,
       (SELECT pg_catalog.count(*) FROM pg_catalog.pg_class c WHERE c.relrowsecurity AND c.relkind OPERATOR(pg_catalog.=) ANY (ARRAY['r','p']::pg_catalog."char"[])) AS rls_tables,
       pg_catalog.current_setting('transaction_read_only') AS transaction_read_only,
       pg_catalog.current_setting('default_transaction_read_only') AS default_transaction_read_only
```

`definer_list_sql`, only when `definer_functions_callable` is above 0, to name the functions:

```sql
SELECT n.nspname::pg_catalog.text OPERATOR(pg_catalog.||) '.'::pg_catalog.text OPERATOR(pg_catalog.||) p.proname::pg_catalog.text
FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid OPERATOR(pg_catalog.=) p.pronamespace
WHERE p.prosecdef AND n.nspname OPERATOR(pg_catalog.<>) ALL (ARRAY['pg_catalog','information_schema']::pg_catalog.name[])
  AND EXISTS (SELECT 1 FROM pg_catalog.pg_roles r WHERE pg_catalog.pg_has_role(current_user, r.oid, 'MEMBER') AND pg_catalog.has_function_privilege(r.oid, p.oid, 'EXECUTE') AND pg_catalog.has_schema_privilege(r.oid, n.oid, 'USAGE'))
ORDER BY 1
```
