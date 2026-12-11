/* My account: PATCH /api/users/me (only the changed fields + current_password), DELETE /api/users/me. */

"use strict";

(function initAccount() {
  const form = document.getElementById("account-form");
  if (!form) return;

  Forms.bindPasswordToggles(form);

  const saved = form.querySelector("[data-saved]");
  const confirmOk = form.querySelector("[data-confirm-ok]");
  const original = {
    first_name: form.dataset.firstName,
    last_name: form.dataset.lastName,
    email: form.dataset.email,
  };

  // New password confirm: checked here only (the API has no field for it)
  const passwordsMatch = () => {
    const password = form.new_password.value;
    const confirm = form.new_password_confirm.value;
    const match = Boolean(password) && confirm === password;
    confirmOk.hidden = !match;
    return !password || match;
  };
  form.new_password.addEventListener("input", passwordsMatch);
  form.new_password_confirm.addEventListener("input", () => {
    passwordsMatch();
    Forms.setError(form, "new_password_confirm", "");
  });
  form.addEventListener("input", () => Ui.say(saved, ""));

  const validate = (changes) => {
    const errors = {};
    if ("first_name" in changes) errors.first_name = Forms.lengthError(changes.first_name, 2, 32, "First name");
    if ("last_name" in changes) errors.last_name = Forms.lengthError(changes.last_name, 2, 32, "Last name");
    if ("email" in changes && (changes.email.length < 6 || !form.email.checkValidity())) errors.email = "Enter a valid email address.";
    if ("new_password" in changes && changes.new_password.length < 8) errors.new_password = "Password must be at least 8 characters.";
    if (!passwordsMatch()) errors.new_password_confirm = "Passwords don't match.";
    if (form.current_password.value.length < 8) errors.current_password = "Enter your current password to save changes.";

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
    Ui.say(saved, "");

    const changes = {};
    ["first_name", "last_name", "email"].forEach((name) => {
      const value = form[name].value.trim();
      if (value !== original[name]) changes[name] = value;
    });
    if (form.new_password.value) changes.new_password = form.new_password.value;

    if (!Object.keys(changes).length) {
      Forms.setFormError(form, "Nothing to save: change a field first.");
      return;
    }
    if (!validate(changes)) return;

    const button = form.querySelector("button[type=submit]");
    Ui.setLoading(button, true, "Saving");
    const result = await Api.patch("/api/users/me", { ...changes, current_password: form.current_password.value }, { allow401: true });
    Ui.setLoading(button, false);

    if (!result.ok) {
      // Wrong current password (400 from try_login, or 401), email taken (409): next to the field
      if (result.status === 400 || result.status === 401) {
        Forms.setError(form, "current_password", result.error);
      } else if (result.status === 409) {
        Forms.setError(form, "email", result.error);
      } else {
        Forms.showApiError(form, result);
      }
      return;
    }

    const user = result.data;
    original.first_name = user.first_name;
    original.last_name = user.last_name;
    original.email = user.email;
    form.first_name.value = user.first_name;
    form.last_name.value = user.last_name;
    form.email.value = user.email;
    form.new_password.value = "";
    form.new_password_confirm.value = "";
    form.current_password.value = "";
    confirmOk.hidden = true;

    document.querySelector("[data-full-name]").textContent = `${user.first_name} ${user.last_name}`;
    document.querySelector("[data-email]").textContent = user.email;
    const menuEmail = document.querySelector(".menu__head span");
    if (menuEmail) menuEmail.textContent = user.email;

    saved.hidden = false;
  });

  /* ---------------------------------------------------------- Deactivate */

  const box = document.getElementById("deactivate");
  const confirmBox = box.querySelector("[data-deactivate-confirm]");
  const openButton = box.querySelector("[data-deactivate]");

  openButton.addEventListener("click", () => { confirmBox.hidden = false; openButton.hidden = true; });
  box.querySelector("[data-deactivate-cancel]").addEventListener("click", () => { confirmBox.hidden = true; openButton.hidden = false; });
  box.querySelector("[data-deactivate-confirm-btn]").addEventListener("click", async (e) => {
    const button = e.currentTarget;
    Ui.setLoading(button, true, "Deactivating");
    const result = await Api.delete("/api/users/me");
    if (!result.ok) {
      Ui.setLoading(button, false);
      Ui.say(box.querySelector("[data-deactivate-error]"), result.error);
      return;
    }
    window.location.href = "/login";      // the API cleared the cookies
  });
})();
