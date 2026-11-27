
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def home():
    return {"message": "AI Procurement Decision Copilot API is running!"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI Procurement Decision Copilot"
    }
