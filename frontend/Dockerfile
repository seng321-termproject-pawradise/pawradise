# Stage 1: build the React app
FROM node:22-alpine AS build

WORKDIR /app

# --ignore-scripts: no package lifecycle script runs during the install.
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

COPY . .
RUN npm run build

# Stage 2: serve the build with Nginx and forward /api/ to the backend.
# The unprivileged Nginx image runs as a non-root user and listens on port 8080;
# docker-compose.yml publishes it on port 80 of the host.
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080
