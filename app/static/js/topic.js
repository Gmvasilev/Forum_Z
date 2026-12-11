/* Topic page: post / edit / delete replies, reactions, best reply, and the topic's own actions. */

"use strict";

(function initTopic() {
  const root = document.getElementById("topic");
  if (!root) return;

  const topicId = root.dataset.topicId;
  const topicUrl = `/api/topics/${topicId}`;

  /** Reload, landing on a post (#p3) when given. */
  const reloadAt = (hash) => {
    if (hash) window.location.hash = hash;
    window.location.reload();
  };

  const postOf = (el) => el.closest("[data-reply-id]");
  const postError = (post, text) => Ui.say(post.querySelector("[data-error]"), text);

  /* ---------------------------------------------------------- New reply */

  const form = document.getElementById("reply-form");
  if (form) {
    Forms.bindCounters(form);

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      Forms.clearErrors(form);

      const content = form.content.value.trim();
      const error = Forms.lengthError(content, 2, 8192, "Your reply");
      if (error) {
        Forms.setError(form, "content", error);
        return;
      }

      const button = form.querySelector("button[type=submit]");
      Ui.setLoading(button, true, "Posting");
      const result = await Api.post(`${topicUrl}/replies`, { content });

      if (!result.ok) {
        Ui.setLoading(button, false);
        Forms.showApiError(form, result);
        return;
      }

      // The new reply is last: its number is the count of replies + 1 (opening post is #1)
      const number = root.querySelectorAll("[data-reply-id]").length + 2;
      form.reset();
      reloadAt(`p${number}`);
    });
  }

  /* ---------------------------------------------------------- Reply actions (event delegation) */

  root.addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    if (!button || !root.contains(button)) return;
    const post = postOf(button);

    if (button.matches("[data-react]") && post) return react(post, button);
    if (button.matches("[data-edit]") && post) return startEdit(post);
    if (button.matches("[data-delete]") && post) {
      post.querySelector("[data-delete-confirm]").hidden = false;
      return;
    }
    if (button.matches("[data-delete-cancel]") && post) {
      post.querySelector("[data-delete-confirm]").hidden = true;
      return;
    }
    if (button.matches("[data-delete-confirm-btn]") && post) return deleteReply(post, button);
    if (button.matches("[data-best]") && post) return setBest(post, button);
  });

  async function react(post, button) {
    if (button.getAttribute("aria-disabled") === "true" || button.classList.contains("is-loading")) return;
    postError(post, "");

    const replyId = post.dataset.replyId;
    const type = button.dataset.react;
    const url = `/api/replies/${replyId}/reactions`;
    const removing = button.classList.contains("is-on");

    button.classList.add("is-loading");
    const result = removing ? await Api.delete(url) : await Api.put(url, { reaction_type: type });
    button.classList.remove("is-loading");

    if (!result.ok) {
      postError(post, result.error);
      return;
    }

    const data = result.data;
    post.querySelector('[data-count="like"]').textContent = data.like_count;
    post.querySelector('[data-count="dislike"]').textContent = data.dislike_count;
    post.querySelectorAll("[data-react]").forEach((b) => {
      const on = b.dataset.react === data.current_user_reaction;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-pressed", String(on));
    });
  }

  function startEdit(post) {
    if (post.querySelector("[data-edit-form]")) return;
    postError(post, "");

    const body = post.querySelector("[data-body]");
    const actions = post.querySelector("[data-actions]");
    const original = body.textContent;

    const editor = document.createElement("form");
    editor.setAttribute("data-edit-form", "");
    editor.noValidate = true;
    editor.innerHTML = `
      <label class="sr-only" for="edit-${post.dataset.replyId}">Edit reply</label>
      <textarea class="textarea textarea--edit" id="edit-${post.dataset.replyId}" name="content" maxlength="8192"></textarea>
      <p class="field__error" data-error-for="content" hidden></p>
      <p class="field__error" data-form-error hidden></p>
      <div class="post__edit-actions">
        <span class="field__counter mono edit-counter" data-counter="content" data-max="8192"></span>
        <button class="btn btn--ghost btn--sm" type="button" data-edit-cancel>Cancel</button>
        <button class="btn btn--primary btn--sm" type="submit">Save</button>
      </div>`;
    editor.content.value = original;

    body.hidden = true;
    actions.hidden = true;
    body.after(editor);
    Forms.bindCounters(editor);
    editor.content.focus();

    const close = () => {
      editor.remove();
      body.hidden = false;
      actions.hidden = false;
    };

    editor.querySelector("[data-edit-cancel]").addEventListener("click", close);
    editor.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });

    editor.addEventListener("submit", async (e) => {
      e.preventDefault();
      Forms.clearErrors(editor);

      const content = editor.content.value.trim();
      const error = Forms.lengthError(content, 2, 8192, "Your reply");
      if (error) {
        Forms.setError(editor, "content", error);
        return;
      }
      if (content === original.trim()) {
        close();
        return;
      }

      const save = editor.querySelector("button[type=submit]");
      Ui.setLoading(save, true, "Saving");
      const result = await Api.patch(`/api/replies/${post.dataset.replyId}`, { content });

      if (!result.ok) {
        Ui.setLoading(save, false);
        Forms.showApiError(editor, result);
        return;
      }

      body.textContent = result.data.content;
      close();
      // Keep the best reply quote in step
      if (post.hasAttribute("data-best")) {
        const quote = root.querySelector(".best-reply .post__body");
        if (quote) quote.textContent = result.data.content;
      }
    });
  }

  async function deleteReply(post, button) {
    Ui.setLoading(button, true, "Deleting");
    const result = await Api.delete(`/api/replies/${post.dataset.replyId}`);

    if (!result.ok) {
      Ui.setLoading(button, false);
      postError(post, result.error);
      return;
    }

    // The best reply box and the SOLVED badge depend on it: simplest is to re-render
    if (post.hasAttribute("data-best")) {
      reloadAt("");
      return;
    }

    post.remove();
    renumber();
  }

  /** After a delete: #2, #3, … in order again, and the reply counts. */
  function renumber() {
    const posts = root.querySelectorAll("[data-reply-id]");
    posts.forEach((post, index) => {
      const number = index + 2;
      post.id = `p${number}`;
      const link = post.querySelector("[data-num]");
      link.textContent = `#${number}`;
      link.href = `#p${number}`;
    });
    root.querySelectorAll("[data-reply-total]").forEach((el) => { el.textContent = posts.length; });
  }

  async function setBest(post, button) {
    postError(post, "");
    const clearing = button.dataset.best === "clear";
    Ui.setLoading(button, true, clearing ? "Unmarking" : "Marking");

    const result = clearing
      ? await Api.delete(`${topicUrl}/best-reply`)
      : await Api.put(`${topicUrl}/best-reply`, { reply_id: Number(post.dataset.replyId) });

    if (!result.ok) {
      Ui.setLoading(button, false);
      postError(post, result.error);
      return;
    }
    reloadAt(clearing ? "" : post.id);
  }

  /* ---------------------------------------------------------- Sidebar: visibility, lock, delete */

  const aside = root.querySelector(".topic-aside");
  if (!aside) return;
  const asideError = aside.querySelector("[data-aside-error]");

  aside.addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    Ui.say(asideError, "");

    if (button.matches("[data-visibility]")) {
      const makePrivate = button.dataset.visibility === "private";
      Ui.setLoading(button, true, "Saving");
      const result = await Api.put(`${topicUrl}/visibility`, { is_private: makePrivate });
      if (!result.ok) {
        Ui.setLoading(button, false);
        Ui.say(asideError, result.error);
        return;
      }
      reloadAt("");
    }

    if (button.matches("[data-lock]")) {
      const lock = button.dataset.lock === "lock";
      Ui.setLoading(button, true, lock ? "Locking" : "Unlocking");
      const result = await Api.put(`${topicUrl}/lock`, { is_locked: lock });
      if (!result.ok) {
        Ui.setLoading(button, false);
        Ui.say(asideError, result.error);
        return;
      }
      reloadAt("");
    }

    const confirmBox = aside.querySelector("[data-topic-delete-confirm]");
    if (button.matches("[data-topic-delete]")) confirmBox.hidden = false;
    if (button.matches("[data-topic-delete-cancel]")) confirmBox.hidden = true;

    if (button.matches("[data-topic-delete-confirm-btn]")) {
      Ui.setLoading(button, true, "Deleting");
      const result = await Api.delete(topicUrl);
      if (!result.ok) {
        Ui.setLoading(button, false);
        Ui.say(asideError, result.error);
        return;
      }
      window.location.href = "/";
    }
  });
})();
