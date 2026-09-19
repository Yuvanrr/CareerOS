FROM node:18-alpine

WORKDIR /app

# Install pnpm and project deps
RUN npm install -g pnpm@8
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY . .
RUN pnpm build

EXPOSE 3000
CMD ["pnpm", "start"]
