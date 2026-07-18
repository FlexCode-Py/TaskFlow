from pathlib import Path
from pydantic.v1 import BaseSettings
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent

class AuthJWT(BaseModel):
    private_key: Path = BASE_DIR / "certs" / "jwt-private.pem"
    public_key: Path = BASE_DIR / "certs" / "jwt-public.pem"
    algorithm: str = "RS256"
    access_token_expire_minutes: int = 150

class Settings(BaseSettings):
    auth_jwt: AuthJWT = AuthJWT()

settings = Settings()