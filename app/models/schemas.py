from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class Attachment(BaseModel):
    filename: str
    download_url: str

class LMSItem(BaseModel):
    """LMS 항목 (레포트, 퀴즈, 공지, 자료, 출석 등)"""
    # 공통 필수 필드
    item_id: str
    course_id: str
    course_name: str
    item_type: str  # report, quiz, notice, material, attendance
    title: str
    url: str
    
    # 공통 선택 필드
    start_at: Optional[str] = None  # 시작일시 (ISO 8601)
    due_at: Optional[str] = None  # 마감일시 (ISO 8601)
    created_at: Optional[str] = None
    registered_at: Optional[str] = None  # 등록일
    instructor: Optional[str] = None
    status: Optional[str] = None
    
    # 레포트(report) 전용 필드
    submission_status: Optional[str] = None  # submitted, not_submitted, graded
    
    # 퀴즈/시험(quiz) 전용 필드
    exam_type: Optional[str] = None  # quiz, cbt
    
    # 공지(notice) 전용 필드
    is_important: Optional[bool] = False
    body: Optional[str] = None  # 공지 본문 (상세 페이지에서 추출)
    
    # 자료(material) 전용 필드
    material_type: Optional[str] = None  # video, document, live
    
    # 출석(attendance) 전용 필드
    attendance_status: Optional[str] = None  # present, absent, late

class Course(BaseModel):
    id: str
    name: str
    professor: str
    semester: str
    url: str
    items: List[LMSItem] = []

class CoursesResponse(BaseModel):
    courses: List[Course]

class LoginRequest(BaseModel):
    username: str
    password: str

class OTPRequest(BaseModel):
    session_id: str
    otp_code: str

class LoginResponse(BaseModel):
    status: str
    message: str
    session_id: Optional[str] = None
    token: Optional[str] = None

class OTPResponse(BaseModel):
    status: str
    message: str
    token: Optional[str] = None

class LogoutResponse(BaseModel):
    status: str
    message: str

class StatusResponse(BaseModel):
    is_logged_in: bool
    username: Optional[str] = None
    has_cookies: bool
    message: str
