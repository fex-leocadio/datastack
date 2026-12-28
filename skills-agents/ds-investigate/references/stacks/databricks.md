# Stack guide: Databricks (SQL warehouse)

Read this before the first query on a Databricks route (`type: databricks` in the registry) and when the `connect` section sends you here. Everything in it was measured on 2026-12-26 and 27 on a Free Edition workspace with synthetic data, one serverless warehouse, Databricks CLI v1.33.0. **Not tested:** a company workspace, several warehouses, a warehouse that is not serverless, Azure and GCP, a workspace whose admin restricts OAuth apps.

## Sending a statement

One read statement per call (`SELECT`, `WITH`, `EXPLAIN` without `ANALYZE`). Two statements in one call are refused by the warehouse. **Never** the Postgres prefix `SET TRANSACTION READ ONLY;` and never `postgres_verify`: both are errors here.

**`recipe: databricks_cli`**, exactly this shape, `<profile>` and `<warehouse>` from the alias's `params`, both always written:

```
databricks experimental aitools tools query --profile <profile> --warehouse <warehouse> --output csv <<'DS_SQL'
<statement>
DS_SQL
```

- The statement goes on the lines between the command and `DS_SQL`, as you would write it in a SQL editor: the shell changes nothing in it. Never as an argument in quotes, never `--file`, never `--param`, never another profile or warehouse, never a `DATABRICKS_` variable in front.
- A statement that failed: exit code 1, nothing on stdout, and `Error: query failed: ...` with the error class in brackets. An empty result is the header line alone, exit code 0.
- Every value comes back as text, and a NULL and an empty text look the same: tell them apart inside the statement (`count(*) FILTER (WHERE x IS NULL)`).
- The command waits for the result (131 s measured outside a session). It returns every row; the host keeps an output above about 30 KB in a file and shows the first 2 KB, so aggregate in the statement.
- The command is under `experimental`: the vendor says it can change at any time. When the CLI answers that it does not know it, stop and say so (`docs/troubleshooting.md#ds-connect-databricks-cli`); never send SQL another way (`databricks api`, a script, another client).

**`recipe: mcp`**, the tool `execute_sql` of the registered server, the statement in `query`:

- **Read `status.state` in the JSON the tool returns.** The host marks the call as not an error even when the statement failed. `SUCCEEDED`: the rows are in `result`. `FAILED`: the message is in `status`; correct the statement. `PENDING` or `RUNNING` is not a result: call `poll_sql_result` with the `statement_id`, again while the state is one of the two (each call waits up to 60 s and ends with a timeout error while the statement still runs; a stopped warehouse answers this way while it starts).
- **`manifest.truncated: true` is never a complete answer.** The server cuts a result at 32,768 rows and says so only there. Aggregate in the statement and run it again. A result above some hundreds of thousands of characters does not reach you at all: the host saves it to a file and shows an error.
- The server picks the warehouse; there is no parameter for it. `poll_sql_result` asks for approval like every tool of the server.

On both routes the warehouse starts by itself when it is stopped (4 to 8 s measured), and the session time zone is `Etc/UTC`: a `SET TIME ZONE` does not hold for the next call.

## What changes the number without an error

These run, and give another number than the same text gives on Postgres. Check each one in every statement you write or bring from elsewhere:

| What | On Databricks | Write instead |
|---|---|---|
| The day of an instant: `CAST(ts AS DATE)`, `ts::date`, `date_trunc('month', ts)` | cut in UTC, the session time zone, which cannot be changed. A payment at 23:30 in São Paulo falls on the next day | `CAST(convert_timezone('<zone of the business>', ts) AS DATE)`, the zone written out or taken from a column |
| A backslash in a text: `'\D'`, `'\d+'`, `'\.'` | the backslash is dropped: `regexp_replace(phone, '\D', '')` removes the letter D | a raw text: `r'\D'` |
| A quote written twice: `'O''Brien'` | two texts side by side, joined: `OBrien` | `'O\'Brien'` |
| `/` between two integers | a fraction: `7 / 2` is `3.5` (Postgres gives `3`) | `7 DIV 2` for the integer part; when a fraction is what you want, say so in the definition |
| `regexp_replace(x, pattern, '')` without `'g'` | replaces every match (Postgres replaces the first) | nothing; know it when comparing with a Postgres number |

## What gives an error you can see

Correct and run again; none of these returns a wrong number. `AT TIME ZONE` → `convert_timezone('<zone>', ts)`. `DISTINCT ON (...)` → `QUALIFY row_number() OVER (PARTITION BY ... ORDER BY ...) = 1`. The regex operator `~` → `RLIKE`. `regexp_replace(..., 'g')` → drop the fourth argument. `generate_series(a, b)` → `explode(sequence(a, b))`. `sum()` of large integers overflows `BIGINT` → `sum(CAST(x AS DECIMAL(38,0)))`. A `uuid` is text.

Equal on both (measured): `count(*) FILTER (WHERE ...)`, `CROSS JOIN LATERAL`, a correlated subquery with `ORDER BY ... LIMIT 1`, a date plus an interval of months, `lower(btrim(x))`.

## A saved definition from another database

A file of `.datastack/metrics/` whose header has no `engine:` line was saved on Postgres. Its rule in words holds here; its statement does not run here as it is. Write the statement again for Databricks from the rule, with the table above beside you, and say in one line that the saved statement was written for another database and that you rewrote it.

## The lock, and what the labels mean

- Every command of the Databricks CLI and every tool of the registered server asks for the person's approval, in every permission mode; nothing in this version takes that off. The commands that print a secret (`databricks auth token`, `auth env`, `auth describe --sensitive`) and a read of `~/.databrickscfg` or `~/.databricks/` are denied: a login is known by the name of its profile, never by a token.
- **"writes possible"** is the label of the MCP route, always (its `execute_sql` writes: a table was created, changed and dropped through it), and of the CLI with an ordinary login. What holds a write there is the approval the host asks before every call.
- **"read only"** only on the CLI with a login that passed the proof below.

## The read-only login (CLI route, only when the person asks for it)

Optional, never required, offered in one sentence at the end of a connection. Run by `ds-connect`:

1. The name of the new profile: `datastack-readonly`, or the name the person gave. `databricks auth profiles --skip-validate` already lists that name: **stop**, change nothing, say the name is taken and ask for another (a login with an existing name overwrites that profile).
2. Ask the person first, with the one question of `ds-connect` (`ro.confirm`): it says that a browser window opens for the login and that the refusal of the second request of the proof is the good result. Nothing is sent before the person's yes. Then exactly `databricks auth login --host <the host of the registered profile, as the profile list shows it> --profile <new profile> --scopes sql:restricted-query,sql:read --timeout 100s`. A failure or no answer in time: say so, the registered login stays.
3. The proof, which the question of step 2 announced. With the recipe above and `--profile <new profile>`: first `SELECT 1 AS ok`, which has to pass; then exactly one request, **the statement of the proof**, written exactly as the block below gives it, which has to be **refused with the class `OP_NOT_SUPPORTED_READ_ONLY`** in its error. The name says what it is; no such table exists, and a read-only session refuses the statement before it looks.

   ```
   databricks experimental aitools tools query --profile <read-only profile> --warehouse <warehouse> --output csv <<DS_SQL
   DROP TABLE IF EXISTS datastack_read_only_proof_this_table_does_not_exist_$(openssl rand -hex 4)
   DS_SQL
   ```

   It is the one statement whose here-document delimiter has no quotes, so that the shell, not you, draws the last eight characters of the name: send `$(openssl rand -hex 4)` as it is and never write those characters yourself. Only the profile and the warehouse are filled in.
4. Both as expected: one Write of the registry with `params.profile` the new profile, `mode.label: verified-read-only`, `mode.method: databricks_read_only`, `mode.verified_at` now. Anything else (the first failed, the second passed, another error class): the registry is not written, the registered login stays as it was, and the person is told which of the two did not go as expected.

**Once in each session,** before the first query on a route whose `mode.method` is `databricks_read_only`: send the statement of the proof again, exactly as the block above gives it (the shell draws a new name each time), after one sentence in the session's language that says what it is (en: "First I check that this login still cannot write: the next request tries to drop a table that does not exist, and its refusal is the good result."; pt: "Antes, confiro que este login continua sem conseguir escrever: o próximo pedido tenta apagar uma tabela que não existe, e a recusa é o resultado bom."; es: "Antes, compruebo que este login sigue sin poder escribir: el próximo pedido intenta borrar una tabla que no existe, y el rechazo es el resultado bueno."). Refused with `OP_NOT_SUPPORTED_READ_ONLY`: go on. Anything else is the check of the session that failed: no query, and the connection is run again, as the connection check says.

The proof is never sent with a login it did not create or that the registry does not mark `databricks_read_only`. What this login does not do: it does not limit the other logins of the CLI on this machine, which still write; it cannot cancel a statement, so a query stopped here goes on in the warehouse until it ends; it reads no file of a volume.

## Connecting, for the person

- **CLI:** install the Databricks CLI, then `databricks auth login --host https://<workspace host> --profile <name>` in your own terminal.
- **MCP server:** the address that worked is the AI gateway one, `https://<workspace host>/ai-gateway/mcp-services/system.ai.dbsql?o=<workspace id>`: `claude mcp add --transport http --client-id https://claude.ai/oauth/claude-code-client-metadata --callback-port 3118 <name> "<that address>"`, then `claude mcp login <name>` in an interactive terminal. The older address, `/api/2.0/mcp/sql`, refused that login on the workspace tested. dataStack never runs `claude mcp`: you add the server.
