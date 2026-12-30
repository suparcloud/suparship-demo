# Shipnotes — the suparship demo app

A deliberately small full-stack app — **React frontend, FastAPI backend,
Postgres** — built to demonstrate the whole
[suparship](https://github.com/suparcloud/suparship) golden path on one app:

- a **composed app**: four components (`frontend`, `api`, `worker`, `db`), each rendered
  by its own chart, one ArgoCD Application per component
- **preview environments**: every PR gets its own URL, re-pointed on every
  push, torn down on close — frontend and API at one image tag
- **staging → prod promotion** through Kargo, with a visible signal: the
  page footer shows the api build version per environment
- **platform-managed config/secrets**: the api reads `DATABASE_URL` from the
  env, delivered by suparship's ConfigMap/Secret contract — the app has no
  platform-specific code at all

That last point is the demo's real thesis: `api/` and `frontend/` are an
ordinary twelve-factor app. Nothing in this repo imports suparship, and
`docker compose up` runs it with no Kubernetes anywhere.

## Run it locally (no Kubernetes)

Start Docker with Compose v2, then run these commands from this repository.

```bash
docker compose up --build --wait
curl -fsS http://localhost:8090/api/version
curl -fsS http://localhost:8090/api/notes
```

Open [Shipnotes](http://localhost:8090), add a note and reload. The background worker counts words in the database. The count should appear within a few seconds. The note
should remain and the footer should show `dev`. Port 8090 leaves 5173 and
8080 free for suparship. If startup fails, run `docker compose logs api db
frontend`. Use `docker compose stop` to pause and `docker compose start`
to resume with the same data. Treat this database as disposable.

## Run the local platform demo

Use the [guided tour](https://github.com/suparcloud/suparship/blob/develop/docs/try-suparship.md)
for prerequisites. In the **suparship** checkout on `develop`, run the following.

```bash
task dev:dns
task up
```

Leave Tilt running. Once the platform and runner are ready, use a second
terminal in that same checkout.

```bash
task demo:shipnotes
hack/dev/check-shipnotes.sh
```

The task mirrors this repository’s `develop` branch to `main` in Gitea, configures CI, waits for both
images and creates the Shipnotes project with frontend, API, worker and database
services. It seeds the demo credentials and checks staging. No manual app
creation is needed. Open [staging](http://shipnotes-frontend.staging.localhost)
and compare `/version.txt` with `/api/version`. The two builds should match.

Open a pull request in [local Gitea](http://localhost:3000/gitops/suparship-demo).
CI publishes `pr-<number>-<7sha>` for the frontend and API. Each preview has a
separate database. Closing the pull request removes the preview. Merging
builds `main-<7sha>` for staging. Promote the eligible release to production
in suparship and verify it with the following command.

```bash
hack/dev/check-shipnotes.sh http://shipnotes-frontend.prod.localhost
```

## Use GitHub Actions on your own installation

Configure the four services using the
[working example](https://github.com/suparcloud/suparship/blob/develop/hack/dev/demo-shipnotes.sh).
Adapt the registry, domains and secrets to your installation. Use the `web`
chart for frontend and API and the stateful `postgres` chart for the database.
Run the `worker` chart with the API image, command `["python", "-m", "app.worker"]`
and the same database connection secret. It has no public endpoint. The
worker claims unprocessed notes in batches and skips rows locked by a peer.
The frontend listens on 80 and proxies to `API_UPSTREAM=http://shipnotes-api:8000`.
The API needs a secret `DATABASE_URL` matching the database credentials and
Service name. The example opts the database into previews explicitly.

The build workflow publishes `ghcr.io/<owner>/<repo>-frontend` and
`ghcr.io/<owner>/<repo>-api`. Configure read access to both packages.
A Git tag such as `v0.2.0` produces image tag `0.2.0`. Use a semver filter
for releases instead of the local demo's `^main-` filter.

For same-repository pull requests, set the Actions secret `SUPARSHIP_TOKEN`
to a developer [project token](https://github.com/suparcloud/suparship/blob/develop/docs/api-tokens.md).
Set the repository variables `SUPARSHIP_API` (reachable URL ending in `/api/v1`),
`SUPARSHIP_PROJECT` and `SUPARSHIP_APP` to the API base and source identifiers
(for example `demo` and `shipnotes`). Fork builds skip deployment.

## Repo layout

```
api/app/worker.py  Background word counts, using the API image.
api/          FastAPI + psycopg. GET/POST /api/notes, /api/version, /healthz.
frontend/     React (Vite) → static nginx; /api proxied to $API_UPSTREAM.
.github/workflows/
  build.yaml    both images, ONE shared tag per event (see comment in file)
  preview.yaml  PR → preview upsert; close → teardown
.gitea/workflows/
  ci.yaml       the local-dev twin: build → local registry, previews via the
                in-cluster suparship (see the local platform demo above)
```

Two conventions in this repo exist *because* of how suparship works, and are
worth copying into real apps:

1. **One tag across all images per build.** Composed previews deploy both
   application images at the same tag, and freight assembles per-tag. `build.yaml`
   computes the tag once and shares it across the matrix.
2. **The frontend proxies the api** instead of calling it cross-origin. One
   host per environment means preview URLs Just Work with zero per-env
   frontend configuration.
