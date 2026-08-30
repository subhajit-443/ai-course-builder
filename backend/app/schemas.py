from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


# ==========================================
# AUTH SCHEMAS
# ==========================================
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, description="Password must be at least 6 characters")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class GoogleLoginRequest(BaseModel):
    email: EmailStr
    credential: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    email: Optional[str] = None


# ==========================================
# COURSE & LESSON GENERATION SCHEMAS
# ==========================================
class CourseGenerateRequest(BaseModel):
    topic: str = Field(..., description="Main topic or subject of the course")
    difficulty_level: str = Field("Intermediate", description="Beginner, Intermediate, or Advanced")
    target_audience: str = Field("General Learners", description="Target audience background")
    num_modules: int = Field(4, ge=2, le=8, description="Number of modules")
    lessons_per_module: int = Field(3, ge=2, le=5, description="Lessons per module")


class LessonRefineRequest(BaseModel):
    prompt: Optional[str] = Field(default="", description="Specific refinement instruction")
    preset_action: Optional[str] = Field(
        default=None,
        description="Quick action e.g. Simplify Tone, Add Code Examples, Expand Details"
    )


class LessonUpdateRequest(BaseModel):
    content_markdown: str


# ==========================================
# RESPONSE SCHEMAS
# ==========================================
class QuizResponse(BaseModel):
    id: int
    module_id: int
    question: str
    options: List[str]
    correct_answer: str
    explanation: str

    class Config:
        from_attributes = True


class LessonResponse(BaseModel):
    id: int
    module_id: int
    title: str
    learning_objective: str
    content_markdown: str
    order_index: int
    is_generated: bool

    class Config:
        from_attributes = True


class ModuleResponse(BaseModel):
    id: int
    course_id: int
    title: str
    summary: str
    order_index: int
    lessons: List[LessonResponse] = []
    quizzes: List[QuizResponse] = []

    class Config:
        from_attributes = True


class CourseResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str
    target_audience: str
    difficulty_level: str
    created_at: datetime
    modules: List[ModuleResponse] = []

    class Config:
        from_attributes = True


class CourseSummaryResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str
    target_audience: str
    difficulty_level: str
    created_at: datetime
    module_count: int = 0
    lesson_count: int = 0

    class Config:
        from_attributes = True


# ==========================================
# LLM STRUCTURED OUTPUT PYDANTIC SCHEMAS
# ==========================================
class AILessonOutline(BaseModel):
    title: str = Field(description="Title of the lesson")
    learning_objective: str = Field(
        description="Bloom's Taxonomy structured objective (e.g. 'Analyze...', 'Apply...')"
    )


class AIModuleOutline(BaseModel):
    title: str = Field(description="Title of the module")
    summary: str = Field(description="Summary of what the module covers")
    lessons: List[AILessonOutline] = Field(description="List of lessons in this module")


class AICourseOutline(BaseModel):
    title: str = Field(description="Comprehensive title for the course")
    description: str = Field(description="Course summary & overview")
    modules: List[AIModuleOutline] = Field(description="Modules in the course")


class AIQuizQuestion(BaseModel):
    question: str = Field(description="The quiz question text")
    options: List[str] = Field(description="4 multiple choice options")
    correct_answer: str = Field(description="The exact text of the correct option")
    explanation: str = Field(description="Detailed explanation for why the answer is correct")


class AIQuizList(BaseModel):
    quizzes: List[AIQuizQuestion] = Field(description="List of quiz questions")
