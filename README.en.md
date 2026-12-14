# PGV

Keep the selected platform images available locally for offline startup. PGV can recreate its temporary runtime directory. VOS provisions persistent directories. Reuse the original volume on upgrade. If PGV reports “PGV storage not ready”, restore the original mount and check PostgreSQL data, Redis AOF files and directory permissions before enabling the app again. Do not create empty directories or remove migration records. Upgrades briefly interrupt database connections. APIs, ports and authentication are unchanged.

Shared PostgreSQL 17, vector/search extensions, dedicated Redis and an embedded DBX viewer for VOS. The app remains `com.ictrek.pgv`; existing service endpoints, database roles, credentials and storage paths remain compatible.

The VOS app contains exactly two sibling pages: **Database Connector** and **Integration Guide**. VOS administrator authentication, automatic PG/Redis connections, live locale/theme synchronization, PGV branding and pale-blue production marking are included. The guide is static and cannot replace the connector session.

PostgreSQL remains `pgv:5432` (host 25432), Redis remains `pgv-redis:6379` without a host port, and the viewer remains `/app/com.ictrek.pgv/` (debug port 25433). The gateway validates VOS identities; DBX's native backend is restricted to container loopback. Credentials come from `VOS_POSTGRES_PASSWORD` and `VOS_REDIS_PASSWORD`.

See the [complete user manual](ictrek.app/src/README.en.md) for pre-created databases, application accounts, SQL and integration examples. See [VOS.md](VOS.md) for build, release, authorization and rollback details.

```sh
./build_image.sh --sheet AMD_with_cuda --images pgv-viewer
./build_image.sh --sheet ARM_without_cuda --images pgv-viewer
# After publishing images/Feishu and committing/pushing code, run locally:
./ictrek.app/scripts/update_version.sh patch
```

Sync local source to architecture-matched build machines before building; all generated artifacts go under `~/dev/build/pgv`. Build machines never run Git. The new `pgv-viewer` image/Feishu component is separate from the unchanged `pgv` database image. `.github/workflows/vos-release.yml` owns package and App Store publication.

DBX metadata is stored under `${VOS_APP_STORAGE_PATH}/viewer/dbx`. Existing Tabularis metadata is retained for rollback; custom connections, saved queries and tabs are not automatically converted. Database and Redis contents remain unchanged.

Upstream documentation is preserved in [README-dbx.md](README-dbx.md) and [README-dbx.zh-CN.md](README-dbx.zh-CN.md). The Apache-2.0 LICENSE and NOTICE remain included.

## Plugin extensions

The upstream Plugin Center, signed Marketplace, checksum verification, sandboxed workbenches, Go sidecars and TypeScript frontend extensions remain enabled. Install signed packages for the current architecture or add a private repository and trusted public key. Unsigned HTTP installs remain disabled. Plugin state persists with `viewer/dbx`. See [plugin development](plugins/sdk/cli/README.md) and [signing](plugins/SIGNING.md).

## AI SQL and V-Scheduler

The AI assistant exposes a managed V-Scheduler configuration and a dropdown of language models visible to the current VOS account. It refreshes on every open and polls every 15 seconds while open, reflecting model additions and removals. No duplicate API key is required. DBX retains native AI/SQL tool approvals; Scheduler owns inference routing, admission and limits. PGV has no installation dependency on V-Scheduler, avoiding a cycle when Scheduler uses PGV. Database access, the guide and manually configured Claude, OpenAI, Ollama or other providers work independently. Installing Scheduler later requires no PGV reinstall: reopen the model picker to discover it.

Select a database connection before sending a prompt. The native assistant uses tool calling, so the selected model must support tools; text-only small models may return an unsupported-tools error. Scheduler queue timeouts appear as upstream HTTP 429 responses. Wait for capacity or select another tool-capable model; PGV does not bypass admission limits.

PGV AI database tools run only proven read-only PostgreSQL statements and read-only Redis commands. PostgreSQL queries use an isolated read-only transaction that is rolled back. A completed reply with one PostgreSQL SQL block is appended to a dedicated read-only query tab. You can run one proven read-only statement at a time there.

## API and protocol reference

Integration Guide includes a separate bilingual **API & protocol reference**: database wire protocols, VOS gateway sessions, exact common response types, error/SSE/download handling, cancellation confirmation and a read-only example. See [English source](apps/desktop/src/vos/pgv-api.en.md) and [Chinese source](apps/desktop/src/vos/pgv-api.zh.md). These source-only documentation changes reach installed apps in the next PGV release.
