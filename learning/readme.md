<!--
 Copyright 2026 ivan
 
 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at
 
     https://www.apache.org/licenses/LICENSE-2.0
 
 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# Hello-API - Day 2
Question
Check yourself

1. What is /tmp/marker?
It's just an empty file. touch creates an empty file, and the name "marker" means nothing special. It has no connection to FastAPI or your app.
It's a sticker we put inside api1 so we could check whether api2 could see it:

api2 couldn't see it, so each container has its own separate filesystem.
After docker rm and a fresh container, it was gone, so a container's changes are lost when the container is deleted.
So the answer to the original question is: no, the marker won't exist in the new container.

2. What does "bind" mean, and is 0.0.0.0 broadcast?
Bind means telling a server which network address to listen on for incoming requests. Nothing is being sent out. The server is waiting for connections.

127.0.0.1 (localhost) means "only accept requests from inside this same machine", and here that machine is the container. This is uvicorn's default, not Docker's.
0.0.0.0 means "accept requests on every network interface this machine has". It is not broadcast. Broadcast is a different idea, with addresses like 255.255.255.255. In a listening context, 0.0.0.0 just means "all my addresses".

Why it matters here: each container has its own virtual network card with an IP like 172.17.0.2. When you curl from your Mac, Docker forwards the request to that IP. If uvicorn only listened on 127.0.0.1 inside the container, the request would be refused. With 0.0.0.0, it's accepted.

This doesn't mean everyone can reach it. Only the ports you publish with -p are reachable from outside the container. One extra tip: -p 8000:8000 also opens the port to other devices on your Wi-Fi. To keep it to your Mac only, use -p 127.0.0.1:8000:8000.

3. ✅ Correct. In -p 8001:8000, 8001 is your Mac's port and 8000 is the container's port. The format is HOST:CONTAINER.

Day 2 questions

1. What is EOF?
<<'EOF' ... EOF is called a heredoc. It means "treat everything until you see the word EOF again as the input text". EOF ("end of file") is only a convention; any word works. The quotes around the first 'EOF' stop the shell from changing things like $VAR inside the text.

2. What is cat >?

cat prints whatever text it receives.
> sends that output into a file instead of the screen, overwriting the file if it exists. >> appends to the end instead.

Together, cat > main.py <<'EOF' means "write this text into main.py". It's a quick way to create files without opening an editor.

3. What is -t, and why hello-api:0.1?
-t means tag, the name you give the image. The format is name:version:

hello-api is the image name.
0.1 is the version tag. Tomorrow you might build 0.2.

If you leave out the version, Docker uses latest, which gets confusing quickly. Using explicit versions is good practice and helps with rollbacks in Kubernetes later.

4. Is Mac port 8000 fixed?
No. The left side (your Mac's port) can be any free port. For example, -p 3000:8000 lets you open localhost:3000. The right side must be 8000, because that's the port uvicorn listens on inside the container. If you pick a Mac port that's already in use, you'll get a "port is already allocated" error. That's why api2 used 8001.

5. What are ps and curl?

docker ps lists running containers. The name comes from the Linux ps ("process status") command. docker ps -a also shows stopped containers.
curl is a command-line HTTP client: a browser without the window. curl localhost:8000 sends a GET request and prints the response.

6. What does docker run -d --name api2 do?

run creates a new container from an image and starts it.
-d (detached) runs it in the background so your terminal stays free. Without -d, the logs take over your terminal.
--name api2 gives the container a readable name. Without it, Docker picks a random one like quirky_tesla.

7. Why isolate containers?
You don't do anything to isolate them. Isolation is the default, and it's the main reason Docker exists:

Dependency conflicts: app A needs Python 3.9 and app B needs 3.12. Each brings its own, so they never clash.
Failure isolation: if one container crashes or fills its disk, the others keep running.
Security: a compromised container can't simply read another container's files.
Scaling: you can run 5 identical copies of your API (the "replicas" you'll meet in Kubernetes) with no shared state getting mixed up.

The marker was only a test to prove the isolation.

8. If I delete api1, is api2 affected?
No, api2 keeps running normally. You've got the idea right:

hello-api:0.1 is the image, the template.
api1 and api2 are containers, separate running instances of that image.

Deleting a container never changes the image or the other containers. Docker also won't let you delete an image while containers are still using it.

9. Where does the data travel?
It never leaves your Mac:

curl (Mac) → localhost:8000 → Docker port mapping → container port 8000
→ uvicorn → FastAPI root() → JSON response → back the same way

On a Mac, Docker Desktop actually runs containers inside a small Linux virtual machine and forwards the ports for you. That's why localhost works.



Problem checklist
Brute force first
What am I looking up repeatedly?
Set or Map? What are the key and value?
Check before add, or add before check?
Time and space complexity
Edge cases: empty, one item, duplicates, negatives

