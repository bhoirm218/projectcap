/**
 * TaskFlow — script.js
 *
 * Principles:
 *  • Fetch API for all backend communication
 *  • DOM manipulation via createElement / appendChild (no innerHTML for user data)
 *  • textContent for any user-supplied text to prevent XSS
 *  • addEventListener for every interactive control (no inline onclick)
 *  • Client-side validation before submitting any form
 *  • localStorage as a cache of the last-known task list (rendered on load,
 *    then refreshed from the live backend)
 */
 


"use strict";

/* ============================================================
   Configuration
   ============================================================ */ 
const API_BASE = "http://127.0.0.1:8000";
const LS_TASKS_KEY  = "taskflow_tasks_cache";
const LS_PROJECT_KEY = "taskflow_active_project";

/* ============================================================
   DOM refs
   ============================================================ */
const projectSelect         = document.getElementById("project-select");
const btnNewProject         = document.getElementById("btn-new-project");
const newProjectFormCard    = document.getElementById("new-project-form-card");
const newProjectForm        = document.getElementById("new-project-form");
const projUserId            = document.getElementById("proj-user-id");
const projName              = document.getElementById("proj-name");
const projDesc              = document.getElementById("proj-desc");
const projError             = document.getElementById("proj-error");
const btnCancelProject      = document.getElementById("btn-cancel-project");

const addTaskForm           = document.getElementById("add-task-form");
const taskTitleInput        = document.getElementById("task-title");
const taskPrioritySelect    = document.getElementById("task-priority");
const taskStatusSelect      = document.getElementById("task-status");
const taskDueDateInput      = document.getElementById("task-due-date");
const titleError            = document.getElementById("title-error");

const quickAddForm          = document.getElementById("quick-add-form");
const quickDesc             = document.getElementById("quick-desc");
const quickError            = document.getElementById("quick-error");

const searchForm            = document.getElementById("search-form");
const searchTitleInput      = document.getElementById("search-title");
const searchAlgoSelect      = document.getElementById("search-algo");
const searchResultDiv       = document.getElementById("search-result");

const sortSelect            = document.getElementById("sort-select");
const btnRefresh            = document.getElementById("btn-refresh");

const statsBar              = document.getElementById("stats-bar");
const taskList              = document.getElementById("task-list");
const emptyMessage          = document.getElementById("empty-message");
const loadingMessage        = document.getElementById("loading-message");
const statusDot             = document.getElementById("status-indicator");

const editModal             = document.getElementById("edit-modal");
const editTaskForm          = document.getElementById("edit-task-form");
const editTaskId            = document.getElementById("edit-task-id");
const editTitle             = document.getElementById("edit-title");
const editPriority          = document.getElementById("edit-priority");
const editStatus            = document.getElementById("edit-status");
const editDueDate           = document.getElementById("edit-due-date");
const editTitleError        = document.getElementById("edit-title-error");
const btnCancelEdit         = document.getElementById("btn-cancel-edit");

/* ============================================================
   State
   ============================================================ */
let currentProjectId = null;
let currentTasks     = [];

/* ============================================================
   Utilities
   ============================================================ */

/** Perform a fetch call; returns parsed JSON or throws on error. */
async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw Object.assign(new Error(err.detail || "API error"), { status: res.status, data: err });
  }
  if (res.status === 204) return null;
  return res.json();
}

function showEl(el)  { el.classList.remove("hidden"); }
function hideEl(el)  { el.classList.add("hidden"); }
function toggle(el)  { el.classList.toggle("hidden"); }

function setApiStatus(online) {
  statusDot.classList.toggle("online", online);
  statusDot.classList.toggle("offline", !online);
  statusDot.title = online ? "API online" : "API offline";
}

/* ============================================================
   localStorage cache
   ============================================================ */

function saveTasksToCache(tasks) {
  try {
    localStorage.setItem(LS_TASKS_KEY, JSON.stringify(tasks));
  } catch (_) { /* quota exceeded – silently skip */ }
}

function loadTasksFromCache() {
  try {
    const raw = localStorage.getItem(LS_TASKS_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch (_) { return null; }
}

function saveActiveProject(id) {
  try { localStorage.setItem(LS_PROJECT_KEY, String(id)); } catch (_) {}
}

function loadActiveProject() {
  try { return localStorage.getItem(LS_PROJECT_KEY); } catch (_) { return null; }
}

/* ============================================================
   Projects
   ============================================================ */

async function loadProjects() {
  try {
    const projects = await apiFetch("/projects");
    setApiStatus(true);
    projectSelect.innerHTML = "";

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "— select a project —";
    projectSelect.appendChild(placeholder);

    projects.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = String(p.id);
      opt.textContent = "";  // will use textContent below for safety
      opt.textContent = `${p.name} (#${p.id})`;
      projectSelect.appendChild(opt);
    });

    // Restore last active project
    const savedId = loadActiveProject();
    if (savedId) {
      projectSelect.value = savedId;
    }

    const selectedVal = projectSelect.value;
    if (selectedVal) {
      currentProjectId = parseInt(selectedVal, 10);
      await loadTasks();
    }
  } catch (e) {
    setApiStatus(false);
    console.warn("Could not load projects:", e.message);
  }
}

btnNewProject.addEventListener("click", () => {
  toggle(newProjectFormCard);
});

btnCancelProject.addEventListener("click", () => {
  hideEl(newProjectFormCard);
  newProjectForm.reset();
  hideEl(projError);
});

newProjectForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideEl(projError);

  const ownerId = parseInt(projUserId.value, 10);
  const name    = projName.value.trim();
  if (!name) {
    showEl(projError);
    projError.textContent = "Project name is required.";
    return;
  }
  if (!ownerId || isNaN(ownerId)) {
    showEl(projError);
    projError.textContent = "A valid owner user ID is required.";
    return;
  }

  try {
    await apiFetch("/projects", {
      method: "POST",
      body: JSON.stringify({ name, description: projDesc.value.trim() || null, owner_id: ownerId }),
    });
    hideEl(newProjectFormCard);
    newProjectForm.reset();
    await loadProjects();
  } catch (err) {
    showEl(projError);
    projError.textContent = err.message;
  }
});

projectSelect.addEventListener("change", async () => {
  const val = projectSelect.value;
  if (!val) {
    currentProjectId = null;
    clearTaskList();
    hideEl(statsBar);
    return;
  }
  currentProjectId = parseInt(val, 10);
  saveActiveProject(currentProjectId);
  await loadTasks();
  await loadStats();
});

/* ============================================================
   Tasks — load & render
   ============================================================ */

async function loadTasks() {
  if (!currentProjectId) return;

  // 1. Render from cache immediately so the page never shows blank while loading
  const cached = loadTasksFromCache();
  if (cached && cached.length > 0) {
    currentTasks = cached;
    renderTaskList(cached);
    hideEl(loadingMessage);
  } else {
    showEl(loadingMessage);
    hideEl(emptyMessage);
    clearTaskList();
  }

  // 2. Fetch live data from backend
  const sortVal = sortSelect.value;
  const url = sortVal
    ? `/tasks?project_id=${currentProjectId}&sort=${sortVal}`
    : `/tasks?project_id=${currentProjectId}`;

  try {
    const tasks = await apiFetch(url);
    setApiStatus(true);
    currentTasks = tasks;
    saveTasksToCache(tasks);
    renderTaskList(tasks);
    hideEl(loadingMessage);
  } catch (err) {
    setApiStatus(false);
    hideEl(loadingMessage);
    if (!currentTasks.length) {
      showEl(emptyMessage);
      emptyMessage.textContent = "Could not connect to backend. Showing cached data if available.";
    }
    console.warn("Load tasks failed:", err.message);
  }
}

function clearTaskList() {
  while (taskList.firstChild) taskList.removeChild(taskList.firstChild);
}

/**
 * Render tasks using createElement / appendChild.
 * textContent is used for all user-supplied values to prevent XSS.
 */
function renderTaskList(tasks) {
  clearTaskList();

  if (!tasks || tasks.length === 0) {
    showEl(emptyMessage);
    emptyMessage.textContent = "No tasks yet. Add one above!";
    return;
  }

  hideEl(emptyMessage);

  tasks.forEach((task) => {
    const li = document.createElement("li");
    li.className = `task-item${task.status === "done" ? " done" : ""}`;
    li.dataset.id = task.id;

    // Body
    const body = document.createElement("div");
    body.className = "task-body";

    const titleEl = document.createElement("p");
    titleEl.className = "task-title";
    titleEl.textContent = task.title;   // textContent — never innerHTML for user data
    body.appendChild(titleEl);

    // Meta row
    const meta = document.createElement("div");
    meta.className = "task-meta";

    const priorityBadge = document.createElement("span");
    priorityBadge.className = `badge badge-priority-${task.priority}`;
    priorityBadge.textContent = task.priority;
    meta.appendChild(priorityBadge);

    const statusBadge = document.createElement("span");
    statusBadge.className = `badge badge-status-${task.status}`;
    statusBadge.textContent = task.status.replace("_", " ");
    meta.appendChild(statusBadge);

    if (task.due_date) {
      const due = document.createElement("span");
      due.className = "task-due";
      due.textContent = "";
      due.textContent = `📅 ${task.due_date}`;
      meta.appendChild(due);
    }

    body.appendChild(meta);

    // Actions
    const actions = document.createElement("div");
    actions.className = "task-actions";

    const editBtn = document.createElement("button");
    editBtn.className = "btn btn-edit";
    editBtn.type = "button";
    editBtn.textContent = "Edit";
    editBtn.setAttribute("aria-label", `Edit task ${task.id}`);
    editBtn.addEventListener("click", () => openEditModal(task));
    actions.appendChild(editBtn);

    const delBtn = document.createElement("button");
    delBtn.className = "btn btn-danger";
    delBtn.type = "button";
    delBtn.textContent = "Delete";
    delBtn.setAttribute("aria-label", `Delete task ${task.id}`);
    delBtn.addEventListener("click", () => deleteTask(task.id, li));
    actions.appendChild(delBtn);

    li.appendChild(body);
    li.appendChild(actions);
    taskList.appendChild(li);
  });
}

/* ============================================================
   Statistics
   ============================================================ */

async function loadStats() {
  if (!currentProjectId) return;
  try {
    const stats = await apiFetch(`/projects/${currentProjectId}/stats`);
    statsBar.innerHTML = ""; // safe — no user data here, just numbers

    const items = [
      ["Total", stats.total_tasks],
      ["Pending", stats.by_status.pending],
      ["In Progress", stats.by_status.in_progress],
      ["Done", stats.by_status.done],
    ];

    items.forEach(([label, val]) => {
      const span = document.createElement("span");
      const lbl = document.createElement("span");
      lbl.textContent = label + ":";
      const strong = document.createElement("strong");
      strong.textContent = String(val);
      span.appendChild(lbl);
      span.appendChild(strong);
      statsBar.appendChild(span);
    });

    showEl(statsBar);
  } catch (_) { hideEl(statsBar); }
}

/* ============================================================
   Add Task form
   ============================================================ */

addTaskForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  // Client-side validation: reject blank title
  const titleVal = taskTitleInput.value.trim();
  if (!titleVal) {
    showEl(titleError);
    taskTitleInput.focus();
    return;
  }
  hideEl(titleError);

  if (!currentProjectId) {
    alert("Please select a project first.");
    return;
  }

  const payload = {
    title: titleVal,
    priority: taskPrioritySelect.value,
    status: taskStatusSelect.value,
    due_date: taskDueDateInput.value.trim() || null,
    project_id: currentProjectId,
  };

  try {
    await apiFetch("/tasks", { method: "POST", body: JSON.stringify(payload) });
    addTaskForm.reset();
    await loadTasks();
    await loadStats();
  } catch (err) {
    alert(`Error creating task: ${err.message}`);
  }
});

// Clear title validation error as user types
taskTitleInput.addEventListener("input", () => {
  if (taskTitleInput.value.trim()) hideEl(titleError);
});

/* ============================================================
   Edit Task modal
   ============================================================ */

function openEditModal(task) {
  editTaskId.value = task.id;
  editTitle.value  = task.title;
  editPriority.value = task.priority;
  editStatus.value   = task.status;
  editDueDate.value  = task.due_date || "";
  hideEl(editTitleError);
  showEl(editModal);
  editTitle.focus();
}

function closeEditModal() {
  hideEl(editModal);
  editTaskForm.reset();
}

btnCancelEdit.addEventListener("click", closeEditModal);

// Close modal when clicking overlay (outside modal-box)
editModal.addEventListener("click", (e) => {
  if (e.target === editModal) closeEditModal();
});

editTaskForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const titleVal = editTitle.value.trim();
  if (!titleVal) {
    showEl(editTitleError);
    editTitle.focus();
    return;
  }
  hideEl(editTitleError);

  const id = parseInt(editTaskId.value, 10);
  const payload = {
    title: titleVal,
    priority: editPriority.value,
    status: editStatus.value,
    due_date: editDueDate.value.trim() || null,
    project_id: currentProjectId,
  };

  try {
    await apiFetch(`/tasks/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    closeEditModal();
    await loadTasks();
    await loadStats();
  } catch (err) {
    alert(`Error updating task: ${err.message}`);
  }
});

/* ============================================================
   Delete Task
   ============================================================ */

async function deleteTask(id, liEl) {
  if (!confirm("Delete this task?")) return;
  try {
    await apiFetch(`/tasks/${id}`, { method: "DELETE" });
    // Optimistically remove from DOM without full reload
    liEl.remove();
    currentTasks = currentTasks.filter((t) => t.id !== id);
    saveTasksToCache(currentTasks);
    if (currentTasks.length === 0) showEl(emptyMessage);
    await loadStats();
  } catch (err) {
    alert(`Error deleting task: ${err.message}`);
  }
}

/* ============================================================
   Sort
   ============================================================ */

sortSelect.addEventListener("change", async () => {
  await loadTasks();
});

btnRefresh.addEventListener("click", async () => {
  await loadTasks();
  await loadStats();
});

/* ============================================================
   AI Quick-Add
   ============================================================ */

quickAddForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideEl(quickError);

  const desc = quickDesc.value.trim();
  if (!desc) {
    showEl(quickError);
    quickError.textContent = "Please enter a task description.";
    return;
  }
  if (!currentProjectId) {
    showEl(quickError);
    quickError.textContent = "Please select a project first.";
    return;
  }

  try {
    await apiFetch("/tasks/quick-add", {
      method: "POST",
      body: JSON.stringify({ description: desc, project_id: currentProjectId }),
    });
    quickDesc.value = "";
    await loadTasks();
    await loadStats();
  } catch (err) {
    showEl(quickError);
    quickError.textContent = `Error: ${err.message}`;
  }
});

/* ============================================================
   Search
   ============================================================ */

searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideEl(searchResultDiv);
  searchResultDiv.innerHTML = "";

  const titleVal = searchTitleInput.value.trim();
  const algo     = searchAlgoSelect.value;

  if (!titleVal) return;

  try {
    const task = await apiFetch(
      `/tasks/search?title=${encodeURIComponent(titleVal)}&algo=${algo}`
    );
    // Build result using DOM — no innerHTML for task data
    const header = document.createElement("p");
    header.className = "found";
    header.textContent = "✓ Task found";
    searchResultDiv.appendChild(header);

    const dl = document.createElement("dl");
    const fields = [
      ["ID", task.id],
      ["Title", task.title],
      ["Priority", task.priority],
      ["Status", task.status.replace("_", " ")],
      ["Due", task.due_date || "—"],
    ];
    fields.forEach(([label, val]) => {
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      dd.textContent = String(val);
      dl.appendChild(dt);
      dl.appendChild(dd);
    });
    searchResultDiv.appendChild(dl);
  } catch (err) {
    const p = document.createElement("p");
    p.className = "notfound";
    p.textContent = err.status === 404
      ? `No task with exact title: "${titleVal}"`
      : `Error: ${err.message}`;
    searchResultDiv.appendChild(p);
  }

  showEl(searchResultDiv);
});

/* ============================================================
   Initialisation
   ============================================================ */

async function init() {
  await loadProjects();
  if (currentProjectId) {
    await loadStats();
  }
}

init();
