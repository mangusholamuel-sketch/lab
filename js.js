// Apply saved dark mode preference before page renders
if (localStorage.getItem('darkMode') === 'enabled') {
    document.body.classList.add('dark-mode');
}

// Dark Mode Toggle
function toggleDarkMode() {
    document.body.classList.toggle('dark-mode');
    const isDark = document.body.classList.contains('dark-mode');
    localStorage.setItem('darkMode', isDark ? 'enabled' : 'disabled');
    updateToggleIcon(isDark);
}

function updateToggleIcon(isDark) {
    const toggles = document.querySelectorAll('.dark-mode-toggle');
    toggles.forEach(btn => {
        btn.textContent = isDark ? '☀️' : '🌙';
        btn.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    });
}

// Smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        const href = this.getAttribute('href');
        if (href === '#') return; // ignore bare # links
        e.preventDefault();
        const target = document.querySelector(href);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
        }
    });
});

// Highlight active nav link based on current page
(function setActiveNavLink() {
    const currentPage = window.location.pathname.split('/').pop() || 'index.html';
    document.querySelectorAll('.nav-links a').forEach(link => {
        const linkPage = link.getAttribute('href');
        if (linkPage === currentPage) {
            link.classList.add('active');
        }
    });
})();

// Scroll-based section highlighting (for pages with sections that have IDs)
window.addEventListener('scroll', () => {
    const sections = document.querySelectorAll('section[id]');
    if (sections.length === 0) return;

    let current = '';
    sections.forEach(section => {
        if (window.scrollY >= section.offsetTop - 250) {
            current = section.getAttribute('id');
        }
    });

    document.querySelectorAll('.nav-links a').forEach(link => {
        const href = link.getAttribute('href');
        if (href && href.startsWith('#') && href.slice(1) === current) {
            link.classList.add('active');
        }
    });
});

// Scroll reveal animations using IntersectionObserver
const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('revealed');
            revealObserver.unobserve(entry.target);
        }
    });
}, { threshold: 0.12 });

document.querySelectorAll(
    '.feature-card, .news-card, .value-card, .staff-card, ' +
    '.special-card, .timeline-item, .stat-card, .department-card, ' +
    '.contact-info-card, .program-card-large, .support-card'
).forEach(el => {
    el.classList.add('reveal-on-scroll');
    revealObserver.observe(el);
});

// CTA Buttons — scroll to about section or go to programs page
document.querySelectorAll('.cta-btn').forEach(button => {
    button.addEventListener('click', function () {
        const aboutSection = document.querySelector('.about-preview');
        if (aboutSection) {
            aboutSection.scrollIntoView({ behavior: 'smooth' });
        } else {
            window.location.href = 'programs.html';
        }
    });
});

document.querySelectorAll('.cta-btn-secondary').forEach(button => {
    button.addEventListener('click', function () {
        window.location.href = 'contact.html';
    });
});

// Set correct icon once DOM is ready
window.addEventListener('DOMContentLoaded', () => {
    updateToggleIcon(localStorage.getItem('darkMode') === 'enabled');
});

console.log('Sebei College Tegres — Script Loaded');
