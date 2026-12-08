# C#/.NET Code Analysis Agents on AI Force: Plan

**Learning goal:** learn to orchestrate agents: decide who runs first, what each one produces, and who receives it.

## 1. Use case

**Name:** .NET Codebase Health Check

**Story:** a developer gives a C#/.NET codebase (GitHub URL, ZIP or files) and gets back one report:
what the code does, what it depends on, and where it is at risk.

## 2. AI Force building blocks

| Block | Where you build it | What it is | Our use |
|---|---|---|---|
| Project | Projects | Container for everything, including models and data | One project for this exercise |
| Tool | Tool Studio | Code or an API an agent can call | Read and filter the codebase |
| RAG | RAG Studio | Search over your own documents | .NET analysis guidelines |
| Prompt | Prompt Studio | The agent's instructions | Rules, report format, refusal messages |
| Agent | Agentic AI Studio | Model + one prompt + tools + RAGs | Our three agents |
| Workflow | Build Your Own Use Case | Connects agents together | The orchestration |

Build order is bottom-up: Tool, RAG, Prompt, Agent, Workflow. Each is tested and published before the next one uses it.

## 3. Orchestration design

We use the **Graphical (DAG) pattern**, because we want to control the order ourselves.
The other option (Supervisor pattern) lets a team leader agent run the sequence.

```
Start  ->  Tool: ingest code  ->  Router
{user_input}   {code_digest}        |-- not usable --> friendly message, stop
                                    |-- usable -----> 1. Summarization    -> {code_summary}
                                                      2. Dependency       -> {dependency_report}
                                                      3. Vulnerability    -> {vulnerability_report} (+ final report)
```

| Order | Agent | Receives | Produces | Why this position |
|---|---|---|---|---|
| 1 | Summarization | `{code_digest}` | `{code_summary}` | Gives everyone the map: projects, layers, entry points |
| 2 | Dependency Analysis | `{code_digest}`, `{code_summary}` | `{dependency_report}` | Lists every package, version and project reference |
| 3 | Vulnerability Assessment | `{code_digest}`, `{code_summary}`, `{dependency_report}` | `{vulnerability_report}` | Needs the package list to check known issues, and the code to check risky patterns |

**Rule to remember:** later agents get the original `{code_digest}` as well as earlier outputs.
A summary drops detail, so a vulnerability agent that saw only the summary would miss problems.

## 4. Summarization agent design (built first)

### 4.1 Tool: `dotnet_code_ingest` (Custom Script, Python)

Does the exact, repeatable work an LLM is bad at:

- Takes a public GitHub URL (or ZIP URL, or file text).
- Keeps `.cs`, `.csproj`, `.sln`, `.slnx`, `.razor`, `.cshtml`, `packages.config`, `Directory.*.props`, `global.json`, `appsettings*.json`.
- Skips `bin/`, `obj/`, `.git/`, binaries and generated files.
- Masks passwords and keys before any text reaches the model.
- Returns a digest: status, file list, target frameworks, NuGet packages, project references, classes, then source up to a size limit (and says what it left out).
- Status is one of `OK`, `PARTIAL` (mixed languages), `NOT_DOTNET`, `ERROR`.

### 4.2 RAG: `dotnet_summarization_guide`

Documents we write: report template, how to recognise project types (Web API, MVC, Blazor, Worker, library),
common architecture patterns (layered, Clean Architecture, DI, EF Core, CQRS).

The codebase does **not** go into the RAG. RAG returns only the few chunks that look relevant,
but a summary needs to cover the whole codebase. The tool reads the code; the RAG supplies know-how.

Starting settings (we tune after testing): chunk size 500, overlap 75, Top_k 4, similarity threshold 0.6, Semantic Search.

### 4.3 Prompt and messages

| Situation | Agent replies |
|---|---|
| Greeting or no code | "Share a C#/.NET codebase as a public GitHub URL, ZIP or files, and I will summarize it." |
| Unrelated question | "I only summarize C#/.NET codebases." plus how to start |
| Files, but no C#/.NET | "No C#/.NET code found." plus the file types it saw |
| Mixed languages | Summarizes the C# part and lists what was skipped |
| Bad URL, private repo, empty or oversized ZIP | Says what failed and what to try |

### 4.4 Agent settings

Design pattern **Tool Use**, framework **LangGraph**, Human Input Mode **Never**, Max Consecutive Reply **5**.
The description matters: the Planner Agent reads it to decide when to pick the agent.

### 4.5 Test codebase

A small C# solution we create (API + library + a few NuGet packages), including some **deliberately**
outdated packages and unsafe code so agents 2 and 3 have something to find. Plus one non-.NET ZIP for the refusal case.

## 5. Agents 2 and 3 (later)

- **Dependency Analysis:** no tool needed at first; the digest already lists packages and references.
- **Vulnerability Assessment:** a tool is recommended. A model's memory of CVEs is out of date and can invent them.
  A small tool querying the free OSV.dev database gives real results (it sends package names and versions to that service).

## 6. Open questions the documentation does not answer

We settle these in Phase 0, before writing the real tool.

| Question | Why it matters | Fallback |
|---|---|---|
| Does your role allow creating tools, RAGs and agents? | End User accounts cannot build | Ask the Project Admin for a developer role |
| Is an LLM and an embedding model configured? | Agents need the first, RAG the second | Ask the Project Admin |
| Can an attached ZIP or `.cs` file reach a tool? | Decides how upload works | GitHub URL first; attach text files directly to the agent |
| Can the tool runtime reach github.com? | Needed for URL input | Attached or pasted files |
| Which file types do RAG collections accept? | Format of our guide | PDF or TXT in place of Markdown |

## 7. Phases

| Phase | What happens | Done when |
|---|---|---|
| 0. Check the platform | Sign in, check role and models, run a tiny probe tool | Open questions answered |
| 1. Sample code | Create the test solution and a public GitHub repo or ZIP | You have inputs to test with |
| 2. Tool | Build, test, publish `dotnet_code_ingest` | Correct digest for sample and non-.NET input |
| 3. RAG | Upload the guide, create, test, publish | Test questions return the right chunks |
| 4. Summarization agent | Prompt, agent, test all cases in 4.3, publish | All cases behave |
| 5. Dependency agent | Build, test, publish | Finds all packages in the sample |
| 6. Vulnerability agent | Tool + agent, test, publish | Finds the planted issues |
| 7. Orchestrate | Build the DAG, test end to end, publish to the catalogue | One input produces the full report |

**Tip:** the docs say an edited, already published agent is published again under a *different name*,
so test thoroughly before you publish.

## 8. Phase 0 walkthrough (your first steps)

1. Sign in to your AI Force instance (work email and password, or Microsoft Entra ID).
2. Click your profile at the bottom of the left menu. Note the **role** shown.
3. Check that the left menu has **Tool Studio**, **RAG Studio**, **Agentic AI Studio** and **Build Your Own Use Case**.
4. Open **Projects**. Select your project, or click **+** to create `dotnet-health-check`.
5. In the project menu open **Model Configurations**. Check the **LLM** tab and the **Embedding** tab each list a model.
6. Tell me the role, whether the menu items are there, and whether both tabs have a model.

The probe tool comes next, with the exact code and clicks.
