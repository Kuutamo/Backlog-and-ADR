# Frontendin konttikuva (D-02, ADR-011). Build-konteksti on frontend-kansio:
# docker build frontend
#
# Asetukset tulevat ympäristömuuttujista: API_URL (backendin osoite, pakollinen, esim.
# http://api:8000 tai https://api.example.com) ja PORT (oletus 8080).

# --- Build: staattiset tiedostot lukitiedoston mukaan -------------------------------------
FROM node:25-alpine AS build

WORKDIR /src
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build

# --- Ajo: nginx ilman root-oikeuksia -----------------------------------------------------
FROM nginxinc/nginx-unprivileged:1.31-alpine AS runtime

# Kuvan entrypoint täyttää mallin ympäristömuuttujilla käynnistyksessä. Suodatin rajaa
# korvauksen näihin muuttujiin, jotta nginxin omat $-muuttujat säilyvät.
ENV PORT=8080 \
    NGINX_ENVSUBST_FILTER="^(PORT|API_URL)$"

COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /src/dist /usr/share/nginx/html

EXPOSE 8080
