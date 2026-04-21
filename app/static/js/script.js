// ============================================
// Header Component JavaScript
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    if (typeof lucide !== 'undefined') lucide.createIcons();
    initToasts();
    initHeader();
    initAuthModal();
    initHeroCarousel();
    initAvailableGames();
});

// ============================================
// Toast Notifications
// ============================================

const Toast = (() => {
    let container = null;

    const ICONS = {
        success: 'circle-check',
        error:   'circle-x',
        info:    'info',
        warning: 'triangle-alert',
    };

    function getContainer() {
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }
        return container;
    }

    function show({ type = 'info', title, message, duration = 4000 }) {
        const c = getContainer();

        const toast = document.createElement('div');
        toast.className = `toast toast--${type}`;
        toast.innerHTML = `
            <div class="toast__icon-wrap">
                <i data-lucide="${ICONS[type]}"></i>
            </div>
            <div class="toast__body">
                <div class="toast__title">${title}</div>
                ${message ? `<div class="toast__message">${message}</div>` : ''}
            </div>
            <button class="toast__close" aria-label="Закрыть">
                <i data-lucide="x"></i>
            </button>
        `;

        c.appendChild(toast);
        if (typeof lucide !== 'undefined') lucide.createIcons({ nodes: [toast] });

        // Animate in (double rAF ensures CSS transition fires)
        requestAnimationFrame(() => {
            requestAnimationFrame(() => toast.classList.add('toast--visible'));
        });

        function dismiss() {
            toast.classList.remove('toast--visible');
            toast.classList.add('toast--hiding');
            toast.addEventListener('transitionend', () => toast.remove(), { once: true });
        }

        toast.querySelector('.toast__close').addEventListener('click', dismiss);

        if (duration > 0) setTimeout(dismiss, duration);

        return { dismiss };
    }

    return {
        success: (title, message, opts) => show({ type: 'success', title, message, ...opts }),
        error:   (title, message, opts) => show({ type: 'error',   title, message, ...opts }),
        info:    (title, message, opts) => show({ type: 'info',    title, message, ...opts }),
        warning: (title, message, opts) => show({ type: 'warning', title, message, ...opts }),
    };
})();

function initToasts() {
    // expose globally for Django messages or other modules
    window.Toast = Toast;
}

function initHeader() {
    // Header scroll effect
    initHeaderScroll();

    // Mobile menu toggle
    initMobileMenu();

    // Search toggle
    initHeaderSearch();

    // User profile dropdown (placeholder for future)
    initUserDropdown();

    // Language switcher (placeholder for future)
    initLanguageSwitcher();
    
    // Active nav link on scroll
    initActiveNavigation();
}

// ============================================
// Hero Carousel
// ============================================

function initHeroCarousel() {
    const section = document.querySelector('.hero-section');
    if (!section) return;
    
    const track = section.querySelector('.hero-carousel-track');
    const prevBtn = section.querySelector('.hero-carousel-nav--prev');
    const nextBtn = section.querySelector('.hero-carousel-nav--next');
    const cards = track?.querySelectorAll('.hero-card');
    
    if (!track || !prevBtn || !nextBtn || !cards || cards.length === 0) {
        return;
    }
    
    // Calculate scroll amount based on card width + gap
    const getScrollAmount = () => {
        const card = cards[0];
        const cardStyle = getComputedStyle(card);
        const cardWidth = card.offsetWidth;
        const gap = parseInt(getComputedStyle(track).gap) || 24;
        return cardWidth + gap;
    };
    
    // Update button states
    const updateButtons = () => {
        const scrollLeft = track.scrollLeft;
        const maxScroll = track.scrollWidth - track.clientWidth;
        
        if (scrollLeft <= 0) {
            prevBtn.disabled = true;
        } else {
            prevBtn.disabled = false;
        }
        
        if (scrollLeft >= maxScroll - 10) {
            nextBtn.disabled = true;
        } else {
            nextBtn.disabled = false;
        }
    };
    
    // Scroll functions
    const scrollPrev = () => {
        const scrollAmount = getScrollAmount();
        track.scrollBy({
            left: -scrollAmount,
            behavior: 'smooth'
        });
    };
    
    const scrollNext = () => {
        const scrollAmount = getScrollAmount();
        track.scrollBy({
            left: scrollAmount,
            behavior: 'smooth'
        });
    };
    
    // Event listeners
    prevBtn.addEventListener('click', scrollPrev);
    nextBtn.addEventListener('click', scrollNext);
    
    // Update buttons on scroll
    track.addEventListener('scroll', updateButtons);
    
    // Initial state
    updateButtons();
    
    // Drag to scroll
    let isDown = false;
    let startX;
    let scrollLeftStart;
    
    track.addEventListener('mousedown', (e) => {
        // Don't start drag if clicking on a button or interactive element
        if (e.target.closest('button')) return;
        
        isDown = true;
        track.style.cursor = 'grabbing';
        track.style.userSelect = 'none';
        startX = e.pageX - track.offsetLeft;
        scrollLeftStart = track.scrollLeft;
    });
    
    track.addEventListener('mouseleave', () => {
        isDown = false;
        track.style.cursor = 'grab';
        track.style.userSelect = '';
    });
    
    track.addEventListener('mouseup', () => {
        isDown = false;
        track.style.cursor = 'grab';
        track.style.userSelect = '';
    });
    
    track.addEventListener('mousemove', (e) => {
        if (!isDown) return;
        e.preventDefault();
        const x = e.pageX - track.offsetLeft;
        const walk = (x - startX) * 1.5;
        track.scrollLeft = scrollLeftStart - walk;
    });
    
    // Touch/swipe support
    let touchStartX = 0;
    let touchScrollStart = 0;
    
    track.addEventListener('touchstart', (e) => {
        touchStartX = e.touches[0].clientX;
        touchScrollStart = track.scrollLeft;
    }, { passive: true });
    
    track.addEventListener('touchmove', (e) => {
        const touchX = e.touches[0].clientX;
        const diff = touchStartX - touchX;
        track.scrollLeft = touchScrollStart + diff;
    }, { passive: true });
    
    // Update on window resize
    window.addEventListener('resize', updateButtons);
    
}

// ============================================
// Header Scroll Effect
// ============================================

function initHeaderSearch() {
    const btn = document.getElementById('headerSearchBtn');
    const overlay = document.getElementById('searchOverlay');
    const backdrop = document.getElementById('searchBackdrop');
    const input = document.getElementById('searchOverlayInput');
    const escBtn = overlay?.querySelector('.search-overlay__esc');

    if (!btn || !overlay) return;

    const open = () => {
        overlay.classList.add('is-open');
        overlay.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
        setTimeout(() => {
            input?.focus();
            if (typeof lucide !== 'undefined') lucide.createIcons({ nodes: [overlay] });
        }, 50);
    };

    const close = () => {
        overlay.classList.remove('is-open');
        overlay.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
        if (input) input.value = '';
    };

    btn.addEventListener('click', (e) => {
        e.stopPropagation();
        overlay.classList.contains('is-open') ? close() : open();
    });

    backdrop?.addEventListener('click', close);
    escBtn?.addEventListener('click', close);

    // Suggestions — fill input on click
    overlay.querySelectorAll('.search-overlay__suggestion').forEach(el => {
        el.addEventListener('click', () => {
            if (input) {
                input.value = el.querySelector('span')?.textContent || '';
                input.focus();
            }
        });
    });

    document.addEventListener('keydown', (e) => {
        if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
            e.preventDefault();
            overlay.classList.contains('is-open') ? close() : open();
        }
        if (e.key === 'Escape' && overlay.classList.contains('is-open')) close();
    });
}

function initHeaderScroll() {
    const header = document.querySelector('.header');
    let lastScroll = 0;
    
    window.addEventListener('scroll', () => {
        const currentScroll = window.pageYOffset;
        
        if (currentScroll <= 0) {
            header.classList.remove('scroll-up');
            return;
        }
        
        if (currentScroll > lastScroll && !header.classList.contains('scroll-down')) {
            // Scroll Down
            header.classList.remove('scroll-up');
            header.classList.add('scroll-down');
        } else if (currentScroll < lastScroll && header.classList.contains('scroll-down')) {
            // Scroll Up
            header.classList.remove('scroll-down');
            header.classList.add('scroll-up');
        }
        
        lastScroll = currentScroll;
    });
}

// ============================================
// Mobile Menu Toggle
// ============================================

function initMobileMenu() {
    const menuBtn = document.querySelector('.menu-btn');
    const nav = document.querySelector('.header__nav');
    
    if (!menuBtn) return;
    
    menuBtn.addEventListener('click', () => {
        menuBtn.classList.toggle('active');
        nav?.classList.toggle('active');
        document.body.classList.toggle('menu-open');
    });
    
    // Close menu on nav link click
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            menuBtn.classList.remove('active');
            nav?.classList.remove('active');
            document.body.classList.remove('menu-open');
        });
    });
}

// ============================================
// User Profile Modal
// ============================================

function initUserDropdown() {
    const profileBtn = document.getElementById('profileBtn');
    const profileModal = document.getElementById('profileModal');
    const profileOverlay = document.getElementById('profileOverlay');
    const profileModalClose = document.getElementById('profileModalClose');

    if (!profileBtn || !profileModal) return;

    const open = () => {
        profileModal.classList.add('open');
        profileModal.setAttribute('aria-hidden', 'false');
        document.body.classList.add('modal-open');
        if (typeof lucide !== 'undefined') lucide.createIcons({ nodes: [profileModal] });
    };

    const close = () => {
        profileModal.classList.remove('open');
        profileModal.setAttribute('aria-hidden', 'true');
        document.body.classList.remove('modal-open');
    };

    profileBtn.addEventListener('click', open);
    profileModalClose?.addEventListener('click', close);
    profileOverlay?.addEventListener('click', close);

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && profileModal.classList.contains('open')) close();
    });
}

// ============================================
// Language Switcher (Placeholder)
// ============================================

function initLanguageSwitcher() {
    const langBtn = document.querySelector('.lang-btn');
    
    if (!langBtn) return;
    
    langBtn.addEventListener('click', () => {
        // TODO: Add language selection dropdown
    });
}

// ============================================
// Active Navigation on Scroll
// ============================================

function initActiveNavigation() {
    const sections = document.querySelectorAll('section[id]');
    const navLinks = document.querySelectorAll('.nav-link');
    
    if (sections.length === 0) return;
    
    const observerOptions = {
        threshold: 0.3,
        rootMargin: '-100px 0px -66%',
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const id = entry.target.getAttribute('id');
                
                navLinks.forEach(link => {
                    link.classList.remove('active');
                    if (link.getAttribute('href') === `#${id}`) {
                        link.classList.add('active');
                    }
                });
            }
        });
    }, observerOptions);
    
    sections.forEach(section => observer.observe(section));
}

// ============================================
// Utility Functions
// ============================================

// Smooth scroll to anchor
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        const href = this.getAttribute('href');
        if (href === '#') return;
        
        e.preventDefault();
        const target = document.querySelector(href);
        
        if (target) {
            const headerOffset = 80;
            const elementPosition = target.getBoundingClientRect().top;
            const offsetPosition = elementPosition + window.pageYOffset - headerOffset;
            
            window.scrollTo({
                top: offsetPosition,
                behavior: 'smooth'
            });
        }
    });
});

// ============================================
// Available Games Section
// ============================================

function initAvailableGames() {
    const section = document.querySelector('.available-games-section');
    if (!section) return;

    const searchInput = section.querySelector('.search-input');
    const filterBtn = section.querySelector('.filter-btn');
    const filterDropdown = section.querySelector('.filter-dropdown__menu');
    const gameCards = section.querySelectorAll('.game-card');
    const paginationBtns = section.querySelectorAll('.pagination-num');
    const prevBtn = section.querySelector('.pagination-btn--prev');
    const nextBtn = section.querySelector('.pagination-btn--next');

    let currentPage = 1;
    const totalPages = 12;

    // Search functionality
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const searchTerm = e.target.value.toLowerCase().trim();

            gameCards.forEach(card => {
                const gameName = card.querySelector('.game-card__title')?.textContent.toLowerCase() || '';
                const publisher = card.querySelector('.game-card__publisher')?.textContent.toLowerCase() || '';

                if (gameName.includes(searchTerm) || publisher.includes(searchTerm)) {
                    card.style.display = 'flex';
                    // Animate in
                    card.style.animation = 'fadeIn 0.3s ease-out';
                } else {
                    card.style.display = 'none';
                }
            });

            // Reset animation
            setTimeout(() => {
                gameCards.forEach(card => {
                    card.style.animation = '';
                });
            }, 300);
        });
    }

    // Filter dropdown toggle
    if (filterBtn && filterDropdown) {
        filterBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            filterDropdown.classList.toggle('active');
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!filterDropdown.contains(e.target) && !filterBtn.contains(e.target)) {
                filterDropdown.classList.remove('active');
            }
        });
    }

    // Filter options functionality
    const filterOptionButtons = section.querySelectorAll('.filter-option');
    if (filterOptionButtons.length > 0) {
        filterOptionButtons.forEach(option => {
            option.addEventListener('click', () => {
                // Remove active class from all options
                filterOptionButtons.forEach(opt => opt.classList.remove('active'));

                // Add active class to clicked option
                option.classList.add('active');

                // Update filter button text
                const selectedText = option.querySelector('span').textContent;
                const filterBtnText = filterBtn.querySelector('span');
                if (filterBtnText) {
                    filterBtnText.textContent = selectedText;
                }

                // Close dropdown
                filterDropdown.classList.remove('active');

                // Get sort type
                const sortType = option.getAttribute('data-sort');
                // TODO: Implement actual sorting logic
            });
        });
    }

    // Pagination functionality
    function updatePagination(page, shouldScroll = true) {
        currentPage = page;

        // Update active state
        paginationBtns.forEach(btn => {
            const btnPage = parseInt(btn.textContent);
            if (btnPage === currentPage) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });

        // Update prev/next buttons
        if (prevBtn) {
            prevBtn.disabled = currentPage === 1;
        }

        if (nextBtn) {
            nextBtn.disabled = currentPage === totalPages;
        }

        // Scroll to section only if requested
        if (shouldScroll) {
            section.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }

        // TODO: Load games for current page
    }

    // Pagination button clicks
    paginationBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const page = parseInt(btn.textContent);
            updatePagination(page);
        });
    });

    // Previous button
    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            if (currentPage > 1) {
                updatePagination(currentPage - 1);
            }
        });
    }

    // Next button
    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            if (currentPage < totalPages) {
                updatePagination(currentPage + 1);
            }
        });
    }

    // Initial state (без прокрутки при загрузке)
    updatePagination(1, false);

}

// ============================================
// Auth Modal
// ============================================

function initAuthModal() {
    const modal   = document.getElementById('authModal');
    const openBtn = document.getElementById('authBtn');
    const closeBtn = document.getElementById('authModalClose');
    const overlay = document.getElementById('authOverlay');

    if (!modal) return;

    function openModal(tab) {
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
        if (tab) switchTab(tab);
    }

    function closeModal() {
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
    }

    function switchTab(name) {
        const tabs      = modal.querySelectorAll('.auth-tab');
        const forms     = modal.querySelectorAll('.auth-form');
        const tabsWrap  = modal.querySelector('.auth-tabs');

        tabs.forEach(t => t.classList.toggle('active', t.dataset.tab === name));
        forms.forEach(f => f.classList.toggle('active', f.id === `tab-${name}`));
        if (tabsWrap) tabsWrap.dataset.tab = name;
    }

    // Open
    if (openBtn) openBtn.addEventListener('click', () => openModal());

    // Close
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (overlay)  overlay.addEventListener('click', closeModal);

    // Escape key
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && modal.classList.contains('open')) closeModal();
    });

    // Tab switching via buttons
    modal.querySelectorAll('.auth-tab').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // "Switch" links inside forms
    modal.querySelectorAll('.auth-form__switch-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.switch));
    });

    // Toggle password visibility
    modal.querySelectorAll('.auth-field__toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const wrap = btn.closest('.auth-field__input-wrap');
            const input = wrap ? wrap.querySelector('.auth-field__input') : null;
            if (!input) return;
            const isPassword = input.type === 'password';
            input.type = isPassword ? 'text' : 'password';
            const icon = btn.querySelector('i');
            if (icon) {
                icon.setAttribute('data-lucide', isPassword ? 'eye-off' : 'eye');
                if (typeof lucide !== 'undefined') lucide.createIcons();
            }
        });
    });

    // ── AJAX Auth ──────────────────────────────────────────

    function getCsrf() {
        return document.querySelector('meta[name="csrf-token"]')?.content || '';
    }

    async function submitAuth(url, formEl, submitBtn) {
        const data = new FormData(formEl);
        submitBtn.disabled = true;

        try {
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'X-CSRFToken': getCsrf() },
                body: data,
            });
            const json = await res.json();

            if (json.success && json.verify) {
                // Регистрация успешна — нужно подтвердить email
                closeModal();
                Toast.info('Проверьте почту', `Ссылка для подтверждения отправлена на ${json.email}`);
                setTimeout(() => window.location.href = json.redirect || '/auth/verify-email/sent/', 1200);
            } else if (json.success) {
                Toast.success('Добро пожаловать!', 'Вы успешно вошли в аккаунт.', { duration: 2500 });
                setTimeout(() => window.location.reload(), 900);
            } else if (res.status === 429) {
                Toast.warning('Слишком много попыток', json.error || 'Подождите немного и попробуйте снова.');
            } else if (json.unverified) {
                Toast.warning('Email не подтверждён', `Письмо отправлено на ${json.email}`);
            } else {
                const errors = json.errors || {};
                const firstMsg = Object.values(errors).flat()[0];
                Toast.error('Ошибка', firstMsg || 'Проверьте введённые данные.');
            }
        } catch {
            Toast.error('Ошибка сети', 'Проверьте соединение и попробуйте снова.');
        } finally {
            submitBtn.disabled = false;
        }
    }

    // Login submit
    const loginForm = document.getElementById('tab-login');
    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const btn = loginForm.querySelector('.auth-submit');
            submitAuth('/auth/login/', loginForm, btn);
        });
    }

    // Register submit
    const registerForm = document.getElementById('tab-register');
    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const btn = registerForm.querySelector('.auth-submit');
            submitAuth('/auth/register/', registerForm, btn);
        });
    }

    // Google buttons → stub
    modal.querySelectorAll('.btn--google').forEach(btn => {
        btn.addEventListener('click', () => alert('Google авторизация — скоро'));
    });
}
