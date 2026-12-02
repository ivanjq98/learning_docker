# hello-api — Docker Day 1: Images vs Containers

A tiny FastAPI app packaged with Docker, built to learn the difference between **images** and **containers**.

> Part of my 16-week Docker & Kubernetes plan (Week 1, Phase 1: Docker basics).

---

## Table of contents

1. [Key concepts](#key-concepts)
2. [Project files](#project-files)
3. [Step-by-step walkthrough](#step-by-step-walkthrough)
4. [Troubleshooting](#troubleshooting)
5. [Linux & Docker command cheat sheet](#linux--docker-command-cheat-sheet)
6. [Q&A — my questions](#qa--my-questions)
7. [Check yourself](#check-yourself)
8. [Interview angle](#interview-angle)

---

## Key concepts

| Term | What it is | Analogy |
|---|---|---|
| **Image** | A read-only template: code + runtime + dependencies, stored as stacked **layers** | A **class** |
| **Container** | A running instance of an image, with its own thin **writable layer** on top | An **object** |
| **Dockerfile** | The recipe that builds an image, one instruction at a time | The class definition |

- One image can run **many** containers.
- Each container is **isolated**: its own filesystem, processes and network interface.
- Deleting a container deletes its writable layer. The image is never changed.

---

## Project files

```
hello-api/
├── Dockerfile
├── main.py
└── requirements.txt
```

**`requirements.txt`**
```
fastapi==0.115.*
uvicorn[standard]==0.32.*
```

**`main.py`**
```python
import socket
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"msg": "hello", "container": socket.gethostname()}
```
The endpoint returns the container's hostname, so you can tell which container answered.

**`Dockerfile`**
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Instruction | What it does |
|---|---|
| `FROM python:3.12-slim` | Start from an official image that already has Python 3.12 |
| `WORKDIR /app` | Folder inside the image where everything goes |
| `COPY requirements.txt .` | Copy only the dependency list first (to use the build cache, see Day 2) |
| `RUN pip install ...` | Install libraries **inside the image**, so no Python is needed on the host |
| `COPY . .` | Copy the app code in |
| `EXPOSE 8000` | Documents the port the app listens on |
| `CMD [...]` | Command that runs when a container starts |

---

## Step-by-step walkthrough

### Step 0 — Check Docker is running
```bash
docker version
```
✅ You should see both a `Client:` **and** a `Server:` section.

### Step 1 — Go to the project folder
```bash
cd ~/docker/hello-api
pwd
```

### Step 2 — Create the app files
```bash
cat > requirements.txt <<'EOF'
fastapi==0.115.*
uvicorn[standard]==0.32.*
EOF

cat > main.py <<'EOF'
import socket
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"msg": "hello", "container": socket.gethostname()}
EOF
```

### Step 3 — Create the Dockerfile
```bash
cat > Dockerfile <<'EOF'
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

ls
```
✅ `Dockerfile  main.py  requirements.txt`

### Step 4 — Build the image
```bash
docker build -t hello-api:0.1 .
docker image ls hello-api
docker history hello-api:0.1   # one row per layer
```
✅ Build steps `[1/5]` … `[5/5]`, then `naming to docker.io/library/hello-api:0.1`.

### Step 5 — Run one container
```bash
docker run -d --name api1 -p 8000:8000 hello-api:0.1
docker ps
curl localhost:8000
```
✅ `{"msg":"hello","container":"a1b2c3d4e5f6"}`
You can also open http://localhost:8000/docs to see FastAPI's Swagger UI.

### Step 6 — Run a second container from the same image
```bash
docker run -d --name api2 -p 8001:8000 hello-api:0.1
curl localhost:8000
curl localhost:8001
```
✅ Two **different** `container` values: one image, two containers.

### Step 7 — Show the containers are isolated
```bash
docker exec api1 touch /tmp/marker
docker exec api1 ls /tmp     # marker
docker exec api2 ls /tmp     # (empty)
```

### Step 8 — Stopping keeps state, removing loses it
```bash
docker stop api1 && docker start api1
docker exec api1 ls /tmp     # marker still there

docker rm -f api1
docker run -d --name api1 -p 8000:8000 hello-api:0.1
docker exec api1 ls /tmp     # marker gone
```

### Step 9 — Clean up
```bash
docker rm -f api1 api2
docker ps
```
Keep the image, because Day 2 (layers and the build cache) uses it.

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `zsh: command not found: python` | macOS ships `python3`, not `python` | Not needed for this lab, because Python lives **inside the image**. If you need it locally, use `python3 -m pip ...` |
| `Cannot connect to the Docker daemon at unix:///.../docker.sock` | Docker Desktop isn't running | `open -a Docker`, wait until it shows "Engine running", then check `docker version` |
| `Unable to find application named 'Docker'` | Docker Desktop isn't installed | `brew install --cask docker` or download it from docker.com |
| Yellow squiggle under `fastapi` in VS Code | VS Code can't find FastAPI **on the Mac** | Safe to ignore. Optionally: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`, select `.venv` as the interpreter, and add `.venv` to `.dockerignore` |
| `port is already allocated` | The host port is already in use | Use a different host port, e.g. `-p 8002:8000` |

---

## Linux & Docker command cheat sheet

| Command | Meaning |
|---|---|
| `cat > file <<'EOF' ... EOF` | Write the text between the markers into `file` (a **heredoc**) |
| `>` / `>>` | Redirect output to a file: overwrite / append |
| `docker build -t name:tag .` | Build an image from the Dockerfile in `.` and tag it |
| `docker image ls` | List images |
| `docker history image` | Show an image's layers |
| `docker run -d --name X -p H:C image` | Create and start a container in the background, named X, mapping host port H to container port C |
| `docker ps` / `docker ps -a` | List running / all containers |
| `docker exec X cmd` | Run a command inside running container X |
| `docker stop` / `docker start` | Stop / restart a container (keeps its writable layer) |
| `docker rm -f X` | Force-remove container X (deletes its writable layer) |
| `curl URL` | Command-line HTTP client |

---

## Q&A — my questions

**1. What is EOF?**
`<<'EOF' ... EOF` is a **heredoc**: "treat everything until the next `EOF` as input". EOF ("end of file") is only a convention, and any word works. The quotes around `'EOF'` stop the shell from expanding things like `$VAR` inside the text.

**2. What is `cat >`?**
`cat` prints the text it receives. `>` sends that output into a file instead of the screen, **overwriting** it (`>>` appends). Together they create a file without opening an editor.

**3. What is `-t`, and why `hello-api:0.1`?**
`-t` means **tag**, the image's name, in the format `name:version`. `hello-api` is the name and `0.1` is the version. Without a version Docker uses `latest`, which gets confusing. Explicit versions make rollbacks easy.

**4. Is Mac port 8000 fixed?**
No. In `-p HOST:CONTAINER`, the **host** side can be any free port (e.g. `-p 3000:8000`). The **container** side must be 8000, because that's where uvicorn listens.

**5. What are `ps` and `curl`?**
`docker ps` lists running containers (named after the Linux `ps`, "process status"); `-a` also shows stopped ones. `curl` sends HTTP requests from the terminal, like a browser without a window.

**6. What does `docker run -d --name api2` do?**
`run` creates and starts a container from an image. `-d` (detached) runs it in the background. `--name api2` gives it a readable name instead of a random one like `quirky_tesla`.

**7. Why do containers need to be isolated?**
You don't isolate them yourself, because isolation is the default. It matters for:
- **Dependency conflicts:** app A needs Python 3.9 and app B needs 3.12, and they never clash.
- **Failure isolation:** one container crashing or filling its disk doesn't affect the others.
- **Security:** a compromised container can't simply read another container's files.
- **Scaling:** you can run many identical replicas without shared state getting mixed up.

The `/tmp/marker` file was only a test to **prove** the isolation.

**8. If I delete api1, is api2 affected?**
No. `hello-api:0.1` is the **image**, and `api1` / `api2` are separate **containers**. Deleting a container never changes the image or the other containers. Docker won't let you delete an image while containers still use it.

**9. Where does the data travel?**
It never leaves the Mac:
```
curl (Mac) → localhost:8000 → Docker port mapping → container port 8000
→ uvicorn → FastAPI root() → JSON response → back the same way
```
On macOS, Docker Desktop runs containers in a lightweight Linux VM and forwards the ports for you.

---

## Check yourself

1. If you run `docker rm api1` and then start a new container from `hello-api:0.1`, will `/tmp/marker` exist?
2. Why does uvicorn bind to `0.0.0.0` rather than `127.0.0.1` inside the container?
3. In `-p 8001:8000`, which number is the host port?

<details>
<summary><b>Show answers</b></summary>

**1. No.**
`/tmp/marker` is just an empty test file (`touch` creates one) that has nothing to do with the app. It lived in api1's **writable layer**, which is deleted when the container is removed. The image never changed, so a new container starts clean. Data that must persist needs **volumes**.

**2. So that requests from outside the container can reach the app.**
- **Bind** means choosing which address a server *listens* on for incoming requests. Nothing is sent out.
- `127.0.0.1` (localhost, and **uvicorn's** default) accepts only requests from inside the container itself.
- `0.0.0.0` means "listen on **all** of this machine's interfaces". It is **not** broadcast (that's something like `255.255.255.255`).
- Each container has its own virtual network interface (e.g. `172.17.0.2`). Docker forwards host traffic to that interface, so the app must listen there.
- Only ports published with `-p` are reachable from outside. Tip: `-p 8000:8000` also exposes the port to your Wi-Fi network, while `-p 127.0.0.1:8000:8000` limits it to your Mac.

**3. `8001`** is the host (Mac) port and `8000` is the container port. The format is `HOST:CONTAINER`.

</details>

---

## Interview angle

**Q: What's the difference between a Docker image and a container?**

<details>
<summary><b>Show model answer</b></summary>

> "An image is an immutable, layered artifact containing the app, its runtime and dependencies. A container is a running instance of that image with its own writable layer and isolated filesystem, processes and network. Because the image is immutable, we build it once and promote the **same image** through dev, staging and prod, so what we tested is exactly what we deploy. Anything written inside a container is lost when the container is removed, so persistent data goes in volumes."

**Likely follow-ups:**
- *Why copy `requirements.txt` before the code?* To use the layer cache: dependencies only reinstall when `requirements.txt` changes, not on every code change.
- *Why bind to `0.0.0.0`?* Binding to `127.0.0.1` makes the app unreachable through Docker's port forwarding.
- *How do you persist data?* Use volumes or bind mounts, not the container's writable layer.

</details>

---

**Next:** Day 2 — layers and the build cache, and why the order of Dockerfile instructions matters.
