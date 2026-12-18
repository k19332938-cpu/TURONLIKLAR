(function () {
  var STORAGE_KEY = 'turon_theme';

  function applyTheme(theme) {
    var isDark = theme === 'dark';
    document.documentElement.classList.toggle('dark-mode', isDark);
    if (document.body) {
      document.body.classList.toggle('dark-mode', isDark);
    }
    var logos = document.querySelectorAll('.logo img');
    logos.forEach(function (img) {
      if (isDark) {
        if (img.src.indexOf('turon-logo.svg') !== -1) {
          img.src = img.src.replace('turon-logo.svg', 'turon-logo-white.svg');
        }
      } else {
        if (img.src.indexOf('turon-logo-white.svg') !== -1) {
          img.src = img.src.replace('turon-logo-white.svg', 'turon-logo.svg');
        }
      }
    });

    var moonIcons = document.querySelectorAll('.theme-icon-moon');
    var sunIcons = document.querySelectorAll('.theme-icon-sun');
    moonIcons.forEach(function (el) { el.style.display = isDark ? 'none' : 'block'; });
    sunIcons.forEach(function (el) { el.style.display = isDark ? 'block' : 'none'; });
  }

  window.toggleTheme = function () {
    var current = localStorage.getItem(STORAGE_KEY) || 'light';
    var next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(STORAGE_KEY, next);
    applyTheme(next);
  };

  var saved = localStorage.getItem(STORAGE_KEY) || 'light';
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      applyTheme(saved);
    });
  } else {
    applyTheme(saved);
  }
})();
