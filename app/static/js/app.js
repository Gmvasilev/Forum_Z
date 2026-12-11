/* Forum Z: shared frontend helpers, loaded on every page.
   - Api: fetch wrapper for /api (JSON in/out, 401 -> /login, readable error messages)
   - Ui: loading state for buttons
   - Forms: field errors, counters, password visibility toggles
   - Header: invitations badge, account menu, log out, "/" search shortcut */

"use strict";

const Api = {
  /**
   * Call our JSON API. Resolves to { ok, status, data, error } and never throws.
   * A 401 sends the browser to /login unless options.allow401 is set (login form, password checks).
   */
  async request(method, url, body, options = {}) {
    const init = { method, credentials: "same-origin", headers: { Accept: "application/json" } };
    if (body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }

    let res;
    try {
      res = await fetch(url, init);
    } catch (e) {
      return { ok: false, status: 0, data: null, error: "Can't reach the server. Check your connection and try again." };
    }

    let data = null;
    if (res.status !== 204) {
      try { data = await res.json(); } catch (e) { data = null; }
    }

    if (res.status === 401 && !options.allow401) {
      window.location.href = "/login";
    }

    return { ok: res.ok, status: res.status, data, error: res.ok ? null : Api.message(data, res.status) };
  },

  get(url, options) { return Api.request("GET", url, undefined, options); },
  post(url, body, options) { return Api.request("POST", url, body, options); },
  put(url, body, options) { return Api.request("PUT", url, body, options); },
  patch(url, body, options) { return Api.request("PATCH", url, body, options); },
  delete(url, body, options) { return Api.request("DELETE", url, body, options); },

  /** One readable line from an error body: {detail: "..."} or a 422 list of {loc, msg}. */
  message(data, status) {
    const detail = data && data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length) return detail.map((d) => Api.cleanMsg(d.msg)).join(" ");
    if (status === 503) return "The database is unavailable right now. Please try again in a moment.";
    return "Something went wrong. Please try again.";
  },

  cleanMsg(msg) {
    const text = String(msg || "").replace(/^Value error, /, "");
    return text.charAt(0).toUpperCase() + text.slice(1);
  },
};

const Ui = {
  /** Button loading state: .is-loading + spinner + a label like "Saving". */
  setLoading(button, loading, label) {
    if (!button) return;
    if (loading) {
      if (button.dataset.idleHtml === undefined) button.dataset.idleHtml = button.innerHTML;
      button.classList.add("is-loading");
      button.disabled = true;
      button.innerHTML = '<span class="spinner" aria-hidden="true"></span>';
      button.append(document.createTextNode(" " + (label || "Loading")));
    } else {
      if (button.dataset.idleHtml !== undefined) button.innerHTML = button.dataset.idleHtml;
      delete button.dataset.idleHtml;
      button.classList.remove("is-loading");
      button.disabled = false;
    }
  },

  /** Show a message in an element (hidden when empty). */
  say(el, text) {
    if (!el) return;
    el.textContent = text || "";
    el.hidden = !text;
  },
};

const Forms = {
  field(form, name) {
    return form.querySelector(`[name="${name}"]`);
  },

  /** Inline error under a field: [data-error-for=name]; marks its .input / .textarea invalid. */
  setError(form, name, message) {
    const slot = form.querySelector(`[data-error-for="${name}"]`);
    const input = Forms.field(form, name);
    const box = input && (input.closest(".input") || (input.classList.contains("textarea") ? input : null));
    if (box) box.classList.toggle("is-invalid", Boolean(message));
    if (slot) Ui.say(slot, message);
    return Boolean(slot);
  },

  /** Form-level error: [data-form-error]. */
  setFormError(form, message) {
    Ui.say(form.querySelector("[data-form-error]"), message);
  },

  clearErrors(form) {
    form.querySelectorAll("[data-error-for], [data-form-error]").forEach((el) => Ui.say(el, ""));
    form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
  },

  /** Put an API error next to the right field when the backend says which one (422), else on the form. */
  showApiError(form, result) {
    const detail = result.data && result.data.detail;
    if (Array.isArray(detail)) {
      const leftovers = [];
      detail.forEach((d) => {
        const name = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : null;
        if (!name || !Forms.setError(form, name, Api.cleanMsg(d.msg))) leftovers.push(Api.cleanMsg(d.msg));
      });
      Forms.setFormError(form, leftovers.join(" "));
      return;
    }
    Forms.setFormError(form, result.error);
  },

  /** Live "9 / 16" counters: <span data-counter="username" data-max="16">. */
  bindCounters(root) {
    root.querySelectorAll("[data-counter]").forEach((counter) => {
      const input = root.querySelector(`[name="${counter.dataset.counter}"]`);
      if (!input) return;
      const max = Number(counter.dataset.max);
      const update = () => {
        const length = input.value.trim().length;
        counter.textContent = `${length} / ${max}`;
        counter.classList.toggle("is-over", length > max);
      };
      input.addEventListener("input", update);
      update();
    });
  },

  /** Eye buttons: <button data-toggle-password> inside the .input that holds the password field. */
  bindPasswordToggles(root) {
    root.querySelectorAll("[data-toggle-password]").forEach((button) => {
      const input = button.closest(".input").querySelector("input");
      button.addEventListener("click", () => {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        button.setAttribute("aria-label", show ? "Hide password" : "Show password");
        button.querySelectorAll("[data-eye]").forEach((el) => { el.hidden = el.dataset.eye !== (show ? "off" : "on"); });
      });
    });
  },

  /** Trimmed length check against min/max; returns an error message or "". */
  lengthError(value, min, max, label) {
    const length = value.trim().length;
    if (length < min) return `${label} must be at least ${min} characters.`;
    if (max && length > max) return `${label} must be at most ${max} characters.`;
    return "";
  },
};

/* ---------------------------------------------------------------- Header */

const Header = {
  /** Change the pending invitations badge by delta (hidden at 0). */
  bumpInvites(delta) {
    const badge = document.querySelector("[data-invite-count]");
    if (!badge) return;
    const count = Math.max(0, Number(badge.textContent || 0) + delta);
    badge.textContent = count;
    badge.hidden = count === 0;
  },
};

(function initHeader() {
  const wrap = document.querySelector("[data-menu]");
  if (wrap) {
    const button = wrap.querySelector("button[aria-haspopup]");
    const menu = wrap.querySelector(".menu");
    const setOpen = (open) => {
      menu.hidden = !open;
      button.setAttribute("aria-expanded", String(open));
    };
    button.addEventListener("click", (e) => {
      e.stopPropagation();
      setOpen(menu.hidden);
    });
    document.addEventListener("click", (e) => { if (!wrap.contains(e.target)) setOpen(false); });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !menu.hidden) { setOpen(false); button.focus(); }
    });
  }

  document.querySelectorAll("[data-logout]").forEach((button) => {
    button.addEventListener("click", async () => {
      Ui.setLoading(button, true, "Logging out");
      await Api.delete("/api/sessions/current", undefined, { allow401: true });
      window.location.href = "/login";
    });
  });

  // Error page "Try again"
  document.querySelectorAll("[data-reload]").forEach((button) => {
    button.addEventListener("click", () => window.location.reload());
  });

  // "/" focuses the search box (home only), unless the user is typing somewhere
  const search = document.querySelector("[data-search-input]");
  if (search) {
    document.addEventListener("keydown", (e) => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || document.activeElement.isContentEditable;
      if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        search.focus();
        search.select();
      }
    });
  }
})();
