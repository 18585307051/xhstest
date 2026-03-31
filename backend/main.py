from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from config import settings
from routers import auth, tasks, upload
from routers import settings as settings_router

app = FastAPI(title="评论分析系统", version="1.0.0")

# 包含路由
app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(upload.router)
app.include_router(settings_router.router)

# 启动时创建上传目录
@app.on_event("startup")
async def startup_event():
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "评论分析系统 API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
