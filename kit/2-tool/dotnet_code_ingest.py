def dotnet_code_ingest(source: str) -> str:
    """Read a C#/.NET codebase and return a structured text digest for analysis.

    Args:
        source: A public GitHub URL (repository, folder, file or .zip), or C# source
            code as text. Several files can be separated with lines like
            "=== FILE: path/Name.cs ===".

    Returns:
        A digest whose first line is "STATUS: OK", "STATUS: PARTIAL",
        "STATUS: NOT_DOTNET" or "STATUS: ERROR".
    """
    # Keep this as ONE function with no inner functions: the AI Force agent
    # runtime fails with NameError on helper functions.
    import io
    import re
    import zipfile

    import requests

    MAX_DOWNLOAD = 25 * 1024 * 1024
    MAX_FILE = 200 * 1024
    MAX_FILES = 400
    MAX_SOURCE_CHARS = 40000
    MAX_CHARS_PER_FILE = 6000
    HOSTS = ("github.com", "www.github.com", "codeload.github.com", "raw.githubusercontent.com")
    SKIP_DIRS = {"bin", "obj", ".git", ".vs", "node_modules", "packages", "testresults"}
    OTHER_CODE = (".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rb", ".php",
                  ".cpp", ".c", ".rs", ".kt", ".swift", ".vb", ".fs")
    URL_PARTS = r"(?i)^https://([^/?#]+)([^?#]*)"
    DOTNET_FILE = (r"(?i)(\.(cs|csproj|sln|slnx|razor|cshtml)"
                   r"|(^|/)(packages\.config|global\.json|directory\.packages\.props|directory\.build\.props)"
                   r"|(^|/)appsettings[^/]*\.json)$")
    GENERATED_FILE = r"(?i)\.(designer|g|g\.i|assemblyinfo)\.cs$"

    source = (source or "").strip().strip("`<>")
    if not source:
        return "STATUS: ERROR\nREASON: No input. Provide a public GitHub URL or C# code."

    files, other = {}, []
    try:
        if re.match(r"(?i)^https?://\S+$", source):
            # 1. Work out what to download.
            match = re.match(URL_PARTS, source)
            host, url_path = (match.group(1).lower(), match.group(2)) if match else ("", "")
            if host not in HOSTS:
                return "STATUS: ERROR\nREASON: Only https GitHub URLs are supported."
            parts = [p for p in url_path.split("/") if p]
            target, folder, name = source, "", parts[-1] if parts else "file"
            if not (host in ("codeload.github.com", "raw.githubusercontent.com")
                    or url_path.lower().endswith(".zip")):
                if len(parts) < 2:
                    return "STATUS: ERROR\nREASON: The URL must include an owner and a repository name."
                owner, repo = parts[0], parts[1]
                if repo.endswith(".git"):
                    repo = repo[:-4]
                if len(parts) > 4 and parts[2] == "blob":
                    target = "https://raw.githubusercontent.com/%s/%s/%s" % (owner, repo, "/".join(parts[3:]))
                else:
                    ref = "HEAD"
                    if len(parts) > 3 and parts[2] == "tree":
                        ref, folder = parts[3], "/".join(parts[4:])
                    target = "https://codeload.github.com/%s/%s/zip/%s" % (owner, repo, ref)

            # 2. Download it.
            with requests.get(target, headers={"User-Agent": "dotnet-code-ingest"},
                              timeout=30, stream=True) as response:
                response.raise_for_status()
                final = re.match(URL_PARTS, response.url)
                final_host = final.group(1).lower() if final else ""
                if final_host not in HOSTS and not final_host.endswith(".githubusercontent.com"):
                    return "STATUS: ERROR\nREASON: The URL redirected outside GitHub."
                data = bytearray()
                for chunk in response.iter_content(65536):
                    data.extend(chunk)
                    if len(data) > MAX_DOWNLOAD:
                        return ("STATUS: ERROR\nREASON: The download is larger than 25 MB. "
                                "Point to a smaller folder or repository.")
            data = bytes(data)

            # 3. Unpack it.
            if data[:2] == b"PK":
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    entries = [i for i in archive.infolist() if not i.is_dir()]
                    roots = {i.filename.split("/", 1)[0] for i in entries if "/" in i.filename}
                    strip = len(roots) == 1 and all("/" in i.filename for i in entries)
                    for info in entries:
                        path = info.filename.split("/", 1)[1] if strip else info.filename
                        if folder and not (path == folder or path.startswith(folder + "/")):
                            continue
                        if any(part.lower() in SKIP_DIRS for part in path.split("/")[:-1]):
                            continue
                        if not re.search(DOTNET_FILE, path) or re.search(GENERATED_FILE, path):
                            other.append(path)
                        elif info.file_size <= MAX_FILE and len(files) < MAX_FILES:
                            files[path] = archive.read(info).decode("utf-8-sig", "replace")
                        else:
                            other.append(path + " (skipped: too large or too many files)")
            elif target.lower().split("?")[0].endswith(".zip") or "/zip/" in target:
                return "STATUS: ERROR\nREASON: The download is not a valid ZIP file."
            elif re.search(DOTNET_FILE, name) and not re.search(GENERATED_FILE, name):
                files[name] = data.decode("utf-8-sig", "replace")
            else:
                other.append(name)
        else:
            # Text input: several marked files, a project file, or a piece of C#.
            chunks = re.split(r"(?m)^=== FILE: (.+?) ===[ \t]*$", source)
            if len(chunks) > 1:
                for path, body in zip(chunks[1::2], chunks[2::2]):
                    path = path.strip().replace("\\", "/")
                    if re.search(DOTNET_FILE, path) and not re.search(GENERATED_FILE, path):
                        files[path] = body.strip("\r\n")
                    else:
                        other.append(path)
            elif "<Project" in source and "Sdk=" in source:
                files["pasted.csproj"] = source
            elif (re.search(r"\busing\s+[A-Z][\w.]*\s*;|\bnamespace\s+[A-Z][\w.]*", source)
                  or re.search(r"\b(public|internal|private)\s+(static\s+|sealed\s+|abstract\s+|partial\s+)*"
                               r"(class|record|interface|struct|enum)\s+\w+", source)
                  and not re.search(r"\bimport\s+java|\bextends\b|\bSystem\.out\.", source)):
                files["pasted.cs"] = source
            else:
                other.append("pasted text")
    except zipfile.BadZipFile:
        return "STATUS: ERROR\nREASON: The download is not a valid ZIP file."
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) == 404:
            return "STATUS: ERROR\nREASON: Not found (404). Check the URL; private repositories are not supported."
        return "STATUS: ERROR\nREASON: Could not read the input: %s" % exc

    code_files = [p for p in files if p.lower().endswith((".cs", ".csproj", ".razor", ".cshtml", ".sln", ".slnx"))]
    if not code_files:
        seen = ", ".join(other[:15]) or "nothing"
        return "STATUS: NOT_DOTNET\nREASON: No C#/.NET files found.\nFILES_SEEN: " + seen

    foreign = [p for p in other if p.lower().endswith(OTHER_CODE)]

    # Mask secrets before any code leaves the tool.
    secrets_found = []
    secret_patterns = (
        r"(?i)((?:password|pwd|accountkey|sharedaccesskey)\s*=\s*)([^;\"'\s]+)",
        r"(?i)((?:password|passwd|secret|apikey|api_key|accesskey|token|clientsecret)\w*\"?\s*[:=]\s*\")"
        r"([^\"\r\n]{4,})",
        r"()(-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----)",
    )
    files = {path: files[path] for path in sorted(files)}
    for path in files:
        for pattern in secret_patterns:
            for found in re.finditer(pattern, files[path]):
                line = files[path].count("\n", 0, found.start()) + 1
                secrets_found.append("%s line %d" % (path, line))
            files[path] = re.sub(pattern, r"\1[MASKED SECRET]", files[path])

    frameworks, packages, references, types, endpoints = [], [], [], [], []
    for path, text in files.items():
        low = path.lower()
        if low.endswith((".csproj", ".props")):
            sdk = re.search(r"<Project\s+Sdk=\"([^\"]+)\"", text)
            for tfm in re.findall(r"<TargetFrameworks?>([^<]+)<", text):
                frameworks.append("%s: %s (SDK %s)" % (path, tfm.strip(), sdk.group(1) if sdk else "not stated"))
            for tag in re.findall(r"<(?:PackageReference|PackageVersion)\b[^>]*>(?:\s*<Version>[^<]*</Version>)?", text):
                name = re.search(r"(?:Include|Update)=\"([^\"]+)\"", tag)
                version = re.search(r"Version=\"([^\"]+)\"|<Version>([^<]+)<", tag)
                if name:
                    number = (version.group(1) or version.group(2)) if version else "managed centrally"
                    packages.append("%s %s (%s)" % (name.group(1), number, path))
            for ref in re.findall(r"<ProjectReference\s+Include=\"([^\"]+)\"", text):
                references.append("%s -> %s" % (path, ref.replace("\\", "/")))
        elif low.endswith("packages.config"):
            for name, version in re.findall(r"<package\s+id=\"([^\"]+)\"\s+version=\"([^\"]+)\"", text):
                packages.append("%s %s (%s)" % (name, version, path))
        elif low.endswith((".cs", ".razor", ".cshtml")):
            for kind, name in re.findall(
                    r"(?m)^[ \t]*(?:(?:public|internal|private|protected|static|sealed|abstract|partial|readonly)\s+)*"
                    r"(class|interface|record|struct|enum)\s+(\w+)", text):
                types.append("%s %s (%s)" % (kind, name, path))
            for verb, route in re.findall(r"\[Http(Get|Post|Put|Patch|Delete)(?:\(\"([^\"]*)\"[^\]]*\))?\]", text):
                endpoints.append("%s %s (%s)" % (verb.upper(), route or "(controller route)", path))
            for verb, route in re.findall(r"\.Map(Get|Post|Put|Patch|Delete)\(\s*\"([^\"]*)\"", text):
                endpoints.append("%s %s (%s)" % (verb.upper(), route, path))

    out = ["STATUS: " + ("PARTIAL" if foreign else "OK")]
    for title, items, limit in (
            ("DOTNET_FILES (%d)" % len(files), list(files), 150),
            ("NON_DOTNET_CODE_SKIPPED", foreign, 30),
            ("TARGET_FRAMEWORKS", frameworks, 150),
            ("NUGET_PACKAGES", packages, 150),
            ("PROJECT_REFERENCES", references, 150),
            ("TYPES", types, 150),
            ("HTTP_ENDPOINTS", endpoints, 150),
            ("POSSIBLE_HARDCODED_SECRETS (values masked)", sorted(set(secrets_found)), 150)):
        out += ["", title + ":"] + ["- " + item for item in items[:limit]]
        if len(items) > limit:
            out.append("- ... and %d more" % (len(items) - limit))
        if not items:
            out.append("- none found")

    # Most informative files first, in case the size limit is reached.
    ranked = []
    for path in files:
        name = path.lower().rsplit("/", 1)[-1]
        if name.endswith((".csproj", ".props")) or name in ("program.cs", "startup.cs"):
            rank = 0
        elif re.search(r"controller|service|repository|context|handler|endpoint", name):
            rank = 1
        elif re.search(r"test|migration", path.lower()):
            rank = 3
        else:
            rank = 2
        ranked.append((rank, path))

    out += ["", "SOURCE:"]
    used, left_out = 0, []
    for rank, path in sorted(ranked):
        if path.lower().endswith((".sln", ".slnx")):
            continue
        body = files[path]
        if len(body) > MAX_CHARS_PER_FILE:
            body = body[:MAX_CHARS_PER_FILE] + "\n... [file truncated]"
        if used + len(body) > MAX_SOURCE_CHARS:
            left_out.append(path)
            continue
        used += len(body)
        out.append("=== FILE: %s ===\n%s" % (path, body))
    if left_out:
        out += ["", "SOURCE_NOT_INCLUDED (size limit):"] + ["- " + p for p in left_out[:40]]
        if len(left_out) > 40:
            out.append("- ... and %d more" % (len(left_out) - 40))
    return "\n".join(out)
