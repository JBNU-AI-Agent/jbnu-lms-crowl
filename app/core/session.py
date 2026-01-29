"""
세션 및 쿠키 관리
"""
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List
from .config import COOKIES_DIR, COOKIE_MAX_AGE

class SessionManager:
    """세션 및 쿠키 관리 클래스"""
    
    def __init__(self):
        self.active_sessions: Dict[str, dict] = {}
    
    def create_session(self, username: str) -> str:
        """새 세션 생성"""
        session_id = str(uuid.uuid4())
        self.active_sessions[session_id] = {
            "username": username,
            "created_at": datetime.now(),
            "status": "pending"  # pending, otp_required, authenticated
        }
        return session_id
    
    def get_session(self, session_id: str) -> Optional[dict]:
        """세션 정보 조회"""
        return self.active_sessions.get(session_id)
    
    def update_session_status(self, session_id: str, status: str):
        """세션 상태 업데이트"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["status"] = status
    
    def delete_session(self, session_id: str):
        """세션 삭제"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
    
    def save_cookies(self, username: str, cookies: List[dict]):
        """쿠키를 파일로 저장"""
        cookie_file = COOKIES_DIR / f"{username}_cookies.json"
        cookie_data = {
            "username": username,
            "saved_at": datetime.now().isoformat(),
            "cookies": cookies
        }
        with open(cookie_file, "w", encoding="utf-8") as f:
            json.dump(cookie_data, f, indent=2, ensure_ascii=False)
        print(f"✓ 쿠키 저장 완료: {cookie_file}")
    
    def load_cookies(self, username: str) -> Optional[List[dict]]:
        """저장된 쿠키 로드"""
        cookie_file = COOKIES_DIR / f"{username}_cookies.json"
        
        if not cookie_file.exists():
            return None
        
        try:
            with open(cookie_file, "r", encoding="utf-8") as f:
                cookie_data = json.load(f)
            
            # 쿠키 만료 확인 (7일)
            saved_at = datetime.fromisoformat(cookie_data["saved_at"])
            if datetime.now() - saved_at > timedelta(seconds=COOKIE_MAX_AGE):
                print("⚠ 쿠키가 만료되었습니다.")
                self.delete_cookies(username)
                return None
            
            print(f"✓ 쿠키 로드 완료: {cookie_file}")
            return cookie_data["cookies"]
        
        except Exception as e:
            print(f"❌ 쿠키 로드 실패: {e}")
            return None
    
    def delete_cookies(self, username: str):
        """저장된 쿠키 삭제"""
        cookie_file = COOKIES_DIR / f"{username}_cookies.json"
        if cookie_file.exists():
            cookie_file.unlink()
            print(f"✓ 쿠키 삭제 완료: {cookie_file}")
    
    def is_logged_in(self, username: str) -> bool:
        """로그인 상태 확인 (쿠키 존재 여부)"""
        return self.load_cookies(username) is not None


# 전역 세션 매니저
session_manager = SessionManager()
