"""
설정 및 상수 관리
"""
import os
from pathlib import Path

# 프로젝트 루트 디렉토리
BASE_DIR = Path(__file__).parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
COOKIES_DIR = STORAGE_DIR / "cookies"

# 디렉토리 자동 생성
COOKIES_DIR.mkdir(parents=True, exist_ok=True)

# 전북대 LMS URL
LMS_BASE_URL = "https://ieilms.jbnu.ac.kr"
LMS_LOGIN_URL = f"{LMS_BASE_URL}/"
LMS_MYPAGE_URL = f"{LMS_BASE_URL}/mypage/group/"

# 브라우저 설정
BROWSER_HEADLESS = False  # True로 설정하면 브라우저가 숨겨짐
BROWSER_TIMEOUT = 30  # 30초

# 세션 설정
SESSION_TIMEOUT = 3600  # 1시간
COOKIE_MAX_AGE = 7 * 24 * 3600  # 7일

# 로그인 요소 선택자
SELECTORS = {
    "login": {
        "id_input": "#id",
        "password_input": "#passwd",
        "submit_button": "input[type='submit'].loginBtn"
    },
    "otp": {
        "otp_input": "#googleOTP",
        "auth_button": ".auth-button"
    },
    "semester": {
        "select_box": "select[name='selectSemester']",
        "course_list": ".course-item"  # 실제 선택자는 페이지 확인 후 수정 필요
    }
}

# 학기 코드 (전북대 LMS 기준)
SEMESTERS = {
    "2025-1": "202501",
    "2025-2": "202502",
    "2024-1": "202401",
    "2024-2": "202402",
}

# 기본 학기 (수정 가능)
DEFAULT_SEMESTER = "2025-2"
