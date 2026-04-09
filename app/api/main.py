"""FastAPI entrypoint for Personal Metabolic Decision Engine v1."""

from fastapi import FastAPI

from app.api.routes_compare import router as compare_router
from app.api.routes_fit import router as fit_router
from app.api.routes_forecast import router as forecast_router

app = FastAPI(
    title="Personal Metabolic Decision Engine v1",
    version="0.1.0",
    description="Interpretable glucose forecasting and recommendation engine.",
)

app.include_router(forecast_router)
app.include_router(fit_router)
app.include_router(compare_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Simple health endpoint."""
    return {"status": "ok"}
