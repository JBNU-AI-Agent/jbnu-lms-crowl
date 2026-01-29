from fastapi import APIRouter, HTTPException, Body
from app.models.schemas import (
    LoginRequest, OTPRequest, LoginResponse, OTPResponse, 
    LogoutResponse, StatusResponse
)
from app.core.browser import LMSBrowser
from app.core.session import session_manager
from typing import Dict
import uuid

router = APIRouter(prefix="/auth", tags=["인증"])

# 활성 세션 관리 (session_id -> {browser, username})
active_sessions: Dict[str, dict] = {}

@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest):
    """로그인 시작 (아이디/비밀번호)"""
    try:
        if session_manager.is_logged_in(request.username):
            return LoginResponse(
                status="success",
                message="이미 로그인되어 있습니다",
                token=f"token_{request.username}"
            )
        
        browser = LMSBrowser()
        browser.start()
        
        result = browser.login_start(request.username, request.password)
        
        if result["status"] == "otp_required":
            session_id = str(uuid.uuid4())
            # 중요: 브라우저 인스턴스와 유저네임을 세션에 함께 저장
            active_sessions[session_id] = {
                "browser": browser,
                "username": request.username
            }
            return LoginResponse(
                status="otp_required",
                message="OTP 입력이 필요합니다",
                session_id=session_id
            )
        elif result["status"] == "success":
            browser.close()
            return LoginResponse(
                status="success",
                message="로그인 성공",
                token=f"token_{request.username}"
            )
        else:
            browser.close()
            return LoginResponse(
                status="error",
                message=result["message"]
            )
            
    except Exception as e:
        if 'browser' in locals():
            browser.close()
        raise HTTPException(status_code=500, detail=f"로그인 중 오류 발생: {str(e)}")

@router.post("/submit-otp", response_model=OTPResponse)
def submit_otp(request: OTPRequest):
    """OTP 인증 완료"""
    session_data = active_sessions.get(request.session_id)
    if not session_data:
        raise HTTPException(status_code=400, detail="유효하지 않은 세션 ID입니다")
    
    browser = session_data["browser"]
    username = session_data["username"]
    
    try:
        # 정확한 유저네임을 전달하여 쿠키 저장
        result = browser.submit_otp(username, request.otp_code)
        
        if result["status"] == "success":
            browser.close()
            if request.session_id in active_sessions:
                del active_sessions[request.session_id]
            
            return OTPResponse(
                status="success",
                message="로그인 성공",
                token=f"token_{username}"
            )
        else:
            return OTPResponse(
                status="error",
                message=result["message"]
            )
            
    except Exception as e:
        browser.close()
        if request.session_id in active_sessions:
            del active_sessions[request.session_id]
        raise HTTPException(status_code=500, detail=f"OTP 인증 중 오류 발생: {str(e)}")

@router.get("/status/{username}", response_model=StatusResponse)
def get_status(username: str):
    """로그인 상태 확인"""
    try:
        is_logged_in = session_manager.is_logged_in(username)
        return StatusResponse(
            is_logged_in=is_logged_in,
            username=username if is_logged_in else None,
            has_cookies=is_logged_in,
            message="로그인됨" if is_logged_in else "로그인 필요"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"상태 확인 중 오류 발생: {str(e)}")

@router.post("/logout/{username}", response_model=LogoutResponse)
def logout(username: str):
    """로그아웃 (쿠키 삭제)"""
    session_manager.delete_cookies(username)
    return LogoutResponse(status="success", message="로그아웃 되었습니다")
