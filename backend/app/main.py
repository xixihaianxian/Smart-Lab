from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
import sys
from pathlib import Path

project_root=Path(__file__).parent.parent.resolve()
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from routers import auth

app=FastAPI()

origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]
app.add_middleware(
    middleware_class=CORSMiddleware,
    allow_origins=origins, # 允许的前端源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router=auth.router)