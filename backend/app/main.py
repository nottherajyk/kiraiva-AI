from fastapi import FastAPI

app = FastAPI(title="Kiraiva")


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "extraction_mode": "local_rule_engine"}
