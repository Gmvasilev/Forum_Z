from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn


from routers.api.home_api_router import home_api_router
from routers.api.auth_api_router import auth_api_router
from routers.api.users_api_router import users_api_router, my_invitations_api_router
from routers.api.topics_api_router import topics_api_router, invitations_api_router
from routers.api.replies_api_router import replies_api_router, topic_replies_api_router
from routers.api.reactions_api_router import reactions_api_router
from routers.router_helpers import register_api_exception_handlers


from routers.web.auth_router import auth_router
from routers.web.home_router import home_router
from routers.web.topics_router import topics_router
from routers.web.invitations_router import invitations_router
from routers.web.users_router import users_router
from routers.web.admin_router import admin_router


RELOAD_SERVER = True # True reloads the server after every saved modification
DEBUG = False
if DEBUG:
    import debugpy

aaa
app = FastAPI(title="Forum Z")
register_api_exception_handlers(app)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# *** API Routers ***
app.include_router(home_api_router)
app.include_router(auth_api_router)
app.include_router(users_api_router)
app.include_router(topics_api_router)
app.include_router(invitations_api_router)
app.include_router(my_invitations_api_router)
app.include_router(topic_replies_api_router)
app.include_router(replies_api_router)
app.include_router(reactions_api_router)
    
# *** WEB Routers ***
app.include_router(auth_router)
app.include_router(home_router)
app.include_router(topics_router)
app.include_router(invitations_router)
app.include_router(users_router)
app.include_router(admin_router)



# *** Run Server ***
if __name__ == "__main__":
    
    if DEBUG:
        debugpy.listen(("127.0.0.1", 5678))
        debugpy.wait_for_client()
        
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=RELOAD_SERVER)

