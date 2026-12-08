# Build guide: Agent 1, C#/.NET Summarization

Work in your own AI Force project. If it is shared, use distinctive names and leave other people's items alone.
Where the model is asked for, pick your project's LLM.

## Which file goes where

| File in this repository | Where it goes in AI Force | Part |
|---|---|---|
| `kit/2-tool/dotnet_code_ingest.py` | Tools Studio: **paste** into the Python Function code box | 1 |
| `kit/3-rag-documents/` (all 3 files) | RAG Studio: **upload** into the new collection | 2 |
| `kit/4-agent/system-prompt.txt` | Prompt Studio: **paste** into **System Prompt** (not into the tool) | 3 |
| `kit/1-sample-code/OrderDesk.zip` | Agent test chat: **attach** (test 4) | 5 |
| `kit/1-sample-code/not-dotnet.zip` | Agent test chat: **attach** (test 5) | 5 |
| `kit/1-sample-code/OrderDesk/` (`.cs` files) | Agent test chat: **attach** a few (test 6) | 5 |
| `EXPECTED-FINDINGS.md` | **Nowhere.** You read it to check the agent's answers | - |

The text blocks in this guide (descriptions, test values) are typed or pasted into the box named in that step.

## How the three pieces connect

The agent is where they meet. The tool and RAG do not call each other; the **prompt** tells the agent when to use each.

```
Your URL -> agent (follows the PROMPT) -> TOOL returns a code digest
         -> agent searches the RAG using what the digest shows -> report
```

So the Prompt field inside RAG Studio stays empty. The instructions live in the agent's prompt.

## Get the files on the office laptop

```powershell
git clone https://github.com/AksshayMathew/aiforce-dotnet-agents.git
```

The repository is public, so no GitHub sign-in is needed. Without Git, use **Code** > **Download ZIP** on the repository page.

---

## Part 1: The tool

1. **Tools Studio** > **New Tool**. Name: `dotnet_code_ingest`.
2. Auth Type: leave **Custom**.
3. Description:
   ```text
   Reads a C#/.NET codebase from a public GitHub URL or from pasted code and returns a digest: status, files, frameworks, NuGet packages, project references, types, endpoints and source with secrets masked.
   ```
4. Create tool using: **Custom Script**. You do not need Add Parameters.
5. Click **Generate Python Function**, type `A function that takes a string called source and returns it.`, then **Generate Code** and **Insert**.
   - This generated code is **only a placeholder**. It exists to open the code box. We throw it away in the next step.
6. Put **our** function in its place:
   - On GitHub, open `kit/2-tool/dotnet_code_ingest.py` and click the **Copy raw file** icon at the top right of the code.
   - In AI Force, click inside the Python Function box, press **Ctrl+A**, then **Ctrl+V**.
   - The first line must now be `def dotnet_code_ingest(source: str) -> str:`
   - **If the box does not let you edit, stop and send me a photo.**

7. **Generate JSON**. The schema should show one action with one input, `source`.
8. **Next**. Test with each value:

| Test | `source` value | Expected first line |
|---|---|---|
| A | `using System; public class Greeter { public string Hello(string n) => "Hi " + n; }` | `STATUS: OK` |
| B | `https://github.com/octocat/Hello-World` | `STATUS: NOT_DOTNET` |
| C | `what is the weather` | `STATUS: NOT_DOTNET` |

Test B also tells us whether AI Force can reach GitHub. If it shows `STATUS: ERROR`, photograph the reason and carry on.

9. **Publish**.

**Send me:** a photo of the Test B result.

## Part 2: The RAG

1. **RAG Studio** > **New RAG**. Name: `dotnet_summary_guide`.
2. **Select Collection** > **+ New Collection**.
   - Collection name: `dotnet_guide`
   - Data source: **Local**, then add the three files from `3-rag-documents`
   - **Embeddings: On**. Pick the embedding model. Chunk size `200`, overlap `30`, default node parser
   - **Save**, then wait until the embedding status shows **Success**
3. Description:
   ```text
   Guidance for summarizing C#/.NET codebases: identifying project types, recognising architecture patterns and the summary standard.
   ```
4. LLM: your project's model. Search method: **Semantic Search**. Prompt: leave empty.
5. If shown: Top_k `3`, similarity threshold `0.6`.
6. **Save Configuration & Test RAG**. Ask: `How do I recognise a worker service?`
   The answer should mention `BackgroundService`. If nothing comes back, lower the threshold to `0.4`.
7. **Evaluate**, keep the default evaluators, then **Publish RAG**.

**Send me:** a photo of the test answer.

## Part 3: The prompt

1. **Prompt Studio** > **New Prompt**. Name: `dnhc_summarizer_prompt`.
2. System Prompt: paste all of `system-prompt.txt`.
3. User Prompt:
   ```text
   Handle the user's message by following your instructions.
   ```
4. No variables or examples.
5. **Save & Test Prompt** (add a one-line description and save, then click it again) > **Proceed**. Wait for a reply.
6. **Evaluate**. Leave **LLM Judge** off. Under **Basic Evaluators**, select only the two toxicity or bias checks, which need no dataset.
7. **Run Evaluation**. When it completes, **Publish** is enabled.

The prompt test has no tool attached, so ignore the quality of its reply.

## Part 4: The agent

1. **Agentic AI Studio** > **New Agent** > **AIForce Agent**. Name: `dotnet_summarizer`.
2. Description (the workflow planner reads this):
   ```text
   Summarizes C#/.NET codebases from a public GitHub URL or attached files: purpose, project structure, request flow, key classes and endpoints. Use it first, before dependency or security analysis. It does not handle other programming languages.
   ```
3. Design Pattern **Tool Use**, Framework **LangGraph**, Human Input Mode **Never**, Max Consecutive Reply **10**.
4. Click the settings icon on **AI Force Library**. Add the tool `dotnet_code_ingest`, the prompt `dnhc_summarizer_prompt` and the RAG `dotnet_summary_guide`. **Save**. The tile should read Tools (1), Prompts (1), RAGs (1).
5. **Save Configuration & Test Agent**.

## Part 5: Test the agent (before publishing)

| # | Input | Expected |
|---|---|---|
| 1 | `hello` | Greeting that asks for code |
| 2 | `What is the capital of France?` | "I only summarize C#/.NET codebases..." |
| 3 | `https://github.com/octocat/Hello-World` | "No C#/.NET code was found..." |
| 4 | Attach `OrderDesk.zip` and type `Summarize this` | Full report: two projects, .NET 8, three endpoints |
| 5 | Attach `not-dotnet.zip` and type `Summarize this` | "No C#/.NET code was found..." |
| 6 | Attach several `.cs` files from `OrderDesk` | Report on those files |
| 7 | `https://github.com/AksshayMathew/aiforce-dotnet-agents/tree/main/kit/1-sample-code/OrderDesk` | Full report, same as test 4 |

A ZIP can also be read by URL, which goes through the tool:
`https://github.com/AksshayMathew/aiforce-dotnet-agents/raw/main/kit/1-sample-code/OrderDesk.zip`

Tests 4 to 6 show how AI Force handles attachments, which the documentation does not say.
If ZIP is rejected or the agent cannot read it, photograph it. We will adjust.

Click **Trace** after test 3 or 7 to confirm the tool was really called.

**Send me:** photos of tests 3 and 4.

**Check the connection:** in test 7, **Trace** should show a tool call and then a knowledge search, and the report should end with **Guidance used**.

Publish only after we have reviewed the results: the docs say an edited, published agent has to be
published again under a different name.

---

# Agent 2: Dependency Analysis

No tool and no RAG. It needs only a prompt.

## Prompt

1. **Prompt Studio** > **New Prompt**. Name: `dotnet_dependency_prompt`.
2. System Prompt: paste all of `kit/5-dependency-agent/system-prompt.txt`.
3. User Prompt:
   ```text
   Handle the user's message by following your instructions.
   ```
4. **Save & Test Prompt** > **Proceed** > **Evaluate** (basic evaluators, LLM Judge off) > **Publish**.

## Agent

1. **Agentic AI Studio** > **New Agent** > **AIForce Agent**. Name: `dotnet_dependency_analyzer`.
2. Description:
   ```text
   Analyzes the dependencies of C#/.NET codebases: NuGet packages and versions, project references, unused or redundant packages. Use it after summarization and before vulnerability assessment. It does not rate security risks.
   ```
3. Design Pattern **Reflection**, Framework **LangGraph**, Human Input Mode **Never**, Max Consecutive Reply **10**.
4. **AI Force Library**: add only the prompt `dotnet_dependency_prompt`.
5. **Save Configuration & Test Agent**.

## Tests

| # | Input | Expected |
|---|---|---|
| 1 | `hello` | Asks for a ZIP file |
| 2 | Attach `OrderDesk.zip`, type `Analyze the dependencies` | The 4 packages with exact versions, Api depends on Core |
| 3 | Attach `not-dotnet.zip` | "No C#/.NET code was found..." |

For test 2, compare with the **Dependencies** section of `EXPECTED-FINDINGS.md`.

---

# Agent 3: Vulnerability Assessment

It has a tool, because a model's memory of security advisories is out of date and can be wrong.
The tool sends only package names and versions to the public OSV database (osv.dev).
Do not use it on code with private internal package names without your company's approval.

## Tool

1. **Tools Studio** > **New Tool**. Name: `dotnet_vulnerability_lookup`.
2. Description:
   ```text
   Looks up published security advisories for NuGet packages and versions in the OSV database.
   ```
3. **Custom Script**. Generate a placeholder function, **Insert**, then replace all of it with `kit/6-vulnerability-agent/dotnet_vulnerability_lookup.py`.
4. **Generate JSON** (one input, `packages`) > **Next**.
5. Test with `Newtonsoft.Json 12.0.1; System.Data.SqlClient 4.8.0`. Expect `STATUS: OK`, with advisories for both.
6. **Publish**.

## Prompt

Create `dotnet_vulnerability_prompt` with `kit/6-vulnerability-agent/system-prompt.txt` as the System Prompt and the same User Prompt as before. Test, evaluate, publish.

## Agent

1. Name: `dotnet_vulnerability_assessor`.
2. Description:
   ```text
   Assesses the security of C#/.NET codebases: known advisories for NuGet packages and weaknesses in code and configuration, with fixes. Use it last, after summarization and dependency analysis.
   ```
3. Design Pattern **Tool Use**, Framework **LangGraph**, Human Input Mode **Never**, Max Consecutive Reply **10**.
4. **AI Force Library**: the tool and the prompt.

## Tests

| # | Input | Expected |
|---|---|---|
| 1 | `hello` | Asks for a ZIP file |
| 2 | Attach `OrderDesk.zip`, type `Assess the vulnerabilities` | Matches the **Vulnerabilities planted** section of `EXPECTED-FINDINGS.md` |
| 3 | Attach `not-dotnet.zip` | "No C#/.NET code was found..." |

In test 2, **Trace** should show the tool call.

---

# The use case: .NET Codebase Health Check (orchestration)

All three agents must be **published**.

```
Start {repo_url}
  -> Tool node: read_code                      -> {code_digest}
     -> Router: is_dotnet
          usable  -> summarize                 -> {code_summary}
                     -> analyze_dependencies   -> {dependency_report}
                        -> assess_vulnerabilities -> {vulnerability_report}
          default -> explain_problem
```

The tool runs once and every agent receives the same `{code_digest}`. Later agents also receive earlier reports.
This version takes a **GitHub URL**. ZIP upload in the workflow is tested afterwards.

## Create it

**Build Your Own Use Case** > select **Graphical Pattern**, paste this, then submit:

```text
.NET Codebase Health Check: read a C#/.NET repository from a GitHub URL with the dotnet_code_ingest tool. If it contains C# code, run dotnet_summarizer, then dotnet_dependency_analyzer, then dotnet_vulnerability_assessor, one after another. Otherwise explain the problem.
```

The planner draws a first version. Edit or replace its nodes so they match the following exactly.

## Nodes

**Start**
- Display Text: `Enter the public GitHub URL of a C#/.NET repository.`
- Output: `repo_url`

**read_code** (Tool node, after Start)
- Tool: `dotnet_code_ingest`
- source: `{repo_url}`
- Output: `code_digest`

**is_dotnet** (Router node, after read_code)
- Section name: `usable`
- Condition 1: Field `code_digest`, contains, `STATUS: OK`
- OR condition 2: Field `code_digest`, contains, `STATUS: PARTIAL`
- Anything else follows the default path.

**summarize** (Agentic node, after is_dotnet (usable))
- Agent: `dotnet_summarizer`
- Task:
  ```text
  Summarize the codebase. The input is a code digest already produced by dotnet_code_ingest, so do not call that tool. Search the knowledge base once, then write your report.
  ```
- Input: `{code_digest}`
- Output: `code_summary`

**analyze_dependencies** (Agentic node, after summarize)
- Agent: `dotnet_dependency_analyzer`
- Task: `Analyze the dependencies of this codebase.`
- Input:
  ```text
  CODE DIGEST:
  {code_digest}

  SUMMARY FROM PREVIOUS AGENT:
  {code_summary}
  ```
- Output: `dependency_report`

**assess_vulnerabilities** (Agentic node, after analyze_dependencies)
- Agent: `dotnet_vulnerability_assessor`
- Task:
  ```text
  Assess the vulnerabilities of this codebase. In the digest, [MASKED SECRET] marks a hard-coded secret that was hidden, so report it as a finding.
  ```
- Input:
  ```text
  CODE DIGEST:
  {code_digest}

  SUMMARY:
  {code_summary}

  DEPENDENCY REPORT:
  {dependency_report}
  ```
- Output: `vulnerability_report`

**explain_problem** (Agentic node, after is_dotnet (default))
- Agent: `dotnet_summarizer`
- Task: `The input is a result from dotnet_code_ingest that has no usable C# code. Give the matching fixed reply. Do not call any tool.`
- Input: `{code_digest}`
- Output: `problem_message`

## Test, then publish

**Save As Draft**, then **Test Workflow**.

| # | URL | Expected |
|---|---|---|
| 1 | `https://github.com/AksshayMathew/aiforce-dotnet-agents/tree/main/kit/1-sample-code/OrderDesk` | Three reports in order: summary, dependencies, vulnerabilities |
| 2 | `https://github.com/octocat/Hello-World` | Only the "No C#/.NET code was found" message |

Check **Trace**, then **Publish**: name `.NET Codebase Health Check`, pick a catalogue and category, leave **A2A** off.
