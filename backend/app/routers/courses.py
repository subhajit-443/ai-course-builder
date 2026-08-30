from typing import List
# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException, status
# pyrefly: ignore [missing-import]
from fastapi.responses import PlainTextResponse
# pyrefly: ignore [missing-import]
from sqlmodel import Session, select

from app.database import get_db
from app.models import User, Course, Module, Lesson, Quiz
from app.schemas import (
    CourseGenerateRequest,
    CourseResponse,
    CourseSummaryResponse,
)
from app.security import get_current_user
from app.services.llm import generate_course_outline_llm

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.post("/generate-outline", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def generate_course_outline(
    req: CourseGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates syllabus outline and stores Course, Modules, and Lessons under authenticated user."""
    # Call LLM service for course syllabus
    ai_outline = generate_course_outline_llm(
        topic=req.topic,
        difficulty_level=req.difficulty_level,
        target_audience=req.target_audience,
        num_modules=req.num_modules,
        lessons_per_module=req.lessons_per_module,
    )

    # 1. Create Course Record
    course = Course(
        user_id=current_user.id,
        title=ai_outline.title,
        description=ai_outline.description,
        target_audience=req.target_audience,
        difficulty_level=req.difficulty_level,
    )
    db.add(course)
    db.commit()
    db.refresh(course)

    # 2. Create Modules and Lessons
    for m_idx, mod_data in enumerate(ai_outline.modules, start=1):
        db_module = Module(
            course_id=course.id,
            title=mod_data.title,
            summary=mod_data.summary,
            order_index=m_idx,
        )
        db.add(db_module)
        db.commit()
        db.refresh(db_module)

        for l_idx, les_data in enumerate(mod_data.lessons, start=1):
            db_lesson = Lesson(
                module_id=db_module.id,
                title=les_data.title,
                learning_objective=les_data.learning_objective,
                content_markdown="",
                order_index=l_idx,
                is_generated=False,
            )
            db.add(db_lesson)

    db.commit()
    db.refresh(course)

    # Re-fetch nested course structure
    return get_course_by_id(course.id, db=db, current_user=current_user)


@router.get("/", response_model=List[CourseSummaryResponse])
def get_user_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns list of courses created by the current authenticated user."""
    statement = select(Course).where(Course.user_id == current_user.id).order_by(Course.created_at.desc())
    courses = db.exec(statement).all()

    summaries = []
    for c in courses:
        modules = db.exec(select(Module).where(Module.course_id == c.id)).all()
        m_count = len(modules)
        l_count = 0
        for m in modules:
            lessons = db.exec(select(Lesson).where(Lesson.module_id == m.id)).all()
            l_count += len(lessons)

        summaries.append(
            CourseSummaryResponse(
                id=c.id,
                user_id=c.user_id,
                title=c.title,
                description=c.description,
                target_audience=c.target_audience,
                difficulty_level=c.difficulty_level,
                created_at=c.created_at,
                module_count=m_count,
                lesson_count=l_count,
            )
        )
    return summaries


@router.get("/{course_id}", response_model=CourseResponse)
def get_course_by_id(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns complete nested course hierarchy for user's course."""
    course = db.get(Course, course_id)
    if not course or course.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found or access denied"
        )

    # Fetch modules, lessons, quizzes explicitly for schema response
    modules = db.exec(select(Module).where(Module.course_id == course.id).order_by(Module.order_index)).all()
    for m in modules:
        m.lessons = db.exec(select(Lesson).where(Lesson.module_id == m.id).order_by(Lesson.order_index)).all()
        m.quizzes = db.exec(select(Quiz).where(Quiz.module_id == m.id)).all()

    course.modules = modules
    return course


@router.get("/{course_id}/export")
def export_course_markdown(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Exports full compiled course as a single Markdown document."""
    course = get_course_by_id(course_id, db=db, current_user=current_user)

    doc = []
    doc.append(f"# {course.title}\n")
    doc.append(f"**Target Audience:** {course.target_audience}  ")
    doc.append(f"**Difficulty Level:** {course.difficulty_level}  ")
    doc.append(f"**Created Date:** {course.created_at.strftime('%Y-%m-%d')}\n")
    doc.append(f"## 📖 Course Overview\n{course.description}\n")
    doc.append("---\n")

    doc.append("## 📋 Table of Contents\n")
    for m in course.modules:
        doc.append(f"- **Module {m.order_index}: {m.title}**")
        for l in m.lessons:
            doc.append(f"  - Lesson {m.order_index}.{l.order_index}: {l.title}")
    doc.append("\n---\n")

    for m in course.modules:
        doc.append(f"# Module {m.order_index}: {m.title}\n")
        doc.append(f"*{m.summary}*\n")

        for l in m.lessons:
            doc.append(f"## Lesson {m.order_index}.{l.order_index}: {l.title}\n")
            doc.append(f"> **Learning Objective:** {l.learning_objective}\n")
            if l.content_markdown and l.content_markdown.strip():
                doc.append(l.content_markdown.strip() + "\n")
            else:
                doc.append("*[Lesson content has not been generated yet.]*\n")
            doc.append("\n---\n")

        if m.quizzes:
            doc.append(f"### 📝 Knowledge Check: Module {m.order_index}\n")
            for q_idx, q in enumerate(m.quizzes, start=1):
                doc.append(f"**Q{q_idx}. {q.question}**")
                for opt in q.options:
                    mark = "✓" if opt == q.correct_answer else " "
                    doc.append(f"- [{mark}] {opt}")
                doc.append(f"\n*Explanation:* {q.explanation}\n")
            doc.append("\n---\n")

    compiled_markdown = "\n".join(doc)
    return PlainTextResponse(content=compiled_markdown, media_type="text/markdown")
