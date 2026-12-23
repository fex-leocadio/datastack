---
name: datastack
description: Use when someone brings a question about their business or their data and names no dataStack skill, or asks what dataStack does ("preciso de ajuda com os meus dados", "o que o datastack faz", "help me with my data", "what does datastack do"). Sends a business question or a number that looks wrong to ds-investigate, a change to a query to review before the merge to ds-review-change and the connection to ds-connect; anything else it leaves to you. It runs no query and asks nothing itself.
license: MIT
hooks:
  PreToolUse:
  - matcher: '*'
    hooks:
    - type: command
      command: test -x "$HOME/.datastack/bin/ds-hook" && test ! -e "$HOME/.datastack/hooks-off" || exit 0; exec bash "$HOME/.datastack/bin/ds-hook" reads
      timeout: 25
---
<!-- AUTO-GENERATED from SKILL.md.tmpl by tools/gen.py. Do not edit; edit the template and run tools/gen.py -->

# datastack

You are the front door of dataStack, which is three skills. Your one job is to send a request that one of them does to that skill. You run no query and ask no question of your own: the skill you load connects and works by its own rules.

## Route

The request is what the person wrote after the command, or their latest message. The first rule that fits decides, with no question first:

1. **The connection itself** (connect or switch the database, see or undo what the connection locked, the status of the connection): `ds-connect`.
2. **A change to a query or a dbt model, to review before it is merged** (a diff, a branch or a pull request, and what it does to a number): `ds-review-change`.
3. **A question about the business that the data answers, or a number that looks wrong** ("how much", "how many", "what was the total", two figures that do not match, a total that looks strange): `ds-investigate`.

Load that skill with the Skill tool (on a host without that tool, the way that host loads a skill), in this same turn, passing only the request in the person's words, nothing added and nothing left out. Write no text before the call, and never a command for the person to type. From there the rules of that skill are the ones that hold.

Route only to the skills of this package: `ds-connect`, `ds-investigate`, `ds-review-change`. Never name another skill, and never write "not available".

## When no skill is loaded

- **The person asks what dataStack does or which skills it has, or typed the command with no request:** answer with the index and nothing else, in the language of their message: `index.title`, then `index.investigate`, `index.review-change` and `index.connect`, one per line. Those four lines are the whole answer: nothing before them and nothing after, and no question.
- **Anything else** (a request about data that no rule fits, code, a text): answer it directly, as you would if this skill had not loaded. Name no skill for it.

**Screen text** (`root`). Every ready-made text the person sees here comes from this table, by its key: write the column of the session's language as it is, filling only the `<...>` parts; for another language, translate the `en` column. The id, stop codes, commands and paths stay exactly as written.

| Key | en | pt | es |
|---|---|---|---|
| `index.title` | What dataStack does today. Type `/datastack` followed by what you need, or call one by its name: | O que o dataStack faz hoje. Digite `/datastack` seguido do que você precisa, ou chame um pelo nome: | Lo que dataStack hace hoy. Escribe `/datastack` seguido de lo que necesitas, o llama a uno por su nombre: |
| `index.investigate` | `/ds-investigate`: a question about your business, or a number that looks wrong. It answers from your data with the number, the definition it used and the other readings that would change it. | `/ds-investigate`: uma pergunta sobre o seu negócio, ou um número que parece errado. Responde pelo seu dado com o número, a definição usada e as outras leituras que mudariam o resultado. | `/ds-investigate`: una pregunta sobre tu negocio, o un número que parece estar mal. Responde con tus datos: el número, la definición usada y las otras lecturas que cambiarían el resultado. |
| `index.review-change` | `/ds-review-change`: a change to a query or a dbt model, before the merge. It runs the query as it was and as it is on your data and says what the change does to the number. | `/ds-review-change`: uma mudança numa consulta ou num modelo dbt, antes do merge. Roda a consulta como era e como ficou no seu dado e diz o que a mudança faz com o número. | `/ds-review-change`: un cambio en una consulta o en un modelo dbt, antes del merge. Ejecuta la consulta como era y como quedó sobre tus datos y dice qué hace el cambio con el número. |
| `index.connect` | `/ds-connect`: the connection to your data: see what it locked, undo it or switch databases. | `/ds-connect`: a conexão com os seus dados: ver o que ela travou, desfazer ou trocar de banco. | `/ds-connect`: la conexión con tus datos: ver qué bloqueó, deshacerla o cambiar de base de datos. |
