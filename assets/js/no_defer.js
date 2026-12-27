// Static tables need the initial theme too. Later changes are handled by theme.js.
document.querySelectorAll("table").forEach((table) => {
  table.classList.toggle("table-dark", determineComputedTheme() === "dark");
  if (!table.closest('[class*="news"], [class*="card"], code')) {
    table.dataset.toggle = "table";
    table.classList.add("table-hover");
  }
});
