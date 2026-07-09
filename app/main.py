from fastapi import FastAPI

app = FastAPI(title="Arch Sentinel")

@app.get("/")
def root():
    return {"message": "Arch Sentinel API"}

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "arch-sentinel"}