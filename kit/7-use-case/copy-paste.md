# Use case: copy and paste

Each grey block has a copy button at its top right. Paste it into the box named above it, **replacing** what is there.

## Do this now: fix the package check

**Why:** when the agent calls the lookup tool, AI Force answers `422: Missing required input: packages`, even though the agent sent the packages. So the workflow runs the tool itself, in its own **Tool node**, the same way `read_code` does, and hands the result to the agent.

### Step 1. Add a Tool node

| Field | Value |
|---|---|
| Node type | Tool |
| Name | `check_packages` |
| Tool | `dotnet_vulnerability_lookup` |
| Execute After | **Analyze dependencies** AND **read_code** |
| Output | `advisory_results` |

**packages** (the tool's input box)

```text
{code_digest}
```

### Step 2. Change the Assess vulnerabilities node

**Execute After:** **check_packages** AND **Analyze dependencies** AND **read_code**

**Task**

```text
Assess the vulnerabilities of this codebase. In the digest, [MASKED SECRET] marks a hard-coded secret that was hidden, so report it as a finding.

The package check has already been run for you. Its output is under ADVISORY RESULTS in the input: treat it as the result of dotnet_vulnerability_lookup. Skip step 2 of your workflow and do not call any tool.

This replaces the table instructions in your report format: never write a table or the | character. In "Vulnerable packages" write one bullet per advisory:
- Package version: advisory ID, severity, fixed in version
In "Code and configuration findings" write each finding like this, using the file name only, not the full path:
1. Severity: weakness
   - File:
   - Evidence:
   - Fix:
```

**Input**

```text
CODE DIGEST:
{code_digest}

SUMMARY:
{code_summary}

DEPENDENCY REPORT:
{dependency_report}

ADVISORY RESULTS:
{advisory_results}
```

### Step 3. Run it

Save both nodes, click **Save As Draft**, then **Test Workflow** with:

```text
https://github.com/AksshayMathew/aiforce-dotnet-agents/tree/main/kit/1-sample-code/OrderDesk
```

In **Trace**, the `check_packages` output should start with `STATUS: OK`.

Expected under "Vulnerable packages":

- Newtonsoft.Json 12.0.1: one High, fixed in 13.0.1
- System.Data.SqlClient 4.8.0: one High (fixed in 4.8.6), one Moderate (fixed in 4.8.5)
- System.Text.RegularExpressions 4.3.0: one High, fixed in 4.3.1
- Swashbuckle.AspNetCore 6.5.0: none found

If `check_packages` shows an error instead, photograph its input and output.

## The other nodes (no change)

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
