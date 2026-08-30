/* ==========================================================================
   EDUSTUDIO AI - SINGLE PAGE APPLICATION LOGIC (ES6 JS)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  
  // API Configuration
  const API_BASE_URL = window.location.origin.includes("8000") || window.location.origin.includes("localhost") || window.location.origin.includes("127.0.0.1")
    ? "/api"
    : "http://127.0.0.1:8000/api";

  // Application State
  const state = {
    token: localStorage.getItem("token") || null,
    user: null,
    courses: [],
    currentCourse: null,
    currentLesson: null,
    currentModuleId: null,
    theme: localStorage.getItem("theme") || "dark"
  };

  // Configure Marked.js parser options
  if (window.marked) {
    marked.setOptions({
      gfm: true,
      breaks: true,
      headerIds: true
    });
  }

  // =========================================================================
  // API CLIENT HELPERS
  // =========================================================================
  async function apiRequest(endpoint, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    if (state.token) {
      headers["Authorization"] = `Bearer ${state.token}`;
    }

    const options = { method, headers };
    if (body) {
      options.body = JSON.stringify(body);
    }

    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
      const isJson = response.headers.get("content-type")?.includes("application/json");
      const data = isJson ? await response.json() : await response.text();

      if (!response.ok) {
        const errorMsg = isJson && data.detail ? data.detail : `Server error (${response.status})`;
        if (response.status === 401) {
          handleLogout();
          showAuthModal();
        }
        throw new Error(errorMsg);
      }
      return data;
    } catch (err) {
      showToast(err.message || "Network error occurred", "error");
      throw err;
    }
  }

  // =========================================================================
  // TOAST NOTIFICATIONS
  // =========================================================================
  function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    
    let icon = "fa-circle-info";
    if (type === "success") icon = "fa-circle-check";
    if (type === "error") icon = "fa-circle-exclamation";

    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(10px)";
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  }

  // =========================================================================
  // THEME MANAGEMENT
  // =========================================================================
  const themeToggleBtn = document.getElementById("themeToggle");
  
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
    themeToggleBtn.innerHTML = theme === "dark" 
      ? '<i class="fa-solid fa-sun"></i>' 
      : '<i class="fa-solid fa-moon"></i>';
  }

  themeToggleBtn.addEventListener("click", () => {
    applyTheme(state.theme === "dark" ? "light" : "dark");
  });
  applyTheme(state.theme);

  // =========================================================================
  // TAB NAVIGATION
  // =========================================================================
  const navButtons = document.querySelectorAll(".nav-btn");
  const tabPanes = document.querySelectorAll(".tab-pane");

  function switchTab(tabId) {
    navButtons.forEach(btn => {
      btn.classList.toggle("active", btn.dataset.tab === tabId);
    });
    tabPanes.forEach(pane => {
      pane.classList.toggle("active", pane.id === `tab${capitalize(tabId)}`);
    });

    // Refresh state per tab
    if (tabId === "editor" || tabId === "quizzes" || tabId === "export") {
      fetchCourses();
    }
  }

  navButtons.forEach(btn => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
  }

  // =========================================================================
  // AUTHENTICATION MANAGEMENT
  // =========================================================================
  const authModal = document.getElementById("authModal");
  const openAuthModalBtn = document.getElementById("openAuthModalBtn");
  const closeAuthModalBtn = document.getElementById("closeAuthModalBtn");
  const modalTabBtns = document.querySelectorAll(".modal-tab-btn");
  const loginForm = document.getElementById("loginForm");
  const signupForm = document.getElementById("signupForm");
  const userProfile = document.getElementById("userProfile");
  const userAvatar = document.getElementById("userAvatar");
  const userEmail = document.getElementById("userEmail");
  const logoutBtn = document.getElementById("logoutBtn");

  function showAuthModal() {
    authModal.classList.remove("hidden");
  }

  function hideAuthModal() {
    authModal.classList.add("hidden");
  }

  openAuthModalBtn.addEventListener("click", showAuthModal);
  closeAuthModalBtn.addEventListener("click", hideAuthModal);

  modalTabBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      modalTabBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const mode = btn.dataset.auth;
      loginForm.classList.toggle("hidden", mode !== "login");
      signupForm.classList.toggle("hidden", mode !== "signup");
    });
  });

  const googleSignInBtn = document.getElementById("googleSignInBtn");

  function validateGmail(email) {
    if (!email || !email.toLowerCase().trim().endsWith("@gmail.com")) {
      showToast("Access restricted: Only @gmail.com email addresses are permitted.", "error");
      return false;
    }
    return true;
  }

  googleSignInBtn.addEventListener("click", () => {
    const gEmail = prompt("Google Sign-In: Enter your @gmail.com email address:");
    if (gEmail) {
      if (!validateGmail(gEmail)) return;
      handleGoogleAuthSuccess(gEmail);
    }
  });

  async function handleGoogleAuthSuccess(email) {
    try {
      const data = await apiRequest("/auth/google-login", "POST", { email });
      state.token = data.access_token;
      localStorage.setItem("token", state.token);
      showToast(`Signed in as ${email} via Google!`, "success");
      hideAuthModal();
      await fetchUserProfile();
      await fetchCourses();
    } catch (err) {
      // Handled
    }
  }

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    if (!validateGmail(email)) return;

    try {
      const data = await apiRequest("/auth/login", "POST", { email, password });
      state.token = data.access_token;
      localStorage.setItem("token", state.token);
      showToast("Signed in successfully!", "success");
      hideAuthModal();
      await fetchUserProfile();
      await fetchCourses();
    } catch (err) {
      // Error toast handled by apiRequest
    }
  });

  signupForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("signupEmail").value.trim();
    const password = document.getElementById("signupPassword").value;

    if (!validateGmail(email)) return;

    try {
      await apiRequest("/auth/signup", "POST", { email, password });
      showToast("Account created! Logging in...", "success");
      // Auto login after signup
      const data = await apiRequest("/auth/login", "POST", { email, password });
      state.token = data.access_token;
      localStorage.setItem("token", state.token);
      hideAuthModal();
      await fetchUserProfile();
      await fetchCourses();
    } catch (err) {
      // Error handled
    }
  });

  function handleLogout() {
    state.token = null;
    state.user = null;
    localStorage.removeItem("token");
    openAuthModalBtn.classList.remove("hidden");
    userProfile.classList.add("hidden");
    state.courses = [];
    renderCourseLibrary();
    showToast("Signed out.", "info");
  }

  logoutBtn.addEventListener("click", handleLogout);

  async function fetchUserProfile() {
    if (!state.token) return;
    try {
      const user = await apiRequest("/auth/me");
      state.user = user;
      openAuthModalBtn.classList.add("hidden");
      userProfile.classList.remove("hidden");
      userEmail.textContent = user.email;
      userAvatar.textContent = user.email.charAt(0).toUpperCase();
    } catch (err) {
      handleLogout();
    }
  }

  // Initialize Auth User
  if (state.token) {
    fetchUserProfile();
  }

  // =========================================================================
  // TAB 1: COURSE WIZARD
  // =========================================================================
  const wizardForm = document.getElementById("wizardForm");
  const generateOutlineBtn = document.getElementById("generateOutlineBtn");
  const courseLibraryList = document.getElementById("courseLibraryList");

  wizardForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.token) {
      showToast("Please sign in to generate a course", "info");
      showAuthModal();
      return;
    }

    const payload = {
      topic: document.getElementById("topicInput").value.trim(),
      difficulty_level: document.getElementById("difficultySelect").value,
      target_audience: document.getElementById("audienceInput").value.trim(),
      num_modules: parseInt(document.getElementById("numModules").value, 10),
      lessons_per_module: parseInt(document.getElementById("lessonsPerModule").value, 10),
    };

    generateOutlineBtn.disabled = true;
    generateOutlineBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Generating Syllabus via AI...';

    try {
      const newCourse = await apiRequest("/courses/generate-outline", "POST", payload);
      showToast(`Course "${newCourse.title}" created successfully!`, "success");
      await fetchCourses();
      
      // Auto select and jump to Studio Editor
      state.currentCourse = newCourse;
      switchTab("editor");
      populateCourseSelects();
      document.getElementById("courseSelect").value = newCourse.id;
      loadCourseDetails(newCourse.id);
    } catch (err) {
      // Error handled
    } finally {
      generateOutlineBtn.disabled = false;
      generateOutlineBtn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Generate Course Syllabus';
    }
  });

  async function fetchCourses() {
    if (!state.token) return;
    try {
      state.courses = await apiRequest("/courses/");
      renderCourseLibrary();
      populateCourseSelects();
    } catch (err) {
      // Error handled
    }
  }

  function renderCourseLibrary() {
    if (!state.courses || state.courses.length === 0) {
      courseLibraryList.innerHTML = `
        <div class="empty-state">
          <i class="fa-solid fa-layer-group"></i>
          <p>No courses yet. Generate your first course using the wizard above!</p>
        </div>
      `;
      return;
    }

    courseLibraryList.innerHTML = state.courses.map(c => `
      <div class="course-card-item">
        <div class="course-info">
          <h4>${escapeHtml(c.title)}</h4>
          <p><i class="fa-solid fa-cubes"></i> ${c.module_count} Modules | Created ${new Date(c.created_at).toLocaleDateString()}</p>
        </div>
        <button class="btn btn-secondary btn-sm open-course-btn" data-id="${c.id}">
          Open Studio <i class="fa-solid fa-chevron-right"></i>
        </button>
      </div>
    `).join("");

    document.querySelectorAll(".open-course-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const courseId = parseInt(btn.dataset.id, 10);
        switchTab("editor");
        document.getElementById("courseSelect").value = courseId;
        loadCourseDetails(courseId);
      });
    });
  }

  function populateCourseSelects() {
    const optionsHtml = '<option value="">-- Choose Course --</option>' +
      state.courses.map(c => `<option value="${c.id}">${escapeHtml(c.title)}</option>`).join("");

    document.getElementById("courseSelect").innerHTML = optionsHtml;
    document.getElementById("quizCourseSelect").innerHTML = optionsHtml;
    document.getElementById("exportCourseSelect").innerHTML = optionsHtml;
  }

  // =========================================================================
  // TAB 2: STUDIO EDITOR & AI REFINEMENT ENGINE
  // =========================================================================
  const courseSelect = document.getElementById("courseSelect");
  const courseTree = document.getElementById("courseTree");
  const lessonOrderBadge = document.getElementById("lessonOrderBadge");
  const lessonTitleDisplay = document.getElementById("lessonTitleDisplay");
  const lessonObjectiveDisplay = document.getElementById("lessonObjectiveDisplay");
  const generateLessonBtn = document.getElementById("generateLessonBtn");
  const saveLessonBtn = document.getElementById("saveLessonBtn");
  const customRefinePrompt = document.getElementById("customRefinePrompt");
  const applyRefinementBtn = document.getElementById("applyRefinementBtn");
  const markdownInput = document.getElementById("markdownInput");
  const markdownPreview = document.getElementById("markdownPreview");
  const wordCountDisplay = document.getElementById("wordCount");

  courseSelect.addEventListener("change", (e) => {
    const courseId = e.target.value;
    if (courseId) loadCourseDetails(courseId);
  });

  async function loadCourseDetails(courseId) {
    try {
      const course = await apiRequest(`/courses/${courseId}`);
      state.currentCourse = course;
      renderCourseTree(course);
    } catch (err) {
      // Handled
    }
  }

  function renderCourseTree(course) {
    if (!course.modules || course.modules.length === 0) {
      courseTree.innerHTML = `<div class="empty-state"><p>No modules found.</p></div>`;
      return;
    }

    let html = "";
    course.modules.forEach(m => {
      html += `<div class="tree-module">`;
      html += `<div class="tree-module-title">Module ${m.order_index}: ${escapeHtml(m.title)}</div>`;
      
      m.lessons.forEach(l => {
        const isHasContent = l.content_markdown && l.content_markdown.trim().length > 0;
        const icon = isHasContent ? 'fa-circle-check text-success' : 'fa-circle-dot text-muted';
        html += `
          <button class="tree-lesson-btn" data-lesson-id="${l.id}">
            <span><i class="fa-solid ${icon}"></i> ${m.order_index}.${l.order_index} ${escapeHtml(l.title)}</span>
          </button>
        `;
      });
      html += `</div>`;
    });

    courseTree.innerHTML = html;

    // Attach click listeners to lesson buttons
    document.querySelectorAll(".tree-lesson-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tree-lesson-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");

        const lessonId = parseInt(btn.getAttribute("data-lesson-id"), 10);
        selectLesson(lessonId);
      });
    });

    // Auto-select first lesson if available
    if (course.modules && course.modules.length > 0 && course.modules[0].lessons && course.modules[0].lessons.length > 0) {
      const firstLessonId = course.modules[0].lessons[0].id;
      const firstBtn = document.querySelector(`.tree-lesson-btn[data-lesson-id="${firstLessonId}"]`);
      if (firstBtn) firstBtn.classList.add("active");
      selectLesson(firstLessonId);
    }
  }

  function selectLesson(lessonId) {
    let foundLesson = null;
    let foundModule = null;

    if (state.currentCourse) {
      for (const m of state.currentCourse.modules) {
        const l = m.lessons.find(item => item.id === lessonId);
        if (l) {
          foundLesson = l;
          foundModule = m;
          break;
        }
      }
    }

    if (!foundLesson) return;
    state.currentLesson = foundLesson;

    lessonOrderBadge.textContent = `Lesson ${foundModule.order_index}.${foundLesson.order_index}`;
    lessonTitleDisplay.textContent = foundLesson.title;
    lessonObjectiveDisplay.textContent = `Learning Objective: ${foundLesson.learning_objective}`;

    markdownInput.value = foundLesson.content_markdown || "";
    renderLiveMarkdown(markdownInput.value);

    generateLessonBtn.disabled = false;
    saveLessonBtn.disabled = false;
    applyRefinementBtn.disabled = false;
  }

  // Live Markdown Render
  markdownInput.addEventListener("input", () => {
    renderLiveMarkdown(markdownInput.value);
  });

  function renderLiveMarkdown(content) {
    if (!content || !content.trim()) {
      markdownPreview.innerHTML = `
        <div class="empty-state">
          <i class="fa-solid fa-file-lines"></i>
          <p>No content generated yet. Click <strong>⚡ Generate AI Content</strong> to draft this lesson.</p>
        </div>
      `;
      wordCountDisplay.textContent = "0 words";
      return;
    }

    if (window.marked) {
      markdownPreview.innerHTML = marked.parse(content);
    } else {
      markdownPreview.textContent = content;
    }

    const words = content.trim().split(/\s+/).filter(w => w.length > 0).length;
    wordCountDisplay.textContent = `${words} words`;
  }

  // Generate Lesson AI Content
  generateLessonBtn.addEventListener("click", async () => {
    if (!state.currentLesson) return;

    generateLessonBtn.disabled = true;
    generateLessonBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Generating Content...';

    try {
      const updated = await apiRequest(`/lessons/${state.currentLesson.id}/generate-content`, "POST");
      state.currentLesson.content_markdown = updated.content_markdown;
      markdownInput.value = updated.content_markdown;
      renderLiveMarkdown(updated.content_markdown);
      showToast("Lesson content generated successfully!", "success");
      
      // Update icon in tree
      const btn = document.querySelector(`.tree-lesson-btn[data-lesson-id="${updated.id}"] i`);
      if (btn) btn.className = "fa-solid fa-circle-check text-success";
    } catch (err) {
      // Handled
    } finally {
      generateLessonBtn.disabled = false;
      generateLessonBtn.innerHTML = '<i class="fa-solid fa-bolt"></i> ⚡ Generate AI Content';
    }
  });

  // Save Lesson Changes
  saveLessonBtn.addEventListener("click", async () => {
    if (!state.currentLesson) return;

    saveLessonBtn.disabled = true;
    saveLessonBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';

    try {
      const updated = await apiRequest(`/lessons/${state.currentLesson.id}`, "PUT", {
        content_markdown: markdownInput.value
      });
      state.currentLesson.content_markdown = updated.content_markdown;
      showToast("Changes saved!", "success");
    } catch (err) {
      // Handled
    } finally {
      saveLessonBtn.disabled = false;
      saveLessonBtn.innerHTML = '<i class="fa-solid fa-floppy-disk"></i> Save Changes';
    }
  });

  // Inline AI Refinement Engine Pills
  document.querySelectorAll(".pill-btn").forEach(pill => {
    pill.addEventListener("click", () => {
      if (!state.currentLesson) {
        showToast("Select a lesson first", "info");
        return;
      }
      const action = pill.dataset.action;
      executeRefinement(null, action);
    });
  });

  applyRefinementBtn.addEventListener("click", () => {
    const customPrompt = customRefinePrompt.value.trim();
    if (!customPrompt) {
      showToast("Enter a prompt for custom refinement", "info");
      return;
    }
    executeRefinement(customPrompt, null);
  });

  async function executeRefinement(prompt, presetAction) {
    if (!state.currentLesson) return;

    applyRefinementBtn.disabled = true;
    const originalText = applyRefinementBtn.innerHTML;
    applyRefinementBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Refining...';

    try {
      const updated = await apiRequest(`/lessons/${state.currentLesson.id}/refine`, "POST", {
        prompt: prompt || "",
        preset_action: presetAction || null
      });
      state.currentLesson.content_markdown = updated.content_markdown;
      markdownInput.value = updated.content_markdown;
      renderLiveMarkdown(updated.content_markdown);
      showToast("AI Refinement applied!", "success");
      customRefinePrompt.value = "";
    } catch (err) {
      // Handled
    } finally {
      applyRefinementBtn.disabled = false;
      applyRefinementBtn.innerHTML = originalText;
    }
  }

  // =========================================================================
  // TAB 3: KNOWLEDGE CHECKS (QUIZZES)
  // =========================================================================
  const quizCourseSelect = document.getElementById("quizCourseSelect");
  const quizModuleSelect = document.getElementById("quizModuleSelect");
  const generateQuizBtn = document.getElementById("generateQuizBtn");
  const quizWorkspace = document.getElementById("quizWorkspace");

  quizCourseSelect.addEventListener("change", async (e) => {
    const courseId = e.target.value;
    if (!courseId) {
      quizModuleSelect.disabled = true;
      quizModuleSelect.innerHTML = '<option value="">-- Choose Module --</option>';
      generateQuizBtn.disabled = true;
      return;
    }

    try {
      const course = await apiRequest(`/courses/${courseId}`);
      quizModuleSelect.disabled = false;
      quizModuleSelect.innerHTML = '<option value="">-- Choose Module --</option>' +
        course.modules.map(m => `<option value="${m.id}">Module ${m.order_index}: ${escapeHtml(m.title)}</option>`).join("");
    } catch (err) {
      // Handled
    }
  });

  quizModuleSelect.addEventListener("change", (e) => {
    const moduleId = e.target.value;
    state.currentModuleId = moduleId ? parseInt(moduleId, 10) : null;
    generateQuizBtn.disabled = !state.currentModuleId;
    if (state.currentModuleId) {
      loadModuleQuizzes(state.currentModuleId);
    }
  });

  generateQuizBtn.addEventListener("click", async () => {
    if (!state.currentModuleId) return;

    generateQuizBtn.disabled = true;
    generateQuizBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Generating Quiz...';

    try {
      const quizzes = await apiRequest(`/modules/${state.currentModuleId}/generate-quiz`, "POST");
      showToast("Quiz generated!", "success");
      renderQuizCards(quizzes);
    } catch (err) {
      // Handled
    } finally {
      generateQuizBtn.disabled = false;
      generateQuizBtn.innerHTML = '<i class="fa-solid fa-dice"></i> 🎲 Generate Module Quiz';
    }
  });

  async function loadModuleQuizzes(moduleId) {
    try {
      const courseId = quizCourseSelect.value;
      const course = await apiRequest(`/courses/${courseId}`);
      const module = course.modules.find(m => m.id === moduleId);

      if (module && module.quizzes && module.quizzes.length > 0) {
        renderQuizCards(module.quizzes);
      } else {
        quizWorkspace.innerHTML = `
          <div class="card glass-card empty-quiz-card">
            <i class="fa-solid fa-square-check"></i>
            <h3>No Quiz Generated Yet</h3>
            <p>Click <strong>🎲 Generate Module Quiz</strong> to create AI multiple-choice questions for this module.</p>
          </div>
        `;
      }
    } catch (err) {
      // Handled
    }
  }

  function renderQuizCards(quizzes) {
    if (!quizzes || quizzes.length === 0) return;

    quizWorkspace.innerHTML = quizzes.map((q, idx) => `
      <div class="card glass-card quiz-card" data-quiz-id="${q.id}">
        <div class="quiz-question-title">Q${idx + 1}. ${escapeHtml(q.question)}</div>
        <div class="quiz-options">
          ${q.options.map((opt, oIdx) => `
            <div class="quiz-option-label" data-quiz-idx="${idx}" data-option="${escapeHtml(opt)}" data-correct="${escapeHtml(q.correct_answer)}">
              <i class="fa-regular fa-circle"></i>
              <span>${escapeHtml(opt)}</span>
            </div>
          `).join("")}
        </div>
        <div class="quiz-explanation hidden" id="explanation-${idx}">
          <strong>💡 Pedagogical Explanation:</strong> ${escapeHtml(q.explanation)}
        </div>
      </div>
    `).join("");

    // Attach interactive quiz option listeners
    document.querySelectorAll(".quiz-option-label").forEach(optLabel => {
      optLabel.addEventListener("click", () => {
        const qIdx = optLabel.dataset.quizIdx;
        const selectedOpt = optLabel.dataset.option;
        const correctOpt = optLabel.dataset.correct;

        // Reset sibling options
        const parentQuiz = optLabel.closest(".quiz-card");
        parentQuiz.querySelectorAll(".quiz-option-label").forEach(l => {
          l.classList.remove("correct", "wrong");
          l.querySelector("i").className = "fa-regular fa-circle";
        });

        if (selectedOpt === correctOpt) {
          optLabel.classList.add("correct");
          optLabel.querySelector("i").className = "fa-solid fa-circle-check";
        } else {
          optLabel.classList.add("wrong");
          optLabel.querySelector("i").className = "fa-solid fa-circle-xmark";
          // Highlight correct answer
          parentQuiz.querySelectorAll(".quiz-option-label").forEach(l => {
            if (l.dataset.option === correctOpt) {
              l.classList.add("correct");
            }
          });
        }

        // Show explanation
        const explanationEl = document.getElementById(`explanation-${qIdx}`);
        if (explanationEl) explanationEl.classList.remove("hidden");
      });
    });
  }

  // =========================================================================
  // TAB 4: EXPORT & SHARE
  // =========================================================================
  const exportCourseSelect = document.getElementById("exportCourseSelect");
  const downloadMdBtn = document.getElementById("downloadMdBtn");
  const copyMdBtn = document.getElementById("copyMdBtn");
  const exportRawContent = document.getElementById("exportRawContent");

  let compiledMarkdown = "";

  exportCourseSelect.addEventListener("change", async (e) => {
    const courseId = e.target.value;
    if (!courseId) {
      downloadMdBtn.disabled = true;
      copyMdBtn.disabled = true;
      exportRawContent.textContent = "Select a course above to compile full syllabus, lesson notes, and quizzes into markdown...";
      return;
    }

    try {
      compiledMarkdown = await apiRequest(`/courses/${courseId}/export`);
      exportRawContent.textContent = compiledMarkdown;
      downloadMdBtn.disabled = false;
      copyMdBtn.disabled = false;
    } catch (err) {
      // Handled
    }
  });

  downloadMdBtn.addEventListener("click", () => {
    if (!compiledMarkdown) return;
    const blob = new Blob([compiledMarkdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `Course_Export_${Date.now()}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast("Markdown file downloaded!", "success");
  });

  copyMdBtn.addEventListener("click", () => {
    if (!compiledMarkdown) return;
    navigator.clipboard.writeText(compiledMarkdown).then(() => {
      showToast("Copied course markdown to clipboard!", "success");
    });
  });

  // Utility HTML Escape
  function escapeHtml(str) {
    if (!str) return "";
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

});
