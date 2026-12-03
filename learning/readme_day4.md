# Layer Lab: Docker Layers, Build Cache and .dockerignore

A small Express app used to show how Docker layers and the build cache work. It also shows how ordering Dockerfile instructions and using `.dockerignore` makes builds faster and smaller.

> Part of my Docker & Kubernetes learning plan: Week 1, Docker basics (3 Dec 2026).

---

## Why this matters

The build cache is why one team's builds take 20 seconds and another's take 4 minutes. In CI it means faster pipelines and smaller images. In interviews it's the usual follow-up after "have you written a Dockerfile?"

## Concept

- An **image** is a stack of read-only **layers**. Each `RUN`, `COPY` and `ADD` instruction adds one.
  - Think of transparencies on an overhead projector, stacked in order.
- On a rebuild, Docker **reuses (caches)** a layer as long as the instruction and its inputs haven't changed.
- Once one layer changes, **every layer after it is rebuilt**.
  - **Rule:** put what changes rarely (dependencies) first and what changes often (your code) last.
- The **build context** is everything Docker sends to the builder. By default that is the whole folder.
  - `.dockerignore` keeps junk like `node_modules`, `.git` and `.env` out of it.

---

## Project structure

```
layer-lab/
├── .dockerignore
├── Dockerfile          # good version (cache-friendly)
├── Dockerfile.bad      # bad version (for comparison)
├── package.json
├── package-lock.json
└── server.js
```

---

## Hands-on

### 1. Create the app

```bash
mkdir layer-lab && cd layer-lab
npm init -y && npm install express
```

`server.js`:

```js
const app = require('express')();
app.get('/', (_, res) => res.send('v1'));
app.listen(3000, () => console.log('up on 3000'));
```

### 2. The bad Dockerfile

`Dockerfile.bad`:

```dockerfile
FROM node:22-alpine
WORKDIR /app
COPY . .
RUN npm ci --omit=dev
CMD ["node", "server.js"]
```

```bash
docker build -f Dockerfile.bad -t layer-lab:bad .
```

Now change `v1` to `v2` in `server.js` and build again.

- **`npm ci` runs again.** `COPY . .` copied a changed file, so that layer changed and every step after it had to rebuild.
- **The "transferring context" line is large.** Your local `node_modules` was sent to the builder.

### 3. The good Dockerfile

`Dockerfile`:

```dockerfile
FROM node:22-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY . .
USER node
EXPOSE 3000
CMD ["node", "server.js"]
```

### 4. Add `.dockerignore`

```
node_modules
npm-debug.log
.git
.env
Dockerfile*
.dockerignore
```

### 5. Build, edit, build again

```bash
docker build -t layer-lab:good .
# change v2 to v3 in server.js
docker build -t layer-lab:good .
```

What to expect on the second build:

- The `npm ci` step shows **CACHED** and the build finishes in seconds.
- The context transfer is now only a few KB.

### 6. Inspect the layers and run it

```bash
docker history layer-lab:good
docker run --rm -p 3000:3000 layer-lab:good
curl localhost:3000
```

`docker history` lists each layer, the instruction that created it, and its size.

### 7. Force a clean build when needed

Use this, for example, to pick up base-image security patches:

```bash
docker build --no-cache --pull -t layer-lab:good .
```

---

## Questions explained

### 1. What does `npm init -y` do? Is `package.json` created by `npm install express`?

`npm init` creates `package.json`, the file that describes your project: name, version, entry file, scripts and dependencies. On its own it asks you a series of questions. The `-y` flag means "yes to everything" and accepts all the defaults.

`npm install express` then does three things:

- **Updates `package.json`:** adds `"express": "^4.x.x"` under `dependencies`.
- **Creates `node_modules/`:** the downloaded packages.
- **Creates `package-lock.json`:** the exact version of every package, including the packages express itself depends on.

So `npm init` creates `package.json`, and `npm install` fills in its dependencies and creates the lockfile.

### 2. In `app.get('/', (_, res) => res.send('v1'))`, what does the underscore do, and what does the line do?

- **`app.get('/', handler)`** tells Express: "when a GET request arrives for the path `/` (the homepage), run `handler`."
- **The handler gets two arguments, `(req, res)`:**
  - `req` is the incoming request (headers, query string, body).
  - `res` is the response you send back.
- **`_` is just a parameter name.** By convention, `_` means "I'm not using this one." Here it stands in for `req`. The code would behave the same if you wrote `(req, res)`.
- **`res.send('v1')`** sends the text `v1` back to the browser or `curl`.

`v1` isn't an API version. It's a visible marker. When you change it to `v2` or `v3` and rebuild, `curl` shows whether the container is running your latest code.

### 3. Is `() =>` a function call? What are the parentheses for?

`() => { ... }` is an **arrow function**, a short way to write a function without a name. It is **defined** here, not **called**.

- **The parentheses hold the parameters:**
  - `()` means no parameters.
  - `(_, res)` means two parameters.
- **The arrow function is passed to another function, which calls it later.** This is known as a **callback**:
  - `app.listen(3000, () => console.log('up on 3000'))` means "start the server, and *when it's ready*, run this function."
  - `app.get('/', (_, res) => ...)` means "*whenever* a request for `/` arrives, run this function."

It's equivalent to:

```js
function onReady() { console.log('up on 3000'); }
app.listen(3000, onReady);
```

### 4. Does `FROM node:22-alpine` mean Node 22? Why does `COPY` have two dots, and what does `npm ci --omit=dev` do?

- **`FROM node:22-alpine`:** yes. It starts from the official Node.js image, Node **version 22**, built on **Alpine Linux** (a very small Linux distribution). That makes the image much smaller than the Debian-based `node:22`.
- **`COPY <source> <destination>`:**
  - **`COPY . .`**
    - The first `.` is the source: the build context, meaning your project folder on the host.
    - The second `.` is the destination: the current directory *inside the image*. That is `/app`, set by `WORKDIR`.
  - **`COPY package.json package-lock.json ./`:** the last argument is always the destination, and every argument before it is a source.
- **Why two `COPY` steps?**
  1. The first copies **only** the dependency files, then runs `npm ci`. That layer stays cached until `package.json` or the lockfile changes.
  2. The second copies the rest of the code, which changes often.

  The result is that editing `server.js` doesn't trigger a reinstall of dependencies.
- **`npm ci`** ("clean install") installs **exactly** what's in `package-lock.json`. It deletes any existing `node_modules` first, and fails if `package.json` and the lockfile disagree. That makes it reproducible, which is what you want in Docker and CI.
- **`--omit=dev`** skips `devDependencies` (TypeScript, test tools, linters), so the production image stays small.

### 5. What is the "change v1 to v2 and build again" step meant to show?

It shows how the cache gets **invalidated**:

- In `Dockerfile.bad`, `COPY . .` copies *everything*, including `server.js`, **before** `npm ci`.
- Docker checks the files each `COPY` copies. You changed `server.js`, so the `COPY . .` layer changed. Every layer after it is then rebuilt, including the slow `npm ci`. One line of code changed, but you paid for a full dependency install.
- The **"transferring context: X MB"** line in the build output shows how much data was sent to the builder. It's large because there is no `.dockerignore` yet, so your local `node_modules` was sent too.

The good Dockerfile plus `.dockerignore` fixes both problems.

### 6. How does `docker build -t layer-lab:good .` know to use the good Dockerfile?

It doesn't know it's "good". That's only a name.

- **`docker build` looks for a file named `Dockerfile`** in the build context by default. The good version is named exactly `Dockerfile`, so it's picked up automatically.
- **`-f Dockerfile.bad`** tells Docker to use a different file. That's why the bad build needed `-f`.
- **`-t layer-lab:good`** is the **tag**, in `name:tag` form. `good` and `bad` are labels you chose so you can tell the two images apart.
- **The final `.`** is the build context (the current folder) that Docker sends to the builder.

---

## Check yourself

1. Using the good Dockerfile, you edit `README.md`, which is not in `.dockerignore`. Which steps rebuild?
2. Give two reasons to keep `node_modules` out of the build context.
3. Why is `RUN apt-get update` on its own line, followed by `RUN apt-get install -y curl` on the next, a known trap?

## Interview angle

**Q: How would you speed up a slow Docker build in CI?**

Answer with four points:

- Order layers by how often they change.
- Copy the lockfile and install dependencies before copying the source.
- Use `.dockerignore` to keep the build context small.
- Use multi-stage builds so build tools stay out of the final image.

---

## Answers

1. **Only `COPY . .` and the layers after it.** `README.md` is part of the context, so that layer changes. `npm ci` stays **cached** because `package.json` and `package-lock.json` didn't change.
   - Adding `README.md` and `*.md` to `.dockerignore` would avoid even that.
2. **Reasons to exclude `node_modules`:**
   - It makes the context much larger, which slows every build.
   - Native modules built on your host (macOS or Windows, glibc) can fail inside Alpine Linux, which uses musl.
   - `COPY . .` would overwrite the clean dependencies that `npm ci` installed in the image.
3. **The cache goes stale.** Docker caches the `apt-get update` layer and reuses it on later builds. The package lists inside it get old, and when you later add or change the install line, apt uses those old lists. You can end up with outdated versions or "package not found" errors. Combine the steps in a single `RUN`:

   ```dockerfile
   RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
   ```
