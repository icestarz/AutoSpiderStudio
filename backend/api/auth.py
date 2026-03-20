from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["auth"])


class LoginPayload(BaseModel):
    userName: str
    password: str


def success_response(data, msg: str = "ok"):
    return {
        "code": 200,
        "msg": msg,
        "data": data,
    }


@router.post("/api/auth/login")
async def login(payload: LoginPayload):
    return success_response(
        {
            "token": f"autospider-token-{payload.userName}",
            "refreshToken": f"autospider-refresh-{payload.userName}",
        },
        "登录成功",
    )


@router.get("/api/user/info")
async def get_user_info():
    return success_response(
        {
            "buttons": ["add", "edit", "delete", "run"],
            "roles": ["R_SUPER", "R_ADMIN"],
            "userId": 1,
            "userName": "AutoSpider Admin",
            "email": "admin@autospider.local",
            "avatar": "https://api.dicebear.com/7.x/bottts/svg?seed=autospider",
        }
    )
