# app/main.py (수정)
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from . import models
from .database import engine
from .routers import user as user_router
from .routers import officer as officer_router
from .routers import page as page_router
from jose import jwt, JWTError
from .auth import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import datetime, timedelta, timezone

# DB 테이블 생성 (이미 존재한다면 생략)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Duty Scheduler API")

@app.middleware("http")
async def update_token_expiry(request: Request, call_next):
    # 1. 먼저 요청을 처리하고 응답을 받습니다.
    response = await call_next(request)    
    # 2. 쿠키에서 토큰을 가져옵니다.
    if request.url.path in ["/users/logout", "/users/login"]:
        return response
    token = request.cookies.get("access_token")
    
    if token:
        try:
            # 3. 토큰을 해독하여 유효한지 확인합니다.
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            now_timestamp = datetime.now(timezone.utc).timestamp()
            token_exp = payload.get("exp")
            token_time_left = int((token_exp - now_timestamp) / 60)
            print(response.status_code)
            print(f"토큰 유효 확인: {payload.get('sub')}, 토큰 남은시간 : {token_time_left}분")
            # 4. 유효한 토큰이라면, 쿠키의 만료 시간을 현재 시간으로부터 다시 30분 연장합니다.
            # (로그아웃 직후가 아닐 때만 실행)
            if response.status_code != 302: # 리다이렉트(로그아웃 등) 시에는 제외
                # 토큰의 만료 시간을 갱신
                new_payload = payload.copy()
                new_payload.update({"exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)})
                new_token = jwt.encode(new_payload, SECRET_KEY, algorithm=ALGORITHM)
                response.set_cookie(
                    key="access_token",
                    value=new_token,
                    httponly=True,
                    max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60, # 30분(초 단위)
                    samesite="lax"
                )
        except JWTError:
            # 유효하지 않은 토큰이면 아무것도 하지 않음 (로그인 페이지로 가게 둠)
            pass
            
    return response

@app.get("/")
def read_root():
    return RedirectResponse(url="/login")

# 💡 새로 만든 사용자 라우터를 앱에 포함
app.include_router(user_router.router)
app.include_router(officer_router.router)
app.include_router(page_router.router)
#uvicorn app.main:app --reload