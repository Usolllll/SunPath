from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import get_settings
from app.core.database import engine
from app.api import auth, data, favorites, plans, chat, ops, process, notices, messages, map as map_api, batches, study_abroad, university_admin, profile_data, content_admin, major_admin

@asynccontextmanager
async def lifespan(app):
    yield
    engine.dispose()

app = FastAPI(title='SunPath 阳光志愿 API', version='1.0.0', lifespan=lifespan, description='MVP 模拟招生数据；不提供真实录取概率。')
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=True, allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'], allow_headers=['Authorization', 'Content-Type', 'Idempotency-Key'])
app.include_router(auth.router, prefix='/api')
app.include_router(data.router, prefix='/api')
app.include_router(plans.router, prefix='/api')
app.include_router(chat.router, prefix='/api')
app.include_router(favorites.router, prefix='/api')
app.include_router(ops.router, prefix='/api')
app.include_router(process.router, prefix='/api')
app.include_router(notices.router, prefix='/api')
app.include_router(messages.router, prefix='/api')
app.include_router(map_api.router, prefix='/api')
app.include_router(batches.router, prefix='/api')
app.include_router(study_abroad.router, prefix='/api')
app.include_router(university_admin.router, prefix='/api')
app.include_router(profile_data.router, prefix='/api')
app.include_router(content_admin.router, prefix='/api')
app.include_router(major_admin.router, prefix='/api')

@app.get('/api/health', tags=['运行状态'])
def health():
    from sqlalchemy import text
    with engine.connect() as connection:
        connection.execute(text('SELECT 1'))
    return {'status': 'ok', 'data_mode': 'simulated'}

# 单进程演示：如果前端已构建（frontend/dist 存在），后端直接托管静态页面；
# 这样演示/部署时只需启动后端一个进程，不需要 Node/Vite。API 路由先注册，优先级高于静态挂载。
_DIST = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'
if _DIST.is_dir():
    app.mount('/', StaticFiles(directory=str(_DIST), html=True), name='frontend')
