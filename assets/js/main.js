/* Behaviour only. All content is rendered by Liquid at build time. */
(function () {
  'use strict';

  // The offer ends at midnight in Sydney, after 10 January 2027.
  if (Date.now() < Date.parse('2027-01-10T13:00:00Z')) {
    document.querySelectorAll('.price-card').forEach(function (card) {
      card.querySelector('.regular-price').classList.add('original-price');
      card.querySelector('.early-price').hidden = false;
      card.querySelector('.early-note').hidden = false;
    });
  }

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
        toggle.setAttribute('aria-label', 'Open menu');
      });
    });
  }

  // --- countdown to the school start (22 February 2027, 09:00 Sydney time)
  var cd = document.getElementById('countdown');
  if (cd) {
    var start = new Date(cd.getAttribute('data-start')).getTime();
    var end = start + 36 * 3600 * 1000;
    var renderCountdown = function () {
      var now = Date.now();
      if (now < start) {
        var days = Math.max(1, Math.ceil((start - now) / 86400000));
        cd.textContent = days + (days === 1 ? ' day to go' : ' days to go');
      } else if (now < end) {
        cd.textContent = 'The school is under way';
      } else {
        cd.textContent = 'The school has ended';
      }
    };
    renderCountdown();
    window.setInterval(renderCountdown, 60000);
  }

  // --- programme: one tab per day
  var tablist = document.querySelector('.day-tabs');
  if (tablist) {
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    var selectTab = function (tab) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        var panel = document.getElementById(t.getAttribute('aria-controls'));
        if (panel) panel.hidden = !on;
      });
    };
    tabs.forEach(function (t) {
      t.addEventListener('click', function () { selectTab(t); });
      t.addEventListener('keydown', function (e) {
        var i = tabs.indexOf(t), next = null;
        if (e.key === 'ArrowRight') next = tabs[(i + 1) % tabs.length];
        if (e.key === 'ArrowLeft') next = tabs[(i - 1 + tabs.length) % tabs.length];
        if (e.key === 'Home') next = tabs[0];
        if (e.key === 'End') next = tabs[tabs.length - 1];
        if (next) { e.preventDefault(); selectTab(next); next.focus(); }
      });
    });
    selectTab(tabs[0]);
  }
})();
