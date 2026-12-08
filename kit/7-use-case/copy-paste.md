# Use case: copy and paste

Each grey block has a copy button at its top right. Paste it into the box named above it, **replacing** what is there.

## Do this now: Assess vulnerabilities node

Change only the **Task** box. This fixes the jumbled text and asks the agent to run the package check properly.

**Task**

```text
Assess the vulnerabilities of this codebase. In the digest, [MASKED SECRET] marks a hard-coded secret that was hidden, so report it as a finding.

Before writing the report, call the tool dotnet_vulnerability_lookup exactly once. Its input "packages" must be one line of text listing every NuGet package and version from the dependency report, in this form: Name 1.2.3; OtherName 4.5.6

Formatting: do not use any tables, use lists instead. In "Vulnerable packages" write one bullet per advisory with package, version, advisory ID, severity and fixed-in version. In "Code and configuration findings" write one numbered item per finding with Severity, File (file name only, not the full path), Evidence and Fix on separate lines.
```

Save the node, click **Save As Draft**, then run:

```text
https://github.com/AksshayMathew/aiforce-dotnet-agents/tree/main/kit/1-sample-code/OrderDesk
```

Expected under "Vulnerable packages":

- Newtonsoft.Json 12.0.1: one High, fixed in 13.0.1
- System.Data.SqlClient 4.8.0: one High (fixed in 4.8.6), one Moderate (fixed in 4.8.5)
- System.Text.RegularExpressions 4.3.0: one High, fixed in 4.3.1
- Swashbuckle.AspNetCore 6.5.0: none found

If it still says the check could not be performed, open **Trace**, open the **Assess vulnerabilities** step, and photograph the input and output of `dotnet_vulnerability_lookup`.

## All node settings, for reference

The **Start** node's output is always `user_input`.

### read_code (Tool node)

Tool `dotnet_code_ingest`, execute after **Start**, output `code_digest`.

**source**

```text
{user_input}
```

### Summarize codebase

Agent `dotnet_summarizer`, execute after **read_code**, output `code_summary`.

**Task**

```text
Summarize the codebase. The input is a code digest already produced by dotnet_code_ingest, so do not call that tool. Search the knowledge base once, then write your report.
```

**Input**

```text
{code_digest}
```

### Analyze dependencies

Agent `dotnet_dependency_analyzer`, execute after **Summarize codebase** AND **read_code**, output `dependency_report`.

**Task**

```text
Analyze the dependencies of this codebase.
```

**Input**

```text
CODE DIGEST:
{code_digest}

SUMMARY FROM PREVIOUS AGENT:
{code_summary}
```

### Assess vulnerabilities

Agent `dotnet_vulnerability_assessor`, execute after **Analyze dependencies** AND **read_code**, output `vulnerability_report`. The Task is at the top of this page.

**Input**

```text
CODE DIGEST:
{code_digest}

SUMMARY:
{code_summary}

DEPENDENCY REPORT:
{dependency_report}
```

## Later: handle non-.NET input

Do this only after the package check works. It is not tested yet.

### is_dotnet (Router node)

Execute after **read_code**. Section name `usable`. Anything that does not match follows the default path.

| Condition | Field | Operator | Value |
|---|---|---|---|
| 1 | `code_digest` | contains | `STATUS: OK` |
| OR 2 | `code_digest` | contains | `STATUS: PARTIAL` |

Then change **Summarize codebase** to execute after **is_dotnet (usable)** AND **read_code**.

### explain_problem

Agent `dotnet_summarizer`, execute after **is_dotnet (default)** AND **read_code**, output `problem_message`.

**Task**

```text
The input is a result from dotnet_code_ingest that has no usable C# code. Give the matching fixed reply. Do not call any tool.
```

**Input**

```text
{code_digest}
```

### Test

This address has no C# code, so only the "No C#/.NET code was found" message should appear:

```text
https://github.com/octocat/Hello-World
```

Then **Publish**: name `.NET Codebase Health Check`, pick a catalogue and category, leave **A2A** off.
