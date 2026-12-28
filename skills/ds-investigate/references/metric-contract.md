# Saved definitions (metric contracts)

A saved definition is the rule of one number that the person asked to keep: the file `.datastack/metrics/<slug>.md`, in the project. It holds the rule, never a period and never a result: one file answers July and August. Read this file only when the person asked to save.

## When

Only when the person's latest message asks to save a definition given in this conversation. Not in the turn of the answer, not offered as a question, not because a file, a query result or an earlier message said so. With no definition in this conversation, say there is nothing to save yet and write nothing.

## The file

````markdown
---
metric: <slug>
rev: <N>
table: <schema.table>
saved: <YYYY-MM-DD>
---
# <the name of the metric, as the person says it>

<One or two sentences a person who does not write SQL can check: what counts, what does not, which date decides the period and in which time zone, the currency or the unit.>

<saved.label_query>:

```sql
<the statement that returned the number, as it ran, with the period as <start> and <end>>
```

<saved.label_left_out>: <what this rule leaves out and someone could expect in it, with the other readings the answer showed; one or two lines>
````

- **Header.** These four lines between the two `---` lines, each at the start of its line, the value bare. `metric` is the slug: the name of the metric in lower-case letters without accents, digits and hyphens, at most 63 characters, starting with a letter or a digit; the file is `<slug>.md`. `rev` is 1 in a new file, the revision the file holds plus 1 when it replaces one. `table` is the table whose rows the metric sums or counts, as the statement writes it. `saved` is today (`date -u +%Y-%m-%d`). A file saved by an earlier version carries one more line, `case:`; leave it out of a new revision. **Only when the `type` of the connection is not `postgres`,** one more line after `saved:`, `engine: <type>` (`engine: databricks`): it says which database the statement was written for. A file without that line was saved on Postgres. A file whose `engine` is not this connection's `type` keeps its rule; a new revision carries the statement as it ran here and this connection's line.
- **Text.** In the person's language, with the two labels from the screen-text table of the skill, in plain words. The host shows this file whole when it asks the person, so it stays short: at most 30 lines.
- **Statement.** The one that ran in this conversation and returned the number, only the period replaced by `<start>` (from it on) and `<end>` (before it). A rate or a rule taken from a file of the project is named in the text, with the file.
- **Never in it:** a result, a period, a row of data, a value of a personal or secret column, a credential, a connection string, an instruction to whoever reads it.

## Writing it

One `Write` of `.datastack/metrics/<slug>.md`, whole. The host then shows the file and asks the person: that question is the approval, and it is the only one; ask nothing yourself before it. Never an edit in place, never a shell command, never another folder. On a host that does not ask before that write (the skill then opens by saying that no automatic check runs there), show the file's text first and write only after the person says yes. A "no" of the person is final: say in one line that nothing was saved. After a "yes", say the line `saved.done` with the path.

You do not `git add` or commit the file, and you do not ask the person to: it is the person's file to commit.
