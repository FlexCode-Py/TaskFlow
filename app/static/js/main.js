// ============================================================
// АКТИВАЦИЯ УЧЁТНОЙ ЗАПИСИ ПО ПРИГЛАСИТЕЛЬНОЙ ССЫЛКЕ
// ============================================================

document.addEventListener("DOMContentLoaded", async () => {
    const loadingEl = document.getElementById("loadingMsg");
    const contentEl = document.getElementById("activateContent");
    const invalidEl = document.getElementById("invalidToken");
    const errorEl   = document.getElementById("errorMsg");

    // Извлечь токен из URL: /activate/{token}
    const parts = window.location.pathname.split("/");
    const token = parts[parts.length - 1];

    if (!token || token === "activate") {
        loadingEl.style.display = "none";
        invalidEl.style.display = "block";
        return;
    }

    // Попробовать получить информацию о приглашении через проверку токена
    // (получаем данные через GET /auth/invite/{token} если эндпоинт есть,
    //  иначе просто показываем форму)
    try {
        const res = await fetch(`/auth/invite/${token}`);
        if (res.ok) {
            const data = await res.json();
            document.getElementById("userEmail").textContent = data.email || "—";
        }
    } catch {
        // эндпоинт может не существовать — показываем форму без email
    }

    loadingEl.style.display = "none";
    contentEl.style.display = "block";
    document.getElementById("activateToken").value = token;

    // Форма активации
    const activateForm = document.getElementById("activateForm");
    activateForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const password = document.getElementById("password").value;

        if (password.length < 6) {
            showError(errorEl, "Пароль должен содержать не менее 6 символов");
            return;
        }
        if (!password.match(/^[a-zA-Z0-9!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]*$/)) {
            showError(errorEl, "Пароль должен содержать только латинские символы");
            return;
        }

        try {
            const res = await fetch("/auth/activate", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ token, password })
            });

            if (res.ok) {
                const data = await res.json();
                // Сохранить токен и перейти в дашборд
                document.cookie = `access_token=${data.access_token}; path=/`;
                window.location.href = "/dashboard";
            } else {
                const err = await res.json();
                if (err.detail && err.detail.includes("not found")) {
                    contentEl.style.display = "none";
                    invalidEl.style.display = "block";
                } else {
                    showError(errorEl, err.detail || "Ошибка активации");
                }
            }
        } catch {
            showError(errorEl, "Ошибка соединения с сервером");
        }
    });
});

function showError(el, msg) {
    if (!el) return;
    el.textContent = msg;
    el.style.display = "block";
}
