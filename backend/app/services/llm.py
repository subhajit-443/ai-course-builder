import json
import logging
from typing import List, Optional
from app.config import settings
from app.schemas import (
    AICourseOutline,
    AIModuleOutline,
    AILessonOutline,
    AIQuizList,
    AIQuizQuestion,
)

logger = logging.getLogger("llm_service")

# Bloom's Taxonomy Verbs for Fallback & Context Generation
BLOOMS_TAXONOMY_VERBS = {
    "Beginner": ["Remember", "Understand", "Identify", "Describe"],
    "Intermediate": ["Apply", "Analyze", "Implement", "Differentiate"],
    "Advanced": ["Evaluate", "Create", "Synthesize", "Architect"]
}


def _get_openai_client():
    """Initializes and returns OpenAI client if key is available."""
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.startswith("your_openai"):
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=settings.OPENAI_API_KEY)
    except Exception as e:
        logger.warning(f"Failed to initialize OpenAI client: {e}")
        return None


# ==========================================
# 1. COURSE OUTLINE GENERATION
# ==========================================
def generate_course_outline_llm(
    topic: str,
    difficulty_level: str,
    target_audience: str,
    num_modules: int = 4,
    lessons_per_module: int = 3
) -> AICourseOutline:
    """Generates structured course outline grounded in Bloom's Taxonomy."""
    client = _get_openai_client()

    if client:
        system_prompt = (
            "You are an expert Instructional Designer and EdTech Curriculum Architect. "
            "Generate a highly structured, pedagogical course outline grounded in Bloom's Taxonomy. "
            "Ensure learning objectives explicitly use Bloom's Taxonomy cognitive verbs "
            "(e.g., 'Understand...', 'Apply...', 'Analyze...', 'Evaluate...')."
        )

        user_prompt = (
            f"Create a {difficulty_level} course titled for topic: '{topic}'.\n"
            f"Target Audience: {target_audience}\n"
            f"Number of Modules: {num_modules}\n"
            f"Lessons per Module: {lessons_per_module}\n\n"
            "Return valid JSON matching the schema:\n"
            "{\n"
            '  "title": "Course Title",\n'
            '  "description": "Course Overview",\n'
            '  "modules": [\n'
            '    {\n'
            '      "title": "Module Title",\n'
            '      "summary": "Module Summary",\n'
            '      "lessons": [\n'
            '        {"title": "Lesson Title", "learning_objective": "Bloom\'s taxonomy objective"}\n'
            '      ]\n'
            '    }\n'
            '  ]\n'
            "}"
        )

        try:
            # Try structured outputs or standard completion parsing
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
            )
            raw_json = response.choices[0].message.content
            parsed = json.loads(raw_json)
            return AICourseOutline(**parsed)
        except Exception as e:
            logger.error(f"OpenAI call failed, falling back to smart generator: {e}")

    # Fallback Smart Generator if OpenAI Key is missing or call fails
    return _fallback_course_outline(topic, difficulty_level, target_audience, num_modules, lessons_per_module)


def _fallback_course_outline(
    topic: str,
    difficulty: str,
    audience: str,
    num_modules: int,
    lessons_per_module: int
) -> AICourseOutline:
    """Deterministic fallback generator structured with Bloom's Taxonomy."""
    verbs = BLOOMS_TAXONOMY_VERBS.get(difficulty, BLOOMS_TAXONOMY_VERBS["Intermediate"])
    topic_clean = " ".join(w.capitalize() for w in topic.split() if w) or topic

    lesson_themes = [
        [
            f"Foundations & Core Architecture of {topic_clean}",
            f"Configuring Data Interfaces & Models for {topic_clean}",
            f"Workflow Execution & Environment Setup for {topic_clean}",
            f"Fundamental Protocols in {topic_clean}",
            f"Core Diagnostics & Tooling for {topic_clean}"
        ],
        [
            f"Implementing Core Pipelines & Patterns in {topic_clean}",
            f"State Management & Asynchronous Workflows in {topic_clean}",
            f"Error Boundaries & Resilient Exception Handling for {topic_clean}",
            f"Integration Strategies for {topic_clean} Services",
            f"Data Transformation & Validation Techniques"
        ],
        [
            f"Advanced Performance Optimization for {topic_clean}",
            f"Production Validation & Automated Testing in {topic_clean}",
            f"Security Standards & Access Control in {topic_clean}",
            f"Concurrency Control & Scalability in {topic_clean}",
            f"Monitoring, Metrics & Telemetry for {topic_clean}"
        ],
        [
            f"End-to-End Capstone Project for {topic_clean}",
            f"Deploying & Containerizing {topic_clean} Solutions",
            f"Benchmarking & High-Availability Operations for {topic_clean}",
            f"Continuous Integration & Delivery Pipelines",
            f"Future Trends & Architecture Evolution in {topic_clean}"
        ]
    ]

    modules = []
    for m in range(1, num_modules + 1):
        verb = verbs[(m - 1) % len(verbs)]
        mod_title = f"Module {m}: Core Principles & Fundamentals of {topic_clean}" if m == 1 else \
                    f"Module {m}: {verb}ing Advanced {topic_clean} Techniques" if m < num_modules else \
                    f"Module {m}: Capstone & Practical Mastery of {topic_clean}"

        m_themes = lesson_themes[(m - 1) % len(lesson_themes)]
        lessons = []
        for l in range(1, lessons_per_module + 1):
            l_verb = verbs[(l - 1) % len(verbs)]
            theme_title = m_themes[(l - 1) % len(m_themes)]
            les_title = f"Lesson {m}.{l}: {theme_title}"

            learning_obj = f"By the end of this lesson, learners will be able to {l_verb.lower()} the core mechanics of '{theme_title}' in real-world software scenarios for {audience}."

            lessons.append(AILessonOutline(
                title=les_title,
                learning_objective=learning_obj
            ))

        modules.append(AIModuleOutline(
            title=mod_title,
            summary=f"Comprehensive module designed to help {audience} {verb.lower()} foundational and practical aspects of {topic_clean}.",
            lessons=lessons
        ))

    return AICourseOutline(
        title=f"Mastering {topic_clean}: Comprehensive {difficulty} Guide",
        description=f"An interactive, step-by-step masterclass tailored for {audience} covering key methodologies, practical applications, and mastery of {topic_clean}.",
        modules=modules
    )


# ==========================================
# 2. LESSON CONTENT GENERATION & REFINEMENT
# ==========================================
def generate_lesson_content_llm(
    course_title: str,
    module_title: str,
    lesson_title: str,
    learning_objective: str,
    difficulty: str
) -> str:
    """Generates full Markdown lesson content with code samples & explanations."""
    client = _get_openai_client()

    if client:
        system_prompt = (
            "You are a Senior Principal Educator, Curriculum Architect, and Lead Software Architect. "
            "Your task is to write an extraordinarily thorough, highly descriptive, and comprehensive textbook-level lesson in Markdown. "
            "DO NOT write brief summaries. Provide deep conceptual explanations, real-world industry background, production-grade code, ASCII diagrams, "
            "comparison tables, security/performance considerations, and step-by-step hands-on exercises.\n\n"
            "Structure the lesson into the following mandatory sections:\n"
            "1. 🎯 Executive Overview & Prerequisites\n"
            "2. 💡 Deep-Dive Theoretical Framework & Industry Background\n"
            "3. 🏗️ System Architecture & Data Flow Topology (ASCII Diagram)\n"
            "4. 💻 Production-Ready Code Implementation (Full working code with type hints, docstrings, and error handling)\n"
            "5. 🧪 Unit Tests & Verification Suite\n"
            "6. ⚠️ Pitfalls, Security Best Practices & Trade-offs (Comparative Table)\n"
            "7. 📌 Key Summary & Self-Assessment Challenge\n"
        )

        user_prompt = (
            f"Course Title: {course_title}\n"
            f"Module Title: {module_title}\n"
            f"Lesson Title: {lesson_title}\n"
            f"Target Level: {difficulty}\n"
            f"Learning Objective: {learning_objective}\n\n"
            "Write an extensive, highly descriptive, in-depth lesson in Markdown. "
            "Make sure every concept is explained in detail with real-world examples and production code."
        )

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI lesson generation failed, using fallback: {e}")

    # Fallback Markdown Generator: Highly Descriptive & Detailed Template
    import re
    clean_words = [re.sub(r'[^a-zA-Z0-9]', '', w) for w in lesson_title.split()]
    clean_words = [w for w in clean_words if w]
    class_name = "".join(w.capitalize() for w in clean_words) or "LessonProcessor"
    fn_name = "_".join(w.lower() for w in clean_words) or "process_lesson"

    return f"""# {lesson_title}

> **Target Level:** `{difficulty}` | **Module Context:** *{module_title}*  
> **Learning Objective:** {learning_objective}

---

## 🎯 Executive Overview & Prerequisites

Welcome to **{lesson_title}**, an essential module in the masterclass *{course_title}*. 

This lesson provides an in-depth, production-ready guide designed to bridge high-level architectural theory with practical software engineering. By examining the underlying mechanics of **{lesson_title}**, you will acquire actionable skills required to design, implement, and maintain scalable systems.

### What You Will Learn
1. **Core Domain Foundations:** Master the theoretical principles and mathematical/logical abstractions governing **{lesson_title}**.
2. **System Topology & Data Flow:** Analyze component interactions and data pipelines through architectural diagrams.
3. **Production Implementation:** Construct robust, typed, and fully documented Python software components.
4. **Resiliency & Testing:** Implement error boundaries, comprehensive unit testing, and telemetry logging.
5. **Industry Trade-Offs:** Evaluate performance bottlenecks, security vulnerabilities, and architectural trade-offs.

---

## 💡 Deep-Dive Theoretical Framework & Industry Background

### 1. The Engineering Imperative for {lesson_title}
In modern software engineering, failing to properly handle **{lesson_title}** leads to unexpected system degradation, race conditions, and unhandled runtime exceptions. Establishing clear separation of concerns ensures that components remain modular, testable, and maintainable.

### 2. Core Pillars of Execution
To fulfill the primary learning objective (*"{learning_objective}"*), we establish three mandatory operational pillars:

- **Pillar 1: Typed Contracts & Deterministic Interfaces**  
  Every request entering `{class_name}` must undergo strict validation before passing downstream. This prevents silent failure states and guarantees deterministic execution.

- **Pillar 2: State Immutability & Concurrency Control**  
  Managing state transitions predictably is critical when building systems for *{course_title}*. Shared state should be encapsulated within immutable data structures or protected by concurrency locks.

- **Pillar 3: Telemetry & Fail-Safe Observability**  
  Observability is built into the core design. Detailed execution logs, timing metrics, and structured error responses ensure seamless debugging in production environments.

---

## 🏗️ System Architecture & Data Flow Topology

The flowchart below illustrates the end-to-end lifecycle when executing **{lesson_title}**:

```
 ┌───────────────────────────────────────────────────────────┐
 │               Client Application / API Consumer           │
 └─────────────────────────────┬─────────────────────────────┘
                               │ Request Payload
                               ▼
 ┌───────────────────────────────────────────────────────────┐
 │               Ingress Validation Layer                    │
 │               - Type Checks & Schema Enforcement          │
 └─────────────────────────────┬─────────────────────────────┘
                               │ Validated Context
                               ▼
 ┌───────────────────────────────────────────────────────────┐
 │             {class_name} Core Engine ({fn_name})           │
 │               - Business Logic & Objective Handler        │
 │               - Goal: {learning_objective}                │
 └─────────────────────────────┬─────────────────────────────┘
                               │ Response Payload
                               ▼
 ┌───────────────────────────────────────────────────────────┐
 │             Structured Response & Telemetry Output        │
 └───────────────────────────────────────────────────────────┘
```

---

## 💻 Production-Ready Code Implementation

Below is a complete, production-grade Python module illustrating the architecture for **{lesson_title}**:

```python
# =====================================================================
# Production Module: {lesson_title}
# Course: {course_title}
# Objective: {learning_objective}
# =====================================================================

import logging
import time
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime

# Setup Telemetry Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("{fn_name}_service")


@dataclass
class {class_name}Config:
    \"\"\"Configuration schema for {class_name}.\"\"\"
    context_name: str = "{course_title}"
    max_retries: int = 3
    timeout_seconds: float = 5.0
    enable_detailed_telemetry: bool = True


@dataclass
class ExecutionResult:
    \"\"\"Standardized response envelope for {lesson_title}.\"\"\"
    success: bool
    status_code: int
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class {class_name}:
    \"\"\"
    Enterprise Service Handler for {lesson_title}.
    Primary Goal: {learning_objective}
    \"\"\"

    def __init__(self, config: Optional[{class_name}Config] = None):
        self.config = config or {class_name}Config()
        self.is_active = True
        logger.info(f"[{class_name}] Initialized service bound to context: '{{self.config.context_name}}'")

    def validate_payload(self, payload: Dict[str, Any]) -> bool:
        \"\"\"Validates incoming parameters before execution.\"\"\"
        if not isinstance(payload, dict):
            raise TypeError("Payload must be a dictionary.")
        if "data" not in payload and "items" not in payload:
            logger.warning(f"[{class_name}] Payload missing recommended data fields.")
        return True

    def {fn_name}(self, payload: Dict[str, Any]) -> ExecutionResult:
        \"\"\"
        Executes the primary workflow for {lesson_title}.
        
        Args:
            payload: Input parameter map.
            
        Returns:
            ExecutionResult containing execution status and telemetry metrics.
        \"\"\"
        start_time = time.perf_counter()
        
        try:
            # 1. Validation Ingress
            self.validate_payload(payload)
            logger.info(f"[{class_name}] Processing {lesson_title} request...")

            # 2. Core Business Logic Processing
            processed_data = {{
                "course": "{course_title}",
                "module": "{module_title}",
                "lesson": "{lesson_title}",
                "target_objective": "{learning_objective}",
                "input_sample": payload.get("data", "Default Payload"),
                "processed_items_count": len(payload.get("items", [1, 2, 3])),
                "execution_mode": "Production"
            }}

            elapsed_ms = (time.perf_counter() - start_time) * 1000
            processed_data["execution_time_ms"] = round(elapsed_ms, 3)

            logger.info(f"[{class_name}] Successfully completed workflow in {{elapsed_ms:.2f}}ms")

            return ExecutionResult(
                success=True,
                status_code=200,
                message=f"Successfully executed {lesson_title}",
                data=processed_data
            )

        except Exception as err:
            logger.error(f"[{class_name}] Error executing {lesson_title}: {{err}}", exc_info=True)
            return ExecutionResult(
                success=False,
                status_code=500,
                message=f"Execution failure in {lesson_title}: {{str(err)}}",
                data={{"error_type": type(err).__name__}}
            )


# --- Example Demonstration Execution ---
if __name__ == "__main__":
    config = {class_name}Config(enable_detailed_telemetry=True)
    service = {class_name}(config)

    sample_request = {{
        "data": "Sample production input for {lesson_title}",
        "items": ["Component A", "Component B", "Component C"]
    }}

    result = service.{fn_name}(sample_request)
    print("\n--- Execution Output Envelope ---")
    print(f"Status: {{result.status_code}} | Success: {{result.success}}")
    print(f"Message: {{result.message}}")
    print(f"Payload Details: {{result.data}}")
```

---

## 🧪 Unit Tests & Verification Suite

To verify system correctness, run the following automated test suite:

```python
import unittest

class Test{class_name}(unittest.TestCase):
    def setUp(self):
        self.service = {class_name}()

    def test_successful_execution(self):
        payload = {{"data": "Test Data"}}
        result = self.service.{fn_name}(payload)
        self.assertTrue(result.success)
        self.assertEqual(result.status_code, 200)
        self.assertIn("execution_time_ms", result.data)

    def test_invalid_payload_type(self):
        result = self.service.{fn_name}("invalid_string_payload")
        self.assertFalse(result.success)
        self.assertEqual(result.status_code, 500)

if __name__ == "__main__":
    unittest.main()
```

---

## ⚠️ Pitfalls, Security Best Practices & Trade-offs

| Engineering Dimension | Recommended Best Practice | Anti-Pattern to Avoid |
| :--- | :--- | :--- |
| **Type Safety** | Utilize `@dataclass` or Pydantic models for request contracts | Passing untyped generic `dict` objects deep into business logic |
| **Exception Boundaries** | Catch specific domain errors and wrap in standardized response envelopes | Swallowing exceptions silently with `except: pass` |
| **Concurrency** | Ensure state mutators are protected by thread locks | Accessing shared mutable state across async coroutines without synchronization |
| **Security** | Validate and sanitize all external user inputs prior to processing | Passing raw user inputs directly into system commands or queries |

---

## 📌 Key Summary & Self-Assessment Challenge

### Key Takeaways
1. **Separation of Concerns:** Keep payload validation, business logic, and error handling decoupled.
2. **Observability:** Instrument components with timing logs and standardized result envelopes.
3. **Objective Achieved:** You have established the full architecture required for: *"{learning_objective}"*.

### Self-Assessment Challenge
- **Hands-on Exercise:** Modify `{class_name}.{fn_name}()` to add an asymmetric encryption check or secondary data transformer step, and run `Test{class_name}` to verify that test assertions pass cleanly!
"""


def refine_lesson_content_llm(
    current_content: str,
    prompt: str = "",
    preset_action: Optional[str] = None
) -> str:
    """Refines Markdown lesson content based on preset action or custom prompt."""
    action_instruction = ""
    if preset_action == "Simplify Tone":
        action_instruction = "Simplify the tone, use clear analogies, and make it beginner-friendly."
    elif preset_action == "Add Code Examples":
        action_instruction = "Add rich, working code examples with line-by-line comments and output previews."
    elif preset_action == "Expand Details":
        action_instruction = "Expand into deeper technical detail, edge cases, performance tips, and architectural trade-offs."
    elif prompt:
        action_instruction = prompt
    else:
        action_instruction = "Improve readability, structure, and formatting."

    client = _get_openai_client()
    if client:
        system_prompt = (
            "You are an expert EdTech content editor. Rewrite and refine the provided lesson Markdown "
            f"according to this request: {action_instruction}\n"
            "Maintain valid Markdown formatting."
        )

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Current Content:\n\n{current_content}"}
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI refinement failed, using local refinement: {e}")

    # Fallback Local Refinement Engine
    added_section = f"\n\n---\n\n### 🚀 Refinement Update ({preset_action or 'Custom Refinement'})\n"
    if preset_action == "Simplify Tone":
        added_section += "> **Analogy Note:** Think of this process like an automated assembly line—each component inspects the incoming data before passing it down the pipeline."
    elif preset_action == "Add Code Examples":
        added_section += "```python\n# Extended Example\ndef verify_system_health():\n    return {'status': 'healthy', 'uptime_ms': 1000}\n```"
    elif preset_action == "Expand Details":
        added_section += "- **Performance Considerations:** Always optimize payload sizes and utilize connection pooling for high-concurrency environments.\n- **Security:** Sanitize inputs and enforce token expiration."
    else:
        added_section += f"> **Note:** Content updated based on: *{prompt}*"

    return current_content + added_section


# ==========================================
# 3. QUIZ GENERATION
# ==========================================
def generate_quiz_llm(
    module_title: str,
    module_summary: str,
    lessons_info: List[str]
) -> AIQuizList:
    """Generates structured multiple-choice quiz questions for a module."""
    client = _get_openai_client()

    if client:
        system_prompt = (
            "You are an expert assessment specialist. Generate 3 high-quality multiple choice questions "
            "testing understanding of the provided module content. "
            "Ensure options are distinct, only 1 option is correct, and provide a clear explanation."
        )

        user_prompt = (
            f"Module Title: {module_title}\n"
            f"Module Summary: {module_summary}\n"
            f"Lessons Covered: {', '.join(lessons_info)}\n\n"
            "Return valid JSON matching schema:\n"
            "{\n"
            '  "quizzes": [\n'
            '    {\n'
            '      "question": "Question text",\n'
            '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
            '      "correct_answer": "Option A",\n'
            '      "explanation": "Why Option A is correct"\n'
            '    }\n'
            '  ]\n'
            "}"
        )

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
            )
            parsed = json.loads(response.choices[0].message.content)
            return AIQuizList(**parsed)
        except Exception as e:
            logger.error(f"OpenAI quiz generation failed, using fallback: {e}")

    # Fallback Quiz Generator: Dynamically tailored to module & lesson topics
    lesson_1 = lessons_info[0] if lessons_info else f"{module_title} Core Concepts"
    lesson_2 = lessons_info[1] if len(lessons_info) > 1 else (lessons_info[0] if lessons_info else f"{module_title} Practical Application")

    return AIQuizList(
        quizzes=[
            AIQuizQuestion(
                question=f"What is the primary objective of Module '{module_title}'?",
                options=[
                    f"To master the core principles, architecture, and workflow of {module_title}",
                    f"To bypass data validation when handling {module_title} payloads",
                    "To duplicate redundant logic across unrelated services",
                    "To disable authentication and token validation in production"
                ],
                correct_answer=f"To master the core principles, architecture, and workflow of {module_title}",
                explanation=f"'{module_title}' focuses on establishing scalable, clean architectural principles and resilient execution."
            ),
            AIQuizQuestion(
                question=f"Regarding '{lesson_1}', which implementation approach ensures system stability?",
                options=[
                    f"Implementing typed interfaces and explicit error boundaries for {lesson_1}",
                    f"Hardcoding dynamic parameters directly inside {lesson_1} execution paths",
                    "Swallowing unexpected exceptions silently without logging or alerts",
                    "Executing unvalidated raw input strings in the main application loop"
                ],
                correct_answer=f"Implementing typed interfaces and explicit error boundaries for {lesson_1}",
                explanation=f"Applying typed interfaces for '{lesson_1}' prevents runtime unexpected types and enhances testability."
            ),
            AIQuizQuestion(
                question=f"When integrating concepts from '{lesson_2}', how should state and data flow be managed?",
                options=[
                    f"Maintaining predictable state flow with clean separation of concerns for {lesson_2}",
                    "Mutating global shared variables concurrently across worker threads",
                    "Storing sensitive user credentials in plain text local storage",
                    "Ignoring API response codes and assuming all requests succeed"
                ],
                correct_answer=f"Maintaining predictable state flow with clean separation of concerns for {lesson_2}",
                explanation=f"Decoupled state management in '{lesson_2}' ensures predictability, maintainability, and clean architecture."
            )
        ]
    )
