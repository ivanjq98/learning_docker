import os
from fastapi import FastAPI

api = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok", "version": os.getenv("APP_VERSION", "unknown")}