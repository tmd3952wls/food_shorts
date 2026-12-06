"""공장 쇼츠 완성본을 네이버 '내게쓰기'로 SMTP 발송 (로그인 필요 없음).
60SEC_YOUTUBE_AUTO_SHORT/tools/send_mail.py 의 env()(앱 비밀번호, 화면 출력 없음)·fit_size()(24MB 넘으면 메일용 사본) 재사용.
사용: python tools/send_mail_factory.py <영상.mp4> <메타txt> <메일 제목>
"""
import smtplib, ssl, sys
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path.home() / "Desktop" / "60SEC_YOUTUBE_AUTO_SHORT" / "tools"))
import send_mail as sm

video, meta, subject = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3]
user = sm.env("NAVER_SMTP_USER").split("@")[0]
pw = sm.env("NAVER_SMTP_PASS")
addr = f"{user}@naver.com"
att = sm.fit_size(video)
msg = EmailMessage()
msg["From"] = addr
msg["To"] = addr
msg["Subject"] = subject
body = meta.read_text(encoding="utf-8").strip()
if att != video:
    body = f"※ 첨부는 메일 용량(24MB) 때문에 압축한 사본입니다. 원본: {video.name} ({video.stat().st_size / 1e6:.1f}MB)\n\n" + body
msg.set_content(body + "\n")
msg.add_attachment(att.read_bytes(), maintype="video", subtype="mp4", filename=att.name)
with smtplib.SMTP_SSL("smtp.naver.com", 465, context=ssl.create_default_context(), timeout=300) as s:
    s.login(user, pw)
    s.send_message(msg)
print(f"보냄: 내게쓰기 ← '{subject}' (첨부 {att.name}, {att.stat().st_size / 1e6:.1f}MB)")
