# orders-api — Day 3: Dockerfile Instructions

A small FastAPI service used to learn how each Dockerfile instruction works: build args, environment variables, non-root users, and how `CMD` can be overridden at run time.

---

## Project files

**`requirements.txt`**
```
fastapi
uvicorn[standard]
```

**`main.py`**
```python
import os
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok", "version": os.getenv("APP_VERSION", "unknown")}
```

**`Dockerfile`**
```dockerfile
FROM python:3.12-slim

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## Dockerfile instructions

| Instruction | What it does |
|---|---|
| `FROM` | Base image to start from |
| `WORKDIR` | Sets (and creates) the working directory |
| `COPY` | Copies files from the build context into the image |
| `RUN` | Runs a command **at build time** |
| `ARG` | A variable only available **during the build** |
| `ENV` | A variable available at build time **and** at runtime |
| `EXPOSE` | Documents a port. It does **not** publish it |
| `USER` | Which user the later steps and the container run as |
| `ENTRYPOINT` / `CMD` | What runs **when the container starts** |

---

## How to run

```bash
# 1. Build the image, passing a build argument
docker build --build-arg APP_VERSION=1.0.0 -t orders-api:1.0.0 .

# 2. Run it in the background and test it
docker run --rm -d --name orders -p 8000:8000 orders-api:1.0.0
curl localhost:8000/health        # {"status":"ok","version":"1.0.0"}

# 3. Show that EXPOSE does not publish a port (no -p flag)
docker run --rm -d --name orders2 orders-api:1.0.0
docker ps                         # PORTS shows 8000/tcp with no host mapping
docker stop orders2

# 4. Override CMD: prints "appuser", which proves USER took effect
docker run --rm orders-api:1.0.0 whoami

# 5. Override an ENV value at runtime
docker run --rm -e APP_VERSION=hotfix orders-api:1.0.0 \
  python -c "import os; print(os.environ['APP_VERSION'])"

# 6. Inspect the layers, then stop the container
docker history orders-api:1.0.0
docker stop orders
```

---

## Troubleshooting (errors I hit)

| Error | Cause | Fix |
|---|---|---|
| `Invalid requirement: '// Copyright 2026 ivan'` | An editor extension added a `//` header. pip doesn't treat `//` as a comment | Delete the line, or use `# Copyright 2026 ivan` |
| `No matching distribution found for uvicorin[standard]` | Typo in the package name | Spell it `uvicorn[standard]` |

Lesson: a failed `RUN` step stops the whole build, and the log shows exactly which step (`[4/6]`) and which line failed.

---

## Q&A

### 1. What is `uvicorn[standard]`?
**Uvicorn** is an ASGI web server. FastAPI is only a framework and can't listen on a port by itself, so Uvicorn runs it, much like Node's HTTP server runs an Express or Feathers app.

`[standard]` is a pip **extra**: it installs Uvicorn's optional extras as well, such as `uvloop` (a faster event loop), `httptools` (faster HTTP parsing), `websockets`, and `watchfiles` (used by `--reload`). Plain `uvicorn` still works; `[standard]` makes it faster and adds features.

### 2. How do comments affect `requirements.txt`?
pip reads the file line by line. Each line must be one of these:
- a package (`fastapi`, `fastapi==0.115.0`)
- a pip option (`-r other.txt`)
- a blank line or a **comment starting with `#`**

`//` is not a comment in pip, so it tried to read `// Copyright 2026 ivan` as a package name or file path, and failed.

Comment syntax depends on the file type:
- `#` for Python, `requirements.txt`, Dockerfile, YAML and shell
- `//` for JavaScript, TypeScript and C#

### 3. Why do we need `@` in `main.py`?
`@app.get("/health")` is a **decorator**. It registers the function below it as the handler for `GET /health`. Without it, `health()` is an ordinary function and the route doesn't exist (you'd get a 404).

It does the same job as Express's `app.get('/health', handler)`, or a `@Get()` decorator in NestJS.

### 4. Is the Dockerfile created inside the image or the container?
Neither. The Dockerfile is a **plain text file you write in your project folder** (the *build context*), next to `main.py`. The flow is:

```
Dockerfile  --docker build-->  Image  --docker run-->  Container
(recipe)                      (packaged app)          (running instance)
```

In programming terms: the Dockerfile is source code, the image is like a **class**, and a container is like an **object** created from it. You can run many containers from one image.

### 5. Why `slim` in `python:3.12-slim`? Can I use another version?
The part after the `:` is the **tag**. It sets both the Python version and the image *variant*:

| Tag | Size (approx.) | Notes |
|---|---|---|
| `python:3.12` | ~1 GB | Full Debian, includes build tools (gcc, etc.) |
| `python:3.12-slim` | ~150 MB | Minimal Debian. **Good default** |
| `python:3.12-alpine` | ~50 MB | Smallest, but uses musl libc, so some packages must compile from source |

`slim` isn't required, but smaller images download faster, start faster, and have fewer packages that could contain vulnerabilities.

**Version:** yes. Note that the version is `3.12` (Python 3.12), not "12". Any tag published on Docker Hub works, e.g. `python:3.11-slim` or `python:3.13-slim`. Best practice:
- Match the Python version your app is tested on.
- Pin a version and **avoid `python:latest`**, so builds don't change without warning.

### 6. What is `PYTHONUNBUFFERED`?
`PYTHONUNBUFFERED=1` tells Python to write `print()` and log output **immediately** instead of holding it in a buffer. Without it, output can appear late in `docker logs`, or be lost entirely if the container crashes. It's a standard setting in Python Dockerfiles.

### 7. Is `RUN` like running a command in my terminal?
Yes, with two differences:
- **Where:** it runs **inside the image being built** (Debian Linux), not on your Mac. That's why `pip install` worked even though nothing was installed locally.
- **When:** it runs **once, at build time**, and the result is saved as a new image layer. It doesn't run again each time the container starts. `CMD` is what runs at start time.

That's why the error said `/bin/sh -c pip install ...`: `RUN` passes your command to a Linux shell.

### 8. Does `USER` mean only that user can run the container?
No. `USER` sets **which Linux user inside the container** runs the later `RUN` steps and the app process. It has nothing to do with who on your Mac can start the container.

By default containers run as `root`. If an attacker breaks into the app, running as the non-root `appuser` limits what they can do. Kubernetes can enforce this later with `runAsNonRoot` in a `securityContext`.

### 9. What is `-t`?
`-t` is short for `--tag`. It gives the image a name in the form `name:tag`, e.g. `orders-api:1.0.0`.
- If you leave out the `:tag` part, Docker uses `:latest`.
- If you leave out `-t` entirely, the image only has an ID like `a1b2c3d4e5f6`.

### 10. What are `--rm`, `-d` and `--name`?
| Flag | Meaning |
|---|---|
| `--rm` | Automatically **remove the container** when it stops. The **image is kept** |
| `-d` | **Detached**: runs in the background and prints the container ID. Without it, logs stream to your terminal and Ctrl+C stops the container |
| `--name orders` | Gives the container a fixed name, so you can type `docker stop orders` or `docker logs orders` instead of using the ID |
| `-p 8000:8000` | Publishes a port: `host:container` |

### 11. In step 4, is `whoami` a new image name?
No. The format is:

```
docker run [OPTIONS] IMAGE [COMMAND] [ARGS...]
```

`orders-api:1.0.0` is the image; `whoami` is the **command**. Anything after the image name **replaces `CMD`**. `whoami` is a Linux command that prints the current user, so it printed `appuser`, which proves `USER` worked. The container exits as soon as the command finishes, and `--rm` cleans it up.

### 12. What is `hotfix`?
Just a made-up value for `APP_VERSION`, chosen to show that `-e` **overrides an `ENV` at runtime** without rebuilding the image. In general software terms, a *hotfix* is an urgent patch to production. It has no special meaning in Docker.

### 13. Does `docker stop orders` stop the container?
Yes. It stops the running container named `orders`. Docker sends `SIGTERM` so the app can shut down cleanly, then `SIGKILL` if it's still running after 10 seconds. Because the container was started with `--rm`, it's also deleted. The **image stays**, so you can check:

```bash
docker ps          # running containers
docker ps -a       # all containers, including stopped ones
docker images      # orders-api:1.0.0 is still listed
```

---

## Check yourself

1. If an image has `ENTRYPOINT ["uvicorn"]` and `CMD ["main:app"]`, what happens with `docker run img other:app`?
2. Why use the exec form `CMD ["uvicorn", ...]` instead of the shell form `CMD uvicorn ...`?
3. Can you read an `ARG` value inside the running container?

### Answers
1. `ENTRYPOINT` stays and `CMD` is replaced, so the container runs `uvicorn other:app`. `CMD` supplies the default **arguments** for `ENTRYPOINT`. To replace the entrypoint itself, use `--entrypoint`.
2. The exec form runs `uvicorn` directly as **PID 1**, so it receives `SIGTERM` from `docker stop` (and later from Kubernetes) and can shut down gracefully. The shell form wraps it in `/bin/sh -c`, which may not pass the signal on, so Docker waits 10 seconds and force-kills it.
3. No. `ARG` exists **only during the build**. That's why it was copied into an `ENV`. Also, **never pass secrets through `ARG`**: the values can show up in `docker history`.

---

## Interview angle

Two common screening questions, with model answers.

**Q: What's the difference between `CMD` and `ENTRYPOINT`?**
> Both define what runs when the container starts. `ENTRYPOINT` is the fixed executable, and `CMD` provides default arguments that are easy to override. For example, with `ENTRYPOINT ["uvicorn"]` and `CMD ["main:app"]`, running `docker run img other:app` keeps uvicorn and only swaps the app module. I use the exec (JSON) form so the process runs as PID 1 and receives SIGTERM for graceful shutdown.

**Q: What's the difference between `RUN` and `CMD`?**
> `RUN` executes at **build time**, and its result is saved as an image layer, e.g. `pip install`. `CMD` executes at **container start time**, e.g. starting the uvicorn server. `RUN` happens once per build; `CMD` happens every time a container starts.
