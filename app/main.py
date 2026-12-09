from fastapi import FastAPI

from app.routers.departments import router as departments_router
from app.routers.employees import router as employees_router
from app.routers.projects import router as projects_router
from app.routers.users import router as users_router

app = FastAPI(title="Employee Management API")
app.include_router(departments_router)
app.include_router(employees_router)
app.include_router(projects_router)
app.include_router(users_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
