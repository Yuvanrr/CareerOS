from fastapi import FastAPI

app = FastAPI(title="CareerOS API")

@app.get("/")
def root():
    return {"message": "CareerOS API is running"}

