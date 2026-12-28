from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from pathlib import Path
from routers import auth,upload,lab

# 当前位置
pwd=Path(__file__).resolve()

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

# 定位静态文件存放位置
root=pwd.parent
static_dir=root/"static"
# 创建static
static_dir.mkdir(parents=True,exist_ok=True)
app.mount(
    path="/static",
    app=StaticFiles(directory=static_dir),
    name="static"
)

# 注册路由
app.include_router(router=auth.router)
app.include_router(router=upload.router)
app.include_router(router=lab.router)