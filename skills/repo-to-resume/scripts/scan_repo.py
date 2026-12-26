#!/usr/bin/env python3
"""Collect resume-relevant evidence from a repository.

Zero dependencies, read-only, Python 3.8+. Everything printed was found on disk
or in git history; nothing is inferred about impact, scale or quality.

Usage:
    python3 scan_repo.py [PATH] [--format markdown|json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ImportError:
    tomllib = None

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "vendor",
    "venv", ".venv", "env", "site-packages", "__pycache__", ".tox", ".nox",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".eggs",
    "dist", "build", "out", "target", ".next", ".nuxt", ".svelte-kit",
    ".turbo", ".cache", ".gradle", ".terraform", "coverage", "htmlcov",
    ".idea", ".vscode",
}
LOCKFILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb",
    "poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock", "cargo.lock", "go.sum",
    "composer.lock", "gemfile.lock",
}
MAX_TEXT_BYTES = 2_000_000

# Extension -> language, split so docs and config do not inflate code totals.
CODE = {
    ".py": "Python", ".pyi": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".mts": "TypeScript", ".cts": "TypeScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
    ".kts": "Kotlin", ".scala": "Scala", ".c": "C", ".h": "C/C++ header",
    ".cc": "C++", ".cpp": "C++", ".cxx": "C++", ".hpp": "C++", ".cu": "CUDA",
    ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".swift": "Swift",
    ".m": "Objective-C/MATLAB", ".dart": "Dart", ".ex": "Elixir", ".exs": "Elixir",
    ".erl": "Erlang", ".hs": "Haskell", ".ml": "OCaml", ".clj": "Clojure",
    ".lua": "Lua", ".r": "R", ".jl": "Julia", ".zig": "Zig", ".sh": "Shell",
    ".bash": "Shell", ".ps1": "PowerShell", ".sql": "SQL", ".proto": "Protobuf",
    ".graphql": "GraphQL", ".gql": "GraphQL", ".tf": "Terraform", ".sol": "Solidity",
    ".vue": "Vue", ".svelte": "Svelte", ".html": "HTML", ".css": "CSS",
    ".scss": "SCSS", ".sass": "Sass", ".less": "Less",
}
OTHER = {
    ".md": "Markdown", ".mdx": "Markdown", ".rst": "reStructuredText", ".txt": "Text",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML", ".xml": "XML",
    ".ini": "INI", ".cfg": "INI", ".csv": "CSV", ".ipynb": "Jupyter Notebook",
}

# Dependency name -> display name. Exact matches only, so a hit is a declaration.
STACK = {
    "Web/API framework": {
        "fastapi": "FastAPI", "flask": "Flask", "django": "Django", "starlette": "Starlette",
        "aiohttp": "aiohttp", "express": "Express", "fastify": "Fastify", "koa": "Koa",
        "@nestjs/core": "NestJS", "hono": "Hono", "next": "Next.js", "nuxt": "Nuxt",
        "@remix-run/react": "Remix", "github.com/gin-gonic/gin": "Gin",
        "github.com/labstack/echo": "Echo", "github.com/gofiber/fiber": "Fiber",
        "github.com/go-chi/chi": "chi", "axum": "Axum", "actix-web": "Actix Web",
        "rocket": "Rocket", "spring-boot-starter-web": "Spring Boot",
        "spring-boot-starter-webflux": "Spring WebFlux",
    },
    "Frontend": {
        "react": "React", "vue": "Vue", "svelte": "Svelte", "@angular/core": "Angular",
        "solid-js": "SolidJS", "vite": "Vite", "tailwindcss": "Tailwind CSS",
        "redux": "Redux", "@reduxjs/toolkit": "Redux Toolkit", "zustand": "Zustand",
        "@tanstack/react-query": "TanStack Query", "three": "Three.js",
        "react-native": "React Native", "electron": "Electron", "streamlit": "Streamlit",
        "gradio": "Gradio",
    },
    "Data store/ORM": {
        "psycopg": "PostgreSQL (psycopg)", "psycopg2": "PostgreSQL (psycopg2)",
        "psycopg2-binary": "PostgreSQL (psycopg2)", "asyncpg": "PostgreSQL (asyncpg)",
        "pg": "PostgreSQL (pg)", "postgres": "PostgreSQL (postgres.js)",
        "postgresql": "PostgreSQL (JDBC)", "github.com/jackc/pgx": "PostgreSQL (pgx)",
        "github.com/lib/pq": "PostgreSQL (lib/pq)", "sqlx": "SQLx", "diesel": "Diesel",
        "sqlalchemy": "SQLAlchemy", "sqlmodel": "SQLModel", "alembic": "Alembic",
        "prisma": "Prisma", "@prisma/client": "Prisma", "drizzle-orm": "Drizzle",
        "typeorm": "TypeORM", "sequelize": "Sequelize", "gorm.io/gorm": "GORM",
        "mongoose": "MongoDB (Mongoose)", "mongodb": "MongoDB", "pymongo": "MongoDB (PyMongo)",
        "redis": "Redis", "ioredis": "Redis (ioredis)", "github.com/redis/go-redis": "Redis (go-redis)",
        "mysql2": "MySQL", "pymysql": "MySQL (PyMySQL)", "better-sqlite3": "SQLite",
        "rusqlite": "SQLite (rusqlite)", "spring-boot-starter-data-jpa": "Spring Data JPA",
        "@supabase/supabase-js": "Supabase", "firebase": "Firebase",
        "elasticsearch": "Elasticsearch",
    },
    "Messaging/async/RPC": {
        "celery": "Celery", "rq": "RQ", "bullmq": "BullMQ", "kafkajs": "Kafka (KafkaJS)",
        "kafka-python": "Kafka", "confluent-kafka": "Kafka (Confluent)",
        "github.com/segmentio/kafka-go": "Kafka (kafka-go)", "pika": "RabbitMQ (Pika)",
        "amqplib": "RabbitMQ (amqplib)", "grpcio": "gRPC", "@grpc/grpc-js": "gRPC",
        "google.golang.org/grpc": "gRPC", "tonic": "gRPC (Tonic)", "tokio": "Tokio",
        "ws": "WebSockets (ws)", "websockets": "WebSockets", "socket.io": "Socket.IO",
        "github.com/gorilla/websocket": "WebSockets (Gorilla)", "temporalio": "Temporal",
    },
    "AI/ML/data": {
        "torch": "PyTorch", "tensorflow": "TensorFlow", "jax": "JAX", "keras": "Keras",
        "transformers": "Hugging Face Transformers", "accelerate": "Accelerate", "peft": "PEFT",
        "vllm": "vLLM", "onnx": "ONNX", "onnxruntime": "ONNX Runtime", "openai": "OpenAI SDK",
        "anthropic": "Anthropic SDK", "@anthropic-ai/sdk": "Anthropic SDK",
        "langchain": "LangChain", "langgraph": "LangGraph", "llama-index": "LlamaIndex",
        "sentence-transformers": "Sentence Transformers", "faiss-cpu": "FAISS",
        "faiss-gpu": "FAISS", "chromadb": "Chroma", "qdrant-client": "Qdrant",
        "pinecone": "Pinecone", "pgvector": "pgvector", "scikit-learn": "scikit-learn",
        "xgboost": "XGBoost", "pandas": "pandas", "polars": "Polars", "numpy": "NumPy",
        "pyspark": "Spark", "apache-airflow": "Airflow", "dagster": "Dagster", "ray": "Ray",
        "mlflow": "MLflow", "wandb": "Weights & Biases",
    },
    "Observability": {
        "prometheus-client": "Prometheus", "prom-client": "Prometheus",
        "github.com/prometheus/client_golang": "Prometheus", "opentelemetry-sdk": "OpenTelemetry",
        "opentelemetry-api": "OpenTelemetry", "@opentelemetry/api": "OpenTelemetry",
        "go.opentelemetry.io/otel": "OpenTelemetry", "sentry-sdk": "Sentry",
        "@sentry/node": "Sentry", "structlog": "structlog", "tracing": "tracing (Rust)",
    },
    "Testing": {
        "pytest": "pytest", "hypothesis": "Hypothesis", "locust": "Locust", "jest": "Jest",
        "vitest": "Vitest", "mocha": "Mocha", "cypress": "Cypress", "playwright": "Playwright",
        "@playwright/test": "Playwright", "@testing-library/react": "React Testing Library",
        "supertest": "Supertest", "github.com/stretchr/testify": "Testify",
        "criterion": "Criterion", "proptest": "proptest", "junit": "JUnit",
        "junit-jupiter": "JUnit 5", "testcontainers": "Testcontainers", "mockito-core": "Mockito",
    },
}

TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "e2e", "integration_tests"}
TEST_NAME = re.compile(
    r"^(test_.+\.py|.+_test\.(py|go|rb|exs|cc|cpp)|.+_spec\.rb"
    r"|.+\.(test|spec|e2e|cy)\.[cm]?[jt]sx?|.+(Test|Tests|IT)\.(java|kt|cs|scala))$"
)
E2E_IMPORT = re.compile(
    r"""(?:from|import|require\()\s*["'](?:@playwright/test|cypress|puppeteer)["']"""
    r"|^\s*(?:from|import)\s+(?:playwright|selenium)\b", re.M)
TEST_CASE = {
    ".py": r"^\s*(?:async\s+)?def\s+test_\w*",
    ".go": r"^func\s+(?:Test|Benchmark|Fuzz)\w*\(",
    ".rs": r"^\s*#\[(?:\w+::)?test\b",
    ".java": r"^\s*@(?:Test|ParameterizedTest)\b",
    ".kt": r"^\s*@(?:Test|ParameterizedTest)\b",
}
for _ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"):
    TEST_CASE[_ext] = r"^\s*(?:it|test)(?:\.(?:only|each|concurrent))?\s*\("
TEST_CASE = {ext: re.compile(rx, re.M) for ext, rx in TEST_CASE.items()}


def read_text(path):
    """Return file text, or None if it is unreadable, too large or binary."""
    try:
        if path.stat().st_size > MAX_TEXT_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def walk_files(root):
    """List regular files under root, skipping dependency, build and cache folders."""
    found = []
    for current, dirs, files in os.walk(root):
        here = Path(current)
        dirs[:] = sorted(
            d for d in dirs
            if d not in IGNORED_DIRS
            and not d.endswith(".egg-info")
            and not (here / d / "pyvenv.cfg").exists()
            and not (here / d).is_symlink()
        )
        for name in sorted(files):
            path = here / name
            if path.is_file() and not path.is_symlink():
                found.append(path)
    return found


# --- Dependency manifests -------------------------------------------------

def requirement_name(spec):
    match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return re.sub(r"[._]+", "-", match.group(1)).lower() if match else None


def parse_toml(text):
    """Parse TOML; before Python 3.11 fall back to the subset manifests use."""
    if tomllib:
        return tomllib.loads(text)
    root = {}
    table = root
    pending_key, pending = None, ""

    def strip_comment(line):
        return re.sub(r"""("[^"]*"|'[^']*')|#.*""", lambda m: m.group(1) or "", line).strip()

    def unquoted(value):
        return re.sub(r"\"[^\"]*\"|'[^']*'", "", value)

    def convert(value):
        if value.startswith("["):
            value = re.sub(r"\{[^{}]*\}", "", value)  # e.g. {include-group = "dev"}
            return [a or b for a, b in re.findall(r"\"([^\"]*)\"|'([^']*)'", value)]
        return value.strip("\"'")

    for raw in text.splitlines():
        line = strip_comment(raw)
        if not line:
            continue
        if pending_key is not None:
            pending += " " + line
        elif line.startswith("["):
            table = root
            for part in re.findall(r"\"[^\"]+\"|'[^']+'|[^.\s]+", line.strip("[] ")):
                child = table.setdefault(part.strip("\"'"), {})
                table = child if isinstance(child, dict) else {}
            continue
        elif "=" in line:
            key, value = line.split("=", 1)
            pending_key, pending = key.strip().strip("\"'"), value.strip()
        else:
            continue
        bare = unquoted(pending)
        if bare.count("[") <= bare.count("]"):
            table[pending_key] = convert(pending)
            pending_key = None
    return root


def parse_package_json(text):
    data = json.loads(text)
    names = []
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        section = data.get(key)
        if isinstance(section, dict):
            names.extend(section)
    return names


def parse_pyproject(text):
    data = parse_toml(text)
    project = data.get("project", {})
    specs = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        specs.extend(group)
    for group in data.get("dependency-groups", {}).values():
        specs.extend(item for item in group if isinstance(item, str))
    poetry = data.get("tool", {}).get("poetry", {})
    specs.extend(poetry.get("dependencies", {}))
    specs.extend(poetry.get("dev-dependencies", {}))
    for group in poetry.get("group", {}).values():
        specs.extend(group.get("dependencies", {}))
    names = [requirement_name(spec) for spec in specs]
    return [name for name in names if name and name != "python"]


def parse_requirements(text):
    names = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-") and "://" not in line.split("@", 1)[0]:
            names.append(requirement_name(line))
    return [name for name in names if name]


def parse_go_mod(text):
    names = []
    in_block = False
    for line in text.splitlines():
        indirect = "// indirect" in line
        line = line.split("//", 1)[0].strip()
        if line.startswith("require ("):
            in_block = True
        elif in_block and line == ")":
            in_block = False
        elif (in_block or line.startswith("require ")) and not indirect:
            parts = line.replace("require ", "", 1).split()
            if parts:
                names.append(re.sub(r"/v\d+$", "", parts[0]))
    return names


def parse_cargo(text):
    names = []

    def collect(table):
        for key, value in table.items():
            if not isinstance(value, dict):
                continue
            if key in ("dependencies", "dev-dependencies", "build-dependencies"):
                names.extend(value)
            elif key in ("workspace", "target") or "dependencies" in value:
                collect(value)

    collect(parse_toml(text))
    return names


def parse_pom(text):
    names = []
    for node in ET.fromstring(text).iter():
        if node.tag.rsplit("}", 1)[-1] == "dependency":
            for child in node:
                if child.tag.rsplit("}", 1)[-1] == "artifactId" and child.text:
                    names.append(child.text.strip())
    return names


def parse_setup_py(text):
    """Read literal requirement lists only; setup.py is never executed."""
    names = []
    for body in re.findall(r"(?:install_requires|tests_require)\s*=\s*\[(.*?)\]\s*[,)\n]", text, re.S):
        names.extend(requirement_name(spec) for spec in re.findall(r"[\"']([^\"']+)[\"']", body))
    return [name for name in names if name]


def manifest_parser(name):
    exact = {
        "package.json": parse_package_json, "pyproject.toml": parse_pyproject,
        "go.mod": parse_go_mod, "Cargo.toml": parse_cargo, "pom.xml": parse_pom,
        "setup.py": parse_setup_py,
    }
    if re.match(r"^requirements.*\.txt$", name):
        return parse_requirements
    return exact.get(name)


def scan_dependencies(files, rel):
    manifests = []
    declared = set()
    for path in files:
        parser = manifest_parser(path.name)
        if not parser:
            continue
        entry = {"path": rel(path), "dependencies": []}
        try:
            entry["dependencies"] = sorted(set(parser(read_text(path) or "")))
            declared.update(entry["dependencies"])
        except Exception as exc:  # A malformed manifest must not end the scan.
            entry["error"] = "could not parse: {}".format(exc)
        manifests.append(entry)
    stack = {}
    for category, known in STACK.items():
        hits = sorted({label for dep, label in known.items() if dep in declared})
        if hits:
            stack[category] = hits
    return manifests, stack


# --- Infrastructure, tests, docs ------------------------------------------

def scan_infrastructure(files, rel):
    docker, compose, workflows, other = [], [], [], []
    for path in files:
        name, where = path.name, rel(path)
        if re.match(r"^(Dockerfile(\..+)?|.+\.Dockerfile|Containerfile)$", name):
            text = read_text(path) or ""
            stages = re.findall(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)", text, re.M | re.I)
            docker.append({
                "path": where, "base_images": stages, "stages": len(stages),
                "healthcheck": bool(re.search(r"^\s*HEALTHCHECK\s", text, re.M | re.I)),
            })
        elif re.match(r"^(docker-)?compose(\..+)?\.ya?ml$", name):
            images = re.findall(r"^\s+image:\s*[\"']?([^\s\"'#]+)", read_text(path) or "", re.M)
            compose.append({"path": where, "images": images})
        elif re.search(r"(^|/)\.github/workflows/[^/]+\.ya?ml$", where):
            text = read_text(path) or ""
            title = re.search(r"^name:\s*(.+)$", text, re.M)
            jobs = re.search(r"^jobs:\s*\n((?:[ \t]+.*\n|\s*\n|#.*\n)*)", text + "\n", re.M)
            body = jobs.group(1) if jobs else ""
            first = re.search(r"^([ \t]+)[\w-]+:", body, re.M)
            job_ids = re.findall(r"^" + first.group(1) + r"([\w-]+):", body, re.M) if first else []
            workflows.append({
                "path": where, "name": title.group(1).strip().strip("\"'") if title else name,
                "jobs": job_ids,
                "actions": sorted(set(re.findall(r"^\s*(?:-\s*)?uses:\s*[\"']?([^\s\"'@#]+)", text, re.M))),
            })
        elif name in (".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", ".travis.yml"):
            other.append({"path": where, "kind": "CI"})
        elif where.endswith(".circleci/config.yml"):
            other.append({"path": where, "kind": "CI"})
        elif name == "Chart.yaml":
            other.append({"path": where, "kind": "Helm chart"})
        elif name in ("vercel.json", "netlify.toml", "fly.toml", "render.yaml", "Procfile",
                      "serverless.yml", "wrangler.toml"):
            other.append({"path": where, "kind": "Deployment config"})
        elif path.suffix in (".yaml", ".yml"):
            text = read_text(path) or ""
            kind = re.search(r"^kind:\s*(\w+)", text, re.M)
            if kind and re.search(r"^apiVersion:", text, re.M):
                other.append({"path": where, "kind": "Kubernetes " + kind.group(1)})
    return {"docker": docker, "compose": compose, "github_workflows": workflows, "other": other}


def scan_tests(files, rel):
    kinds = {"unit_or_unspecified": [], "integration": [], "e2e": []}
    cases = 0
    for path in files:
        parts = Path(rel(path)).parts
        ext = path.suffix.lower()
        if ext not in CODE:
            continue
        in_test_dir = any(part.lower() in TEST_DIRS for part in parts[:-1])
        named_test = bool(TEST_NAME.match(path.name))
        text = read_text(path) or ""
        count = len(TEST_CASE[ext].findall(text)) if ext in TEST_CASE else 0
        inline_rust = ext == ".rs" and count > 0
        if not (named_test or inline_rust or (in_test_dir and count)):
            continue
        cases += count
        lowered = "/".join(parts).lower()
        if re.search(r"e2e|end.to.end|cypress|playwright", lowered) or E2E_IMPORT.search(text):
            kinds["e2e"].append(rel(path))
        elif "integration" in lowered or path.stem.endswith("IT"):
            kinds["integration"].append(rel(path))
        else:
            kinds["unit_or_unspecified"].append(rel(path))
    return {
        "present": any(kinds.values()),
        "file_counts": {kind: len(paths) for kind, paths in kinds.items()},
        "approx_test_cases": cases,
        "sample_files": [p for paths in kinds.values() for p in paths[:5]],
    }


def scan_readme(root):
    candidates = sorted(p for p in root.iterdir()
                        if p.is_file() and re.match(r"^readme(\.(md|mdx|rst|txt))?$", p.name, re.I))
    if not candidates:
        return {"present": False}
    text = read_text(candidates[0]) or ""
    prose = re.sub(r"```.*?(```|\Z)|<!--.*?-->", "", text, flags=re.S)
    headings = [h.strip() for h in re.findall(r"^#{1,3}\s+(.+?)\s*#*$", prose, re.M)]
    summary = ""
    for block in re.split(r"\n\s*\n", prose):
        lines = [ln for ln in block.splitlines() if not re.match(r"^\s*(#|=+\s*$|-+\s*$|\||>?\s*\[!)", ln)]
        block = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", "", " ".join(lines))
        block = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", block)
        block = re.sub(r"\s+", " ", block).strip()
        if len(block) >= 30:
            summary = block if len(block) <= 500 else block[:497] + "..."
            break
    return {"present": True, "path": candidates[0].name, "summary": summary,
            "headings": headings[:15], "words": len(text.split())}


# --- Size, layout, git ----------------------------------------------------

def scan_languages(files):
    code, other, unread = {}, {}, 0
    for path in files:
        if path.name.lower() in LOCKFILES or re.search(r"\.min\.(js|css)$", path.name):
            continue
        ext = path.suffix.lower()
        bucket = code if ext in CODE else other if ext in OTHER else None
        if bucket is None:
            continue
        text = read_text(path)
        if text is None:
            unread += 1
            continue
        row = bucket.setdefault(CODE.get(ext) or OTHER[ext],
                                {"files": 0, "lines": 0, "non_blank_lines": 0, "extensions": set()})
        lines = text.splitlines()
        row["files"] += 1
        row["lines"] += len(lines)
        row["non_blank_lines"] += sum(1 for line in lines if line.strip())
        row["extensions"].add(ext)

    def ordered(bucket):
        rows = [dict(language=lang, **dict(row, extensions=sorted(row["extensions"])))
                for lang, row in bucket.items()]
        return sorted(rows, key=lambda r: (-r["lines"], r["language"]))

    return {"code": ordered(code), "docs_and_config": ordered(other), "skipped_large_or_binary": unread}


def scan_layout(files, rel):
    top, second = Counter(), Counter()
    entrypoints = []
    names = {"main", "app", "server", "index", "cli", "manage", "__main__", "wsgi", "asgi", "lib"}
    for path in files:
        parts = Path(rel(path)).parts
        if len(parts) > 1:
            top[parts[0]] += 1
        if len(parts) > 2:
            second["/".join(parts[:2])] += 1
        if path.stem.lower() in names and path.suffix.lower() in CODE and len(parts) <= 4 \
                and path.suffix.lower() not in (".html", ".css", ".scss"):
            entrypoints.append("/".join(parts))
    return {"top_level_dirs": dict(top.most_common(20)), "second_level_dirs": dict(second.most_common(20)),
            "entrypoint_candidates": entrypoints[:15]}


BOT = re.compile(r"\[bot\]$|^(github-actions|dependabot|renovate|pre-commit-ci)\b", re.I)


def scan_git(root):
    """Summarise history. Any failure is reported in the result, never raised."""
    # Disable config-driven helpers: a scanned repo's own git config is untrusted.
    base = ["git", "-C", str(root), "-c", "log.showSignature=false", "-c", "core.fsmonitor=false"]

    def git(*args):
        done = subprocess.run(base + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if done.returncode:
            message = done.stderr.decode("utf-8", "replace").strip().splitlines()
            raise RuntimeError(message[0] if message else "git failed")
        return done.stdout.decode("utf-8", "replace").strip()

    def config(key):
        try:
            return git("config", key)
        except Exception:
            return ""

    try:
        # In a monorepo subfolder, count only the commits that touched it.
        prefix = git("rev-parse", "--show-prefix")
        scope = ["--", "."] if prefix else []
        raw = git("log", "--format=%aN%x1f%aE%x1f%ad%x1f%s", "--date=short", *scope)
        commits = [line.split("\x1f", 3) for line in raw.splitlines() if line.count("\x1f") >= 3]
        if not commits:
            return {"available": False, "reason": "no commits found"}
        dates = sorted(c[2] for c in commits)
        email, name = config("user.email").lower(), config("user.name")
        mine = sum(1 for c in commits if (email and c[1].lower() == email) or (name and c[0] == name))
        bots = sum(1 for c in commits if BOT.search(c[0]))
        # Drop any user:token@ part so credentials never reach the output.
        origin = re.sub(r"^(\w+://)[^/]*@", r"\1", config("remote.origin.url"))
        authors = Counter(c[0] for c in commits if not BOT.search(c[0]))
        return {
            "available": True,
            "scope": prefix.rstrip("/") or "entire repository",
            "shallow_clone": git("rev-parse", "--is-shallow-repository") == "true",
            "total_commits": len(commits),
            "origin": origin,
            "bot_commits": bots,
            "author_count": len(authors),
            "top_authors": [{"name": n, "commits": k} for n, k in authors.most_common(5)],
            "commits_by_configured_git_user": mine,
            "first_commit": dates[0], "last_commit": dates[-1], "active_days": len(set(dates)),
            "recent_subjects": [c[3] for c in commits[:10]],
        }
    except FileNotFoundError:
        return {"available": False, "reason": "git is not installed"}
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def scan(root):
    files = walk_files(root)

    def rel(path):
        return path.relative_to(root).as_posix()

    manifests, stack = scan_dependencies(files, rel)
    result = {
        "repository": root.name, "file_count": len(files), "languages": scan_languages(files),
        "stack": stack, "manifests": manifests, "infrastructure": scan_infrastructure(files, rel),
        "tests": scan_tests(files, rel), "layout": scan_layout(files, rel),
        "readme": scan_readme(root), "git": scan_git(root),
    }
    infra = result["infrastructure"]
    has_ci = infra["github_workflows"] or any(o["kind"] == "CI" for o in infra["other"])
    result["not_found"] = [label for label, found in (
        ("supported dependency manifest", manifests), ("Dockerfile", infra["docker"]),
        ("CI configuration", has_ci), ("automated tests", result["tests"]["present"]),
        ("README", result["readme"]["present"]), ("git history", result["git"]["available"]),
    ) if not found]
    return result


# --- Output ---------------------------------------------------------------

def to_markdown(r):
    out = ["# Repo evidence: " + r["repository"], ""]

    def join(items, limit=40):
        items = list(items)
        extra = " (+{} more; use --format json)".format(len(items) - limit) if len(items) > limit else ""
        return ", ".join(items[:limit]) + extra if items else "none"

    out += ["{:,} files scanned (dependency, build and cache folders ignored).".format(r["file_count"]), "",
            "## Languages", ""]
    for title, key in (("Code", "code"), ("Docs and config", "docs_and_config")):
        rows = r["languages"][key]
        if rows:
            out += ["| {} | Extensions | Files | Lines | Non-blank |".format(title), "|---|---|---:|---:|---:|"]
            out += ["| {} | {} | {:,} | {:,} | {:,} |".format(
                x["language"], " ".join(x["extensions"]), x["files"], x["lines"], x["non_blank_lines"])
                for x in rows]
            out.append("")
    if r["languages"]["skipped_large_or_binary"]:
        out += ["{} large or binary files not counted.".format(r["languages"]["skipped_large_or_binary"]), ""]

    out += ["## Stack and dependencies", ""]
    out += ["- **{}:** {}".format(cat, join(names)) for cat, names in r["stack"].items()]
    for m in r["manifests"]:
        out.append("- `{}`: {}".format(m["path"], m.get("error") or join(m["dependencies"])))
    if not r["manifests"]:
        out.append("No supported manifest found.")

    infra = r["infrastructure"]
    out += ["", "## Docker, CI and deployment", ""]
    for d in infra["docker"]:
        out.append("- `{}`: {} stage(s), base images {}{}".format(
            d["path"], d["stages"], join(d["base_images"]), ", HEALTHCHECK" if d["healthcheck"] else ""))
    for c in infra["compose"]:
        out.append("- `{}`: images {}".format(c["path"], join(c["images"])))
    for w in infra["github_workflows"]:
        out.append("- `{}` ({}): jobs {}; actions {}".format(
            w["path"], w["name"], join(w["jobs"]), join(w["actions"])))
    out += ["- `{}`: {}".format(o["path"], o["kind"]) for o in infra["other"][:20]]
    if not any(infra.values()):
        out.append("None found.")

    t = r["tests"]
    out += ["", "## Tests", ""]
    if t["present"]:
        counts = t["file_counts"]
        out += ["- Test files: {} unit/unspecified, {} integration, {} e2e".format(
                    counts["unit_or_unspecified"], counts["integration"], counts["e2e"]),
                "- Approximate test cases (pattern match, not executed): {}".format(t["approx_test_cases"]),
                "- Examples: " + join("`{}`".format(p) for p in t["sample_files"])]
    else:
        out.append("None found.")

    lay = r["layout"]
    out += ["", "## Layout", "",
            "- Top level: " + join("`{}/` ({})".format(d, n) for d, n in lay["top_level_dirs"].items()),
            "- Second level: " + join("`{}/` ({})".format(d, n) for d, n in lay["second_level_dirs"].items()),
            "- Entrypoint candidates: " + join("`{}`".format(p) for p in lay["entrypoint_candidates"]),
            "", "## README (author's claims, not verified)", ""]
    if r["readme"]["present"]:
        out += ["- Summary: " + (r["readme"]["summary"] or "no prose summary found"),
                "- Headings: " + join(r["readme"]["headings"])]
    else:
        out.append("None found.")

    g = r["git"]
    out += ["", "## Git activity", ""]
    if g["available"]:
        if g["shallow_clone"]:
            out.append("**Shallow clone: the figures below are incomplete. Run `git fetch --unshallow`.**\n")
        out += ["- Origin: " + (g["origin"] or "none"), "- Scope: " + g["scope"],
                "- {:,} commits ({:,} by bots), {} human author(s), {} to {}, {} active day(s)".format(
                    g["total_commits"], g["bot_commits"], g["author_count"], g["first_commit"], g["last_commit"], g["active_days"]),
                "- Top authors: " + join("{} ({})".format(a["name"], a["commits"]) for a in g["top_authors"]),
                "- By the locally configured git user: {}".format(g["commits_by_configured_git_user"]),
                "- Recent commits:"]
        out += ["  - " + s for s in g["recent_subjects"]]
    else:
        out.append("Unavailable: " + g["reason"])

    out += ["", "## Not found", "",
            join(r["not_found"]) + (". Do not claim these without other evidence." if r["not_found"] else ".")]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Collect resume-relevant evidence from a repository.")
    parser.add_argument("path", nargs="?", default=".", help="repository path (default: current directory)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        parser.error("not a directory: {}".format(args.path))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    result = scan(root)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.format == "json" else to_markdown(result))


if __name__ == "__main__":
    main()
