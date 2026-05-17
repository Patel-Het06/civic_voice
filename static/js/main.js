/* ===========================
   DRAWER TOGGLE
=========================== */
function toggleDrawer() {
    const drawer = document.getElementById("drawer");
    const overlay = document.getElementById("drawer-overlay");
    drawer.classList.toggle("open");
    overlay.classList.toggle("active");
}

function closeDrawer() {
    document.getElementById("drawer").classList.remove("open");
    document.getElementById("drawer-overlay").classList.remove("active");
}

/* ===========================
   DARK / LIGHT MODE
=========================== */
function toggleDark() {
    document.body.classList.toggle("light");
    const isLight = document.body.classList.contains("light");
    localStorage.setItem("theme", isLight ? "light" : "dark");
    updateThemeBtn();
}

function updateThemeBtn() {
    const btn = document.getElementById("theme-toggle-btn");
    if (!btn) return;
    const isLight = document.body.classList.contains("light");
    btn.innerHTML = isLight ? "🌙 Dark Mode" : "☀️ Light Mode";
}

(function () {
    const theme = localStorage.getItem("theme");
    if (theme === "light") {
        document.body.classList.add("light");
    }
    // Set initial button label after DOM ready
    document.addEventListener("DOMContentLoaded", updateThemeBtn);
})();

/* ===========================
   TOPBAR SCROLL SHRINK
=========================== */
window.addEventListener("scroll", () => {
    const topbar = document.getElementById("topbar");
    if (!topbar) return;
    topbar.classList.toggle("shrink", window.scrollY > 40);
});

/* ===========================
   CATEGORY NAVIGATION
=========================== */
function goToComplaint(category) {
    window.location.href =
        `http://127.0.0.1:5000/complaint?mode=category&category=${encodeURIComponent(category)}`;
}

/* ===========================
   BUTTON RIPPLE EFFECT
=========================== */
document.addEventListener("click", function (e) {
    const btn = e.target.closest("button");
    if (!btn) return;

    const rect = btn.getBoundingClientRect();
    const circle = document.createElement("span");
    const diameter = Math.max(btn.clientWidth, btn.clientHeight);
    circle.style.cssText = `
        width: ${diameter}px;
        height: ${diameter}px;
        position: absolute;
        background: rgba(255,255,255,0.25);
        border-radius: 50%;
        left: ${e.clientX - rect.left - diameter / 2}px;
        top: ${e.clientY - rect.top - diameter / 2}px;
        pointer-events: none;
        animation: ripple 0.6s linear;
        z-index: 10;
    `;

    btn.style.position = "relative";
    btn.style.overflow = "hidden";
    btn.appendChild(circle);

    setTimeout(() => circle.remove(), 600);
});

/* ===========================
   CARD ENTRANCE OBSERVER
=========================== */
const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry, i) => {
        if (entry.isIntersecting) {
            entry.target.style.animationDelay = `${i * 0.06}s`;
            entry.target.classList.add("in-view");
            observer.unobserve(entry.target);
        }
    });
}, { threshold: 0.1 });

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".complaint-card, .card").forEach(el => {
        observer.observe(el);
    });
});

/* ===========================
   AUTO-DISMISS FLASH MESSAGES
=========================== */
document.addEventListener("DOMContentLoaded", () => {
    const flashes = document.querySelectorAll(".flash-msg");
    flashes.forEach(f => {
        setTimeout(() => {
            f.style.transition = "opacity 0.5s, transform 0.5s";
            f.style.opacity = "0";
            f.style.transform = "translateY(-8px)";
            setTimeout(() => f.remove(), 500);
        }, 4000);
    });
});

/* ===========================
   RIPPLE ANIMATION STYLE
=========================== */
const style = document.createElement("style");
style.innerHTML = `
@keyframes ripple {
    from { transform: scale(0); opacity: 1; }
    to   { transform: scale(4); opacity: 0; }
}`;
document.head.appendChild(style);