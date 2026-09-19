from typing import List, Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="CareerOS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "CareerOS API is running"}


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "careeros-api",
    }


# Simple data model and sample endpoint for early development
class Job(BaseModel):
    id: int
    title: str
    company: str
    location: Optional[str] = None
    score: Optional[float] = None

# Example in-memory jobs data; replace with a database in future iterations
JOBS = [
    {
        "id": 1,
        "title": "Software Engineer",
        "company": "Acme Corp",
        "location": "Remote",
        "score": 0.92,
    },
    {
        "id": 2,
        "title": "Data Scientist",
        "company": "DataWorks",
        "location": "San Francisco, CA",
        "score": 0.87,
    },
    {
        "id": 3,
        "title": "Product Manager",
        "company": "Startup Inc",
        "location": "New York, NY",
        "score": 0.79,
    },
]


@app.get("/jobs", response_model=List[Job])
def list_jobs():
    """Return a list of sample job matches.

    This is an initial in-memory endpoint to help build the dashboard and integration tests.
    """
    return JOBS
