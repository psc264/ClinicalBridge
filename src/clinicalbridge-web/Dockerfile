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

# Configure local development API addresses
ARG VITE_RESEARCH_API_URL=http://127.0.0.1:8002
ARG VITE_EHR_API_URL=http://127.0.0.1:5001

ENV VITE_RESEARCH_API_URL=$VITE_RESEARCH_API_URL
ENV VITE_EHR_API_URL=$VITE_EHR_API_URL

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

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]