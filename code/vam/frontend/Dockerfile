# syntax=docker/dockerfile:1
# Each tool has its own stage, so a change in one tool does not build the others again.
FROM --platform=$BUILDPLATFORM node:16 as base
WORKDIR /build
COPY shared shared

FROM base as main
COPY main main
RUN --mount=type=cache,target=main/node_modules \
    cd main && npm install && npm run build

FROM base as image-tool
COPY image-tool image-tool
RUN --mount=type=cache,target=image-tool/node_modules \
    cd image-tool && npm install && npm run build

FROM base as pc-tool
COPY pc-tool pc-tool
RUN --mount=type=cache,target=pc-tool/node_modules \
    cd pc-tool && npm install && npm run build

FROM base as text-tool
COPY text-tool text-tool
RUN --mount=type=cache,target=text-tool/node_modules \
    cd text-tool && npm install && npm run build

FROM nginx:1.22
COPY --from=main /build/dist /usr/share/nginx/html
COPY --from=image-tool /build/dist /usr/share/nginx/html
COPY --from=pc-tool /build/dist /usr/share/nginx/html
COPY --from=text-tool /build/dist /usr/share/nginx/html
