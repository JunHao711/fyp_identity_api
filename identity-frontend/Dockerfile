FROM node:20-alpine

WORKDIR /app

# Install dependencies first (caching layer)
COPY package.json package-lock.json ./
RUN npm install

# Copy local code to the container
COPY . .

EXPOSE 5173

# Run Vite development server, exposing it to the network
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]