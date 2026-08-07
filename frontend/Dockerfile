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
COPY --from=build /src/dist /usr/share/nginx/html
# nginx's entrypoint envsubsts *.template into /etc/nginx/conf.d/ at start.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
EXPOSE 80
