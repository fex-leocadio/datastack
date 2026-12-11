# Stack guide: managed Postgres (Supabase, Neon, any hosted Postgres)

Method first, tooling second. This guide holds the Postgres detail the skills do not carry: how the `connect` section finds a route, which recipe each route uses, how the read-only mode is verified, and the vendors' own warnings. Host-specific commands (adding an MCP server, logging in, reloading) live in the host guide.

## Routes, in the order the `connect` section offers them

| Route | How the agent reaches the data | Label | Prompts on the host |
|---|---|---|---|
| MCP server of the vendor (Supabase, Neon) | the server's SQL tool (`execute_sql`, `run_sql`), one statement per call | `none`; mode from `postgres_verify` run through the tool | `ask` on every tool of the server (`mcp__<server>__*`) at every call, in every mode (D65, D68), until `postgres_verify` clears the role and the person asks, through `ds-connect`, to stop that: then only the tools that can change data ask, by name (Decision 1 of 2026-12-08) |
| `psql` direct | `PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=<n>s' psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c '<statement>'` | `guard`; mode from `postgres_verify` | `ask` on every `psql` at every probe, in every mode, `auto` included (D65) |
| `psql` through a transaction pooler | `psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c "BEGIN READ ONLY; SET LOCAL statement_timeout='<n>s'; SHOW transaction_read_only; <statement>; COMMIT;"` | `guard`; mode from `postgres_verify` | same |

The connection is always a libpq service name (`service=<registered>`, in `~/.pg_service.conf`): never a URL, `-h`, `-U`, `-d` or `-p` on the command line. Those forms, a `-c` string that starts with a backslash (a meta-command), `-f`, `-o`/`--output` and `-L`/`--log-file` (local files), stdin redirection, a pipe into `psql`, a path to the binary, `sh -c` and `PG*=` credentials on the command line are refused by gate 1 (`client_blocked` in `cases.yaml`). On the host, one rule asks before every `psql` in every mode (D65: the rule syntax cannot express "ask on everything except the exact recipe", and patterns that tried to enumerate the dangerous forms leaked in the real engine); `sh -c`, `bash -c`, `zsh -c` and `PG*=` have their own ask rules because they do not start with `psql`. A different service name is not told apart by a host rule: every probe returns `current_user` and `transaction_read_only` as sentinel columns, so a value other than the registered role (`mode.role` of the registry) or `on` is `NEEDS_EVIDENCE` (checked after the statement ran).

`guard` is honest: the same session can undo `default_transaction_read_only` with `SET`, `BEGIN READ WRITE` or `SET TRANSACTION READ WRITE`. It catches an accidental write, not a statement written to escape. Layer 2, the database role, is what holds a hostile statement (below).

## Vendor words the person must read

- Supabase MCP (server name `supabase` in the vendor's install line): `read_only=true` runs queries as a read-only Postgres user, hides `apply_migration` and keeps `execute_sql` and `run_notebook`, which both run SQL; `project_ref` scopes the server to one project; `features=database,docs` is the smallest useful tool set. Supabase's own SECURITY.md says permissions come from the access token, not from request flags: a parameter the client sends "can always be omitted or set to false by the client, so it is not a security control". Supabase's docs say to connect to production "only when the task requires production evidence".
- Neon MCP (`neon` in Neon's Claude Code guide, `Neon` in the README JSON; the name in the rule must match the tools of the session, case included): `readonly=true` removes `run_sql_transaction`, the migration and query-tuning tools and `get_connection_string` (which returns a role password); `run_sql` stays and "runs each query in a READ ONLY transaction"; `explain_sql_statement` stays and executes the statement when `analyze` is set. Neon recommends its MCP "for development and testing only, not production environments". Live tool list: path `api/list-tools?readonly=true` on the Neon MCP host (141 tools, 59 in read-only, on 2026-11-10).
- Both read-only switches keep a SQL executor, which is why the ask is on the whole server (`mcp__<server>__*`, D68) until the database itself, through `postgres_verify`, shows that the role only reads and the person asks, through `ds-connect`, to stop the approval on every query (Decision 1 of 2026-12-08, which amends D65 for an MCP route). The route label repeats the vendors' words because they are the honest ones: an MCP route is `none`, and its mode comes only from `postgres_verify` run through the executor, never from a client flag.
- The agent never reads `.mcp.json` or the host's own MCP configuration file and never runs the host's MCP configuration command (its `get` prints header, arg and env values; its `list` prints the stdio command line); the host guide names both. Server names come from the tools of the session and from you.

## Credentials: the tool holds the secret, the agent knows its name (D47)

- Never read `.env` or `.env.*`. Variable names come from `.env.example` or from the person. The host deny proposed by the `connect` section blocks `Read(.env)`, `Read(.env.*)` and keeps `.env.example` readable.
- `psql` reads its own credentials: `~/.pgpass` (one line `host:port:db:user:password`, mode 0600) or a named service in `~/.pg_service.conf` (`PGSERVICE=<name>`). Both files are in the host deny list; `psql` still opens them because the deny applies to the agent's tools, not to a program that opens its own file.
- Prefer a read-only role for layer 2. What the `connect` section verifies before labeling the mode `verified-read-only` is the single statement of recipe `postgres_verify` (below). A Supabase `service_role` key ignores RLS and is never `verified-read-only`.

### Creating a read-only role (prepared by the `connect` section, run by the person or the admin)

```sql
CREATE ROLE ds_reader LOGIN PASSWORD '<set by the admin, never by the agent>';
GRANT pg_read_all_data TO ds_reader;
ALTER ROLE ds_reader SET default_transaction_read_only = on;
ALTER ROLE ds_reader SET statement_timeout = '60s';
```

`pg_read_all_data` refuses a direct `INSERT` even after `SET default_transaction_read_only = off` (verified on Postgres 16). It does **not** stop a `SECURITY DEFINER` function with `EXECUTE` to `PUBLIC` (the Postgres default): the role calls it, the function writes as its owner (N8 verifier, probes b and n2, Postgres 16.15). That is why the verification counts callable definer functions and why the recipe stays mandatory even for a verified role: inside a transaction already read-only the definer cannot write (probe d3); inside one `-c` string, `BEGIN READ WRITE` or `SET TRANSACTION READ WRITE` escapes it (probes n2, n6), which is what gate 1 refuses.

Supabase: the dashboard read-only role exists on Team and Enterprise plans; on other plans run the SQL above in the SQL Editor, then use the pooler connection string of that role (`~/.pg_service.conf`). Neon: `neon roles create --access read_only` or the SQL above. Estimated 2 to 4 minutes of admin work (not measured; the number comes from the E2E of the Quick start, D42). Never alter the application's privileges (for example `REVOKE EXECUTE ... FROM PUBLIC`) to make a role pass the verification: list the findings and stop (`NEEDS_APPROVAL`).

### Verification (recipe `postgres_verify`, run by the `connect` section through the route under test)

One statement, so it fits inside the pooler recipe and inside one MCP `execute_sql` call. The exact text is in `references/postgres-verify.md` of this skill, with `definer_list_sql` (both come from recipe `postgres_verify` of `src/gates/cases.yaml`); the columns and the decision:

| Column | Must be | Why |
|---|---|---|
| `role_switched` | `f` | the session's role is not the one that logged in (`ALTER ROLE ... SET role`, a connection option, a server or pooler that sends `SET ROLE` or `SET SESSION AUTHORIZATION`): one statement in a query gives the login role back |
| `dangerous_flag` | `f` | superuser, createrole, createdb or replication, on the role or on any role it is a member of (D89) |
| `bypass_rls` | informative | `t` = a warning, not a failure: the role reads every row, including rows protected by RLS (D89) |
| `dangerous_roles` | `0` | membership (`MEMBER`, so `SET ROLE` counts) in `pg_write_all_data`, `pg_execute_server_program`, `pg_write_server_files`, `pg_read_server_files`, `pg_signal_backend`, `pg_checkpoint`, `pg_create_subscription`, `pg_use_reserved_connections`, `pg_maintain`, `pg_database_owner` |
| `other_memberships` | `0` | any non-predefined role the user could `SET ROLE` to |
| `owned_objects`, `owned_relations` | `0` | an owner can always write (`pg_shdepend` and `relowner`) |
| `table_write_grants`, `column_write_grants`, `sequence_write_grants` | `0` | relations it could write through its own grants, `PUBLIC`'s, or those of any role it could `SET ROLE` to |
| `schema_create`, `database_create` | `0`, `f` | `CREATE` on a schema or on the database |
| `definer_functions_callable` | `0` | `SECURITY DEFINER` functions the role can execute outside the catalogs; `definer_list_sql` names them |
| `remote_extensions`, `user_mappings` | `0` | `dblink`, `postgres_fdw` and foreign-server mappings the role could use |
| `rls_tables` | informative | with RLS tables and no `BYPASSRLS`, a probe can return 0 rows without error: that is `NEEDS_EVIDENCE`, never "nothing material" |
| `transaction_read_only`, `default_transaction_read_only` | informative | never proof: both are `PGC_USERSET`, the role undoes them in its session (D89) |

All clear (`bypass_rls` aside) = `verified-read-only`: the database holds the role's writes (layer 2, D10); the `ask` on the SQL executor stays in this mode too (D65). Anything else = `unverified` (read-write): the `connect` section records the failing checks and the definer names in the registry and ends `DONE_WITH_CONCERNS`; the skill that opens the connection says so in one sentence before its first query, with no extra click (D93, which amends D62 item 6: the host already asks on every query, and every probe runs read-only inside the query itself), and every skill stops before each write (D10). The verification runs only inside the `connect` section; later runs reconfirm the mode through the sentinel columns of every probe (`_role` equal to `mode.role` of the registry, `_ro` `on`), and a `connect` run of the same session counts as the verification (D25, D62). Declared gaps: `pg_net` (`net.http_*`) and other extension functions that reach the network are not counted.

Quoting rule for the direct recipe: the statement sits inside `-c '...'`, so every single quote of the statement is written `'\''` (`postgres_verify` has several). The pooler recipe uses `-c "..."`, so single quotes pass as they are; the statement must then contain no `$` or backtick, which the shell would expand (`postgres_verify` has none).

### The service file and the password file (written by the person, never by the agent)

`psql service=<name>` reads `~/.pg_service.conf` (or the file in `PGSERVICEFILE`; a service missing from it fails with `definition of service "<name>" not found`); the password comes from `~/.pgpass`, which libpq ignores with a warning unless its mode is `0600` (verified on 16.15). Templates:

```ini
# ~/.pg_service.conf
[ds_reader]
host=<host>
port=5432
dbname=<database>
user=ds_reader
sslmode=require
```

```text
# ~/.pgpass   (chmod 0600 ~/.pgpass; escape a ':' or '\' in a field with '\')
<host>:5432:<database>:ds_reader:<password set by the admin>
```

Both files are in the deny list proposed by the `connect` section: `psql` opens them itself; the agent never does. A `psql` route without a service yet is `NEEDS_CONTEXT`: the `connect` section shows these templates and stops.

The `connect` section also removes, in the same Edit that adds the rules, any `allow` on `psql` already saved in `.claude/settings.local.json` by an earlier "don't ask again" (D62 item 5). Allows in other settings files are not read: an `ask` wins over an `allow` in every scope.

**Honest label (README and the host guide of the `connect` section).** With a `psql` route, every query asks for your approval, in every mode, `auto` included (D65; no allow for `psql`, D30). With an MCP route every tool of the server asks until the role is `verified-read-only` and you ask, through `ds-connect`, to stop that; then dataStack's rule leaves and only the tools that can change data ask (Decision 1 of 2026-12-08): from there the host still asks in its default mode, its classifier judges each query in `auto`, nobody does in `bypassPermissions`, and an allow of yours on that server is in effect again. `verified-read-only`: the database role cannot write; the agent checks this against the catalog when it connects (flags, grants, ownership, memberships, definer functions) and again in every later session of a dataStack skill, before its first query. It can still read everything that role can read and run slow queries (capped by the recipe's `statement_timeout`); psql meta-commands run on your machine, which is why every command is shown to you first. `guard`: the connection opens read-only, but the same role could undo that. `none`: nothing on the server side protects you. In `auto` the classifier's "Production Reads" rule may also block reads of a production database until you name the target.

## Data marker for validity (D34)

```sql
SELECT c.oid, c.relfilenode, s.n_tup_ins, s.n_tup_upd, s.n_tup_del, s.n_live_tup
  FROM pg_stat_user_tables s JOIN pg_class c ON c.oid = s.relid
 WHERE s.schemaname = '<schema>' AND s.relname = '<table>';
```

Only `n_tup_ins` moved: check the window, evidence may still be valid. `n_tup_upd` or `n_tup_del` moved, or `relfilenode` changed (`TRUNCATE`, `VACUUM FULL`, `CLUSTER`): expired. Counters reset: `weak`, rerun.

## Installing `psql`

- macOS does not ship `psql`. `brew install libpq` installs it keg-only, outside `PATH`. Then, in the same terminal: `export PATH="$(brew --prefix libpq)/bin:$PATH"` (takes effect now) and `echo 'export PATH="$(brew --prefix libpq)/bin:$PATH"' >> ~/.zshrc` (takes effect in the next shells). Not `~/.zprofile` followed by `exec zsh`: `exec zsh` starts a non-login shell that does not read `~/.zprofile`, so `psql` stays out of `PATH` (seen in the real rerun). Alternative: `brew link --force libpq`.
- Linux (verified OS, D55): Debian or Ubuntu `sudo apt-get install postgresql-client`; Fedora `sudo dnf install postgresql`; the distribution package is enough for the recipes above.
- Windows (experimental, D55): the PostgreSQL installer ships `psql`; add its `bin` to `PATH` in Git Bash.

When `psql` is missing and the person has an MCP server, the `connect` section offers the MCP route with its label; when neither exists, it prepares the install line and stops.

## Pooler notes

- Supabase and Neon expose transaction poolers (PgBouncer-like) on a separate port. `PGOPTIONS` can be dropped by a pooler with `ignore_startup_parameters=options`; the pooler recipe (`BEGIN READ ONLY; SET LOCAL ...`) survives transaction pooling because everything happens inside one transaction. Verified on PgBouncer 1.22 with Postgres 16: the timeout cancels the slow probe, does not leak to the next pooled connection, and `DELETE` fails.
- Host timeout wrappers do not stop work on the server; only `statement_timeout` does.
