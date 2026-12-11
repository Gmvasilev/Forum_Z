/* Invitations page: accept / decline my pending invitations (PUT /api/topics/{id}/invitations/me). */

"use strict";

(function initInvitations() {
  const root = document.getElementById("invitations");
  if (!root) return;

  const pendingTotal = root.querySelector("[data-pending-total]");

  const answer = (topicId, status) => Api.put(`/api/topics/${topicId}/invitations/me`, { status });

  /** One fewer pending: the "PENDING N" label, the header badge and the empty state. */
  const onAnswered = () => {
    const left = Math.max(0, Number(pendingTotal.textContent) - 1);
    pendingTotal.textContent = left;
    Header.bumpInvites(-1);
    // Accepted rows stay (with their "Open topic" link); the empty state shows once no row is left
    root.querySelector("[data-empty]").hidden = Boolean(root.querySelector("[data-invite]"));
  };

  root.addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    const row = button && button.closest("[data-invite]");
    if (!row) return;

    const topicId = row.dataset.topicId;
    const confirmBox = row.querySelector("[data-confirm]");
    const error = row.querySelector("[data-error]");
    Ui.say(error, "");

    if (button.matches("[data-accept]")) {
      row.querySelectorAll("[data-actions] button").forEach((b) => { b.disabled = true; });
      Ui.setLoading(button, true, "Accepting");
      const result = await answer(topicId, "accepted");

      if (!result.ok) {
        Ui.setLoading(button, false);
        row.querySelectorAll("[data-actions] button").forEach((b) => { b.disabled = false; });
        Ui.say(error, result.error);
        return;
      }

      // ACCEPTED tag + a link to the topic, which the user can open now
      row.dataset.answered = "accepted";
      const actions = row.querySelector("[data-actions]");
      actions.innerHTML = "";
      const tag = document.createElement("span");
      tag.className = "pill pill--accent pill--dot";
      tag.textContent = "Accepted";
      const link = document.createElement("a");
      link.className = "act";
      link.href = `/topics/${topicId}`;
      link.textContent = "Open topic →";
      actions.append(tag, link);
      onAnswered();
      return;
    }

    if (button.matches("[data-decline]")) {
      confirmBox.hidden = false;
      row.querySelector("[data-actions]").hidden = true;
      return;
    }

    if (button.matches("[data-keep]")) {
      confirmBox.hidden = true;
      row.querySelector("[data-actions]").hidden = false;
      return;
    }

    if (button.matches("[data-decline-confirm]")) {
      Ui.setLoading(button, true, "Declining");
      const result = await answer(topicId, "declined");

      if (!result.ok) {
        Ui.setLoading(button, false);
        Ui.say(error, result.error);
        return;
      }

      row.remove();
      onAnswered();
    }
  });
})();
