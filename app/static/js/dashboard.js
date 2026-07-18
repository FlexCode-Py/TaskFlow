// ============================================================
// УТИЛИТЫ
// ============================================================

function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
}

const token = getCookie("access_token");

function authHeaders() {
    return { "Content-Type": "application/json", Authorization: `Bearer ${token}` };
}

function formatDate(dt) {
    if (!dt) return "—";
    const d = new Date(dt);
    if (isNaN(d)) return dt;
    return d.toLocaleDateString("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric" });
}

// ============================================================
// ГЛОБАЛЬНОЕ СОСТОЯНИЕ
// ============================================================

let currentUser    = null;
let currentWs      = null;    // рабочее пространство
let currentBoardId = null;
let allUsers       = [];      // сотрудники пространства
let allRoles       = [];
let priorities     = [];
let rejectingTaskId   = null;
let completingTaskId  = null;
let currentWsId    = null;

// ============================================================
// ИНИЦИАЛИЗАЦИЯ
// ============================================================

document.addEventListener("DOMContentLoaded", async () => {
    if (!token) { window.location.href = "/login"; return; }

    try {
        const res = await fetch("/auth/users/me", { headers: authHeaders() });
        if (!res.ok) { window.location.href = "/login"; return; }
        currentUser = await res.json();
    } catch { window.location.href = "/login"; return; }

    // Показать имя в topbar
    document.getElementById("topbarUserName").textContent =
        `${currentUser.surname} ${currentUser.name}`;

    // Если admin — показать admin-only элементы
    if (currentUser.is_admin) {
        document.body.classList.add("admin-visible");
    }

    // Кнопка выхода
    document.getElementById("logoutBtn").addEventListener("click", logout);

    // Загрузить справочники
    await Promise.all([loadPriorities(), loadRoles()]);

    // Загрузить рабочее пространство
    await loadWorkspace();

    // Отобразить раздел по умолчанию
    showSection("profile");
});

// ============================================================
// НАВИГАЦИЯ
// ============================================================

function showSection(name) {
    // Убрать active у всех nav-item
    document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));

    // Скрыть все секции
    ["profile", "workspace", "dashboard", "users"].forEach(s => {
        const el = document.getElementById("section" + capitalize(s));
        if (el) el.style.display = "none";
    });

    // Показать нужную
    const target = document.getElementById("section" + capitalize(name));
    if (target) target.style.display = "flex";

    // Активная кнопка
    const btnMap = { profile: "navProfile", workspace: "navWorkspace", dashboard: "navDashboard", users: "navUsers" };
    const btn = document.getElementById(btnMap[name]);
    if (btn) btn.classList.add("active");

    // Боковые доски показываем только на dashboard
    const sidebarBoards = document.getElementById("sidebarBoards");
    if (name === "dashboard") {
        sidebarBoards.style.display = "block";
    } else {
        sidebarBoards.style.display = "none";
    }

    // Подгрузка данных при переходе
    if (name === "users" && currentUser.is_admin) loadUsers();
    if (name === "workspace") renderWorkspaceSection();
    if (name === "profile") renderProfile();
}

function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

// ============================================================
// ПРОФИЛЬ
// ============================================================

function renderProfile() {
    if (!currentUser) return;
    const full = `${currentUser.surname} ${currentUser.name}${currentUser.patronymic ? " " + currentUser.patronymic : ""}`;
    document.getElementById("profileFullName").textContent = full;
    document.getElementById("profileEmail").textContent = currentUser.email;
    document.getElementById("profileAvatar").textContent =
        (currentUser.surname[0] || "") + (currentUser.name[0] || "");

    const roleEl = document.getElementById("profileRole");
    if (currentUser.is_admin) {
        roleEl.textContent = "Администратор";
    } else {
        const role = allRoles.find(r => r.role_id === currentUser.role_id);
        roleEl.textContent = role ? role.name : "Сотрудник";
    }
}

// ============================================================
// РАБОЧЕЕ ПРОСТРАНСТВО
// ============================================================

async function loadWorkspace() {
    try {
        const res = await fetch("/routers/space/space/me", { headers: authHeaders() });
        if (res.ok) {
            currentWs = await res.json();
            currentWsId = currentWs.space_id;
            document.getElementById("topbarWorkspaceName").textContent = currentWs.name;
            await loadBoards();
        } else {
            currentWs = null;
        }
    } catch {
        currentWs = null;
    }
}

function renderWorkspaceSection() {
    const createBlock = document.getElementById("createWorkspaceBlock");
    const infoBlock   = document.getElementById("workspaceInfoBlock");
    const createBoard = document.getElementById("createBoardBlock");

    if (!currentWs) {
        createBlock.style.display = "block";
        infoBlock.style.display   = "none";
    } else {
        createBlock.style.display = "none";
        infoBlock.style.display   = "block";
        document.getElementById("wsInfoName").textContent = currentWs.name;
        document.getElementById("wsInfoDesc").textContent = currentWs.description || "—";
        document.getElementById("wsInfoDate").textContent = formatDate(currentWs.date_make);
        // Показать создание доски если досок нет
        const boardsList = document.getElementById("boardsList");
        if (boardsList.children.length === 0) {
            createBoard.style.display = "block";
        }
    }
}

async function createWorkspace() {
    const name = document.getElementById("wsName").value.trim();
    const desc = document.getElementById("wsDesc").value.trim();
    if (!name) { alert("Введите название компании"); return; }

    const res = await fetch("/routers/space/space/create", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ name, description: desc || null })
    });

    if (res.ok) {
        currentWs = await res.json();
        currentWsId = currentWs.space_id;
        document.getElementById("topbarWorkspaceName").textContent = currentWs.name;
        renderWorkspaceSection();
    } else {
        const err = await res.json();
        alert(err.detail || "Ошибка создания пространства");
    }
}

// Создание доски (из секции workspace)
async function createBoard() {
    const name = document.getElementById("boardName").value.trim();
    const desc = document.getElementById("boardDesc").value.trim();
    if (!name) { alert("Введите название доски"); return; }

    const res = await fetch("/routers/board/create_board", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ name, description: desc || null })
    });

    if (res.ok) {
        await loadBoards();
        document.getElementById("createBoardBlock").style.display = "none";
        alert("Доска создана. Перейдите в раздел «Канбан-доска».");
    } else {
        const err = await res.json();
        alert(err.detail || "Ошибка создания доски");
    }
}

// ===== RENAME WORKSPACE =====
function openRenameWorkspaceModal() {
    document.getElementById("renameWsName").value = currentWs ? currentWs.name : "";
    document.getElementById("renameWsModal").style.display = "flex";
}

function closeRenameWsModal(e) {
    if (!e || e.target === document.getElementById("renameWsModal"))
        document.getElementById("renameWsModal").style.display = "none";
}

async function submitRenameWorkspace() {
    const name = document.getElementById("renameWsName").value.trim();
    if (!name) { alert("Введите название"); return; }

    const res = await fetch(`/routers/space/space/alter/${currentWsId}`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ name })
    });

    if (res.ok) {
        const data = await res.json();
        currentWs.name = data.new_name;
        document.getElementById("topbarWorkspaceName").textContent = data.new_name;
        document.getElementById("wsInfoName").textContent = data.new_name;
        closeRenameWsModal();
    } else {
        const err = await res.json();
        alert(err.detail || "Ошибка");
    }
}

// ============================================================
// ДОСКИ
// ============================================================

async function loadBoards() {
    if (!currentWs) return;
    const res = await fetch("/routers/board/boards", { headers: authHeaders() });
    if (!res.ok) return;
    const boards = await res.json();

    const container = document.getElementById("boardsList");
    container.innerHTML = "";

    boards.forEach(board => {
        const btn = document.createElement("button");
        btn.className = "board-btn";
        btn.textContent = board.name;
        btn.onclick = () => loadBoard(board.board_id, btn);
        container.appendChild(btn);
    });

    // Показать sidebar boards
    document.getElementById("sidebarBoards").style.display = "block";
    document.getElementById("addColumnBtn").style.display = currentBoardId ? "block" : "none";
}

async function loadBoard(boardId, btn) {
    currentBoardId = boardId;

    // Подсветить активную доску
    document.querySelectorAll(".board-btn").forEach(b => b.classList.remove("active"));
    if (btn) btn.classList.add("active");

    // Перейти на раздел dashboard
    showSection("dashboard");

    const res = await fetch(`/routers/board/boards/${boardId}`, { headers: authHeaders() });
    if (!res.ok) { alert("Ошибка загрузки доски"); return; }
    const board = await res.json();

    document.getElementById("boardTitle").textContent = board.name;
    document.getElementById("boardDesc").textContent = board.description || "";
    document.getElementById("boardHeader").style.display = "flex";
    document.getElementById("noBoardMsg").style.display = "none";
    document.getElementById("addColumnBtn").style.display = "block";

    // Загрузить список сотрудников для назначения задачи
    if (currentUser.is_admin) await loadUsers();

    renderKanban(board);
}

// ============================================================
// КАНБАН
// ============================================================

function renderKanban(board) {
    const kanban = document.getElementById("kanbanBoard");
    kanban.style.display = "flex";
    kanban.innerHTML = "";

    board.columns.forEach(col => {
        const colEl = document.createElement("div");
        colEl.className = "kanban-column";
        colEl.dataset.columnId = col.column_id;

        // Кнопки управления колонкой (admin)
        const adminActions = currentUser.is_admin
            ? `<div class="column-actions">
                   <button class="col-action-btn" title="Переименовать" onclick="renameColumn(${col.column_id}, '${escHtml(col.name)}')">✏️</button>
                   <button class="col-action-btn" title="Удалить" onclick="deleteColumn(${col.column_id})">🗑</button>
               </div>`
            : "";

        colEl.innerHTML = `
            <div class="column-header">
                <span class="column-title">${escHtml(col.name)}</span>
                <div style="display:flex; align-items:center; gap:6px;">
                    <span class="column-count">${col.tasks.length}</span>
                    ${adminActions}
                </div>
            </div>
        `;

        // Карточки задач
        col.tasks.forEach(task => {
            colEl.appendChild(makeTaskCard(task));
        });

        kanban.appendChild(colEl);
    });
}

function makeTaskCard(task) {
    const div = document.createElement("div");
    const pName = getPriorityName(task.priority_id);
    const pClass = { 1: "priority-low", 2: "priority-medium", 3: "priority-high" }[task.priority_id] || "";
    const badgeClass = { 1: "badge-low", 2: "badge-medium", 3: "badge-high" }[task.priority_id] || "";

    let extraTag = "";
    if (task.status === "Принята") extraTag = `<span class="task-status-tag status-tag-accepted">✓ Принята</span>`;
    else if (task.status === "Выполнена") extraTag = `<span class="task-status-tag status-tag-done">На проверке</span>`;

    const assignee = allUsers.find(u => u.id === task.user_id);
    const assigneeName = assignee ? `${assignee.surname} ${assignee.name}` : `#${task.user_id}`;

    div.className = `task-card ${pClass}${task.status === "Принята" ? " status-accepted" : ""}`;
    div.innerHTML = `
        <div class="task-name">${escHtml(task.name)}</div>
        ${extraTag}
        <div class="task-date">${task.date_end ? "До: " + formatDate(task.date_end) : ""}</div>
        <div class="task-meta">
            <span class="task-assignee">${escHtml(assigneeName)}</span>
            <span class="task-priority-badge ${badgeClass}">${pName}</span>
        </div>
    `;
    div.onclick = () => openTaskModal(task.task_id);
    return div;
}

function getPriorityName(id) {
    const p = priorities.find(p => p.priority_id === id);
    return p ? p.name : "—";
}

function escHtml(str) {
    return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

// ============================================================
// ЗАДАЧА — КАРТОЧКА (МОДАЛ)
// ============================================================

async function openTaskModal(taskId) {
    const res = await fetch(`/routers/task/task/${taskId}`, { headers: authHeaders() });
    if (!res.ok) { alert("Не удалось загрузить задачу"); return; }
    const task = await res.json();

    const pName = getPriorityName(task.priority_id);
    const badgeClass = { 1: "badge-low", 2: "badge-medium", 3: "badge-high" }[task.priority_id] || "";
    const assignee = allUsers.find(u => u.id === task.user_id);
    const assigneeName = assignee ? `${assignee.surname} ${assignee.name}${assignee.patronymic ? " " + assignee.patronymic : ""}` : `ID ${task.user_id}`;

    // Кнопки действий в зависимости от роли и статуса
    let actionBtns = "";
    if (!currentUser.is_admin) {
        // Сотрудник
        if (task.status === "Создана" && task.user_id === currentUser.id)
            actionBtns += `<button class="btn-primary" onclick="takeTask(${taskId})">Взять в работу</button>`;
        if (task.status === "В работе" && task.user_id === currentUser.id)
            actionBtns += `<button class="btn-primary" onclick="openCompleteModal(${taskId})">Выполнено</button>`;
    } else {
        // Администратор
        if (task.status === "Выполнена") {
            actionBtns += `<button class="btn-primary" onclick="acceptTask(${taskId})">Принять</button>`;
            actionBtns += `<button class="btn-danger" onclick="openRejectModal(${taskId})">На доработку</button>`;
        }
        actionBtns += `<button class="btn-secondary" onclick="deleteTask(${taskId})">Удалить задачу</button>`;
    }

    // Комментарии
    const commentsHtml = task.comments && task.comments.length
        ? task.comments.map(c => `
            <div class="comment-item">
                <div class="comment-text">${escHtml(c.text)}</div>
                <div class="comment-date">${formatDate(c.date_make)}</div>
            </div>`).join("")
        : "<p style='color:#94a3b8; font-size:13px;'>Комментариев пока нет</p>";

    document.getElementById("taskModalBody").innerHTML = `
        <div class="task-detail-header">
            <div class="task-detail-title">${escHtml(task.name)}</div>
            <div class="task-detail-desc">${escHtml(task.description || "")}</div>
        </div>
        <div class="task-detail-meta">
            <div class="task-detail-meta-item">
                <span class="task-detail-meta-label">Приоритет</span>
                <span class="task-detail-meta-value"><span class="task-priority-badge ${badgeClass}">${pName}</span></span>
            </div>
            <div class="task-detail-meta-item">
                <span class="task-detail-meta-label">Статус</span>
                <span class="task-detail-meta-value">${task.status || "—"}</span>
            </div>
            <div class="task-detail-meta-item">
                <span class="task-detail-meta-label">Ответственный</span>
                <span class="task-detail-meta-value">${escHtml(assigneeName)}</span>
            </div>
            <div class="task-detail-meta-item">
                <span class="task-detail-meta-label">Срок выполнения</span>
                <span class="task-detail-meta-value">${formatDate(task.date_end)}</span>
            </div>
        </div>
        <div class="task-actions">${actionBtns}</div>
        <div class="comments-section">
            <div class="comments-title">Комментарии</div>
            ${commentsHtml}
            <div class="add-comment-area">
                <textarea id="newCommentText" rows="2" placeholder="Добавить комментарий..."></textarea>
                <div style="display:flex; justify-content:flex-end;">
                    <button class="btn-primary" onclick="submitComment(${taskId})">Отправить</button>
                </div>
            </div>
        </div>
    `;

    document.getElementById("taskModal").style.display = "flex";
}

function closeTaskModal(e) {
    if (!e || e.target === document.getElementById("taskModal"))
        document.getElementById("taskModal").style.display = "none";
}

// ============================================================
// ДЕЙСТВИЯ НАД ЗАДАЧАМИ
// ============================================================

async function takeTask(taskId) {
    const res = await fetch(`/routers/task/task/${taskId}/take`, { method: "PATCH", headers: authHeaders() });
    if (res.ok) { closeTaskModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

function openCompleteModal(taskId) {
    completingTaskId = taskId;
    document.getElementById("completeComment").value = "";
    document.getElementById("completeModal").style.display = "flex";
}

function closeCompleteModal(e) {
    if (!e || e.target === document.getElementById("completeModal"))
        document.getElementById("completeModal").style.display = "none";
}

async function submitCompleteTask() {
    const comment = document.getElementById("completeComment").value.trim();
    const res = await fetch(`/routers/task/task/${completingTaskId}/complete`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ comment: comment || null })
    });
    if (res.ok) { closeCompleteModal(); closeTaskModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

async function acceptTask(taskId) {
    const res = await fetch(`/routers/task/task/${taskId}/accept`, { method: "PATCH", headers: authHeaders() });
    if (res.ok) { closeTaskModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

function openRejectModal(taskId) {
    rejectingTaskId = taskId;
    document.getElementById("rejectComment").value = "";
    document.getElementById("rejectModal").style.display = "flex";
}

function closeRejectModal(e) {
    if (!e || e.target === document.getElementById("rejectModal"))
        document.getElementById("rejectModal").style.display = "none";
}

async function submitRejectTask() {
    const comment = document.getElementById("rejectComment").value.trim();
    if (!comment) { alert("Укажите причину доработки"); return; }
    const res = await fetch(`/routers/task/task/${rejectingTaskId}/reject`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ comment })
    });
    if (res.ok) { closeRejectModal(); closeTaskModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

async function deleteTask(taskId) {
    if (!confirm("Удалить задачу?")) return;
    const res = await fetch("/routers/task/task/del", {
        method: "DELETE",
        headers: authHeaders(),
        body: JSON.stringify({ task_id: taskId })
    });
    if (res.ok) { closeTaskModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

async function submitComment(taskId) {
    const text = document.getElementById("newCommentText").value.trim();
    if (!text) return;
    const res = await fetch(`/routers/task/task/${taskId}/comments`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ text })
    });
    if (res.ok) { openTaskModal(taskId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

// ============================================================
// СОЗДАНИЕ ЗАДАЧИ
// ============================================================

function openCreateTaskModal() {
    if (!currentBoardId) { alert("Сначала выберите доску"); return; }
    document.getElementById("newTaskName").value = "";
    document.getElementById("newTaskDesc").value = "";
    document.getElementById("newTaskStart").value = "";
    document.getElementById("newTaskEnd").value = "";
    document.getElementById("newTaskPriority").value = "2";
    // Сбросить выбор приоритета
    document.querySelectorAll(".priority-btn").forEach(b => b.classList.remove("active"));
    document.querySelector(".priority-btn[data-id='2']").classList.add("active");
    // Заполнить список сотрудников
    const sel = document.getElementById("newTaskUser");
    sel.innerHTML = "<option value=''>Выберите сотрудника</option>";
    allUsers.filter(u => !u.is_admin && u.is_active).forEach(u => {
        const opt = document.createElement("option");
        opt.value = u.id;
        opt.textContent = `${u.surname} ${u.name}`;
        sel.appendChild(opt);
    });
    document.getElementById("createTaskModal").style.display = "flex";
}

function closeCreateTaskModal(e) {
    if (!e || e.target === document.getElementById("createTaskModal"))
        document.getElementById("createTaskModal").style.display = "none";
}

function selectPriority(btn) {
    document.querySelectorAll(".priority-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("newTaskPriority").value = btn.dataset.id;
}

async function submitCreateTask() {
    const name      = document.getElementById("newTaskName").value.trim();
    const desc      = document.getElementById("newTaskDesc").value.trim();
    const start     = document.getElementById("newTaskStart").value;
    const end       = document.getElementById("newTaskEnd").value;
    const priority  = parseInt(document.getElementById("newTaskPriority").value);
    const userId    = parseInt(document.getElementById("newTaskUser").value);

    if (!name)   { alert("Введите название задачи"); return; }
    if (!userId) { alert("Выберите ответственного сотрудника"); return; }

    // Формат дат для API: "DD/MM/YYYY HH:MM:SS"
    function toApiDate(d) {
        if (!d) return null;
        const [y, m, day] = d.split("-");
        return `${day}/${m}/${y} 00:00:00`;
    }

    const res = await fetch("/routers/task/task/create", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
            name,
            description: desc || null,
            date_start:  toApiDate(start),
            date_end:    toApiDate(end),
            priority_id: priority,
            user_id:     userId,
            board_id:    currentBoardId
        })
    });

    if (res.ok) {
        closeCreateTaskModal();
        loadBoard(currentBoardId);
    } else {
        const e = await res.json();
        alert(e.detail || "Ошибка создания задачи");
    }
}

// ============================================================
// КОЛОНКИ
// ============================================================

function openCreateColumnModal() {
    if (!currentBoardId) { alert("Сначала выберите доску"); return; }
    document.getElementById("newColumnName").value = "";
    document.getElementById("createColumnModal").style.display = "flex";
}

function closeColumnModal(e) {
    if (!e || e.target === document.getElementById("createColumnModal"))
        document.getElementById("createColumnModal").style.display = "none";
}

async function submitCreateColumn() {
    const name = document.getElementById("newColumnName").value.trim();
    if (!name) { alert("Введите название колонки"); return; }

    const res = await fetch(`/routers/column/boards/${currentBoardId}/columns`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ name })
    });

    if (res.ok) { closeColumnModal(); loadBoard(currentBoardId); }
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

async function renameColumn(columnId, oldName) {
    const name = prompt("Новое название колонки:", oldName);
    if (!name || name.trim() === oldName) return;
    const res = await fetch(`/routers/column/alter_title/${columnId}`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ name: name.trim() })
    });
    if (res.ok) loadBoard(currentBoardId);
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

async function deleteColumn(columnId) {
    if (!confirm("Удалить колонку? Все задачи в ней также будут удалены.")) return;
    const res = await fetch("/routers/column/columns/del", {
        method: "DELETE",
        headers: authHeaders(),
        body: JSON.stringify({ column_id: columnId })
    });
    if (res.ok) loadBoard(currentBoardId);
    else { const e = await res.json(); alert(e.detail || "Ошибка"); }
}

// ============================================================
// ДОСКА (СОЗДАНИЕ ЧЕРЕЗ МОДАЛ)
// ============================================================

function openCreateBoardModal() {
    document.getElementById("modalBoardName").value = "";
    document.getElementById("modalBoardDesc").value = "";
    document.getElementById("createBoardModal").style.display = "flex";
}

function closeBoardModal(e) {
    if (!e || e.target === document.getElementById("createBoardModal"))
        document.getElementById("createBoardModal").style.display = "none";
}

async function submitCreateBoard() {
    const name = document.getElementById("modalBoardName").value.trim();
    const desc = document.getElementById("modalBoardDesc").value.trim();
    if (!name) { alert("Введите название доски"); return; }

    const res = await fetch("/routers/board/create_board", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ name, description: desc || null })
    });

    if (res.ok) {
        closeBoardModal();
        await loadBoards();
        const data = await res.json().catch(() => null);
        if (data && data.board_id) loadBoard(data.board_id);
    } else {
        const e = await res.json();
        alert(e.detail || "Ошибка создания доски");
    }
}

// ============================================================
// СОТРУДНИКИ
// ============================================================

async function loadUsers() {
    if (!currentUser.is_admin) return;
    try {
        const res = await fetch("/routers/user/user/view", { headers: authHeaders() });
        if (!res.ok) return;
        allUsers = await res.json();
    } catch { allUsers = []; }
}

async function loadRoles() {
    try {
        const res = await fetch("/routers/user/roles", { headers: authHeaders() });
        if (res.ok) allRoles = await res.json();
    } catch { allRoles = []; }
}

async function loadPriorities() {
    try {
        const res = await fetch("/routers/task/priorities", { headers: authHeaders() });
        if (res.ok) priorities = await res.json();
    } catch { priorities = []; }
}

function renderUsersTable() {
    const tbody = document.getElementById("usersBody");
    const noMsg = document.getElementById("noUsersMsg");
    tbody.innerHTML = "";

    const nonAdmins = allUsers.filter(u => !u.is_admin);
    if (nonAdmins.length === 0) {
        noMsg.style.display = "flex";
        document.getElementById("usersTable").style.visibility = "hidden";
        return;
    }
    noMsg.style.display = "none";
    document.getElementById("usersTable").style.visibility = "visible";

    nonAdmins.forEach(u => {
        const role = allRoles.find(r => r.role_id === u.role_id);
        const fullName = `${u.surname} ${u.name}${u.patronymic ? " " + u.patronymic : ""}`;
        const statusClass = u.is_active ? "status-active" : "status-inactive";
        const statusText  = u.is_active ? "Активен" : "Ожидает активации";

        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><span class="user-fullname">${escHtml(fullName)}</span></td>
            <td>${escHtml(u.email)}</td>
            <td>${role ? escHtml(role.name) : "—"}</td>
            <td><span class="status-badge ${statusClass}">${statusText}</span></td>
            <td>
                <button class="btn-delete-user" onclick="deleteUser(${u.id}, '${escHtml(fullName)}')">Удалить</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

// Перегрузить и отрисовать при переходе на раздел
async function loadUsers() {
    if (!currentUser.is_admin) return;
    try {
        const res = await fetch("/routers/user/user/view", { headers: authHeaders() });
        if (!res.ok) return;
        allUsers = await res.json();
        renderUsersTable();
    } catch { allUsers = []; }
}

// ===== ADD USER =====
function openAddUserModal() {
    document.getElementById("newUserSurname").value   = "";
    document.getElementById("newUserName").value      = "";
    document.getElementById("newUserPatronymic").value = "";
    document.getElementById("newUserEmail").value     = "";
    // Заполнить роли
    const sel = document.getElementById("newUserRole");
    sel.innerHTML = "<option value=''>— не указана —</option>";
    allRoles.forEach(r => {
        const opt = document.createElement("option");
        opt.value = r.role_id;
        opt.textContent = r.name;
        sel.appendChild(opt);
    });
    document.getElementById("addUserModal").style.display = "flex";
}

function closeAddUserModal(e) {
    if (!e || e.target === document.getElementById("addUserModal"))
        document.getElementById("addUserModal").style.display = "none";
}

async function submitAddUser() {
    const surname    = document.getElementById("newUserSurname").value.trim();
    const name       = document.getElementById("newUserName").value.trim();
    const patronymic = document.getElementById("newUserPatronymic").value.trim();
    const email      = document.getElementById("newUserEmail").value.trim();
    const roleId     = document.getElementById("newUserRole").value;

    if (!surname || !name || !email) { alert("Заполните обязательные поля"); return; }

    const res = await fetch("/routers/user/user/create", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
            surname,
            name,
            patronymic: patronymic || null,
            email,
            role_id: roleId ? parseInt(roleId) : null
        })
    });

    if (res.ok) {
        const data = await res.json();
        closeAddUserModal();
        await loadUsers();
        // Показать пригласительную ссылку
        const link = window.location.origin + data.invite_link;
        document.getElementById("inviteLinkText").textContent = link;
        document.getElementById("inviteLinkModal").style.display = "flex";
    } else {
        const e = await res.json();
        alert(e.detail || "Ошибка создания сотрудника");
    }
}

function closeInviteLinkModal(e) {
    if (!e || e.target === document.getElementById("inviteLinkModal"))
        document.getElementById("inviteLinkModal").style.display = "none";
}

function copyInviteLink() {
    const text = document.getElementById("inviteLinkText").textContent;
    navigator.clipboard.writeText(text).then(() => {
        const btn = document.getElementById("copyBtn");
        btn.textContent = "Скопировано ✓";
        setTimeout(() => btn.textContent = "Копировать", 2000);
    });
}

async function deleteUser(userId, fullName) {
    if (!confirm(`Удалить сотрудника ${fullName}?`)) return;
    const res = await fetch(`/routers/user/user/del/${userId}`, {
        method: "DELETE",
        headers: authHeaders()
    });
    if (res.ok) await loadUsers();
    else { const e = await res.json(); alert(e.detail || "Ошибка удаления"); }
}

// ============================================================
// ВЫХОД
// ============================================================

function logout() {
    document.cookie = "access_token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
    window.location.href = "/login";
}
