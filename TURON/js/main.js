const elSearchInput = document.querySelector('.search-input');
const elMenuBtn = document.querySelector('.btn-menu');
const elMenu = document.querySelector('.navbar');
const elModal = document.querySelector('.layer');
const elCancelModal = document.querySelector('.hide-modal-btn');
const elMenuMask = document.querySelector('.menu-mask');

if (elMenuBtn && elMenuMask) {
  elMenuBtn.addEventListener('click', () => {
    elMenuBtn.classList.toggle('menu-btn--active');
    document.querySelector('body').classList.toggle('open-menu');
    elMenuMask.classList.toggle('menu-mask--active');
  });

  elMenuMask.addEventListener('click', evt => {
    if (!evt.target.matches('.navbar')) {
      elMenuBtn.classList.toggle('menu-btn--active');
      document.querySelector('body').classList.toggle('open-menu');
      elMenuMask.classList.toggle('menu-mask--active');
    }
  });
}

if (elCancelModal && elModal) {
  elCancelModal.addEventListener('click', () => {
    elModal.classList.toggle('modal--hide');
  });
}

// PWA Service Worker Registration & Install Prompt
let deferredPrompt = null;

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').then((reg) => {
      console.log('PWA ServiceWorker registered:', reg.scope);
    }).catch((err) => {
      console.log('PWA ServiceWorker error:', err);
    });
  });
}

window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e;
  const banner = document.getElementById('pwa-install-banner');
  if (banner) {
    banner.style.display = 'flex';
  }
});

window.triggerPwaInstall = function() {
  if (deferredPrompt) {
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then((choiceResult) => {
      deferredPrompt = null;
      const banner = document.getElementById('pwa-install-banner');
      if (banner) banner.style.display = 'none';
    });
  } else {
    alert('Ilovani telefoningizga o‘rnatish uchun brauzer menyusi (uchta nuqta yoki «Поделиться») orqali «Ilovani o‘rnatish» (yoki «На экран Домой») tugmasini bosing.');
  }
};
