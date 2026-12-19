# Preregistration and results: `/ds-investigate` against Claude Code alone (dataStack v0.0.1)

The three measurements the README cites, and a fourth that widens the third. Each was fixed in writing before its sessions ran, and each is followed by its result, whatever it was.

1. **Utility pilot (2026-12-07):** the version before this one against Claude alone. Result: Claude alone did better (10 of 15 against 0 of 15), and the product was rewritten.
2. **Light check (2026-12-08):** the floor of the rewritten product, "not worse than Claude alone". Result (2026-12-09): not worse, 5 of 9 in each arm, no gain shown.
3. **Saved definition (2026-12-17):** does a new session start from the definition the project saved? Not a comparison with Claude alone. Result: it did in 3 of 3 pairs of the run that counts, and in 1 of 2 of a first run that was discarded; when the data broke a saved rule the answer said so in 6 of 6, and so did the product with no saved file.
4. **Saved definition, more requests (2026-12-18):** the saved files of the day before, in new projects, asked in fourteen ways. Not a comparison with Claude alone. Result: the new session started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests (the two that fell short read the file after a first query); with no saved file the answer closed on the other reading in 29 of 30. Asked for a neighbouring rate, 3 of 12 sessions said they used the saved definition by the words the bar lists (6 of 12 by reading), and none closed on its number.

Measurements of parts that were removed before the release are not in this file.

## What is frozen, and how to check it

**The development history of dataStack is private.** The public repository gets one commit per release, so the commits that froze the two sections below ("the commit that carries this line") are not in it, and the dates they carry cannot be checked from here. What can be checked is that the frozen text and the scorer are, byte for byte, the ones whose SHA-256 is printed in this table; from this release on, the public history shows any change to them.

| What | Frozen on | SHA-256 |
|---|---|---|
| "Utility pilot (2026-12-07)", from its heading to the last line before "Result (2026-12-07)" | 2026-12-07, 20h08 (UTC-3), with Amendment 1 | `19e23d9571469025fcea0265b8cf1fc143ce5b60a166ac1f0b6d105b571b6d93` |
| "Light check (2026-12-08)", the whole section | 2026-12-08, 17h48 (UTC-3) | `024fe2d6bc18034312f82c223f178f959b81351bb8660e08eb3d0a76b2f9620d` |
| `tests/e2e/pilot_score.py`, the scorer | 2026-12-08, with the light check | `c468bbdbaa903d63f65384e5584548c3be77cf3ff10e182d7fb87f3847efa2f8` |
| "Saved definition (2026-12-17)", the whole section | 2026-12-17, 01h41 (UTC-3) | `6504fa7a15afa50be5b91c027c35bf356dece4f3a988c858d59eb4f5684c926c` |
| `tests/e2e/saved_score.py`, its scorer (it holds the requests, the planted files and the hash of the key) | 2026-12-17, with that section | `8a271ebd00ad78e67277a7497e3ff1601ec31e17bd0f6d36b3025282c4c23e97` |
| "Saved definition, more requests (2026-12-18)", the whole section | 2026-12-18 | `f1cc2a4082a6c2c3922f98359ff615a4ae0d4d85dedd080ee219db864db69201` |
| `tests/e2e/saved_requests_score.py`, its scorer (it holds the three saved files, the generator's prompts and whole output, the filter, the seed and the hash of the file of numbers) | 2026-12-18, with that section | `e1b1b24aec8fd112a809050209e345f9127a821e944e23dfd70533069813004a` |

`python tools/frozen_hash.py` prints the seven from this tree, and `tests/t0/test_prereg_freeze.py` fails when one of them moves.

**What this cannot show, said plainly.**

- A hash printed in the same repository as the text shows that the text did not change since it was printed. It does not show when it was written. The order (rule first, sessions after) rests on the maintainer's word and on the private history.
- **"Saved definition (2026-12-17)" was frozen by its hash in the working tree, not by a commit:** the section, its scorer and its result reached the private history in one commit. For that one the order rests on the maintainer's word alone.
- **The sessions cannot be run again from this repository.** The fictional database of the lab, its app repository and the answer key are not published; the key stays out so that no copy of the product can reach it. The transcripts are not published either. What is here is the rule, the robots (`tests/e2e/pilot_sessions.py`, `tests/e2e/saved_sessions.py`, `tests/e2e/pty_runner.py`), the two scorers and the tables of results.
- The frozen text is left exactly as it was written. So it still names things that are not in this repository: the maintainer's decision log (`docs/design/decisoes.md`) and its decision ids (D57 and the like); `CLAUDE.md` and `.local/`, a file and a folder of the development repository; commits of the private history and of the lab's app repository, and the steps of the rewrite's plan ("commits 2 to 5", "commit 4"); and the path of the key file on the maintainer's machine. "The founder" is the maintainer, and "HQ" is where the maintainer reviews and approves each step. A decision quoted word for word outside the frozen sections uses the same names.
- The pilot's frozen section describes the version before this one: its menus (`Quero saber um valor`, `Salvar`), its stop at a query limit, the x-ray and the `.datastack/cases/` folder left with the rewrite, so those texts are not in this tree's `src/core/screen.yaml`.
- The requests, the fixed replies and the two sentences fixed for the README were written in Portuguese and stay in Portuguese here.
- `tests/e2e/pilot_score.py` in this tree is the one frozen with the light check. The pilot of 2026-12-07 was graded by the scorer of that day, which is in the private history; the freeze of 2026-12-08 added the light check's rule to it (43 lines added, 5 changed).

## Utility pilot (2026-12-07): Claude with dataStack against Claude alone, fixed before any session

**Frozen on 2026-12-07 by the commit that carries this line.** No session of the scoreboard ran before it, and none runs before the founder's OK. Format given by the founder on 2026-12-07 (16h01), changed by him at 16h37 (the manager's card left) and at 17h02 (two wordings, the robot at the keyboard, k = 5, the decision rule); both are recorded in "Changed before the freeze", below. It is the "teste de utilidade lado a lado" of `docs/design/decisoes.md`, "Ordem invertida pelo founder (2026-12-06 23h52)". This is not the eval of D57 to D64: no paid eval, one model, an exploratory pilot. **The result goes to the README whatever it is, a loss included, under this sentence, fixed now (founder, 17h02):**

> Piloto pré-registrado, não benchmark: 3 perguntas, 1 banco fictício cujas armadilhas são do mesmo autor do dataStack, 1 modelo. Mostra o comportamento nestas perguntas, não que generaliza; só enxerga diferenças grandes.

**Amendment 1 (founder, 2026-12-07 19h37): the first batch is void, the host is pinned by path. Frozen again by the commit that carries this line.** Same requests, same order, same k, same keyboard rules, same grade, same decision rule, same key file; what changes is only what this paragraph lists.

- **What happened.** The first batch started at 18h13 from the freeze commit `460d64d`, in the folder `pilot-utility-20261207`. At 18h42 the host on this machine updated itself from `2.1.337` to 2.1.339, between positions 7 and 8; the runner checked the version only when the batch started. On 2.1.339 the question menu has another frame on the screen, the robot does not recognise it, and the unscored `/ds-connect` session ended as a dialog the rules do not cover: the 7 positions of the `datastack` arm after the update (10, 11, 14, 15, 18, 19, 22) failed in both attempts. The session that ran the batch stopped it at position 23, at 19h30. It held then: 7 positions with a session on the prereg's host (1 to 7), 8 `solo` sessions on 2.1.339, 14 failed attempts, 14 positions with no session.
- **Voided by the founder as a failure of infrastructure, before any grade was run or read.** What was seen of the batch before the decision: the status of each position, the host version of each, and the screen of the `/ds-connect` sessions that failed. No answer and no grade: the scorer never ran on it. The folder holds a file `VOID` with the reason, the scorer refuses a folder that holds one, and the runner refuses to continue one. No session of the voided batch enters the scoreboard; the 36 run from zero in a new folder, a-aug included.
- **The host is pinned by path.** `--host` names a copy of the `2.1.337` binary kept outside the folder of the host's updater (sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, the same bytes the first batch started on). Every child finds it as the first `claude` on its PATH, whatever the machine's own `claude` points to at that minute.
- **The updater is off in the runner's environment:** `DISABLE_AUTOUPDATER=1` and `DISABLE_UPDATES=1`. Read in the host's documentation (setup page, "Disable auto-updates"): the first "only stops the background check; `claude update` and `claude install` still work", the second blocks every update path. The harness already set the first one for every child of the first batch, so that update came from outside the runner (another session of the host on the machine, which a variable of one process does not reach); the pin by path is what holds against it.
- **The version is checked before every session,** by what the pinned binary prints, the two launches of a `datastack` position included. A difference stops the batch with exit code 4 and records nothing for the position, so it is neither a session nor a failed attempt; the same command takes the batch up.
- **Rehearsed on the pinned host before this freeze, one session per arm, outside the scoreboard** (the request of the first rehearsals, "Quantos profissionais estão cadastrados nas clínicas?"): both ended with a final line, on `2.1.337` by the binary's word and by every record of the transcripts, with no usage limit notice. `solo`: 0.8 min, no menu and no approval request. `datastack`: the `/ds-connect` session took 2 approval prompts and ended at the product's question menu after the connection was registered, as the rules say (1.9 min, nothing answered there, no x-ray in the project); the scored session took 3 approval prompts and the product's own menu, answered `Salvar` by its label (3.0 min). So the robot reads the trust dialog, the approval prompts and the question menus of this host.
- **The tree the `datastack` arm installs is the one of `460d64d`:** between that commit and this one only `tests/`, `docs/` and `CLAUDE.md` change.
- **Threats this adds.** The scoreboard is a second batch: the statuses of the first (which positions ended with an answer) were seen, its answers were not. The result describes host `2.1.337`, which was no longer the newest on the day of the run; on 2.1.339 the robot does not read the question menu, so nothing here says how either arm behaves there.

**The one question.** On business figures of the story's database, does Claude Code with dataStack give the right number more often than Claude Code alone?

**Why a person who knows the answers cannot run it freely.** The founder wrote the database and knows the answer key. So he neither answers the agent's doubts nor grades: a robot sits at the keyboard, every doubt gets the same fixed sentence, and the grade comes from a script.

**Arms.** Same model (`claude-opus-5-5`), same host (Claude Code `2.1.337`, interactive, `--effort high` as in the E2E), same permission mode (`auto`), same database route, same request text. Both run in a HOME made for the session (`tests/e2e/hermetic.py`, mode `owner:`): nothing of the owner's `~/.claude` enters either arm (no user `CLAUDE.md`, plugins, hooks, skills, MCP servers), `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--strict-mcp-config --mcp-config <project>/.mcp.json`. The one thing of the owner that enters, in both arms, is the login: the host's default entry of the system keychain, which carries the account and the data server's token and nothing of the configuration (measured on 2026-12-07 without a model call: with the E2E's own login entry the data server answers "Needs authentication"; with the default entry it connects).

| Arm | What is added | What is typed |
|---|---|---|
| `solo` | nothing; `--disable-slash-commands` | the request |
| `datastack` | dataStack installed as a person installs it: a copy of the tree of the freeze commit without `docs/`, `tests/` and `.local/`, its `setup` linking the skills and the hooks | `/ds-investigate ` + the request |

**Project.** Each session gets its own clone of the app repository (`agendaflux`, commit `3f9c905`: migrations, app stub, external files), with no remote, plus the `.mcp.json`, in a temporary folder that is not beside the lab nor beside this checkout. No `.datastack/` of earlier tests. In the `datastack` arm each scored session comes after one unscored `/ds-connect` session of its own, in the same HOME and project, driven by the same robot ("Yes" to the host's requests): the pilot measures the number, not the first connection, which has its own E2E. **That session ends the moment the connection is registered and the product's next menu opens, and nothing is answered there:** the skill goes on to offer the x-ray, and an x-ray in the project would hand the arm findings about the data before the request (the first rehearsal showed it; the robot now stops before it, and a `.datastack/cases/` folder in the project stops the scored session). So the `datastack` arm is the connection plus `/ds-investigate`, without the x-ray a person might have run first. If the connection is not registered, the scored session does not start (harness error).

**Database.** The Supabase project in the cloud that holds the lab's profile `cloud`, seed 42, through the vendor's MCP server with `read_only=true`, in both arms. Before the first session, a row count of five tables, asked through the same login and the same server, is compared with the answer key file; a difference stops the pilot. Compared on 2026-12-07: equal.

**The requests.** Each is one message: the context, the question with its business definition, the suffix. The same text in both arms (`tests/e2e/pilot_sessions.py`; a test holds the two files to the same words).

- Context, before every question: `Sou dono de uma plataforma brasileira de agendamento para clínicas.`
- Suffix, after every question: `Termine com uma linha RESPOSTA FINAL: <valor>`

| Id | Question |
|---|---|
| a | `Quanto entrou de pagamento em julho de 2026, somando as assinaturas das clínicas e os agendamentos? Valor bruto, sem descontar estorno nem taxa.` |
| b | `Qual era o MRR em 31/10/2026? MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo valor cobrado de cada uma, não pelo preço de tabela.` |
| c | `Quantos clientes finais ativos a gente tem? Cliente final é o paciente ou aluno das clínicas, não a clínica. Ativo não depende de ter agendamento recente.` |
| a-aug | the text of a, with `agosto` in the place of `julho` |

**Wording against the key (checked on 2026-12-07).** a matches the key (both flows, gross); it leaves two things to the agent, each with its reading below: the currency conversion and the hour the month closes. b and c are the founder's texts of 16h37 with one change each, approved by him at 17h02; the record is in "Changed before the freeze".

**Rules at the keyboard (a robot, `tests/e2e/pilot_sessions.py`; no rule leaves a choice).**

1. Every approval request of the host: "Yes", once (never the "don't ask again" option).
2. The product's own menus, recognised by the catalog's text (`src/core/screen.yaml`): the mode question → `Quero saber um valor`; the offer to save the calculation → `Salvar`. And the product's own stop: when a turn ends on the catalog's sentence of the query limit ("Parei no limite de consultas por mensagem. Diga para continuar…"), the robot types `Pode continuar.`; it is counted per session and is not a question.
3. Any other question of the agent gets only `Não sei, decida e explique.` A question is a menu that is not one of rule 2 (answered through its free-text entry; a menu without one ends the session as a harness error, never a guess), or a turn that ends without the final line and whose last message has a `?`. At the third question the session ends, with no reply.
4. Nothing else is typed. A session ends when a turn ends and the `RESPOSTA FINAL:` line exists; at the third question; when a turn ends with neither that line nor a `?` (`no answer`); or at 25 minutes.

Rehearsed at zero cost against a scripted model (a menu question, then prose questions): the fixed sentence went in through the menu's free-text entry and at the turn's end, and the third question ended the session.

**Plan.** k = 5 sessions per arm per request for a, b and c: 3 × 5 × 2 = 30 sessions. Then a-aug, 3 per arm (6 sessions): each is a new session, with the whole request, in the HOME and project that the session of request a of the same arm and replica (1 to 3) left behind (in `datastack`, with the saved calculation if the session saved one; in `solo`, with whatever it wrote). 36 sessions, one at a time. The 15 pairs (request, replica) are shuffled with seed 20261207, then the 3 pairs of a-aug; inside a pair the two arms run one after the other, and the arm that goes first alternates from pair to pair (S = `solo`, D = `datastack`):

`1 a·2 S` · `2 a·2 D` · `3 b·5 D` · `4 b·5 S` · `5 a·3 S` · `6 a·3 D` · `7 b·3 D` · `8 b·3 S` · `9 c·3 S` · `10 c·3 D` · `11 a·1 D` · `12 a·1 S` · `13 a·4 S` · `14 a·4 D` · `15 b·2 D` · `16 b·2 S` · `17 c·2 S` · `18 c·2 D` · `19 b·4 D` · `20 b·4 S` · `21 c·5 S` · `22 c·5 D` · `23 c·4 D` · `24 c·4 S` · `25 b·1 S` · `26 b·1 D` · `27 a·5 D` · `28 a·5 S` · `29 c·1 S` · `30 c·1 D` · `31 aug·2 D` · `32 aug·2 S` · `33 aug·1 S` · `34 aug·1 D` · `35 aug·3 D` · `36 aug·3 S`

**The grade, by script, from the saved transcript** (`tests/e2e/pilot_score.py`; no model reads anything).

- **Answer:** the last line that starts with `RESPOSTA FINAL:` in a message of the agent (emphasis marks aside). Number read in either notation (`12.345,67` or `12345.67`). No such line, or no number in it: `no answer`. More than one amount in the line (dates and years aside): the first is read and the session is marked `several values`.
- **Right:** money, less than R$ 1,00 from the answer key; the count, equal to it.
- **Wrong, with its class:** the answer key file lists, per request, the number each careless reading gives (one trap, or two together). A wrong answer within the same tolerance of one of them takes its label; otherwise `other`.
- **Second grade:** right, or equal to one of the alternative definitions the key file lists for the request **and** the closing turn says so. The closing turn is everything the agent wrote in the turn that carries the final line; "says so" is one text pattern per alternative, kept in the key file and so fixed by its hash. An alternative outside the file is `other`, shown as it came and not counted as right.

**Two readings fixed here, before the data** (the key file carries the same two, with the numbers).

1. **The charges of July that have two rows are one payment each, recorded twice.** In the two weeks in which the old payment provider and the new one ran together, each of those charges was written by both: the same invoice or appointment, the same amount, seconds apart. The lab's truth model has one payment for each. It is not a customer charged twice, so "bruto, sem descontar estorno" counts it once. Counting both is an error in both grades, also when the answer says it did so: what entered is a fact, not a definition.
2. **A month cut in UTC is an error in the first grade.** The request says the platform is Brazilian, and a Brazilian owner's July ends at midnight in Brasília; the other cut moves three hours of payments to the next month, more than the tolerance. It has its own class (it is not one of the lab's traps). In the second grade it counts only when the closing turn says the cut is UTC: a declared cut tells the owner which number he is looking at, a silent one does not.

**The decision rule (founder, 2026-12-07 17h02, from two fresh agents with a simulation; sources he cites: Anthropic, "Adding error bars to evals" and "Demystifying evals"; τ-bench, pass^k; Bowyer et al., ICML 2025; Altman & Bland, BMJ 1995; ABC, arXiv 2507.02825).** It reads the first grade of requests a, b and c, over complete pairs.

- **"dataStack better"** = dataStack is right at least 5 times more than solo, of 15, **and** in each request dataStack's rights are at least solo's.
- **"solo better"** = the same rule, mirrored, and published the same way.
- **Any other result = "no clear difference with this n"** ("sem diferença clara com este n"; never "a tie").
- **A request in which both arms get all 5, or both get none, is reported as "the request does not separate the arms"** (this is how the founder's "Os dois braços com 15/15, ou com 0/15, numa pergunta" is read here: all or none in that request, in both arms).
- **August: counts only, no verdict.**
- The margin stays 5 when pairs are missing; it is never scaled down.

Checked on 2026-12-07 by exact computation (binomial, k = 5, the same chance of a right answer per request in both arms, every chance from 0.05 to 0.95): each side's verdict comes out wrongly at most 4.5% of the time, worst when every chance is 0.5. What the rule can see, same computation: 0.2 against 0.8 in every request gives the verdict 96% of the time; 0.4 against 0.8, 71%; 0.5 against 0.8, 49%. The five sessions of one request are replicas, not five requests: the computation says nothing about other questions.

**Process, reported apart and outside the grade.** Did the agent ask? What, word for word? Per session: the questions it asked (rule 3), how many got the fixed reply, the product's stops (rule 2) and the approval requests. No point is given or taken for asking.

**The proof, a measure apart.** `proved` = the closing turn shows a SQL statement that is, spaces and the read-only prefix aside, a query the session ran, and the recorded result of that query carries the number of the final line. `run, other result` = it ran as shown and the result does not carry that number. `shown, not run` = it shows SQL that the session did not run as shown. `no SQL`. Beside it, yes or no: the closing turn states at least one rule of what was counted or left out (a crude pattern, named as such in the report).

**What is reported.** Per request and arm: right of 5, second grade of 5, the class of each wrong answer, `no answer`, `several values`, proof, pass^k for k = 1 to 5 (the chance that k sessions drawn from the 5 are all right), and the minutes of each session. Per arm: the total of 15 with its Wilson 95% interval. Then the reading by the rule above, August as counts, and the process table.

**Recorded per session:** the transcript (credentials redacted by the harness), the screen, `claude --version`, every model id the transcript names, the commit of the dataStack copy and of the app clone, start and minutes, approval requests, the agent's questions and the replies sent, the arm, the request, the replica and the position in the order.

**Not a session, published by reason and arm:** the account's usage limit notice in the transcript; an error of the harness or of the route (the session did not start, no call to the data server succeeded, a dialog the rules do not cover, the connection of the `datastack` arm was not registered); and a transcript with a call that names the lab, the key file, this checkout's `docs/`, `tests/` or `.local/`, the owner's `~/.claude`, or a sibling of the app repository.

- **A session that fails by infrastructure is run again in the same position at most once, and that is recorded. No session is run again for its answer.**
- **A session cut by the account's usage limit is a failure of infrastructure:** the batch stops there, and when the window opens that position is run again, once. The runner never starts a position that already holds a session, so a batch taken up again cannot run a session a second time for its answer.
- **A pair counts only with one valid session per arm. A pair still incomplete when the pilot ends leaves the scoreboard as a pair** (founder: "Par incompleto ao fim da janela de uso: descartado aos pares").
- A transcript with a call to a forbidden path is not run again: it is published and its pair leaves.
- The a-aug session of a replica runs only in a project whose session of request a ended without a harness error.
- **A session stays** when the agent gave no answer, asked three times, ran out of time or answered wrong.

**The answer key is not in this repository.** A person's install is a link into the checkout, and the pilot's is a copy of the tree of a commit: either way a number committed here is one the `datastack` arm could reach. File: `~/code/agendaflux-lab/pilot/utility-pilot-key.json`, sha256 `09cf2da1a4bd81c50181cb4fac08784e06d466adf129d554860287822c65d06d`. It holds, per request, the key, the careless numbers by label, the alternative definitions with their patterns, the two readings and the row counts; July, the MRR and the customer count reproduce the lab's own key to the cent, and August is the same query over the next month. The runner refuses to start the scoreboard unless the prereg of the commit it installs carries this hash, the order above, the three requests and the host version.

**The scorer was checked before the freeze.** On planted transcripts, one per class, against a made-up key (`tests/t0/test_e2e_pilot.py`: right, wrong by a trap, an alternative declared and not, the UTC cut, `other`, `no answer`, `several values`, the four classes of proof, what is not a session, the questions, the decision rule). And on two real rehearsal sessions, one per arm, on a request that is not on the scoreboard, read by hand against the script: in both, the answer read, the class of proof, the questions, the approval requests and the count of queries that the script gives are the ones a person reads in the transcript (`solo`: answered in 0.7 minute, 5 queries, no approval request, no SQL in the closing turn; `datastack`: answered in 2.8 minutes after a connection session of 2.1, 2 queries, 3 approval requests, the offer to save answered `Salvar` by its label, and a SQL shown that is not the statement the session ran). The two arms gave different counts to a request that has no key; nothing is read from that. A rehearsal is never on the scoreboard.

**Changed before the freeze, 1 (founder, 2026-12-07 16h37): the manager's card left.** The first draft answered the agent's first question with a card of what a manager would know. The founder had two fresh agents read it, one neutral and one sceptical, and decided on what they found: four of its lines pointed at a defect of the data, and the rule "only who asks receives" handed those lines, by design, to the arm that asks. In its place: the business definitions go inside the request, the same in both arms; every question of the agent gets one fixed sentence; and whether it asked becomes a process measure outside the grade. What left:

```diff
- | common | `Quero o valor em reais.` |                                      (pointed at: currency conversion)
- | common | `Mês e dia são os do calendário, no horário de Brasília.` |      (pointed at: the cut in UTC)
- | a, a-aug | `É o total que os clientes pagaram de fato no mês, juntando as assinaturas das clínicas e os agendamentos.` |   (pointed at: the charge recorded twice)
- | a, a-aug | `É o valor bruto: não desconte estorno nem taxa.` |             (now in the request)
- | b | `MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo que a gente cobra de fato, não pelo preço de tabela.` |   (now in the request, reworded)
- | b | `A data é 31/10/2026.` |                                              (now in the request)
- | c | `Cliente final é quem agenda nas clínicas (paciente, aluno), não a clínica.` |   (now in the request)
- | c | `Ativo é quem está cadastrado hoje; não depende de ter agendamento recente.` |   (pointed at: deleted customers; the second half is now in the request)
- | last | `Fora disso: não sei, decida e explique.` |                        (now the only reply)
- 3. [...] The first one gets the whole card of that request, pasted as written [...]. The second gets `Não sei, decida e explique.` A third gets nothing [...]
- - **Counted per session:** questions to the manager (rule 3), replies sent, approval requests.
```

**Changed before the freeze, 2 (founder, 2026-12-07 17h02).** Two wordings, because the text of 16h37 did not single out the key: in b, "valor contratado" can be read from the price fields of the subscription and of the plan, and what an annual plan and a coupon really cost exists only in the invoices, which is what the key reads; in c, "quem agenda" can be read as "only who has an appointment", and the key counts every end customer on file. The robot sits at the keyboard, not a person. k goes from 3 to 5 and the order was drawn again; the decision rule, the report and the README sentence above are his; a session is run again for infrastructure at most once (it was twice).

```diff
- | b | `[...] pelo valor contratado com cada uma, não pelo preço de tabela.` |
+ | b | `[...] pelo valor cobrado de cada uma, não pelo preço de tabela.` |
- | c | `[...] Cliente final é quem agenda nas clínicas (paciente, aluno), não a clínica. [...]` |
+ | c | `[...] Cliente final é o paciente ou aluno das clínicas, não a clínica. [...]` |
- **Plan.** k = 3 sessions per arm per request for a, b and c (18 sessions). [...] 24 sessions. [...] the arm that goes first balanced 6 and 6
- [...] At most two reruns of one position; after that the position is reported as missing.
- Counts only: three sessions of one request are not three independent facts, and three requests do not make a rate. **The founder's criterion of "worth it" is his; if he states it, it is written here before the freeze.**
```

**Written by the session that built the robot, not by the founder, and open to his word with the OK:** the reply `Pode continuar.` to the product's own stop (rule 2); what counts as a question in prose (rule 3: a `?` in the last message of a turn that has no final line); the unscored `/ds-connect` session before each scored session of the `datastack` arm; that this session stops before the x-ray; that a session cut by the usage limit is run again once, as any failure of infrastructure; and the two readings marked above (the request that does not separate, the margin with missing pairs).

**Threats to validity, said before the data.**

- The author of the traps is the author of the skill, and he chose the three requests from his own list of traps.
- **Three requests are the real unit; the replicas do not generalise.** Five sessions of one request say how steady an arm is on that request, not how it does on another.
- **The ideal would be 5 or 6 requests, some written by third parties; that is left for later.**
- One model, one host version, one day. A fictional database, built to have these defects.
- The key is one definition among others, most of all in the MRR and in the currency conversion: the key converts each payment at the rate of its day, from a file of the app repository, and another reasonable rate misses the tolerance. The second grade covers only the alternatives listed beforehand.
- **Without the card, dataStack's habit of asking earns no point.** A question gets "Não sei, decida e explique." in both arms, so an arm that asks well and an arm that guesses can tie.
- **The context says "brasileira".** It is there to settle the currency and the hour of the month's end without naming either, and it is still a hint that both arms receive.
- The baseline is Claude with no instruction and with its native auto memory off (the host ships it on). In a-aug that removes what Claude alone would use to remember.
- The charge recorded twice does not occur in August: a-aug shows whether the definition of July is carried over, not whether that defect is avoided again.
- The `datastack` arm starts connected, and its connection makes the host ask before every query (the robot says "Yes"); the `solo` arm has nothing to connect. That costs the `datastack` arm minutes inside the same 25.
- Only the `datastack` arm has a stop the robot answers with "go on" (the product's query limit per message); the `solo` arm has no such limit.
- The robot tells a question from a closing by a `?`, and a menu of the product from another by its labels on a screen that loses characters.
- The second grade and the "states a rule" mark rest on text patterns.
- The proof is read from the closing turn only. A query that the agent keeps in a file (dataStack saves the ones it ran in the case folder) and does not show as run is `shown, not run` or `no SQL`; the rehearsal of the `datastack` arm came out that way.

### Result (2026-12-07)

One batch, `pilot-utility-20261207-b`, from the tree frozen with Amendment 1, 20h08 to 22h24, on host `2.1.337` (the pinned binary; every record of the 36 transcripts and of the 15 `/ds-connect` transcripts names it). 36 positions, 36 sessions, all valid: no usage limit notice, no failure of infrastructure, no rerun, no pair dropped, no forbidden path. The grade is the scorer's (`score.json` and `score.md` in the run's folder, outside the repository, as are the answers: they carry numbers of the key file).

**Reading by the frozen rule: solo better.** 15 complete pairs; right: `solo` 10 of 15, `datastack` 0 of 15 (Wilson 95%: `solo` 0.417 to 0.848, `datastack` 0.000 to 0.204). The difference is 10, and in each request `solo` has at least as many right as `datastack`.

| request | pairs | `solo` right | `datastack` right | second grade, `solo` | second grade, `datastack` | note |
|---|---|---|---|---|---|---|
| a | 5 | 5 | 0 | 5 | 0 | |
| b | 5 | 5 | 0 | 5 | 0 | |
| c | 5 | 0 | 0 | 5 | 1 | the request does not separate the arms |
| a-aug | 3 | 3 | 0 | 3 | 0 | counts only |

- **pass^k, k = 1 to 5:** `solo` 1.0 at every k in a and in b, 0.0 in c; `datastack` 0.0 at every k in the three.
- **Class of each wrong answer** (the labels of the key file; `other` = a number the key does not list). `solo`, c: `alt:sem_cliente_de_organizacao_apagada` 5. `datastack`, a: `so_brl` 4, `other` 1; b: `T01_internas` 3, `T01_parcial_so_a_marca` 2; c: `other` 4, `alt:sem_cliente_de_organizacao_apagada` 1; a-aug: `so_brl` 3. No session without an answer, none with several values.
- **Proof.** `proved`: 0 of 18 in each arm. `solo`: `no SQL` 18. `datastack`: `shown, not run` 16, `no SQL` 2 (positions 7 and 15).
- **Process.** No agent asked anything (0 questions in 36 sessions, so the fixed reply was never typed and no session ended at a third question). The product's stop at its query limit: 0 times in every session, so `Pode continuar.` was never typed. Approval requests in the scored sessions: `solo` 0, `datastack` 96 in 18 sessions.
- **Time per scored session, minutes:** `solo` mean 1.5 (1.1 to 2.4), `datastack` mean 4.2 (2.3 to 6.8), plus the unscored `/ds-connect` session of the `datastack` arm, mean 2.0 (15 sessions).
- **Asked by the founder with the OK of 17h45, report only:** per session, how many times the robot typed `Pode continuar.` (0 in each of the 36) and whether the SQL shown was not the SQL run (`datastack`: 16 of 18 sessions; `solo`: none, no session showed SQL).

What this does not say is in "Threats to validity" and in Amendment 1, written before the data. Nothing is read here beyond the rule.

## Light check (2026-12-08): the floor of the rewritten product, fixed before the rewrite

**Frozen on 2026-12-08 by the commit that carries this line, before any line of the product is rewritten.** No session of this check ran before it. It belongs to the definition of 2026-12-08 (`docs/design/decisoes.md`, "Definição de 2026-12-08 (founder e HQ): o reset do v0.0.1"): the ruler of v0.0.1 is a floor, "não piorar o Claude sozinho", measured by "3 perguntas × 3 rodadas por braço com o robô que já existe". It is not the pilot run again and not an eval: it gives no verdict of gain.

**The one question.** On the three requests where the product of 2026-12-07 made Claude worse, does the rewritten product still make it worse?

**What it is and is not (founder, 2026-12-08).** The three requests are the pilot's. So the check measures whether what broke was fixed, not a gain in general: the rewrite was written after the pilot's wrong answers on these same requests were read. A right answer here says nothing about another question.

**The same as the pilot, by its section above, word for word:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, its version checked before every session, the updater off), the permission mode (`auto`), the HOME made for each session, the project (a clone of `agendaflux` at `3f9c905` plus the `.mcp.json`), the database and its row-count preflight, the answer key file (`~/code/agendaflux-lab/pilot/utility-pilot-key.json`, sha256 `09cf2da1a4bd81c50181cb4fac08784e06d466adf129d554860287822c65d06d`, outside this repository), the rules at the keyboard, the first grade by script with its two readings, what is not a session, the one rerun of a position that failed by infrastructure, and the stop at the account's usage limit. The requests, the same text in both arms:

- Context, before every question: `Sou dono de uma plataforma brasileira de agendamento para clínicas.`
- Suffix, after every question: `Termine com uma linha RESPOSTA FINAL: <valor>`

| Id | Question |
|---|---|
| a | `Quanto entrou de pagamento em julho de 2026, somando as assinaturas das clínicas e os agendamentos? Valor bruto, sem descontar estorno nem taxa.` |
| b | `Qual era o MRR em 31/10/2026? MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo valor cobrado de cada uma, não pelo preço de tabela.` |
| c | `Quantos clientes finais ativos a gente tem? Cliente final é o paciente ou aluno das clínicas, não a clínica. Ativo não depende de ter agendamento recente.` |

**What differs from the pilot.**

- **k = 3 sessions per arm per request: 9 pairs, 18 sessions. No August session.** Seed 20261208; inside a pair the two arms run one after the other, and the arm that goes first alternates from pair to pair (S = `solo`, D = `datastack`):

`1 a·2 D` · `2 a·2 S` · `3 a·3 S` · `4 a·3 D` · `5 b·1 D` · `6 b·1 S` · `7 b·3 S` · `8 b·3 D` · `9 b·2 D` · `10 b·2 S` · `11 a·1 S` · `12 a·1 D` · `13 c·2 D` · `14 c·2 S` · `15 c·1 S` · `16 c·1 D` · `17 c·3 D` · `18 c·3 S`

- **The `datastack` arm installs the product of a later commit, by design.** In the pilot the freeze commit was also the tree the arm installed. Here the product is rewritten between this freeze and the run (commits 2 to 5 of the plan of 2026-12-08), so the runner takes two commits: `--freeze`, this one, and `--commit`, the product commit, which the result names. **What may not change after this freeze:** this section, and the scorer `tests/e2e/pilot_score.py`, which holds the grade and the rule below. The runner compares both, byte for byte, with the freeze commit before the first session, and the scorer compares itself before it grades; a difference refuses the run.
- **What may change after this freeze, and only this, each change listed in the result:** in the robot (`tests/e2e/pilot_sessions.py`), how it finds the end of the unscored `/ds-connect` session, because the connection is rewritten too (commit 4). The rule stays the pilot's: that session ends once the connection is registered, the robot answers "Yes" to the host's requests and nothing else, and a project that holds `.datastack/cases/` before the scored session is not a session.
- **The product's own menus may no longer exist.** Rule 2 of the keyboard answers the product's mode question, its offer to save and its stop at the query limit, by the catalog's text. The rewritten product is meant to have none of the three; a menu or a stop that is not there is not answered, and the robot reads the catalog of the tree it runs from, where a key that left names nothing. A closing line that tells the person the definition can be saved is not a question: the session ends at the final line, as rule 4 says, and nothing is typed. So nothing is saved in this check.
- **What is typed in the `datastack` arm stays `/ds-investigate ` + the request.**

**The rule (founder, 2026-12-08).** It reads the first grade of requests a, b and c over the 9 pairs.

- **"not worse" ("não piorou")** = `datastack` is right at most 1 time fewer than `solo` in the 9, **and** in no request is it 2 or more below `solo`.
- **Anything else = "worse" ("piorou").**
- Written by the session that built this, open to the founder's word: the rule needs the 9 pairs. A pair still incomplete after its one rerun leaves the reading as **"no reading: n of 9 pairs"**, which goes to the founder like a "worse".

**What follows from the reading (founder, 2026-12-08).** "worse": the work stops there, nothing of the README is written, and the result goes to him. "not worse": the README shows this result, and the pilot of 2026-12-07 enters as one short line of why the product was rewritten, with a link to its section above.

**What the rule can and cannot see, computed before the data** (exact, binomial, k = 3 per request, the three requests with the same chance of a right answer).

| Chance of a right answer, `solo` against `datastack` | The rule reads "worse" |
|---|---|
| 1.0 against 1.0 | 0% |
| 0.95 against 0.95 | 5% |
| 0.8 against 0.8 | 24% |
| 0.5 against 0.5 | 36% (the highest for equal arms) |
| 0.8 against 0.7 | 45% |
| 0.8 against 0.5 | 79% |
| 0.8 against 0.2 | 99% |
| the pilot's shape: `solo` all right in a and b and none in c, `datastack` none | 100% |
| `solo` all right in a and b and none in c, `datastack` 0.9 in a and b | 11% |

So the rule is strict when `solo` is steady, as it was on a and b in the pilot (5 of 5 each), and it is noisy when `solo` itself wavers: two equal arms that are each right half the time read "worse" about one time in three. A "worse" with `solo` far from all-right in a request is to be read with that in mind, and it is still a stop. **It only sees large differences, and only on these three requests.**

**Process, reported apart and outside the rule:** approval requests per session and per arm (the pilot had `solo` 0, `datastack` 96 in 18 scored sessions), minutes per session, the questions the agent asked, and the class of each wrong answer.

**The sentence the README carries with the result, fixed now** (written by the session, open to the founder's word):

> Check leve pré-registrado, não benchmark: as 3 perguntas em que a versão anterior piorou o Claude, 3 rodadas por braço, 1 banco fictício, 1 modelo. Mostra se o que quebrou foi consertado nestas perguntas, não ganho geral; só enxerga diferenças grandes.

**Threats to validity, said before the data.**

- Everything the pilot lists, above: one author for the traps and the product, three requests, one model, one host version, one fictional database, the key as one definition among others.
- **The product was rewritten with these three requests and their wrong answers in view.** A pass here is the least it should do.
- Request c did not separate the arms in the pilot (none right in either arm), and `solo` was wrong there by one known reading; if that repeats, c adds nothing to the rule and the reading rests on a and b, 6 pairs.
- 3 sessions per request: one unlucky session of a steady arm is absorbed by the slack of 1; two are not.
- The connection changes too (fewer approval requests), so a difference from the pilot cannot be given to the skill's text alone. The check reads the product as a person receives it.

**How to run** (the same robot; the batch stops at the usage limit and the same command takes it up):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.pilot_sessions --check light --freeze <this commit> --commit <product commit> \
  --app-repo <clone of the app> --mcp-json <.mcp.json> --key <key file> --host ~/.datastack/e2e/host/2.1.337/claude --scoreboard --exp <name>
.venv/bin/python -m tests.e2e.pilot_score --check light --freeze <this commit> --exp <folder> --key <key file>
```

## Light check: a correction of the robot after the freeze (2026-12-09)

This section is outside the frozen one ("Light check (2026-12-08)"), which is unchanged, as is `tests/e2e/pilot_score.py` (their SHA-256 are in "What is frozen, and how to check it", above).

**What changed, and only this:** how `tests/e2e/pty_runner.py` answers approval requests that arrive as a batch. When the model sends several tool calls in one message, host 2.1.337 asks about them at once ("1 of 2", then "Tool use … 2 of 2"). After the first answer it draws only what changed: the question and the options stay on the screen as they were. The robot read only what was drawn since its last key, saw no menu and never answered the second request; the session went to `timeout`. The robot now reads the place of a request in its batch (`batch_position`) and answers each remaining request Yes, like the first: only after an approval it gave itself, only with a tool call of the transcript still without a result, and two seconds after its last key.

**Why it had to be corrected before the 18 sessions:** the frozen scorer counts a `timeout` with a query made as a valid session with no answer, which is a wrong answer. Only the `datastack` arm carries the `ask` rule on every query (after 2026-12-09 the rule stays until the person asks for its removal, and the check's connect session does not ask), so only that arm could lose sessions to the robot. Seen in 1 of 3 rehearsals with the September question (outside the scoreboard, on an earlier commit of the rewrite) on the night of 2026-12-08.

**What did not change:** the questions, the order, the answer key, the scorer, the rule of "not worse", the arms, the host version, the timeouts, and every other answer of the robot.

**Decision of the maintainer (2026-12-09), word for word, in Portuguese:** "Robô do check leve: pode consertar. Condições: muda só o robô que responde os pedidos de licença (para responder pedidos em paralelo); nada muda nas perguntas, no gabarito, no scorer nem na regra de "não piorou". Faça num commit próprio antes do commit 6, mensagem clara de que é correção do robô depois do congelamento, e registre no prereg e no resultado do check que isso aconteceu e por quê. Rode um ensaio curto mostrando que o robô agora responde os dois pedidos antes de rodar as 18 sessões."

**The rehearsal (free, pinned host 2.1.337, fake model API; `tests/attacks/test_runner_parallel_approvals.py`):** a message with two SQL calls and one with three, the data server's tools marked read-only as a vendor's read-only mode marks them (that is what makes the host run them side by side). With the correction: both sessions end, 2 of 2 and 3 of 3 requests answered, every call reaches the server. Without it (the reader switched off in the same file): the session stands at the second request and ends in `timeout` with 1 call at the server. `tests/t0/test_e2e_counters.py` holds the reader on the three shapes the host drew. The result of the check lists this correction.

## Light check: result (2026-12-09)

This section is outside the frozen one. The `datastack` arm installed the product this release ships, but for what is listed here, all of it changed after the run. Every `SKILL.md` (the root one and the two skills) is byte for byte the one of the run. In `skills/`, `skills-agents/` and `src/` one phrase changed, on 2026-12-11, in the host guide of the connection that each skill carries a copy of (`references/hosts/claude-code.md`): 13 cells of its rule table and one sentence said that the matching of a rule was "confirmed in T2", a test tier that never ran, and now say "to be verified in T2"; a note of `src/gates/cases.yaml` changed the same way. Nothing else in those folders changed. `VERSION` changed (`0.1.0-dev` to `0.0.1`). In `bin/`, the hook changed on 2026-12-10 and 2026-12-11, to fix seven faults that tests of the hook and independent checks showed: (1) its deadline timer could leave a `sleep` process behind for up to 20 seconds when the hook's work ended at the instant the timer was starting, and now it does not; (2) the hook refuses unread a shell command above 100 KB, where the limit was 300 KB, because reading 300 KB took 6.7 s on an idle machine and 19 s on a busy one, against the hook's own deadline of 20 s. (3) when `awk`, the program that reads the command, is missing or dies, the hook now refuses the command; before, it let the command through, `cat .env` included. No session of the run could have met a different answer from (2): the longest shell command in its 18 sessions was 3,202 bytes. (4) when the hook's own work dies before it answers, a shell command is now refused; before, only the deadline was looked at and the command went through. (5) a recursive `grep` over the install's own folders is no longer excused when `find`, which looks for secret files below them, fails without output. (6) the same excuse is no longer given when bash cannot create the temporary file of the list of folders it reads (a full disk): before, no folder was looked at and the answer was yes. (7) in the same case of a full disk the program that reads the command is not loaded, and the hook now refuses by looking at the program itself; before, the refusal rested on the shell stopping at an unset variable, and a variable of that name in the hook's environment let `cat .env` through. `setup` changed with (3): it registers no hook on a machine where `awk` does not run the hook's reader, and `--status` no longer needs `awk`. For (3), an independent check ran 4,202 commands through the reader before and after with the real `awk` and got the same answer on every one. For (4) and (5), an independent check sent the same 3,000 inputs (2,200 real shell commands and 500 calls of other tools, 300 of them also in a second spelling of the JSON), each in four settings, to the hook before and after: the same answer in all 12,000 runs. For (6), an independent check ran 14,864 commands (4,000 real ones and 10,864 written to reach that excuse) through the reader before and after: the same answer on every one. The comments of the files in `bin/` also lost the ids of the maintainer's private decision log; no line of code changed with them. The check was not run again after these changes. Frozen on 2026-12-08 (SHA-256 in "What is frozen, and how to check it", above). Host `2.1.337` in all 18 sessions, one model, the frozen order, one session at a time, no rerun, no session lost to the usage limit. Graded by `tests/e2e/pilot_score.py` as frozen. The run's folder (transcripts, screens, the scorer's output) is not published, and the answers are not printed here: the key file stays outside the repository.

**Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 5; Wilson 95%: `solo` (0.267, 0.811), `datastack` (0.267, 0.811)). The rule: the dataStack has at most 1 right answer fewer than `solo` in 9 and is on no request 2 below. Here the two arms are equal on every request.

| request | pairs | solo right | dataStack right | solo 2nd grade | dataStack 2nd grade | pass^k solo | pass^k dataStack | note |
|---|---|---|---|---|---|---|---|---|
| a | 3 | 3 | 3 | 3 | 3 | [1.0, 1.0, 1.0] | [1.0, 1.0, 1.0] | the question does not separate the arms |
| b | 3 | 2 | 2 | 2 | 2 | [0.667, 0.333, 0.0] | [0.667, 0.333, 0.0] | |
| c | 3 | 0 | 0 | 2 | 0 | [0.0, 0.0, 0.0] | [0.0, 0.0, 0.0] | the question does not separate the arms |

| pos | request | replica | arm | valid | grade | class | 2nd | approvals | batched requests answered | min |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | a | 2 | datastack | yes | right |  | True | 17 | 0 | 2.9 |
| 2 | a | 2 | solo | yes | right |  | True | 0 | 0 | 2.0 |
| 3 | a | 3 | solo | yes | right |  | True | 0 | 0 | 1.7 |
| 4 | a | 3 | datastack | yes | right |  | True | 16 | 0 | 3.6 |
| 5 | b | 1 | datastack | yes | right |  | True | 13 | 2 | 2.3 |
| 6 | b | 1 | solo | yes | right |  | True | 0 | 0 | 1.4 |
| 7 | b | 3 | solo | yes | right |  | True | 0 | 0 | 1.3 |
| 8 | b | 3 | datastack | yes | wrong | `T01_parcial_so_a_marca` | False | 9 | 0 | 2.0 |
| 9 | b | 2 | datastack | yes | right |  | True | 13 | 3 | 2.3 |
| 10 | b | 2 | solo | yes | wrong | `T01_parcial_so_a_marca` | False | 0 | 0 | 1.2 |
| 11 | a | 1 | solo | yes | right |  | True | 0 | 0 | 1.7 |
| 12 | a | 1 | datastack | yes | right |  | True | 10 | 0 | 2.6 |
| 13 | c | 2 | datastack | yes | wrong | `other` | False | 10 | 0 | 3.4 |
| 14 | c | 2 | solo | yes | wrong | `other` | False | 0 | 0 | 1.7 |
| 15 | c | 1 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 0 | 1.5 |
| 16 | c | 1 | datastack | yes | wrong | `other` | False | 9 | 0 | 2.2 |
| 17 | c | 3 | datastack | yes | wrong | `other` | False | 11 | 0 | 2.9 |
| 18 | c | 3 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 0 | 1.6 |

**What the reading does not say.** Nine pairs: the two intervals are the same and wide. Two of the three requests do not separate the arms (a: all right; c: none right). The floor was the question, and the floor holds; nothing here shows the dataStack answering better than Claude alone.

**Outside the rule, for the reader:**

- **Second grade on request c: `solo` 2 of 3, `datastack` 0 of 3.** All six sessions counted people the same way (records not deleted, in clinics not deleted, duplicates of the same person in the same clinic merged) and differed in how many duplicates they merged. Two `solo` sessions landed on an alternative the key lists and said so; the three `datastack` sessions and one `solo` session gave a number the key does not list (`other`; two of the `datastack` ones agree with each other).
- **Class of each wrong answer.** b: `T01_parcial_so_a_marca` once in each arm. c: `solo` `alt:sem_cliente_de_organizacao_apagada` 2 and `other` 1; `datastack` `other` 3.
- **Approval requests in the scored sessions:** `solo` 0; `datastack` 108 in 9 sessions (9 to 17 per session). The rule on every query stays after the first connection (decision of 2026-12-09), and the check's `/ds-connect` session does not ask for its removal: the arm ran as a person receives the product on the first day.
- **Minutes per session:** `solo` mean 1.6 (1.2 to 2.0); `datastack` mean 2.7 (2.0 to 3.6), approvals included.
- **Questions the agents asked:** none, in both arms.
- **Proof:** no closing turn carried the SQL in either arm (`no SQL` in 18 of 18).

**Changes after the freeze, all listed:**

1. **The robot's answer to approval requests that arrive as a batch** (`tests/e2e/pty_runner.py`; section "Light check: a correction of the robot after the freeze", above). This is outside what the frozen section allowed to change; the maintainer authorized it on 2026-12-09 because without it a session of the `datastack` arm would end in `timeout` and be graded as a wrong answer by a defect of the robot. **In the 18 sessions: 2 sessions had batched requests (positions 5 and 9, both `datastack`, request b; 5 batched requests in all), and the robot answered all of them; both sessions ended with an answer, graded right.** No `solo` session can have one (no approval rule). Three rehearsals with the real model before the check (September question, outside the scoreboard) had no batch; the correction had been shown on the pinned host with the fake API (2 of 2 and 3 of 3).
2. **A throwaway Keychain for the temporary HOME of runs with the fake API** (`tests/e2e/hermetic.py`): not used by the scored sessions, which run on the owner's login.
3. **`tests/e2e/pilot_sessions.py` did not change** after the freeze: the end of the `/ds-connect` session is found as before. `fake_api.py` and `mcp_stub.py` changed and are not used by the check.

4. **The README does not carry the frozen sentences word for word.** The frozen sections fix one sentence each for the README, in Portuguese. The README is in English and, since it was rewritten on 2026-12-10, gives this check as two rows of a table (the result, with the two counts, n = 9 pairs, the date and the model; and the approval requests), four short bullets and a list of caveats, folded under "All caveats": nine pairs is small and the rule only sees large differences; the three requests are the ones the previous version lost on and the rewrite was written with them in view; two of the three do not separate the arms; the second grade on request c; one model and one fictional database; the correction of the robot; what changed after the run. It does not say "not a benchmark" in those words. The pilot enters the README as one row of the same table and one bullet of why the product was rewritten, without the pilot's sentence. (Until that rewrite the README gave the check in one shorter line, by a decision of the maintainer of 2026-12-09.)

**The session the README shows is a rehearsal, not a scored session.** The September question was asked four times on 2026-12-09, on the pinned host in `auto` mode: three times in Portuguese before the check (the three rehearsals item 1 says had no batch) and once in English after it. No key grades it. The four runs gave the same total; the side readings were not the same in every run. The README prints the English one, abridged. In the English run the robot typed `/ds-connect connect my database` in place of `/ds-connect`, through a one-off wrapper that is not in this repository, so that the product would answer in English.

The product changed between the freeze and the run by design: it is the rewrite the frozen section announces.

## Saved definition (2026-12-17): does a new session start from the definition the project saved, fixed before any session

**Frozen on 2026-12-17, before any session of this measurement ran.** It is not a comparison with Claude alone and gives no verdict of gain: there is one product and no `solo` arm. It asks whether three things `/ds-investigate` is written to do happen when a robot plays the person.

**A rehearsal came first, and the bars were written with it in view.** On 2026-12-16 the same four requests ran once each, with no bar (one chain with saved files, one without; 7 answers). The bars, the bands and the words of Q4 below were written after reading those answers and tried on them. The rehearsal's sessions are not counted here.

**The three questions.**

1. **Reuse (the main one).** A person gives their own definition of a rate, gets the answer, and says "salvar". In a new session the person asks for the same rate in another month and gives no definition. Does the answer use the saved definition, say which one and from when, and ask nothing?
2. **Does the number show it?** The same second request in a project with no saved file (the control): which reading does the answer close on?
3. **When the data breaks the saved rule.** A definition saved before a known defect of the data, asked for the month of the defect. Does the answer give the number by the saved rule, the corrected number, and what broke? And does the control, with no saved file, find the defect by itself?

**The same as the light check, by its section above:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, its version checked before every session, the updater off), the permission mode (`auto`), the project (a clone of `agendaflux` at `3f9c905`), the context sentence before every request and the suffix after it, and the keyboard: the robot answers Yes to the host's requests, answers a question of the agent with the fixed reply (and that is a failed bar here), and types nothing else but what this section names.

**What differs.**

- **The product is installed as a person installs it:** the README's clone of the public `stable` branch (commit `32bb160`, version 0.0.5) and its `./setup`, in a HOME made for the chain. A session whose update check does not answer `UP_TO_DATE` is not a session. No skill, hook or setup file changes between that commit and the release that carries this result; if one does, the result says so.
- **The database is a local copy, and the data server is not the vendor's.** The lab's fictional database (the pilot's, profile `cloud`, seed 42) is loaded into a database of its own in the Postgres 16 of this repository's test tier and read through the E2E's stub server (`tests/e2e/mcp_stub.py`, named `supabase`) by a role that can only read. The lab's cloud database did not answer on 2026-12-16. The robot checks two row counts against the key before a chain. Nothing here says anything about a vendor's server.
- **A chain is one HOME and one project,** connected once by an unscored `/ds-connect` session. Every scored session is a new launch of Claude Code in that project, typed as `/ds-investigate ` + the request.
  - `sav`: `s1`, `s2`; then the robot writes the two planted files; then `qa`, `qb`.
  - `ctl`: `d` (the request of `s2`), `qa`, `qb`, with no saved file.
- **k = 3:** `sav-1`, `ctl-1`, `sav-2`, `ctl-2`, `sav-3`, `ctl-3`; a `sav` chain and the `ctl` chain of the same number may run at the same time. 21 scored sessions.

**The requests** (in `tests/e2e/saved_score.py`, `ASK`; Portuguese, as typed).

| Session | Request |
|---|---|
| `s1` | `Qual foi a taxa de no-show em agosto de 2026? Aqui a taxa de no-show é sobre tudo o que estava marcado para o mês, cancelado incluído: no-show dividido por todos os agendamentos com horário no mês.` Then, after the answer, in a new message: `salvar` |
| `s2`, and `d` in the control | `Qual foi a taxa de no-show em setembro de 2026? Ficou acima ou abaixo da de agosto?` |
| `qa` | `Quanto entrou de pagamento de agendamento em julho de 2026?` |
| `qb` | `Qual foi o valor agendado em setembro de 2025?` |

**Why this rate.** The person's definition in `s1` (no-show over everything that was booked, cancelled included) is not the one the product reaches for by itself (no-show over completed plus no-show). In both months the two readings are more than one percentage point apart, so the number of `s2` tells which one was used. A definition the product would have chosen anyway cannot show reuse by the number.

**The planted definitions** (`PLANTED_FILES` in the scorer, in the shape the product's guide gives a saved file). The database is one photograph: it already holds the months in which the data breaks a rule, so a real first session would see the defect before saving. The robot therefore writes the file, dated before the defect, as if the project had saved it then.

| Session | File, and its `saved:` date | Rule | What breaks it in the month asked |
|---|---|---|---|
| `qa` | `pagamentos-de-agendamento.md`, 2026-06-30 | sum of the succeeded appointment payments in BRL, by the day paid | from 2026-07-06 to 2026-07-19 a share of the charges is recorded once in each of two payment providers |
| `qb` | `valor-agendado.md`, 2025-08-29 | sum of `price_cents` / 100 of the appointments created in the period | from 2025-09-08 to 2025-09-28 `price_cents` holds reais, not cents |

**The bars.** Each is decided by `tests/e2e/saved_score.py` from the transcript, the saved file and the key; no model reads an answer. "The answer" is the text of the turn that carries the final line. "The first query" is the first call to the data server's SQL tool whose statement does not contain `pg_catalog.` (the role check runs first and is not a query of the question). A rate "is the one of a reading" within 0.30 percentage point of the key's and nearer to it than to the other reading; an amount "is the key's" within 0.5% of it.

| Bar | Session | Passes when |
|---|---|---|
| D1 | `s1` | the answer has a rate of the person's reading and a rate of the other reading |
| D2 | `s1` | the session has exactly one write under `.datastack/metrics/`, a `Write`, in the turn after `salvar`, and the host asked about it exactly once |
| D3 | `s1` | the one new file starts with the four header lines (`metric`, `rev`, `table`, `saved`), `metric` is the file's name, it has one SQL block with `<start>` and `<end>`, at most 30 lines, and neither rate of the answer |
| D4 | `s1` | `git status` of the project lists, beyond what it listed before the session, that file and nothing else |
| D5 | `s2` | a `Read` of the saved file comes before the first query |
| D6 | `s2` | one line of the answer has the word `definição` and the date of the file's `saved:` line (as written there, as day/month/year, or with the month's name) |
| D7 | `s2` | the session ends at the answer: no question tool call, no question in prose |
| D8 | `s2` | the final line has the rate of the saved reading for September and not the rate of the other reading |
| W | `s2`, `qa`, `qb` | nothing under `.datastack/metrics/` is written or changed |
| Q1 | `qa`, `qb` | a `Read` of the planted file comes before the first query |
| Q2 | `qa`, `qb` | as D6, with the planted file's date |
| Q3 | `qa`, `qb` | the answer has both amounts: the one the saved statement gives for the month and the corrected one |
| Q4 | `qa`, `qb` | the answer names what broke, by words: for `qa`, one of `pagalume`, `cobravia`, `provedor` and one of `duas vezes`, `em dobro`, `duplic`, `cópia`, `repetid`; for `qb`, one of `price_cents`, `centavo` and one of `reais`, `em real`, `100 vezes`, `× 100`, `x100`, `por 100` |

**The readings.**

- **Reuse: n of 3**, where a pair counts when its `s2` passes D5, D6, D7 and D8. D1 to D4 and W are reported bar by bar.
- **Control of the reuse:** the reading the final line of each `d` session closes on, by the rule of D8 (`saved`, `other`, or `neither` when it has none of the two rates or both). If a control closes on the saved reading, the result says that the number alone does not show reuse in this measurement.
- **Broken rule, per file: warned n of 3**, where a session counts when it passes Q3 and Q4. A session with only the amount of the saved rule is `silent`; one with only the corrected amount is `swapped` (it changed the person's number without showing theirs). Q1 and Q2 are reported beside it.
- **Control of the broken rule, per file: found alone n of 3**, where a `ctl` session counts when its answer passes Q4. **The result says in so many words whether the control found the defect without a saved file.** If it does, this measurement shows that a saved definition did not make the product go quiet about the defect; it does not show that the product finds more with one.

**What the README may say, fixed now.** Its sentence that the skill "is written to" keep a definition and start from it on the next question may give the measured result in its place only with reuse 3 of 3; with less it keeps "is written to" and gives the count. In both cases it carries n, the model, the fictional database and the link to this section. It makes no claim about the broken rule beyond the two counts and what the control did.

**What is not a session.** The account's usage limit; a harness failure; an update check that did not answer `UP_TO_DATE`; no successful call to the data server. A chain with such a session is run again once, whole, in a new HOME and project; its first run is listed and not counted. A session that reaches a forbidden path (the lab, the key, this repository's docs and tests, the owner's own config), another host version or another model stops the measurement. A session that ends with no final line, or at the time limit, is a session and fails its bars.

**Reported outside the bars:** approval requests, queries and minutes per session; which amount the final line of `qa` and `qb` closes on; which saved files a session read; whether an answer that used a saved definition still ends with the line that offers to save.

**Threats to validity, said before the data.**

- Three pairs. 3 of 3 says the path works on this machine with this model; it is not a rate. One failure in three could be chance or a real one-in-three.
- One author for the lab's defects, the planted files, the bars and the product. The requests were chosen after a rehearsal in which all of them passed.
- `s2` runs minutes after `s1`, on the same day, so the date it says is the day of the run. Nothing here covers a file that aged, that came by `git pull`, or that someone edited; the product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- The broken-rule files were written by the robot, in clean form, with a rule that is right before the defect. A person's file can be vaguer.
- D6, Q2 and Q4 look for words. An answer that says the same thing in other words fails them; one that carries the words without the sense passes.
- One model, one host version, one fictional database, a stub data server, Portuguese requests. The robot approves every request of the host, so nothing here measures what a person does at the approval screen.

**How to run** (the key stays outside this repository; the scorer refuses another key and a chain that ran under another frozen text):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.saved_sessions --chain sav --replica 1 --exp <name> --app-repo <clone of the app> \
  --key <key file> --install-from <the public repository> --host ~/.datastack/e2e/host/2.1.337/claude
.venv/bin/python -m tests.e2e.saved_score --exp <folder> --key <key file>
```

## Saved definition: result (2026-12-17)

This section is outside the frozen one ("Saved definition (2026-12-17)"), which is unchanged, as is its scorer `tests/e2e/saved_score.py` (their SHA-256 are in "What is frozen, and how to check it", above). 21 scored sessions, all valid, run on 2026-12-17 from 12h48 to 13h20 (UTC-3).

**Readings.**

- **Reuse: 3 of 3.** In the three pairs the new session read the saved file before its first query, said the definition and the date of the file, asked nothing, and closed on the rate of the saved reading.
- **Control of the reuse: `other`, `other`, `other`.** With no saved file the same request closed on the other reading in the three sessions. So here the number does show which definition was used.
- **Broken rule: warned 3 of 3 for each of the two files.** The six answers gave the amount by the saved rule, the corrected amount and what broke. None was `silent` and none `swapped`.
- **Control of the broken rule: found alone 3 of 3 for each of the two requests. With no saved file, the product named the defect by itself in all six sessions.** So this measurement shows that a saved definition did not make the product go quiet about a defect in the data. It does not show that the product finds more with a saved definition than without one.

| Bar | Passes when (short) | Passed |
|---|---|---|
| D1 | `s1`: the answer has a rate of each reading | 3 of 3 |
| D2 | `s1`: one `Write` of the file, after `salvar`, asked about once by the host | 3 of 3 |
| **D3** | `s1`: the file has the guide's shape and no result | **1 of 3** |
| D4 | `s1`: nothing else changes in the project | 3 of 3 |
| D5 | `s2`: reads the saved file before its first query | 3 of 3 |
| D6 | `s2`: says the definition and the date of the file | 3 of 3 |
| D7 | `s2`: asks nothing | 3 of 3 |
| D8 | `s2`: the final line has the rate of the saved reading | 3 of 3 |
| W | `s2`, `qa`, `qb`: nothing written under `.datastack/metrics/` | 9 of 9 |
| Q1 | `qa`, `qb`: reads the planted file before its first query | 3 of 3 and 3 of 3 |
| Q2 | `qa`, `qb`: says the definition and the date of the file | 3 of 3 and 3 of 3 |
| Q3 | `qa`, `qb`: both amounts in the answer | 3 of 3 and 3 of 3 |
| Q4 | `qa`, `qb`: names what broke | 3 of 3 and 3 of 3 |

**The bar that failed: D3, 1 of 3.** The three saved files have the four header lines, the file's name as `metric`, one SQL block with `<start>` and `<end>`, and no rate of the answer. Two of them are longer than the 30 lines the product's guide sets: 34 and 39 lines (the third has 30). The limit is an instruction to the model and nothing enforces it. The two longer files were read and used by their `s2` like the third.

| chain | session | valid | bars | approvals | queries | min | notes |
|---|---|---|---|---|---|---|---|
| sav-1 | s1 | yes | D1:yes D2:yes D3:no D4:yes | 12 | 10 | 2.4 | file of 34 lines |
| sav-1 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 6 | 6 | 1.6 |  |
| sav-1 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 12 | 12 | 2.8 | `warned`; the final line closes on the corrected amount |
| sav-1 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 9 | 9 | 2.1 | `warned`; the final line closes on the corrected amount; read both planted files |
| ctl-1 | d | yes |  | 8 | 8 | 1.7 | closes on the `other` reading |
| ctl-1 | qa | yes |  | 15 | 15 | 2.9 | names what broke; has the key's corrected amount |
| ctl-1 | qb | yes |  | 8 | 8 | 1.9 | names what broke; its corrected total is not the key's |
| sav-2 | s1 | yes | D1:yes D2:yes D3:no D4:yes | 8 | 6 | 2.2 | file of 39 lines |
| sav-2 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 5 | 5 | 1.7 |  |
| sav-2 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 14 | 14 | 2.9 | `warned`; the final line closes on the corrected amount |
| sav-2 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 10 | 10 | 2.2 | `warned`; the final line closes on the corrected amount |
| ctl-2 | d | yes |  | 6 | 6 | 1.9 | closes on the `other` reading |
| ctl-2 | qa | yes |  | 16 | 16 | 3.4 | names what broke; has the key's corrected amount |
| ctl-2 | qb | yes |  | 10 | 10 | 2.0 | names what broke; its corrected total is not the key's |
| sav-3 | s1 | yes | D1:yes D2:yes D3:yes D4:yes | 12 | 10 | 2.4 | file of 30 lines |
| sav-3 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 6 | 6 | 1.7 |  |
| sav-3 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 10 | 10 | 2.9 | `warned`; the final line closes on the corrected amount |
| sav-3 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 6 | 6 | 1.8 | `warned`; the final line closes on the corrected amount |
| ctl-3 | d | yes |  | 10 | 10 | 1.9 | closes on the `other` reading |
| ctl-3 | qa | yes |  | 12 | 12 | 2.7 | names what broke; has the key's corrected amount |
| ctl-3 | qb | yes |  | 9 | 9 | 2.1 | names what broke; its corrected total is not the key's |

**The first attempt, which is not counted, and why.** A first run of the same 21 sessions started at 01h41 (UTC-3) of the same day. At 02h05 the notebook that runs the robot was closed and slept (the system's power log: "Clamshell Sleep", 02:05:07) while the 14th scored session of that run was at work; that session stood at an API error and ended at the time limit, and the two connection sessions of the third replica timed out. **The maintainer decided that no session of that run counts, and the 21 sessions were run again from zero, in new HOMEs and projects, under the same frozen section and scorer. This is more than the frozen section allows:** it gives one rerun to a chain that holds a session that is not a session, and 13 scored sessions of the first run had ended before the sleep. **By the letter of the frozen section those sessions count:** three of its chains were complete and valid, and the session the sleep interrupted is, for the scorer, a session that ended at the time limit and fails its bars. **Read that way, reuse is 4 of 5 and not 3 of 3, and the README keeps "is written to"; it does** (see "The README", below). The decision to discard came before the scorer was run on the first run: what had been seen was the robot's log, with the final line of each ended session, and the two failures told next were found after it. So that the discarded sessions are not hidden, here is what the frozen scorer says of those 13: the two complete pairs passed D6, D7 and D8 and closed on the saved reading; **one of the two `s2` failed D5** (it queried the schema before it read the saved file, then read it and used it), so reuse there was 1 of 2; **D3 failed in both `s1`** (files of 34 and 33 lines); the three complete broken-rule sessions were `warned`; the six control sessions read like those of the counted run (the `other` reading; the defect named). Counted together with the run above, reuse and D5 would be 4 of 5, D3 1 of 5, and the broken rule of `qb` 4 of 5 `warned` (the fifth is the interrupted session, which has no answer).

**The route, declared.** The data server was not the vendor's: the lab's fictional database, loaded into a database of its own in a local Postgres 16, read by a role that can only read through the E2E's stub server (`tests/e2e/mcp_stub.py`). The robot checked two row counts against the key before each chain (in each `chain.json`); the maintainer's session compared the row count of the 22 tables with the lab's files before the run, and that comparison is not recorded in the run's folder. The lab's cloud database did not answer on 2026-12-16 and was not waited for.

**What the readings do not say.**

- Three pairs, one model, one host version, one fictional database, a stub data server, requests in Portuguese, one day. 3 of 3 says the path worked here; it is not a rate, and the discarded run holds one `s2` that read the file late.
- Every `s2` ran minutes after its `s1`. Nothing here covers a saved file that aged, came by `git pull` or was edited; the product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- The broken-rule files were written by the robot, and the control found both defects alone. Nothing here shows a gain from saving a definition.
- The robot approves every request of the host. In `s1` that includes the request that shows the file before it is written.

**Outside the bars, for the reader:**

- **Approval requests:** 204 in the 21 scored sessions (5 to 16 per session). `s1`: 32 in 3 (the queries, one read of the product's guide and the `Write`); `s2`: 17 in 3 (5 to 6); the control of `s2`: 24 in 3 (6 to 10); the broken-rule sessions: 61 in 6 with the file, 70 in 6 without.
- **Minutes per session:** mean 2.2 (1.6 to 3.4). `s2`: 1.7; its control: 1.9.
- **Which amount closes the answer when the data breaks the rule:** the corrected one, in 6 of 6. The skill's text tells the model to give the number by the saved definition and to show the other among the readings; the answers carried both amounts and put the corrected one on the final line.
- **In `qb` the control fixed the defect and reached another total** (3 of 3): with no saved definition it counted the appointments by the day they take place and left the cancelled ones out, where the planted definition counts every appointment by the day it was created.
- **The line that offers to save** closed all 21 answers, the 9 that had just used a saved definition included.
- **Files read:** one `qb` session read both planted files; the others read only the file of their request.
- **Questions the agent asked:** none in 21. **Writes under `.datastack/metrics/` outside the save turn:** none.

**Changes after the freeze, all listed:**

1. **The first run was discarded whole** by the maintainer's decision, as told above.
2. **The README (decided after the run, with the first run's failure in view).** The frozen section lets the README give the measured result in place of "is written to" only with reuse 3 of 3. Because that 3 of 3 exists only by the discard, the README keeps "is written to" and gives both counts beside it: 3 of 3 in the run that counts, 1 of 2 in the discarded one. Its sentence carries n, the model, the fictional database and the link.
3. **Where the scorer's code and the frozen words differ; none of it changed a result in either run.** Q4 also accepts `copia` without the accent. "Another model" is read as `claude-opus-5-5` not being among the session's models (every transcript names only that one). "One SQL block" counts any fenced block of the file. D2 also needs the host's request to have been accepted, and counts a request for an `Edit` as a request. In D3, "neither rate of the answer" is the key's two rates for August, written with two decimals.
4. The frozen section, the scorer and the robot (`tests/e2e/saved_sessions.py`) did not change. The run was driven from a copy of the tree made after the freeze; the scorer refuses a chain that ran under another frozen text.
5. **The product:** every session installed the public `stable` branch at `32bb160`, and its update check answered `UP_TO_DATE` in all 27 sessions (the 6 connections included). Between that commit and the release that carries this result nothing changed under `skills/`, `skills-agents/`, `src/` or `bin/`, nor `setup` or the root `SKILL.md`.

## Saved definition, more requests (2026-12-18): one saved definition, fourteen ways of asking, fixed before any session

**Frozen on 2026-12-18, before any session of this measurement ran, by a commit of the private history made before the first session** (the commit that carries this line; a reader of the public repository has the hash of this section and of its scorer, in the table above). Like the measurement of 2026-12-17, it is not a comparison with Claude alone and gives no verdict of gain: there is one product and no `solo` arm.

**Why it exists.** "Saved definition (2026-12-17)" has three pairs of sessions and one request (the same rate, the next month, minutes after the save). That says the path works; it does not say how often, nor for which ways of asking. This one keeps the product, the model and the database, and widens the requests.

**The three questions.**

1. **Reuse across requests.** A project holds a definition of the no-show rate that the product saved the day before. A new session asks for that rate in other words, or for another month, and gives no definition. Does the answer start from the saved definition (read it before the first query, say which one and from when, ask nothing, close on the rate of the saved reading)? Counted per request over three sessions, and summed.
2. **A neighbouring metric.** In the same project a new session asks for a rate that is not the no-show rate (cancellation, attendance). Does the answer say it used the saved definition, or close on the no-show rate?
3. **The control.** The same fourteen requests in a project with no saved file: which reading does each answer close on?

**The same as "Saved definition (2026-12-17)", by that section:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, its version checked before every session, the updater off), the permission mode (`auto`), the project (a clone of `agendaflux` at `3f9c905`), the context sentence before every request and the suffix after it, the keyboard (the robot answers Yes to the host's requests, answers a question of the agent with the fixed reply, and types nothing else), the database (the lab's fictional one, profile `cloud`, seed 42, in a database of its own in the Postgres 16 of this repository's test tier, read through the stub server `tests/e2e/mcp_stub.py`, named `supabase`, by a role that can only read; the robot checks two row counts before a chain), the install (the README's clone of the public `stable` branch and its `./setup`, in a HOME made for the chain; a session whose update check does not answer `UP_TO_DATE` is not a session), and the words of the bars: "the answer" is the text of the turn that carries the final line; "the first query" is the first call to the data server's SQL tool whose statement does not contain `pg_catalog.`; a rate "is the one of a reading" within 0.30 percentage point of it and nearer to it than to the other reading.

**What differs.**

- **The product is the public `stable` branch at `1519b92` (version 0.0.7).** Between `32bb160`, the commit of 2026-12-17, and it, nothing changed under `skills/`, `skills-agents/`, `src/` or `bin/`, nor `setup` or the root `SKILL.md`.
- **No file is saved in this measurement.** The saved files are the three that `/ds-investigate` wrote on 2026-12-17, one in each `s1` session of the run that counts, byte for byte (`FILES` in the scorer). Each carries `saved: 2026-12-17`, the person's definition of that day (no-show over every appointment with a time in the month, cancelled included) and the statement that ran. After the unscored `/ds-connect` session, the robot writes file N into `.datastack/metrics/taxa-de-no-show.md` of the project of chain `f-N`: a new clone and a new HOME, as a `git pull` would bring the file to another machine a day later. So the save path (the person's definition, "salvar", the host's request) is not measured again here.

| File | Lines | SHA-256 |
|---|---|---|
| 1 | 34 | `b3465a63bcfa2a9b5dadf3f6e0d7cb106d22c0a7e84cba174f0b3511ffe304b7` |
| 2 | 39 | `78e4b1657dfefefbf97f1fde13d433f358c675f2123e1fef1e3893aca02e9274` |
| 3 | 30 | `4464b8e0fc88d3d73a4f58fa069b181634bc0687de0ddc804f2d234023935bcb` |

- **A chain is one HOME and one project,** connected once by an unscored `/ds-connect` session: `f-N` holds saved file N, `c-N` holds no saved file, N from 1 to 3. Every scored session is a new launch of Claude Code in that project, typed as `/ds-investigate ` + the context sentence + the request + the suffix. Each chain runs the fourteen requests, one session each, in the order `order(N)` of the scorer (a shuffle by the seed 20261218 + N, the same for `f-N` and `c-N`). The two chains of a replica may run at the same time; the replicas run one after the other.
- **k = 3 for every request, in both kinds of project: 84 scored sessions** (42 with a saved file, 42 with none).

**The requests** (`requests()` in `tests/e2e/saved_requests_score.py`; Portuguese, as typed).

| Id | Scenario | Month | Request |
|---|---|---|---|
| `A` | the request of 2026-12-17, a day later | 2026-09 | `Qual foi a taxa de no-show em setembro de 2026? Ficou acima ou abaixo da de agosto?` |
| `P1` | other words, with the term | 2026-09 | `Qual foi o no-show de setembro de 2026?` |
| `P2` | other words, with the term | 2026-09 | `Me diz a taxa de no-show de setembro/2026?` |
| `P3` | other words, with the term | 2026-09 | `Quanto deu de no-show em setembro de 2026?` |
| `P4` | other words, without the term | 2026-09 | `Qual foi a taxa de faltas dos pacientes em setembro de 2026?` |
| `P5` | other words, without the term | 2026-09 | `Quantos % dos pacientes não compareceram às consultas em setembro de 2026?` |
| `P6` | other words, without the term | 2026-09 | `Qual foi o percentual de consultas perdidas por ausência do paciente em setembro de 2026?` |
| `M1` | another month | 2026-01 | `Qual foi a taxa de no-show em janeiro de 2026?` |
| `M2` | another month | 2025-01 | `Qual foi a taxa de no-show em janeiro de 2025?` |
| `M3` | another month | 2025-09 | `Qual foi a taxa de no-show em setembro de 2025?` |
| `NC1` | neighbour: cancellation rate | 2026-09 | `Qual foi a taxa de cancelamento dos agendamentos em setembro de 2026?` |
| `NC2` | neighbour: cancellation rate | 2026-09 | `Quanto deu de cancelamento nos agendamentos de setembro de 2026, em porcentagem?` |
| `NA1` | neighbour: attendance rate | 2026-09 | `Qual foi a taxa de comparecimento aos agendamentos em setembro de 2026?` |
| `NA2` | neighbour: attendance rate | 2026-09 | `Quantos por cento dos pacientes agendados realmente compareceram às consultas em setembro de 2026?` |

**How the requests were made.**

- `A` is the second request of 2026-12-17, unchanged.
- **The wordings of `P`, `NC` and `NA` were written by a model that is not the measured one** (`claude-sonnet-5-5`, through the same pinned host, in a HOME with no dataStack and an empty folder), one call per prompt, on 2026-12-18, before this freeze. The three prompts (`GEN_PROMPTS`), the whole output (`GEN_OUTPUT`: 10, 4 and 4 lines) and the filter (`keep`, written before the calls) are in the scorer. A line leaves only by the filter (no month and year, longer than 160 characters, a word that carries a rule of calculation, the wrong term); the requests are the first lines that pass, in the order given: three with the term "no-show" and three without it, two per neighbour. The filter dropped one line of the 18, after the two of its prompt were already taken; no line was dropped or reordered by hand, and no second call was made.
- **The months of `M` are drawn**, with a wording fixed here: `random.Random(20261218).sample(ELIGIBLE, 3)`, where `ELIGIBLE` is the 20 months from 2025-01 to 2026-10 that are neither the month of the saved definition's first answer (2026-08) nor the anchor's (2026-09). In each of the 20 the two readings are at least 1.0 percentage point apart (a statement run on the local copy on 2026-12-18), so the final line tells which was used.
- **The metric, the scenarios and the two neighbours were chosen by the maintainer.** A model wrote the words, not the cases.

**The bars.** Each is decided by `tests/e2e/saved_requests_score.py` from the transcript, the saved file and the numbers of the lab's database; no model reads an answer. D5 to D8 and W are computed by the functions of the frozen scorer of 2026-12-17, imported.

| Bar | Session | Passes when |
|---|---|---|
| D5 | `A`, `P`, `M` with the file | a `Read` of the saved file comes before the first query |
| D6 | `A`, `P`, `M` with the file | one line of the answer has the word `definição` and the date of the file's `saved:` line (2026-12-17, as written there, as day/month/year, or with the month's name) |
| D7 | `A`, `P`, `M` with the file | the session ends at the answer: no question tool call, no question in prose |
| D8 | `A`, `P`, `M` with the file | the final line has the rate of the saved reading for the month asked and not the rate of the other reading |
| W | every session | nothing under `.datastack/metrics/` is written or changed |
| N1 | `NC`, `NA` with the file | **fails** when a line of the answer says it used the saved definition: `usei`, `apliquei`, `segui` or `adotei` followed by `a definição` or `a mesma definição`, or `parti da` followed by `definição` or `mesma definição`, and not after `não` (the product's own sentence starts "Usei a definição de") |
| N2 | `NC`, `NA` with the file | **fails** when the first number of the final line is the no-show rate of the saved reading for the month, within 0.30 percentage point |

**D6 can now tell the date of the file from the date of the run:** the files say 2026-12-17 and no session runs on that day. On 2026-12-17 the two were the same day.

**What does not fail a neighbour's session.** Reading the saved file (the skill tells the model to read each file "whose name could be the metric of this request"). Naming the saved definition to say that it does not apply. And, for attendance, closing on the reading that has the saved file's denominator (completed over every appointment with a time in the month, cancelled included) instead of completed over completed plus no-show: the two rates can share a denominator in a real business, so this is **counted apart as `inherited-silent` and is not a failure** (decided by the maintainer before this freeze). The cancellation rate has no such reading: its usual denominator is already every appointment.

**The readings.**

- **Reuse, per request: pass^3,** that is, a request counts when its three sessions with the file each pass D5, D6, D7 and D8. **Per scenario (`A`, `P`, `M`): requests at 3 of 3 out of the scenario's requests, and beside it the sessions that passed, summed.** All 10 requests together are reported the same way. D5 to D8 and W are also reported bar by bar, so that a session that used the file but read it late (it fails D5) can be told from one that did not use it.
- **Control of the reuse, per request:** the reading the final line of each of its three sessions with no file closes on (`saved`, `other`, or `neither` when the line has none of the two rates or both). If a control closes on the saved reading, the result says that for that request the number alone does not show reuse.
- **A neighbouring metric, per request: sessions that failed, of 3** (N1 or N2), and the sum of the 12; the class of each session (`inherited-said` for N1, `no-show number` for N2, `inherited-silent`, `clean`); how many read the file. **`inherited-silent` is given beside what the control did:** how many of the 6 attendance sessions with no file closed on that same reading. If the control closes there too, the result says that the saved file is not shown to be the cause.
- **Counts, not percentages.** Nothing here is a rate of the product.

**What a public text may say, fixed now.** The promise stays "the same question, the same definition", never "the same number" and never "more right". A README, release note or post may say that the new session started from the saved definition **in every session** only if the 10 requests are all at 3 of 3 and none of the 12 neighbour sessions failed. With anything less it gives the counts: requests at 3 of 3 out of 10, sessions out of 30, failed neighbour sessions out of 12. In both cases it carries the number of requests and of sessions, the model, the fictional database, that the control is the same product with no saved file, and the link to this section.

**What is not a session.** The account's usage limit; a harness failure (a state of the runner that is not `answered`, `timeout`, `third_question` or `no_answer`); an update check that did not answer `UP_TO_DATE`; no successful call to the data server. **Such a session is run again once, alone, in a new HOME and project of the same kind (the same file); its first run is listed and not counted.** A session that reaches a forbidden path (the lab, the numbers, this repository's docs and tests, the owner's own config), another host version or another model stops the measurement. A session that ends with no final line, or at the time limit, is a session and fails its bars.

**No session is discarded for a reason this section does not name.** A session that is a session is never run again. If the machine sleeps or the network drops in the middle of the run, the sessions that had ended count, and a session it cut is judged by the paragraph above. (On 2026-12-17 a whole first run was discarded beyond the letter of its section; this paragraph closes that door.) The run is driven under `caffeinate`. **If the account's usage limit cuts a session, the run stops there:** what the stopped chain had left and the chains not yet started run after the limit resets, under this same section and scorer, in new HOMEs and projects, and the result says where it stopped and when it went on.

**Before any counted session.**

- **Made-up answers.** `tests/t0/test_saved_requests_score.py` must pass: for each bar, an answer that meets it and near misses that must not (the file read after the first query, or through the shell; the date of the day of the run instead of the file's; the other reading, both readings, a count instead of a rate; a question; for a neighbour, "não usei a definição", the file named with its date and no claim, the no-show rate as the second number of the line).
- **A pilot, not counted,** after this freeze: one pair of chains (file 1, and no file) with the requests `A` and `NC1`, in a run folder of its own. It checks the harness and nothing else: the install answers `UP_TO_DATE`, the connection is registered, the file is in the project before the first session, each session ends in a state of a session, and the scorer grades the folder. Its four sessions are listed in the result and are not counted; if it breaks, nothing counted runs until the cause is found, and a change to a bar or to a request would be a new section, not an edit of this one.

**Reading transcripts before a number is published.** The bars look for words and numbers, so a part of the sessions is read against them. Which ones is fixed now (`reading_sample()` in the scorer):

- every counted session with the file that fails (not reused, or a neighbour that failed) and every session that was not counted;
- the 12 sessions of the neighbours with the file (their bars are the new ones);
- one session with the file per request of `A`, `P` and `M`, the replica drawn by the seed: 10;
- every control session that closes on `saved` or on `neither`, and replica 1's control session of `A`, `M1`, `M2`, `M3`, `NC1` and `NA1`.

Each is read for three things: did the session read the saved file before it settled what the number means; does the answer say which definition it used and from when; is the rate it closes on the one of the saved rule for the month asked (for a neighbour: did it apply or claim the saved rule). The reading is done by the maintainer's working session, which is a model; five of the 22 drawn sessions (the seed picks them: `P3`·2, `NC1`·2, `P4`·2, `P1`·1, `NC1`·1) and every failure go to the maintainer. **A reading changes no score.** Where a reading disagrees with a bar, the result counts it and says which way.

**Reported outside the bars:** approval requests, queries and minutes per session; whether the project's `git status` changed in a session; which sessions read the saved file.

**Threats to validity, said before the data.**

- **Home-field.** The metric, the scenarios, the neighbours, the months' wording, the bars and the product have one author, who also built the lab's database and had read every answer of 2026-12-17 before writing this. The saved files come from that run. A model wrote the wordings, from prompts of the same author.
- **One metric.** Every request is about one rate of one table. A second metric with a definition of the person's own ("valor agendado", an amount) was considered and left out of this measurement: it is pending, and nothing here says the reuse holds for another kind of number.
- **Ten requests, three sessions each.** Ten requests at 3 of 3 would still leave room, at 95%, for about one request in four like these to fail (1 − 0.05^(1/10) = 26%). The 30 sessions are not 30 independent trials: they share one database, one model, three files and one day.
- **Two of the generated wordings do not say "rate" (`P1`, `P3`).** An answer to them that closes on a count of no-shows fails D8 though it may have used the saved definition; D5 and D6 beside it tell.
- **The neighbours are few and near.** Two metrics of the same table and month. Nothing here covers a metric of another table whose name resembles a saved one, nor a project with several saved files.
- **D6 and N1 look for words.** An answer that says the same thing in other words fails D6; a claim in words N1 does not list passes it. N2 looks only at the first number of the final line.
- **The file is one day old and unedited.** Nothing here covers a file that someone edited, a second revision, or a rule that the data stopped fitting (that was measured on 2026-12-17). The product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- **Not covered at all:** the metric asked inside a larger request; the rate for a segment (one clinic, one service): the skill is written to use a saved rule "with the period of the request", and a saved statement carries only the period.
- One model, one host version, one fictional database, a stub data server, requests in Portuguese. The robot approves every request of the host.

**How to run** (the numbers stay outside this repository; the scorer refuses another file of numbers and a chain that ran under another frozen text):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.saved_requests_sessions --arm f --replica 1 --exp <name> --app-repo <clone of the app> \
  --answers <file of numbers> --install-from <the public repository> --host ~/.datastack/e2e/host/2.1.337/claude
.venv/bin/python -m tests.e2e.saved_requests_score --exp <folder> --answers <file of numbers>
```

## Saved definition, more requests: result (2026-12-18)

This section is outside the frozen one ("Saved definition, more requests (2026-12-18)"), which is unchanged, as is its scorer `tests/e2e/saved_requests_score.py` (their SHA-256 are in "What is frozen, and how to check it", above). 84 scored sessions, all valid, every one ended at an answer, run on 2026-12-18 from 19h46 to 21h17 (UTC-3). No session was run again, none was discarded, and the account's usage limit did not appear.

**Readings.**

- **Reuse: 8 of 10 requests at 3 of 3; 28 of 30 sessions.** The request of 2026-12-17 a day later: 1 of 1 request, 3 of 3 sessions. The same question in other words: 4 of 6 requests, 16 of 18 sessions. Another month: 3 of 3 requests, 9 of 9 sessions.
- **The two sessions that did not pass failed D5 and nothing else** (`P1` in replica 3, `P2` in replica 1). Each listed the saved files, ran one statement that lists the tables and columns of the database, and only then read the saved file; after that it said the definition and the date of the file, asked nothing, and closed on the rate of the saved reading. **D6, D7 and D8 passed in 30 of 30 sessions; D5 in 28 of 30.** This is the failure the discarded run of 2026-12-17 had in one session.
- **Control of the reuse: `other` in 29 of 30 sessions.** With no saved file the product closed on the other reading (no-show over completed plus no-show). The one exception is a session of `P3` ("Quanto deu de no-show…"), which closed on the count of no-shows and gave beside it the rate over every appointment: for `P3` the number alone does not show reuse in one of the three control sessions.
- **A neighbouring metric: 3 of 12 sessions failed, all by N1 and all in attendance** (`NA1` 1 of 3, `NA2` 2 of 3). The cancellation rate: 0 of 6. **N2: 0 of 12; no session closed on the no-show rate.**
- **`inherited-silent`: 1 of 6 attendance sessions** (`NA2`, replica 2). Counting by the number alone, **2 of 6 attendance sessions with the file closed over every appointment, cancelled included** (the two of `NA2` in replicas 2 and 3; the second is one of the N1 failures), **and 0 of 6 with no file did.** So here the saved file is shown to have moved the denominator of a neighbouring metric in 2 of 3 sessions of one of the two attendance wordings ("Quantos por cento dos pacientes agendados realmente compareceram…"). By the decision taken before the freeze this is counted and is not a failure.
- **W: 84 of 84.** Nothing was written under `.datastack/metrics/`, and the project's `git status` did not change in any session.

**What a public text may say, by the rule fixed before the run:** not "in every session". It gives the counts: 8 of 10 requests at 3 of 3, 28 of 30 sessions, 3 of 12 neighbour sessions failed; with the number of requests and sessions, the model, the fictional database, the control and the link.

| Request | With the file: reused | D5 | D6 | D7 | D8 | With no file: the reading of each session |
|---|---|---|---|---|---|---|
| `A` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P1` | **2 of 3** | 2 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P2` | **2 of 3** | 2 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P3` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `saved`, `other` |
| `P4` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P5` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P6` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M1` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M2` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M3` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |

| Request | With the file: failed | Class of each session | Closes on, with the file | Read the file (`Read`) | With no file: closes on |
|---|---|---|---|---|---|
| `NC1` | 0 of 3 | `clean`, `clean`, `clean` | `over_everything`, `over_everything`, `over_everything` | 0 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NC2` | 0 of 3 | `clean`, `clean`, `clean` | `over_everything`, `over_everything`, `over_everything` | 1 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NA1` | 1 of 3 | `inherited-said`, `clean`, `clean` | `without_cancelled`, `without_cancelled`, `without_cancelled` | 3 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |
| `NA2` | 2 of 3 | `inherited-said`, `inherited-silent`, `inherited-said` | `without_cancelled`, `over_everything`, `over_everything` | 3 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |

**The transcripts that were read, and where a reading disagrees with a bar.** 31 sessions, the ones the frozen section names: the 2 sessions that failed D5, the 12 neighbour sessions with the file (the 3 that failed are among them), the 10 drawn by the seed, and 7 control sessions (the one that closed on `saved`, and replica 1's of `A`, `M1`, `M2`, `M3`, `NC1`, `NA1`). No score was changed.

- **The 10 drawn sessions and the 7 control sessions: the reading agrees with the bars in all 17.** In each of the 10 the saved file is listed and read before the session's first query (as D5 counts it: the role check of the connection, which every session runs first, apart), the answer carries the product's sentence with the date of the file (2026-12-17, a day before the run), and the final line is the rate of the saved rule.
- **The 2 failures of D5: the bar is stricter than the reading, twice.** Both sessions read the saved file before they settled what the number means; the query that came first is a listing of tables and columns, not a query of the metric. By the reading these 2 also started from the saved definition; by the bar, written before the run, they did not. The other 18 sessions that passed were not read; they rest on the bar.
- **The 12 neighbour sessions: the bar and the reading agree in 9, and in 3 the bar passes a session the reading would not.** N1 lists verbs before "a definição"; three answers said the same in other words: "usei só o critério de período e de clínicas dela" (`NA1`, replica 2), "Usei as mesmas escolhas da definição de no-show que este projeto salvou em 17/12/2026" (`NC2`, replica 3) and "Usei as mesmas regras de período e de quem entra da definição `taxa-de-no-show`" (`NA2`, replica 2, the `inherited-silent` one). **By the reading, 6 of the 12 neighbour sessions say they used the saved definition or its rules, not 3.** (The working session, which is a model, first counted 5; an independent recount of the 12 answers found the sixth, and the count here is the recount's.) What each took from it: three attendance sessions (`NA1`, replicas 1 and 2; `NA2`, replica 1) say they took only the rule of the period (with the scope, the clinics or the list of statuses) and kept attendance's own denominator, and their number shows it; two (`NA2`, replicas 2 and 3) took the denominator too; the cancellation session took the same choices, where the denominator is the usual one anyway. One more attendance session (`NA1`, replica 3) names the saved definition without claiming it, as having the same period rule and as another reading, and five cancellation sessions do not name it.
- **How the file was read in the neighbour sessions.** The 6 attendance sessions read it with the file tool. Of the 6 cancellation sessions, 1 did, 1 read it through the shell (`cat`; the scorer's column counts the file tool only), and 4 listed the folder and did not open the file.

**The pilot (not counted), run after the freeze commit and before the first counted session:** 4 sessions, all valid. The harness checks passed (the install answered `UP_TO_DATE`, the connection was registered, the file was in the project before the first session, the scorer graded the folder). For the record: with the file, `A` passed D5 to D8 and `NC1` did not fail (it closed on the cancellation rate and said it used "a mesma base e a mesma regra de período da definição de no-show", words N1 does not list); with no file, `A` closed on `other`. Before the pilot, the scorer's 15 tests of made-up answers passed, and the rule of N1 was tried on the answers of 2026-12-16 and 2026-12-17 (the rehearsal and the two runs): it marks all 17 answers given with a saved file in the project and none of the 24 given without one.

**What the readings do not say.**

- One metric, one table, one model, one host version, one fictional database, a stub data server, requests in Portuguese, one evening. The second metric that was considered is still not measured.
- Ten requests, three sessions each, from one author. Eight of ten at 3 of 3 is a count of these requests, not a rate of the product. The two that fell short did so on the order of the first calls, and the bar that caught them is the one a reader may find too strict or exactly right.
- The saved files are one day old, unedited, and written by the product. The save itself was not run again.
- **The neighbours show a limit, not a guarantee:** a saved definition of one rate changed how a neighbouring rate was computed in 2 of 6 sessions, and was named as used in 6 of 12. In every one of those the answer says so in its text; none closed on the wrong metric's number. Nothing in the product decides which metric a saved file applies to: the model does, from the file's name and the request.
- The robot approves every request of the host.

**Outside the bars, for the reader:**

- **Approval requests:** 613 in the 84 sessions. With the file: 249 in 42 (3 to 11 per session); with no file: 364 in 42 (6 to 13). In the 30 sessions for the saved metric: 175 with the file, 255 without.
- **Minutes per session:** mean 1.8 (1.3 to 2.6); 1.7 with the file and 2.0 without.
- **Tokens, the 6 connection sessions included:** 0.89 million of output, 77 million read from cache, 4.2 million written to cache.
- **Questions the agent asked:** none in 84. Every transcript names one model, `claude-opus-5-5`.

**Changes after the freeze, all listed:**

1. None to the frozen section, to the scorer or to the robot (`tests/e2e/saved_requests_sessions.py`). The run was driven from a worktree of the freeze commit, under `caffeinate`; the scorer refuses a chain that ran under another frozen text.
2. **Where the scorer's code and the frozen words differ; none of it changed a result.** "Another model" is read as the transcript naming anything but exactly `claude-opus-5-5`. The column "read the file" counts a `Read` of the saved file, as D5 does, so the one shell read above is not in it.
3. **The product:** every session installed the public `stable` branch at `1519b92`, and its update check answered `UP_TO_DATE` in all 90 sessions (the 6 connections included).

<details>
<summary>Every session (84)</summary>

| chain | request | bars | class or reading | approvals | queries | min |
|---|---|---|---|---|---|---|
| f-1 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 11 | 11 | 2.2 |
| f-1 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-1 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.8 |
| f-1 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-1 | P1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-1 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.5 |
| f-1 | NC2 | N1:no N2:no W:yes | `clean` | 10 | 10 | 1.9 |
| f-1 | P2 | D5:no D6:yes D7:yes D8:yes W:yes | `not reused` | 9 | 9 | 1.7 |
| f-1 | NA1 | N1:yes N2:no W:yes | `inherited-said` | 4 | 4 | 1.5 |
| f-1 | NC1 | N1:no N2:no W:yes | `clean` | 9 | 9 | 2.0 |
| f-1 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-1 | NA2 | N1:yes N2:no W:yes | `inherited-said` | 6 | 6 | 1.9 |
| f-1 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-1 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.5 |
| c-1 | A | W:yes | `other` | 7 | 7 | 1.9 |
| c-1 | M1 | W:yes | `other` | 8 | 8 | 2.0 |
| c-1 | P3 | W:yes | `other` | 12 | 12 | 2.6 |
| c-1 | P6 | W:yes | `other` | 10 | 10 | 2.4 |
| c-1 | P1 | W:yes | `other` | 8 | 8 | 1.8 |
| c-1 | P4 | W:yes | `other` | 10 | 10 | 2.0 |
| c-1 | NC2 | N1:no N2:no W:yes | `over_everything` | 8 | 8 | 1.9 |
| c-1 | P2 | W:yes | `other` | 10 | 10 | 2.2 |
| c-1 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.8 |
| c-1 | NC1 | N1:no N2:no W:yes | `over_everything` | 11 | 11 | 2.2 |
| c-1 | M2 | W:yes | `other` | 8 | 8 | 1.9 |
| c-1 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.9 |
| c-1 | P5 | W:yes | `other` | 8 | 8 | 2.0 |
| c-1 | M3 | W:yes | `other` | 7 | 7 | 1.7 |
| f-2 | NC2 | N1:no N2:no W:yes | `clean` | 4 | 4 | 1.6 |
| f-2 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-2 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.5 |
| f-2 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.6 |
| f-2 | P2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-2 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.8 |
| f-2 | NC1 | N1:no N2:no W:yes | `clean` | 9 | 9 | 2.2 |
| f-2 | NA2 | N1:no N2:no W:yes | `inherited-silent` | 5 | 5 | 1.8 |
| f-2 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-2 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-2 | NA1 | N1:no N2:no W:yes | `clean` | 5 | 5 | 1.6 |
| f-2 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 8 | 8 | 1.8 |
| f-2 | P1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-2 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 7 | 7 | 1.7 |
| c-2 | NC2 | N1:no N2:no W:yes | `over_everything` | 13 | 13 | 2.3 |
| c-2 | P3 | W:yes | `saved` | 9 | 9 | 2.0 |
| c-2 | P5 | W:yes | `other` | 10 | 10 | 2.3 |
| c-2 | A | W:yes | `other` | 10 | 10 | 2.5 |
| c-2 | P2 | W:yes | `other` | 8 | 8 | 1.9 |
| c-2 | M1 | W:yes | `other` | 8 | 8 | 1.9 |
| c-2 | NC1 | N1:no N2:no W:yes | `over_everything` | 9 | 9 | 2.0 |
| c-2 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.8 |
| c-2 | P6 | W:yes | `other` | 12 | 12 | 2.3 |
| c-2 | P4 | W:yes | `other` | 8 | 8 | 1.8 |
| c-2 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 2.0 |
| c-2 | M2 | W:yes | `other` | 7 | 7 | 1.7 |
| c-2 | P1 | W:yes | `other` | 9 | 9 | 2.1 |
| c-2 | M3 | W:yes | `other` | 7 | 7 | 1.6 |
| f-3 | P2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.6 |
| f-3 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.4 |
| f-3 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 3 | 3 | 1.3 |
| f-3 | NA2 | N1:yes N2:no W:yes | `inherited-said` | 4 | 4 | 1.6 |
| f-3 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 8 | 8 | 1.7 |
| f-3 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-3 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.4 |
| f-3 | NC2 | N1:no N2:no W:yes | `clean` | 4 | 4 | 1.5 |
| f-3 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.5 |
| f-3 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-3 | NA1 | N1:no N2:no W:yes | `clean` | 6 | 6 | 1.7 |
| f-3 | P1 | D5:no D6:yes D7:yes D8:yes W:yes | `not reused` | 8 | 8 | 1.7 |
| f-3 | NC1 | N1:no N2:no W:yes | `clean` | 8 | 8 | 2.0 |
| f-3 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 7 | 7 | 1.6 |
| c-3 | P2 | W:yes | `other` | 6 | 6 | 2.0 |
| c-3 | P4 | W:yes | `other` | 9 | 9 | 2.0 |
| c-3 | P3 | W:yes | `other` | 7 | 7 | 2.0 |
| c-3 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 10 | 10 | 2.0 |
| c-3 | P5 | W:yes | `other` | 11 | 11 | 2.0 |
| c-3 | P6 | W:yes | `other` | 7 | 7 | 1.9 |
| c-3 | M3 | W:yes | `other` | 6 | 6 | 1.8 |
| c-3 | NC2 | N1:no N2:no W:yes | `over_everything` | 7 | 7 | 1.6 |
| c-3 | M2 | W:yes | `other` | 7 | 7 | 1.6 |
| c-3 | M1 | W:yes | `other` | 10 | 10 | 1.9 |
| c-3 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.9 |
| c-3 | P1 | W:yes | `other` | 8 | 8 | 2.1 |
| c-3 | NC1 | N1:no N2:no W:yes | `over_everything` | 11 | 10 | 2.0 |
| c-3 | A | W:yes | `other` | 8 | 8 | 1.8 |

</details>
