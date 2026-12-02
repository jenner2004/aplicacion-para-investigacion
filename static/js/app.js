// Small enhancements shared by every page. Everything still works without JavaScript.

// Ask before submitting any form with a data-confirm="message" attribute.
(function () {
  const modalEl = document.getElementById("confirm-modal");
  if (!modalEl || !window.bootstrap) return;
  const modal = new bootstrap.Modal(modalEl);
  const message = document.getElementById("confirm-message");
  let pending = null;

  document.addEventListener("submit", function (e) {
    const form = e.target;
    if (!form.dataset.confirm || form.dataset.confirmed) return;
    e.preventDefault();
    pending = form;
    message.textContent = form.dataset.confirm;
    modal.show();
  });

  document.getElementById("confirm-ok").addEventListener("click", function () {
    if (!pending) return;
    pending.dataset.confirmed = "1";
    modal.hide();
    pending.requestSubmit ? pending.requestSubmit() : pending.submit();
  });
})();

// Press "/" anywhere (outside a text field) to jump to the search box.
document.addEventListener("keydown", function (e) {
  if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
  const t = e.target;
  if (t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName)) return;
  const box = document.getElementById("global-search") || document.getElementById("search");
  if (box) {
    e.preventDefault();
    box.focus();
    box.select();
  }
});

// Warn about files that are too big before they are sent.
document.querySelectorAll("input[type=file][data-max-size]").forEach(function (input) {
  input.addEventListener("change", function () {
    const max = Number(input.dataset.maxSize);
    const file = input.files[0];
    const tooBig = file && file.size > max;
    input.classList.toggle("is-invalid", Boolean(tooBig));
    input.setCustomValidity(tooBig ? "This file is larger than " + Math.floor(max / 1048576) + " MB." : "");
    if (tooBig) input.reportValidity();
  });
});
