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

    def error(message):
        return "STATUS: ERROR\nREASON: " + message

    def is_dotnet(path):
        name = path.lower().rsplit("/", 1)[-1]
        if name.endswith((".designer.cs", ".g.cs", ".g.i.cs", ".assemblyinfo.cs")):
            return False
        if name.endswith((".cs", ".csproj", ".sln", ".slnx", ".razor", ".cshtml")):
            return True
        if name in ("packages.config", "global.json", "directory.packages.props", "directory.build.props"):
            return True
        return name.startswith("appsettings") and name.endswith(".json")

    def split_url(url):
        match = re.match(r"(?i)^https://([^/?#]+)([^?#]*)", url)
        return (match.group(1).lower(), match.group(2)) if match else ("", "")

    def fetch(url):
        with requests.get(url, headers={"User-Agent": "dotnet-code-ingest"}, timeout=30, stream=True) as response:
            response.raise_for_status()
            final_host = split_url(response.url)[0]
            if final_host not in HOSTS and not final_host.endswith(".githubusercontent.com"):
                raise ValueError("The URL redirected outside GitHub.")
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > MAX_DOWNLOAD:
                    raise ValueError("The download is larger than 25 MB. Point to a smaller folder or repository.")
        return bytes(data)

    def read_zip(data, folder):
        files, other = {}, []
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
                if is_dotnet(path):
                    if info.file_size <= MAX_FILE and len(files) < MAX_FILES:
                        files[path] = archive.read(info).decode("utf-8-sig", "replace")
                    else:
                        other.append(path + " (skipped: too large or too many files)")
                else:
                    other.append(path)
        return files, other

    def load_url(url):
        host, path = split_url(url)
        if host not in HOSTS:
            raise ValueError("Only https GitHub URLs are supported.")
        parts = [p for p in path.split("/") if p]
        if host in ("codeload.github.com", "raw.githubusercontent.com") or path.lower().endswith(".zip"):
            data = fetch(url)
            if data[:2] == b"PK":
                return read_zip(data, "")
            name = parts[-1] if parts else "file"
        else:
            if len(parts) < 2:
                raise ValueError("The URL must include an owner and a repository name.")
            owner, repo = parts[0], parts[1]
            if repo.endswith(".git"):
                repo = repo[:-4]
            if len(parts) > 4 and parts[2] == "blob":
                data = fetch("https://raw.githubusercontent.com/%s/%s/%s" % (owner, repo, "/".join(parts[3:])))
                name = parts[-1]
            else:
                ref, folder = "HEAD", ""
                if len(parts) > 3 and parts[2] == "tree":
                    ref, folder = parts[3], "/".join(parts[4:])
                data = fetch("https://codeload.github.com/%s/%s/zip/%s" % (owner, repo, ref))
                return read_zip(data, folder)
        if is_dotnet(name):
            return {name: data.decode("utf-8-sig", "replace")}, []
        return {}, [name]

    def load_text(text):
        chunks = re.split(r"(?m)^=== FILE: (.+?) ===[ \t]*$", text)
        if len(chunks) > 1:
            files, other = {}, []
            for path, body in zip(chunks[1::2], chunks[2::2]):
                path = path.strip().replace("\\", "/")
                if is_dotnet(path):
                    files[path] = body.strip("\r\n")
                else:
                    other.append(path)
            return files, other
        if "<Project" in text and "Sdk=" in text:
            return {"pasted.csproj": text}, []
        looks_csharp = (re.search(r"\busing\s+[A-Z][\w.]*\s*;|\bnamespace\s+[A-Z][\w.]*", text)
                        or re.search(r"\b(public|internal|private)\s+(static\s+|sealed\s+|abstract\s+|partial\s+)*"
                                     r"(class|record|interface|struct|enum)\s+\w+", text)
                        and not re.search(r"\bimport\s+java|\bextends\b|\bSystem\.out\.", text))
        if looks_csharp:
            return {"pasted.cs": text}, []
        return {}, ["pasted text"]

    secrets_found = []

    def mask(path, text):
        patterns = (
            r"(?i)((?:password|pwd|accountkey|sharedaccesskey)\s*=\s*)([^;\"'\s]+)",
            r"(?i)((?:password|passwd|secret|apikey|api_key|accesskey|token|clientsecret)\w*\"?\s*[:=]\s*\")"
            r"([^\"\r\n]{4,})",
            r"()(-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----)",
        )
        for pattern in patterns:
            def replace(match):
                line = text_now.count("\n", 0, match.start()) + 1
                secrets_found.append("%s line %d" % (path, line))
                return match.group(1) + "[MASKED SECRET]"
            text_now = text
            text = re.sub(pattern, replace, text)
        return text

    source = (source or "").strip().strip("`<>")
    if not source:
        return error("No input. Provide a public GitHub URL or C# code.")
    try:
        if re.match(r"(?i)^https?://\S+$", source):
            files, other = load_url(source)
        else:
            files, other = load_text(source)
    except zipfile.BadZipFile:
        return error("The download is not a valid ZIP file.")
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 404:
            return error("Not found (404). Check the URL; private repositories are not supported.")
        return error("Could not read the input: %s" % exc)

    code_files = [p for p in files if p.lower().endswith((".cs", ".csproj", ".razor", ".cshtml", ".sln", ".slnx"))]
    if not code_files:
        seen = ", ".join(other[:15]) or "nothing"
        return "STATUS: NOT_DOTNET\nREASON: No C#/.NET files found.\nFILES_SEEN: " + seen

    foreign = [p for p in other if p.lower().endswith(OTHER_CODE)]
    files = {path: mask(path, text) for path, text in sorted(files.items())}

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

    def section(title, items, limit=150):
        lines = ["", title + ":"] + ["- " + item for item in items[:limit]]
        if len(items) > limit:
            lines.append("- ... and %d more" % (len(items) - limit))
        if not items:
            lines.append("- none found")
        return lines

    out = ["STATUS: " + ("PARTIAL" if foreign else "OK")]
    out += section("DOTNET_FILES (%d)" % len(files), list(files))
    out += section("NON_DOTNET_CODE_SKIPPED", foreign, 30)
    out += section("TARGET_FRAMEWORKS", frameworks)
    out += section("NUGET_PACKAGES", packages)
    out += section("PROJECT_REFERENCES", references)
    out += section("TYPES", types)
    out += section("HTTP_ENDPOINTS", endpoints)
    out += section("POSSIBLE_HARDCODED_SECRETS (values masked)", sorted(set(secrets_found)))

    def priority(path):
        name = path.lower().rsplit("/", 1)[-1]
        if name.endswith((".csproj", ".props")) or name in ("program.cs", "startup.cs"):
            return 0
        if re.search(r"controller|service|repository|context|handler|endpoint", name):
            return 1
        if re.search(r"test|migration", path.lower()):
            return 3
        return 2

    out += ["", "SOURCE:"]
    used, left_out = 0, []
    for path in sorted(files, key=lambda p: (priority(p), p)):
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
        out += section("SOURCE_NOT_INCLUDED (size limit)", left_out, 40)
    return "\n".join(out)
