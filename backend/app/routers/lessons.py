# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException, status
# pyrefly: ignore [missing-import]
from sqlmodel import Session

from app.database import get_db
from app.models import User, Course, Module, Lesson
from app.schemas import LessonResponse, LessonRefineRequest, LessonUpdateRequest
from app.security import get_current_user
from app.services.llm import generate_lesson_content_llm, refine_lesson_content_llm

router = APIRouter(prefix="/lessons", tags=["Lessons"])


def _verify_lesson_ownership(lesson_id: int, db: Session, current_user: User) -> Lesson:
    """Helper to verify lesson exists and belongs to current authenticated user."""
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")

    module = db.get(Module, lesson.module_id)
    if not module:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent module not found")

    course = db.get(Course, module.course_id)
    if not course or course.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this lesson"
        )
    return lesson


@router.post("/{lesson_id}/generate-content", response_model=LessonResponse)
def generate_lesson_content(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates detailed Markdown content for a specific lesson."""
    lesson = _verify_lesson_ownership(lesson_id, db, current_user)
    module = db.get(Module, lesson.module_id)
    course = db.get(Course, module.course_id)

    # Generate lesson content using LLM service
    content = generate_lesson_content_llm(
        course_title=course.title,
        module_title=module.title,
        lesson_title=lesson.title,
        learning_objective=lesson.learning_objective,
        difficulty=course.difficulty_level,
    )

    lesson.content_markdown = content
    lesson.is_generated = True

    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


@router.post("/{lesson_id}/refine", response_model=LessonResponse)
def refine_lesson_content(
    lesson_id: int,
    req: LessonRefineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Refines existing lesson content via AI instructions or quick actions."""
    lesson = _verify_lesson_ownership(lesson_id, db, current_user)

    if not lesson.content_markdown:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot refine empty lesson. Please generate lesson content first."
        )

    refined_content = refine_lesson_content_llm(
        current_content=lesson.content_markdown,
        prompt=req.prompt or "",
        preset_action=req.preset_action
    )

    lesson.content_markdown = refined_content
    lesson.is_generated = True

    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


@router.put("/{lesson_id}", response_model=LessonResponse)
def update_lesson_content(
    lesson_id: int,
    req: LessonUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Saves manual markdown edits to a lesson."""
    lesson = _verify_lesson_ownership(lesson_id, db, current_user)

    lesson.content_markdown = req.content_markdown
    lesson.is_generated = True

    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson
