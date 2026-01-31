"""
크롤링 API 엔드포인트
"""
from fastapi import APIRouter, HTTPException, Header
from typing import Optional
from app.models.schemas import CoursesResponse, Course
from app.core.browser import LMSBrowser
from app.core.session import session_manager
from app.core.config import DEFAULT_SEMESTER

router = APIRouter(prefix="/courses", tags=["크롤링"])


@router.get("/{username}", response_model=CoursesResponse)
def get_courses(
    username: str,
    semester: Optional[str] = DEFAULT_SEMESTER,
    authorization: Optional[str] = Header(None)
):
    """
    강의 목록 조회
    
    - 저장된 쿠키로 로그인 후 강의 목록 크롤링
    - Header에 'Authorization: Bearer token_xxx' 형식으로 토큰 전달
    """
    browser = None
    try:
        # 토큰 확인 (간단한 검증)
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="인증 토큰이 필요합니다")
        
        token = authorization.replace("Bearer ", "")
        expected_token = f"token_{username}"
        
        if token != expected_token:
            raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다")
        
        # 로그인 상태 확인
        if not session_manager.is_logged_in(username):
            raise HTTPException(
                status_code=401, 
                detail="로그인이 필요합니다. /auth/login 엔드포인트를 먼저 호출하세요."
            )
        
        # 브라우저 시작
        browser = LMSBrowser()
        browser.start()
        
        # 쿠키로 로그인
        login_success = browser.login_with_cookies(username)
        if not login_success:
            browser.close()
            raise HTTPException(
                status_code=401,
                detail="쿠키가 만료되었습니다. 다시 로그인해주세요."
            )
        
        # 1. 강의 목록 크롤링
        base_courses = browser.get_courses(username, semester)
        
        # 2. 각 강의별 상세 항목(과제, 공지 등) 수집
        detailed_courses = []
        for course_data in base_courses:
            # course_data['url']에서 course_id 추출
            # 패턴 1: javascript:selectGroup(83660,...) -> 83660
            # 패턴 2: /group/12345/ -> 12345
            import re
            
            # 먼저 JavaScript 패턴 시도
            match = re.search(r'selectGroup\((\d+)', course_data['url'])
            if not match:
                # JavaScript 패턴이 없으면 일반 URL 패턴 시도
                match = re.search(r'/group/(\d+)', course_data['url'])
            
            if match:
                course_id = match.group(1)
                course_data['id'] = course_id
                print(f"🔍 {course_data['name']} (ID: {course_id}) 상세 정보 수집 중...")
                
                # 상세 항목 수집
                items = browser.get_course_items(course_id, course_data['name'])
                
                course_data['items'] = items
                detailed_courses.append(course_data)
            else:
                course_data['id'] = course_data.get('id', '')
                print(f"⚠️ {course_data['name']} - course_id 추출 실패 (URL: {course_data['url']})")
                course_data['items'] = []
                detailed_courses.append(course_data)
        
        # 브라우저 종료
        browser.close()
        
        # MongoDB Cloud에 저장 (MONGO_URI 설정 시)
        try:
            from app.services.persist import save_crawled_items
            n = save_crawled_items(username, detailed_courses)
            if n == 0:
                import os
                if not os.getenv("MONGO_URI"):
                    print("⚠️ MONGO_URI가 비어 있어 DB에 저장하지 않았습니다. .env 확인 후 서버를 재시작하세요.")
        except Exception as e:
            import traceback
            print(f"⚠️ MongoDB 저장 실패: {e}")
            traceback.print_exc()
        
        return CoursesResponse(courses=detailed_courses)
    
    except HTTPException:
        raise
    except Exception as e:
        if browser:
            browser.close()
        raise HTTPException(status_code=500, detail=f"크롤링 중 오류 발생: {str(e)}")


@router.get("/{username}/page-html")
def get_page_html(
    username: str,
    authorization: Optional[str] = Header(None)
):
    """
    현재 페이지 HTML 조회 (디버깅용)
    
    - 로그인 후 현재 페이지의 HTML을 반환
    """
    browser = None
    try:
        # 토큰 확인
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="인증 토큰이 필요합니다")
        
        token = authorization.replace("Bearer ", "")
        expected_token = f"token_{username}"
        
        if token != expected_token:
            raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다")
        
        # 로그인 상태 확인
        if not session_manager.is_logged_in(username):
            raise HTTPException(status_code=401, detail="로그인이 필요합니다")
        
        # 브라우저 시작
        browser = LMSBrowser()
        browser.start()
        
        # 쿠키로 로그인
        login_success = browser.login_with_cookies(username)
        if not login_success:
            browser.close()
            raise HTTPException(status_code=401, detail="쿠키가 만료되었습니다")
        
        # HTML 가져오기
        html = browser.get_page_html()
        
        # 브라우저 종료
        browser.close()
        
        return {
            "username": username,
            "html": html
        }
    
    except HTTPException:
        raise
    except Exception as e:
        if browser:
            browser.close()
        raise HTTPException(status_code=500, detail=f"HTML 조회 중 오류 발생: {str(e)}")
