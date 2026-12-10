/* Behaviour only. All content is rendered by Liquid at build time. */
(function () {
  'use strict';

  // --- sticky header: scroll event plus an observer, so a page opened mid-way
  // (deep link, refresh) still gets the solid header
  var topzone = document.getElementById('topzone');
  if (topzone) {
    var onScroll = function () { topzone.classList.toggle('scrolled', window.scrollY > 24); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    var sentinel = document.getElementById('top');
    if (sentinel && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        topzone.classList.toggle('scrolled', !entries[0].isIntersecting);
      }, { threshold: 0 }).observe(sentinel);
    }
  }

  // --- mobile menu
  var toggle = document.getElementById('menuToggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    });
    Array.prototype.forEach.call(document.querySelectorAll('#mainNav a'), function (a) {
      a.addEventListener('click', function () {
        document.body.classList.remove('nav-open');
        toggle.setAttribute('aria-expanded', 'false');
      });
    });
  }
})();
