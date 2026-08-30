from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
# pyrefly: ignore [missing-import]
from sqlmodel import Session, select

# pyrefly: ignore [missing-import]
from app.database import get_db
from app.models import User, Course, Module, Lesson, Quiz
from app.schemas import QuizResponse
from app.security import get_current_user
from app.services.llm import generate_quiz_llm

router = APIRouter(prefix="/modules", tags=["Quizzes"])


@router.post("/{module_id}/generate-quiz", response_model=List[QuizResponse], status_code=status.HTTP_201_CREATED)
def generate_module_quiz(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates structured multiple-choice quiz questions for a module and stores them."""
    module = db.get(Module, module_id)
    if not module:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")

    course = db.get(Course, module.course_id)
    if not course or course.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this module"
        )

    # Delete existing quizzes for this module to avoid duplicates upon re-generation
    existing_quizzes = db.exec(select(Quiz).where(Quiz.module_id == module_id)).all()
    for eq in existing_quizzes:
        db.delete(eq)
    db.commit()

    # Collect lesson titles for context
    lessons = db.exec(select(Lesson).where(Lesson.module_id == module_id)).all()
    lessons_info = [l.title for l in lessons]

    # Call AI quiz service
    ai_quiz_list = generate_quiz_llm(
        module_title=module.title,
        module_summary=module.summary,
        lessons_info=lessons_info
    )

    created_quizzes = []
    for q_data in ai_quiz_list.quizzes:
        quiz = Quiz(
            module_id=module_id,
            question=q_data.question,
            options=q_data.options,
            correct_answer=q_data.correct_answer,
            explanation=q_data.explanation
        )
        db.add(quiz)
        created_quizzes.append(quiz)

    db.commit()
    for q in created_quizzes:
        db.refresh(q)

    return created_quizzes
