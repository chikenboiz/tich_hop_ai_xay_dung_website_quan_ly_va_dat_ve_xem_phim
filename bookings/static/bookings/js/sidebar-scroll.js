(function () {
    const storageKey = 'admin-sidebar-scroll-pos';

    function init() {
        const sidebar = document.querySelector('.main-sidebar .sidebar') || document.querySelector('.sidebar');
        if (!sidebar) return;

        const savedPos = localStorage.getItem(storageKey);
        let observer = null;

        function getScrollContainer() {
            return sidebar.querySelector('.os-viewport') || sidebar;
        }

        function restore(val) {
            const container = getScrollContainer();
            if (container) {
                container.scrollTop = val;
            }
        }

        if (savedPos) {
            const scrollValue = parseInt(savedPos, 10);
            
            // Try restoring immediately
            restore(scrollValue);

            // Set up MutationObserver to catch OverlayScrollbars initialization
            observer = new MutationObserver(() => {
                restore(scrollValue);
            });
            observer.observe(sidebar, { childList: true, subtree: true });

            // Also restore after a few intervals to handle any late resets by AdminLTE/OverlayScrollbars
            const intervals = [50, 100, 200, 500, 1000];
            intervals.forEach(delay => {
                setTimeout(() => restore(scrollValue), delay);
            });

            // Disconnect observer after 3 seconds to prevent memory leak
            setTimeout(() => {
                if (observer) {
                    observer.disconnect();
                    observer = null;
                }
            }, 3000);
        }

        // Save scroll position on scroll (using capture phase to capture scrolling of .os-viewport)
        document.addEventListener('scroll', function (event) {
            const target = event.target;
            if (sidebar.contains(target)) {
                // If user scrolls manually, stop trying to restore previous position
                if (observer) {
                    observer.disconnect();
                    observer = null;
                }
                localStorage.setItem(storageKey, target.scrollTop);
            }
        }, true);

        // Also save scroll position on click of any link inside sidebar to be safe
        sidebar.addEventListener('click', function (event) {
            const link = event.target.closest('a');
            if (link) {
                const container = getScrollContainer();
                if (container) {
                    localStorage.setItem(storageKey, container.scrollTop);
                }
            }
        });
    }

    // Run on DOMContentLoaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
