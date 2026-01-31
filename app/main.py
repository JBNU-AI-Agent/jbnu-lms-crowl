"""
FastAPI 메인 애플리케이션
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .env 로드 (프로젝트 루트 + 현재 디렉터리)
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")
load_dotenv(".env")  # cwd 기준 fallback

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, crawler

# FastAPI 앱 생성
app = FastAPI(
    title="JBNU LMS Crawler API",
    description="전북대학교 스마트학습관리시스템(ieLMS) 크롤링 API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인만 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(auth.router)
app.include_router(crawler.router)


@app.get("/")
def root():
    """루트 엔드포인트"""
    return {
        "message": "JBNU LMS Crawler API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "auth": {
                "login": "POST /auth/login",
                "submit_otp": "POST /auth/submit-otp",
                "logout": "DELETE /auth/logout/{username}",
                "status": "GET /auth/status/{username}"
            },
            "courses": {
                "get_courses": "GET /courses/{username}",
                "get_page_html": "GET /courses/{username}/page-html"
            }
        }
    }


@app.get("/health")
def health_check():
    """헬스 체크"""
    return {"status": "healthy"}


# 서버 시작 시 실행
@app.on_event("startup")
def startup_event():
    """서버 시작 시 초기화"""
    mongo_uri = os.getenv("MONGO_URI", "")
    mongo_ok = "설정됨 (DB 저장 활성화)" if mongo_uri else "없음 (DB 저장 비활성화)"
    print("=" * 60)
    print("JBNU LMS Crawler API 서버 시작")
    print("=" * 60)
    print(f"🗄️  MongoDB: {mongo_ok}")
    print("📚 API 문서: http://localhost:8000/docs")
    print("🔐 인증 API: http://localhost:8000/auth")
    print("📖 크롤링 API: http://localhost:8000/courses")
    print("=" * 60)


# 서버 종료 시 실행
@app.on_event("shutdown")
def shutdown_event():
    """서버 종료 시 정리"""
    print("\n서버를 종료합니다...")
    
    # 활성 브라우저 세션 정리
    from app.api.auth import active_browsers
    for session_id, browser in active_browsers.items():
        browser.close()
    active_browsers.clear()
    
    print("✓ 정리 완료")
