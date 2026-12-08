# What was built, and how

## Goal

Learn to orchestrate agents on HCLTech AI Force: check a C#/.NET codebase for what it is, what it depends on, and where it is unsafe.

## The pieces

| Piece | Name in AI Force | What it does | File |
|---|---|---|---|
| Tool | `dotnet_code_ingest` | Reads a GitHub link or pasted code and returns a "code digest", with secrets masked | [kit/2-tool](kit/2-tool/dotnet_code_ingest.py) |
| RAG | `dotnet_summary_guide` | Guidance on project types, architecture and summary style | [kit/3-rag-documents](kit/3-rag-documents) |
| Agent 1 | `dotnet_summarizer` | Summarizes the codebase, using the tool and the RAG | [prompt](kit/4-agent/system-prompt.txt) |
| Agent 2 | `dotnet_dependency_analyzer` | Lists packages and project references, flags unused ones | [prompt](kit/5-dependency-agent/system-prompt.txt) |
| Tool | `dotnet_vulnerability_lookup` | Looks up package advisories in the public OSV database | [kit/6-vulnerability-agent](kit/6-vulnerability-agent/dotnet_vulnerability_lookup.py) |
| Agent 3 | `dotnet_vulnerability_assessor` | Reports vulnerable packages and weaknesses in the code | [prompt](kit/6-vulnerability-agent/system-prompt.txt) |
| Use case | .NET Codebase Health Check | Runs everything in order | [kit/7-use-case](kit/7-use-case/copy-paste.md) |

A small, deliberately insecure sample app, `OrderDesk`, is used for testing. [EXPECTED-FINDINGS.md](EXPECTED-FINDINGS.md) is its answer key.

## The order, and who gets whose output

1. **read_code** (tool) turns the GitHub link into `code_digest`.
2. **Summarize** gets the digest and returns `code_summary`.
3. **Analyze dependencies** gets the digest and the summary, and returns `dependency_report`.
4. **check_packages** (tool) gets the digest and returns `advisory_results`.
5. **Assess vulnerabilities** gets all of the above and returns the final report.

The code is read once, so every agent works from the same copy.

## How it was built

Tool, then RAG, then prompt, then agent, testing each one before connecting it. The three agents were then joined in a **Graphical Pattern** workflow.

## Problems met, and what fixed them

| Problem | Fix |
|---|---|
| Tool blocked for using `urllib` | Use `requests` |
| RAG embedding failed for `.md` files | Upload `.txt` files |
| Agent failed with `NameError` inside the tool | Write each tool as one function, with no helper functions |
| Agent hit "Max Consecutive Reply limit" | Raise it to 10 |
| Later workflow nodes did not receive the code | Add `read_code` to their **Execute After**, joined with AND |
| Agent's tool call failed with `422: Missing required input`, although the input was sent | Run the tool as its own Tool node (cause unknown) |
| Report table squeezed into unreadable columns | Ask for lists instead of tables in the prompt |

## Where it stands

**Working in AI Force:** the code tool, the RAG, agents 1 and 2, and the workflow running from start to finish.

**Pushed here, still to be done and tested in AI Force:**

1. Add the `check_packages` node.
2. Paste the updated vulnerability prompt (no tables).
3. Add the router for non-.NET input.
4. Publish the use case.

Steps 1 and 2 are at the top of [the use case page](kit/7-use-case/copy-paste.md); step 3 is at its end.

Not tested: uploading a ZIP file to the workflow.
