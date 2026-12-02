from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.deps import get_current_user
from app.models import User
from app.routers import auth as auth_router
from app.routers import balances as balances_router
from app.routers import expenses as expenses_router
from app.routers import groups as groups_router

app = FastAPI(title="Hisab Kitab API", version="v1")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": str(exc.errors())}},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException) -> JSONResponse:
    # ApiError (app/errors.py) already builds detail={"error": {"code", "message"}} —
    # return it as the body directly instead of FastAPI's default {"detail": ...} wrapper.
    content = exc.detail if isinstance(exc.detail, dict) and "error" in exc.detail else {
        "error": {"code": "HTTP_ERROR", "message": str(exc.detail)}
    }
    return JSONResponse(status_code=exc.status_code, content=content)


app.include_router(auth_router.router, prefix="/api/v1")
app.include_router(groups_router.router, prefix="/api/v1")
app.include_router(expenses_router.router, prefix="/api/v1")
app.include_router(balances_router.router, prefix="/api/v1")


@app.get("/api/v1/me")
def read_me(current_user: User = Depends(get_current_user)) -> dict:
    return {"id": str(current_user.id), "name": current_user.name}
