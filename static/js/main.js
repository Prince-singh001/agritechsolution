function toggleMenu() {
  const navLinks = document.getElementById("navLinks");
  if (navLinks) {
    navLinks.classList.toggle("show");
  }
}

function toggleDropdown(event) {
  event.stopPropagation();

  const dropdown = event.currentTarget.closest(".nav-dropdown");
  if (!dropdown) return;

  document.querySelectorAll(".nav-dropdown.active").forEach((item) => {
    if (item !== dropdown) {
      item.classList.remove("active");
    }
  });

  dropdown.classList.toggle("active");
}

document.addEventListener("click", function () {
  document.querySelectorAll(".nav-dropdown.active").forEach((dropdown) => {
    dropdown.classList.remove("active");
  });
});
