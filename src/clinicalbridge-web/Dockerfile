# ========================================
# Stage 1: Build React Application
# ========================================

FROM node:24-alpine AS build

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json ./

RUN npm ci

# Copy application source
COPY . .

# Build production frontend
RUN npm run build


# ========================================
# Stage 2: Serve with Nginx
# ========================================

FROM nginx:stable-alpine

# Remove default Nginx website
RUN rm -rf /usr/share/nginx/html/*

# Copy compiled React application
COPY --from=build /app/dist /usr/share/nginx/html
# Configure same-origin API routing
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]