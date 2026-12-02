import socket
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"msg": "hello", "container": socket.gethostname()}
