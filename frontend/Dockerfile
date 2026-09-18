# Shipnotes frontend: Vite build → static nginx. Both demo images are always
# built at the SAME tag (see .github/workflows/build.yaml) — suparship's
# composed previews assume one tag across an app's components.
FROM node:22-alpine AS build
WORKDIR /src
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
ARG VERSION=dev
ENV VERSION=${VERSION} \
    API_UPSTREAM=http://localhost:8000
# Write the version as a real layer, not just ENV metadata. Kargo's NewestBuild
# orders images by the OCI `created` timestamp, and BuildKit takes that from
# the newest layer. When nothing under the frontend changed (a README-only
# PR), every layer below is a cache hit and the new tag inherits the OLD
# timestamp — Kargo then never sees it as newer and promotes the api without
# the frontend. This RUN depends on VERSION, so each tag gets a fresh layer and
# a truthful build time. It also serves /version.txt, handy for checking what
# is deployed.
RUN printf '%s\n' "$VERSION" > /usr/share/nginx/html/version.txt
COPY --from=build /src/dist /usr/share/nginx/html
# nginx's entrypoint envsubsts *.template into /etc/nginx/conf.d/ at start.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
EXPOSE 80
