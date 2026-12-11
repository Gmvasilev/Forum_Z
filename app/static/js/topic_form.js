/* New topic (POST /api/topics) and edit topic (PATCH /api/topics/{id} with only the changed fields). */

"use strict";

(function initTopicForm() {
  const form = document.getElementById("topic-form");
  if (!form) return;

  const topicId = form.dataset.topicId;          // set when editing
  const editing = Boolean(topicId);
  const limits = {
    title: { min: 16, max: 128, label: "Title" },
    content: { min: 32, max: 8192, label: "Content" },
  };

  const category = () => Number(form.querySelector("input[name=category_id]:checked").value);
  const original = { title: form.title.value.trim(), content: form.content.value.trim(), category_id: category() };

  Forms.bindCounters(form);

  /** "Content needs at least 32 characters (8 more)." */
  const check = (name) => {
    const { min, max, label } = limits[name];
    const length = form[name].value.trim().length;
    if (length < min) return `${label} needs at least ${min} characters (${min - length} more).`;
    if (length > max) return `${label} can be at most ${max} characters (${length - max} too many).`;
    return "";
  };

  const showCheck = (name) => {
    const message = check(name);
    Forms.setError(form, name, message);
    form.querySelector(`[data-hint-for="${name}"]`).hidden = Boolean(message);
    return !message;
  };

  // Validate a field once the user leaves it, then live while they fix it
  Object.keys(limits).forEach((name) => {
    const input = form[name];
    input.addEventListener("blur", () => { if (input.value.trim()) { input.dataset.touched = "1"; showCheck(name); } });
    input.addEventListener("input", () => { if (input.dataset.touched) showCheck(name); });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    Forms.setFormError(form, "");

    const valid = ["title", "content"].map((name) => { form[name].dataset.touched = "1"; return showCheck(name); });
    if (valid.includes(false)) return;

    const values = { title: form.title.value.trim(), content: form.content.value.trim(), category_id: category() };
    const button = form.querySelector("button[type=submit]");
    let result;

    if (editing) {
      const changes = {};
      Object.keys(values).forEach((key) => { if (values[key] !== original[key]) changes[key] = values[key]; });
      if (!Object.keys(changes).length) {
        window.location.href = `/topics/${topicId}`;     // nothing changed
        return;
      }
      Ui.setLoading(button, true, "Saving");
      result = await Api.patch(`/api/topics/${topicId}`, changes);
    } else {
      Ui.setLoading(button, true, "Creating");
      result = await Api.post("/api/topics", { ...values, is_private: form.is_private.checked });
    }

    if (!result.ok) {
      Ui.setLoading(button, false);
      Forms.showApiError(form, result);
      return;
    }

    window.location.href = `/topics/${result.data.topic_id}`;
  });
})();
