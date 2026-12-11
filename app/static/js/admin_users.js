/* Admin users: role toggle (PUT /api/users/{username}/role) and block / unblock (PUT /api/users/{username}/access). */

"use strict";

(function initAdminUsers() {
  const root = document.getElementById("admin-users");
  if (!root) return;

  const blockedTotal = root.querySelector("[data-blocked-total]");

  root.addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    const row = button && button.closest("[data-user-row]");
    if (!row) return;

    const username = encodeURIComponent(row.dataset.username);
    const error = row.querySelector("[data-error]");
    Ui.say(error, "");

    if (button.dataset.role) {
      if (button.classList.contains("is-active")) return;
      const role = button.dataset.role;
      const group = button.parentElement;
      group.querySelectorAll("button").forEach((b) => { b.disabled = true; });

      const result = await Api.put(`/api/users/${username}/role`, { role });
      group.querySelectorAll("button").forEach((b) => { b.disabled = false; });

      if (!result.ok) {
        Ui.say(error, result.error);
        return;
      }
      group.querySelectorAll("button").forEach((b) => {
        const on = b.dataset.role === role;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", String(on));
      });
      return;
    }

    if (button.dataset.block) {
      const block = button.dataset.block === "true";
      Ui.setLoading(button, true, block ? "Blocking" : "Unblocking");
      const result = await Api.put(`/api/users/${username}/access`, { is_blocked: block });
      Ui.setLoading(button, false);

      if (!result.ok) {
        Ui.say(error, result.error);
        return;
      }

      row.classList.toggle("is-blocked", block);
      row.querySelector("[data-status]").innerHTML = block
        ? '<span class="pill pill--danger pill--dot">Blocked</span>'
        : '<span class="pill pill--accent pill--dot">Active</span>';
      button.dataset.block = block ? "false" : "true";
      button.textContent = block ? "Unblock" : "Block";
      button.classList.toggle("btn--ghost", block);
      button.classList.toggle("btn--danger-outline", !block);
      blockedTotal.textContent = Number(blockedTotal.textContent) + (block ? 1 : -1);
    }
  });
})();
