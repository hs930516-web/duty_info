from passlib.context import CryptContext


# 기본 해싱 알고리즘 설정 (bcrypt 권장)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# 비밀번호 해시 함수
def get_password_hash(password):
    return pwd_context.hash(password)

# 비밀번호 검증 함수

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)