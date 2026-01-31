"""
Selenium 기반 브라우저 자동화
"""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from typing import Optional, List
import time
import os
import platform
import re
from urllib.parse import urljoin
from .config import (
    LMS_BASE_URL,
    LMS_LOGIN_URL, 
    LMS_MYPAGE_URL,
    BROWSER_HEADLESS, 
    BROWSER_TIMEOUT,
    SELECTORS,
    DEFAULT_SEMESTER
)
from .session import session_manager

class LMSBrowser:
    """전북대 LMS 브라우저 자동화 클래스"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
    
    def _find_chrome_path(self) -> Optional[str]:
        """플랫폼별 Chrome 경로 자동 감지"""
        system = platform.system()
        chrome_paths = []
        
        if system == 'Darwin':  # macOS
            chrome_paths = [
                '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                '/Applications/Google Chrome 2.app/Contents/MacOS/Google Chrome',
                '/Applications/Chromium.app/Contents/MacOS/Chromium',
                os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                '/Applications/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
            ]
        elif system == 'Linux':
            chrome_paths = [
                '/usr/bin/google-chrome',
                '/usr/bin/chromium-browser',
                '/usr/bin/chromium',
            ]
        elif system == 'Windows':
            chrome_paths = [
                'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
                'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
                os.path.expanduser('~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe'),
            ]
        
        # 존재하는 첫 번째 경로 반환
        for path in chrome_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def start(self):
        """브라우저 시작 (remote-debugging-port 추가)"""
        from selenium.webdriver.chrome.service import Service
        
        chrome_options = Options()
        
        # 필수 옵션
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--remote-debugging-port=9222')  # 🔥 중요!
        
        # Chrome binary 자동 감지
        chrome_path = self._find_chrome_path()
        if chrome_path:
            chrome_options.binary_location = chrome_path
            print(f"✓ Chrome 경로 자동 감지: {chrome_path}")
        else:
            print("⚠ Chrome 경로를 찾을 수 없습니다. 시스템 기본값 사용")
        
        # ChromeDriver 경로 (플랫폼별 확장자 처리)
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        chromedriver_name = 'chromedriver.exe' if platform.system() == 'Windows' else 'chromedriver'
        chromedriver_path = os.path.join(project_root, 'drivers', chromedriver_name)
        
        print(f"✓ ChromeDriver 경로: {chromedriver_path}")
        
        try:
            service = Service(executable_path=chromedriver_path)
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, BROWSER_TIMEOUT)
            print("✓ 브라우저 시작 완료")
        except Exception as e:
            print(f"❌ Chrome 시작 실패: {e}")
            if platform.system() == 'Windows':
                print("\n💡 Windows 문제 해결:")
                print("1. ChromeDriver가 PATH에 있는지 확인하세요")
                print("2. 또는 drivers/chromedriver.exe 파일이 존재하는지 확인하세요")
                print("3. ChromeDriver 버전이 Chrome 버전과 일치하는지 확인하세요")
            raise
    
    def close(self):
        """브라우저 종료"""
        if self.driver:
            self.driver.quit()
        print("✓ 브라우저 종료 완료")
    
    def login_with_cookies(self, username: str) -> bool:
        """저장된 쿠키로 로그인 시도"""
        cookies = session_manager.load_cookies(username)
        if not cookies:
            return False
        
        try:
            # 먼저 홈페이지로 이동 (알림 없음)
            self.driver.get(LMS_BASE_URL)
            time.sleep(1)
            
            # Alert 처리 (혹시 있을 경우)
            try:
                alert = self.driver.switch_to.alert
                alert.accept()
                print("✓ Alert 처리 완료")
            except:
                pass
            
            # 쿠키 추가
            for cookie in cookies:
                # Selenium 쿠키 형식에 맞게 조정
                cookie_dict = {
                    'name': cookie['name'],
                    'value': cookie['value'],
                    'domain': cookie.get('domain', '.jbnu.ac.kr'),
                }
                if 'path' in cookie:
                    cookie_dict['path'] = cookie['path']
                if 'secure' in cookie:
                    cookie_dict['secure'] = cookie['secure']
                
                try:
                    self.driver.add_cookie(cookie_dict)
                except Exception as e:
                    print(f"쿠키 추가 실패: {e}")
            
            # 쿠키 적용 후 마이페이지로 이동
            self.driver.get(LMS_MYPAGE_URL)
            time.sleep(2)
            
            # Alert 처리 (쿠키 만료 시)
            try:
                alert = self.driver.switch_to.alert
                alert_text = alert.text
                print(f"⚠️  Alert 감지: {alert_text}")
                alert.accept()
                # 쿠키 만료됨
                session_manager.delete_cookies(username)
                return False
            except:
                pass
            
            # 로그인 페이지로 리다이렉트되지 않았는지 확인
            current_url = self.driver.current_url
            if "login" not in current_url.lower():
                print("✓ 쿠키 로그인 성공")
                return True
            else:
                print("⚠ 쿠키가 유효하지 않음")
                session_manager.delete_cookies(username)
                return False
        except Exception as e:
            print(f"❌ 쿠키 로그인 실패: {e}")
            return False
    
    def login_start(self, username: str, password: str) -> dict:
        """로그인 시작 (아이디/비밀번호 입력)"""
        try:
            # 로그인 페이지로 이동
            self.driver.get(LMS_LOGIN_URL)
            time.sleep(3)
            
            print(f"✓ 현재 페이지 URL: {self.driver.current_url}")
            print(f"✓ 페이지 제목: {self.driver.title}")
            
            # 아이디 입력 (JavaScript 사용)
            id_input = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["login"]["id_input"])))
            
            # 방법 1: JavaScript로 직접 값 설정
            self.driver.execute_script(
                "arguments[0].value = arguments[1];", 
                id_input, 
                username
            )
            print(f"✓ 아이디 입력 (JS): {username}")
            
            # 입력된 값 확인
            entered_id = id_input.get_attribute('value')
            print(f"  확인: {entered_id}")
            
            time.sleep(0.5)
            
            # 비밀번호 입력 (JavaScript 사용)
            pw_input = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["login"]["password_input"])))
            
            # JavaScript로 직접 값 설정
            self.driver.execute_script(
                "arguments[0].value = arguments[1];", 
                pw_input, 
                password
            )
            print(f"✓ 비밀번호 입력 완료 (JS)")
            
            # 입력된 비밀번호 길이 확인
            entered_pw = pw_input.get_attribute('value')
            print(f"  비밀번호 길이: {len(entered_pw)} 글자 (예상: {len(password)} 글자)")
            
            if len(entered_pw) != len(password):
                print("  ⚠️  비밀번호 길이가 맞지 않습니다!")
            else:
                print("  ✅ 비밀번호 길이 일치!")
            
            time.sleep(0.5)
            
            # 로그인 버튼 클릭
            login_button = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["login"]["submit_button"])))
            login_button.click()
            print("✓ 로그인 버튼 클릭")
            
            # Alert 확인 (비밀번호 오류 등)
            time.sleep(2)
            try:
                alert = self.driver.switch_to.alert
                alert_text = alert.text
                print(f"⚠️  Alert 감지: {alert_text}")
                alert.accept()
                return {
                    "status": "error",
                    "message": f"로그인 실패: {alert_text}"
                }
            except:
                # Alert 없음 - 정상 진행
                print("✓ Alert 없음 - 정상 진행")
                pass
            
            # 페이지 전환 대기
            time.sleep(5)
            
            # 현재 URL 확인
            current_url = self.driver.current_url
            print(f"✓ 로그인 후 URL: {current_url}")
            
            # OTP 입력창이 있는지 확인 (여러 방법 시도)
            otp_found = False
            
            # 방법 1: ID로 찾기
            try:
                otp_input = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["otp"]["otp_input"])
                if otp_input.is_displayed():
                    otp_found = True
                    print("→ OTP 입력창 발견 (ID)")
            except:
                pass
            
            # 방법 2: 페이지 소스에서 "otp" 문자열 찾기
            if not otp_found:
                page_source = self.driver.page_source.lower()
                if "otp" in page_source or "googleotp" in page_source or "google otp" in page_source:
                    otp_found = True
                    print("→ OTP 페이지 감지 (페이지 소스)")
            
            # 방법 3: URL에 otp 포함 확인
            if not otp_found and "otp" in current_url.lower():
                otp_found = True
                print("→ OTP 페이지 감지 (URL)")
            
            if otp_found:
                print("✅ OTP 입력 필요!")
                return {
                    "status": "otp_required",
                    "message": "OTP 입력이 필요합니다"
                }
            else:
                # OTP 없이 로그인 완료된 경우
                print("✅ OTP 없이 로그인 완료")
                self._save_cookies_after_login(username)
                return {
                    "status": "success",
                    "message": "로그인 성공"
                }
        
        except Exception as e:
            print(f"❌ 로그인 실패: {e}")
            return {
                "status": "error",
                "message": f"로그인 중 오류 발생: {str(e)}"
            }
    
    def submit_otp(self, username: str, otp_code: str) -> dict:
        """OTP 코드 제출"""
        try:
            # OTP 입력
            otp_input = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["otp"]["otp_input"])))
            otp_input.clear()
            otp_input.send_keys(otp_code)
            print(f"✓ OTP 입력: {otp_code}")
            
            # 인증하기 버튼 클릭
            auth_buttons = self.driver.find_elements(By.CSS_SELECTOR, SELECTORS["otp"]["auth_button"])
            if auth_buttons:
                auth_buttons[0].click()
                print("✓ 인증하기 버튼 클릭")
            else:
                return {
                    "status": "error",
                    "message": "인증하기 버튼을 찾을 수 없습니다"
                }
            
            # 로그인 완료 대기
            time.sleep(3)
            
            # 로그인 성공 확인
            current_url = self.driver.current_url
            if "login" not in current_url.lower():
                self._save_cookies_after_login(username)
                return {
                    "status": "success",
                    "message": "로그인 성공"
                }
            else:
                return {
                    "status": "error",
                    "message": "OTP 인증 실패. 코드를 확인해주세요."
                }
        
        except Exception as e:
            print(f"❌ OTP 제출 실패: {e}")
            return {
                "status": "error",
                "message": f"OTP 인증 중 오류 발생: {str(e)}"
            }
    
    def _save_cookies_after_login(self, username: str):
        """로그인 후 쿠키 저장"""
        cookies = self.driver.get_cookies()
        session_manager.save_cookies(username, cookies)
    
    def get_courses(self, username: str, semester: str = DEFAULT_SEMESTER) -> List[dict]:
        """강의 목록 크롤링 - 모든 학기 (페이지네이션 처리)"""
        try:
            # 마이페이지로 이동
            self.driver.get(LMS_MYPAGE_URL)
            print("✓ 마이페이지 로드 시작")
            time.sleep(5)
            
            # 🔥 중요: pageLoad() 함수로 "모든 학기" 로드
            print("\n🔍 pageLoad('') 함수로 모든 학기 로드 시도...")
            try:
                self.driver.execute_script("if(typeof pageLoad === 'function') { pageLoad(''); }")
                print("⏳ 모든 학기 강의 목록 로딩 대기 (10초)...")
                time.sleep(10)
            except Exception as e:
                print(f"⚠️ pageLoad 호출 실패: {e}")

            # 전체 강의 목록 저장용
            all_courses = []
            
            # 페이지네이션 처리: 1, 2, 3 페이지 순회
            for page_num in range(1, 4):  # 1, 2, 3 페이지
                print(f"\n📄 페이지 {page_num} 크롤링 중...")
                
                # 페이지 로드 (1페이지는 이미 로드됨)
                if page_num > 1:
                    try:
                        self.driver.execute_script(f"myGroupList_load({page_num});")
                        print(f"✓ myGroupList_load({page_num}) 호출")
                        time.sleep(5)  # 페이지 로딩 대기
                    except Exception as e:
                        print(f"⚠️ 페이지 {page_num} 로드 실패: {e}")
                        break
                
                # 현재 페이지에서 강의 수집
                courses_data = self.driver.execute_script("""
                    var courses = [];
                    var processedNames = new Set();
                    var elements = document.querySelectorAll('div, li, td');
                    
                    elements.forEach(function(el) {
                        var text = el.innerText || "";
                        if (text.includes('학기') && text.includes('분반')) {
                            if (el.children.length > 15) return;
                            
                            var lines = text.split('\\n').map(function(s) { return s.trim(); }).filter(function(s) { return s.length > 0; });
                            var courseName = "";
                            var professor = "교수명 없음";
                            
                            for(var i=0; i<lines.length; i++) {
                                if (lines[i].includes('학기') && lines[i].includes('분반')) {
                                    courseName = lines[i];
                                    if (i + 1 < lines.length && lines[i+1].length > 1 && lines[i+1].length < 10) {
                                        professor = lines[i+1];
                                    }
                                    break;
                                }
                            }
                            
                            if (courseName && !processedNames.has(courseName)) {
                                var link = el.querySelector('a');
                                var url = link ? link.getAttribute('href') : "";
                                
                                courses.push({
                                    name: courseName,
                                    professor: professor,
                                    url: url
                                });
                                processedNames.add(courseName);
                            }
                        }
                    });
                    return courses;
                """)
                
                print(f"  → 페이지 {page_num}에서 {len(courses_data)}개 강의 발견")
                all_courses.extend(courses_data)
            
            # 결과 정리
            courses = []
            for idx, course_info in enumerate(all_courses):
                course_data = {
                    "id": f"course_{idx+1:03d}",
                    "name": course_info.get("name", ""),
                    "professor": course_info.get("professor", "교수명 없음"),
                    "url": course_info.get("url", ""),
                    "semester": "전체",
                    "items": []
                }
                courses.append(course_data)
                print(f"  [{idx+1}] {course_data['name']} - {course_data['professor']}")
            
            print(f"\n✅ 전체 {len(courses)}개 강의 크롤링 완료 (3페이지)")
            return courses
        
        except Exception as e:
            print(f"❌ 강의 목록 크롤링 실패: {e}")
            raise
    
    def get_page_html(self) -> str:
        """현재 페이지 HTML 반환 (디버깅용)"""
        return self.driver.page_source

    def get_course_items(self, course_id: str, course_name: str) -> List[dict]:
        """특정 과목의 모든 일정/공지/과제/퀴즈/강의/출석 수집"""
        items = []
        
        # 1. 레포트 수집
        try:
            reports = self._crawl_assignments(course_id, course_name)
            items.extend(reports)
            print(f"  ✓ 레포트: {len(reports)}개")
        except Exception as e:
            print(f"  ⚠️ 레포트 크롤링 실패: {e}")
            
        # 2. 공지사항 수집
        try:
            notices = self._crawl_notices(course_id, course_name)
            items.extend(notices)
            print(f"  ✓ 공지: {len(notices)}개")
        except Exception as e:
            print(f"  ⚠️ 공지사항 크롤링 실패: {e}")
            
        # 3. 퀴즈/시험 수집
        try:
            quizzes = self._crawl_quizzes(course_id, course_name)
            items.extend(quizzes)
            print(f"  ✓ 퀴즈/시험: {len(quizzes)}개")
        except Exception as e:
            print(f"  ⚠️ 퀴즈 크롤링 실패: {e}")
            
        return items

    def _parse_lms_datetime(self, date_str: str) -> str:
        """LMS 날짜 형식을 ISO 8601로 변환"""
        try:
            # "25-12-10 15:05" → "2025-12-10T15:05:00+09:00"
            if not date_str or date_str == "":
                return None
            
            # 시간까지 있는 경우
            if " " in date_str:
                date_part, time_part = date_str.split(" ", 1)
                year, month, day = date_part.split("-")
                
                # 2자리 연도를 4자리로 변환 (25 → 2025)
                if len(year) == 2:
                    year = f"20{year}"
                
                return f"{year}-{month}-{day}T{time_part}:00+09:00"
            else:
                # 날짜만 있는 경우
                year, month, day = date_str.split("-")
                if len(year) == 2:
                    year = f"20{year}"
                return f"{year}-{month}-{day}T00:00:00+09:00"
        except:
            return None

    def _clean_notice_body(self, body_text: str) -> str:
        """공지 본문만 남김. 메뉴·breadcrumb·메타(제목/파일/조회수/작성자/작성일) 줄은 전부 제거."""
        if not body_text or not body_text.strip():
            return body_text or ""
        s = body_text.strip()

        # 0) 본문은 "작성일 :" / "작성자 :" 뒤에 오는 경우가 많음 → 그 뒤만 사용
        for marker in ["작성일 :", "작성일:", "작성자 :", "작성자:"]:
            if marker in s:
                parts = s.split(marker, 1)
                if len(parts) == 2:
                    after_meta = parts[1].strip()
                    lines_after = after_meta.split("\n")
                    start = 0
                    if lines_after and re.match(r"^\d{4}-\d{2}-\d{2}", lines_after[0].strip()):
                        start = 1
                    body_candidate = "\n".join(lines_after[start:]).strip()
                    if len(body_candidate) > 20:
                        s = body_candidate
                        break
                break

        # 1) "제목 : [본문] 파일 : ..." 형태일 때: 제목~파일 앞까지만 (작성일 뒤 본문이 없을 때)
        if "제목" in s and "파일" in s and "작성일" not in s[:50]:
            try:
                if "제목 :" in s:
                    after_title = s.split("제목 :", 1)[1].strip()
                elif "제목:" in s:
                    after_title = s.split("제목:", 1)[1].strip()
                else:
                    after_title = s
                for sep in ["파일 :", "파일:"]:
                    if sep in after_title:
                        after_title = after_title.split(sep, 1)[0].strip()
                        break
                for cut in ["조회수 :", "조회수:", "작성자 :", "작성자:", "작성일 :", "작성일:"]:
                    if cut in after_title:
                        after_title = after_title.split(cut, 1)[0].strip()
                if after_title and len(after_title) > 15:
                    s = after_title
            except Exception:
                pass

        # 2) "OOOO학기 ... 강의 공지사항 제목 :" 같은 prefix 제거
        if "강의 첫 화면" in s or "강의 공지사항" in s:
            for marker in ["강의 공지사항 제목 :", "강의 공지사항 제목:"]:
                if marker in s:
                    parts = s.split(marker, 1)
                    if len(parts) == 2 and parts[1].strip():
                        s = parts[1].strip()
                    break

        # 3) "더보기 ∨" 뒤만
        if "더보기 ∨" in s or "더보기∨" in s:
            for sep in ["더보기 ∨ ", "더보기 ∨", "더보기∨ "]:
                if sep in s:
                    parts = s.split(sep, 1)
                    if len(parts) == 2 and len(parts[1].strip()) > 10:
                        s = parts[1].strip()
                    break

        # 4) 줄 단위: 메뉴·breadcrumb·메타 줄은 전부 제거 (본문만 남김)
        menu_breadcrumb_patterns = [
            "|마이페이지", "|쪽지", "|메모", "|로그아웃", "|English",
            "|고객센터", "|사이트맵", "앱 다운로드", "내 강의", "강의 대화",
            "주차별강의", "공지사항 더보기", "강의 첫 화면", "강의  공지사항", "공지사항 |",
            "강의 공지사항 제목", "강의 공지사항 공지사항",
        ]
        lines = s.split("\n")
        cleaned = []
        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue
            # 메뉴/브레드크럼 포함한 줄은 길이 상관없이 제거
            if any(p in line_stripped for p in menu_breadcrumb_patterns):
                continue
            if "|마이페이지" in line_stripped or "|쪽지" in line_stripped:
                continue
            # 메타 라벨만 있는 줄 제거 (제목 :, 파일 :, 조회수 :, 작성자 :, 작성일 :)
            if re.match(r"^(제목|파일|조회수|작성자|작성일)\s*:\s*", line_stripped):
                continue
            # "OO학기 OOO(분반)" 같은 breadcrumb 한 줄 제거
            if re.match(r"^\d{4}-\d학기\s+.+\(\d*분반", line_stripped) and len(line_stripped) < 80:
                continue
            cleaned.append(line_stripped)
        result = "\n".join(cleaned).strip()

        # 5) 파일명만 있으면 본문으로 쓰지 않음
        if result and len(result) < 80 and re.search(r"\.(pdf|hwp|docx?|xlsx?|zip)$", result, re.I):
            return ""
        return result if result else s

    def _crawl_assignments(self, course_id: str, course_name: str) -> List[dict]:
        """레포트 목록 크롤링 (자동 페이지네이션)"""
        url = f"https://ieilms.jbnu.ac.kr/paper/paperList.jsp?group_id={course_id}"
        self.driver.get(url)
        time.sleep(3)
        
        items = []
        page_num = 1
        
        while True:
            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .board_list tr, .list tr")
                current_count = len(items)
                
                for idx, row in enumerate(rows):
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        if len(cols) < 4: continue  # 최소 4개 컬럼 필요
                        
                        # 제목 추출
                        title_elem = None
                        for col in cols:
                            links = col.find_elements(By.TAG_NAME, "a")
                            if links:
                                title_elem = links[0]
                                break
                        
                        if not title_elem:
                            continue
                        
                        title = title_elem.text.strip()
                        title_attr = (title_elem.get_attribute("title") or "").strip()
                        if title_attr and len(title_attr) > len(title):
                            title = title_attr
                        if not title or title == "" or len(title) < 2:
                            continue
                        
                        # ✅ 불필요한 제목 필터링
                        skip_keywords = ["이용약관", "개인정보", "저작권", "공지사항", "전체보기", "목록"]
                        if any(kw in title for kw in skip_keywords):
                            continue
                        
                        link = title_elem.get_attribute("href")
                        
                        # ✅ 링크가 없거나 유효하지 않으면 스킵
                        if not link or link == "#" or "javascript:void" in link:
                            continue
                        
                        # 컬럼별 데이터 추출 (제목, 제출기간, 제출여부, 진행여부)
                        # 실제 테이블 구조: [제목, 제출 기간, 제출 여부, 진행 여부]
                        col_texts = [col.text.strip() for col in cols]
                        
                        # 제출 기간 파싱 (예: "25-12-10 15:05 ~ 25-12-23 23:59")
                        # 실제 테이블 구조: [번호, 제목, 제출기간, 제출여부, 진행여부, 등록일]
                        # → 제출기간은 3번째 컬럼 (인덱스 2)
                        start_at = None
                        due_at = None
                        if len(cols) > 2:
                            period_text = cols[2].text.strip()
                            if "~" in period_text:
                                parts = period_text.split("~")
                                if len(parts) == 2:
                                    start_at = self._parse_lms_datetime(parts[0].strip())
                                    due_at = self._parse_lms_datetime(parts[1].strip())
                        
                        # 제출 여부 ("제출", "미제출", "채점완료" 등)
                        # 과목마다 컬럼 인덱스가 다를 수 있어서, 특정 인덱스(2)에만 의존하지 않고
                        # 모든 컬럼에서 "제출/미제출/채점/완료" 키워드를 가지는 셀을 찾아서 사용한다.
                        submission_status = "unknown"
                        status_text = ""
                        # 모든 컬럼을 훑으면서 "제출/미제출/채점/완료"가 들어있는 셀을 찾는다.
                        for status_col in cols:
                            try:
                                cell_text = (status_col.text or "").strip()
                                if not cell_text:
                                    try:
                                        cell_text = (status_col.get_attribute("innerText") or "").strip()
                                    except:
                                        cell_text = ""
                                if not cell_text:
                                    try:
                                        cell_text = (status_col.get_attribute("textContent") or "").strip()
                                    except:
                                        cell_text = ""
                                if any(k in cell_text for k in ["제출", "미제출", "채점", "완료"]):
                                    status_text = cell_text
                                    break
                            except:
                                continue

                        # 상태 판별
                        if "미제출" in status_text:
                            submission_status = "not_submitted"
                        elif "제출" in status_text and "미제출" not in status_text:
                            submission_status = "submitted"
                        elif "채점" in status_text or "완료" in status_text:
                            submission_status = "graded"
                        
                        # 진행 여부 (4번째 컬럼, 인덱스 3) - "진행중", "종료" 등
                        progress_status = None
                        if len(cols) > 3:
                            progress_text = cols[3].text.strip()
                            if progress_text:
                                progress_status = progress_text
                        
                        items.append({
                            "item_id": f"{course_id}_report_{len(items)}",
                            "course_id": course_id,
                            "course_name": course_name,
                            "item_type": "report",
                            "title": title,
                            "start_at": start_at,
                            "due_at": due_at,
                            "submission_status": submission_status,
                            "progress_status": progress_status,  # 진행 여부 (진행중/종료)
                            "url": link if link else url
                        })
                    except Exception as e:
                        continue
                
                # 페이지네이션
                try:
                    next_page = page_num + 1
                    next_links = self.driver.find_elements(By.XPATH, f"//a[contains(text(), '{next_page}')]")
                    
                    if not next_links:
                        next_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), '다음') or contains(text(), 'next') or contains(text(), '›') or contains(text(), '▶')]")
                    
                    if next_links and len(items) > current_count:
                        next_links[0].click()
                        time.sleep(2)
                        page_num += 1
                    else:
                        break
                except:
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 레포트 페이지 {page_num} 크롤링 실패: {e}")
                break
        
        return items

    def _crawl_notices(self, course_id: str, course_name: str) -> List[dict]:
        """공지사항 크롤링 (자동 페이지네이션 + 상세 본문)"""
        items = []
        url = f"https://ieilms.jbnu.ac.kr/board/groupNotice.jsp?group_id={course_id}"
        self.driver.get(url)
        time.sleep(2)
        
        page_num = 1
        
        while True:
            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr, .board_list tr")
                current_count = len(items)
                
                for idx, row in enumerate(rows):
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        if len(cols) < 3: continue  # ✅ 최소 3개 컬럼
                        
                        # 제목 추출
                        title_elem = None
                        for col in cols:
                            links = col.find_elements(By.TAG_NAME, "a")
                            if links:
                                title_elem = links[0]
                                break
                        
                        if not title_elem:
                            continue
                        
                        title = title_elem.text.strip()
                        # 목록에서 잘린 제목일 수 있음 → 툴팁(title 속성)에 전체 제목이 있으면 사용
                        title_attr = (title_elem.get_attribute("title") or "").strip()
                        if title_attr and len(title_attr) > len(title):
                            title = title_attr
                        if not title or len(title) < 2:  # ✅ 최소 2글자
                            continue
                        
                        # ✅ 불필요한 키워드 제외
                        skip_keywords = ["이용약관", "개인정보", "저작권", "전체보기", "목록"]
                        if any(kw in title for kw in skip_keywords):
                            continue
                        
                        link = title_elem.get_attribute("href")
                        
                        # ✅ 링크가 없거나 유효하지 않으면 스킵
                        if not link or link == "#" or "javascript:void" in link:
                            continue

                        # 절대 URL로 변환
                        detail_url = urljoin("https://ieilms.jbnu.ac.kr/board/groupNotice.jsp", link)
                        
                        # 작성일 추출
                        created_at = ""
                        for col in cols:
                            text = col.text.strip()
                            if "/" in text or "-" in text:  # 날짜 형식
                                created_at = text
                                break
                        
                        # 중요 공지 여부 (제목에 "중요"가 명시적으로 포함되거나, 특정 클래스가 있는 경우만)
                        row_class = row.get_attribute("class") or ""
                        is_important = "중요" in title or "important" in row_class.lower()

                        # 상세 페이지에서 본문 크롤링 (전체 본문 수집)
                        body_text = None
                        try:
                            current_window = self.driver.current_window_handle
                            self.driver.execute_script("window.open(arguments[0], '_blank');", detail_url)
                            time.sleep(1)
                            self.driver.switch_to.window(self.driver.window_handles[-1])

                            # 스크롤을 내려서 lazy 로딩/접힌 본문이 모두 로드되게 함
                            try:
                                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                time.sleep(0.5)
                                self.driver.execute_script("window.scrollTo(0, 0);")
                                time.sleep(0.3)
                            except Exception:
                                pass

                            # 본문 후보: 여러 셀렉터에서 텍스트 수집 후 가장 긴 것 사용 (전체 본문 확보)
                            content_selectors = [
                                "table.board_view td.cont",
                                "table.board_view td.view",
                                ".board_view td.cont",
                                ".board_view .view_content",
                                "div.view_content",
                                "td.cont",
                                "div.board_view",
                                "div.view",
                                "div#contents",
                                "div.article",
                                "div.cont",
                            ]
                            best_text = ""
                            for sel in content_selectors:
                                try:
                                    elems = self.driver.find_elements(By.CSS_SELECTOR, sel)
                                    for elem in elems:
                                        text = (elem.text or "").strip()
                                        if text and len(text) > len(best_text) and len(text) > 20:
                                            best_text = text
                                except Exception:
                                    continue
                            if best_text:
                                body_text = best_text

                            # fallback: body 전체
                            if not body_text:
                                try:
                                    body_text = self.driver.find_element(By.TAG_NAME, "body").text.strip()
                                except Exception:
                                    body_text = None

                            # 상세 페이지에서 전체 제목 추출 (목록에서 잘렸을 수 있음)
                            if body_text and ("제목" in body_text and "파일" in body_text):
                                try:
                                    if "제목 :" in body_text:
                                        after_title = body_text.split("제목 :", 1)[1].strip()
                                    elif "제목:" in body_text:
                                        after_title = body_text.split("제목:", 1)[1].strip()
                                    else:
                                        after_title = ""
                                    if after_title:
                                        for sep in ["파일 :", "파일:", "조회수 :", "조회수:", "작성자 :", "작성자:", "작성일 :", "작성일:"]:
                                            if sep in after_title:
                                                after_title = after_title.split(sep, 1)[0].strip()
                                                break
                                        if after_title and len(after_title) > len(title):
                                            title = after_title
                                except Exception:
                                    pass
                            # 상단/사이드 메뉴 등 불필요한 텍스트 제거 (공지 본문만 남기기)
                            if body_text:
                                body_text = self._clean_notice_body(body_text)
                        except Exception as e:
                            # 상세 페이지 크롤링 실패해도 전체 흐름은 유지
                            body_text = None
                        finally:
                            # 상세 탭 닫고 원래 탭으로 복귀
                            try:
                                if len(self.driver.window_handles) > 1:
                                    self.driver.close()
                                    self.driver.switch_to.window(current_window)
                            except:
                                try:
                                    self.driver.switch_to.window(current_window)
                                except:
                                    pass
                        
                        items.append({
                            "item_id": f"{course_id}_notice_{len(items)}",
                            "course_id": course_id,
                            "course_name": course_name,
                            "item_type": "notice",
                            "title": title,
                            "status": "opened",
                            "url": detail_url if detail_url else url,
                            "created_at": created_at if created_at else None,
                            "is_important": is_important,
                            "body": body_text
                        })
                    except:
                        continue
                
                # 페이지네이션
                try:
                    next_page = page_num + 1
                    next_links = self.driver.find_elements(By.XPATH, f"//a[contains(text(), '{next_page}')]")
                    if not next_links:
                        next_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), '다음') or contains(text(), 'next') or contains(text(), '›') or contains(text(), '▶')]")
                    
                    if next_links and len(items) > current_count:
                        next_links[0].click()
                        time.sleep(2)
                        page_num += 1
                    else:
                        break
                except:
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 공지사항 페이지 {page_num} 크롤링 실패: {e}")
                break
        
        return items

    def _crawl_quizzes(self, course_id: str, course_name: str) -> List[dict]:
        """퀴즈/시험 크롤링 (자동 페이지네이션)"""
        items = []
        
        # 일반 퀴즈
        try:
            url = f"https://ieilms.jbnu.ac.kr/quiz/quizList.jsp?group_id={course_id}"
            self.driver.get(url)
            time.sleep(2)
            
            page_num = 1
            while True:
                try:
                    rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr")
                    current_count = len(items)
                    
                    for idx, row in enumerate(rows):
                        try:
                            cols = row.find_elements(By.TAG_NAME, "td")
                            if len(cols) < 3: continue  # ✅ 최소 3개 컬럼
                            
                            title_elem = None
                            for col in cols:
                                links = col.find_elements(By.TAG_NAME, "a")
                                if links:
                                    title_elem = links[0]
                                    break
                            
                            if not title_elem:
                                continue
                            
                            title = title_elem.text.strip()
                            title_attr = (title_elem.get_attribute("title") or "").strip()
                            if title_attr and len(title_attr) > len(title):
                                title = title_attr
                            if not title or len(title) < 2:  # ✅ 최소 2글자
                                continue
                            
                            # ✅ 불필요한 키워드 제외
                            skip_keywords = ["이용약관", "개인정보", "저작권", "전체보기", "목록"]
                            if any(kw in title for kw in skip_keywords):
                                continue
                            
                            link = title_elem.get_attribute("href")
                            
                            # ✅ 링크가 없거나 유효하지 않으면 스킵
                            if not link or link == "#" or "javascript:void" in link:
                                continue
                            
                            items.append({
                                "item_id": f"{course_id}_quiz_{len(items)}",
                                "course_id": course_id,
                                "course_name": course_name,
                                "item_type": "quiz",
                                "title": title,
                                "status": "opened",
                                "url": link if link else url,
                                "exam_type": "quiz"
                            })
                        except:
                            continue
                    
                    # 페이지네이션
                    try:
                        next_page = page_num + 1
                        next_links = self.driver.find_elements(By.XPATH, f"//a[contains(text(), '{next_page}')]")
                        if not next_links:
                            next_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), '다음') or contains(text(), 'next') or contains(text(), '›') or contains(text(), '▶')]")
                        
                        if next_links and len(items) > current_count:
                            next_links[0].click()
                            time.sleep(2)
                            page_num += 1
                        else:
                            break
                    except:
                        break
                except:
                    break
        except Exception as e:
            print(f"    ⚠️ 퀴즈 없음: {e}")
        
        # 복합퀴즈 (CBT)
        try:
            url = f"https://ieilms.jbnu.ac.kr/cbt/cbtList.jsp?group_id={course_id}"
            self.driver.get(url)
            time.sleep(2)
            
            page_num = 1
            while True:
                try:
                    rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr")
                    current_count = len(items)
                    
                    for idx, row in enumerate(rows):
                        try:
                            cols = row.find_elements(By.TAG_NAME, "td")
                            if len(cols) < 3: continue  # ✅ 최소 3개 컬럼
                            
                            title_elem = None
                            for col in cols:
                                links = col.find_elements(By.TAG_NAME, "a")
                                if links:
                                    title_elem = links[0]
                                    break
                            
                            if not title_elem:
                                continue
                            
                            title = title_elem.text.strip()
                            title_attr = (title_elem.get_attribute("title") or "").strip()
                            if title_attr and len(title_attr) > len(title):
                                title = title_attr
                            if not title or len(title) < 2:  # ✅ 최소 2글자
                                continue
                            
                            # ✅ 불필요한 키워드 제외
                            skip_keywords = ["이용약관", "개인정보", "저작권", "전체보기", "목록"]
                            if any(kw in title for kw in skip_keywords):
                                continue
                            
                            link = title_elem.get_attribute("href")
                            
                            # ✅ 링크가 없거나 유효하지 않으면 스킵
                            if not link or link == "#" or "javascript:void" in link:
                                continue
                            
                            items.append({
                                "item_id": f"{course_id}_cbt_{len(items)}",
                                "course_id": course_id,
                                "course_name": course_name,
                                "item_type": "quiz",
                                "title": f"[복합퀴즈] {title}",
                                "status": "opened",
                                "url": link if link else url,
                                "exam_type": "cbt"
                            })
                        except:
                            continue
                    
                    # 페이지네이션
                    try:
                        next_page = page_num + 1
                        next_links = self.driver.find_elements(By.XPATH, f"//a[contains(text(), '{next_page}')]")
                        if not next_links:
                            next_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), '다음') or contains(text(), 'next') or contains(text(), '›') or contains(text(), '▶')]")
                        
                        if next_links and len(items) > current_count:
                            next_links[0].click()
                            time.sleep(2)
                            page_num += 1
                        else:
                            break
                    except:
                        break
                except:
                    break
        except Exception as e:
            print(f"    ⚠️ 복합퀴즈 없음: {e}")
        
        return items

    def _crawl_materials(self, course_id: str, course_name: str) -> List[dict]:
        """자료 크롤링 (자동 페이지네이션)"""
        items = []
        seen_urls = set()
        url = f"https://ieilms.jbnu.ac.kr/mypage/data/dataList.jsp?group_id={course_id}"
        self.driver.get(url)
        time.sleep(2)
        
        page_num = 1
        
        while True:
            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr")
                current_count = len(items)
                
                # 디버깅: 현재 페이지 정보 출력
                print(f"    📄 자료 페이지 {page_num} 크롤링 중... (현재 {current_count}개 수집)")

                # 페이지 변경 감지용 시그니처(첫 행 텍스트)
                prev_signature = ""
                try:
                    if rows:
                        prev_signature = rows[0].text.strip()
                except:
                    prev_signature = ""
                
                for idx, row in enumerate(rows):
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        if len(cols) < 3: continue  # ✅ 최소 3개 컬럼
                        
                        title_elem = None
                        for col in cols:
                            links = col.find_elements(By.TAG_NAME, "a")
                            if links:
                                title_elem = links[0]
                                break
                        
                        if not title_elem:
                            continue
                        
                        title = title_elem.text.strip()
                        if not title or len(title) < 2:  # ✅ 최소 2글자
                            continue
                        
                        # ✅ 불필요한 키워드 제외
                        skip_keywords = ["이용약관", "개인정보", "저작권", "전체보기", "목록"]
                        if any(kw in title for kw in skip_keywords):
                            continue
                        
                        link = title_elem.get_attribute("href")
                        
                        # ✅ 링크가 없거나 유효하지 않으면 스킵
                        if not link or link == "#" or "javascript:void" in link:
                            continue

                        # ✅ 중복 방지 (페이지네이션에서 같은 항목 반복 노출 방지)
                        if link in seen_urls:
                            continue
                        seen_urls.add(link)
                        
                        # 자료 유형 판별
                        material_type = "document"
                        if "동영상" in title or "video" in title.lower():
                            material_type = "video"
                        elif "실시간" in title or "live" in title.lower():
                            material_type = "live"
                        
                        items.append({
                            "item_id": f"{course_id}_material_{len(items)}",
                            "course_id": course_id,
                            "course_name": course_name,
                            "item_type": "material",
                            "title": title,
                            "status": "opened",
                            "url": link if link else url,
                            "material_type": material_type
                        })
                    except:
                        continue
                
                # 페이지네이션
                try:
                    # 현재 페이지에서 수집한 항목 수 확인
                    new_items_count = len(items) - current_count
                    print(f"    ✓ 자료 페이지 {page_num}: {new_items_count}개 항목 수집 (총 {len(items)}개)")
                    
                    next_page = page_num + 1
                    # ✅ (중요) 페이지네이션 영역에서만, 정확히 다음 페이지 번호와 일치하는 링크 찾기
                    # - contains(text(),'2') 같은 느슨한 매칭은 12/20 등에 오탐 가능
                    pagination_xpaths = [
                        f"//*[contains(@class,'paging') or contains(@class,'pagination') or contains(@class,'page') or @id='paging']//a[normalize-space(text())='{next_page}']",
                        f"//a[normalize-space(text())='{next_page}']",
                    ]
                    next_links = []
                    for xp in pagination_xpaths:
                        try:
                            found = self.driver.find_elements(By.XPATH, xp)
                            if found:
                                next_links = found
                                break
                        except:
                            continue

                    # 다음 페이지 번호가 없으면 "다음" 버튼 찾기 (역시 페이지네이션 영역 우선)
                    if not next_links:
                        next_btn_xpaths = [
                            "//*[contains(@class,'paging') or contains(@class,'pagination') or contains(@class,'page') or @id='paging']//a[normalize-space(text())='다음' or contains(translate(normalize-space(text()), 'NEXT', 'next'), 'next') or normalize-space(text())='›' or normalize-space(text())='▶']",
                            "//a[normalize-space(text())='다음' or contains(translate(normalize-space(text()), 'NEXT', 'next'), 'next') or normalize-space(text())='›' or normalize-space(text())='▶']",
                        ]
                        for xp in next_btn_xpaths:
                            try:
                                found = self.driver.find_elements(By.XPATH, xp)
                                if found:
                                    next_links = found
                                    break
                            except:
                                continue

                    # ✅ 다음 링크가 있으면 "수집 개수와 무관하게" 일단 이동 시도
                    # (엄격 필터링 때문에 어떤 페이지는 0개가 나와도 다음 페이지에 데이터가 있을 수 있음)
                    if next_links:
                        try:
                            print(f"    → 자료 페이지 {next_page}로 이동...")
                            next_links[0].click()
                            time.sleep(2)
                            
                            # Alert 처리
                            try:
                                alert = self.driver.switch_to.alert
                                alert.accept()
                                print(f"    ℹ️  자료 페이지네이션 Alert 발견 - 종료")
                                break
                            except:
                                pass  # Alert 없음, 정상 진행

                            # ✅ 페이지가 실제로 바뀌었는지 확인 (안 바뀌면 무한루프 방지)
                            try:
                                rows_after = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr")
                                new_signature = rows_after[0].text.strip() if rows_after else ""
                                if new_signature and prev_signature and new_signature == prev_signature:
                                    print(f"    ℹ️  자료 페이지가 변경되지 않음(동일 페이지 감지) - 종료")
                                    break
                            except:
                                pass
                            
                            page_num += 1
                        except Exception as e:
                            print(f"    ⚠️ 자료 페이지네이션 클릭 실패: {e}")
                            break
                    else:
                        print(f"    ℹ️  자료 다음 페이지 없음 - 종료")
                        break
                except Exception as e:
                    print(f"    ⚠️ 자료 페이지네이션 오류: {e}")
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 자료 페이지 {page_num} 크롤링 실패: {e}")
                break
        
        return items

    def _crawl_attendance(self, course_id: str, course_name: str) -> List[dict]:
        """출석 크롤링 (자동 페이지네이션)"""
        items = []
        url = f"https://ieilms.jbnu.ac.kr/attend/realtimeAttendList.jsp?group_id={course_id}"
        self.driver.get(url)
        time.sleep(2)
        
        page_num = 1
        
        while True:
            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .list tr")
                current_count = len(items)
                
                for idx, row in enumerate(rows):
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        # 출석 페이지는 과목/학기마다 컬럼 수가 다를 수 있음
                        if len(cols) < 1:
                            continue
                        
                        # 텍스트 추출
                        row_text = row.text.strip()
                        if not row_text or len(row_text) < 3:  # ✅ 너무 짧으면 스킵
                            continue
                        
                        # 날짜(또는 주차/일자) 추출: 첫 번째 컬럼을 기본으로 사용
                        date_text = cols[0].text.strip() if cols else ""

                        # ✅ 날짜/주차 정보가 없는 행은 제외 (헤더/합계/빈행 방지)
                        # - 예: "25-09-10", "2025-09-10", "09-10", "1주차" 등
                        date_like = False
                        try:
                            if re.search(r"\b\d{2,4}[-./]\d{1,2}[-./]\d{1,2}\b", date_text):
                                date_like = True
                            elif re.search(r"\b\d{1,2}[-./]\d{1,2}\b", date_text):
                                date_like = True
                            elif "주차" in date_text:
                                date_like = True
                        except:
                            date_like = False
                        if not date_text or not date_like:
                            continue

                        # 출석 상태 판별: 행 전체에서 키워드가 보이면 매핑 (없으면 unknown 유지)
                        attendance_status = "unknown"
                        if "출석" in row_text:
                            attendance_status = "present"
                        elif "결석" in row_text:
                            attendance_status = "absent"
                        elif "지각" in row_text:
                            attendance_status = "late"
                        
                        items.append({
                            "item_id": f"{course_id}_attend_{len(items)}",
                            "course_id": course_id,
                            "course_name": course_name,
                            "item_type": "attendance",
                            "title": date_text,
                            "status": attendance_status,
                            "url": url,
                            "created_at": date_text,
                            "attendance_status": attendance_status
                        })
                    except:
                        continue
                
                # 페이지네이션
                try:
                    next_page = page_num + 1
                    next_links = self.driver.find_elements(By.XPATH, f"//a[contains(text(), '{next_page}')]")
                    if not next_links:
                        next_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), '다음') or contains(text(), 'next') or contains(text(), '›') or contains(text(), '▶')]")
                    
                    if next_links and len(items) > current_count:
                        next_links[0].click()
                        time.sleep(1)
                        
                        # Alert 처리 (레포트 제출 시간이 아닙니다 등)
                        try:
                            alert = self.driver.switch_to.alert
                            alert.accept()  # 확인 버튼 클릭
                            print(f"    ℹ️  페이지네이션 Alert 발견 - 종료")
                            break  # Alert가 뜨면 더 이상 페이지 없음
                        except:
                            pass  # Alert 없으면 계속 진행
                        
                        time.sleep(1)
                        page_num += 1
                    else:
                        break
                except Exception as e:
                    # Alert 예외 처리
                    try:
                        alert = self.driver.switch_to.alert
                        alert.accept()
                        print(f"    ℹ️  페이지네이션 Alert 발견 - 종료")
                    except:
                        pass
                    break
                    
            except Exception as e:
                # Alert 예외 처리
                try:
                    alert = self.driver.switch_to.alert
                    alert.accept()
                    print(f"    ℹ️  Alert 발견 - 출석 크롤링 종료")
                except:
                    print(f"    ⚠️ 출석 페이지 {page_num} 크롤링 실패: {e}")
                break
        
        return items
