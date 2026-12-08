# Use case: .NET Codebase Health Check

Each grey block has a copy button at its top right.

## Fix a jumbled report or a failed package check

1. Add the `check_packages` node and update **Assess vulnerabilities** (sections 5 and 6 below).
2. In **Prompt Studio**, open `dotnet_vulnerability_prompt`. Replace the whole System Prompt with [this file](../6-vulnerability-agent/system-prompt.txt) (use its **Copy raw file** button), save and publish.
3. Run the workflow again.

If a table still appears, the agent is still using the old prompt. Create a new agent `dotnet_vulnerability_assessor_v2` with the same settings and the updated prompt, publish it, and select it in the **Assess vulnerabilities** node.

## How the flow should look

```mermaid
flowchart TD
    S([Start]) -->|user_input| R[read_code<br/>Tool]
    R -->|code_digest| A[Summarize codebase<br/>Agent]
    A -->|code_summary| D[Analyze dependencies<br/>Agent]
    D -->|dependency_report| C[check_packages<br/>Tool, NEW]
    C -->|advisory_results| V[Assess vulnerabilities<br/>Agent, CHANGED]
    R -. code_digest .-> D
    R -. code_digest .-> C
    R -. code_digest .-> V
    classDef todo fill:#fff3cd,stroke:#b58900,color:#000
    class C,V todo
```

Dotted lines carry `code_digest` to later nodes. On the AI Force canvas they may hide behind the boxes, so it can look like one straight line.

## Check every node

| # | Node | Type | Execute After (join with AND) | Output | To do |
|---|---|---|---|---|---|
| 1 | Start | Start | none | `user_input` (fixed) | check |
| 2 | `read_code` | Tool | Start | `code_digest` | check |
| 3 | Summarize codebase | Agentic | read_code | `code_summary` | check |
| 4 | Analyze dependencies | Agentic | Summarize codebase, read_code | `dependency_report` | check |
| 5 | `check_packages` | Tool | Analyze dependencies, read_code | `advisory_results` | **add** |
| 6 | Assess vulnerabilities | Agentic | check_packages, Analyze dependencies, read_code | `vulnerability_report` | **change** |

Click a node to open it and compare its boxes with the matching section below.

## 2. read_code (check)

Tool: `dotnet_code_ingest`

**source**

```text
{user_input}
```

## 3. Summarize codebase (check)

Agent: `dotnet_summarizer`

**Task**

```text
Summarize the codebase. The input is a code digest already produced by dotnet_code_ingest, so do not call that tool. Search the knowledge base once, then write your report.
```

**Input**

```text
{code_digest}
```

## 4. Analyze dependencies (check)

Agent: `dotnet_dependency_analyzer`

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

## 5. check_packages (ADD)

**Why:** when the agent calls this tool itself, AI Force answers `422: Missing required input: packages`. So the workflow runs the tool, the same way `read_code` does.

Click **New Node**. Node Type **Tool**, Node Name `check_packages`, Execute After **Analyze dependencies** AND **read_code**, Tool `dotnet_vulnerability_lookup`, Output `advisory_results`.

**packages**

```text
{code_digest}
```

## 6. Assess vulnerabilities (CHANGE)

Agent: `dotnet_vulnerability_assessor`. Add **check_packages** to Execute After, then replace the Task and the Input.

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

## Test

Click **Save As Draft**, then **Test Workflow** with:

```text
https://github.com/AksshayMathew/aiforce-dotnet-agents/tree/main/kit/1-sample-code/OrderDesk
```

In **Trace**, the `check_packages` output should start with `STATUS: OK`. If it shows an error, photograph its input and output.

Expected under "Vulnerable packages":

- Newtonsoft.Json 12.0.1: one High, fixed in 13.0.1
- System.Data.SqlClient 4.8.0: one High (fixed in 4.8.6), one Moderate (fixed in 4.8.5)
- System.Text.RegularExpressions 4.3.0: one High, fixed in 4.3.1
- Swashbuckle.AspNetCore 6.5.0: none found

## To find your draft again

Click the down arrow beside **Build Your Own Use Case**, then **Draft Use Cases**.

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

### Test and publish

This address has no C# code, so only the "No C#/.NET code was found" message should appear:

```text
https://github.com/octocat/Hello-World
```

Then **Publish**: name `.NET Codebase Health Check`, pick a catalogue and category, leave **A2A** off.
