# Shipnotes — the suparship demo app

A deliberately small full-stack app — **React frontend, FastAPI backend,
Postgres** — built to demonstrate the whole
[suparship](https://github.com/suparcloud/suparship) golden path on one app:

- a **composed app**: three components (`frontend`, `api`, `db`), each rendered
  by its own chart, one ArgoCD Application per component
- **preview environments**: every PR gets its own URL, re-pointed on every
  push, torn down on close — all three components at one image tag
- **staging → prod promotion** through Kargo, with a visible signal: the
  page footer shows the api build version per environment
- **platform-managed config/secrets**: the api reads `DATABASE_URL` from the
  env, delivered by suparship's ConfigMap/Secret contract — the app has no
  platform-specific code at all

That last point is the demo's real thesis: `api/` and `frontend/` are an
ordinary twelve-factor app. Nothing in this repo imports suparship, and
`docker compose up` runs it with no Kubernetes anywhere.

## Run it locally (no Kubernetes)

```bash
docker compose up --build
# → http://localhost:8090   (8090 on purpose — the suparship dev loop owns 5173/8080)
```

## Ship it with suparship

Prerequisites: a running suparship install (`task up` in the suparship repo
gives you a local one), and this repo on GitHub with the `build` workflow green
once (so `ghcr.io/<org>/suparship-demo-{frontend,api}` tags exist — make the
packages public, or configure a registry credential in suparship).

### 1. Create the app (composed: frontend + api + db)

In the suparship UI: **New App** → compose three components:

| Component | Template | Image | Notes |
|---|---|---|---|
| `frontend` | `web-service` | `ghcr.io/<org>/suparship-demo-frontend` | exposed (this is the routed component), port 80 |
| `api` | `web-service` | `ghcr.io/<org>/suparship-demo-api` | not exposed, port 8000, health path `/healthz` |
| `db` | an imported Postgres chart | — | mark **Stateful** — it gets its own prune-safe Application, and preview/promotion flows leave its data alone |

For `db`, import any standard Postgres chart once (Templates → Import Helm
chart) and set it **direct** delivery — a database isn't promoted, it just
runs. Give it a fixed database/user via its values.

Set two pieces of per-component config (Manage components → the values/env
editor):

- `frontend` env var `API_UPSTREAM` → `http://<api-service-name>:8000` — the
  api component's Service, visible via `kubectl get svc` in the app's
  namespace. The nginx in the frontend image proxies `/api` there, so the
  browser sees one origin and no CORS exists anywhere.
- app secret `DATABASE_URL` (App → Secrets → env scope) →
  `postgresql://demo:<password>@<db-service-name>:5432/demo`, matching the db
  component's values. suparship writes it to the secrets backend; ESO
  materialises it; the chart `envFrom`s it into the api pod. The api reads an
  env var and knows nothing else.

### 2. Wire CD

App → Settings → CD images: both images are template-bound already; confirm
the tag pattern watches semver (`v*` builds). Kargo's Warehouse now discovers
every release tag as Freight.

### 3. The demo loop

```text
git checkout -b add-emoji && edit && push, open PR
      → preview.yaml upserts preview pr-<n> at THIS push's tag
      → the PR comment links the preview URL; every push re-points it
merge the PR, tag a release:  git tag v0.2.0 && git push --tags
      → build.yaml pushes 0.2.0 for both images (same tag — always)
      → the Warehouse sees 0.2.0 → promote to staging in the UI
      → footer on staging flips to 0.2.0; prod still shows 0.1.x
promote staging → prod
      → footer flips on prod. That's the whole story.
```

The preview flow needs three repo settings (Settings → Secrets and variables →
Actions): `SUPARSHIP_TOKEN` (secret — a project API token), `SUPARSHIP_API`,
`SUPARSHIP_PROJECT`, `SUPARSHIP_APP` (vars).

## Local loop (suparship dev cluster + Gitea)

The same golden path runs fully locally against suparship's `task up` dev
cluster — no GitHub, no ghcr. From a suparship checkout:

```bash
task up               # dev cluster incl. Gitea + an Actions runner
task demo:shipnotes   # mirrors this repo into the local Gitea and wires
                      # the Actions secret/vars for .gitea/workflows/ci.yaml
```

`.gitea/workflows/ci.yaml` (inert on GitHub) then builds both images at the
same shared tags into the local registry (`localhost:5001/demo/shipnotes-*`),
upserts previews on PRs, and tears them down on close. Create the app per the
steps above — using image repos `demo/shipnotes-{frontend,api}` — and the
`main-<sha>` builds flow to staging, promoting to prod through Kargo. Details:
suparship's `docs/contributor-guide/hacking-on-suparship.md`.

## Repo layout

```
api/          FastAPI + psycopg. GET/POST /api/notes, /api/version, /healthz.
frontend/     React (Vite) → static nginx; /api proxied to $API_UPSTREAM.
.github/
  build.yaml    both images, ONE shared tag per event (see comment in file)
  preview.yaml  PR → preview upsert; close → teardown
.gitea/
  ci.yaml       the local-dev twin: build → local registry, previews via the
                in-cluster suparship (see "Local loop" above)
```

Two conventions in this repo exist *because* of how suparship works, and are
worth copying into real apps:

1. **One tag across all images per build.** Composed previews deploy every
   component at the same tag, and freight assembles per-tag. `build.yaml`
   computes the tag once and shares it across the matrix.
2. **The frontend proxies the api** instead of calling it cross-origin. One
   host per environment means preview URLs Just Work with zero per-env
   frontend configuration.
