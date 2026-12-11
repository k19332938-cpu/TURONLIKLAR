import os
import hmac
import hashlib
import secrets
import time
import shutil
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, File, UploadFile, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.gzip import GZipMiddleware

import database
import translations
import admin_translations

BASE_DIR = Path(__file__).resolve().parent
database.init_db()

app = FastAPI(title="SIRDARYO 24 News Portal API & Admin")
app.add_middleware(GZipMiddleware, minimum_size=500)

# Mount static folders
app.mount("/css", StaticFiles(directory=str(BASE_DIR / "css")), name="css")
app.mount("/fonts", StaticFiles(directory=str(BASE_DIR / "fonts")), name="fonts")
app.mount("/img", StaticFiles(directory=str(BASE_DIR / "img")), name="img")
app.mount("/js", StaticFiles(directory=str(BASE_DIR / "js")), name="js")
app.mount("/uploads", StaticFiles(directory=str(BASE_DIR / "uploads")), name="uploads")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Language helper
def get_site_lang(request: Request) -> str:
    lang = request.query_params.get("lang")
    if lang in ["uz", "ru"]:
        return lang
    cookie_lang = request.cookies.get("site_lang")
    if cookie_lang in ["uz", "ru"]:
        return cookie_lang
    return "uz"  # Default to Uzbek

# Helper for Admin Language
def get_admin_lang(request: Request) -> str:
    lang = request.query_params.get("lang")
    if lang in ["uz", "ru"]:
        return lang
    cookie_lang = request.cookies.get("admin_lang")
    if cookie_lang in ["uz", "ru"]:
        return cookie_lang
    return "uz"

# Security: HMAC-signed session tokens & login rate limiting
SESSION_SECRET = os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
LOGIN_ATTEMPTS = defaultdict(list)  # ip -> list of failed timestamps
MAX_LOGIN_ATTEMPTS = 5
LOGIN_BLOCK_SECONDS = 300  # 5 minutes

def create_session_token(username: str) -> str:
    ts = str(int(time.time()))
    payload = f"{username}:{ts}"
    sig = hmac.new(SESSION_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"

def verify_session_token(token: Optional[str]) -> bool:
    if not token or token.count(":") != 2:
        return False
    username, ts, sig = token.split(":", 2)
    expected = hmac.new(SESSION_SECRET.encode(), f"{username}:{ts}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    try:
        if time.time() - int(ts) > 86400 * 7:
            return False
    except ValueError:
        return False
    return True

# Helper for Auth
def is_admin_logged_in(request: Request) -> bool:
    return verify_session_token(request.cookies.get("admin_session"))

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

@app.get("/admin/set-lang/{lang}")
async def set_admin_language(lang: str, redirect: Optional[str] = "/admin"):
    if lang not in ["uz", "ru"]:
        lang = "uz"
    dest = redirect if redirect and redirect.startswith("/admin") else "/admin"
    response = RedirectResponse(url=dest, status_code=303)
    response.set_cookie(key="admin_lang", value=lang, max_age=86400 * 365)
    return response

# Language Switcher Route
@app.get("/set-lang/{lang}")
async def set_language(lang: str, redirect: Optional[str] = "/"):
    if lang not in ["uz", "ru"]:
        lang = "uz"
    dest = redirect if redirect and redirect.startswith("/") else "/"
    response = RedirectResponse(url=dest, status_code=303)
    response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

# PWA Routes
@app.get("/manifest.json")
async def pwa_manifest():
    return FileResponse(BASE_DIR / "manifest.json", media_type="application/manifest+json")

@app.get("/sw.js")
async def pwa_service_worker():
    return FileResponse(BASE_DIR / "sw.js", media_type="application/javascript")

# ==========================================
# PUBLIC FRONTEND ROUTES
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    top_news = database.get_top_news(limit=6, lang=lang)
    latest_news = database.get_latest_news(limit=6, offset=0, lang=lang)
    popular_news = database.get_popular_news(limit=4, lang=lang)
    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    ads = database.get_ads()
    
    response = templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "top_news": top_news,
            "latest_news": latest_news,
            "popular_news": popular_news,
            "categories": categories,
            "settings": settings,
            "ads": ads,
            "t": t
        }
    )
    if request.query_params.get("lang") in ["uz", "ru"]:
        response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

@app.get("/article/{news_id}", response_class=HTMLResponse)
async def article_page(request: Request, news_id: int):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    article = database.get_news_by_id(news_id, lang=lang)
    if not article:
        return RedirectResponse(url="/", status_code=303)
    
    # Increment view counter (total + 24h log)
    visitor_ip = request.client.host if request.client else ""
    database.increment_views(news_id, visitor_ip)
    article["views_count"] += 1

    popular_news = database.get_popular_news(limit=4, lang=lang)
    related_news = database.get_latest_news(limit=4, category_id=article["category_id"], lang=lang)
    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    ads = database.get_ads()

    response = templates.TemplateResponse(
        request=request,
        name="article.html",
        context={
            "article": article,
            "popular_news": popular_news,
            "related_news": related_news,
            "categories": categories,
            "settings": settings,
            "ads": ads,
            "t": t
        }
    )
    if request.query_params.get("lang") in ["uz", "ru"]:
        response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

@app.get("/category/{slug}", response_class=HTMLResponse)
async def category_page(request: Request, slug: str):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    category = database.get_category_by_slug(slug, lang=lang)
    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    ads = database.get_ads()
    popular_news = database.get_popular_news(limit=4, lang=lang)

    if category:
        news_list = database.get_latest_news(limit=20, category_id=category["id"], lang=lang)
        total_count = database.count_news(category_id=category["id"])
    else:
        news_list = []
        total_count = 0

    response = templates.TemplateResponse(
        request=request,
        name="list.html",
        context={
            "news_list": news_list,
            "total_count": total_count,
            "current_category": category,
            "search_query": None,
            "categories": categories,
            "popular_news": popular_news,
            "settings": settings,
            "ads": ads,
            "t": t
        }
    )
    if request.query_params.get("lang") in ["uz", "ru"]:
        response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

@app.get("/list", response_class=HTMLResponse)
async def list_page(request: Request, q: Optional[str] = None, cat: Optional[int] = None):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    ads = database.get_ads()
    popular_news = database.get_popular_news(limit=4, lang=lang)

    news_list = database.get_latest_news(limit=30, category_id=cat, search=q, lang=lang)
    total_count = database.count_news(category_id=cat, search=q)

    current_cat = next((c for c in categories if c["id"] == cat), None) if cat else None

    response = templates.TemplateResponse(
        request=request,
        name="list.html",
        context={
            "news_list": news_list,
            "total_count": total_count,
            "current_category": current_cat,
            "search_query": q,
            "categories": categories,
            "popular_news": popular_news,
            "settings": settings,
            "ads": ads,
            "t": t
        }
    )
    if request.query_params.get("lang") in ["uz", "ru"]:
        response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

@app.get("/contact", response_class=HTMLResponse)
async def contact_page(request: Request):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    ads = database.get_ads()
    response = templates.TemplateResponse(
        request=request,
        name="contact.html",
        context={
            "categories": categories,
            "settings": settings,
            "ads": ads,
            "success_msg": None,
            "error_msg": None,
            "t": t
        }
    )
    if request.query_params.get("lang") in ["uz", "ru"]:
        response.set_cookie(key="site_lang", value=lang, max_age=86400 * 365)
    return response

@app.post("/contact", response_class=HTMLResponse)
async def handle_contact_form(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: Optional[str] = Form(None),
    subject: Optional[str] = Form(None),
    message: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    lang = get_site_lang(request)
    t = translations.get_text(lang)

    categories = database.get_categories(lang=lang)
    settings = database.get_settings()
    
    file_url = None
    if file and file.filename:
        file_ext = Path(file.filename).suffix
        safe_filename = f"contact_{uuid.uuid4().hex[:8]}{file_ext}"
        destination = BASE_DIR / "uploads" / safe_filename
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_url = f"uploads/{safe_filename}"

    database.add_message(
        name=name.strip(),
        email=email.strip(),
        phone=phone.strip() if phone else "",
        subject=subject.strip() if subject else "",
        message=message.strip(),
        file_url=file_url
    )

    return templates.TemplateResponse(
        request=request,
        name="contact.html",
        context={
            "categories": categories,
            "settings": settings,
            "success_msg": t["contact_success"],
            "error_msg": None,
            "t": t
        }
    )

# ==========================================
# REST API (JSON)
# ==========================================

@app.get("/api/news")
async def api_get_news(category_id: Optional[int] = None, search: Optional[str] = None, limit: int = 10, offset: int = 0, lang: str = "uz"):
    news = database.get_latest_news(limit=limit, offset=offset, category_id=category_id, search=search, lang=lang)
    total = database.count_news(category_id=category_id, search=search)
    return {"total": total, "items": news}

@app.get("/api/news/{news_id}")
async def api_get_news_item(news_id: int, lang: str = "uz"):
    item = database.get_news_by_id(news_id, lang=lang)
    if not item:
        raise HTTPException(status_code=404, detail="News not found")
    return item

@app.get("/api/categories")
async def api_get_categories(lang: str = "uz"):
    return database.get_categories(lang=lang)

# ==========================================
# ADMIN PANEL ROUTES
# ==========================================

@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    if is_admin_logged_in(request):
        return RedirectResponse(url="/admin", status_code=303)
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    return templates.TemplateResponse(
        request=request,
        name="admin/login.html",
        context={"error": None, "t": t, "admin_lang": admin_lang}
    )

@app.post("/admin/login", response_class=HTMLResponse)
async def admin_login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    LOGIN_ATTEMPTS[client_ip] = [ts for ts in LOGIN_ATTEMPTS[client_ip] if now - ts < LOGIN_BLOCK_SECONDS]
    if len(LOGIN_ATTEMPTS[client_ip]) >= MAX_LOGIN_ATTEMPTS:
        msg = "Juda ko'p noto'g'ri urinish! 5 daqiqadan keyin qayta urinib ko'ring." if admin_lang == "uz" else "Слишком много неудачных попыток! Попробуйте через 5 минут."
        return templates.TemplateResponse(
            request=request,
            name="admin/login.html",
            context={"error": msg, "t": t, "admin_lang": admin_lang},
            status_code=429
        )

    user = database.verify_user(username.strip(), password.strip())
    if user:
        LOGIN_ATTEMPTS.pop(client_ip, None)
        response = RedirectResponse(url="/admin", status_code=303)
        token = create_session_token(user["username"])
        response.set_cookie(key="admin_session", value=token, max_age=86400 * 7, httponly=True, samesite="lax")
        return response
    else:
        LOGIN_ATTEMPTS[client_ip].append(now)
        return templates.TemplateResponse(
            request=request,
            name="admin/login.html",
            context={"error": t["err_bad_creds"], "t": t, "admin_lang": admin_lang}
        )

@app.get("/admin/logout")
async def admin_logout():
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie(key="admin_session")
    return response

@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    total_news = database.count_news()
    categories = database.get_categories(lang=admin_lang)
    unread_count = database.count_unread_messages()
    recent_news = database.get_latest_news(limit=6, lang=admin_lang)
    recent_messages = database.get_messages(limit=5)
    views_24h = database.count_views_last_24h()

    return templates.TemplateResponse(
        request=request,
        name="admin/dashboard.html",
        context={
            "active_page": "dashboard",
            "total_news": total_news,
            "total_categories": len(categories),
            "unread_messages_count": unread_count,
            "unread_count": unread_count,
            "views_24h": views_24h,
            "recent_news": recent_news,
            "recent_messages": recent_messages,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

# Admin: News list
@app.get("/admin/news", response_class=HTMLResponse)
async def admin_news_list(request: Request, q: Optional[str] = None, cat: Optional[int] = None):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    categories = database.get_categories(lang=admin_lang)
    news_list = database.get_latest_news(limit=50, category_id=cat, search=q, lang=admin_lang)
    unread_count = database.count_unread_messages()

    return templates.TemplateResponse(
        request=request,
        name="admin/news_list.html",
        context={
            "active_page": "news",
            "news_list": news_list,
            "categories": categories,
            "selected_cat": cat,
            "search": q,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

# Admin: News Create
@app.get("/admin/news/create", response_class=HTMLResponse)
async def admin_news_create_page(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY id ASC")
    categories = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    unread_count = database.count_unread_messages()

    return templates.TemplateResponse(
        request=request,
        name="admin/news_form.html",
        context={
            "active_page": "news",
            "is_edit": False,
            "news": None,
            "categories": categories,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": None,
            "error": None
        }
    )

@app.post("/admin/news/create")
async def admin_news_create_submit(
    request: Request,
    title_uz: str = Form(...),
    title_ru: str = Form(...),
    category_id: int = Form(...),
    description_uz: str = Form(...),
    description_ru: str = Form(...),
    content_uz: str = Form(...),
    content_ru: str = Form(...),
    important_text_uz: Optional[str] = Form(""),
    important_text_ru: Optional[str] = Form(""),
    quote_text_uz: Optional[str] = Form(""),
    quote_text_ru: Optional[str] = Form(""),
    tags: Optional[str] = Form(""),
    image_url: Optional[str] = Form("img/top1.png"),
    image_file: Optional[UploadFile] = File(None),
    is_top: Optional[int] = Form(0),
    is_popular: Optional[int] = Form(0)
):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    final_image_url = image_url or "img/top1.png"
    if image_file and image_file.filename:
        file_ext = Path(image_file.filename).suffix
        safe_filename = f"news_{uuid.uuid4().hex[:8]}{file_ext}"
        destination = BASE_DIR / "uploads" / safe_filename
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(image_file.file, buffer)
        final_image_url = f"uploads/{safe_filename}"

    slug = title_uz.lower().strip()[:60].replace(" ", "-")

    database.add_news(
        title_uz=title_uz.strip(),
        title_ru=title_ru.strip(),
        slug=slug,
        category_id=category_id,
        description_uz=description_uz.strip(),
        description_ru=description_ru.strip(),
        content_uz=content_uz.strip(),
        content_ru=content_ru.strip(),
        important_text_uz=important_text_uz.strip() if important_text_uz else "",
        important_text_ru=important_text_ru.strip() if important_text_ru else "",
        quote_text_uz=quote_text_uz.strip() if quote_text_uz else "",
        quote_text_ru=quote_text_ru.strip() if quote_text_ru else "",
        image_url=final_image_url,
        is_top=bool(is_top),
        is_popular=bool(is_popular),
        tags=tags.strip() if tags else ""
    )

    t = admin_translations.get_admin_text(get_admin_lang(request))
    return RedirectResponse(url=f"/admin/news?msg={t['flash_news_added']}", status_code=303)

# Admin: News Edit
@app.get("/admin/news/edit/{news_id}", response_class=HTMLResponse)
async def admin_news_edit_page(request: Request, news_id: int):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    item = database.get_raw_news_by_id(news_id)
    if not item:
        return RedirectResponse(url=f"/admin/news?err={t['flash_news_not_found']}", status_code=303)
    
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY id ASC")
    categories = [dict(r) for r in cursor.fetchall()]
    conn.close()

    unread_count = database.count_unread_messages()

    return templates.TemplateResponse(
        request=request,
        name="admin/news_form.html",
        context={
            "active_page": "news",
            "is_edit": True,
            "news": item,
            "categories": categories,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": None,
            "error": None
        }
    )

@app.post("/admin/news/edit/{news_id}")
async def admin_news_edit_submit(
    request: Request,
    news_id: int,
    title_uz: str = Form(...),
    title_ru: str = Form(...),
    category_id: int = Form(...),
    description_uz: str = Form(...),
    description_ru: str = Form(...),
    content_uz: str = Form(...),
    content_ru: str = Form(...),
    important_text_uz: Optional[str] = Form(""),
    important_text_ru: Optional[str] = Form(""),
    quote_text_uz: Optional[str] = Form(""),
    quote_text_ru: Optional[str] = Form(""),
    tags: Optional[str] = Form(""),
    image_url: Optional[str] = Form(""),
    image_file: Optional[UploadFile] = File(None),
    is_top: Optional[int] = Form(0),
    is_popular: Optional[int] = Form(0)
):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    current_item = database.get_raw_news_by_id(news_id)
    final_image_url = image_url or (current_item["image_url"] if current_item else "img/top1.png")

    if image_file and image_file.filename:
        file_ext = Path(image_file.filename).suffix
        safe_filename = f"news_{uuid.uuid4().hex[:8]}{file_ext}"
        destination = BASE_DIR / "uploads" / safe_filename
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(image_file.file, buffer)
        final_image_url = f"uploads/{safe_filename}"

    slug = title_uz.lower().strip()[:60].replace(" ", "-")

    database.update_news(
        news_id=news_id,
        title_uz=title_uz.strip(),
        title_ru=title_ru.strip(),
        slug=slug,
        category_id=category_id,
        description_uz=description_uz.strip(),
        description_ru=description_ru.strip(),
        content_uz=content_uz.strip(),
        content_ru=content_ru.strip(),
        important_text_uz=important_text_uz.strip() if important_text_uz else "",
        important_text_ru=important_text_ru.strip() if important_text_ru else "",
        quote_text_uz=quote_text_uz.strip() if quote_text_uz else "",
        quote_text_ru=quote_text_ru.strip() if quote_text_ru else "",
        image_url=final_image_url,
        is_top=bool(is_top),
        is_popular=bool(is_popular),
        tags=tags.strip() if tags else ""
    )

    t = admin_translations.get_admin_text(get_admin_lang(request))
    return RedirectResponse(url=f"/admin/news?msg={t['flash_news_updated']}", status_code=303)

# Admin: News Delete
@app.post("/admin/news/delete/{news_id}")
async def admin_news_delete(request: Request, news_id: int):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    t = admin_translations.get_admin_text(get_admin_lang(request))
    database.delete_news(news_id)
    return RedirectResponse(url=f"/admin/news?msg={t['flash_news_deleted']}", status_code=303)

# Admin: Categories
@app.get("/admin/categories", response_class=HTMLResponse)
async def admin_categories_page(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY id ASC")
    categories = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    unread_count = database.count_unread_messages()
    return templates.TemplateResponse(
        request=request,
        name="admin/categories.html",
        context={
            "active_page": "categories",
            "categories": categories,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

@app.post("/admin/categories/create")
async def admin_category_create(request: Request, name_uz: str = Form(...), name_ru: str = Form(...), slug: str = Form(...)):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    t = admin_translations.get_admin_text(get_admin_lang(request))
    try:
        database.add_category(name_uz=name_uz.strip(), name_ru=name_ru.strip(), slug=slug.strip().lower())
        return RedirectResponse(url=f"/admin/categories?msg={t['flash_cat_added']}", status_code=303)
    except Exception:
        return RedirectResponse(url=f"/admin/categories?err={t['flash_cat_exists']}", status_code=303)

@app.post("/admin/categories/delete/{cat_id}")
async def admin_category_delete(request: Request, cat_id: int):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    t = admin_translations.get_admin_text(get_admin_lang(request))
    database.delete_category(cat_id)
    return RedirectResponse(url=f"/admin/categories?msg={t['flash_cat_deleted']}", status_code=303)

# Admin: Messages
@app.get("/admin/messages", response_class=HTMLResponse)
async def admin_messages_page(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    messages = database.get_messages(limit=100)
    unread_count = database.count_unread_messages()
    return templates.TemplateResponse(
        request=request,
        name="admin/messages.html",
        context={
            "active_page": "messages",
            "messages": messages,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

@app.get("/admin/messages/{msg_id}", response_class=HTMLResponse)
async def admin_message_detail(request: Request, msg_id: int):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    msg = database.get_message_by_id(msg_id)
    if not msg:
        return RedirectResponse(url=f"/admin/messages?err={t['flash_msg_not_found']}", status_code=303)
    
    # Mark as read
    database.mark_message_read(msg_id)
    unread_count = database.count_unread_messages()

    return templates.TemplateResponse(
        request=request,
        name="admin/message_detail.html",
        context={
            "active_page": "messages",
            "msg": msg,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": None,
            "error": None
        }
    )

@app.post("/admin/messages/delete/{msg_id}")
async def admin_message_delete(request: Request, msg_id: int):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    t = admin_translations.get_admin_text(get_admin_lang(request))
    database.delete_message(msg_id)
    return RedirectResponse(url=f"/admin/messages?msg={t['flash_msg_deleted']}", status_code=303)

# Admin: Settings
@app.get("/admin/settings", response_class=HTMLResponse)
async def admin_settings_page(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    settings = database.get_settings()
    unread_count = database.count_unread_messages()
    return templates.TemplateResponse(
        request=request,
        name="admin/settings.html",
        context={
            "active_page": "settings",
            "settings": settings,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

@app.post("/admin/settings")
async def admin_settings_save(
    request: Request,
    currency_usd: str = Form(...),
    currency_rub: str = Form(...),
    currency_eur: str = Form(...),
    telegram_link: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    google_play_link: Optional[str] = Form(""),
    app_store_link: Optional[str] = Form(""),
    apk_download_link: Optional[str] = Form(""),
    stats_title_uz: Optional[str] = Form(""),
    stats_title_ru: Optional[str] = Form(""),
    stats_infected: Optional[str] = Form(""),
    stats_recovered: Optional[str] = Form(""),
    stats_died: Optional[str] = Form("")
):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    settings_data = {
        "currency_usd": currency_usd.strip(),
        "currency_rub": currency_rub.strip(),
        "currency_eur": currency_eur.strip(),
        "telegram_link": telegram_link.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "google_play_link": (google_play_link or "").strip(),
        "app_store_link": (app_store_link or "").strip(),
        "apk_download_link": (apk_download_link or "").strip()
    }
    if stats_title_uz:
        settings_data["stats_title_uz"] = stats_title_uz.strip()
    if stats_title_ru:
        settings_data["stats_title_ru"] = stats_title_ru.strip()
    if stats_infected:
        settings_data["stats_infected"] = stats_infected.strip()
    if stats_recovered:
        settings_data["stats_recovered"] = stats_recovered.strip()
    if stats_died:
        settings_data["stats_died"] = stats_died.strip()

    t = admin_translations.get_admin_text(get_admin_lang(request))
    database.update_settings(settings_data)

    return RedirectResponse(url=f"/admin/settings?msg={t['flash_settings_saved']}", status_code=303)

@app.post("/admin/change-password")
async def admin_change_password(
    request: Request,
    new_username: str = Form(...),
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...)
):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    t = admin_translations.get_admin_text(get_admin_lang(request))
    admin_user = database.get_first_user()
    if not admin_user:
        return RedirectResponse(url=f"/admin/settings?err={t['flash_user_not_found']}", status_code=303)
    
    current_username = admin_user["username"]
    
    # Verify current password
    if not database.verify_user(current_username, current_password):
        return RedirectResponse(url=f"/admin/settings?err={t['flash_wrong_pass']}", status_code=303)
    
    if new_password != confirm_password:
        return RedirectResponse(url=f"/admin/settings?err={t['flash_pass_mismatch']}", status_code=303)
    
    if len(new_password) < 4:
        return RedirectResponse(url=f"/admin/settings?err={t['flash_pass_short']}", status_code=303)
    
    database.update_admin_credentials(current_username, new_password, new_username)
    return RedirectResponse(url=f"/admin/settings?msg={t['flash_creds_updated']}", status_code=303)

# Admin: Ads / Reklamalar
@app.get("/admin/ads", response_class=HTMLResponse)
async def admin_ads_page(request: Request):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    admin_lang = get_admin_lang(request)
    t = admin_translations.get_admin_text(admin_lang)
    ads = database.get_ads()
    unread_count = database.count_unread_messages()
    return templates.TemplateResponse(
        request=request,
        name="admin/ads.html",
        context={
            "active_page": "ads",
            "ads": ads,
            "unread_count": unread_count,
            "t": t,
            "admin_lang": admin_lang,
            "message": request.query_params.get("msg"),
            "error": request.query_params.get("err")
        }
    )

@app.post("/admin/ads")
async def admin_ads_save(
    request: Request,
    ad_top_title: Optional[str] = Form(""),
    ad_top_text: Optional[str] = Form(""),
    ad_top_link: Optional[str] = Form(""),
    ad_top_image: Optional[str] = Form(""),
    ad_top_file: Optional[UploadFile] = File(None),
    ad_top_active: Optional[int] = Form(0),
    ad_side_title: Optional[str] = Form(""),
    ad_side_text: Optional[str] = Form(""),
    ad_side_link: Optional[str] = Form(""),
    ad_side_image: Optional[str] = Form(""),
    ad_side_file: Optional[UploadFile] = File(None),
    ad_side_active: Optional[int] = Form(0)
):
    if not is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    # Process top banner file upload
    final_top_image = ad_top_image or ""
    if ad_top_file and ad_top_file.filename:
        file_ext = Path(ad_top_file.filename).suffix
        safe_filename = f"ad_top_{uuid.uuid4().hex[:8]}{file_ext}"
        destination = BASE_DIR / "uploads" / safe_filename
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(ad_top_file.file, buffer)
        final_top_image = f"uploads/{safe_filename}"

    # Process side banner file upload
    final_side_image = ad_side_image or ""
    if ad_side_file and ad_side_file.filename:
        file_ext = Path(ad_side_file.filename).suffix
        safe_filename = f"ad_side_{uuid.uuid4().hex[:8]}{file_ext}"
        destination = BASE_DIR / "uploads" / safe_filename
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(ad_side_file.file, buffer)
        final_side_image = f"uploads/{safe_filename}"

    database.update_settings({
        "ad_top_title": ad_top_title.strip() if ad_top_title else "",
        "ad_top_text": ad_top_text.strip() if ad_top_text else "",
        "ad_top_link": ad_top_link.strip() if ad_top_link else "",
        "ad_top_image": final_top_image,
        "ad_top_active": "1" if ad_top_active else "0",
        "ad_side_title": ad_side_title.strip() if ad_side_title else "",
        "ad_side_text": ad_side_text.strip() if ad_side_text else "",
        "ad_side_link": ad_side_link.strip() if ad_side_link else "",
        "ad_side_image": final_side_image,
        "ad_side_active": "1" if ad_side_active else "0"
    })

    t = admin_translations.get_admin_text(get_admin_lang(request))
    return RedirectResponse(url=f"/admin/ads?msg={t['flash_ads_saved']}", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
