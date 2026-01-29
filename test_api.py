"""
전북대 LMS 크롤링 API 테스트 스크립트

사용법:
    python test_api.py
"""
import requests
import time

# API 서버 주소
BASE_URL = "http://localhost:8000"

# 전북대 계정 정보 (여기에 본인 정보 입력)
USERNAME = "202017448"  # 본인 학번
PASSWORD = "rudwo001219@"  # 본인 비밀번호


def print_section(title):
    """섹션 구분선 출력"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def login():
    """1단계: 로그인 시작"""
    print_section("1️⃣ 로그인 시작")
    
    url = f"{BASE_URL}/auth/login"
    data = {
        "username": USERNAME,
        "password": PASSWORD
    }
    
    print(f"🔐 로그인 요청 중... (학번: {USERNAME})")
    response = requests.post(url, json=data)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 응답: {result}")
        
        if result["status"] == "otp_required":
            print("\n📱 Google Authenticator 앱을 열어 OTP 코드를 확인하세요.")
            return result["session_id"]
        elif result["status"] == "success":
            print("✅ 로그인 성공! (OTP 없이)")
            return result["token"]
    else:
        print(f"❌ 로그인 실패: {response.text}")
        return None


def submit_otp(session_id):
    """2단계: OTP 제출"""
    print_section("2️⃣ OTP 인증")
    
    # 사용자로부터 OTP 입력받기
    otp_code = input("🔢 OTP 6자리 코드 입력: ").strip()
    
    url = f"{BASE_URL}/auth/submit-otp"
    data = {
        "session_id": session_id,
        "otp_code": otp_code
    }
    
    print("🔑 OTP 인증 중...")
    response = requests.post(url, json=data)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 응답: {result}")
        
        if result["status"] == "success":
            print("✅ OTP 인증 성공!")
            return result["token"]
    else:
        print(f"❌ OTP 인증 실패: {response.text}")
        return None


def get_courses(token):
    """3단계: 강의 목록 조회"""
    print_section("3️⃣ 강의 목록 크롤링")
    
    url = f"{BASE_URL}/courses/{USERNAME}"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    params = {
        "semester": "2025-2"  # 학기 변경 가능
    }
    
    print("📚 강의 목록 크롤링 중...")
    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code == 200:
        result = response.json()
        courses = result["courses"]
        
        print(f"\n✅ 총 {len(courses)}개 강의 발견!")
        print("\n강의 목록:")
        print("-" * 60)
        
        for idx, course in enumerate(courses, 1):
            print(f"\n{idx}. {course['name']}")
            print(f"   교수: {course['professor']}")
            print(f"   학기: {course['semester']}")
            print(f"   URL: {course['url']}")
            
            # 📋 각 강의의 상세 항목 출력
            items = course.get('items', [])
            if items:
                print(f"   📊 수집된 항목: {len(items)}개")
                
                # 항목 타입별로 분류
                reports = [i for i in items if i['item_type'] == 'report']
                notices = [i for i in items if i['item_type'] == 'notice']
                quizzes = [i for i in items if i['item_type'] == 'quiz']
                # 자료/출석은 일정관리 목적에서 제외
                
                # 날짜 포맷팅 헬퍼 함수
                def format_date(date_str):
                    """ISO 날짜를 간단한 형식으로 변환 (2025-12-23T23:59:00+09:00 → 12-23 23:59)"""
                    if not date_str or date_str == 'N/A':
                        return 'N/A'
                    try:
                        if 'T' in date_str:
                            date_part, time_part = date_str.split('T')
                            year, month, day = date_part.split('-')
                            hour, minute = time_part.split(':')[:2]
                            return f"{month}-{day} {hour}:{minute}"
                        else:
                            parts = date_str.split('-')
                            if len(parts) >= 3:
                                return f"{parts[1]}-{parts[2]}"
                            return date_str
                    except:
                        return date_str
                
                # 레포트 상세 출력
                if reports:
                    print(f"\n      📝 레포트 ({len(reports)}개)")
                    for r in reports:
                        due = format_date(r.get('due_at'))
                        start = format_date(r.get('start_at'))
                        status = r.get('submission_status', '')
                        progress = r.get('progress_status')
                        
                        # 상태 아이콘
                        if status == "submitted":
                            status_icon = "✅"
                            status_text = "제출완료"
                        elif status == "not_submitted":
                            status_icon = "⚠️"
                            status_text = "미제출"
                        elif status == "graded":
                            status_icon = "📊"
                            status_text = "채점완료"
                        else:
                            status_icon = "❓"
                            status_text = "알 수 없음"
                        
                        print(f"         {status_icon} {r['title']}")
                        if start and start != 'N/A':
                            print(f"            시작: {start}")
                        if due and due != 'N/A':
                            print(f"            마감: {due}")
                        print(f"            제출 상태: {status_text}")
                        progress = r.get('progress_status')
                        if progress:
                            print(f"            진행 여부: {progress}")
                
                # 공지 상세 출력
                if notices:
                    print(f"\n      📢 공지 ({len(notices)}개)")
                    for n in notices:
                        created = format_date(n.get('created_at'))
                        is_important = n.get('is_important', False)
                        importance = "🔴 중요" if is_important else ""
                        
                        print(f"         {importance} {n['title']}")
                        if created and created != 'N/A':
                            print(f"            작성일: {created}")
                        body = n.get('body')
                        if body:
                            # 너무 길어지지 않게 앞부분만 미리보기
                            preview = body.replace("\n", " ").strip()
                            if len(preview) > 120:
                                preview = preview[:120] + "..."
                            print(f"            내용: {preview}")
                
                # 퀴즈/시험 상세 출력
                if quizzes:
                    print(f"\n      📝 퀴즈/시험 ({len(quizzes)}개)")
                    for q in quizzes:
                        exam_type = q.get('exam_type', 'quiz')
                        type_text = "일반퀴즈" if exam_type == "quiz" else "복합퀴즈" if exam_type == "cbt" else "시험"
                        
                        print(f"         [{type_text}] {q['title']}")
                
            else:
                print(f"   ℹ️  상세 정보 없음")
        
        return courses
    else:
        print(f"❌ 크롤링 실패: {response.text}")
        return None


def check_status():
    """보너스: 로그인 상태 확인"""
    print_section("🔍 로그인 상태 확인")
    
    url = f"{BASE_URL}/auth/status/{USERNAME}"
    response = requests.get(url)
    
    if response.status_code == 200:
        result = response.json()
        print(f"상태: {result['message']}")
        print(f"쿠키 저장됨: {result['is_logged_in']}")
        return result['is_logged_in']
    else:
        print(f"❌ 상태 확인 실패: {response.text}")
        return False


def main():
    """메인 실행 함수"""
    print("\n" + "🎓" * 30)
    print("   전북대 LMS 크롤링 API 테스트")
    print("🎓" * 30)
    
    # 0. 로그인 상태 확인
    if check_status():
        print("\n✅ 이미 로그인되어 있습니다! 저장된 쿠키를 사용합니다.")
        token = f"token_{USERNAME}"
    else:
        # 1. 로그인
        result = login()
        if not result:
            print("\n❌ 로그인 실패. 프로그램을 종료합니다.")
            return
        
        # session_id면 OTP 필요, token이면 바로 성공
        if result.startswith("token_"):
            token = result
        else:
            # 2. OTP 제출
            session_id = result
            token = submit_otp(session_id)
            if not token:
                print("\n❌ OTP 인증 실패. 프로그램을 종료합니다.")
                return
    
    # 3. 강의 목록 크롤링
    time.sleep(1)
    courses = get_courses(token)
    
    if courses:
        print_section("✅ 크롤링 완료!")
        print(f"총 {len(courses)}개의 강의를 가져왔습니다.")
        print("\n💡 팁: 다음 실행부터는 쿠키가 저장되어 있어 OTP 없이 바로 크롤링됩니다!")
    else:
        print_section("❌ 크롤링 실패")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  사용자가 프로그램을 중단했습니다.")
    except Exception as e:
        print(f"\n\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
