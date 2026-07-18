// ============================================================
// РЕГИСТРАЦИЯ
// ============================================================

const registerForm = document.getElementById("registerForm");

if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const errorEl = document.getElementById("errorMsg");

        const data = {
            surname:         document.getElementById("surname").value.trim(),
            name:            document.getElementById("name").value.trim(),
            patronymic:      document.getElementById("patronymic").value.trim() || null,
            email:           document.getElementById("email").value.trim(),
            hashed_password: document.getElementById("password").value
        };

        if (!data.surname || !data.name || !data.email || !data.hashed_password) {
            showError(errorEl, "Заполните все обязательные поля");
            return;
        }

        if (data.hashed_password.length < 6) {
            showError(errorEl, "Пароль должен содержать не менее 6 символов");
            return;
        }

        try {
            const response = await fetch("/auth/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                // После регистрации — авторизуемся
                const loginRes = await fetch("/auth/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ email: data.email, password: data.hashed_password })
                });
                if (loginRes.ok) {
                    const result = await loginRes.json();
                    document.cookie = `access_token=${result.access_token}; path=/`;
                    window.location.href = "/dashboard";
                } else {
                    window.location.href = "/login";
                }
            } else {
                const error = await response.json();
                showError(errorEl, error.detail || "Ошибка регистрации");
            }
        } catch {
            showError(errorEl, "Ошибка соединения с сервером");
        }
    });
}

// ============================================================
// АВТОРИЗАЦИЯ
// ============================================================

const loginForm = document.getElementById("loginForm");

if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const errorEl = document.getElementById("errorMsg");

        const data = {
            email:    document.getElementById("email").value.trim(),
            password: document.getElementById("password").value
        };

        try {
            const response = await fetch("/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                const result = await response.json();
                document.cookie = `access_token=${result.access_token}; path=/`;
                window.location.href = "/dashboard";
            } else {
                const error = await response.json();
                if (error.detail === "user inactive") {
                    showError(errorEl, "Учётная запись не активирована. Перейдите по пригласительной ссылке.");
                } else {
                    showError(errorEl, "Неверный email или пароль");
                }
            }
        } catch {
            showError(errorEl, "Ошибка соединения с сервером");
        }
    });
}

function showError(el, msg) {
    if (!el) return;
    el.textContent = msg;
    el.style.display = "block";
}
