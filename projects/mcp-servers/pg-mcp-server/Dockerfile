# syntax=docker/dockerfile:1
FROM node:20-alpine

ENV NODE_ENV=production \
    MCP_TRANSPORT=stdio

WORKDIR /app

# Dependencies first so the layer survives source edits.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY server.js ./
COPY db ./db

# Non-root: the process only needs to read its own files and reach Postgres.
RUN addgroup -S mcp && adduser -S mcp -G mcp
USER mcp

ENTRYPOINT ["node", "server.js"]
