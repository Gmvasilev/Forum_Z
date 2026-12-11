/* Topic page, private topics: the Manage invites dialog (author / admin) and Leave topic (invitee). */

"use strict";

(function initTopicInvites() {
  const root = document.getElementById("topic");
  if (!root) return;

  const topicId = root.dataset.topicId;
  const invitesUrl = `/api/topics/${topicId}/invitations`;

  /* ---------------------------------------------------------- Leave topic */

  const leaveConfirm = root.querySelector("[data-leave-confirm]");
  if (leaveConfirm) {
    const asideError = root.querySelector("[data-aside-error]");

    root.querySelector("[data-leave]").addEventListener("click", () => { leaveConfirm.hidden = false; });
    root.querySelector("[data-leave-cancel]").addEventListener("click", () => { leaveConfirm.hidden = true; });
    root.querySelector("[data-leave-confirm-btn]").addEventListener("click", async (e) => {
      const button = e.currentTarget;
      Ui.say(asideError, "");
      Ui.setLoading(button, true, "Leaving");
      // Accepted -> declined is how an invitee leaves (invitations_api_router.answer_invitation)
      const result = await Api.put(`${invitesUrl}/me`, { status: "declined" });

      if (!result.ok) {
        Ui.setLoading(button, false);
        Ui.say(asideError, result.error);
        return;
      }

      root.querySelector(".topic-layout").remove();
      root.querySelector("[data-left-state]").hidden = false;
      window.scrollTo(0, 0);
    });
  }

  /* ---------------------------------------------------------- Manage invites dialog */

  const dialog = document.getElementById("invites-dialog");
  if (!dialog) return;

  const form = document.getElementById("invite-form");
  const people = dialog.querySelector("[data-invite-people]");
  const total = dialog.querySelector("[data-invite-total]");

  const STATUS = {
    accepted: { pill: "pill--accent", text: (d) => `Accepted ${d}` },
    pending: { pill: "", text: () => "Waiting for an answer" },
    declined: { pill: "pill--danger", text: (d) => `Declined ${d}` },
  };

  const shortDate = (iso) => (iso ? new Date(iso).toLocaleDateString("en", { month: "short", day: "numeric" }) : "");

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function personRow(invitation) {
    const { user, status, answered_at: answeredAt } = invitation;
    const row = el("div", "person");
    row.dataset.userId = user.user_id;

    const info = el("div", "person__info");
    info.append(el("b", "", user.username), el("span", "", STATUS[status].text(shortDate(answeredAt))));

    const pill = el("span", `pill ${STATUS[status].pill}`.trim(), status);
    row.append(el("div", "avatar avatar--md", user.username.slice(0, 2)), info, pill);

    if (status === "declined") {
      const again = el("button", "btn btn--ghost btn--xs", "Invite again");
      again.type = "button";
      again.dataset.inviteAgain = user.username;
      row.append(again);
    }

    const remove = el("button", "btn btn--icon person__remove");
    remove.type = "button";
    remove.dataset.remove = user.user_id;
    remove.setAttribute("aria-label", `Remove ${user.username}`);
    remove.innerHTML = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>';
    row.append(remove);
    return row;
  }

  async function loadPeople() {
    const result = await Api.get(`${invitesUrl}?limit=100`);
    people.innerHTML = "";

    if (!result.ok) {
      people.append(el("p", "field__error", result.error));
      return;
    }

    total.textContent = result.data.total;
    if (!result.data.items.length) {
      people.append(el("p", "muted invite-people__note", "Nobody is invited yet."));
      return;
    }
    result.data.items.forEach((invitation) => people.append(personRow(invitation)));
  }

  async function invite(username, button) {
    Forms.clearErrors(form);
    Ui.setLoading(button, true, "Inviting");
    const result = await Api.post(invitesUrl, { username });
    Ui.setLoading(button, false);

    if (!result.ok) {
      // 404 unknown user, 409 already invited, 400 author / public topic: all shown under the input
      if (Array.isArray(result.data && result.data.detail)) Forms.showApiError(form, result);
      else Forms.setError(form, "username", result.error);
      return false;
    }
    await loadPeople();
    return true;
  }

  root.querySelectorAll("[data-manage-invites]").forEach((button) => {
    button.addEventListener("click", () => {
      Forms.clearErrors(form);
      form.reset();
      dialog.showModal();
      form.username.focus();
      loadPeople();
    });
  });

  dialog.querySelector("[data-dialog-close]").addEventListener("click", () => dialog.close());
  // Click on the backdrop closes it
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = form.username.value.trim();
    if (!/^[A-Za-z0-9_]{2,16}$/.test(username)) {
      Forms.setError(form, "username", "Usernames are 2-16 letters, numbers or underscores.");
      return;
    }
    if (await invite(username, form.querySelector("button[type=submit]"))) form.reset();
  });

  people.addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    Forms.clearErrors(form);

    if (button.dataset.inviteAgain) {
      await invite(button.dataset.inviteAgain, button);
      return;
    }

    if (button.dataset.remove) {
      button.disabled = true;
      const result = await Api.delete(`${invitesUrl}?user_id=${encodeURIComponent(button.dataset.remove)}`);
      if (!result.ok) {
        button.disabled = false;
        Forms.setFormError(form, result.error);
        return;
      }
      await loadPeople();
    }
  });
})();
