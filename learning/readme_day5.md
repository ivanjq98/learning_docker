# Docker Lesson: Build Context and `.dockerignore`

> Week 1 · Docker basics · Fri 4 Dec 2026

## Why this matters

When you run `docker build`, Docker first sends **the whole build directory** (the *build context*) to the Docker engine. If you don't have a `.dockerignore` file, three problems follow:

- Builds are slow, because junk like logs, `.git` and `node_modules` gets uploaded.
- The build cache breaks, because any change to any file busts the `COPY . .` layer.
- **Secrets such as `.env` get copied into the image.**

**Analogy:** the build context is like a suitcase you hand to a courier. If you don't give them a packing list, they ship the junk drawer and your house keys too. `.dockerignore` is that packing list.

---

## Hands-on

### 1. Set up a small Node app and some junk files

```bash
mkdir ctx-demo && cd ctx-demo
npm init -y && npm i express
mkdir src
echo 'require("express")().get("/",(q,r)=>r.send("ok")).listen(3000)' > src/index.js
echo 'DB_PASSWORD=supersecret' > .env
dd if=/dev/zero of=debug.log bs=1M count=200
git init -q
```

### 2. Write a "naive" `Dockerfile`

```dockerfile
FROM node:22-alpine
WORKDIR /app
COPY . .
RUN npm ci --omit=dev
CMD ["node", "src/index.js"]
```

### 3. Build it and check the context size, then prove the secret leaked

```bash
docker build --progress=plain -t ctx-demo:bad . 2>&1 | grep -i "transferring context"
docker run --rm ctx-demo:bad cat .env      # prints DB_PASSWORD=supersecret 😬
```

### 4. Add a `.dockerignore`

```
node_modules
.git
.env
.env.*
*.log
dist
coverage
Dockerfile
.dockerignore
```

Docker still reads the `Dockerfile` even when it's listed here. Listing it only keeps it out of the image.

### 5. Reorder the Dockerfile so the build cache works better

```dockerfile
FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev
COPY . .
CMD ["node", "src/index.js"]
```

### 6. Rebuild and compare

```bash
docker build --progress=plain -t ctx-demo:good . 2>&1 | grep -i "transferring context"
docker image ls ctx-demo
docker run --rm ctx-demo:good ls -la /app   # no .env, no debug.log, no .git
```

### 7. Test the cache

```bash
echo more >> debug.log
docker build -t ctx-demo:good .
```

Every step should show `CACHED`, because `debug.log` is ignored and so doesn't affect the build.

### 8. Supply config at runtime instead of baking it into the image

```bash
docker run --rm -p 3000:3000 --env-file .env ctx-demo:good
# open http://localhost:3000 and you should see "ok"
```

### 9. Clean up

```bash
rm debug.log
docker image rm ctx-demo:bad
```

---

## My questions, answered

### Q1. What does `echo '...' > src/index.js` do? What are `q` and `r`?

The command writes a one-line Express server into the file `src/index.js`. The `>` overwrites the file, and `>>` would append to it instead.

Here is the same code written out in full:

```js
const express = require("express");
const app = express();                       // require("express")() creates the app

app.get("/", (req, res) => res.send("ok"));  // q = request, r = response
app.listen(3000);                            // listen on port 3000
```

`q` and `r` are just short variable names for the **request** and **response** objects. Normally you'd write `req` and `res`. They're shortened only to fit the code on one line.

### Q2. What does `dd if=/dev/zero of=debug.log bs=1M count=200` do?

Yes, it creates `debug.log`. Here's what each part means:

| Part | Meaning |
|---|---|
| `if=/dev/zero` | input file: a special file that produces endless zero bytes |
| `of=debug.log` | output file |
| `bs=1M` | block size of 1 MB |
| `count=200` | write 200 blocks, giving a 200 MB file |

**What it's for:** it creates a fake 200 MB log file. It stands in for the real junk that builds up in projects, such as logs, dumps and test output, so you can *see* how it bloats the build context and the image.

### Q3. Does the `-q` in `git init -q` mean quit?

No, `-q` means **quiet**: run without printing output. `git init` creates a hidden `.git` folder. We create one here because real projects have `.git` folders, which can be large and contain your full history, and they shouldn't end up in images.

### Q4. Do Docker commands need capital letters?

No. There are two different things here:

- **Docker CLI commands** in the terminal are **always lowercase**: `docker build`, `docker run`, `docker image ls`.
- **Dockerfile instructions** like `FROM`, `WORKDIR`, `COPY`, `RUN` and `CMD` are written in **UPPERCASE by convention**. Docker actually accepts lowercase too, but uppercase makes it easy to tell instructions apart from their arguments, and everyone writes them that way.

### Q5. What does `docker build --progress=plain -t ctx-demo:bad . 2>&1 | grep -i "transferring context"` do?

| Part | Meaning |
|---|---|
| `docker build` | builds an image from a Dockerfile |
| `--progress=plain` | prints the full build log as plain text instead of the collapsing progress display |
| `-t ctx-demo:bad` | **tags** (names) the image: name `ctx-demo`, tag `bad` |
| `.` | the build context, meaning the current folder |
| `2>&1` | sends error output (stderr) into normal output (stdout). Docker writes build logs to stderr, so without this `grep` wouldn't see them |
| `\| grep -i "transferring context"` | keeps only the line showing how much data was sent; `-i` makes the match case-insensitive |

**About the next command, `docker run --rm ctx-demo:bad cat .env`:**

- `--rm` does **not** delete the image. It removes the **container** automatically once it exits, so stopped containers don't pile up.
- `ctx-demo:bad` is the image you just built (name:tag).
- `cat .env` is the command that runs **inside** the container. It prints the contents of `.env`.

**Why this shows a leak:** if `cat .env` prints `DB_PASSWORD=supersecret`, the secret file is **inside the image**. Anyone who can pull that image can read your password. After you add `.dockerignore`, the same command fails with "No such file".

### Q6. Is `docker build` like staging, and is the container production?

Not quite. Build/image/container and staging/production are two separate ideas.

| Concept | What it is | Analogy |
|---|---|---|
| **Image** (made by `docker build`) | a read-only package: your code, dependencies and runtime | a class, or a recipe |
| **Container** (made by `docker run`) | a running instance of an image | an object, or the cooked dish |
| **Staging / Production** | *environments* where containers run | the test kitchen vs the restaurant |

The usual flow is: **build the image once → run it in staging → if it passes, run the *same* image in production.** Both staging and production run containers. The difference between them is the config they receive at runtime (env vars, secrets, database URLs), which is why secrets must not be baked into the image.

### Q7. Is `-p` the port? Is `:good` a file?

- **`-p 3000:3000`** is the port flag, short for `--publish`. The format is `HOST_PORT:CONTAINER_PORT`. For example, `-p 8080:3000` means you'd open `localhost:8080` on your machine, and Docker forwards it to port 3000 inside the container.
- **`:good`** is an **image tag**, not a file and not a port. `ctx-demo:good` means image name `ctx-demo`, version label `good`. We used `bad` and `good` to keep two versions side by side. Real projects use tags like `1.2.0`, `latest` or a git commit SHA. If you leave the tag out, Docker uses `:latest`.

---

## Check yourself

1. You already run `npm ci` in the image. Why still ignore `node_modules`?
2. How do you ignore every `*.md` file except `README.md`?
3. Your FastAPI service needs a private PyPI token *during* the build. Is `.dockerignore` enough to keep it safe?

## Interview angle

**Q: "How do you keep Docker images small and secure?"**

Start with `.dockerignore`: it keeps the build context small, keeps secrets out of the image and keeps the cache stable. Then mention ordering the Dockerfile so it's cache-friendly (copy `package*.json` first), multi-stage builds, small base images, running as non-root, and injecting secrets at runtime instead of baking them in.

---

## Answers

<details>
<summary>Click to show the Check yourself answers</summary>

1. Host modules may be built for a different OS or CPU architecture, so native addons like `bcrypt` break on Alpine Linux. They also bloat the context, and `COPY . .` would **overwrite** the clean `node_modules` that `npm ci` installed in the image.
2. Put the lines in this order:
   ```
   *.md
   !README.md
   ```
   The `!` re-includes a file, and later lines override earlier ones.
3. **No.** `.dockerignore` only keeps files out of the build context. If you `COPY` the token in or pass it as `ARG`/`ENV`, it stays in the image layers or history. Use a BuildKit secret mount instead, so the token never gets written to a layer:
   ```dockerfile
   RUN --mount=type=secret,id=pypi \
       PIP_INDEX_URL="https://__token__:$(cat /run/secrets/pypi)@pypi.example.com/simple" \
       pip install -r requirements.txt
   ```
   ```bash
   docker build --secret id=pypi,src=token.txt -t myapi .
   ```

</details>

<details>
<summary>Click to show a model interview answer</summary>

"First I add a `.dockerignore` so `.git`, `node_modules`, logs and `.env` never reach the build context. That keeps builds fast, keeps the cache stable and stops secrets leaking into layers. I order the Dockerfile so dependency installs are cached separately from code changes, use multi-stage builds so the final image only has runtime files, start from a slim or Alpine base, and run as a non-root user. Secrets are injected at runtime through env vars or a secrets manager, or with BuildKit secret mounts if they're needed during the build, and never baked into the image. That way the same image can go from staging to production unchanged."

</details>
