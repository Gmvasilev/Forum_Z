/* Login and register pages. Both post JSON to the API; the API sets the auth cookies. */

"use strict";

(function initLogin() {
  const form = document.getElementById("login-form");
  if (!form) return;

  Forms.bindPasswordToggles(form);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    Forms.clearErrors(form);

    const username = form.username.value.trim();
    const password = form.password.value;
    if (!username) Forms.setError(form, "username", "Enter your username.");
    if (!password) Forms.setError(form, "password", "Enter your password.");
    if (!username || !password) return;

    // UserLogin needs 2-16 / 8+ characters; anything else can't match an account
    if (username.length < 2 || username.length > 16 || password.length < 8) {
      Forms.setFormError(form, "Invalid username or password");
      return;
    }

    const button = form.querySelector("button[type=submit]");
    Ui.setLoading(button, true, "Logging in");
    const result = await Api.post("/api/sessions", { username, password }, { allow401: true });

    if (result.ok) {
      window.location.href = "/";
      return;
    }

    Ui.setLoading(button, false);
    // 403 here means a session already exists (require_guest): just go in
    if (result.status === 403) {
      window.location.href = "/";
      return;
    }
    Forms.showApiError(form, result);
  });
})();

(function initRegister() {
  const form = document.getElementById("register-form");
  if (!form) return;

  Forms.bindPasswordToggles(form);
  Forms.bindCounters(form);

  const rule = form.querySelector("[data-password-rule]");
  const confirmOk = form.querySelector("[data-confirm-ok]");

  // Confirm password is checked here only (the API has no field for it)
  const checkPasswords = (showMismatch) => {
    const password = form.password.value;
    const confirm = form.password_confirm.value;
    rule.classList.toggle("is-ok", password.length >= 8);

    const match = confirm.length > 0 && confirm === password;
    confirmOk.hidden = !match;
    if (match || !confirm) {
      Forms.setError(form, "password_confirm", "");
    } else if (showMismatch) {
      Forms.setError(form, "password_confirm", "Passwords don't match.");
    }
    return match;
  };

  form.password.addEventListener("input", () => checkPasswords(false));
  form.password_confirm.addEventListener("input", () => checkPasswords(false));
  form.password_confirm.addEventListener("blur", () => checkPasswords(true));

  const validate = () => {
    const errors = {
      first_name: Forms.lengthError(form.first_name.value, 2, 32, "First name"),
      last_name: Forms.lengthError(form.last_name.value, 2, 32, "Last name"),
      username: Forms.lengthError(form.username.value, 2, 16, "Username"),
      email: "",
      password: form.password.value.length < 8 ? "Password must be at least 8 characters." : "",
      password_confirm: "",
    };

    const email = form.email.value.trim();
    if (email.length < 6 || email.length > 254 || !form.email.checkValidity()) {
      errors.email = "Enter a valid email address.";
    }
    if (!checkPasswords(true)) {
      errors.password_confirm = form.password_confirm.value ? "Passwords don't match." : "Confirm your password.";
    }

    let valid = true;
    Object.entries(errors).forEach(([name, message]) => {
      if (message) valid = false;
      Forms.setError(form, name, message);
    });
    return valid;
  };

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    Forms.clearErrors(form);
    if (!validate()) return;

    const body = {
      first_name: form.first_name.value.trim(),
      last_name: form.last_name.value.trim(),
      username: form.username.value.trim(),
      email: form.email.value.trim(),
      password: form.password.value,
    };

    const button = form.querySelector("button[type=submit]");
    Ui.setLoading(button, true, "Creating account");
    const result = await Api.post("/api/users", body);

    if (!result.ok) {
      Ui.setLoading(button, false);
      Forms.showApiError(form, result);
      return;
    }

    // Account created: log straight in
    const login = await Api.post("/api/sessions", { username: body.username, password: body.password }, { allow401: true });
    window.location.href = login.ok ? "/" : "/login";
  });
})();
