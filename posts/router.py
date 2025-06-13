from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()

@router.get('/get-post')
async def get_posts():
    return JSONResponse({"message": "Hello World!"})