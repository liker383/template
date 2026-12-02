(function () {
  var KEY = "admin-theme";
  var root = document.documentElement;

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    root.setAttribute("data-bs-theme", theme);
  }

  var saved = null;
  try {
    saved = localStorage.getItem(KEY);
  } catch (e) {}
  if (saved !== "light" && saved !== "dark") {
    saved = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  apply(saved);

  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "theme-toggle";

    function refresh() {
      var dark = root.getAttribute("data-theme") === "dark";
      btn.textContent = dark ? "\u2600" : "\u263E";
      btn.title = dark ? "Светлая тема" : "Тёмная тема";
    }

    btn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      apply(next);
      try {
        localStorage.setItem(KEY, next);
      } catch (e) {}
      refresh();
    });

    refresh();
    document.body.appendChild(btn);
  });
})();
