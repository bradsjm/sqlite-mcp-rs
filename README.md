<div align="center">

# sqlite-mcp-rs

**Query SQLite, import data, and queue jobs from your MCP client.**

[![npm version](https://img.shields.io/npm/v/@bradsjm/sqlite-mcp-rs)](https://www.npmjs.com/package/@bradsjm/sqlite-mcp-rs)
[![GitHub release](https://img.shields.io/github/v/release/bradsjm/sqlite-mcp-rs)](https://github.com/bradsjm/sqlite-mcp-rs/releases/latest)
[![Integration checks](https://img.shields.io/github/actions/workflow/status/bradsjm/sqlite-mcp-rs/integration.yml)](https://github.com/bradsjm/sqlite-mcp-rs/actions/workflows/integration.yml)
[![License](https://img.shields.io/github/license/bradsjm/sqlite-mcp-rs)](LICENSE)

[Install](#install) · [Quick Start](#quick-start) · [Tools](#tools) · [Configuration](#configuration) · [Troubleshooting](#troubleshooting) · [Development](#development)

<img src="docs/query.svg" width="100%" alt="sql_query runs SELECT 6 * 7 AS answer and returns a row with answer: 42.">

</div>

## Install

With Node.js 16 or later and npm, run the server over standard input and output (stdio):

```bash
npx -y @bradsjm/sqlite-mcp-rs@latest
```

The server waits for Model Context Protocol (MCP) messages, not SQL commands.
If your client starts the server, skip the manual launch and use the configuration below.

<details>
<summary>Install globally with npm</summary>

```bash
npm install -g @bradsjm/sqlite-mcp-rs
sqlite-mcp-rs
```

Use `sqlite-mcp-rs --help` to list the command-line options.

</details>

<details>
<summary>Run with Docker</summary>

The published image uses glibc and supports local embeddings and reranking.
Omit `--env-file .env` if you do not have a settings file.

```bash
docker run --rm -i --env-file .env ghcr.io/bradsjm/sqlite-mcp-rs:latest
```

For HTTP, publish the port on the host's loopback interface:

```bash
docker run --rm --env-file .env -p 127.0.0.1:3000:3000 \
  ghcr.io/bradsjm/sqlite-mcp-rs:latest --transport http --host 0.0.0.0 --port 3000
```

Build locally:

```bash
docker build -t sqlite-mcp-rs .
docker run --rm -i --env-file .env sqlite-mcp-rs
```

</details>

<details>
<summary>Build from source with Rust 1.94 or later</summary>

From the repository root, install the binary:

```bash
cargo install --path .
```

Or run directly:

```bash
cargo run
```

</details>

## Quick Start

Add this entry to a client that uses `mcpServers`, then reconnect. No database file is required.

```json
{
  "mcpServers": {
    "sqlite": {
      "command": "npx",
      "args": ["-y", "@bradsjm/sqlite-mcp-rs@latest"]
    }
  }
}
```

Ask your agent to run these tools in order:

| Tool | Arguments | Expected Result |
| --- | --- | --- |
| `db_open` | `{"mode":"memory"}` | The `default` database is active. |
| `sql_query` | `{"sql":"SELECT 6 * 7 AS answer"}` | `data.rows` contains `{"answer":42}`. |

> [!TIP]
> To keep data after the server stops, set [`SQLITE_PERSIST_ROOT`](#configuration) and open a file with `mode: "persist"`.

## Tools

The server limits SQL length, result rows, response bytes, and database size.
See the [tool contract](docs/tool-contract.md) for typed requests, responses, and validation rules.

### Database Tools

| Tool | Purpose |
|------|---------|
| `db_open` | Open an in-memory or file-backed database and make it active |
| `db_list` | List open handles and database files under `SQLITE_PERSIST_ROOT` |
| `db_close` | Close a database handle and invalidate related cursors |

### SQL Tools

| Tool | Purpose |
|------|---------|
| `sql_query` | Execute one read-only statement with bounded results and optional cursor continuation |
| `sql_execute` | Execute one non-read statement and return write metadata |
| `sql_batch` | Execute multiple write statements with optional transaction and destructive guard |
| `db_import` | Import CSV/JSON rows into a table |

### Queue Tools

| Tool | Purpose |
|------|---------|
| `queue_push` | Insert a JSON job into a named queue |
| `queue_wait` | Wait for a new job or include existing jobs with `include_existing=true` |

### Vector Tools

These tools require the `vector` feature. See [Vector Search](#vector-search) for build options.

| Tool | Purpose |
|------|---------|
| `vector_status` | Check vector runtime readiness and optionally prewarm models |
| `vector_collection_create` | Create vector collection backing tables |
| `vector_collection_list` | List vector collections and metadata |
| `vector_upsert` | Insert or update documents and their embeddings |
| `vector_search` | Run semantic KNN search with optional reranking |

<details>
<summary>Response format and pagination</summary>

Successful calls return a summary, tool-specific data, and a UTC timestamp.
Some responses also include `hints` for the next tool call.

```json
{
  "summary": "Human-readable outcome",
  "data": {},
  "_meta": {
    "now_utc": "2026-03-02T00:00:00Z"
  }
}
```

If `sql_query` returns `data.next_cursor`, pass its value as `cursor` on the next call.
Omit `sql` and `params`. The server limits the number of cursors and expires them after a configured interval.

</details>

## Policy and Safety

- `sql_query` accepts exactly one read-only statement.
- `sql_execute` and `sql_batch` reject read statements.
- `ATTACH` and `LOAD_EXTENSION` are blocked.
- Destructive batch writes require `confirm_destructive=true`.
- Writes to internal table `_vector_collections` are blocked from generic SQL tools.
- `queue_wait` defaults to `include_existing=false` so callers wait for new rows unless they opt in.

## Configuration

By default, the server uses stdio and allows only in-memory databases.
For file storage, add an `env` object next to `args` in the client configuration:

```json
{
  "env": {
    "SQLITE_PERSIST_ROOT": "/absolute/path/to/sqlite-data"
  }
}
```

Replace the example path with your data directory.
Call `db_open` with `{"db_id":"notes","mode":"persist","path":"notes.db"}`.
The file must stay inside the configured directory.

### HTTP Transport

Use `--transport stdio` for the default transport. To start an HTTP server from source, run:

```bash
cargo run -- --transport http --host localhost --port 3000
```

Connect to `http://localhost:3000/mcp`. For other hosts or ports, use `http://<host>:<port>/mcp`.

> [!WARNING]
> HTTP sessions do not isolate database handles. All clients in one server process share the same
> handle registry and `SQLITE_PERSIST_ROOT`. They can use the same database file at the same time.

<details>
<summary>Server limits, logging, and queue defaults</summary>

```bash
SQLITE_PERSIST_ROOT=                       # optional; if unset, only ephemeral (memory) databases are allowed
SQLITE_LOG_LEVEL=info
SQLITE_MAX_SQL_LENGTH=20000
SQLITE_MAX_STATEMENTS=50
SQLITE_MAX_ROWS=100
SQLITE_MAX_BYTES=65536
SQLITE_MAX_DB_BYTES=100000000
SQLITE_MAX_PERSISTED_LIST_ENTRIES=500
SQLITE_CURSOR_TTL_SECONDS=600
SQLITE_CURSOR_CAPACITY=500
SQLITE_QUEUE_WAIT_TIMEOUT_MS_DEFAULT=30000
SQLITE_QUEUE_WAIT_TIMEOUT_MS_MAX=120000
SQLITE_QUEUE_POLL_INTERVAL_MS_DEFAULT=250
SQLITE_QUEUE_POLL_INTERVAL_MS_MIN=50
SQLITE_QUEUE_POLL_INTERVAL_MS_MAX=5000
```

</details>

### Vector Search

<details>
<summary>Build options, model settings, and platform requirements</summary>

Run with sqlite-vec collection support:

```bash
cargo run --features vector
```

Add local embeddings; configure reranking only when needed:

```bash
cargo run --features "vector local-embeddings"
```

Vector environment variables:

```bash
SQLITE_VECTOR_DIMENSION=384
SQLITE_MAX_VECTOR_TOP_K=200
SQLITE_MAX_RERANK_FETCH_K=500
```

Local embedding environment variables (`local-embeddings` feature only):
Reranking is opt-in: leave all `SQLITE_RERANKER_*` keys empty to disable it.

```bash
SQLITE_EMBEDDING_PROVIDER=fastembed
SQLITE_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
SQLITE_EMBEDDING_CACHE_DIR=                # optional
SQLITE_RERANKER_PROVIDER=                  # leave empty to keep reranking disabled
SQLITE_RERANKER_MODEL=                     # leave empty to keep reranking disabled
SQLITE_RERANKER_CACHE_DIR=                 # optional
```

The Linux GNU npm packages include local embeddings and reranking and require glibc 2.28 or later.
Linux musl release binaries and npm packages include only the `vector` feature.

</details>

## Troubleshooting

| Symptom | What to Check |
| --- | --- |
| `db_open` rejects persisted mode | Set `SQLITE_PERSIST_ROOT` and supply a path inside it. |
| SQL policy blocks a query | Remove `ATTACH` or `LOAD_EXTENSION`. Use `sql_query` only for reads. |
| A batch needs confirmation | Review `DROP`, `TRUNCATE`, or `DELETE` without `WHERE` before setting `confirm_destructive=true`. |
| Vector tools are missing | Check the [build features and platform requirements](#vector-search). |

## Development

Run unit tests:

```bash
cargo test
```

<details>
<summary>Run MCP Inspector checks and test vector models</summary>

Use Node.js and npx to run MCP Inspector over stdio:

```bash
bash scripts/test-sqlite-mcp-inspector.sh cargo run --
```

Run integration checks against MCP Inspector over HTTP transport:

```bash
bash scripts/test-sqlite-mcp-inspector-http.sh cargo run --
```

The stdio script defaults to `SQLITE_INSPECTOR_VECTOR_MODE=disabled`, which
asserts that vector tools are absent. Use `degraded` to test a `vector` build
without downloading models:

```bash
SQLITE_INSPECTOR_VECTOR_MODE=degraded \
  bash scripts/test-sqlite-mcp-inspector.sh cargo run --features vector --
```

Use `local` for the real FastEmbed embedding and reranking flow:

```bash
SQLITE_INSPECTOR_VECTOR_MODE=local \
  bash scripts/test-sqlite-mcp-inspector.sh cargo run --features local-embeddings --
```

Pull requests and pushes to `main` run the deterministic Rust and MCP matrix in
[integration.yml](.github/workflows/integration.yml). The network-dependent real-model flow runs
on demand through [model-integration.yml](.github/workflows/model-integration.yml).

</details>

## License

[MIT](LICENSE) · [Back to top](#sqlite-mcp-rs)
