from datetime import date
from typing import Optional

from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

import database
from database import get_db
from models import User, Lesson

app = FastAPI(title="Аналитика видеоуроков онлайн-школы живописи")
templates = Jinja2Templates(directory="templates")


# Создаем таблицы при запуске контейнера
@app.on_event("startup")
async def on_startup():
    await database.init_db()


# ---------- 1. Главная ----------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Lesson))
    lessons_count = len(result.scalars().all())

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Главная",
         "active": "index", "lessons_count": lessons_count, "version": "0.0.3"},
    )


# ---------- 2. Статистика ----------
@app.get("/stats", response_class=HTMLResponse)
async def stats(request: Request):
    return templates.TemplateResponse(
        "stats.html",
        {"request": request, "title": "Статистика", "active": "stats"},
    )


# ---------- 3. Библиотека уроков (просмотр списка) ----------
@app.get("/lessons", response_class=HTMLResponse)
async def lessons_list(request: Request, course: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    # Формируем запрос
    query = select(Lesson).options(selectinload(Lesson.author))
    if course:
        query = query.where(Lesson.course == course)

    result = await db.execute(query)
    lessons = result.scalars().all()

    # Получаем уникальные курсы для фильтра (из БД)
    courses_result = await db.execute(select(Lesson.course).distinct())
    courses = [c for c in courses_result.scalars().all() if c]

    return templates.TemplateResponse(
        "lessons.html",
        {"request": request, "title": "Библиотека видео", "active": "lessons",
         "lessons": lessons, "courses": courses,
         "selected_course": course or ""},
    )


# ---------- 4. Форма добавления урока (изменение данных) ----------
@app.get("/lessons/new", response_class=HTMLResponse)
async def new_lesson_form(request: Request):
    return templates.TemplateResponse(
        "new_lesson.html",
        {"request": request, "title": "Управление видео", "active": "new"},
    )


@app.post("/lessons/new")
async def new_lesson_create(
        title: str = Form(...),
        description: str = Form(""),
        course: str = Form(...),
        video_url: str = Form(""),
        views: int = Form(0),
        db: AsyncSession = Depends(get_db)
):
    # Ошибочный сценарий 1
    if not title.strip():
        return RedirectResponse(url="/access-denied?reason=empty_title", status_code=303)


    # Ищем автора (Иванова Анна Д.) в базе, если нет - создаем
    user_result = await db.execute(select(User).where(User.fio == "Иванова Анна Д."))
    user = user_result.scalars().first()

    if not user:
        user = User(fio="Иванова Анна Д.", role="Преподаватель")
        db.add(user)
        await db.commit()
        await db.refresh(user)

    # Создаем сам урок
    new_lesson = Lesson(
        title=title.strip(),
        description=description.strip(),
        course=course.strip(),
        video_url=video_url.strip(),
        views=views,
        status="Ожидает",
        date=date.today(),
        user_id=user.user_id
    )

    db.add(new_lesson)
    await db.commit()
    await db.refresh(new_lesson)  # Чтобы получить video_id для редиректа

    return RedirectResponse(url=f"/lessons/{new_lesson.video_id}", status_code=303)


# ---------- 5. Карточка одного урока (просмотр одной записи) ----------
@app.get("/lessons/{lesson_id}", response_class=HTMLResponse)
async def lesson_details(request: Request, lesson_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Lesson)
        .options(selectinload(Lesson.author))
        .where(Lesson.video_id == lesson_id)
    )
    lesson = result.scalars().first()

    if lesson is None:
        return RedirectResponse(url="/access-denied?reason=not_found", status_code=303)

    return templates.TemplateResponse(
        "lesson_details.html",
        {"request": request, "title": lesson.title,
         "active": "lessons", "lesson": lesson, "author": lesson.author},
    )

# ---------- 6. Страница отказа ----------
@app.get("/access-denied", response_class=HTMLResponse)
async def access_denied(request: Request, reason: Optional[str] = None):
    reasons = {
        "empty_title": "Нельзя добавить урок с пустым названием.",
    }
    message = reasons.get(reason, "Действие отклонено системой.")
    return templates.TemplateResponse(
        "access_denied.html",
        {"request": request, "title": "Отказ", "active": "denied",
         "message": message, "reason": reason or "unknown"},
    )